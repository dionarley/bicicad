"""Tokens visuais e folha de estilo da interface (inspirado no Kavenz Studio).

Tema claro de bancada: fundo cinza-claro, cartões brancos com filete fino,
texto azul-carvao, acento roxo, números em fonte monoespaçada e títulos em
caixa alta condensada. Cores de estado: verde (ok), âmbar (atenção) e
vermelho (erro). Contraste AA: texto #212529 sobre #ffffff / #eef0f3 e
#6930c3 sobre branco (texto de destaque).
"""

from __future__ import annotations

# Tokens de cor (equivalentes às variáveis CSS do Kavenz Studio)
BG = "#eef0f3"
PANEL = "#ffffff"
INK = "#212529"
MUTED = "#5d6572"
LINE = "#d3d8df"
SOFT = "#e4e7ec"
ACCENT = "#6930c3"
ACCENT_DARK = "#55269f"
ACCENT_SOFT = "#ede5fa"
OK = "#2f8a57"
WARN = "#b7791f"
BAD = "#c2412d"

FONT_BODY = '"DejaVu Sans", "Noto Sans", sans-serif'
FONT_DISPLAY = '"DejaVu Sans Condensed", "DejaVu Sans", sans-serif'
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
    font-size: 28px;
    font-weight: 800;
    letter-spacing: 1px;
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
    margin-top: 14px;
    padding: 14px 12px 10px 12px;
    font-family: {FONT_DISPLAY};
    font-size: 12px;
    font-weight: 700;
    color: {MUTED};
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 12px;
    padding: 0 6px;
    color: {MUTED};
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
    selection-color: #ffffff;
}}
QDoubleSpinBox:focus, QComboBox:focus, QLineEdit:focus {{
    border: 1px solid {ACCENT};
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
    color: #ffffff;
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
QPushButton[role="secondary"] {{
    background: {PANEL};
    color: {INK};
    border: 1px solid {LINE};
    font-weight: 600;
}}
QPushButton[role="secondary"]:hover {{
    border-color: {ACCENT};
    color: {ACCENT};
}}
QMenuBar {{
    background: {BG};
    color: {INK};
    border-bottom: 2px solid {INK};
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
    border-bottom: 2px solid {INK};
}}
QToolTip {{
    background: {INK};
    color: #ffffff;
    border: none;
    padding: 4px 6px;
}}
"""
