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
    """O topo do tubo do selim deve seguir o ângulo e comprimento informados."""
    params = FrameParams(
        seat_tube_angle_deg=90.0, seat_tube_length_mm=500.0
    )
    geom = calculate_geometry(params)
    # Ângulo 90° = vertical para cima
    assert abs(geom.seat_tube_top.x - 0.0) < 1e-6
    assert abs(geom.seat_tube_top.y - 500.0) < 1e-6


def test_rear_axle_posicao() -> None:
    """O eixo traseiro deve ficar atrás e abaixo do BB."""
    params = FrameParams(chainstay_length_mm=410.0, bb_drop_mm=70.0)
    geom = calculate_geometry(params)
    assert geom.rear_axle.x < 0  # atrás do BB
    assert geom.rear_axle.y < 0  # abaixo do BB
    # Distância horizontal BB -> eixo traseiro = chainstay (simplificação MVP)
    assert abs(geom.rear_axle.x - (-410.0)) < 0.01
    assert abs(geom.rear_axle.y - (-70.0)) < 0.01


def test_todos_segmentos_presentes() -> None:
    """Todos os 7 segmentos do quadro devem existir."""
    params = FrameParams()
    geom = calculate_geometry(params)
    segs = segments(geom)
    expected = {
        "seat_tube", "top_tube", "head_tube", "down_tube",
        "chainstay", "seat_stay", "fork",
    }
    assert set(segs.keys()) == expected


def test_segmentos_tem_pontos_validos() -> None:
    """Cada segmento deve ter dois pontos distintos."""
    params = FrameParams()
    geom = calculate_geometry(params)
    segs = segments(geom)
    for name, (p1, p2) in segs.items():
        assert p1 != p2, f"Segmento {name} tem pontos iguais"
        assert isinstance(p1.x, float) and isinstance(p1.y, float)
        assert isinstance(p2.x, float) and isinstance(p2.y, float)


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

