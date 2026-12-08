# OCR Translator - Copyright (C) 2026 ZProjects - AGPL-3.0-or-later
"""Página 'Translation': idiomas y reinicio del motor OCR."""
from __future__ import annotations

from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QLabel
from PySide6.QtCore import QCoreApplication

from core.ocr_engine import OCREngine
from preferences import (
    get_translation_source, set_translation_source,
    get_translation_target, set_translation_target,
    get_ocr_restart_enabled, set_ocr_restart_enabled,
    get_ocr_restart_char_threshold, set_ocr_restart_char_threshold,
)
from config import (
    TRANSLATION_SOURCE, TRANSLATION_TARGET,
    OCR_RESTART_ENABLED, OCR_RESTART_CHAR_THRESHOLD,
)
from ..widgets import StepSpinBox, lbl, lbl_small, make_form, make_lang_combo, set_combo_data
from .base_page import BasePage


class TranslationPage(BasePage):
    def __init__(self, parent=None) -> None:
        super().__init__(
            QCoreApplication.translate('Preferences', 'Translation'),
            QCoreApplication.translate('Preferences', 'Configure the languages and behavior of the translator.'),
            parent,
        )
        form = make_form()

        self._combo_source = make_lang_combo(allow_auto=True)
        self._combo_target = make_lang_combo()

        self._lbl_ocr_restart_warn = QLabel(
            QCoreApplication.translate('Preferences', 'The OCR engine will restart upon saving.')
        )
        self._lbl_ocr_restart_warn.setStyleSheet("color: #f5c542; font-size: 11px;")
        self._lbl_ocr_restart_warn.setVisible(False)

        source_row = QHBoxLayout()
        source_row.setContentsMargins(0, 0, 0, 0)
        source_row.setSpacing(10)
        source_row.addWidget(self._combo_source)
        source_row.addWidget(self._lbl_ocr_restart_warn, 1)

        form.addRow(lbl(QCoreApplication.translate('Preferences', 'Source language')), source_row)
        form.addRow(lbl(QCoreApplication.translate('Preferences', 'Target language')), self._combo_target)

        self._chk_restart = QCheckBox(QCoreApplication.translate('Preferences', 'Free up memory after a large extraction'))
        self._chk_restart.setStyleSheet("""
            QCheckBox { color: #ffffff; spacing: 8px; }
            QCheckBox::indicator {
                width: 16px; height: 16px;
                border: 1px solid #555555; border-radius: 3px;
                background-color: #3a3a3a;
            }
            QCheckBox::indicator:checked {
                background-color: #0078d4; border-color: #0078d4;
            }
            QCheckBox::indicator:hover { border-color: #0078d4; }
            QCheckBox:disabled { color: #666666; }
            QCheckBox::indicator:disabled { border-color: #333333; background-color: #2a2a2a; }
        """)

        self._spin_restart_threshold = StepSpinBox(min_val=100, max_val=10000, suffix="", step=100)
        self._spin_restart_threshold.setFixedWidth(100)

        form.addRow(self._chk_restart)
        form.addRow(lbl_small("Umbral de caracteres"), self._spin_restart_threshold)

        self.layout_.addLayout(form)
        self.layout_.addStretch(1)

        self._combo_source.currentIndexChanged.connect(self._on_source_changed)
        self._combo_target.currentIndexChanged.connect(self._emit_changed)
        self._chk_restart.toggled.connect(self._on_restart_toggled)
        self._spin_restart_threshold.valueChanged.connect(self._emit_changed)

    def _on_source_changed(self, *_) -> None:
        self._update_ocr_restart_warning()
        self._emit_changed()

    def _update_ocr_restart_warning(self) -> None:
        selected = self._combo_source.currentData()
        saved = get_translation_source()
        needs_restart = (
            OCREngine.get_rec_model_for_lang(selected)
            != OCREngine.get_rec_model_for_lang(saved)
        )
        self._lbl_ocr_restart_warn.setVisible(needs_restart)

    def _on_restart_toggled(self, checked: bool) -> None:
        self._spin_restart_threshold.setEnabled(checked)
        self._emit_changed()

    def _set_restart(self, enabled: bool, threshold: int) -> None:
        self._chk_restart.blockSignals(True)
        self._chk_restart.setChecked(enabled)
        self._chk_restart.blockSignals(False)
        self._spin_restart_threshold.setValue(threshold)
        self._spin_restart_threshold.setEnabled(self._chk_restart.isChecked())

    def load(self) -> None:
        set_combo_data(self._combo_source, get_translation_source())
        set_combo_data(self._combo_target, get_translation_target())
        self._set_restart(get_ocr_restart_enabled(), get_ocr_restart_char_threshold())
        self._update_ocr_restart_warning()

    def save(self) -> None:
        set_translation_source(self._combo_source.currentData() or TRANSLATION_SOURCE)
        set_translation_target(self._combo_target.currentData() or TRANSLATION_TARGET)
        set_ocr_restart_enabled(self._chk_restart.isChecked())
        set_ocr_restart_char_threshold(self._spin_restart_threshold.value())

    def reset(self) -> None:
        set_combo_data(self._combo_source, TRANSLATION_SOURCE)
        set_combo_data(self._combo_target, TRANSLATION_TARGET)
        self._set_restart(OCR_RESTART_ENABLED, OCR_RESTART_CHAR_THRESHOLD)
        self._update_ocr_restart_warning()

    def is_modified(self) -> bool:
        return any((
            self._combo_source.currentData() != TRANSLATION_SOURCE,
            self._combo_target.currentData() != TRANSLATION_TARGET,
            self._chk_restart.isChecked() != OCR_RESTART_ENABLED,
            self._spin_restart_threshold.value() != OCR_RESTART_CHAR_THRESHOLD,
        ))
