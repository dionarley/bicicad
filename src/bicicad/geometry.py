"""Cálculo de geometria do quadro de bicicleta (side view).

Todas as coordenadas em milímetros.
Origem (0, 0) = centro do movimento central (BB).
Eixo X: positivo para frente. Eixo Y: positivo para cima.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict


@dataclass
class FrameParams:
    """Parâmetros de entrada do quadro."""

    seat_tube_angle_deg: float = 73.0
    head_tube_angle_deg: float = 72.5
    seat_tube_length_mm: float = 520.0
    head_tube_length_mm: float = 120.0
    chainstay_length_mm: float = 410.0
    fork_length_mm: float = 390.0
    fork_offset_mm: float = 50.0
    bb_drop_mm: float = 70.0
    wheel_radius_mm: float = 335.0


@dataclass
class Point:
    x: float
    y: float


@dataclass
class FrameGeometry:
    """Nós calculados do quadro."""

    bb: Point
    seat_tube_top: Point
    head_tube_top: Point
    head_tube_base: Point
    rear_axle: Point
    front_axle: Point
    fork_crown: Point
    params: FrameParams


def _deg(deg: float) -> float:
    return math.radians(deg)


def calculate_geometry(params: FrameParams) -> FrameGeometry:
    """Calcula todos os nós do quadro a partir dos parâmetros."""

    # 1. Movimento central (origem)
    bb = Point(0.0, 0.0)

    # 2. Topo do tubo do selim
    st_angle = _deg(params.seat_tube_angle_deg)
    seat_tube_top = Point(
        params.seat_tube_length_mm * math.cos(st_angle),
        params.seat_tube_length_mm * math.sin(st_angle),
    )

    # 3. Base do tubo de direção (parte inferior, no eixo da direção)
    #    Simplificação: base da direção fica alinhada com o topo do canote
    #    via top tube horizontal (stack/reach simplificado para MVP).
    #    Ajuste: usamos reach fixo de 380 mm a partir do BB para o topo da direção.
    reach_mm = 380.0
    stack_mm = seat_tube_top.y + 60.0  # espaço entre canote e direção

    head_tube_top = Point(reach_mm, stack_mm)

    # 4. Base do tubo de direção (abaixo pelo comprimento da direção)
    ht_angle = _deg(params.head_tube_angle_deg)
    head_tube_base = Point(
        head_tube_top.x - params.head_tube_length_mm * math.sin(ht_angle),
        head_tube_top.y - params.head_tube_length_mm * math.cos(ht_angle),
    )

    # 5. Eixo traseiro (para trás e abaixo do BB)
    rear_axle = Point(-params.chainstay_length_mm, -params.bb_drop_mm)

    # 6. Coroa do garfo (onde o garfo se conecta à direção)
    fork_crown = Point(head_tube_base.x, head_tube_base.y)

    # 7. Eixo dianteiro (coroa + comprimento do garfo, com offset)
    front_axle = Point(
        fork_crown.x + params.fork_offset_mm,
        fork_crown.y - params.fork_length_mm,
    )

    return FrameGeometry(
        bb=bb,
        seat_tube_top=seat_tube_top,
        head_tube_top=head_tube_top,
        head_tube_base=head_tube_base,
        rear_axle=rear_axle,
        front_axle=front_axle,
        fork_crown=fork_crown,
        params=params,
    )


def segments(geom: FrameGeometry) -> Dict[str, tuple[Point, Point]]:
    """Retorna os segmentos (tubos) do quadro como pares de pontos."""
    return {
        "seat_tube": (geom.bb, geom.seat_tube_top),
        "top_tube": (geom.seat_tube_top, geom.head_tube_top),
        "head_tube": (geom.head_tube_top, geom.head_tube_base),
        "down_tube": (geom.head_tube_base, geom.bb),
        "chainstay": (geom.bb, geom.rear_axle),
        "seat_stay": (geom.seat_tube_top, geom.rear_axle),
        "fork": (geom.fork_crown, geom.front_axle),
    }
