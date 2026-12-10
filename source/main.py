# OCR Translator
# Copyright (C) 2026 ZProjects
#
# This file is part of OCR Translator.
# OCR Translator is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# OCR Translator is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with OCR Translator. If not, see <https://www.gnu.org/licenses/>.
import os
os.environ["PYSTRAY_BACKEND"] = "win32"
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
import sys
import re
import threading
import gc


class _NullWriter:
    """Reemplaza stdout/stderr cuando PyInstaller --windowed los pone a None."""
    def write(self, s): pass
    def flush(self): pass
    def reconfigure(self, **kwargs): pass


if sys.stdout is None:
    sys.stdout = _NullWriter()
if sys.stderr is None:
    sys.stderr = _NullWriter()

if sys.platform == "win32":
    import subprocess
    _real_Popen_init = subprocess.Popen.__init__

    def _silent_popen_init(self, args, **kwargs):
        if kwargs.get("startupinfo") is None:
            si = subprocess.STARTUPINFO()
            si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            si.wShowWindow = 0
            kwargs["startupinfo"] = si
        _real_Popen_init(self, args, **kwargs)

    subprocess.Popen.__init__ = _silent_popen_init

if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if sys.stderr and hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

from PySide6.QtWidgets import QApplication, QDialog, QVBoxLayout, QLabel, QMessageBox
from PySide6.QtGui import QIcon
from PySide6.QtCore import (QObject, Signal, Qt, QTimer, QTranslator, QLocale,
                           QLibraryInfo, QCoreApplication, QSettings)
from ui.splash_screen import SplashScreen

from config import (
    APP_NAME,
    APP_VERSION,
    APP_USER_MODEL_ID,
    TRAY_NAME,
)
from preferences import (
    get_capture_hotkeys,
    get_capture_secondary_1,
    get_capture_secondary_2,
    get_translation_source,
    get_translation_target,
    get_translation_max_chars,
)

from core.ocr_engine import OCREngine
from core.translator import Translator
from core.updater import check_for_updates
from core.loading_window import UnifiedResultWindow
from ui.selection_window import capture_selection
from ui.prefs.window import PreferencesWindow
from ui.update_dialog import UpdateDialog

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image
import pystray
import keyboard
import ctypes
import ctypes.wintypes
import time
import tempfile
import msvcrt

hotkeys = get_capture_hotkeys()
hotkey_text = ", ".join(hotkeys)


# ==========================================================
# BLOQUE: Blindaje del Backend de Teclado (Win32 + keyboard)
# ==========================================================
_kb_backend_hardened = False
_active_hhook = None
_active_hook_proc = None


def _is_scan_code_physically_pressed(scan_code: int, event=None) -> bool:
    """Verifica con Win32 GetAsyncKeyState si la tecla física sigue realmente pulsada."""
    if sys.platform != "win32":
        return False
    try:
        user32 = ctypes.windll.user32
        import keyboard._winkeyboard as wk

        # Modificadores comunes por scan code en Windows (Ctrl, Shift, Alt/AltGr, Win)
        if scan_code in (29, 57373):
            vks = (0x11, 0xA2, 0xA3)
        elif scan_code in (42, 54):
            vks = (0x10, 0xA0, 0xA1)
        elif scan_code in (56, 541, 57400):
            vks = (0x12, 0xA4, 0xA5)
        elif scan_code in (91, 57435):
            vks = (0x5B,)
        elif scan_code in (92, 57436):
            vks = (0x5C,)
        else:
            vk = -scan_code if scan_code < 0 else (
                wk.scan_code_to_vk.get(scan_code, 0) or user32.MapVirtualKeyW(scan_code, 1)
            )
            vks = (vk,) if vk and vk > 0 else ()

        if vks:
            return any(bool(user32.GetAsyncKeyState(int(vk)) & 0x8000) for vk in vks)

        if event is not None:
            ev_time = getattr(event, "time", 0) or 0
            return (time.time() - ev_time) < 2.0
    except Exception:
        pass
    return False


