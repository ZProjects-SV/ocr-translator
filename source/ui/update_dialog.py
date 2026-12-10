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
from __future__ import annotations

import html
import os
import re
import shutil
import tempfile
import threading
from typing import Callable

from PySide6.QtCore import QCoreApplication, QObject, Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
)

from config import APP_VERSION, AUTO_UPDATE_ENABLED
from core.updater import (
    ReleaseInfo,
    get_exe_name,
    get_install_dir,
    is_frozen_app,
    launch_external_updater,
)
from ui.prefs.styles import (
    STYLE_BTN_CANCEL,
    STYLE_BTN_SAVE,
    STYLE_LABEL,
    STYLE_SUBLABEL,
    STYLE_TITLE,
)


def _format_size(size_bytes: int) -> str:
    if size_bytes <= 0:
        return ""
    mb = size_bytes / (1024 * 1024)
    return f"{mb:.1f} MB"


def _normalize_translate_lang(lang_code: str) -> str:
    code = (lang_code or "en").strip()
    if code.lower() == "zhcn":
        return "zh-CN"
    return code


def extract_features_items(body: str) -> list[tuple[str, str]]:
    """Extract (title, description) tuples from the Features section of release notes."""
    raw = (body or "").strip()
    if not raw:
        return []

    section_match = re.search(r"(?im)^#{1,6}\s*[^\n]*\bfeatures\b[^\n]*$", raw)
    if section_match:
        after_heading = raw[section_match.end():]
        next_heading = re.search(r"(?m)^#{1,6}\s+", after_heading)
        section_text = after_heading[:next_heading.start()] if next_heading else after_heading
    else:
        section_text = raw

    items: list[tuple[str, str]] = []
    for line in section_text.splitlines():
        stripped = line.strip()
        if not stripped.startswith(("- ", "* ")):
            continue
        content = stripped[2:].strip()
        if content.startswith("![") or content.startswith("[!["):
            continue

        m = re.match(r"^\*\*(.+?)\*\*\s*:?\s*(.*)$", content)
        if m:
            title = m.group(1).rstrip(":").strip()
            desc = m.group(2).strip()
            items.append((title, desc))
        else:
            items.append(("", content))
    return items


def format_features_html(items: list[tuple[str, str]]) -> str:
    """Format extracted feature items into compact dark-themed HTML."""
    if not items:
        fallback = html.escape(QCoreApplication.translate("Updater", "No release notes provided."))
        return f'<p style="color:#a0a0a0;">{fallback}</p>'

    rows = []
    for title, desc in items:
        if title:
            t_esc = html.escape(title)
            d_esc = html.escape(desc)
            rows.append(
                f'<div style="margin-bottom:6px; line-height:1.35;">'
                f'<span style="color:#4ea1ff; font-weight:bold;">•</span> '
                f'<span style="color:#ffffff; font-weight:600;">{t_esc}:</span> '
                f'<span style="color:#d0d0d0;">{d_esc}</span>'
                f'</div>'
            )
        else:
            d_esc = html.escape(desc)
            rows.append(
                f'<div style="margin-bottom:6px; line-height:1.35;">'
                f'<span style="color:#4ea1ff; font-weight:bold;">•</span> '
                f'<span style="color:#d0d0d0;">{d_esc}</span>'
                f'</div>'
            )
    return "".join(rows)


class _UpdateSignals(QObject):
    progress = Signal(int, int)
    extracting = Signal()
    ready_to_apply = Signal(str, str)
    failed = Signal(str)
    features_translated = Signal(object)


