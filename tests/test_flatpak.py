"""Testes de integração do Flatpak local (TDD)."""

from __future__ import annotations

import subprocess

APP_ID = "com.dionarley.bicicad"


def test_flatpak_instalado() -> None:
    """O aplicativo deve estar instalado no Flatpak do usuário."""
    result = subprocess.run(
        ["flatpak", "info", APP_ID],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr


def test_flatpak_smoke_gui() -> None:
    """A GUI deve iniciar em modo offscreen e sair com sucesso."""
    result = subprocess.run(
        [
            "flatpak",
            "run",
            "--env=QT_QPA_PLATFORM=offscreen",
            APP_ID,
            "--smoke-test",
        ],
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 0, result.stderr
    assert "SMOKE_OK" in result.stdout
    assert "GUI_VALIDATION_OK" in result.stdout
