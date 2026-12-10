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
"""Standalone updater executable (OCR_Translator_Updater.exe) built with --onefile."""
from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes
import os
import shutil
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import zipfile
import tkinter as tk
from tkinter import ttk


UPDATER_EXE_NAME = "OCR_Translator_Updater.exe"

_STRINGS: dict[str, dict[str, str]] = {
    "en": {
        "title": "OCR Translator Updater",
        "updating_to": "Updating to v{ver}",
        "closing": "Closing OCR Translator...",
        "downloading": "Downloading update...",
        "dl_detail": "{dl:.1f} MB / {tot:.1f} MB  •  {spd:.2f} MB/s  •  {pct}%",
        "dl_detail_unk": "{dl:.1f} MB  •  {spd:.2f} MB/s",
        "extracting": "Extracting files...",
        "ext_detail": "File {cur} of {tot}  •  {pct}%",
        "installing": "Installing update...",
        "inst_detail": "Replacing application files safely...",
        "launching": "Starting OCR Translator...",
        "launch_detail": "Waiting for the application window to open...",
        "done": "Update completed!",
        "cancel": "Cancel",
        "cancelling": "Cancelling...",
        "close": "Close",
        "cancelled": "Update cancelled.",
        "error": "Update failed: {err}",
    },
    "es": {
        "title": "Actualizador de OCR Translator",
        "updating_to": "Actualizando a v{ver}",
        "closing": "Cerrando OCR Translator...",
        "downloading": "Descargando actualización...",
        "dl_detail": "{dl:.1f} MB / {tot:.1f} MB  •  {spd:.2f} MB/s  •  {pct}%",
        "dl_detail_unk": "{dl:.1f} MB  •  {spd:.2f} MB/s",
        "extracting": "Extrayendo archivos...",
        "ext_detail": "Archivo {cur} de {tot}  •  {pct}%",
        "installing": "Instalando actualización...",
        "inst_detail": "Reemplazando archivos de la aplicación...",
        "launching": "Iniciando OCR Translator...",
        "launch_detail": "Esperando a que se abra la ventana del programa...",
        "done": "¡Actualización completada!",
        "cancel": "Cancelar",
        "cancelling": "Cancelando...",
        "close": "Cerrar",
        "cancelled": "Actualización cancelada.",
        "error": "Error al actualizar: {err}",
    },
    "pt": {
        "title": "Atualizador do OCR Translator",
        "updating_to": "Atualizando para v{ver}",
        "closing": "Fechando o OCR Translator...",
        "downloading": "Baixando atualização...",
        "dl_detail": "{dl:.1f} MB / {tot:.1f} MB  •  {spd:.2f} MB/s  •  {pct}%",
        "dl_detail_unk": "{dl:.1f} MB  •  {spd:.2f} MB/s",
        "extracting": "Extraindo arquivos...",
        "ext_detail": "Arquivo {cur} de {tot}  •  {pct}%",
        "installing": "Instalando atualização...",
        "inst_detail": "Substituindo arquivos do aplicativo...",
        "launching": "Iniciando OCR Translator...",
        "launch_detail": "Aguardando a janela do aplicativo abrir...",
        "done": "Atualização concluída!",
        "cancel": "Cancelar",
        "cancelling": "Cancelando...",
        "close": "Fechar",
        "cancelled": "Atualização cancelada.",
        "error": "Falha na atualização: {err}",
    },
    "fr": {
        "title": "Mise à jour d'OCR Translator",
        "updating_to": "Mise à jour vers v{ver}",
        "closing": "Fermeture d'OCR Translator...",
        "downloading": "Téléchargement de la mise à jour...",
        "dl_detail": "{dl:.1f} Mo / {tot:.1f} Mo  •  {spd:.2f} Mo/s  •  {pct}%",
        "dl_detail_unk": "{dl:.1f} Mo  •  {spd:.2f} Mo/s",
        "extracting": "Extraction des fichiers...",
        "ext_detail": "Fichier {cur} sur {tot}  •  {pct}%",
        "installing": "Installation de la mise à jour...",
        "inst_detail": "Remplacement des fichiers de l'application...",
        "launching": "Démarrage d'OCR Translator...",
        "launch_detail": "En attente de l'ouverture de la fenêtre...",
        "done": "Mise à jour terminée !",
        "cancel": "Annuler",
        "cancelling": "Annulation...",
        "close": "Fermer",
        "cancelled": "Mise à jour annulée.",
        "error": "Échec de la mise à jour : {err}",
    },
    "de": {
        "title": "OCR Translator Updater",
        "updating_to": "Aktualisierung auf v{ver}",
        "closing": "OCR Translator wird geschlossen...",
        "downloading": "Update wird heruntergeladen...",
        "dl_detail": "{dl:.1f} MB / {tot:.1f} MB  •  {spd:.2f} MB/s  •  {pct}%",
        "dl_detail_unk": "{dl:.1f} MB  •  {spd:.2f} MB/s",
        "extracting": "Dateien werden entpackt...",
        "ext_detail": "Datei {cur} von {tot}  •  {pct}%",
        "installing": "Update wird installiert...",
        "inst_detail": "Anwendungsdateien werden ersetzt...",
        "launching": "OCR Translator wird gestartet...",
        "launch_detail": "Warten auf das Anwendungsfenster...",
        "done": "Update abgeschlossen!",
        "cancel": "Abbrechen",
        "cancelling": "Wird abgebrochen...",
        "close": "Schließen",
        "cancelled": "Update abgebrochen.",
        "error": "Update fehlgeschlagen: {err}",
    },
    "it": {
        "title": "Aggiornamento OCR Translator",
        "updating_to": "Aggiornamento a v{ver}",
        "closing": "Chiusura di OCR Translator...",
        "downloading": "Download dell'aggiornamento...",
        "dl_detail": "{dl:.1f} MB / {tot:.1f} MB  •  {spd:.2f} MB/s  •  {pct}%",
        "dl_detail_unk": "{dl:.1f} MB  •  {spd:.2f} MB/s",
        "extracting": "Estrazione dei file...",
        "ext_detail": "File {cur} di {tot}  •  {pct}%",
        "installing": "Installazione dell'aggiornamento...",
        "inst_detail": "Sostituzione dei file dell'applicazione...",
        "launching": "Avvio di OCR Translator...",
        "launch_detail": "In attesa dell'apertura della finestra...",
        "done": "Aggiornamento completato!",
        "cancel": "Annulla",
        "cancelling": "Annullamento...",
        "close": "Chiudi",
        "cancelled": "Aggiornamento annullato.",
        "error": "Aggiornamento non riuscito: {err}",
    },
    "ja": {
        "title": "OCR Translator アップデーター",
        "updating_to": "v{ver} に更新中",
        "closing": "OCR Translator を終了しています...",
        "downloading": "アップデートをダウンロード中...",
        "dl_detail": "{dl:.1f} MB / {tot:.1f} MB  •  {spd:.2f} MB/s  •  {pct}%",
        "dl_detail_unk": "{dl:.1f} MB  •  {spd:.2f} MB/s",
        "extracting": "ファイルを展開中...",
        "ext_detail": "ファイル {cur} / {tot}  •  {pct}%",
        "installing": "アップデートをインストール中...",
        "inst_detail": "アプリケーションファイルを置き換えています...",
        "launching": "OCR Translator を起動中...",
        "launch_detail": "アプリケーションウィンドウが開くのを待っています...",
        "done": "アップデートが完了しました！",
        "cancel": "キャンセル",
        "cancelling": "キャンセル中...",
        "close": "閉じる",
        "cancelled": "アップデートがキャンセルされました。",
        "error": "アップデートに失敗しました: {err}",
    },
    "ko": {
        "title": "OCR Translator 업데이터",
        "updating_to": "v{ver}로 업데이트 중",
        "closing": "OCR Translator 종료 중...",
        "downloading": "업데이트 다운로드 중...",
        "dl_detail": "{dl:.1f} MB / {tot:.1f} MB  •  {spd:.2f} MB/s  •  {pct}%",
        "dl_detail_unk": "{dl:.1f} MB  •  {spd:.2f} MB/s",
        "extracting": "파일 압축 해제 중...",
        "ext_detail": "파일 {cur} / {tot}  •  {pct}%",
        "installing": "업데이트 설치 중...",
        "inst_detail": "애플리케이션 파일을 교체하는 중...",
        "launching": "OCR Translator 시작 중...",
        "launch_detail": "애플리케이션 창이 열릴 때까지 기다리는 중...",
        "done": "업데이트가 완료되었습니다!",
        "cancel": "취소",
        "cancelling": "취소 중...",
        "close": "닫기",
        "cancelled": "업데이트가 취소되었습니다.",
        "error": "업데이트 실패: {err}",
    },
    "zhcn": {
        "title": "OCR Translator 更新程序",
        "updating_to": "正在更新到 v{ver}",
        "closing": "正在关闭 OCR Translator...",
        "downloading": "正在下载更新...",
        "dl_detail": "{dl:.1f} MB / {tot:.1f} MB  •  {spd:.2f} MB/s  •  {pct}%",
        "dl_detail_unk": "{dl:.1f} MB  •  {spd:.2f} MB/s",
        "extracting": "正在解压文件...",
        "ext_detail": "文件 {cur} / {tot}  •  {pct}%",
        "installing": "正在安装更新...",
        "inst_detail": "正在安全替换应用程序文件...",
        "launching": "正在启动 OCR Translator...",
        "launch_detail": "正在等待应用程序窗口打开...",
        "done": "更新完成！",
        "cancel": "取消",
        "cancelling": "正在取消...",
        "close": "关闭",
        "cancelled": "已取消更新。",
        "error": "更新失败：{err}",
    },
    "ru": {
        "title": "Обновление OCR Translator",
        "updating_to": "Обновление до v{ver}",
        "closing": "Закрытие OCR Translator...",
        "downloading": "Загрузка обновления...",
        "dl_detail": "{dl:.1f} МБ / {tot:.1f} МБ  •  {spd:.2f} МБ/с  •  {pct}%",
        "dl_detail_unk": "{dl:.1f} МБ  •  {spd:.2f} МБ/с",
        "extracting": "Распаковка файлов...",
        "ext_detail": "Файл {cur} из {tot}  •  {pct}%",
        "installing": "Установка обновления...",
        "inst_detail": "Безопасная замена файлов приложения...",
        "launching": "Запуск OCR Translator...",
        "launch_detail": "Ожидание открытия окна приложения...",
        "done": "Обновление завершено!",
        "cancel": "Отмена",
        "cancelling": "Отмена...",
        "close": "Закрыть",
        "cancelled": "Обновление отменено.",
        "error": "Ошибка обновления: {err}",
    },
}


