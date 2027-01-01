"""Testes para salvar/abrir projeto (fase 5)."""

from __future__ import annotations

import json

import pytest

from bicicad.bikefit import FitInput, RidingStyle
from bicicad.geometry import FrameParams
from bicicad.project import Project, load_project, save_project
from bicicad.standards import FrameStandards


def test_salvar_e_abrir_projeto_roundtrip(tmp_path) -> None:
    project = Project(
        params=FrameParams(head_tube_angle_deg=71.0, reach_mm=395.0, stack_mm=555.0),
        fit=FitInput(inseam_mm=860.0, riding_style=RidingStyle.POWER, shoulder_width_mm=400.0),
        standards=FrameStandards(bb="bsa73", axle_rear="boost148", brake="disc_flat_160"),
    )
    path = tmp_path / "meu_quadro.bicicad.json"
    save_project(project, str(path))
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["version"] == 1
    loaded = load_project(str(path))
    assert loaded == project


def test_projeto_rejeita_arquivo_invalido(tmp_path) -> None:
    path = tmp_path / "ruim.json"
    path.write_text('{"version": 1, "params": {"head_tube_angle_deg": 10}}', encoding="utf-8")
    with pytest.raises(ValueError):
        load_project(str(path))
