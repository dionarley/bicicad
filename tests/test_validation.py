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


def test_presets_de_roda_baseados_em_iso_etrto() -> None:
    """Presets usam o diâmetro de assento do aro (ISO/ETRTO) + largura do pneu.

    Fonte: tabela ISO/ETRTO (Sheldon Brown, Tire Sizing) — 700C/29": 622 mm,
    650B: 584 mm, 26": 559 mm, 24": 507 mm, 20": 406 mm.
    O raio externo aproximado é BSD/2 + largura do pneu.
    """
    from bicicad.geometry import PARAM_SPECS, WHEEL_PRESETS

    by_label = {p.label: p for p in WHEEL_PRESETS}
    assert by_label["700C x 25"].bsd_mm == 622
    assert by_label["700C x 25"].radius_mm == pytest.approx(336.0)
    assert by_label["29 x 2.25"].bsd_mm == 622
    assert by_label["650B x 47"].bsd_mm == 584
    assert by_label["26 x 2.1"].bsd_mm == 559
    assert by_label["24 x 1.95"].bsd_mm == 507
    assert by_label["20 x 1.75"].bsd_mm == 406

    wheel_field = PARAM_SPECS["wheel_radius_mm"]
    for preset in WHEEL_PRESETS:
        assert preset.radius_mm == pytest.approx(
            preset.bsd_mm / 2 + preset.tire_width_mm
        )
        assert wheel_field.min <= preset.radius_mm <= wheel_field.max


def test_preset_padrao_e_700c_x25() -> None:
    from bicicad.geometry import WHEEL_PRESETS

    assert FrameParams().wheel_radius_mm == pytest.approx(336.0)
    assert WHEEL_PRESETS[0].label == "700C x 25"


@pytest.mark.parametrize(
    "params",
    [
        # Estrada endurance: aro 700C (622) + pneu 28 mm
        FrameParams(
            seat_tube_angle_deg=73.5,
            head_tube_angle_deg=72.0,
            seat_tube_length_mm=560.0,
            head_tube_length_mm=180.0,
            chainstay_length_mm=420.0,
            fork_length_mm=380.0,
            fork_offset_mm=50.0,
            bb_drop_mm=75.0,
            wheel_radius_mm=339.0,
        ),
        # MTB 29" moderno (29 x 2.4): direção 64°, offset 44 mm
        FrameParams(
            seat_tube_angle_deg=76.0,
            head_tube_angle_deg=64.0,
            seat_tube_length_mm=420.0,
            head_tube_length_mm=110.0,
            chainstay_length_mm=435.0,
            fork_length_mm=550.0,
            fork_offset_mm=44.0,
            bb_drop_mm=40.0,
            wheel_radius_mm=372.0,
        ),
        # Gravel 700 x 40: direção 71°, offset 50 mm, drop 78 mm
        FrameParams(
            seat_tube_angle_deg=73.5,
            head_tube_angle_deg=71.0,
            seat_tube_length_mm=540.0,
            head_tube_length_mm=150.0,
            chainstay_length_mm=430.0,
            fork_length_mm=400.0,
            fork_offset_mm=50.0,
            bb_drop_mm=78.0,
            wheel_radius_mm=351.0,
        ),
        # Pista: 700 x 23, drop de BB 55 mm
        FrameParams(
            seat_tube_angle_deg=74.5,
            head_tube_angle_deg=73.5,
            seat_tube_length_mm=540.0,
            head_tube_length_mm=120.0,
            chainstay_length_mm=390.0,
            fork_length_mm=370.0,
            fork_offset_mm=45.0,
            bb_drop_mm=55.0,
            wheel_radius_mm=334.0,
        ),
        # BMX 20 x 2.0: raio 253,8 mm; BB acima da linha dos eixos (-36 mm)
        FrameParams(
            seat_tube_angle_deg=73.0,
            head_tube_angle_deg=74.0,
            seat_tube_length_mm=400.0,
            head_tube_length_mm=110.0,
            chainstay_length_mm=340.0,
            fork_length_mm=330.0,
            fork_offset_mm=32.0,
            bb_drop_mm=-36.0,
            wheel_radius_mm=253.8,
        ),
        # Dobrável/urbana 20 x 1.75: raio 247,5 mm, BB acima dos eixos
        FrameParams(
            seat_tube_angle_deg=73.0,
            head_tube_angle_deg=70.0,
            seat_tube_length_mm=420.0,
            head_tube_length_mm=130.0,
            chainstay_length_mm=400.0,
            fork_length_mm=330.0,
            fork_offset_mm=40.0,
            bb_drop_mm=-20.0,
            wheel_radius_mm=247.5,
        ),
    ],
    ids=["estrada-endurance", "mtb29", "gravel700x40", "pista", "bmx20", "dobravel20"],
)
def test_geometrias_publicadas_reais_sao_aceitas(params: FrameParams) -> None:
    validate_params(params)
    geom = calculate_geometry(params)
    assert abs(geom.front_axle.y - params.bb_drop_mm) < 1e-6
    assert abs(geom.front_axle.y - geom.rear_axle.y) < 1e-6


def test_bb_acima_dos_eixos_e_valido_para_rodas_pequenas() -> None:
    params = FrameParams(
        head_tube_angle_deg=74.0,
        seat_tube_length_mm=400.0,
        head_tube_length_mm=110.0,
        chainstay_length_mm=340.0,
        fork_length_mm=330.0,
        fork_offset_mm=32.0,
        bb_drop_mm=-36.0,
        wheel_radius_mm=253.8,
    )
    validate_params(params)
    geom = calculate_geometry(params)
    # BB height = raio - drop = 289.8 mm (altura típica de BMX 20")
    assert geom.rear_axle.y == pytest.approx(-36.0)
    assert params.wheel_radius_mm - params.bb_drop_mm == pytest.approx(289.8)


def test_tubo_do_selim_inclina_para_tras() -> None:
    """Convenção pública: o ângulo do tubo do selim é medido da horizontal;
    o topo recua em direção à roda traseira (lado -X)."""
    geom = calculate_geometry(FrameParams())
    assert geom.seat_tube_top.x < 0.0
    assert geom.seat_tube_top.y > 0.0
    assert geom.seat_tube_top.x < geom.bb.x
    # Quanto maior o ângulo, mais vertical (menos recuo) fica o tubo.
    steep = calculate_geometry(replace(FrameParams(), seat_tube_angle_deg=79.0))
    slack = calculate_geometry(replace(FrameParams(), seat_tube_angle_deg=67.0))
    assert steep.seat_tube_top.x > slack.seat_tube_top.x
