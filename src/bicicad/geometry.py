"""Cálculo de geometria do quadro de bicicleta (side view).

Todas as coordenadas em milímetros.
Origem (0, 0) = centro do movimento central (BB).
Eixo X: positivo para frente. Eixo Y: positivo para cima.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict

# Distância horizontal do BB ao topo do tubo de direção (reach do MVP).
REACH_MM = 380.0

# Limites de plausibilidade da geometria resultante.
TRAIL_MIN_MM = 35.0
TRAIL_MAX_MM = 140.0
TOP_TUBE_ANGLE_MIN_DEG = -5.0
TOP_TUBE_ANGLE_MAX_DEG = 25.0
BB_HEIGHT_MIN_MM = 190.0
BB_HEIGHT_MAX_MM = 350.0

_EPS = 1e-9


@dataclass(frozen=True)
class ParamField:
    """Descrição de um parâmetro de entrada: rótulo, faixa e passo."""

    attr: str
    label: str
    default: float
    min: float
    max: float
    step: float


# Fonte única de verdade para os limites usados pela validação e pela GUI.
PARAM_FIELDS: tuple[ParamField, ...] = (
    ParamField(
        "seat_tube_angle_deg", "Ângulo canote de selim (°)", 73.0, 67.0, 79.0, 0.5
    ),
    ParamField("head_tube_angle_deg", "Ângulo direção (°)", 72.5, 62.0, 75.0, 0.5),
    ParamField(
        "seat_tube_length_mm", "Comprimento canote (mm)", 520.0, 400.0, 620.0, 5.0
    ),
    ParamField(
        "head_tube_length_mm", "Comprimento direção (mm)", 120.0, 90.0, 220.0, 5.0
    ),
    ParamField(
        "chainstay_length_mm", "Escória / chainstay (mm)", 410.0, 380.0, 470.0, 5.0
    ),
    ParamField("fork_length_mm", "Comprimento garfo (mm)", 390.0, 340.0, 560.0, 5.0),
    ParamField("fork_offset_mm", "Offset garfo (mm)", 50.0, 30.0, 65.0, 5.0),
    ParamField("bb_drop_mm", "Queda BB (mm)", 70.0, 20.0, 85.0, 5.0),
    ParamField("wheel_radius_mm", "Raio roda (mm)", 335.0, 300.0, 380.0, 5.0),
)

PARAM_SPECS: dict[str, ParamField] = {f.attr: f for f in PARAM_FIELDS}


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


def _trail_mm(params: FrameParams) -> float:
    ang = _deg(params.head_tube_angle_deg)
    return (
        params.wheel_radius_mm * math.cos(ang) - params.fork_offset_mm
    ) / math.sin(ang)


def _stack_mm(params: FrameParams) -> float:
    """Altura do topo do tubo de direção para manter os dois eixos nivelados.

    O eixo dianteiro é calculado ao longo do eixo de direção, com o offset
    perpendicular; o stack é derivado para que ele fique na mesma altura do
    eixo traseiro (Y = bb_drop).
    """
    ang = _deg(params.head_tube_angle_deg)
    return (
        params.bb_drop_mm
        + (params.fork_length_mm + params.head_tube_length_mm) * math.sin(ang)
        - params.fork_offset_mm * math.cos(ang)
    )


def validate_params(params: FrameParams) -> None:
    """Valida faixas numéricas e invariantes geométricas do quadro.

    Lança ValueError com todos os problemas encontrados. Garante que nenhum
    modelo com medidas irreais (fora da faixa ou geometricamente inconsistente)
    seja gerado.
    """
    errors: list[str] = []

    for field in PARAM_FIELDS:
        value = getattr(params, field.attr)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            errors.append(f"{field.attr}: valor não numérico ({value!r})")
            continue
        if not math.isfinite(value):
            errors.append(f"{field.attr}: valor não finito ({value!r})")
            continue
        if value < field.min - _EPS or value > field.max + _EPS:
            errors.append(
                f"{field.attr}: {value:g} fora da faixa realista "
                f"[{field.min:g}, {field.max:g}]"
            )

    if errors:
        raise ValueError("Parâmetros inválidos: " + "; ".join(errors))

    ang_s = _deg(params.seat_tube_angle_deg)
    seat_top_y = params.seat_tube_length_mm * math.sin(ang_s)
    stack = _stack_mm(params)
    ett = REACH_MM + params.seat_tube_length_mm * math.cos(ang_s)
    top_tube_angle = math.degrees(math.atan2(stack - seat_top_y, ett))
    trail = _trail_mm(params)
    bb_height = params.wheel_radius_mm - params.bb_drop_mm

    if not (TRAIL_MIN_MM - _EPS <= trail <= TRAIL_MAX_MM + _EPS):
        errors.append(
            f"trail: {trail:.1f} mm fora da faixa realista "
            f"[{TRAIL_MIN_MM:g}, {TRAIL_MAX_MM:g}] mm"
        )
    if not (
        TOP_TUBE_ANGLE_MIN_DEG - _EPS
        <= top_tube_angle
        <= TOP_TUBE_ANGLE_MAX_DEG + _EPS
    ):
        errors.append(
            f"top_tube: ângulo {top_tube_angle:.1f}° fora da faixa realista "
            f"[{TOP_TUBE_ANGLE_MIN_DEG:g}, {TOP_TUBE_ANGLE_MAX_DEG:g}]°"
        )
    if not (BB_HEIGHT_MIN_MM - _EPS <= bb_height <= BB_HEIGHT_MAX_MM + _EPS):
        errors.append(
            f"bb_height: {bb_height:.1f} mm fora da faixa realista "
            f"[{BB_HEIGHT_MIN_MM:g}, {BB_HEIGHT_MAX_MM:g}] mm"
        )

    if errors:
        raise ValueError("Geometria inválida: " + "; ".join(errors))


def calculate_geometry(params: FrameParams) -> FrameGeometry:
    """Calcula todos os nós do quadro a partir dos parâmetros."""
    validate_params(params)

    # 1. Movimento central (origem)
    bb = Point(0.0, 0.0)

    # 2. Topo do tubo do selim: sobe e recua em relação ao BB
    st_angle = _deg(params.seat_tube_angle_deg)
    seat_tube_top = Point(
        -params.seat_tube_length_mm * math.cos(st_angle),
        params.seat_tube_length_mm * math.sin(st_angle),
    )

    # 3. Topo do tubo de direção: reach fixo e stack derivado do garfo/ângulo
    ht_angle = _deg(params.head_tube_angle_deg)
    head_tube_top = Point(REACH_MM, _stack_mm(params))

    # 4. Base do tubo de direção: desce e avança ao longo do eixo de direção
    head_tube_base = Point(
        head_tube_top.x + params.head_tube_length_mm * math.cos(ht_angle),
        head_tube_top.y - params.head_tube_length_mm * math.sin(ht_angle),
    )

    # 5. Eixo traseiro (para trás e ACIMA do BB, na linha dos eixos)
    rear_axle = Point(-params.chainstay_length_mm, params.bb_drop_mm)

    # 6. Coroa do garfo (base do tubo de direção)
    fork_crown = Point(head_tube_base.x, head_tube_base.y)

    # 7. Eixo dianteiro: desce ao longo do eixo de direção + offset perpendicular
    front_axle = Point(
        fork_crown.x
        + params.fork_length_mm * math.cos(ht_angle)
        + params.fork_offset_mm * math.sin(ht_angle),
        fork_crown.y
        - params.fork_length_mm * math.sin(ht_angle)
        + params.fork_offset_mm * math.cos(ht_angle),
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
