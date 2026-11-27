# OCR Translator - Copyright (C) 2026 ZProjects - AGPL-3.0-or-later
"""Widgets y helpers reutilizables por las páginas de preferencias."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QLabel, QPushButton, QFormLayout,
    QComboBox,
)
from PySide6.QtCore import Qt, Signal

from config import TRANSLATION_LANG_CHOICES, TRANSLATION_LANG_DISPLAY
from .styles import STYLE_LABEL, STYLE_SUBLABEL, STYLE_LANG_COMBO


def lbl(text: str) -> QLabel:
    w = QLabel(text)
    w.setStyleSheet(STYLE_LABEL)
    return w


def lbl_small(text: str) -> QLabel:
    w = QLabel(text)
    w.setStyleSheet(STYLE_SUBLABEL)
    return w


def make_form() -> QFormLayout:
    form = QFormLayout()
    form.setLabelAlignment(Qt.AlignRight)
    form.setFormAlignment(Qt.AlignLeft | Qt.AlignTop)
    form.setSpacing(10)
    form.setHorizontalSpacing(14)
    return form


def make_lang_combo(*, allow_auto: bool = False) -> QComboBox:
    combo = QComboBox()
    combo.setStyleSheet(STYLE_LANG_COMBO)
    combo.setFixedWidth(220)

    if allow_auto:
        combo.addItem(TRANSLATION_LANG_DISPLAY["auto"], "auto")

    for code in TRANSLATION_LANG_CHOICES:
        combo.addItem(TRANSLATION_LANG_DISPLAY[code], code)

    return combo


def set_combo_data(combo: QComboBox, value) -> None:
    idx = combo.findData(value)
    combo.blockSignals(True)
    combo.setCurrentIndex(idx if idx >= 0 else 0)
    combo.blockSignals(False)


class StepSpinBox(QWidget):
    valueChanged = Signal(int)

    def __init__(self, min_val=0, max_val=99, suffix="", step=1, parent=None):
        super().__init__(parent)
        self._value = min_val
        self._min = min_val
        self._max = max_val
        self._suffix = suffix
        self._step = step

        self._btn_inc = QPushButton("＋")
        self._btn_dec = QPushButton("－")
        self._label = QLabel()

        for btn in (self._btn_dec, self._btn_inc):
            btn.setFixedSize(16, 12)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setStyleSheet("""
                QPushButton {
                    background-color: #484848;
                    color: #ffffff;
                    border: 1px solid #555555;
                    border-radius: 2px;
                    font-weight: 700;
                    font-size: 8px;
                    padding: 0px;
                }
                QPushButton:hover   { background-color: #0078d4; border-color: #0078d4; }
                QPushButton:pressed { background-color: #005fa3; }
                QPushButton:disabled { background-color: #2a2a2a; color: #555555; border-color: #333333; }
            """)

        self._label.setAlignment(Qt.AlignCenter)
        self._label.setMinimumWidth(38)
        self._label.setStyleSheet("""
            QLabel {
                color: #ffffff;
                background-color: #3a3a3a;
                border: 1px solid #555555;
                border-radius: 3px;
                padding: 2px 4px;
            }
            QLabel:disabled {
                color: #666666;
                background-color: #2a2a2a;
                border-color: #333333;
            }
        """)

        btn_col = QVBoxLayout()
        btn_col.setContentsMargins(0, 0, 0, 0)
        btn_col.setSpacing(1)
        btn_col.addWidget(self._btn_inc)
        btn_col.addWidget(self._btn_dec)

        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(2)
        row.addWidget(self._label)
        row.addLayout(btn_col)

        self._btn_dec.clicked.connect(lambda: self.setValue(self._value - self._step))
        self._btn_inc.clicked.connect(lambda: self.setValue(self._value + self._step))
        self._refresh()

    def _refresh(self):
        self._label.setText(f"{self._value}{self._suffix}")
        self._btn_dec.setEnabled(self._value > self._min)
        self._btn_inc.setEnabled(self._value < self._max)

    def setValue(self, v: int):
        v = max(self._min, min(self._max, v))
        if v != self._value:
            self._value = v
            self._refresh()
            self.valueChanged.emit(self._value)

    def value(self) -> int:
        return self._value

    def setRange(self, mn: int, mx: int):
        self._min, self._max = mn, mx
        self.setValue(self._value)