def _get_strings(lang: str) -> dict[str, str]:
    code = (lang or "en").strip().lower()
    if code in ("zh-cn", "zh_cn"):
        code = "zhcn"
    return _STRINGS.get(code, _STRINGS["en"])


def _resource_path(rel_path: str) -> str:
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel_path)


def _is_pid_running(pid: int) -> bool:
    if pid <= 0 or sys.platform != "win32":
        return False
    SYNCHRONIZE = 0x00100000
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    STILL_ACTIVE = 259
    handle = ctypes.windll.kernel32.OpenProcess(
        SYNCHRONIZE | PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid)
    )
    if not handle:
        return False
    try:
        exit_code = ctypes.wintypes.DWORD()
        if ctypes.windll.kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code)):
            return exit_code.value == STILL_ACTIVE
        return False
    finally:
        ctypes.windll.kernel32.CloseHandle(handle)


def _terminate_pid(pid: int) -> None:
    if pid <= 0 or sys.platform != "win32":
        return
    PROCESS_TERMINATE = 0x0001
    handle = ctypes.windll.kernel32.OpenProcess(PROCESS_TERMINATE, False, int(pid))
    if handle:
        try:
            ctypes.windll.kernel32.TerminateProcess(handle, 1)
        finally:
            ctypes.windll.kernel32.CloseHandle(handle)


