"""Tema centralizzato — palette derivata dal logo dell'app.

Charcoal ardesia freddo come base, acciaio per testi e bordi,
oro solo per ornamenti, accento iridescente teal/viola per le
azioni primarie e le selezioni.
"""

from __future__ import annotations

# --- Palette ---
WINDOW = "#181a1e"      # sfondo finestra
BASE = "#1d2025"        # sfondo input/campi
PANEL = "#23262c"       # sfondo groupbox/pannelli
ALT = "#262a31"         # righe alternate
BORDER = "#33383f"      # bordi sottili
TEXT = "#c8cdd4"        # testo principale (acciaio chiaro)
TEXT_DIM = "#8a919c"    # testo secondario
TEAL = "#3fb8a5"        # accento primario (swirl iridescente)
TEAL_HOVER = "#4fd0ba"
TEAL_DARK = "#2a8a7c"
VIOLET = "#7a5fc0"      # accento secondario
GOLD = "#b08d57"        # ornamenti (ingranaggi del logo)
RED = "#a04848"         # distruttivo
RED_HOVER = "#b85858"
ON_ACCENT = "#12151a"   # testo su bottoni accent

# Sfondo finestra (artwork: ingranaggi + incudine + swirl iridescenti)
# File originale usato così com'è: la riduzione di luminosità avviene
# a paint time con un velo scuro (BG_DIM_ALPHA in app.py).
from pathlib import Path as _Path
USE_BACKGROUND = True
_BG = _Path(__file__).resolve().parent.parent / "img" / "background.jpeg"
BG_PATH = str(_BG) if USE_BACKGROUND and _BG.is_file() else ""

# Varianti semi-trasparenti: la texture si intravede sotto i pannelli
PANEL_A = "rgba(35, 38, 44, 0.94)"
BASE_A = "rgba(29, 32, 37, 0.93)"
ALT_A = "rgba(38, 42, 49, 0.90)"
WINDOW_A = "rgba(24, 26, 30, 0.55)"


def apply_theme(app):
    """Applica palette Qt + stylesheet globale all'applicazione."""
    from PySide6.QtGui import QPalette, QColor

    pal = app.palette()
    pal.setColor(QPalette.Window, QColor(WINDOW))
    pal.setColor(QPalette.Base, QColor(BASE))
    pal.setColor(QPalette.AlternateBase, QColor(38, 42, 49, 150))
    pal.setColor(QPalette.Text, QColor(TEXT))
    pal.setColor(QPalette.Button, QColor(PANEL))
    pal.setColor(QPalette.ButtonText, QColor(TEXT))
    pal.setColor(QPalette.WindowText, QColor(TEXT))
    pal.setColor(QPalette.Highlight, QColor(TEAL))
    pal.setColor(QPalette.HighlightedText, QColor(ON_ACCENT))
    pal.setColor(QPalette.ToolTipBase, QColor(PANEL))
    pal.setColor(QPalette.ToolTipText, QColor(TEXT))
    pal.setColor(QPalette.PlaceholderText, QColor(TEXT_DIM))
    pal.setColor(QPalette.Disabled, QPalette.Text, QColor("#5a6068"))
    pal.setColor(QPalette.Disabled, QPalette.ButtonText, QColor("#5a6068"))
    app.setPalette(pal)

    app.setStyleSheet(STYLESHEET)


