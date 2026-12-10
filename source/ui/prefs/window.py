# OCR Translator - Copyright (C) 2026 ZProjects - AGPL-3.0-or-later
"""Ventana principal de preferencias: sólo layout, navegación y botones.

Para agregar una sección nueva: crear una página en ui/prefs/pages/
(heredando de BasePage) y añadirla a `self._pages` en `_build_ui`.
"""
from __future__ import annotations

from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QListWidget, QListWidgetItem,
    QStackedWidget, QPushButton, QFrame,
)
from PySide6.QtCore import Qt, Signal, QCoreApplication
from PySide6.QtGui import QCloseEvent

from config import APP_NAME
from .styles import (
    STYLE_SIDEBAR, STYLE_SEPARATOR, STYLE_BTN_SAVE, STYLE_BTN_CANCEL, STYLE_BTN_RESET,
)
from .pages.translation_page import TranslationPage
from .pages.capture_page import CapturePage
from .pages.appearance_page import AppearancePage


class PreferencesWindow(QWidget):
    closed = Signal()
    saved = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"{APP_NAME} – {QCoreApplication.translate('Preferences', 'Preferences')}")
        self.setAttribute(Qt.WA_DeleteOnClose, True)
        self.setAttribute(Qt.WA_QuitOnClose, False)
        self.setWindowFlags(Qt.Window)
        self.setMinimumSize(620, 420)
        self.setStyleSheet("background-color: #2a2a2a;")

        self._build_ui()
        for page in self._pages:
            page.changed.connect(self._update_reset_btn)
            page.load()
        self._update_reset_btn()

    def _build_ui(self) -> None:
        T = QCoreApplication.translate

        self.sections = QListWidget()
        self.sections.setFixedWidth(150)
        self.sections.setSpacing(2)
        self.sections.setSelectionMode(QListWidget.SingleSelection)
        self.sections.setFocusPolicy(Qt.NoFocus)
        self.sections.setStyleSheet(STYLE_SIDEBAR)

        self.pages = QStackedWidget()
        self.pages.setStyleSheet("background-color: #2a2a2a;")

        # (título de sidebar, página)
        self._pages = [
            TranslationPage(),
            CapturePage(),
            AppearancePage(),
        ]
        titles = [
            QCoreApplication.translate('Preferences', 'Translation'),
            QCoreApplication.translate('Preferences', 'Capture'),
            QCoreApplication.translate('Preferences', 'Appearance'),
        ]
        for index, (title, page) in enumerate(zip(titles, self._pages)):
            self.pages.addWidget(page)
            item = QListWidgetItem(title)
            item.setData(Qt.UserRole, index)
            self.sections.addItem(item)

        self.sections.currentRowChanged.connect(self.pages.setCurrentIndex)
        self.sections.setCurrentRow(0)

        sep = QFrame()
        sep.setFrameShape(QFrame.HLine)
        sep.setFixedHeight(1)
        sep.setStyleSheet(STYLE_SEPARATOR)

        btn_save = QPushButton(QCoreApplication.translate('Preferences', 'Save'))
        btn_cancel = QPushButton(QCoreApplication.translate('Preferences', 'Cancel'))
        btn_save.setStyleSheet(STYLE_BTN_SAVE)
        btn_cancel.setStyleSheet(STYLE_BTN_CANCEL)
        btn_save.clicked.connect(self._on_save)
        btn_cancel.clicked.connect(self._do_close)

        self.btn_reset = QPushButton(QCoreApplication.translate('Preferences', 'Reset'))
        self.btn_reset.setStyleSheet(STYLE_BTN_RESET)
        self.btn_reset.clicked.connect(self._on_reset)
        self.btn_reset.setEnabled(False)

        btn_row = QHBoxLayout()
        btn_row.setContentsMargins(12, 8, 12, 10)
        btn_row.addWidget(self.btn_reset)
        btn_row.addStretch(1)
        btn_row.addWidget(btn_cancel)
        btn_row.addWidget(btn_save)

        content = QHBoxLayout()
        content.setContentsMargins(12, 12, 12, 8)
        content.setSpacing(8)
        content.addWidget(self.sections)
        content.addWidget(self.pages, 1)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.addLayout(content, 1)
        outer.addWidget(sep)
        outer.addLayout(btn_row)

    # ------------------------------------------------------
    def _update_reset_btn(self, *_) -> None:
        self.btn_reset.setEnabled(any(p.is_modified() for p in self._pages))

    def _on_save(self) -> None:
        for page in self._pages:
            page.save()
        self.saved.emit()
        self._do_close()

    def _on_reset(self) -> None:
        for page in self._pages:
            page.reset()
        self._update_reset_btn()

    def _stop_runtime_resources(self) -> None:
        for page in self._pages:
            page.stop_runtime()

    def _do_close(self) -> None:
        self._stop_runtime_resources()
        self.close()

    def closeEvent(self, event: QCloseEvent) -> None:
        self._stop_runtime_resources()
        event.accept()
        super().closeEvent(event)