def _has_visible_window(pid: int) -> bool:
    """Return True if the given process has at least one visible top-level window."""
    if pid <= 0 or sys.platform != "win32":
        return False
    user32 = ctypes.windll.user32
    found = [False]

    EnumWindowsProc = ctypes.WINFUNCTYPE(
        ctypes.c_bool, ctypes.wintypes.HWND, ctypes.wintypes.LPARAM
    )

    def _callback(hwnd, lparam):
        if not user32.IsWindowVisible(hwnd):
            return True
        win_pid = ctypes.wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(win_pid))
        if win_pid.value == pid:
            rect = ctypes.wintypes.RECT()
            if user32.GetWindowRect(hwnd, ctypes.byref(rect)):
                w = rect.right - rect.left
                h = rect.bottom - rect.top
                if w >= 50 and h >= 50:
                    found[0] = True
                    return False
        return True

    user32.EnumWindows(EnumWindowsProc(_callback), 0)
    return found[0]


def _create_work_dir(base_dir: str, prefix: str) -> str:
    attempt = 1
    while True:
        candidate = os.path.join(base_dir, f"{prefix}{attempt}")
        attempt += 1
        if not os.path.exists(candidate):
            os.makedirs(candidate, exist_ok=False)
            return candidate


def _move_with_retry(src: str, dst: str, retries: int = 10, delay: float = 0.4) -> None:
    last_err: Exception | None = None
    for _ in range(retries):
        try:
            os.replace(src, dst) if os.path.isfile(src) else os.rename(src, dst)
            return
        except OSError as e:
            last_err = e
            time.sleep(delay)
    raise OSError(f"Could not move '{src}' -> '{dst}': {last_err}")


