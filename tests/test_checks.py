"""Testes das verificações de montagem (fase 2): folgas, overhang e orçamentos."""

from __future__ import annotations

import pytest

from bicicad.bikefit import FitInput, compute_bike_fit
from bicicad.checks import (
    TIRE_CLEARANCE_MIN_MM,
    check_build,
)
from bicicad.geometry import (
    FRAME_PRESETS,
    FrameParams,
    calculate_geometry,
)


def test_verificacoes_padrao_sem_avisos() -> None:
    params = FrameParams()
    geom = calculate_geometry(params)
    fit = compute_bike_fit(params, FitInput())
    checks = check_build(geom, fit)
    assert checks.tire_clearance_mm > TIRE_CLEARANCE_MIN_MM
    assert checks.fork_crown_gap_mm > TIRE_CLEARANCE_MIN_MM
    assert checks.toe_overlap_mm < 25.0
    assert checks.steerer_required_mm == pytest.approx(
        params.head_tube_length_mm + 15.0 + 20.0 + 40.0 + 5.0
    )
    assert checks.steerer_remaining_mm == pytest.approx(300.0 - 200.0)
    assert checks.seatpost_min_length_mm == pytest.approx(221.72 + 100.0)
    assert checks.warnings == ()


def test_aviso_de_steerer_curto_ou_sem_margem() -> None:
    params = FrameParams(head_tube_length_mm=200.0)
    geom = calculate_geometry(params)
    fit = compute_bike_fit(params, FitInput(spacer_stack_mm=40.0))
    curto = check_build(geom, fit, fork_steerer_length_mm=250.0)
    assert curto.steerer_remaining_mm < 0
    assert any("tubo de direção" in w and "curto" in w for w in curto.warnings)

    no_limite = check_build(geom, fit, fork_steerer_length_mm=curto.steerer_required_mm)
    assert any("tampa" in w or "margem" in w for w in no_limite.warnings)


def test_aviso_de_folga_de_pneu_no_garfo() -> None:
    # Garfo muito curto / roda grande: coroa do garfo encosta no pneu.
    params = FrameParams(
        fork_length_mm=330.0,
        wheel_radius_mm=372.0,
        head_tube_angle_deg=68.0,
        head_tube_length_mm=120.0,
        bb_drop_mm=40.0,
        reach_mm=420.0,
        seat_tube_angle_deg=73.0,
        seat_tube_length_mm=450.0,
    )
    geom = calculate_geometry(params)
    fit = compute_bike_fit(params, FitInput())
    checks = check_build(geom, fit)
    assert checks.fork_crown_gap_mm < TIRE_CLEARANCE_MIN_MM
    assert any("pneu" in w and "garfo" in w for w in checks.warnings)


def test_aviso_de_toe_overlap() -> None:
    params = FrameParams()
    geom = calculate_geometry(params)
    fit = compute_bike_fit(params, FitInput(foot_length_mm=330.0, crank_length_mm=195.0))
    checks = check_build(geom, fit)
    assert checks.toe_overlap_mm > 25.0
    assert any("toe overlap" in w.lower() or "ponta do pé" in w for w in checks.warnings)


def test_aviso_insercao_minima_do_canote() -> None:
    params = FrameParams(seat_tube_length_mm=400.0)
    geom = calculate_geometry(params)
    fit = compute_bike_fit(params, FitInput(seatpost_min_insertion_mm=200.0))
    checks = check_build(geom, fit)
    assert any("inserção" in w for w in checks.warnings)


def test_presets_de_categoria_nao_tem_interferencia_critica() -> None:
    """Modelos de catálogo devem passar nas verificações de folga (tolerância)."""
    for preset in FRAME_PRESETS:
        geom = calculate_geometry(preset.params)
        fit = compute_bike_fit(preset.params, FitInput())
        checks = check_build(geom, fit)
        # Nenhum preset pode ter pneu invadindo o garfo.
        assert checks.fork_crown_gap_mm >= 0.0, preset.key
        assert checks.tire_clearance_mm >= 0.0, preset.key
