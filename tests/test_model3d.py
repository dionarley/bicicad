"""Testes do modelo 3D paramétrico (Fase 1)."""

from __future__ import annotations

import math

from bicicad.bikefit import FitInput, compute_bike_fit
from bicicad.geometry import FrameParams, calculate_geometry
from bicicad.model3d import (
    BAR_COLOR,
    FRAME_COLOR,
    TIRE_COLOR,
    build_model,
)


def test_modelo_tem_tubos_rodas_e_componentes() -> None:
    params = FrameParams()
    geom = calculate_geometry(params)
    fit = compute_bike_fit(params, FitInput())
    model = build_model(geom, fit)
    assert model.face_count > 500
    assert model.parts() >= {
        "frame",
        "fork",
        "wheel",
        "seatpost",
        "saddle",
        "handlebar",
        "drivetrain",
    }
    colors = {f.color for f in model.faces}
    assert FRAME_COLOR in colors
    assert TIRE_COLOR in colors
    assert BAR_COLOR in colors
    for face in model.faces:
        assert 3 <= len(face.indices) <= 4
        assert all(0 <= i < len(model.vertices) for i in face.indices)


def test_bounds_em_mm_cobrem_rodas_e_largura_do_guidao() -> None:
    params = FrameParams()
    geom = calculate_geometry(params)
    fit = compute_bike_fit(params, FitInput())
    model = build_model(geom, fit)
    low, high = model.bounds()
    r = params.wheel_radius_mm
    # Largura lateral inclui guidão (>= 420 mm) e pedivela.
    assert high[1] - low[1] >= 420.0
    # Altura: do solo até pelo menos o topo da direção.
    ground = params.bb_drop_mm - r
    assert low[2] <= ground + 25.0
    assert high[2] >= geom.head_tube_top.y
    # Comprimento: cobre os dois eixos com pneus.
    assert low[0] <= geom.rear_axle.x - r + 30.0
    assert high[0] >= geom.front_axle.x + r - 30.0


def test_modelo_parametrizado_muda_com_reach() -> None:
    base = build_model(calculate_geometry(FrameParams()))
    other = build_model(calculate_geometry(FrameParams(reach_mm=410.0)))
    assert len(base.vertices) == len(other.vertices)
    assert base.bounds() != other.bounds()
    assert base.vertices != other.vertices


def test_sem_bike_fit_ainda_gera_selim_e_guidao() -> None:
    geom = calculate_geometry(FrameParams())
    model = build_model(geom, None)
    assert {"saddle", "handlebar", "seatpost"} <= model.parts()
    assert model.face_count > 500
