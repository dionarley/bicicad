"""Testes de validação de parâmetros e geometrias irreais (TDD)."""

from __future__ import annotations

from dataclasses import replace

import pytest

from bicicad.geometry import (
    PARAM_FIELDS,
    FrameParams,
    calculate_geometry,
    validate_params,
)


def test_parametros_padrao_sao_validos() -> None:
    validate_params(FrameParams())


@pytest.mark.parametrize("field", PARAM_FIELDS, ids=lambda f: f.attr)
def test_cada_campo_aceita_limites(field) -> None:
    """Os valores mínimo e máximo de cada campo devem ser aceitos isoladamente."""
    p_min = replace(FrameParams(), **{field.attr: field.min})
    p_max = replace(FrameParams(), **{field.attr: field.max})
    # Não deve falhar por fora da faixa numérica; outras regras podem ou não falhar.
    try:
        validate_params(p_min)
    except ValueError as exc:
        assert "fora" not in str(exc).lower() or field.attr not in str(exc)
    try:
        validate_params(p_max)
    except ValueError as exc:
        assert "fora" not in str(exc).lower() or field.attr not in str(exc)


@pytest.mark.parametrize("field", PARAM_FIELDS, ids=lambda f: f.attr)
def test_rejeita_abaixo_do_minimo(field) -> None:
    params = replace(FrameParams(), **{field.attr: field.min - 1.0})
    with pytest.raises(ValueError, match=field.attr):
        validate_params(params)
    with pytest.raises(ValueError, match=field.attr):
        calculate_geometry(params)


@pytest.mark.parametrize("field", PARAM_FIELDS, ids=lambda f: f.attr)
def test_rejeita_acima_do_maximo(field) -> None:
    params = replace(FrameParams(), **{field.attr: field.max + 1.0})
    with pytest.raises(ValueError, match=field.attr):
        validate_params(params)
    with pytest.raises(ValueError, match=field.attr):
        calculate_geometry(params)


def test_rejeita_trail_irreal() -> None:
    """Ângulo de direção muito íngreme + offset grande + roda pequena → trail ~13 mm."""
    params = replace(
        FrameParams(),
        head_tube_angle_deg=75.0,
        fork_offset_mm=65.0,
        wheel_radius_mm=300.0,
    )
    with pytest.raises(ValueError, match="trail"):
        validate_params(params)


def test_rejeita_tubo_superior_com_inclinacao_irreal() -> None:
    """Canote alto/vertical com frente baixa gera ângulo de tubo superior absurdo."""
    params = replace(
        FrameParams(),
        seat_tube_angle_deg=79.0,
        seat_tube_length_mm=620.0,
        head_tube_angle_deg=62.0,
        head_tube_length_mm=90.0,
        fork_length_mm=340.0,
        fork_offset_mm=65.0,
        bb_drop_mm=20.0,
        wheel_radius_mm=300.0,
    )
    with pytest.raises(ValueError, match="top_tube"):
        validate_params(params)


def test_rejeita_altura_do_bb_irreal() -> None:
    """Roda grande com pouco drop deixa o BB alto demais."""
    params = replace(
        FrameParams(),
        wheel_radius_mm=380.0,
        bb_drop_mm=20.0,
    )
    with pytest.raises(ValueError, match="bb_height"):
        validate_params(params)


@pytest.mark.parametrize(
    "params",
    [
        FrameParams(),  # estrada
        FrameParams(
            seat_tube_angle_deg=76.0,
            head_tube_angle_deg=66.0,
            seat_tube_length_mm=420.0,
            head_tube_length_mm=110.0,
            chainstay_length_mm=435.0,
            fork_length_mm=510.0,
            fork_offset_mm=44.0,
            bb_drop_mm=50.0,
            wheel_radius_mm=370.0,
        ),  # MTB
        FrameParams(
            seat_tube_angle_deg=73.5,
            head_tube_angle_deg=71.0,
            seat_tube_length_mm=540.0,
            head_tube_length_mm=150.0,
            chainstay_length_mm=430.0,
            fork_length_mm=400.0,
            fork_offset_mm=50.0,
            bb_drop_mm=72.0,
            wheel_radius_mm=345.0,
        ),  # gravel
        FrameParams(
            seat_tube_angle_deg=74.5,
            head_tube_angle_deg=73.5,
            seat_tube_length_mm=540.0,
            head_tube_length_mm=120.0,
            chainstay_length_mm=390.0,
            fork_length_mm=370.0,
            fork_offset_mm=45.0,
            bb_drop_mm=60.0,
            wheel_radius_mm=335.0,
        ),  # pista
    ],
    ids=["estrada", "mtb", "gravel", "pista"],
)
def test_presets_realistas_sao_aceitos(params: FrameParams) -> None:
    validate_params(params)
    geom = calculate_geometry(params)
    assert abs(geom.front_axle.y - params.bb_drop_mm) < 1e-6