class UpdateDialog(QDialog):
    """Dialog notifying the user of a new GitHub release and handling self-update."""

    def __init__(
        self,
        release: ReleaseInfo,
        on_apply_and_exit: Callable[[], None],
        translator=None,
        target_lang: str = "en",
        parent=None,
    ):
        super().__init__(parent)
        self._release = release
        self._on_apply_and_exit = on_apply_and_exit
        self._translator = translator
        self._raw_lang = target_lang
        self._target_lang = _normalize_translate_lang(target_lang)
        self._feature_items = extract_features_items(self._release.body)
        self._cancel_event = threading.Event()
        self._updating = False
        self._temp_root: str | None = None

        self._sig = _UpdateSignals(self)
        self._sig.progress.connect(self._on_progress)
        self._sig.extracting.connect(self._on_extracting)
        self._sig.ready_to_apply.connect(self._on_ready_to_apply)
        self._sig.failed.connect(self._on_failed)
        self._sig.features_translated.connect(self._on_features_translated)

        self.setWindowTitle(QCoreApplication.translate("Updater", "Update Available"))
        self.setWindowFlags(Qt.Window)
        self.setAttribute(Qt.WA_DeleteOnClose, True)
        self.setAttribute(Qt.WA_QuitOnClose, False)
        self.setMinimumSize(420, 260)
        self.resize(450, 310)
        self.setStyleSheet("QDialog { background-color: #2b2b2b; }")

        self._build_ui()
        self._center_on_screen()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(10)

        lbl_title = QLabel(
            QCoreApplication.translate("Updater", "A new version is available!")
        )
        lbl_title.setStyleSheet(STYLE_TITLE)
        layout.addWidget(lbl_title)

        size_str = _format_size(self._release.asset_size) if AUTO_UPDATE_ENABLED else ""
        version_line = f"v{APP_VERSION}  →  v{self._release.version}"
        if size_str:
            version_line += f"  ({size_str})"
        lbl_ver = QLabel(version_line)
        lbl_ver.setStyleSheet(STYLE_SUBLABEL)
        layout.addWidget(lbl_ver)

        self._notes_browser = QTextBrowser()
        self._notes_browser.setReadOnly(True)
        self._notes_browser.setOpenExternalLinks(True)
        self._notes_browser.setHtml(format_features_html(self._feature_items))
        self._notes_browser.setStyleSheet("""
            QTextBrowser {
                background-color: #202020;
                color: #e0e0e0;
                border: 1px solid #3c3c3c;
                border-radius: 6px;
                padding: 10px 12px;
                font-size: 12px;
            }
        """)
        layout.addWidget(self._notes_browser, 1)
        self._translate_features_async()

        self._lbl_status = QLabel("")
        self._lbl_status.setStyleSheet(STYLE_LABEL)
        self._lbl_status.setWordWrap(True)
        self._lbl_status.hide()
        layout.addWidget(self._lbl_status)

        self._progress_bar = QProgressBar()
        self._progress_bar.setRange(0, 100)
        self._progress_bar.setValue(0)
        self._progress_bar.setTextVisible(True)
        self._progress_bar.setStyleSheet("""
            QProgressBar {
                background-color: #202020;
                color: #ffffff;
                border: 1px solid #444444;
                border-radius: 4px;
                text-align: center;
                height: 18px;
            }
            QProgressBar::chunk {
                background-color: #0078d4;
                border-radius: 3px;
            }
        """)
        self._progress_bar.hide()
        layout.addWidget(self._progress_bar)

        btn_row = QHBoxLayout()
        btn_row.addStretch(1)

        later_text = (
            QCoreApplication.translate("Updater", "Later")
            if AUTO_UPDATE_ENABLED
            else QCoreApplication.translate("Updater", "Close")
        )
        self._btn_later = QPushButton(later_text)
        self._btn_later.setStyleSheet(STYLE_BTN_CANCEL)
        self._btn_later.setCursor(Qt.PointingHandCursor)
        self._btn_later.clicked.connect(self._on_later_clicked)
        btn_row.addWidget(self._btn_later)

        self._btn_update = QPushButton(QCoreApplication.translate("Updater", "Update now"))
        self._btn_update.setStyleSheet(STYLE_BTN_SAVE)
        self._btn_update.setCursor(Qt.PointingHandCursor)
        self._btn_update.clicked.connect(self._on_update_clicked)
        if AUTO_UPDATE_ENABLED:
            btn_row.addWidget(self._btn_update)
        else:
            self._btn_update.hide()

        layout.addLayout(btn_row)

    def _translate_features_async(self) -> None:
        if not self._feature_items or self._target_lang.lower() == "en":
            return
        translator = self._translator
        if translator is None:
            return

        items_snapshot = list(self._feature_items)
        target = self._target_lang

        def _worker():
            try:
                lines = [
                    f"{title}: {desc}" if title else desc
                    for title, desc in items_snapshot
                ]
                joined = "\n".join(lines)
                translated = translator.translate(joined, source="en", target=target)
                out_lines = [ln.strip() for ln in translated.splitlines() if ln.strip()]
                if len(out_lines) != len(items_snapshot):
                    return

                translated_items: list[tuple[str, str]] = []
                for (orig_title, _), tr_line in zip(items_snapshot, out_lines):
                    if orig_title:
                        m = re.match(r"^([^:：]+)[:：]\s*(.*)$", tr_line)
                        if m:
                            translated_items.append((m.group(1).strip(), m.group(2).strip()))
                        else:
                            translated_items.append(("", tr_line))
                    else:
                        translated_items.append(("", tr_line))
                self._sig.features_translated.emit(translated_items)
            except Exception as e:
                print(f"[WARN] Could not translate release features: {e}")

        threading.Thread(target=_worker, daemon=True).start()

    def _on_features_translated(self, items: list[tuple[str, str]]) -> None:
        self._feature_items = items
        self._notes_browser.setHtml(format_features_html(items))

    def _center_on_screen(self) -> None:
        app = QApplication.instance()
        if app and app.primaryScreen():
            geom = app.primaryScreen().availableGeometry()
            x = geom.x() + (geom.width() - self.width()) // 2
            y = geom.y() + (geom.height() - self.height()) // 2
            self.move(x, y)

    def _on_later_clicked(self) -> None:
        if self._updating:
            self._cancel_event.set()
            self._btn_later.setEnabled(False)
            self._lbl_status.setText(QCoreApplication.translate("Updater", "Cancelling..."))
            return
        self.close()

    def _on_update_clicked(self) -> None:
        if not is_frozen_app() or not self._release.download_url:
            QDesktopServices.openUrl(QUrl(self._release.html_url))
            if not is_frozen_app():
                self._lbl_status.setText(
                    QCoreApplication.translate(
                        "Updater",
                        "Auto-update is only available in the compiled application. Opened GitHub Releases.",
                    )
                )
            else:
                self._lbl_status.setText(
                    QCoreApplication.translate(
                        "Updater",
                        "No portable ZIP asset found. Opened GitHub Releases.",
                    )
                )
            self._lbl_status.show()
            return

        install_dir = get_install_dir()
        if not install_dir:
            self._on_failed("Install directory could not be determined.")
            return

        try:
            launched = launch_external_updater(
                install_dir=install_dir,
                exe_name=get_exe_name(),
                download_url=self._release.download_url,
                version=self._release.version,
                lang=self._raw_lang,
            )
        except Exception as e:
            self._on_failed(str(e))
            return

        if not launched:
            self._on_failed(
                QCoreApplication.translate(
                    "Updater",
                    "Administrator permission was cancelled or denied.",
                )
            )
            return

        self.close()
        self._on_apply_and_exit()

    def _download_and_extract_worker(self) -> None:
        temp_root = tempfile.mkdtemp(prefix="ocr_translator_update_")
        self._temp_root = temp_root
        try:
            zip_name = self._release.asset_name or "update.zip"
            zip_path = os.path.join(temp_root, zip_name)
            extract_dir = os.path.join(temp_root, "extracted")

            download_update(
                self._release.download_url,
                zip_path,
                progress_cb=lambda dl, tot: self._sig.progress.emit(dl, tot),
                cancel_event=self._cancel_event,
            )

            self._sig.extracting.emit()
            payload_dir = extract_update_zip(zip_path, extract_dir)
            self._sig.ready_to_apply.emit(payload_dir, temp_root)
        except Exception as e:
            self._cleanup_temp(temp_root)
            self._temp_root = None
            self._sig.failed.emit(str(e))

    def _cleanup_temp(self, path: str | None) -> None:
        if path and os.path.isdir(path):
            try:
                shutil.rmtree(path, ignore_errors=True)
            except Exception:
                pass

    def _on_progress(self, downloaded: int, total: int) -> None:
        if total > 0:
            pct = max(0, min(100, int(downloaded * 100 / total)))
            self._progress_bar.setRange(0, 100)
            self._progress_bar.setValue(pct)
            dl_mb = downloaded / (1024 * 1024)
            tot_mb = total / (1024 * 1024)
            self._lbl_status.setText(
                QCoreApplication.translate("Updater", "Downloading update... %1 MB / %2 MB")
                .replace("%1", f"{dl_mb:.1f}")
                .replace("%2", f"{tot_mb:.1f}")
            )
        else:
            self._progress_bar.setRange(0, 0)
            dl_mb = downloaded / (1024 * 1024)
            self._lbl_status.setText(
                QCoreApplication.translate("Updater", "Downloading update... %1 MB")
                .replace("%1", f"{dl_mb:.1f}")
            )

    def _on_extracting(self) -> None:
        self._btn_later.setEnabled(False)
        self._progress_bar.setRange(0, 0)
        self._lbl_status.setText(QCoreApplication.translate("Updater", "Extracting files..."))

    def _on_ready_to_apply(self, payload_dir: str, temp_root: str) -> None:
        install_dir = get_install_dir()
        if not install_dir:
            self._cleanup_temp(temp_root)
            self._on_failed("Install directory could not be determined.")
            return

        self._lbl_status.setText(
            QCoreApplication.translate("Updater", "Applying update and restarting...")
        )
        try:
            launched = launch_updater_script(
                source_dir=payload_dir,
                install_dir=install_dir,
                exe_name=get_exe_name(),
                temp_root=temp_root,
            )
        except Exception as e:
            self._cleanup_temp(temp_root)
            self._on_failed(str(e))
            return

        if not launched:
            self._cleanup_temp(temp_root)
            self._on_failed(
                QCoreApplication.translate(
                    "Updater",
                    "Administrator permission was cancelled or denied.",
                )
            )
            return

        self._updating = False
        self.close()
        self._on_apply_and_exit()

    def _on_failed(self, error_msg: str) -> None:
        self._updating = False
        self._progress_bar.hide()
        self._btn_update.setEnabled(True)
        self._btn_later.setEnabled(True)
        self._btn_later.setText(QCoreApplication.translate("Updater", "Later"))
        self._lbl_status.setText(
            QCoreApplication.translate("Updater", "Update failed: %1").replace("%1", error_msg)
        )
        self._lbl_status.show()

    def closeEvent(self, event) -> None:
        if self._updating:
            self._cancel_event.set()
        super().closeEvent(event)