def _purge_stale_pressed_keys(force_all: bool = False) -> int:
    """
    Limpia teclas o modificadores 'fantasma' cuyo evento KEY_UP se perdió en Windows
    (por ejemplo tras Alt+Tab, bloqueo de pantalla, ventanas elevadas o cambio de foco).
    """
    removed = 0
    try:
        import keyboard._winkeyboard as wk
        user32 = ctypes.windll.user32 if sys.platform == "win32" else None

        lock = getattr(keyboard, "_pressed_events_lock", None)
        pressed = getattr(keyboard, "_pressed_events", None)
        logical = getattr(keyboard, "_logically_pressed_keys", None)
        listener = getattr(keyboard, "_listener", None)

        def _do_purge():
            nonlocal removed
            if sys.platform == "win32" and user32 is not None:
                shift_down = not force_all and any(
                    bool(user32.GetAsyncKeyState(vk) & 0x8000) for vk in (0x10, 0xA0, 0xA1)
                )
                if not shift_down:
                    wk.shift_is_pressed = False

                altgr_down = not force_all and bool(user32.GetAsyncKeyState(0xA5) & 0x8000)
                if not altgr_down:
                    wk.altgr_is_pressed = False
                    wk.ignore_next_right_alt = False

            if pressed is None:
                return

            for sc, ev in list(pressed.items()):
                if force_all or not _is_scan_code_physically_pressed(sc, ev):
                    pressed.pop(sc, None)
                    if logical is not None:
                        logical.pop(sc, None)
                    if listener is not None:
                        if hasattr(listener, "active_modifiers"):
                            listener.active_modifiers.discard(sc)
                        if hasattr(listener, "modifier_states"):
                            listener.modifier_states.pop(sc, None)
                    removed += 1

            if force_all and listener is not None:
                if hasattr(listener, "active_modifiers"):
                    listener.active_modifiers.clear()
                if hasattr(listener, "modifier_states"):
                    listener.modifier_states.clear()
                if logical is not None:
                    logical.clear()

        if lock is not None:
            with lock:
                _do_purge()
        else:
            _do_purge()
    except Exception:
        pass
    return removed


def _harden_keyboard_backend() -> None:
    """
    Corrige dos defectos internos de la librería `keyboard` en Windows:
    1) `keyboard._winkeyboard.listen` pasa un puntero NULL `LPMSG()` a `GetMessageW` y usa
       una condición invertida (`while not GetMessage(...)`), lo que provoca un crash por
       Access Violation en el hilo del hook en cuanto recibe cualquier mensaje Win32.
    2) Antes de procesar cada `KEY_DOWN`, purga cualquier tecla fantasma en `_pressed_events`
       que ya no esté físicamente pulsada según `GetAsyncKeyState`.
    """
    global _kb_backend_hardened, _active_hhook, _active_hook_proc
    if _kb_backend_hardened or sys.platform != "win32":
        return

    try:
        import keyboard._winkeyboard as wk

        orig_set_hook = wk.SetWindowsHookEx

        def _tracked_set_hook(idHook, lpfn, hMod, dwThreadId):
            global _active_hhook, _active_hook_proc
            if _active_hhook:
                try:
                    wk.UnhookWindowsHookEx(_active_hhook)
                except Exception:
                    pass
                _active_hhook = None
            _active_hook_proc = lpfn
            h = orig_set_hook(idHook, lpfn, hMod, dwThreadId)
            _active_hhook = h
            return h

        def _safe_wk_listen(callback):
            global _active_hhook
            wk.prepare_intercept(callback)
            msg = ctypes.wintypes.MSG()
            lpmsg = ctypes.byref(msg)
            try:
                while wk.GetMessage(lpmsg, 0, 0, 0) > 0:
                    wk.TranslateMessage(lpmsg)
                    wk.DispatchMessage(lpmsg)
            finally:
                if _active_hhook:
                    try:
                        wk.UnhookWindowsHookEx(_active_hhook)
                    except Exception:
                        pass
                    _active_hhook = None

        wk.SetWindowsHookEx = _tracked_set_hook
        wk.listen = _safe_wk_listen

        listener = getattr(keyboard, "_listener", None)
        if listener is not None and hasattr(listener, "direct_callback"):
            orig_direct_callback = listener.direct_callback

            def _hardened_direct_callback(event):
                try:
                    if getattr(event, "event_type", None) == keyboard.KEY_DOWN:
                        _purge_stale_pressed_keys(force_all=False)
                except Exception:
                    pass
                return orig_direct_callback(event)

            listener.direct_callback = _hardened_direct_callback

        _kb_backend_hardened = True
    except Exception as e:
        print(f"[WARN] No se pudo aplicar blindaje al backend de teclado: {e}")


