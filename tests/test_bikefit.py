"""Testes das funções de bike fit (TDD)."""

from __future__ import annotations

import math
from dataclasses import replace

import pytest

from bicicad.bikefit import (
    FIT_FIELDS,
    FitInput,
    FitMethod,
    FitResult,
    HandlebarPosition,
    SaddlePosition,
    compute_bike_fit,
    handlebar_position,
    saddle_height_109,
    saddle_height_lemond,
    saddle_position,
    validate_fit_input,
)
from bicicad.geometry import FrameParams, calculate_geometry


def test_saddle_height_lemond() -> None:
    """LeMond: altura do selim (BB → referência do selim) = 0,883 × entreperna."""
    assert saddle_height_lemond(840.0) == pytest.approx(741.72)
    assert saddle_height_lemond(700.0) == pytest.approx(618.1)


def test_saddle_height_109_converte_pedivela() -> None:
    """Regra dos 109%: selim → eixo do pedal no BDC = 1,09 × entreperna.

    Descontando o comprimento do pedivela (que fica abaixo do BB), o resultado
    fica coerente com o método LeMond.
    """
    h = saddle_height_109(840.0, 172.5)
    assert h == pytest.approx(1.09 * 840.0 - 172.5)
    assert h == pytest.approx(743.1)
    assert abs(h - saddle_height_lemond(840.0)) < 1.5
    # Pedivelas mais longos exigem selim um pouco mais baixo no BB.
    assert saddle_height_109(840.0, 180.0) < h


def test_saddle_position_ao_longo_do_tubo_do_selim() -> None:
    frame = FrameParams()
    pos = saddle_position(frame, 741.72, 0.0)
    assert isinstance(pos, SaddlePosition)
    ang = math.radians(frame.seat_tube_angle_deg)
    assert pos.x_mm == pytest.approx(-741.72 * math.cos(ang))
    assert pos.y_mm == pytest.approx(741.72 * math.sin(ang))
    assert pos.setback_mm == pytest.approx(741.72 * math.cos(ang))
    assert math.hypot(pos.x_mm, pos.y_mm) == pytest.approx(741.72)


def test_saddle_rail_offset_move_para_frente_mantendo_altura() -> None:
    frame = FrameParams()
    base = saddle_position(frame, 741.72, 0.0)
    fwd = saddle_position(frame, 741.72, 20.0)
    assert fwd.x_mm > base.x_mm
    assert math.hypot(fwd.x_mm, fwd.y_mm) == pytest.approx(741.72)
    assert fwd.y_mm > base.y_mm  # sobe um pouco ao avançar (arco em torno do BB)


def test_handlebar_position_geometria_da_mesa() -> None:
    frame = FrameParams()
    geom = calculate_geometry(frame)
    pos = handlebar_position(frame, 100.0, -6.0, 20.0)
    assert isinstance(pos, HandlebarPosition)

    alpha = math.radians(frame.head_tube_angle_deg)
    # Espaçadores sobem ao longo do eixo de direção (para trás e para cima).
    clamp_x = geom.head_tube_top.x - 20.0 * math.cos(alpha)
    clamp_y = geom.head_tube_top.y + 20.0 * math.sin(alpha)
    assert pos.clamp_x_mm == pytest.approx(clamp_x)
    assert pos.clamp_y_mm == pytest.approx(clamp_y)

    # Mesa -6° em direção 72,5°: 11,5° acima da horizontal.
    beta = math.radians(-6.0)
    bar_x = clamp_x + 100.0 * math.sin(alpha - beta)
    bar_y = clamp_y + 100.0 * math.cos(alpha - beta)
    assert pos.bar_x_mm == pytest.approx(bar_x)
    assert pos.bar_y_mm == pytest.approx(bar_y)
    assert math.degrees(math.atan2(bar_y - clamp_y, bar_x - clamp_x)) == pytest.approx(
        11.5
    )