STYLESHEET = f"""
QDialog {{
    background: {WINDOW};
}}
QGroupBox {{
    background: {PANEL_A};
    border: 1px solid {BORDER};
    border-radius: 6px;
    margin-top: 14px;
    padding-top: 8px;
    font-weight: bold;
    color: {TEXT};
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 10px;
    padding: 0 4px;
    color: {TEAL};
}}
QPushButton {{
    background: {ALT_A};
    color: {TEXT};
    border: 1px solid {BORDER};
    border-radius: 4px;
    padding: 5px 12px;
}}
QPushButton:hover {{ background: #2e333b; border-color: #3d434c; }}
QPushButton:pressed {{ background: #23262c; }}
QPushButton:disabled {{ background: #202329; color: #5a6068; border-color: #2a2e35; }}
QPushButton[primary="true"] {{
    background: {TEAL};
    color: {ON_ACCENT};
    border: none;
    font-weight: bold;
}}
QPushButton[primary="true"]:hover {{ background: {TEAL_HOVER}; }}
QPushButton[primary="true"]:disabled {{ background: #2a3a38; color: #4a5550; }}
QPushButton[danger="true"] {{
    background: #3a2626;
    color: #d8a0a0;
    border: 1px solid {RED};
}}
QPushButton[danger="true"]:hover {{ background: #463030; }}
QPushButton[small="true"] {{ padding: 2px 8px; font-size: 11px; }}
QPushButton[flat="true"] {{ background: transparent; border: 1px solid {BORDER}; }}
QPushButton[flat="true"]:hover {{ background: {ALT}; }}

QPushButton[choice="true"] {{ padding: 6px 10px; font-weight: bold; }}
QPushButton[choice="true"]:checked {{
    background: {TEAL};
    color: {ON_ACCENT};
    border: 1px solid {TEAL_HOVER};
}}

QLineEdit, QComboBox, QSpinBox, QPlainTextEdit, QListWidget {{
    background: {BASE_A};
    color: {TEXT};
    border: 1px solid {BORDER};
    border-radius: 4px;
    padding: 3px 6px;
    selection-background-color: {TEAL};
    selection-color: {ON_ACCENT};
}}
QListWidget {{ padding: 4px; }}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus {{ border-color: {TEAL_DARK}; }}
QComboBox::drop-down {{ border: none; width: 20px; }}
QComboBox QAbstractItemView {{
    background: {PANEL};
    color: {TEXT};
    border: 1px solid {BORDER};
    selection-background-color: {TEAL};
    selection-color: {ON_ACCENT};
}}

QSlider::groove:horizontal {{
    height: 5px;
    background: {BASE};
    border-radius: 2px;
}}
QSlider::handle:horizontal {{
    width: 14px;
    margin: -5px 0;
    border-radius: 7px;
    background: {TEAL};
}}
QSlider::sub-page:horizontal {{ background: {TEAL_DARK}; border-radius: 2px; }}

QCheckBox, QRadioButton {{ color: {TEXT}; spacing: 6px; }}
QCheckBox::indicator, QRadioButton::indicator {{
    width: 15px; height: 15px;
    background: {BASE};
    border: 1px solid {BORDER};
}}
QCheckBox::indicator {{ border-radius: 3px; }}
QRadioButton::indicator {{ border-radius: 8px; }}
QCheckBox::indicator:checked {{
    background: {TEAL};
    border-color: {TEAL};
    image: none;
}}
QRadioButton::indicator:checked {{
    background: {TEAL};
    border: 2px solid {BASE};
}}

QProgressBar {{
    background: {BASE_A};
    border: 1px solid {BORDER};
    border-radius: 4px;
    text-align: center;
    color: {TEXT};
    height: 14px;
}}
QProgressBar::chunk {{ background: {TEAL}; border-radius: 3px; }}

QToolTip {{
    background: {PANEL};
    color: {TEXT};
    border: 1px solid {BORDER};
    padding: 4px;
}}

QToolButton {{
    background: {ALT_A};
    color: {TEXT};
    border: 1px solid {BORDER};
    border-radius: 4px;
    font-size: 10px;
    font-weight: bold;
}}
QToolButton:checked {{
    background: {TEAL};
    color: {ON_ACCENT};
    border: 1px solid {TEAL_HOVER};
}}
QToolButton:hover {{ background: #2e333b; }}

QMenuBar {{ background: transparent; color: {TEXT}; }}
QMenuBar::item:selected {{ background: {ALT}; border-radius: 4px; }}
QMenu {{
    background: {PANEL};
    color: {TEXT};
    border: 1px solid {BORDER};
}}
QMenu::item:selected {{ background: {TEAL}; color: {ON_ACCENT}; }}
"""
