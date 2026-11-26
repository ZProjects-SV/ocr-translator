# OCR Translator - Copyright (C) 2026 ZProjects - AGPL-3.0-or-later
"""Clase base de las páginas de preferencias.

Contrato que cumple cada página (así la ventana principal no conoce
los detalles internos de ninguna):
    changed        -> señal: el usuario modificó algo
    load()         -> leer valores guardados y mostrarlos
    save()         -> guardar valores en preferences
    reset()        -> volver a los valores por defecto (sin guardar)
    is_modified()  -> True si difiere de los valores por defecto
    stop_runtime() -> detener timers u otros recursos al cerrar
"""
from __future__ import annotations

from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel
from PySide6.QtCore import Signal

from ..styles import STYLE_TITLE, STYLE_SUBLABEL


class BasePage(QWidget):
    changed = Signal()

    def __init__(self, title_text: str, subtitle_text: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.layout_ = QVBoxLayout(self)
        self.layout_.setContentsMargins(16, 16, 16, 16)
        self.layout_.setSpacing(10)

        title = QLabel(title_text)
        title.setStyleSheet(STYLE_TITLE)
        subtitle = QLabel(subtitle_text)
        subtitle.setStyleSheet(STYLE_SUBLABEL)
        subtitle.setWordWrap(True)

        self.layout_.addWidget(title)
        self.layout_.addWidget(subtitle)
        self.layout_.addSpacing(6)

    def _emit_changed(self, *_) -> None:
        self.changed.emit()

    # --- contrato (las páginas lo sobrescriben) ---
    def load(self) -> None: ...
    def save(self) -> None: ...
    def reset(self) -> None: ...
    def is_modified(self) -> bool:
        return False
    def stop_runtime(self) -> None: ...