def _try_restore(src: str, dst: str) -> bool:
    try:
        if os.path.exists(src):
            os.replace(src, dst) if os.path.isfile(src) else os.rename(src, dst)
        return True
    except OSError:
        return False


def _find_payload_root(extract_dir: str, exe_name: str) -> str:
    if os.path.isfile(os.path.join(extract_dir, exe_name)):
        return extract_dir
    top_dirs = [
        os.path.join(extract_dir, d)
        for d in os.listdir(extract_dir)
        if os.path.isdir(os.path.join(extract_dir, d))
    ]
    if len(top_dirs) == 1 and os.path.isfile(os.path.join(top_dirs[0], exe_name)):
        return top_dirs[0]
    for d in top_dirs:
        if os.path.isfile(os.path.join(d, exe_name)):
            return d
    raise RuntimeError(f"ZIP archive does not contain {exe_name}.")


def replace_payload_atomic(install_dir: str, payload_dir: str, exe_name: str) -> None:
    """Atomic swap with backup & rollback, matching Inno Setup's ReplacePayload."""
    stage_exe = os.path.join(payload_dir, exe_name)
    stage_internal = os.path.join(payload_dir, "_internal")
    stage_updater = os.path.join(payload_dir, UPDATER_EXE_NAME)

    if not os.path.isfile(stage_exe) or not os.path.isdir(stage_internal):
        raise RuntimeError(f"Update package is missing {exe_name} or _internal folder.")

    app_exe = os.path.join(install_dir, exe_name)
    app_internal = os.path.join(install_dir, "_internal")
    app_updater = os.path.join(install_dir, UPDATER_EXE_NAME)

    backup_dir = _create_work_dir(install_dir, ".ocr-update-backup-")
    backup_exe = os.path.join(backup_dir, exe_name)
    backup_internal = os.path.join(backup_dir, "_internal")
    backup_updater = os.path.join(backup_dir, UPDATER_EXE_NAME)

    old_exe_moved = False
    old_internal_moved = False
    old_updater_moved = False
    new_internal_moved = False
    new_updater_moved = False

    try:
        if os.path.isfile(app_exe):
            _move_with_retry(app_exe, backup_exe)
            old_exe_moved = True

        if os.path.isdir(app_internal):
            _move_with_retry(app_internal, backup_internal)
            old_internal_moved = True

        if os.path.isfile(stage_updater) and os.path.isfile(app_updater):
            _move_with_retry(app_updater, backup_updater)
            old_updater_moved = True

        _move_with_retry(stage_internal, app_internal)
        new_internal_moved = True

        if os.path.isfile(stage_updater):
            _move_with_retry(stage_updater, app_updater)
            new_updater_moved = True

        # Place new main executable last
        _move_with_retry(stage_exe, app_exe)
    except Exception as exc:
        if new_updater_moved:
            _try_restore(app_updater, stage_updater)
        if new_internal_moved:
            _try_restore(app_internal, stage_internal)
        if old_updater_moved:
            _try_restore(backup_updater, app_updater)
        if old_internal_moved:
            _try_restore(backup_internal, app_internal)
        if old_exe_moved:
            _try_restore(backup_exe, app_exe)
        shutil.rmtree(backup_dir, ignore_errors=True)
        raise exc

    shutil.rmtree(backup_dir, ignore_errors=True)


