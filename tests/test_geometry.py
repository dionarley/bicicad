"""Testes para o módulo de geometria do quadro (TDD)."""

from __future__ import annotations

import math

from bicicad.geometry import FrameParams, calculate_geometry, segments


def test_bb_origem() -> None:
    """O movimento central deve estar em (0, 0)."""
    params = FrameParams()
    geom = calculate_geometry(params)
    assert geom.bb.x == 0.0
    assert geom.bb.y == 0.0


def test_seat_tube_top_posicao() -> None:
    """O topo do tubo do selim fica acima e atrás do BB, conforme o ângulo."""
    params = FrameParams(seat_tube_angle_deg=73.0, seat_tube_length_mm=520.0)
    geom = calculate_geometry(params)
    ang = math.radians(73.0)
    assert geom.seat_tube_top.x < 0  # atrás do BB
    assert geom.seat_tube_top.y > 0  # acima do BB
    assert abs(geom.seat_tube_top.x - (-520.0 * math.cos(ang))) < 1e-6
    assert abs(geom.seat_tube_top.y - (520.0 * math.sin(ang))) < 1e-6


def test_rear_axle_acima_do_bb() -> None:
    """O eixo traseiro fica atrás do BB e ACIMA dele (bb_drop)."""
    params = FrameParams(chainstay_length_mm=410.0, bb_drop_mm=70.0)
    geom = calculate_geometry(params)
    assert geom.rear_axle.x < 0
    assert geom.rear_axle.y > 0
    assert abs(geom.rear_axle.x - (-410.0)) < 0.01
    assert abs(geom.rear_axle.y - 70.0) < 0.01


def test_head_tube_angulo_correto() -> None:
    """A direção desce para frente, com ângulo em relação à horizontal."""
    params = FrameParams(head_tube_angle_deg=72.5, head_tube_length_mm=120.0)
    geom = calculate_geometry(params)
    dx = geom.head_tube_base.x - geom.head_tube_top.x
    dy = geom.head_tube_base.y - geom.head_tube_top.y
    ang = math.radians(72.5)
    assert dx > 0  # base à frente do topo
    assert dy < 0  # base abaixo do topo
    assert abs(dx - 120.0 * math.cos(ang)) < 1e-6
    assert abs(dy - (-120.0 * math.sin(ang))) < 1e-6


def test_eixos_alinhados_na_mesma_altura() -> None:
    """As duas rodas devem ter o mesmo centro de altura (Y = bb_drop)."""
    params = FrameParams()
    geom = calculate_geometry(params)
    assert abs(geom.front_axle.y - geom.rear_axle.y) < 1e-6
    assert abs(geom.front_axle.y - params.bb_drop_mm) < 1e-6
    assert abs(geom.rear_axle.y - params.bb_drop_mm) < 1e-6


def test_eixo_dianteiro_a_frente_do_bb() -> None:
    """O eixo dianteiro deve ficar à frente do BB e à frente do eixo traseiro."""
    geom = calculate_geometry(FrameParams())
    assert geom.front_axle.x > 0
    assert geom.front_axle.x > geom.rear_axle.x


def test_trail_padrao_realista() -> None:
    """O trail do quadro padrão deve ser positivo e plausível (~53 mm)."""
    params = FrameParams()
    geom = calculate_geometry(params)
    ang = math.radians(params.head_tube_angle_deg)
    trail = (
        params.wheel_radius_mm * math.cos(ang) - params.fork_offset_mm
    ) / math.sin(ang)
    assert 45.0 < trail < 60.0
    # O eixo dianteiro fica atrás da interseção do eixo de direção com o solo
    ground_y = params.bb_drop_mm - params.wheel_radius_mm
    crown = geom.fork_crown
    # reta do eixo de direção passando pela coroa
    t = (ground_y - crown.y) / (-math.sin(ang))
    axis_ground_x = crown.x + t * math.cos(ang)
    assert 40.0 < axis_ground_x - geom.front_axle.x < 70.0


def test_todos_segmentos_presentes() -> None:
    """Todos os 7 segmentos do quadro devem existir."""
    geom = calculate_geometry(FrameParams())
    segs = segments(geom)
    expected = {
        "seat_tube", "top_tube", "head_tube", "down_tube",
        "chainstay", "seat_stay", "fork",
    }
    assert set(segs.keys()) == expected


def test_segmentos_tem_pontos_validos() -> None:
    """Cada segmento deve ter dois pontos distintos e comprimento realista."""
    geom = calculate_geometry(FrameParams())
    segs = segments(geom)
    for name, (p1, p2) in segs.items():
        assert p1 != p2, f"Segmento {name} tem pontos iguais"
        assert isinstance(p1.x, float) and isinstance(p1.y, float)
        assert isinstance(p2.x, float) and isinstance(p2.y, float)
        length = math.hypot(p2.x - p1.x, p2.y - p1.y)
        assert length > 50.0, f"Segmento {name} curto demais: {length}"


def test_mudar_parametros_altera_geometria() -> None:
    """Mudar o comprimento do chainstay deve mover o eixo traseiro."""
    p1 = FrameParams(chainstay_length_mm=400.0, bb_drop_mm=70.0)
    p2 = FrameParams(chainstay_length_mm=450.0, bb_drop_mm=70.0)
    g1 = calculate_geometry(p1)
    g2 = calculate_geometry(p2)
    assert g2.rear_axle.x < g1.rear_axle.x  # mais longo = mais para trás


def test_fork_offset_move_eixo_dianteiro() -> None:
    """Aumentar o offset do garfo deve mover o eixo dianteiro para frente."""
    p1 = FrameParams(fork_offset_mm=40.0, fork_length_mm=390.0)
    p2 = FrameParams(fork_offset_mm=60.0, fork_length_mm=390.0)
    g1 = calculate_geometry(p1)
    g2 = calculate_geometry(p2)
    assert g2.front_axle.x > g1.front_axle.x
    # O eixo continua na altura das rodas
    assert abs(g2.front_axle.y - 70.0) < 1e-6
