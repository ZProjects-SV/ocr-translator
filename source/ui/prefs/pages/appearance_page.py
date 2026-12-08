# OCR Translator - Copyright (C) 2026 ZProjects - AGPL-3.0-or-later
"""Página 'Appearance': color de selección, borde y fuente del resultado."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QLabel, QPushButton, QFontComboBox, QFrame, QSlider,
)
from PySide6.QtCore import Qt, QTimer, QCoreApplication
from PySide6.QtGui import QColor, QFont

from preferences import (
    get_selection_color, set_selection_color,
    get_result_font_family, set_result_font_family,
    get_selection_border_width, set_selection_border_width,
    get_result_scale, set_result_scale,
)
from config import SELECTION_BORDER_WIDTH, SELECTION_COLOR, RESULT_FONT_FAMILY, RESULT_SCALE
from ..styles import STYLE_BTN_COLOR, STYLE_FONTCOMBO, STYLE_SCALE_SLIDER
from ..widgets import StepSpinBox, lbl, lbl_small, make_form
from ..color_dialog import pick_selection_color, rainbow_swatch_style, solid_swatch_style
from .base_page import BasePage


class AppearancePage(BasePage):
    def __init__(self, parent=None) -> None:
        super().__init__(
            QCoreApplication.translate('Preferences', 'Appearance'),
            QCoreApplication.translate('Preferences', 'Color of the selection area and font of the translated text.'),
            parent,
        )
        self._selection_color: str = get_selection_color()
        self._rainbow_active: bool = self._selection_color == "rainbow"
        self._rainbow_hue: int = 0

        self._rainbow_timer = QTimer(self)
        self._rainbow_timer.setInterval(30)
        self._rainbow_timer.timeout.connect(self._tick_rainbow)

        form = make_form()

        self._btn_color = QPushButton()
        self._btn_color.setStyleSheet(STYLE_BTN_COLOR)
        self._btn_color.setFixedSize(80, 28)
        self._btn_color.setCursor(Qt.PointingHandCursor)
        self._btn_color.clicked.connect(self._pick_color)
        self._update_color_btn(self._selection_color)

        color_row = QHBoxLayout()
        color_row.setSpacing(8)
        color_row.addWidget(self._btn_color)
        color_row.addWidget(lbl_small(QCoreApplication.translate('Preferences', 'border color when selected')))

        self.font_combo = QFontComboBox()
        self.font_combo.setFixedWidth(220)
        self.font_combo.setEditable(False)
        self.font_combo.setCursor(Qt.PointingHandCursor)
        self.font_combo.setStyleSheet(STYLE_FONTCOMBO)

        font_row = QHBoxLayout()
        font_row.setSpacing(8)
        font_row.addWidget(self.font_combo)
        font_row.addStretch(1)

        self.spin_border_width = StepSpinBox(min_val=1, max_val=10, suffix=" px")
        self.spin_border_width.setRange(1, 10)
        self.spin_border_width.setFixedWidth(82)
        self.spin_border_width.setValue(SELECTION_BORDER_WIDTH)
        self.spin_border_width.setFocusPolicy(Qt.NoFocus)

        color_row.addWidget(self.spin_border_width)
        color_row.addWidget(lbl_small(QCoreApplication.translate('Preferences', 'border width')))
        color_row.addStretch(1)

        form.addRow(lbl(QCoreApplication.translate('Preferences', 'Selection color:')), color_row)
        form.addRow(lbl(QCoreApplication.translate('Preferences', 'Result font:')), font_row)

        self.layout_.addLayout(form)
        self.layout_.addSpacing(12)
        self.layout_.addWidget(self._build_preview())
        self.layout_.addSpacing(10)
        self.layout_.addLayout(self._build_scale_row())
        self.layout_.addStretch(1)

        self.font_combo.currentFontChanged.connect(self._update_preview)
        self.font_combo.currentFontChanged.connect(self._emit_changed)
        self.spin_border_width.valueChanged.connect(self._update_preview)
        self.spin_border_width.valueChanged.connect(self._emit_changed)
        self._slider_scale.valueChanged.connect(self._on_scale_changed)

    # ------------------------------------------------------
    # Preview
    # ------------------------------------------------------
    def _build_preview(self) -> QWidget:
        container = QWidget()
        container.setObjectName("preview_container")
        container.setStyleSheet("""
            QWidget#preview_container {
                background-color: #1e1e1e;
                border: 1px solid #444444;
                border-radius: 6px;
            }
        """)
        container.setFixedHeight(90)

        v = QVBoxLayout(container)
        v.setContentsMargins(12, 8, 12, 8)
        v.setSpacing(6)

        lbl_title = QLabel(QCoreApplication.translate('Preferences', 'Preview'))
        lbl_title.setStyleSheet("color: #888888; font-size: 14px;")

        self._preview_frame = QFrame()
        self._preview_frame.setFrameShape(QFrame.Box)
        self._preview_frame.setFixedHeight(44)

        self._preview_label = QLabel(QCoreApplication.translate('Preferences', 'Translation Preview'))
        self._preview_label.setAlignment(Qt.AlignCenter)

        inner = QVBoxLayout(self._preview_frame)
        inner.setContentsMargins(6, 2, 6, 2)
        inner.addWidget(self._preview_label)

        v.addWidget(lbl_title)
        v.addWidget(self._preview_frame)

        self._update_preview()
        return container

    def _build_scale_row(self) -> QHBoxLayout:
        self._slider_scale = QSlider(Qt.Horizontal)
        self._slider_scale.setRange(10, 30)
        self._slider_scale.setSingleStep(1)
        self._slider_scale.setPageStep(5)
        self._slider_scale.setFixedWidth(200)
        self._slider_scale.setCursor(Qt.PointingHandCursor)
        self._slider_scale.setStyleSheet(STYLE_SCALE_SLIDER)

        self._lbl_scale_val = lbl(f"{RESULT_SCALE:.1f}x")
        self._lbl_scale_val.setFixedWidth(36)

        row = QHBoxLayout()
        row.setSpacing(10)
        row.addWidget(lbl(QCoreApplication.translate('Preferences', 'Result scale:')))
        row.addWidget(self._slider_scale)
        row.addWidget(self._lbl_scale_val)
        row.addStretch(1)
        return row

    def _on_scale_changed(self, raw: int) -> None:
        self._lbl_scale_val.setText(f"{raw / 10:.1f}x")
        self._emit_changed()

    def _update_preview(self, *_) -> None:
        family = self.font_combo.currentFont().family()
        color = self._selection_color if self._selection_color != "rainbow" else "#00aaff"
        width = self.spin_border_width.value()

        self._preview_frame.setStyleSheet(
            f"QFrame {{ border: {width}px solid {color}; border-radius: 4px; background-color: #2a2a2a; }}"
        )
        self._preview_label.setStyleSheet(
            f"color: #ffffff; font-family: '{family}'; font-size: 14pt; border: none;"
        )

    # ------------------------------------------------------
    # Color
    # ------------------------------------------------------
    def _pick_color(self) -> None:
        result = pick_selection_color(self.window(), self._selection_color)
        if result is None:
            return
        if result == "rainbow":
            self._rainbow_active = True
            self._selection_color = "rainbow"
            self._rainbow_timer.start()
            self._update_color_btn("rainbow")
        else:
            self._rainbow_active = False
            self._rainbow_timer.stop()
            self._rainbow_hue = 0
            self._selection_color = result
            self._update_color_btn(self._selection_color)
        self._emit_changed()
        self._update_preview()

    def _update_color_btn(self, hex_color: str) -> None:
        if hex_color == "rainbow":
            self._btn_color.setStyleSheet(rainbow_swatch_style())
        else:
            self._btn_color.setStyleSheet(solid_swatch_style(hex_color))

    def _tick_rainbow(self) -> None:
        self._rainbow_hue = (self._rainbow_hue + 3) % 360
        color = QColor.fromHsv(self._rainbow_hue, 255, 255)
        width = self.spin_border_width.value()
        self._preview_frame.setStyleSheet(
            f"QFrame {{ border: {width}px solid {color.name()}; border-radius: 4px; background-color: #2a2a2a; }}"
        )
        self._update_color_btn(color.name())

    # ------------------------------------------------------
    # Contrato de página
    # ------------------------------------------------------
    def load(self) -> None:
        self._selection_color = get_selection_color()

        family = get_result_font_family()
        self.font_combo.blockSignals(True)
        idx = self.font_combo.findText(family, Qt.MatchFixedString)
        if idx >= 0:
            self.font_combo.setCurrentIndex(idx)
        else:
            self.font_combo.setCurrentFont(QFont(family))
        self.font_combo.blockSignals(False)

        self.spin_border_width.setValue(get_selection_border_width())

        self._set_scale_slider(get_result_scale())

        if self._selection_color == "rainbow":
            self._rainbow_active = True
            self._update_color_btn("rainbow")
            self._rainbow_timer.start()
        else:
            self._rainbow_active = False
            self._rainbow_timer.stop()
            self._update_color_btn(self._selection_color)

        self._update_preview()

    def _set_scale_slider(self, scale: float) -> None:
        raw = int(round(max(1.0, min(3.0, scale)) * 10))
        self._slider_scale.blockSignals(True)
        self._slider_scale.setValue(raw)
        self._slider_scale.blockSignals(False)
        self._lbl_scale_val.setText(f"{raw / 10:.1f}x")

    def save(self) -> None:
        set_selection_color(self._selection_color)
        set_result_font_family(self.font_combo.currentFont().family())
        set_selection_border_width(self.spin_border_width.value())
        set_result_scale(self._slider_scale.value() / 10.0)

    def reset(self) -> None:
        self._rainbow_timer.stop()
        self._rainbow_active = False
        self._rainbow_hue = 0
        self._selection_color = SELECTION_COLOR
        self._update_color_btn(self._selection_color)

        self.font_combo.blockSignals(True)
        self.font_combo.setCurrentFont(QFont(RESULT_FONT_FAMILY))
        self.font_combo.blockSignals(False)

        self.spin_border_width.setValue(SELECTION_BORDER_WIDTH)
        self._set_scale_slider(RESULT_SCALE)
        self._update_preview()

    def is_modified(self) -> bool:
        return any((
            self._selection_color.lower() != SELECTION_COLOR.lower(),
            self.font_combo.currentFont().family() != RESULT_FONT_FAMILY,
            self.spin_border_width.value() != SELECTION_BORDER_WIDTH,
            abs((self._slider_scale.value() / 10.0) - RESULT_SCALE) > 1e-6,
        ))

    def stop_runtime(self) -> None:
        if self._rainbow_timer.isActive():
            self._rainbow_timer.stop()
