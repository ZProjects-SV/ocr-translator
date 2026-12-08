# OCR Translator - Copyright (C) 2026 ZProjects - AGPL-3.0-or-later
"""Página 'Capture': atajos de teclado."""
from __future__ import annotations

from PySide6.QtWidgets import QWidget, QHBoxLayout, QLabel, QLineEdit, QPushButton, QDialog
from PySide6.QtCore import Qt, QObject, QEvent, QCoreApplication

from preferences import (
    get_capture_hotkeys, set_capture_hotkeys,
    get_capture_secondary_1, set_capture_secondary_1,
    get_capture_secondary_2, set_capture_secondary_2,
)
from config import CAPTURE_HOTKEYS, CAPTURE_SECONDARY_1, CAPTURE_SECONDARY_2
from ..styles import STYLE_SUBLABEL, STYLE_HOTKEY_EDIT, STYLE_HOTKEY_CLEAR
from ..widgets import lbl, make_form
from ..hotkey_dialog import HotkeyDialog
from .base_page import BasePage


class CapturePage(BasePage):
    def __init__(self, parent=None) -> None:
        super().__init__(
            QCoreApplication.translate('Preferences', 'Capture'),
            QCoreApplication.translate('Preferences', 'Keyboard shortcuts to start capture and translation.'),
            parent,
        )
        form = make_form()

        self.edit_hotkey_main = self._make_hotkey_field()
        self.edit_hotkey_sec1 = self._make_hotkey_field()
        self.edit_hotkey_sec2 = self._make_hotkey_field()

        form.addRow(lbl(QCoreApplication.translate('Preferences', 'Capture shortcut')), self._hotkey_row(self.edit_hotkey_main))
        form.addRow(lbl(QCoreApplication.translate('Preferences', 'Additional shortcut 1')), self._hotkey_row(self.edit_hotkey_sec1, clearable=True))
        form.addRow(lbl(QCoreApplication.translate('Preferences', 'Additional shortcut 2')), self._hotkey_row(self.edit_hotkey_sec2, clearable=True))

        hint = QLabel(
            QCoreApplication.translate('Preferences', 'Click on the field to assign a key or combination. '
                              'Mouse clicks are not accepted as shortcuts.')
        )
        hint.setStyleSheet(STYLE_SUBLABEL)
        hint.setWordWrap(True)

        self.layout_.addLayout(form)
        self.layout_.addWidget(hint)
        self.layout_.addStretch(1)

    # ------------------------------------------------------
    def _make_hotkey_field(self) -> QLineEdit:
        edit = QLineEdit()
        edit.setReadOnly(True)
        edit.setFixedWidth(200)
        edit.setPlaceholderText(QCoreApplication.translate('Preferences', 'Not assigned'))
        edit.setCursor(Qt.PointingHandCursor)
        edit.setAlignment(Qt.AlignCenter)
        edit.setStyleSheet(STYLE_HOTKEY_EDIT)
        edit.installEventFilter(self)
        return edit

    def _hotkey_row(self, edit: QLineEdit, clearable: bool = False) -> QWidget:
        container = QWidget()
        row = QHBoxLayout(container)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)
        row.addWidget(edit)

        if clearable:
            btn_clear = QPushButton("✕")
            btn_clear.setFixedSize(24, 24)
            btn_clear.setCursor(Qt.PointingHandCursor)
            btn_clear.setToolTip(QCoreApplication.translate('Preferences', 'Clear shortcut'))
            btn_clear.setStyleSheet(STYLE_HOTKEY_CLEAR)
            btn_clear.clicked.connect(lambda: self._clear_hotkey(edit))
            row.addWidget(btn_clear)

        row.addStretch(1)
        return container

    def _clear_hotkey(self, edit: QLineEdit) -> None:
        edit.setText("")
        self._emit_changed()

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:
        if event.type() == QEvent.MouseButtonPress and obj in (
            self.edit_hotkey_main, self.edit_hotkey_sec1, self.edit_hotkey_sec2
        ):
            self._open_hotkey_dialog(obj)
            return True
        return super().eventFilter(obj, event)

    def _open_hotkey_dialog(self, field: QLineEdit) -> None:
        dlg = HotkeyDialog(current=field.text(), parent=self.window())
        if dlg.exec() == QDialog.Accepted:
            field.setText(dlg.get_result())
            self._emit_changed()

    # ------------------------------------------------------
    def load(self) -> None:
        hotkeys = get_capture_hotkeys()
        self.edit_hotkey_main.setText(hotkeys[0] if hotkeys else CAPTURE_HOTKEYS[0])
        self.edit_hotkey_sec1.setText(get_capture_secondary_1())
        self.edit_hotkey_sec2.setText(get_capture_secondary_2())

    def save(self) -> None:
        main_hk = self.edit_hotkey_main.text().strip() or CAPTURE_HOTKEYS[0]
        set_capture_hotkeys([main_hk])
        set_capture_secondary_1(self.edit_hotkey_sec1.text().strip())
        set_capture_secondary_2(self.edit_hotkey_sec2.text().strip())

    def reset(self) -> None:
        self.edit_hotkey_main.setText(CAPTURE_HOTKEYS[0])
        self.edit_hotkey_sec1.setText(CAPTURE_SECONDARY_1)
        self.edit_hotkey_sec2.setText(CAPTURE_SECONDARY_2)

    def is_modified(self) -> bool:
        return any((
            self.edit_hotkey_main.text().strip() != CAPTURE_HOTKEYS[0],
            self.edit_hotkey_sec1.text().strip() != CAPTURE_SECONDARY_1,
            self.edit_hotkey_sec2.text().strip() != CAPTURE_SECONDARY_2,
        ))
