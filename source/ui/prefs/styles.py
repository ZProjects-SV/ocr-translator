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
"""Estilos visuales reutilizables de la ventana de preferencias."""

STYLE_LABEL = "color: #ffffff;"
STYLE_SUBLABEL = "color: #c0c0c0; font-size: 11px;"
STYLE_TITLE = "color: #ffffff; font-size: 14px; font-weight: 600;"

STYLE_BTN_COLOR = """
    QPushButton {
        border: 2px solid #555555;
        border-radius: 4px;
        min-width: 64px;
        min-height: 26px;
    }
    QPushButton:hover { border-color: #0078d4; }
"""

STYLE_SIDEBAR = """
    QListWidget {
        background-color: #202020;
        color: #ffffff;
        border: 1px solid #444444;
    }
    QListWidget::item { padding: 8px 6px; }
    QListWidget::item:selected {
        background-color: #0078d4;
        color: #ffffff;
    }
"""

STYLE_SEPARATOR = "background-color: #444444;"

STYLE_BTN_SAVE = """
    QPushButton {
        background-color: #0078d4;
        color: #ffffff;
        border: none;
        border-radius: 4px;
        padding: 6px 18px;
        font-weight: 600;
        margin-left: 12px;
    }
    QPushButton:hover { background-color: #1084d8; }
    QPushButton:pressed { background-color: #005fa3; }
"""

STYLE_BTN_CANCEL = """
    QPushButton {
        background-color: #3a3a3a;
        color: #ffffff;
        border: 1px solid #555555;
        border-radius: 4px;
        padding: 6px 18px;
    }
    QPushButton:hover { background-color: #484848; }
"""

STYLE_BTN_RESET = """
    QPushButton {
        background-color: #3a3a3a;
        color: #888888;
        border: 1px solid #444444;
        border-radius: 4px;
        padding: 6px 18px;
    }
    QPushButton:enabled {
        background-color: #7a6010;
        color: #ffd700;
        border: 1px solid #d4a800;
    }
    QPushButton:enabled:hover {
        background-color: #9a7a14;
        border-color: #ffd700;
    }
    QPushButton:enabled:pressed {
        background-color: #4a3a08;
    }
    QPushButton:disabled {
        color: #555555;
    }
"""

STYLE_FONTCOMBO = """
    QFontComboBox {
        background-color: #3a3a3a;
        color: #ffffff;
        border: 1px solid #555555;
        border-radius: 4px;
        padding: 4px 6px;
    }
    QFontComboBox:focus { border: 1px solid #0078d4; }
    QFontComboBox:hover { border-color: #0078d4; }
    QFontComboBox::drop-down { width: 0px; border: none; }
    QFontComboBox QAbstractItemView {
        background-color: #3a3a3a;
        color: #ffffff;
        selection-background-color: #0078d4;
        border: 1px solid #555555;
    }
"""

STYLE_LANG_COMBO = """
    QComboBox {
        background-color: #3a3a3a;
        color: #ffffff;
        border: 1px solid #555555;
        border-radius: 4px;
        padding: 4px 24px 4px 8px;
        min-width: 180px;
    }
    QComboBox:hover, QComboBox:focus { border-color: #0078d4; }
    QComboBox::drop-down {
        subcontrol-origin: padding;
        subcontrol-position: right center;
        width: 20px;
        border-left: 1px solid #555555;
    }
    QComboBox::down-arrow {
        image: none;
        width: 0;
        height: 0;
        border-left: 4px solid transparent;
        border-right: 4px solid transparent;
        border-top: 6px solid #aaaaaa;
        margin-right: 4px;
    }
    QComboBox QAbstractItemView {
        background-color: #2e2e2e;
        color: #ffffff;
        selection-background-color: #0078d4;
        selection-color: #ffffff;
        border: 1px solid #555555;
        outline: none;
    }
    QComboBox QAbstractItemView::item {
        padding: 6px 10px;
        min-height: 24px;
    }
"""

STYLE_HOTKEY_EDIT = """
    QLineEdit {
        background-color: #3a3a3a;
        color: #ffffff;
        border: 1px solid #555555;
        border-radius: 4px;
        padding: 4px 6px;
    }
    QLineEdit:hover { border-color: #0078d4; }
"""

STYLE_HOTKEY_CLEAR = """
    QPushButton {
        background-color: #3a3a3a;
        color: #888888;
        border: 1px solid #444444;
        border-radius: 4px;
        font-size: 10px;
    }
    QPushButton:hover {
        background-color: #5a2020;
        color: #ff6666;
        border-color: #883333;
    }
"""

STYLE_SCALE_SLIDER = """
    QSlider::groove:horizontal {
        height: 6px;
        background: #3a3a3a;
        border: 1px solid #555555;
        border-radius: 3px;
    }
    QSlider::sub-page:horizontal {
        background: #0078d4;
        border-radius: 3px;
    }
    QSlider::handle:horizontal {
        background: #ffffff;
        border: 1px solid #0078d4;
        width: 14px;
        height: 14px;
        margin: -5px 0;
        border-radius: 7px;
    }
    QSlider::handle:horizontal:hover {
        background: #cce6ff;
    }
"""