class UpdaterWindow:
    """Compact dark-themed tkinter progress window for updating OCR Translator."""

    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self.s = _get_strings(args.lang)
        self._cancel_event = threading.Event()
        self._can_cancel = True
        self._finished = False

        self.root = tk.Tk()
        self.root.title(self.s["title"])
        self.root.configure(bg="#2b2b2b")
        self.root.resizable(False, False)
        self.root.protocol("WM_DELETE_WINDOW", self._on_window_close)

        icon_file = _resource_path(os.path.join("resources", "icon.ico"))
        if os.path.isfile(icon_file):
            try:
                self.root.iconbitmap(icon_file)
            except Exception:
                pass

        w, h = 440, 210
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        self.root.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")

        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure(
            "Blue.Horizontal.TProgressbar",
            troughcolor="#1e1e1e",
            background="#0078d4",
            bordercolor="#3c3c3c",
            lightcolor="#0078d4",
            darkcolor="#0078d4",
            thickness=14,
        )

        container = tk.Frame(self.root, bg="#2b2b2b", padx=22, pady=18)
        container.pack(fill="both", expand=True)

        tk.Label(
            container,
            text=self.s["title"],
            fg="#ffffff",
            bg="#2b2b2b",
            font=("Segoe UI", 13, "bold"),
            anchor="w",
        ).pack(fill="x")

        tk.Label(
            container,
            text=self.s["updating_to"].format(ver=args.version),
            fg="#a8a8a8",
            bg="#2b2b2b",
            font=("Segoe UI", 9),
            anchor="w",
        ).pack(fill="x", pady=(2, 14))

        self.lbl_status = tk.Label(
            container,
            text=self.s["closing"],
            fg="#ffffff",
            bg="#2b2b2b",
            font=("Segoe UI", 10),
            anchor="w",
        )
        self.lbl_status.pack(fill="x")

        self.progress = ttk.Progressbar(
            container,
            style="Blue.Horizontal.TProgressbar",
            orient="horizontal",
            mode="indeterminate",
            maximum=100,
        )
        self.progress.pack(fill="x", pady=(8, 6))
        self.progress.start(12)

        self.lbl_detail = tk.Label(
            container,
            text="",
            fg="#c8c8c8",
            bg="#2b2b2b",
            font=("Segoe UI", 9),
            anchor="w",
            wraplength=396,
            justify="left",
        )
        self.lbl_detail.pack(fill="x")

        btn_frame = tk.Frame(container, bg="#2b2b2b")
        btn_frame.pack(fill="x", side="bottom", pady=(10, 0))

        self.btn_action = tk.Button(
            btn_frame,
            text=self.s["cancel"],
            command=self._on_action_clicked,
            bg="#3a3a3a",
            fg="#ffffff",
            activebackground="#4a4a4a",
            activeforeground="#ffffff",
            relief="flat",
            bd=0,
            padx=16,
            pady=5,
            font=("Segoe UI", 9),
            cursor="hand2",
        )
        self.btn_action.pack(side="right")

    def _ui(self, fn, *args, **kwargs) -> None:
        try:
            self.root.after(0, lambda: fn(*args, **kwargs))
        except Exception:
            pass

    def _set_status(self, status: str, detail: str = "") -> None:
        self.lbl_status.config(text=status)
        self.lbl_detail.config(text=detail)

    def _set_progress(self, value: float | None) -> None:
        if value is None:
            if str(self.progress["mode"]) != "indeterminate":
                self.progress.config(mode="indeterminate")
                self.progress.start(12)
        else:
            if str(self.progress["mode"]) != "determinate":
                self.progress.stop()
                self.progress.config(mode="determinate")
            self.progress["value"] = max(0.0, min(100.0, value))

    def _set_cancel_enabled(self, enabled: bool) -> None:
        self._can_cancel = enabled
        self.btn_action.config(state="normal" if enabled else "disabled")

    def _show_error(self, message: str) -> None:
        self._finished = True
        self._can_cancel = False
        self.progress.stop()
        self.progress.config(mode="determinate", value=0)
        self.lbl_status.config(text=self.s["error"].format(err=""), fg="#ff6b6b")
        self.lbl_detail.config(text=message, fg="#f0c0c0")
        self.btn_action.config(text=self.s["close"], state="normal")

    def _on_action_clicked(self) -> None:
        if self._finished:
            self.root.destroy()
            return
        if self._can_cancel:
            self._cancel_event.set()
            self._set_cancel_enabled(False)
            self._set_status(self.s["cancelling"])

    def _on_window_close(self) -> None:
        if self._finished:
            self.root.destroy()
        elif self._can_cancel:
            self._on_action_clicked()

    def run(self) -> None:
        threading.Thread(target=self._worker, daemon=True).start()
        self.root.mainloop()

    def _worker(self) -> None:
        zip_path = os.path.join(
            tempfile.gettempdir(), f"ocr_translator_dl_{os.getpid()}.zip"
        )
        stage_dir: str | None = None
        try:
            # 1. Wait for main app to close
            self._ui(self._set_status, self.s["closing"], "")
            self._ui(self._set_progress, None)
            self._wait_for_old_process(self.args.pid)

            if self._cancel_event.is_set():
                self._ui(self._show_error, self.s["cancelled"])
                return

            # 2. Download portable ZIP with MB/s speed
            self._ui(self._set_status, self.s["downloading"], "")
            self._ui(self._set_progress, 0.0)
            self._download_zip(self.args.url, zip_path)

            if self._cancel_event.is_set():
                self._ui(self._show_error, self.s["cancelled"])
                return

            # 3. Extract ZIP into stage dir inside install_dir
            self._ui(self._set_cancel_enabled, False)
            self._ui(self._set_status, self.s["extracting"], "")
            self._ui(self._set_progress, 0.0)
            os.makedirs(self.args.install_dir, exist_ok=True)
            stage_dir = _create_work_dir(self.args.install_dir, ".ocr-update-stage-")
            payload_dir = self._extract_zip(zip_path, stage_dir)

            # 4. Atomic replacement with backup & rollback
            self._ui(self._set_status, self.s["installing"], self.s["inst_detail"])
            self._ui(self._set_progress, None)
            replace_payload_atomic(self.args.install_dir, payload_dir, self.args.exe_name)

            # Clean staging & zip before relaunch
            shutil.rmtree(stage_dir, ignore_errors=True)
            stage_dir = None
            try:
                if os.path.exists(zip_path):
                    os.remove(zip_path)
            except OSError:
                pass

            # 5. Relaunch OCR_Translator.exe and wait until its window is visible
            self._ui(self._set_status, self.s["launching"], self.s["launch_detail"])
            self._ui(self._set_progress, 100.0)
            exe_path = os.path.join(self.args.install_dir, self.args.exe_name)
            proc = subprocess.Popen(
                [exe_path],
                cwd=self.args.install_dir,
                close_fds=True,
            )

            deadline = time.monotonic() + 25.0
            while time.monotonic() < deadline:
                if proc.poll() is not None:
                    break
                if _has_visible_window(proc.pid):
                    time.sleep(0.3)
                    break
                time.sleep(0.2)

            self._finished = True
            self._ui(self.root.destroy)
        except InterruptedError:
            self._ui(self._show_error, self.s["cancelled"])
        except Exception as e:
            self._ui(self._show_error, str(e))
        finally:
            if stage_dir and os.path.isdir(stage_dir):
                shutil.rmtree(stage_dir, ignore_errors=True)
            try:
                if os.path.exists(zip_path):
                    os.remove(zip_path)
            except OSError:
                pass

    def _wait_for_old_process(self, old_pid: int) -> None:
        if old_pid > 0:
            deadline = time.monotonic() + 10.0
            while time.monotonic() < deadline and _is_pid_running(old_pid):
                if self._cancel_event.is_set():
                    return
                time.sleep(0.25)
            if _is_pid_running(old_pid):
                _terminate_pid(old_pid)
                time.sleep(0.5)

        lock_path = os.path.join(tempfile.gettempdir(), "ocr_translator_instance.lock")
        lock_deadline = time.monotonic() + 3.0
        while os.path.exists(lock_path) and time.monotonic() < lock_deadline:
            time.sleep(0.2)

    def _download_zip(self, url: str, dest_path: str) -> None:
        req = urllib.request.Request(
            url, headers={"User-Agent": "OCR-Translator-Updater/1.0"}
        )
        ctx = ssl.create_default_context()
        downloaded = 0
        last_ui_time = time.monotonic()
        last_bytes = 0
        speed_mbps = 0.0

        with urllib.request.urlopen(req, timeout=30.0, context=ctx) as resp:
            total_hdr = resp.headers.get("Content-Length")
            total = int(total_hdr) if total_hdr and total_hdr.isdigit() else 0

            with open(dest_path, "wb") as out_f:
                while True:
                    if self._cancel_event.is_set():
                        raise InterruptedError("Cancelled")
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    out_f.write(chunk)
                    downloaded += len(chunk)

                    now = time.monotonic()
                    dt = now - last_ui_time
                    if dt >= 0.25 or (total > 0 and downloaded >= total):
                        inst_speed = ((downloaded - last_bytes) / dt) / (1024 * 1024) if dt > 0 else 0.0
                        speed_mbps = inst_speed if speed_mbps == 0.0 else (0.7 * speed_mbps + 0.3 * inst_speed)
                        last_ui_time = now
                        last_bytes = downloaded

                        dl_mb = downloaded / (1024 * 1024)
                        if total > 0:
                            tot_mb = total / (1024 * 1024)
                            pct = int(min(100, downloaded * 100 / total))
                            detail = self.s["dl_detail"].format(
                                dl=dl_mb, tot=tot_mb, spd=speed_mbps, pct=pct
                            )
                            self._ui(self._set_progress, float(pct))
                        else:
                            detail = self.s["dl_detail_unk"].format(dl=dl_mb, spd=speed_mbps)
                            self._ui(self._set_progress, None)
                        self._ui(self._set_status, self.s["downloading"], detail)

    def _extract_zip(self, zip_path: str, stage_dir: str) -> str:
        abs_stage = os.path.abspath(stage_dir)
        with zipfile.ZipFile(zip_path, "r") as zf:
            members = zf.infolist()
            total = max(1, len(members))
            last_ui = 0.0
            for idx, member in enumerate(members, start=1):
                target = os.path.abspath(os.path.join(abs_stage, member.filename))
                if not (target == abs_stage or target.startswith(abs_stage + os.sep)):
                    raise RuntimeError(f"Unsafe path in archive: {member.filename}")
                zf.extract(member, abs_stage)

                now = time.monotonic()
                if now - last_ui >= 0.1 or idx == total:
                    last_ui = now
                    pct = int(idx * 100 / total)
                    detail = self.s["ext_detail"].format(cur=idx, tot=total, pct=pct)
                    self._ui(self._set_progress, float(pct))
                    self._ui(self._set_status, self.s["extracting"], detail)

        return _find_payload_root(abs_stage, self.args.exe_name)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="OCR Translator Standalone Updater")
    parser.add_argument("--pid", type=int, default=0)
    parser.add_argument("--install-dir", required=True)
    parser.add_argument("--exe-name", default="OCR_Translator.exe")
    parser.add_argument("--url", required=True)
    parser.add_argument("--version", default="")
    parser.add_argument("--lang", default="en")
    return parser.parse_args(argv)


def _schedule_temp_self_delete() -> None:
    """If running from %TEMP%, schedule deletion of this executable after exit."""
    if not getattr(sys, "frozen", False) or sys.platform != "win32":
        return
    exe_path = os.path.abspath(sys.executable)
    temp_dir = os.path.abspath(tempfile.gettempdir())
    if not exe_path.lower().startswith(temp_dir.lower() + os.sep):
        return
    try:
        subprocess.Popen(
            ["cmd.exe", "/c", "ping", "127.0.0.1", "-n", "3", ">", "nul", "&", "del", "/f", "/q", exe_path],
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000),
            close_fds=True,
        )
    except Exception:
        pass


def main() -> None:
    args = parse_args()
    app = UpdaterWindow(args)
    app.run()
    _schedule_temp_self_delete()


if __name__ == "__main__":
    main()