def test_mesa_invertida_e_espacadores_alteram_altura_da_barra() -> None:
    frame = FrameParams()
    down = handlebar_position(frame, 100.0, -6.0, 20.0)
    up = handlebar_position(frame, 100.0, 6.0, 20.0)
    assert up.bar_y_mm > down.bar_y_mm
    more_spacers = handlebar_position(frame, 100.0, -6.0, 40.0)
    assert more_spacers.clamp_y_mm > down.clamp_y_mm
    assert more_spacers.bar_y_mm > down.bar_y_mm


def test_compute_bike_fit_padrao() -> None:
    frame = FrameParams()
    fit = FitInput()
    res = compute_bike_fit(frame, fit)
    assert isinstance(res, FitResult)

    h_lemond = 0.883 * 840.0
    h_109 = 1.09 * 840.0 - 172.5
    assert res.saddle_height_lemond_mm == pytest.approx(h_lemond)
    assert res.saddle_height_109_mm == pytest.approx(h_109)
    assert res.saddle_height_mm == pytest.approx(h_lemond)
    assert res.saddle_x_mm == pytest.approx(-h_lemond * math.cos(math.radians(73.0)))
    assert res.saddle_y_mm == pytest.approx(h_lemond * math.sin(math.radians(73.0)))
    assert res.saddle_setback_mm == pytest.approx(h_lemond * math.cos(math.radians(73.0)))
    assert res.exposed_seatpost_mm == pytest.approx(h_lemond - 520.0)

    bar = handlebar_position(frame, 100.0, -6.0, 20.0)
    assert res.bar_x_mm == pytest.approx(bar.bar_x_mm)
    assert res.bar_y_mm == pytest.approx(bar.bar_y_mm)
    assert res.bar_drop_mm == pytest.approx(res.saddle_y_mm - bar.bar_y_mm)
    assert res.saddle_to_bar_reach_mm == pytest.approx(bar.bar_x_mm - res.saddle_x_mm)
    assert res.warnings == ()


def test_metodo_109_muda_altura_do_selim() -> None:
    frame = FrameParams()
    lemond = compute_bike_fit(frame, FitInput(method=FitMethod.LEMOND))
    rule = compute_bike_fit(frame, FitInput(method=FitMethod.RULE_109))
    assert rule.saddle_height_mm == pytest.approx(rule.saddle_height_109_mm)
    assert lemond.saddle_height_mm == pytest.approx(lemond.saddle_height_lemond_mm)
    assert rule.saddle_height_mm > lemond.saddle_height_mm
    assert rule.saddle_y_mm > lemond.saddle_y_mm  # selim mais alto


def test_aviso_de_canote_curto_quadro_grande() -> None:
    frame = FrameParams(seat_tube_length_mm=600.0)
    fit = FitInput(inseam_mm=700.0)  # selim ~618 mm fica só 18 mm acima do topo
    res = compute_bike_fit(frame, fit)
    assert res.exposed_seatpost_mm == pytest.approx(618.1 - 600.0)
    assert res.exposed_seatpost_mm < 70.0
    assert any("canote" in w and "curto" in w for w in res.warnings)


def test_aviso_de_canote_longo_quadro_pequeno() -> None:
    frame = FrameParams(seat_tube_length_mm=400.0)
    fit = FitInput(inseam_mm=1000.0)  # selim ~883 mm → exposto 483 mm
    res = compute_bike_fit(frame, fit)
    assert res.exposed_seatpost_mm == pytest.approx(483.0)
    assert any("canote" in w and "longo" in w for w in res.warnings)


def test_aviso_de_espacadores_acima_do_limite() -> None:
    res = compute_bike_fit(FrameParams(), FitInput(spacer_stack_mm=60.0))
    assert any("espaçador" in w.lower() for w in res.warnings)


def test_compute_bike_fit_propaga_validacao_do_quadro() -> None:
    bad_frame = replace(FrameParams(), head_tube_angle_deg=50.0)
    with pytest.raises(ValueError, match="head_tube_angle_deg"):
        compute_bike_fit(bad_frame, FitInput())


