"""Identidade visual própria: paleta, contraste AA e ausência de referências."""

from __future__ import annotations

import importlib.util
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "bicicad_theme", _ROOT / "src" / "bicicad" / "gui" / "theme.py"
)
theme = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(theme)


def _luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    channels = [int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
    linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def _contrast(a: str, b: str) -> float:
    l1, l2 = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


def test_paleta_tem_contraste_aa() -> None:
    assert _contrast(theme.INK, theme.PANEL) >= 7.0
    assert _contrast(theme.INK, theme.BG) >= 7.0
    assert _contrast(theme.MUTED, theme.PANEL) >= 4.5
    assert _contrast(theme.MUTED, theme.BG) >= 4.5
    assert _contrast(theme.ACCENT, theme.PANEL) >= 4.5
    assert _contrast(theme.WHITE, theme.ACCENT) >= 4.5
    assert _contrast(theme.ACCENT_DARK, theme.PANEL) >= 7.0
    for state in (theme.OK, theme.WARN, theme.BAD):
        assert _contrast(state, theme.PANEL) >= 4.5
    # Acentos não podem coincidir com a paleta antiga do configurador de referência.
    antigos = {"#6930c3", "#55269f", "#ede5fa", "#eef0f3", "#212529", "#5d6572", "#d3d8df"}
    atuais = {
        theme.BG, theme.PANEL, theme.INK, theme.MUTED,
        theme.LINE, theme.SOFT, theme.ACCENT, theme.ACCENT_DARK, theme.ACCENT_SOFT,
    }
    assert not (antigos & atuais)


def test_fontes_proprias_e_sem_referencia_a_marca_de_terceiros() -> None:
    assert "Carlito" in theme.FONT_BODY
    assert "Caladea" in theme.FONT_DISPLAY
    assert "DejaVu Sans Mono" in theme.FONT_MONO
    root = _ROOT
    paths = [
        root / "README.md",
        root / "src/bicicad/gui/theme.py",
        root / "src/bicicad/gui/main_window.py",
        *sorted((root / "specs").glob("*.md")),
    ]
    for path in paths:
        text = path.read_text(encoding="utf-8").lower()
        assert "kavenz" not in text, str(path.relative_to(root))
