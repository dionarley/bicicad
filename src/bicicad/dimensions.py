"""Cotas gráficas do desenho técnico 2D (P0).

Gera linhas de cota com setas, linhas de extensão, textos e arcos de ângulo a
partir dos mesmos nós usados pelo desenho do quadro. O módulo é puro (sem Qt)
para ser compartilhado pelo canvas e pela exportação SVG.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .geometry import FrameGeometry, Point, geometry_metrics

DIM_COLOR = "#6930c3"
DIM_TEXT_COLOR = "#4a2a85"
GROUND_COLOR = "#8a94a3"
EXT_LINE_COLOR = "#b6bdc8"


@dataclass(frozen=True)
class LinearDimension:
    """Cota linear entre dois pontos, com texto e direção da linha."""

    key: str
    label: str
    text: str
    dim_a: Point
    dim_b: Point


@dataclass(frozen=True)
class AngleDimension:
    """Cota angular: arco centrado em ``vertex`` de ``start_deg`` a ``end_deg``."""

    key: str
    label: str
    text: str
    vertex: Point
    start_deg: float
    end_deg: float
    radius: float


@dataclass(frozen=True)
class Dimensions:
    linear: tuple[LinearDimension, ...]
    angles: tuple[AngleDimension, ...]
    ground: tuple[Point, Point]


def arc_points(
    vertex: Point, start_deg: float, end_deg: float, radius: float
) -> list[Point]:
    """Pontos ao longo do arco (graus no referencial matemático, Y para cima)."""
    delta = end_deg - start_deg
    steps = max(8, int(math.ceil(abs(delta) / 5.0)))
    pts: list[Point] = []
    for i in range(steps + 1):
        ang = math.radians(start_deg + delta * i / steps)
        pts.append(Point(vertex.x + radius * math.cos(ang), vertex.y + radius * math.sin(ang)))
    return pts


def _fmt0(value: float) -> str:
    return f"{value:.0f}"


def build_dimensions(geom: FrameGeometry) -> Dimensions:
    """Constrói cotas lineares (9), angulares (2) e linha do solo."""
    p = geom.params
    m = geometry_metrics(geom)
    ang_s = math.radians(p.seat_tube_angle_deg)
    ang_h = math.radians(p.head_tube_angle_deg)
    ground_y = p.bb_drop_mm - p.wheel_radius_mm
    stack_h = m.stack_mm

    # --- Stack: vertical à direita do topo da direção, do nível do BB ao topo.
    stack_x = geom.head_tube_top.x + 70.0
    stack = LinearDimension(
        "stack",
        "Stack",
        f"Stack {_fmt0(m.stack_mm)} mm",
        Point(stack_x, geom.bb.y),
        Point(stack_x, geom.head_tube_top.y),
    )

    # --- Reach: horizontal acima do topo da direção, do eixo do BB ao topo.
    reach_y = geom.head_tube_top.y + 55.0
    reach = LinearDimension(
        "reach",
        "Reach",
        f"Reach {_fmt0(m.reach_mm)} mm",
        Point(geom.bb.x, reach_y),
        Point(geom.head_tube_top.x, reach_y),
    )

    # --- ETT: horizontal na altura do stack entre eixo do selim e direção.
    seat_axis_x_at_stack = -stack_h / math.tan(ang_s)
    ett_y = geom.head_tube_top.y + 110.0
    ett = LinearDimension(
        "ett",
        "ETT",
        f"ETT {_fmt0(m.ett_mm)} mm",
        Point(seat_axis_x_at_stack, ett_y),
        Point(geom.head_tube_top.x, ett_y),
    )

    # --- Wheelbase: horizontal abaixo do solo, entre os dois eixos.
    wb_y = ground_y - 45.0
    wheelbase = LinearDimension(
        "wheelbase",
        "Wheelbase",
        f"Wheelbase {_fmt0(m.wheelbase_mm)} mm",
        Point(geom.rear_axle.x, wb_y),
        Point(geom.front_axle.x, wb_y),
    )

    # --- Front center: horizontal abaixo da wheelbase, do BB ao eixo dianteiro.
    fc_y = ground_y - 95.0
    front_center = LinearDimension(
        "front_center",
        "Front center",
        f"Front center {_fmt0(m.front_center_mm)} mm",
        Point(geom.bb.x, fc_y),
        Point(geom.front_axle.x, fc_y),
    )

    # --- Chainstay: paralela ao tubo, deslocada para baixo (mesmo comprimento).
    dx = geom.rear_axle.x - geom.bb.x
    dy = geom.rear_axle.y - geom.bb.y
    length = math.hypot(dx, dy) or 1.0
    # Normal perpendicular apontando para baixo (afasta a cota do tubo).
    nx, ny = -dy / length, dx / length
    cs_off = 55.0
    chainstay = LinearDimension(
        "chainstay",
        "Chainstay",
        f"Chainstay {_fmt0(p.chainstay_length_mm)} mm",
        Point(geom.bb.x + nx * cs_off, geom.bb.y + ny * cs_off),
        Point(geom.rear_axle.x + nx * cs_off, geom.rear_axle.y + ny * cs_off),
    )

    # --- Queda do BB: vertical entre o nível dos eixos e o BB.
    bb_drop_x = geom.bb.x - 60.0
    bb_drop = LinearDimension(
        "bb_drop",
        "Queda do BB",
        f"Queda BB {_fmt0(m.bb_drop_mm)} mm",
        Point(bb_drop_x, geom.bb.y),
        Point(bb_drop_x, geom.rear_axle.y),
    )

    # --- Standover: vertical do solo ao ponto mais baixo do topo do quadro.
    min_top_y = min(geom.seat_tube_top.y, geom.head_tube_top.y)
    so_x = geom.seat_tube_top.x - 60.0
    standover = LinearDimension(
        "standover",
        "Standover",
        f"Standover {_fmt0(m.standover_mm)} mm",
        Point(so_x, ground_y),
        Point(so_x, min_top_y),
    )

    # --- Offset do garfo: perpendicular, entre fim do eixo e eixo dianteiro.
    offset = LinearDimension(
        "offset",
        "Offset",
        f"Offset {_fmt0(p.fork_offset_mm)} mm",
        Point(geom.fork_axis_end.x, geom.fork_axis_end.y),
        Point(geom.front_axle.x, geom.front_axle.y),
    )

    # --- Ângulos: selim no BB e direção na base do tubo de direção.
    seat_angle = AngleDimension(
        "seat_angle",
        "Ângulo do selim",
        f"Selim {p.seat_tube_angle_deg:.1f}°",
        geom.bb,
        180.0,
        180.0 - p.seat_tube_angle_deg,
        80.0,
    )
    head_angle = AngleDimension(
        "head_angle",
        "Ângulo da direção",
        f"Direção {p.head_tube_angle_deg:.1f}°",
        geom.head_tube_base,
        0.0,
        -p.head_tube_angle_deg,
        70.0,
    )

    # --- Linha do solo, estendida além dos pneus.
    ground_left = geom.rear_axle.x - p.wheel_radius_mm - 40.0
    ground_right = geom.front_axle.x + p.wheel_radius_mm + 40.0
    ground = (Point(ground_left, ground_y), Point(ground_right, ground_y))

    return Dimensions(
        linear=(
            stack,
            reach,
            ett,
            wheelbase,
            front_center,
            chainstay,
            bb_drop,
            standover,
            offset,
        ),
        angles=(seat_angle, head_angle),
        ground=ground,
    )