@pytest.mark.parametrize("field", FIT_FIELDS, ids=lambda f: f.attr)
def test_fit_rejeita_abaixo_do_minimo(field) -> None:
    fit = replace(FitInput(), **{field.attr: field.min - 1.0})
    with pytest.raises(ValueError, match=field.attr):
        validate_fit_input(fit)
    with pytest.raises(ValueError, match=field.attr):
        compute_bike_fit(FrameParams(), fit)


@pytest.mark.parametrize("field", FIT_FIELDS, ids=lambda f: f.attr)
def test_fit_rejeita_acima_do_maximo(field) -> None:
    fit = replace(FitInput(), **{field.attr: field.max + 1.0})
    with pytest.raises(ValueError, match=field.attr):
        validate_fit_input(fit)
    with pytest.raises(ValueError, match=field.attr):
        compute_bike_fit(FrameParams(), fit)


def test_fit_rejeita_metodo_desconhecido() -> None:
    fit = replace(FitInput(), method="invalido")
    with pytest.raises(ValueError, match="method"):
        validate_fit_input(fit)


def test_fit_aceita_limites() -> None:
    for field in FIT_FIELDS:
        for value in (field.min, field.max):
            validate_fit_input(replace(FitInput(), **{field.attr: value}))


# --- Sugestões baseadas no artigo (Adriano Leonardi / escola clássica) ---


def test_entreperna_medida_descalca_soma_solado() -> None:
    """Entreperna descalça + solado = entreperna com calçado de pedal."""
    frame = FrameParams()
    sem_solado = compute_bike_fit(frame, FitInput(inseam_mm=840.0, shoe_stack_mm=0.0))
    descalco = compute_bike_fit(frame, FitInput(inseam_mm=820.0, shoe_stack_mm=20.0))
    assert descalco.effective_inseam_mm == pytest.approx(840.0)
    assert descalco.saddle_height_mm == pytest.approx(sem_solado.saddle_height_mm)
    assert descalco.saddle_height_mm == pytest.approx(0.883 * 840.0)


def test_classificacao_do_tronco_pela_razao_altura_entreperna() -> None:
    """Razão altura/entreperna: <2,0 curto; 2,0–2,2 proporcional; >2,2 longo."""
    frame = FrameParams()
    curto = compute_bike_fit(frame, FitInput(rider_height_mm=1700.0, inseam_mm=900.0))
    assert curto.torso_ratio == pytest.approx(1700.0 / 900.0)
    assert curto.torso_type == "curto"

    prop = compute_bike_fit(frame, FitInput(rider_height_mm=1800.0, inseam_mm=900.0))
    assert prop.torso_ratio == pytest.approx(2.0)
    assert prop.torso_type == "proporcional"

    prop2 = compute_bike_fit(frame, FitInput(rider_height_mm=1980.0, inseam_mm=900.0))
    assert prop2.torso_type == "proporcional"

    longo = compute_bike_fit(frame, FitInput(rider_height_mm=2000.0, inseam_mm=900.0))
    assert longo.torso_ratio == pytest.approx(2000.0 / 900.0)
    assert longo.torso_type == "longo"


def test_sugestao_de_pedivela_pela_tabela_e_estilo() -> None:
    """Tabela clássica por entreperna e ajuste de estilo (+5 força / -5 cadência)."""
    from bicicad.bikefit import RidingStyle, suggested_crank_length

    assert suggested_crank_length(730.0, RidingStyle.BALANCED) == pytest.approx(170.0)
    assert suggested_crank_length(740.0, RidingStyle.BALANCED) == pytest.approx(175.0)
    assert suggested_crank_length(810.0, RidingStyle.BALANCED) == pytest.approx(175.0)
    assert suggested_crank_length(840.0, RidingStyle.BALANCED) == pytest.approx(175.0)
    assert suggested_crank_length(860.0, RidingStyle.BALANCED) == pytest.approx(175.0)
    assert suggested_crank_length(870.0, RidingStyle.BALANCED) == pytest.approx(180.0)
    # Estilo: força pede 5 mm mais longo; cadência 5 mm mais curto.
    assert suggested_crank_length(840.0, "power") == pytest.approx(180.0)
    assert suggested_crank_length(840.0, "cadence") == pytest.approx(170.0)

    res = compute_bike_fit(FrameParams(), FitInput(riding_style=RidingStyle.POWER))
    assert res.recommended_crank_mm == pytest.approx(180.0)
    # Entreperna com solado conta para a tabela.
    res2 = compute_bike_fit(
        FrameParams(), FitInput(inseam_mm=840.0, shoe_stack_mm=30.0)
    )
    assert res2.recommended_crank_mm == pytest.approx(180.0)


