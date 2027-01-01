"""Identidade visual própria do bicicad.

Tema claro de papel técnico: fundo creme, cartões marfim com filete fino,
texto ardósia, acento verde-petróleo, títulos em serifa (Caladea), corpo em
Carlito e números em monoespaçada. Cores de estado: verde (ok), âmbar
(atenção) e vermelho (erro).

Contraste WCAG 2.2 AA/AAA verificado nos tokens:
- texto #1b2a2f sobre #fffdf8 (14,6:1) e #f6f3ec (13,4:1);
- secundário #5a6a70 sobre #fffdf8 (5,5:1) e #f6f3ec (5,1:1);
- acento #0f665e sobre #fffdf8 (6,7:1) e branco sobre acento (6,8:1);
- estados ok (5,2:1), atenção (5,8:1) e erro (6,4:1) sobre cartão.
"""

from __future__ import annotations

# Paleta própria do bicicad (papel técnico + verde-petróleo)
BG = "#f6f3ec"
PANEL = "#fffdf8"
INK = "#1b2a2f"
MUTED = "#5a6a70"
LINE = "#d5d0c3"
SOFT = "#ece7da"
ACCENT = "#0f665e"
ACCENT_DARK = "#0a4c46"
ACCENT_SOFT = "#dfeeeb"
OK = "#1f7a4d"
WARN = "#8a5a00"
BAD = "#b3261e"
WHITE = "#ffffff"

FONT_BODY = '"Carlito", "DejaVu Sans", sans-serif'
FONT_DISPLAY = '"Caladea", "DejaVu Serif", serif'
FONT_MONO = '"DejaVu Sans Mono", "Liberation Mono", monospace'

APP_STYLESHEET = f"""
QMainWindow, QWidget {{
    background: {BG};
    color: {INK};
    font-family: {FONT_BODY};
    font-size: 13px;
}}
QLabel#brand {{
    background: transparent;
    font-family: {FONT_DISPLAY};
    font-size: 30px;
    font-weight: 700;
    color: {INK};
}}
QLabel#subtitle {{
    background: transparent;
    color: {MUTED};
    font-size: 12px;
}}
QLabel#status {{
    background: transparent;
    color: {MUTED};
    font-size: 11px;
}}
QLabel[role="muted"] {{
    background: transparent;
    color: {MUTED};
}}
QLabel[role="value"] {{
    background: transparent;
    font-family: {FONT_MONO};
    font-size: 12px;
    color: {INK};
}}
QLabel[role="warn"] {{
    background: transparent;
    color: {WARN};
}}
QLabel[role="bad"] {{
    background: transparent;
    color: {BAD};
}}
QLabel[role="ok"] {{
    background: transparent;
    color: {OK};
}}
QLabel#resultLabel {{
    background: {SOFT};
    border: 1px solid {LINE};
    border-radius: 6px;
    padding: 10px 12px;
    color: {INK};
}}
QLabel#warningsLabel {{
    background: transparent;
    color: {WARN};
}}
QGroupBox {{
    background: {PANEL};
    border: 1px solid {LINE};
    border-radius: 8px;
    margin-top: 16px;
    padding: 14px 12px 10px 12px;
    font-family: {FONT_DISPLAY};
    font-size: 14px;
    font-weight: 700;
    color: {ACCENT_DARK};
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 12px;
    padding: 0 6px;
    color: {ACCENT_DARK};
    background: transparent;
}}
QScrollArea {{
    border: none;
    background: transparent;
}}
QScrollArea > QWidget > QWidget {{
    background: transparent;
}}
QDoubleSpinBox, QComboBox, QLineEdit {{
    background: {PANEL};
    color: {INK};
    border: 1px solid {LINE};
    border-radius: 4px;
    padding: 4px 8px;
    min-height: 24px;
    selection-background-color: {ACCENT};
    selection-color: {WHITE};
}}
QDoubleSpinBox:focus, QComboBox:focus, QLineEdit:focus {{
    border: 1px solid {ACCENT};
    background: {ACCENT_SOFT};
}}
QComboBox QAbstractItemView {{
    background: {PANEL};
    color: {INK};
    border: 1px solid {LINE};
    selection-background-color: {ACCENT_SOFT};
    selection-color: {INK};
}}
QPushButton {{
    background: {ACCENT};
    color: {WHITE};
    border: 1px solid {ACCENT};
    border-radius: 5px;
    padding: 6px 14px;
    font-weight: 700;
}}
QPushButton:hover {{
    background: {ACCENT_DARK};
}}
QPushButton:pressed {{
    background: {ACCENT_DARK};
}}
QPushButton:focus {{
    border: 2px solid {INK};
}}
QPushButton[role="secondary"] {{
    background: {PANEL};
    color: {INK};
    border: 1px solid {LINE};
    font-weight: 600;
}}
QPushButton[role="secondary"]:hover {{
    border-color: {ACCENT};
    color: {ACCENT_DARK};
}}
QPushButton[role="secondary"]:focus {{
    border: 2px solid {ACCENT};
}}
QMenuBar {{
    background: {BG};
    color: {INK};
    border-bottom: 1px solid {LINE};
    padding: 2px 6px;
}}
QMenuBar::item {{
    background: transparent;
    padding: 4px 10px;
    border-radius: 4px;
}}
QMenuBar::item:selected {{
    background: {ACCENT_SOFT};
}}
QMenu {{
    background: {PANEL};
    color: {INK};
    border: 1px solid {LINE};
    padding: 4px;
}}
QMenu::item {{
    padding: 6px 18px;
    border-radius: 4px;
}}
QMenu::item:selected {{
    background: {ACCENT_SOFT};
}}
QSplitter::handle {{
    background: transparent;
    width: 12px;
}}
QGraphicsView#frameCanvas {{
    background: {PANEL};
    border: 1px solid {LINE};
    border-radius: 8px;
}}
QFrame#headerBar {{
    background: {BG};
    border-bottom: 1px solid {LINE};
}}
QTabWidget::pane {{
    border: none;
    background: transparent;
}}
QTabBar::tab {{
    background: transparent;
    color: {MUTED};
    padding: 6px 14px;
    border-bottom: 2px solid transparent;
    font-family: {FONT_DISPLAY};
    font-size: 13px;
}}
QTabBar::tab:selected {{
    color: {ACCENT_DARK};
    border-bottom: 2px solid {ACCENT};
}}
QTabBar::tab:focus {{
    outline: 1px solid {ACCENT};
}}
QTableWidget {{
    background: {PANEL};
    alternate-background-color: {SOFT};
    color: {INK};
    gridline-color: {LINE};
    border: 1px solid {LINE};
}}
QHeaderView::section {{
    background: {SOFT};
    color: {INK};
    border: none;
    border-bottom: 1px solid {LINE};
    padding: 4px 8px;
    font-weight: 700;
}}
QToolTip {{
    background: {INK};
    color: {PANEL};
    border: none;
    padding: 4px 6px;
}}
"""