# ==========================================================
# BLOQUE: Interceptación de Progreso (PaddleOCR -> Splash)
# ==========================================================
class ProgressCapture:
    def __init__(self, splash, status_text, prog_start, prog_end):
        self.splash = splash
        self.status_text = status_text
        self.prog_start = prog_start
        self.prog_end = prog_end
        self._original = sys.stderr

    def write(self, text):
        self._original.write(text)
        try:
            match = re.search(r'(\d+)%\|', text)
            if match:
                pct = int(match.group(1)) / 100.0
                mapped = self.prog_start + (self.prog_end - self.prog_start) * pct
                name_match = re.search(r'(\w+\.tar|\w+\.zip|\w+_infer)', text)
                filename = f" — {name_match.group(1)}" if name_match else ""
                self.splash.set_status(f"{self.status_text}{filename} ({int(pct*100)}%)", mapped)
        except Exception:
            pass

    def flush(self):
        self._original.flush()

    def __enter__(self):
        sys.stderr = self
        return self

    def __exit__(self, *args):
        sys.stderr = self._original


class _Signals(QObject):
    area_selected = Signal(object)
    start_capture_s = Signal()
    open_preferences = Signal()
    open_about = Signal()
    model_download_finished = Signal(str)
    model_download_failed = Signal(str)
    language_changed = Signal(str)
    update_available = Signal(object)
    update_check_feedback = Signal(str, str)

    def __init__(self):
        super().__init__()


_LOCK_FILE_PATH = os.path.join(tempfile.gettempdir(), "ocr_translator_instance.lock")
_lock_file_handle = None


def acquire_single_instance_lock():
    global _lock_file_handle
    try:
        _lock_file_handle = open(_LOCK_FILE_PATH, "w")
        msvcrt.locking(_lock_file_handle.fileno(), msvcrt.LK_NBLCK, 1)
        _lock_file_handle.write(str(os.getpid()))
        _lock_file_handle.flush()
        return True
    except (IOError, OSError):
        if _lock_file_handle:
            _lock_file_handle.close()
            _lock_file_handle = None
        return False


def release_single_instance_lock():
    global _lock_file_handle
    if _lock_file_handle:
        try:
            msvcrt.locking(_lock_file_handle.fileno(), msvcrt.LK_UNLCK, 1)
            _lock_file_handle.close()
        except Exception:
            pass
        _lock_file_handle = None
    try:
        os.remove(_LOCK_FILE_PATH)
    except Exception:
        pass


