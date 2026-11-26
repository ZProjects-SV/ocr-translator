# OCR Translator - Copyright (C) 2026 ZProjects - AGPL-3.0-or-later
"""Diálogo para asignar un atajo de teclado."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QLabel, QLineEdit, QPushButton, QDialog,
)
from PySide6.QtCore import Qt, QEvent, QCoreApplication
from PySide6.QtGui import QKeySequence

from .styles import STYLE_SUBLABEL, STYLE_BTN_SAVE, STYLE_BTN_CANCEL


class HotkeyDialog(QDialog):
    _MODIFIER_KEYS = {
        Qt.Key_Control, Qt.Key_Shift, Qt.Key_Alt,
        Qt.Key_Meta, Qt.Key_AltGr,
    }

    def __init__(self, current: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(QCoreApplication.translate('Preferences', 'Assign shortcut'))
        self.setWindowFlags(Qt.Dialog | Qt.WindowTitleHint | Qt.WindowCloseButtonHint)
        self.setFixedSize(360, 220)
        self.setStyleSheet("background-color: #2a2a2a; color: #ffffff;")
        self.setModal(True)

        self._result: str = current
        self._base_key: str = ""
        self._waiting: bool = False

        parts = [p.strip().lower() for p in current.split("+")] if current else []
        self._init_ctrl = "ctrl" in parts
        self._init_shift = "shift" in parts
        self._init_alt = "alt" in parts
        mod_names = {"ctrl", "shift", "alt", "meta"}
        base_parts = [p for p in parts if p not in mod_names]
        self._base_key = base_parts[-1] if base_parts else ""

        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 14)
        layout.setSpacing(12)

        lbl_mods = QLabel(QCoreApplication.translate('Preferences', 'Modifiers:'))
        lbl_mods.setStyleSheet(STYLE_SUBLABEL)

        self._chk_ctrl = self._make_mod_btn("Ctrl", self._init_ctrl)
        self._chk_shift = self._make_mod_btn("Shift", self._init_shift)
        self._chk_alt = self._make_mod_btn("Alt", self._init_alt)

        mod_row = QHBoxLayout()
        mod_row.setSpacing(8)
        mod_row.addWidget(self._chk_ctrl)
        mod_row.addWidget(self._chk_shift)
        mod_row.addWidget(self._chk_alt)
        mod_row.addStretch(1)

        lbl_key = QLabel(QCoreApplication.translate('Preferences', 'Base key (click the field and press a key):'))
        lbl_key.setStyleSheet(STYLE_SUBLABEL)
        lbl_key.setWordWrap(True)

        self._edit = QLineEdit()
        self._edit.setText(self._base_key)
        self._edit.setReadOnly(True)
        self._edit.setAlignment(Qt.AlignCenter)
        self._edit.setPlaceholderText(QCoreApplication.translate('Preferences', 'Click here to capture...'))
        self._edit.setCursor(Qt.PointingHandCursor)
        self._edit.setStyleSheet("""
            QLineEdit {
                background-color: #1e1e1e;
                color: #ffffff;
                border: 1px solid #555555;
                border-radius: 4px;
                padding: 6px;
                font-size: 14px;
                font-weight: 600;
            }
            QLineEdit[waiting="true"] { border: 1px solid #0078d4; }
        """)
        self._edit.setFocusPolicy(Qt.NoFocus)
        self._edit.installEventFilter(self)

        lbl_sub = QLabel(QCoreApplication.translate('Preferences', 'Mouse clicks are not registered as shortcuts.'))
        lbl_sub.setStyleSheet("color: #555555; font-size: 10px;")
        lbl_sub.setAlignment(Qt.AlignCenter)

        btn_ok = QPushButton(QCoreApplication.translate('Preferences', 'Accept'))
        btn_cancel = QPushButton(QCoreApplication.translate('Preferences', 'Cancel'))
        btn_ok.setStyleSheet(STYLE_BTN_SAVE)
        btn_cancel.setStyleSheet(STYLE_BTN_CANCEL)
        btn_ok.setCursor(Qt.PointingHandCursor)
        btn_cancel.setCursor(Qt.PointingHandCursor)

        btn_row = QHBoxLayout()
        btn_row.addStretch(1)
        btn_row.addWidget(btn_cancel)
        btn_row.addWidget(btn_ok)

        layout.addWidget(lbl_mods)
        layout.addLayout(mod_row)
        layout.addWidget(lbl_key)
        layout.addWidget(self._edit)
        layout.addWidget(lbl_sub)
        layout.addLayout(btn_row)

        btn_ok.clicked.connect(self._on_accept)
        btn_cancel.clicked.connect(self.reject)

    def _make_mod_btn(self, label: str, checked: bool) -> QPushButton:
        btn = QPushButton(label)
        btn.setCheckable(True)
        btn.setChecked(checked)
        btn.setCursor(Qt.PointingHandCursor)
        btn.setFixedHeight(28)
        btn.setStyleSheet("""
            QPushButton {
                background-color: #3a3a3a;
                color: #aaaaaa;
                border: 1px solid #555555;
                border-radius: 4px;
                padding: 4px 14px;
                font-weight: 600;
            }
            QPushButton:checked {
                background-color: #0078d4;
                color: #ffffff;
                border: 1px solid #0078d4;
            }
            QPushButton:hover { border-color: #0078d4; }
        """)
        return btn

    def eventFilter(self, obj, event) -> bool:
        if obj is self._edit and event.type() == QEvent.MouseButtonPress:
            self._set_waiting(True)
            return True
        return super().eventFilter(obj, event)

    def _set_waiting(self, waiting: bool) -> None:
        self._waiting = waiting
        self._edit.setProperty("waiting", "true" if waiting else "false")
        self._edit.style().unpolish(self._edit)
        self._edit.style().polish(self._edit)
        if waiting:
            self._edit.setPlaceholderText(QCoreApplication.translate('Preferences', 'Press a key...'))
            self._edit.setText("")
        else:
            self._edit.setPlaceholderText(QCoreApplication.translate('Preferences', 'Click here to capture...'))

    def keyPressEvent(self, event) -> None:
        key = event.key()
        if key == Qt.Key_Escape:
            if self._waiting:
                self._set_waiting(False)
                self._edit.setText(self._base_key)
            else:
                self.reject()
            return

        if not self._waiting:
            return
        if key in self._MODIFIER_KEYS:
            return

        key_name = QKeySequence(key).toString().lower().strip()
        for mod in ("ctrl+", "shift+", "alt+", "meta+"):
            key_name = key_name.replace(mod, "")
        key_name = key_name.strip()

        if key_name:
            self._base_key = key_name
            self._edit.setText(key_name)
            self._set_waiting(False)

    def _on_accept(self) -> None:
        parts = []
        if self._chk_ctrl.isChecked():
            parts.append("ctrl")
        if self._chk_shift.isChecked():
            parts.append("shift")
        if self._chk_alt.isChecked():
            parts.append("alt")
        if self._base_key:
            parts.append(self._base_key)
        self._result = "+".join(parts)
        self.accept()

    def get_result(self) -> str:
        return self._result
