# OCR Translator - Copyright (C) 2026 ZProjects - AGPL-3.0-or-later
"""Diálogo de selección de color (con modo arcoíris)."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QPushButton, QColorDialog, QDialog,
    QAbstractButton,
)
from PySide6.QtCore import Qt, QObject, QTimer, QEvent, QCoreApplication
from PySide6.QtGui import QColor

from .styles import STYLE_BTN_SAVE, STYLE_BTN_CANCEL

_RAINBOW_GRADIENT = (
    "  background-color: qlineargradient("
    "    x1:0, y1:0, x2:1, y2:0,"
    "    stop:0 #ff0000, stop:0.17 #ffaa00,"
    "    stop:0.33 #ffff00, stop:0.5 #00ff00,"
    "    stop:0.67 #00aaff, stop:0.83 #8800ff,"
    "    stop:1 #ff0000);"
)


def rainbow_button_style() -> str:
    """Estilo del botón RGB cuando el modo arcoíris NO está activo."""
    return (
        "QPushButton {"
        + _RAINBOW_GRADIENT +
        "  color: #000000; font-weight: 700;"
        "  border: 2px solid #555555; border-radius: 4px;"
        "  min-width: 40px; min-height: 26px;"
        "}"
        "QPushButton:checked { border: 2px solid #ffffff; }"
        "QPushButton:hover   { border: 2px solid #cccccc; }"
    )


def rainbow_button_style_active() -> str:
    """Estilo del botón RGB cuando el modo arcoíris está activo."""
    return (
        "QPushButton {"
        + _RAINBOW_GRADIENT +
        "  color: #000000; font-weight: 700;"
        "  border: 2px solid #ffffff;"
        "  border-radius: 4px;"
        "  min-width: 40px; min-height: 26px;"
        "}"
        "QPushButton:hover { border: 2px solid #cccccc; }"
    )


def rainbow_swatch_style() -> str:
    """Estilo del botón de color de la página cuando el valor es 'rainbow'."""
    return (
        "QPushButton {"
        + _RAINBOW_GRADIENT +
        "  border: 2px solid #555555; border-radius: 4px;"
        "  min-width: 64px; min-height: 26px;"
        "}"
        "QPushButton:hover { border-color: #0078d4; }"
    )


def solid_swatch_style(hex_color: str) -> str:
    return (
        f"QPushButton {{ background-color: {hex_color}; border: 2px solid #555555; "
        f"border-radius: 4px; min-width: 64px; min-height: 26px; }}"
        f"QPushButton:hover {{ border-color: #0078d4; }}"
    )


class _HoverFilter(QObject):
    def eventFilter(self, obj, event):
        if event.type() == QEvent.Enter:
            obj.setCursor(Qt.PointingHandCursor)
        return False


def pick_selection_color(parent: QWidget, current: str) -> str | None:
    """Muestra el diálogo. Devuelve 'rainbow', un '#rrggbb', o None si se cancela."""
    rainbow_initial = current == "rainbow"

    dlg = QDialog(parent)
    dlg.setWindowTitle(QCoreApplication.translate('Preferences', 'Selection Color'))
    dlg.setStyleSheet("background-color: #2a2a2a; color: #ffffff;")

    layout = QVBoxLayout(dlg)
    layout.setSpacing(8)
    layout.setContentsMargins(12, 12, 12, 12)

    picker = QColorDialog(dlg)
    picker.setWindowFlags(Qt.Widget)
    picker.setOption(QColorDialog.NoButtons)
    picker.setCurrentColor(QColor("#01abff") if rainbow_initial else QColor(current))

    hover_filter = _HoverFilter(dlg)

    for child in picker.findChildren(QAbstractButton):
        child.setCursor(Qt.PointingHandCursor)
        if not child.styleSheet():
            child.setStyleSheet(
                "QAbstractButton { padding: 2px; }"
                "QAbstractButton:hover { border: 2px solid #0078d4; padding: 0px; }"
            )

    for child in picker.findChildren(QWidget):
        if not isinstance(child, QAbstractButton):
            child.installEventFilter(hover_filter)

    btn_rgb = QPushButton("RGB — +FPS")
    btn_rgb.setMinimumHeight(36)
    btn_rgb.setCursor(Qt.PointingHandCursor)

    rgb_active = [rainbow_initial]

    def apply_rgb_style():
        btn_rgb.setStyleSheet(
            rainbow_button_style_active() if rgb_active[0] else rainbow_button_style()
        )

    def toggle_rgb():
        rgb_active[0] = not rgb_active[0]
        apply_rgb_style()

    apply_rgb_style()
    btn_rgb.pressed.connect(toggle_rgb)

    picker_layout = picker.layout()
    inserted = False
    if picker_layout:
        for i in range(picker_layout.count()):
            item = picker_layout.itemAt(i)
            if item and item.widget():
                w = item.widget()
                if isinstance(w, QPushButton) and "screen" in w.text().lower():
                    picker_layout.insertWidget(i, btn_rgb)
                    inserted = True
                    break

    layout.addWidget(picker)
    if not inserted:
        layout.addWidget(btn_rgb)

    user_interacted = [False]

    def on_color_changed(_):
        if user_interacted[0]:
            rgb_active[0] = False
            apply_rgb_style()

    picker.currentColorChanged.connect(on_color_changed)
    QTimer.singleShot(50, lambda: user_interacted.__setitem__(0, True))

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
    layout.addLayout(btn_row)

    btn_ok.clicked.connect(dlg.accept)
    btn_cancel.clicked.connect(dlg.reject)

    if dlg.exec() != QDialog.Accepted:
        return None
    if rgb_active[0]:
        return "rainbow"
    color = picker.currentColor()
    return color.name() if color.isValid() else current