def test_largura_sugerida_do_guidao_e_recuo_e_inclinacao() -> None:
    """Guidão sugerido = largura dos ombros; recuo/inclinação clássicos."""
    res = compute_bike_fit(FrameParams(), FitInput(shoulder_width_mm=400.0))
    assert res.recommended_bar_width_mm == pytest.approx(400.0)
    assert res.recommended_saddle_tilt_min_deg == pytest.approx(-2.0)
    assert res.recommended_saddle_tilt_max_deg == pytest.approx(-1.0)
    assert res.warnings == ()


def test_estimativa_kops_e_flexao_do_joelho() -> None:
    """Modelo 2D estima joelho x eixo do pedal e flexão no BDC."""
    frame = FrameParams()
    base = compute_bike_fit(frame, FitInput())
    assert 5.0 < base.knee_over_pedal_mm < 25.0
    assert 25.0 < base.knee_flexion_bdc_deg < 42.0
    # Coordenadas do manequim: hip acima do selim, joelho à frente.
    assert base.hip_y_mm == pytest.approx(base.saddle_y_mm + 80.0)
    assert base.knee_y_mm < base.hip_y_mm
    assert base.ankle_y_mm < base.knee_y_mm
    assert base.knee_x_mm > base.hip_x_mm

    # Avançar o selim move o joelho para frente; recuar para trás.
    fwd = compute_bike_fit(frame, FitInput(saddle_rail_offset_mm=30.0))
    back = compute_bike_fit(frame, FitInput(saddle_rail_offset_mm=-30.0))
    assert fwd.knee_over_pedal_mm > base.knee_over_pedal_mm > back.knee_over_pedal_mm

    # Selim mais alto (entreperna maior) estende mais o joelho no BDC.
    high = compute_bike_fit(frame, FitInput(inseam_mm=880.0))
    assert high.knee_flexion_bdc_deg < base.knee_flexion_bdc_deg


def test_angulo_ombro_tronco_braco() -> None:
    """Critério clássico de ~90° entre tronco e braço, com estimativa 2D."""
    fit = compute_bike_fit(FrameParams(), FitInput()).shoulder_angle_deg
    assert 70.0 <= fit <= 95.0
    # Mesa mais longa aproxima o ângulo de 90° no padrão.
    longa = compute_bike_fit(FrameParams(), FitInput(stem_length_mm=130.0)).shoulder_angle_deg
    assert longa != fit


def test_avisos_das_sugestoes_classicas() -> None:
    # Taquino com eixo do pedal avançado em relação à bola do pé.
    avancado = compute_bike_fit(FrameParams(), FitInput(cleat_offset_mm=10.0))
    assert any("taquino" in w and "avançado" in w for w in avancado.warnings)
    # Selim com ponta para cima.
    inclinado = compute_bike_fit(FrameParams(), FitInput(saddle_tilt_deg=3.0))
    assert any("selim" in w and "inclinação" in w for w in inclinado.warnings)
    # Selim muito recuado/avançado em relação ao KOPS (via trilho extremo).
    recuado = compute_bike_fit(
        FrameParams(seat_tube_angle_deg=66.0),
        FitInput(saddle_rail_offset_mm=-30.0),
    )
    assert any("joelho" in w for w in recuado.warnings)
    # Pedivela muito diferente do sugerido.
    curto = compute_bike_fit(FrameParams(), FitInput(crank_length_mm=150.0))
    assert any("pedivela" in w and "sugerido" in w for w in curto.warnings)


def test_fit_rejeita_estilo_desconhecido() -> None:
    with pytest.raises(ValueError, match="riding_style"):
        validate_fit_input(FitInput(riding_style="invalido"))
