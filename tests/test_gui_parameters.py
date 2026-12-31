"""Testes da GUI: faixas dos spinboxes e bloqueio de combinações irreais."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

try:
    from PySide6.QtWidgets import QApplication
except Exception as exc:  # pragma: no cover - ambiente sem Qt/libs gráficas
    pytest.skip(f"PySide6/Qt indisponível: {exc}", allow_module_level=True)

from bicicad.geometry import (  # noqa: E402
    PARAM_FIELDS,
    FrameParams,
    validate_params,
)
from bicicad.gui.parameters import ParametersPanel  # noqa: E402


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def test_spinboxes_usam_faixas_realistas_da_geometria(app) -> None:
    panel = ParametersPanel()
    for field in PARAM_FIELDS:
        spin = panel.spins[field.attr]
        assert spin.minimum() == pytest.approx(field.min)
        assert spin.maximum() == pytest.approx(field.max)
        assert spin.value() == pytest.approx(field.default)


def test_combinacao_irreal_e_rejeitada_e_revertida(app) -> None:
    panel = ParametersPanel()
    emitted: list[FrameParams] = []
    panel.parameters_changed.connect(emitted.append)

    panel.spins["head_tube_angle_deg"].setValue(75.0)  # ainda válido
    panel.spins["wheel_radius_mm"].setValue(300.0)  # inválido com defaults
    panel.spins["fork_offset_mm"].setValue(65.0)  # inválido com defaults

    # Valores rejeitados voltam ao último válido; o ângulo válido permanece.
    assert panel.spins["wheel_radius_mm"].value() == pytest.approx(335.0)
    assert panel.spins["fork_offset_mm"].value() == pytest.approx(50.0)
    params = panel.get_parameters()
    assert params == FrameParams(head_tube_angle_deg=75.0)
    validate_params(params)  # não pode gerar geometria inválida
    assert panel.error_label.text() != ""
    assert "trail" in panel.error_label.text()
    assert emitted == [FrameParams(head_tube_angle_deg=75.0)]

    # Voltar a um valor válido limpa o aviso.
    panel.spins["head_tube_angle_deg"].setValue(72.5)
    assert panel.error_label.text() == ""
    assert panel.get_parameters() == FrameParams()
    assert len(emitted) == 2