class OCRTranslatorApp:

    def __init__(self):
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_USER_MODEL_ID)
        except Exception:
            pass

        self.qt_app = QApplication.instance() or QApplication(sys.argv)
        self.qt_app.setQuitOnLastWindowClosed(False)
        self._signals = _Signals()
        self._signals.area_selected.connect(self._run_result_window)
        self._signals.start_capture_s.connect(self._run_selection_window)
        self._signals.open_preferences.connect(self._run_preferences_window)
        self._signals.open_about.connect(self._run_about_window)
        self._signals.language_changed.connect(self._apply_language)
        self._signals.update_available.connect(self._show_update_dialog)
        self._signals.update_check_feedback.connect(self._show_update_feedback)
        icon_path = self.get_resource_path("resources/icon.ico")
        if os.path.exists(icon_path):
            self.qt_app.setWindowIcon(QIcon(icon_path))

        self.ocr_engine = None
        self.translator = None
        self.icon = None
        self.running = True
        self.capturing = False
        self._selection_active = False
        self._capturing_ts = 0.0
        self._reloading_ocr = False
        self._active_result = None
        self._prefs_window = None
        self._about_window = None
        self._update_dialog = None
        self._checking_updates = False
        self._splash = None
        self._hotkey_lock = threading.Lock()
        self._ocr_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="ocr_worker")
        self._current_language = "en"
        self._translator = None
        self._qt_translator = None
        self._apply_language(self._load_language())

        self._hotkey_watchdog = QTimer(self.qt_app)
        self._hotkey_watchdog.setInterval(15000)
        self._hotkey_watchdog.timeout.connect(self._check_hotkeys_health)

    def run(self):
        splash = SplashScreen()
        splash.show()
        self.qt_app.processEvents()
        self._install_keyboard_hook()
        self._hotkey_watchdog.start()

        def _worker():
            try:
                self._load_with_splash(splash)
            except Exception as e:
                print(f"[ERROR MAIN] {e}")
                splash.show_error(str(e))

        threading.Thread(target=_worker, daemon=True).start()
        self.qt_app.exec()

    # ==========================================================
    # BLOQUE: Carga Asíncrona y Calentamiento de Motores
    # ==========================================================
    def _load_with_splash(self, splash: SplashScreen):
        update_result = {"release": None}
        update_done = threading.Event()

        def _bg_update_check():
            try:
                update_result["release"] = check_for_updates()
            except Exception as e:
                print(f"[WARN] Update check failed: {e}")
            finally:
                update_done.set()

        threading.Thread(target=_bg_update_check, daemon=True).start()

        frames_dir = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "resources", "splash_frames"
        )
        if not os.path.isdir(frames_dir):
            splash.set_status(QCoreApplication.translate('Splash', 'Preparing resources...'), 0.05)
            icon_path = os.path.join(
                os.path.dirname(os.path.abspath(__file__)),
                "resources", "icon.ico"
            )
            if os.path.exists(icon_path):
                SplashScreen.prebuild_frames(icon_path, frames_dir)

        # ---------------------------------------------------------
        # COMPROBACIÓN DIRECTA EN main.py DE LA RUTA DE PADDLEX
        # ---------------------------------------------------------
        rec_model = OCREngine.get_rec_model_for_lang(get_translation_source())
        paddle_dir = Path.home() / ".paddlex" / "official_models"
        models_exist = (
            paddle_dir.exists() and 
            (paddle_dir / "PP-OCRv6_medium_det_onnx").is_dir() and 
            (paddle_dir / f"{rec_model}_onnx").is_dir()
        )

        if not models_exist:
            splash.set_download_mode()
            splash.set_status(QCoreApplication.translate('Splash', 'Downloading models...'), 0.10)
            splash.set_download_animation_enabled(True)

            with ProgressCapture(splash, QCoreApplication.translate('Splash', 'Downloading'), 0.10, 0.50):
                 self.ocr_engine = OCREngine()

            splash.set_download_animation_enabled(False)
            splash.set_status(QCoreApplication.translate('Splash', 'Models downloaded. Loading engine...'), 0.70)
        else:
            splash.set_status(QCoreApplication.translate('Splash', 'Loading OCR engine...'), 0.20)
            with ProgressCapture(splash, QCoreApplication.translate('Splash', 'Loading'), 0.20, 0.60):
                 self.ocr_engine = OCREngine()

        splash.set_status(QCoreApplication.translate('Splash', 'Warming up model...'), 0.75)
        self._warmup_ocr()

        splash.set_status(QCoreApplication.translate('Splash', 'Loading translator...'), 0.85)
        self.translator = Translator()

        self.setup_tray_icon()
        splash.set_status(QCoreApplication.translate('Splash', 'Ready') + f" v{APP_VERSION}", 0.90)

        print("[*] Presiona", hotkey_text, "para capturar y traducir")

        threading.Thread(target=self._run_tray, daemon=True).start()
        
        splash.set_status(QCoreApplication.translate('Splash', 'Ready to use.'), 1.0)
        splash.show_completion_button()

        def _notify_if_update():
            update_done.wait(timeout=10.0)
            rel = update_result.get("release")
            if rel is not None and self.running:
                self._signals.update_available.emit(rel)

        threading.Thread(target=_notify_if_update, daemon=True).start()

    def _run_tray(self):
        try:
            self.icon.run()
        except Exception as e:
            print(f"[ERROR TRAY] {e}")

    def _warmup_ocr(self):
        try:
            dummy = Image.new("RGB", (100, 30), color=(255, 255, 255))
            self.ocr_engine.extract_text(dummy)
            del dummy
        except Exception:
            pass

    # ==========================================================
    # BLOQUE: Atajos de Teclado (Hooks Globales)
    # ==========================================================
    def _install_keyboard_hook(self):
        _harden_keyboard_backend()
        self._register_hotkeys()

    def _safe_start_capture(self):
        """Wrapper que protege el hilo del listener de excepciones."""
        try:
            self.start_capture()
        except Exception as e:
            print(f"[ERROR HOTKEY CALLBACK] {type(e).__name__}: {e}")

    def _reinstall_native_hook_thread(self):
        """
        Detiene limpiamente el hilo de `WH_KEYBOARD_LL` (si existe) mediante `WM_QUIT`,
        desinstala el hook anterior e inicia un hilo de escucha nativo nuevo.
        """
        if sys.platform != "win32":
            return
        try:
            _harden_keyboard_backend()
            listener = getattr(keyboard, "_listener", None)
            if listener is None:
                return

            old_thread = getattr(listener, "listening_thread", None)
            if old_thread is not None and old_thread.is_alive() and old_thread.ident:
                ctypes.windll.user32.PostThreadMessageW(int(old_thread.ident), 0x0012, 0, 0)
                old_thread.join(timeout=0.5)

            with listener.lock:
                proc_thread = getattr(listener, "processing_thread", None)
                if proc_thread is None or not proc_thread.is_alive():
                    listener.processing_thread = threading.Thread(target=listener.process, daemon=True)
                    listener.processing_thread.start()

                listener.listening = True
                listener.listening_thread = threading.Thread(target=listener.listen, daemon=True)
                listener.listening_thread.start()
        except Exception as e:
            print(f"[WARN] No se pudo reinstalar el hilo nativo del hook: {e}")

    def restart_hotkeys(self, full_native_reset: bool = True):
        """
        Reinicia el estado interno de teclas presionadas, reinstala el hook nativo
        de Windows si `full_native_reset=True`, y vuelve a registrar todos los atajos.
        """
        if not self.running:
            return
        if not self._selection_active and self.capturing:
            self.capturing = False

        with self._hotkey_lock:
            _purge_stale_pressed_keys(force_all=True)
            if full_native_reset:
                self._reinstall_native_hook_thread()
            self._register_hotkeys()

    def _check_hotkeys_health(self):
        """
        Watchdog periódico:
        1) Libera `capturing` si quedó huérfano sin ventana de selección activa.
        2) Purga teclas/modificadores fantasma cuyo KEY_UP se haya perdido.
        3) Verifica que el hilo del hook nativo `WH_KEYBOARD_LL`, su cola de mensajes
           Win32 y la tabla de hotkeys sigan vivos; si no, los reinstala automáticamente.
        """
        if not self.running:
            return

        if self.capturing and not self._selection_active:
            if (time.monotonic() - self._capturing_ts) > 5.0:
                self.capturing = False

        _purge_stale_pressed_keys(force_all=False)

        needs_reset = False
        try:
            listener = getattr(keyboard, "_listener", None)
            if listener is None or not getattr(listener, "listening", False):
                needs_reset = True
            else:
                lt = getattr(listener, "listening_thread", None)
                pt = getattr(listener, "processing_thread", None)
                if lt is None or not lt.is_alive() or pt is None or not pt.is_alive():
                    needs_reset = True
                elif sys.platform == "win32":
                    if not _active_hhook:
                        needs_reset = True
                    elif lt.ident and not ctypes.windll.user32.PostThreadMessageW(int(lt.ident), 0x0000, 0, 0):
                        needs_reset = True

                nb_hk = getattr(listener, "nonblocking_hotkeys", None)
                b_hk = getattr(listener, "blocking_hotkeys", None)
                if not nb_hk and not b_hk:
                    needs_reset = True
        except Exception:
            needs_reset = True

        if needs_reset:
            print("[WARN] Watchdog detectó degradación del hook de teclado. Reiniciando...")
            self.restart_hotkeys(full_native_reset=True)

    def _register_hotkeys(self):
        global hotkey_text
        _harden_keyboard_backend()
        _purge_stale_pressed_keys(force_all=True)

        try:
            listener = getattr(keyboard, "_listener", None)
            if listener is not None and hasattr(listener, "blocking_hotkeys"):
                keyboard.unhook_all_hotkeys()
        except Exception as e:
            print(f"[WARN] unhook_all_hotkeys falló: {e}")

        hotkeys_list = []
        try:
            hotkeys_list.extend(get_capture_hotkeys())
        except Exception as e:
            print(f"[WARN] get_capture_hotkeys falló: {e}")

        for getter in (get_capture_secondary_1, get_capture_secondary_2):
            try:
                val = getter()
                if val and val.strip():
                    hotkeys_list.append(val.strip())
            except Exception as e:
                print(f"[WARN] {getter.__name__} falló: {e}")

        seen = set()
        unique_hotkeys = []
        for hk in hotkeys_list:
            hk_clean = str(hk).strip()
            if hk_clean and hk_clean.lower() not in seen:
                seen.add(hk_clean.lower())
                unique_hotkeys.append(hk_clean)

        registered = []
        for hotkey in unique_hotkeys:
            try:
                keyboard.add_hotkey(hotkey, self._safe_start_capture)
                registered.append(hotkey)
            except Exception as e:
                print(f"[ERROR] No se pudo registrar '{hotkey}': {e}")

        try:
            primary_hks = get_capture_hotkeys()
            if primary_hks:
                hotkey_text = ", ".join(primary_hks)
            if self.icon:
                self.icon.title = f"OCR Translator - {hotkey_text}"
                self.icon.update_menu()
        except Exception:
            pass

        print(f"[OK] Hotkeys registrados: {', '.join(registered) if registered else 'ninguno'}")

    # ==========================================================
    # BLOQUE: Flujo de Captura y Procesamiento de Resultados
    # ==========================================================
    def start_capture(self):
        if (
            not self.running
            or self.capturing
            or self._reloading_ocr
            or self._prefs_window is not None
            or self.ocr_engine is None
        ):
            return
        self.capturing = True
        self._capturing_ts = time.monotonic()
        self._signals.start_capture_s.emit()

    def _run_selection_window(self):
        self._selection_active = True
        self.capturing = True
        self._capturing_ts = time.monotonic()
        try:
            capture_selection(self.on_area_selected)
        except Exception as e:
            print(f"[ERROR SelectionWindow] {type(e).__name__}: {e}")
        finally:
            self._selection_active = False
            self.capturing = False
            _purge_stale_pressed_keys(force_all=False)

    def on_area_selected(self, x1, y1, x2, y2, cropped_image):
        if cropped_image.width < 10 or cropped_image.height < 10:
            try:
                cropped_image.close()
            except Exception:
                pass
            return
        self._signals.area_selected.emit(cropped_image)

    def _run_result_window(self, cropped_image):
        if self._active_result and not self._active_result.is_closed:
            self._active_result.close()
            self._active_result = None

        result_window = UnifiedResultWindow()
        self._active_result = result_window
        result_window.show_loading()

        def process():
            try:
                result_window.update_status(QCoreApplication.translate('Result', 'Extracting text...'))
                original_text, blocks = self.ocr_engine.extract_text_with_boxes(cropped_image, save_debug=False)

                if not original_text:
                    result_window.update_status(QCoreApplication.translate('Result', 'No text detected'))
                    try:
                        cropped_image.close()
                    except Exception:
                        pass
                    result_window.close_after(2000)
                    return

                original_text = '\n'.join(
                    line for line in original_text.split('\n') if line.strip()
                )
                result_window.update_status(
                    QCoreApplication.translate('Result', 'Translating (%1 characters)...')
                    .replace('%1', str(len(original_text)))
                )
                translated_text = self.translator.translate(
                    original_text,
                    source=get_translation_source(),
                    target=get_translation_target(),
                    max_chars=get_translation_max_chars(),
                )
                result_window.show_result(translated_text, cropped_image, blocks)

            except Exception as e:
                print(f"[ERROR] {type(e).__name__}: {e}")
                try:
                    cropped_image.close()
                except Exception:
                    pass
                result_window.close_after(3000)
            finally:
                gc.collect()

        self.capturing = False
        self._ocr_executor.submit(process)
        result_window.run()

    def on_quit(self, icon, item):
        self.running = False
        try:
            if self.ocr_engine:
                self.ocr_engine.release_engine()
        except Exception:
            pass

        def _force_exit():
            import time
            time.sleep(1)
            release_single_instance_lock()
            os._exit(0)

        threading.Thread(target=_force_exit, daemon=True).start()
        try:
            keyboard.unhook_all_hotkeys()
        except Exception:
            pass
        try:
            icon.stop()
        except Exception:
            pass
        release_single_instance_lock()
        QTimer.singleShot(100, lambda: os._exit(0))

    def on_capture(self, icon, item):
        self.start_capture()

    def on_restart_hotkeys(self, icon, item):
        self.restart_hotkeys(full_native_reset=True)

    def on_about(self, icon, item):
        self._signals.open_about.emit()

    def on_check_updates(self, icon, item):
        if self._checking_updates:
            return
        self._checking_updates = True

        def _worker():
            try:
                release = check_for_updates()
                if release is not None:
                    self._signals.update_available.emit(release)
                else:
                    self._signals.update_check_feedback.emit(
                        QCoreApplication.translate("Updater", "Up to date"),
                        QCoreApplication.translate(
                            "Updater",
                            "You are already using the latest version (v%1).",
                        ).replace("%1", APP_VERSION),
                    )
            except Exception as e:
                self._signals.update_check_feedback.emit(
                    QCoreApplication.translate("Updater", "Update check failed"),
                    str(e),
                )
            finally:
                self._checking_updates = False

        threading.Thread(target=_worker, daemon=True).start()

    def _show_update_dialog(self, release_info):
        if self._update_dialog is not None:
            try:
                if self._update_dialog.isVisible():
                    self._update_dialog.raise_()
                    self._update_dialog.activateWindow()
                    return
            except Exception:
                self._update_dialog = None

        dlg = UpdateDialog(
            release_info,
            on_apply_and_exit=self._shutdown_for_update,
            translator=self.translator,
            target_lang=self._current_language,
        )
        dlg.destroyed.connect(lambda *_: setattr(self, "_update_dialog", None))
        self._update_dialog = dlg
        dlg.show()
        dlg.raise_()
        dlg.activateWindow()

    def _show_update_feedback(self, title: str, message: str):
        box = QMessageBox()
        box.setIcon(QMessageBox.Information)
        box.setWindowTitle(title)
        box.setText(message)
        box.setAttribute(Qt.WA_QuitOnClose, False)
        box.exec()

    def _shutdown_for_update(self):
        self.running = False

        def _force_exit():
            time.sleep(1.0)
            release_single_instance_lock()
            os._exit(0)

        threading.Thread(target=_force_exit, daemon=True).start()
        try:
            if self.ocr_engine:
                self.ocr_engine.release_engine()
        except Exception:
            pass
        try:
            keyboard.unhook_all_hotkeys()
        except Exception:
            pass
        try:
            if self.icon:
                self.icon.stop()
        except Exception:
            pass
        release_single_instance_lock()
        QTimer.singleShot(100, lambda: os._exit(0))

    def on_preferences(self, icon, item):
        if self.capturing and not self._selection_active:
            self.capturing = False
        self._signals.open_preferences.emit()

    # ==========================================================
    # BLOQUE: Sistema de Idiomas (QTranslator + QSettings)
    # ==========================================================
    _AVAILABLE_LANGS = {
        "en":    "English",
        "es":    "Español",
        "pt":    "Português",
        "fr":    "Français",
        "de":    "Deutsch",
        "it":    "Italiano",
        "ja":    "日本語",
        "ko":    "한국어",
        "zhcn": "中文 (简体)",
        "ru":    "Русский",
    }

    def _load_language(self):
        settings = QSettings("ZProjects", "OCR Translator")
        lang = settings.value("Language", "en", type=str)
        return lang if lang in self._AVAILABLE_LANGS else "en"

    def _save_language(self, lang_code):
        settings = QSettings("ZProjects", "OCR Translator")
        settings.setValue("Language", lang_code)

    def _apply_language(self, lang_code):
        if lang_code not in self._AVAILABLE_LANGS:
            return
        self._current_language = lang_code
        self._save_language(lang_code)

        if self._translator:
            self.qt_app.removeTranslator(self._translator)
        self._translator = QTranslator(self.qt_app)
        translations_dir = self.get_resource_path("translations")
        if self._translator.load(f"ocr_translator_{lang_code}", translations_dir):
            self.qt_app.installTranslator(self._translator)

        if self._qt_translator:
            self.qt_app.removeTranslator(self._qt_translator)
        self._qt_translator = QTranslator(self.qt_app)
        qt_path = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
        if self._qt_translator.load(QLocale(lang_code), "qtbase", "_", qt_path):
            self.qt_app.installTranslator(self._qt_translator)

        if self.icon:
            self.icon.update_menu()

    def _build_language_menu(self):
        items = []
        for code, name in self._AVAILABLE_LANGS.items():
            items.append(pystray.MenuItem(
                name,
                lambda icon, *, c=code: self._signals.language_changed.emit(c),
                radio=True,
                checked=lambda i, c=code: self._current_language == c,
            ))
        return pystray.Menu(*items)

    def setup_tray_icon(self):
        image = self._create_tray_image()
        menu = pystray.Menu(
            pystray.MenuItem(
                lambda i: QCoreApplication.translate('Tray', 'Capture and Translate') + f" {hotkey_text}",
                self.on_capture,
                default=True,
            ),
            pystray.MenuItem(
                lambda i: QCoreApplication.translate('Tray', 'Restart hotkeys'),
                self.on_restart_hotkeys,
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(
                lambda i: QCoreApplication.translate('Tray', 'Language'),
                self._build_language_menu(),
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(lambda i: QCoreApplication.translate('Tray', 'Preferences'), self.on_preferences),
            pystray.MenuItem(lambda i: QCoreApplication.translate('Tray', 'Check for updates'), self.on_check_updates),
            pystray.MenuItem(lambda i: QCoreApplication.translate('Tray', 'About'), self.on_about),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(lambda i: QCoreApplication.translate('Tray', 'Quit'), self.on_quit),
        )
        self.icon = pystray.Icon(TRAY_NAME, image, f"OCR Translator - {hotkey_text}", menu)

    def _create_tray_image(self):
        icon_path = self.get_resource_path('resources/icon.ico')
        if os.path.exists(icon_path):
            try:
                return Image.open(icon_path).resize((64, 64), Image.Resampling.LANCZOS)
            except Exception:
                pass
        from PIL import ImageDraw
        image = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        draw.ellipse([4, 4, 60, 60], fill=(0, 120, 212, 255))
        draw.text((22, 18), "T", fill=(255, 255, 255, 255))
        return image

    # ==========================================================
    # BLOQUE: Diálogos (Preferencias, Acerca de, y Descarga de Modelos)
    # ==========================================================
    def _run_about_window(self):
        if self._about_window is not None:
            try:
                if self._about_window.isVisible():
                    self._about_window.raise_()
                    self._about_window.activateWindow()
                    return
            except Exception:
                self._about_window = None

        dlg = QDialog()
        dlg.setWindowTitle(QCoreApplication.translate('About', 'About OCR Translator'))
        dlg.setAttribute(Qt.WA_DeleteOnClose, True)
        dlg.setAttribute(Qt.WA_QuitOnClose, False)
        dlg.setWindowFlags(Qt.Window)
        dlg.setMinimumWidth(320)

        layout = QVBoxLayout(dlg)
        label = QLabel(QCoreApplication.translate('About',
            'OCR Translator\nVersion %1\nCopyright (C) 2026 ZProjects\n'
            'Licensed under GPLv3.'
        ).replace('%1', APP_VERSION))
        label.setWordWrap(True)
        layout.addWidget(label)

        dlg.destroyed.connect(lambda: setattr(self, '_about_window', None))
        self._about_window = dlg
        dlg.show()
        dlg.raise_()
        dlg.activateWindow()

    def _reload_ocr_with_splash(self, source_lang: str) -> None:
        self._reloading_ocr = True
        splash = SplashScreen()
        self._splash = splash
        splash.destroyed.connect(lambda *_: setattr(self, "_splash", None))
        splash.show()

        def _worker():
            try:
                rec_model = OCREngine.get_rec_model_for_lang(source_lang)
                paddle_dir = Path.home() / ".paddlex" / "official_models"
                models_exist = (
                    paddle_dir.exists() and
                    (paddle_dir / "PP-OCRv6_medium_det_onnx").is_dir() and
                    (paddle_dir / f"{rec_model}_onnx").is_dir()
                )

                if not models_exist:
                    splash.set_download_mode()
                    splash.set_status(QCoreApplication.translate('Splash', 'Downloading models...'), 0.10)
                    splash.set_download_animation_enabled(True)
                    with ProgressCapture(splash, QCoreApplication.translate('Splash', 'Downloading'), 0.10, 0.55):
                        self.ocr_engine.reload_for_source(source_lang)
                    splash.set_download_animation_enabled(False)
                    splash.set_status(QCoreApplication.translate('Splash', 'Models downloaded. Loading engine...'), 0.70)
                else:
                    splash.set_status(QCoreApplication.translate('Splash', 'Loading OCR engine...'), 0.20)
                    with ProgressCapture(splash, QCoreApplication.translate('Splash', 'Loading'), 0.20, 0.65):
                        self.ocr_engine.reload_for_source(source_lang)

                splash.set_status(QCoreApplication.translate('Splash', 'Warming up model...'), 0.80)
                self._warmup_ocr()

                splash.set_status(QCoreApplication.translate('Splash', 'Ready to use.'), 1.0)
                splash.show_completion_button()
            except Exception as e:
                print(f"[ERROR RELOAD OCR] {e}")
                splash.show_error(str(e))
            finally:
                self._reloading_ocr = False

        threading.Thread(target=_worker, daemon=True).start()

    def _run_preferences_window(self):
        if self._prefs_window is not None:
            try:
                self._prefs_window.raise_()
                self._prefs_window.activateWindow()
                return
            except RuntimeError:
                self._prefs_window = None
            except Exception:
                self._prefs_window = None

        win = PreferencesWindow()
        self._prefs_window = win

        def _on_saved():
            new_source = get_translation_source()
            if self.ocr_engine is not None:
                new_rec_model = OCREngine.get_rec_model_for_lang(new_source)
                if new_rec_model != self.ocr_engine.current_rec_model:
                    QTimer.singleShot(0, lambda lang=new_source: self._reload_ocr_with_splash(lang))

        def _on_destroyed(*_):
            self._prefs_window = None
            try:
                self.restart_hotkeys(full_native_reset=False)
            except Exception:
                pass

        win.saved.connect(_on_saved)
        win.destroyed.connect(_on_destroyed)

        win.show()
        win.raise_()
        win.activateWindow()

    def get_resource_path(self, relative_path):
        try:
            base_path = sys._MEIPASS
        except Exception:
            base_path = os.path.abspath(".")
        return os.path.join(base_path, relative_path)


if __name__ == "__main__":
    if not acquire_single_instance_lock():
        sys.exit(0)
    try:
        app = OCRTranslatorApp()
        app.run()
    finally:
        release_single_instance_lock()
