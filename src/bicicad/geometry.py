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
TRAIL_MAX_MM = 155.0
TOP_TUBE_ANGLE_MIN_DEG = -5.0
TOP_TUBE_ANGLE_MAX_DEG = 25.0
BB_HEIGHT_MIN_MM = 220.0
BB_HEIGHT_MAX_MM = 340.0

_EPS = 1e-9

# Linha auxiliar imaginária: paralela à direção/garfo, passando pelo eixo
# dianteiro; desenhada segmentada (tracejada) em vermelho.
AXLE_LINE_COLOR = "#d00000"
AXLE_LINE_DASHARRAY = "8 6"


@dataclass(frozen=True)
class ParamField:
    """Descrição de um parâmetro de entrada: rótulo, faixa e passo."""

    attr: str
    label: str
    default: float
    min: float
    max: float
    step: float
    help: str = ""


@dataclass(frozen=True)
class WheelPreset:
    """Tamanho de roda normalizado ISO/ETRTO.

    ``bsd_mm`` é o diâmetro de assento do aro (bead seat diameter) e
    ``tire_width_mm`` a largura do pneu, que em boa aproximação é também a
    altura da seção acima do aro. Logo o raio externo é ``bsd/2 + largura``.
    """

    label: str
    bsd_mm: float
    tire_width_mm: float

    @property
    def radius_mm(self) -> float:
        return self.bsd_mm / 2.0 + self.tire_width_mm


# Diâmetros de assento ISO/ETRTO (Sheldon Brown, "Tire Sizing"):
# 700C/29" = 622, 650B/27,5" = 584, 26" = 559, 24" = 507, 20" = 406 mm.
WHEEL_PRESETS: tuple[WheelPreset, ...] = (
    WheelPreset("700C x 25", 622.0, 25.0),
    WheelPreset("700C x 23", 622.0, 23.0),
    WheelPreset("700C x 28", 622.0, 28.0),
    WheelPreset("700C x 32", 622.0, 32.0),
    WheelPreset("700C x 35", 622.0, 35.0),
    WheelPreset("700C x 40", 622.0, 40.0),
    WheelPreset("700C x 50", 622.0, 50.0),
    WheelPreset("29 x 2.25", 622.0, 57.0),
    WheelPreset("29 x 2.4", 622.0, 61.0),
    WheelPreset("650B x 47", 584.0, 47.0),
    WheelPreset("27.5 x 2.4", 584.0, 61.0),
    WheelPreset("26 x 2.1", 559.0, 53.0),
    WheelPreset("24 x 1.95", 507.0, 49.5),
    WheelPreset("20 x 1.75", 406.0, 44.5),
    WheelPreset("20 x 2.0", 406.0, 50.8),
)


# Fonte única de verdade para os limites usados pela validação e pela GUI.
# Faixas baseadas em geometrias publicadas:
# - Wikipedia "Bicycle and motorcycle geometry": direção 62–70° em MTB,
#   71,25–74° em estrada, 72,5–74° em pista; offset de garfo 40–50 mm em
#   estrada e ~76 mm em roadsters.
# - Wikipedia "Bicycle frame": roadsters com selim/direção ~66–67°; pista com
#   queda de BB 50–60 mm; estrada com selim mais íngreme que turismo.
# - Sheldon Brown (ISO/ETRTO): raios externos de 20 pol (~248 mm) a 29 x 2.4
#   (~372 mm) e 700C x 50 (~361 mm).
PARAM_FIELDS: tuple[ParamField, ...] = (
    ParamField(
        "seat_tube_angle_deg",
        "Ângulo tubo selim (°)",
        73.0,
        66.0,
        79.0,
        0.5,
        "Medido da horizontal no BB; o topo recua em direção à roda traseira. "
        "Estrada/pista ~73–75°, MTB ~74–76°, urbano/roadster ~66–72°.",
    ),
    ParamField(
        "head_tube_angle_deg",
        "Ângulo direção (°)",
        72.5,
        62.0,
        75.0,
        0.5,
        "Medido da horizontal; 90° seria vertical. Estrada ~71–74°, "
        "MTB moderno ~62–66°.",
    ),
    ParamField(
        "seat_tube_length_mm",
        "Comprimento tubo selim (mm)",
        520.0,
        400.0,
        620.0,
        5.0,
        "Centro do BB até o topo do tubo do selim, ao longo do eixo do tubo.",
    ),
    ParamField(
        "head_tube_length_mm",
        "Comprimento direção (mm)",
        120.0,
        90.0,
        220.0,
        5.0,
        "Topo à base do tubo de direção.",
    ),
    ParamField(
        "chainstay_length_mm",
        "Escora / chainstay (mm)",
        410.0,
        320.0,
        480.0,
        5.0,
        "Distância horizontal do BB ao eixo traseiro. Estrada ~405–420 mm, "
        "pista ~390 mm, MTB/gravel ~430–440 mm, BMX 20 pol ~340–370 mm.",
    ),
    ParamField(
        "fork_length_mm",
        "Comprimento garfo (mm)",
        390.0,
        320.0,
        560.0,
        5.0,
        "Da coroa ao eixo dianteiro, paralelo ao eixo de direção. "
        "Estrada ~370–380 mm, MTB com suspensão ~480–560 mm.",
    ),
    ParamField(
        "fork_offset_mm",
        "Offset garfo (mm)",
        50.0,
        30.0,
        80.0,
        5.0,
        "Avanço perpendicular do eixo dianteiro em relação ao eixo de "
        "direção (rake). Estrada 40–50 mm; roadster ~76 mm.",
    ),
    ParamField(
        "bb_drop_mm",
        "Queda BB (mm)",
        70.0,
        -40.0,
        85.0,
        5.0,
        "Quanto o BB fica abaixo da linha dos eixos. Estrada ~65–75 mm, "
        "pista ~50–60 mm, MTB ~30–60 mm; negativo em BMX/rodas 20 pol "
        "(BB acima dos eixos).",
    ),
    ParamField(
        "wheel_radius_mm",
        "Raio roda (mm)",
        336.0,
        240.0,
        385.0,
        1.0,
        "Raio externo do pneu montado: diâmetro do aro ISO/ETRTO / 2 + "
        "largura do pneu. Use a lista de presets ao lado.",
    ),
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
    wheel_radius_mm: float = 336.0


@dataclass(frozen=True)
class FramePreset:
    """Modelo de geometria de quadro por categoria/esporte."""

    key: str
    label: str
    category: str
    params: FrameParams


# Modelos de quadro por categoria. Valores típicos de geometrias publicadas
# (Wikipedia "Bicycle and motorcycle geometry" / "Bicycle frame", BikeCAD e
# catálogos de fabricantes), todos validados por ``validate_params``.
FRAME_PRESETS: tuple[FramePreset, ...] = (
    FramePreset(
        "estrada_corrida",
        "Estrada corrida",
        "Estrada",
        FrameParams(),  # 700C x 25, direção e selim 73/72,5°
    ),
    FramePreset(
        "estrada_endurance",
        "Estrada endurance",
        "Estrada",
        FrameParams(
            seat_tube_angle_deg=73.5,
            head_tube_angle_deg=72.0,
            seat_tube_length_mm=560.0,
            head_tube_length_mm=180.0,
            chainstay_length_mm=420.0,
            fork_length_mm=380.0,
            fork_offset_mm=50.0,
            bb_drop_mm=75.0,
            wheel_radius_mm=339.0,  # 700C x 28
        ),
    ),
    FramePreset(
        "gravel",
        "Gravel",
        "Gravel",
        FrameParams(
            seat_tube_angle_deg=73.5,
            head_tube_angle_deg=71.0,
            seat_tube_length_mm=540.0,
            head_tube_length_mm=150.0,
            chainstay_length_mm=430.0,
            fork_length_mm=400.0,
            fork_offset_mm=50.0,
            bb_drop_mm=78.0,
            wheel_radius_mm=351.0,  # 700C x 40
        ),
    ),
    FramePreset(
        "mtb_xc",
        "MTB XC 29",
        "MTB",
        FrameParams(
            seat_tube_angle_deg=74.5,
            head_tube_angle_deg=68.0,
            seat_tube_length_mm=440.0,
            head_tube_length_mm=100.0,
            chainstay_length_mm=435.0,
            fork_length_mm=500.0,
            fork_offset_mm=44.0,
            bb_drop_mm=45.0,
            wheel_radius_mm=368.0,  # 29 x 2.25
        ),
    ),
    FramePreset(
        "mtb_trail",
        "MTB Trail 29",
        "MTB",
        FrameParams(
            seat_tube_angle_deg=76.0,
            head_tube_angle_deg=64.0,
            seat_tube_length_mm=420.0,
            head_tube_length_mm=110.0,
            chainstay_length_mm=435.0,
            fork_length_mm=550.0,
            fork_offset_mm=44.0,
            bb_drop_mm=40.0,
            wheel_radius_mm=372.0,  # 29 x 2.4
        ),
    ),
    FramePreset(
        "mtb_enduro",
        "MTB Enduro/DH 27.5",
        "MTB",
        FrameParams(
            seat_tube_angle_deg=76.0,
            head_tube_angle_deg=63.0,
            seat_tube_length_mm=410.0,
            head_tube_length_mm=115.0,
            chainstay_length_mm=445.0,
            fork_length_mm=560.0,
            fork_offset_mm=42.0,
            bb_drop_mm=20.0,
            wheel_radius_mm=353.0,  # 27.5 x 2.4
        ),
    ),
    FramePreset(
        "pista",
        "Pista (track)",
        "Pista",
        FrameParams(
            seat_tube_angle_deg=74.5,
            head_tube_angle_deg=73.5,
            seat_tube_length_mm=540.0,
            head_tube_length_mm=120.0,
            chainstay_length_mm=390.0,
            fork_length_mm=370.0,
            fork_offset_mm=45.0,
            bb_drop_mm=55.0,
            wheel_radius_mm=334.0,  # 700C x 23
        ),
    ),
    FramePreset(
        "bmx",
        "BMX 20",
        "BMX",
        FrameParams(
            seat_tube_angle_deg=73.0,
            head_tube_angle_deg=74.0,
            seat_tube_length_mm=400.0,
            head_tube_length_mm=110.0,
            chainstay_length_mm=340.0,
            fork_length_mm=330.0,
            fork_offset_mm=32.0,
            bb_drop_mm=-36.0,
            wheel_radius_mm=253.8,  # 20 x 2.0
        ),
    ),
    FramePreset(
        "urbana",
        "Urbana / cidade 700C x 35",
        "Urbana",
        FrameParams(
            seat_tube_angle_deg=70.0,
            head_tube_angle_deg=70.0,
            seat_tube_length_mm=520.0,
            head_tube_length_mm=160.0,
            chainstay_length_mm=450.0,
            fork_length_mm=400.0,
            fork_offset_mm=50.0,
            bb_drop_mm=65.0,
            wheel_radius_mm=346.0,  # 700C x 35
        ),
    ),
    FramePreset(
        "dobravel",
        "Dobrável 20",
        "Dobrável",
        FrameParams(
            seat_tube_angle_deg=73.0,
            head_tube_angle_deg=70.0,
            seat_tube_length_mm=420.0,
            head_tube_length_mm=130.0,
            chainstay_length_mm=400.0,
            fork_length_mm=330.0,
            fork_offset_mm=40.0,
            bb_drop_mm=-20.0,
            wheel_radius_mm=247.5,  # 20 x 1.75
        ),
    ),
)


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
    fork_axis_end: Point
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

    # 7. Garfo: paralelo ao eixo de direção (mesmo ângulo do tubo de direção)
    fork_axis_end = Point(
        fork_crown.x + params.fork_length_mm * math.cos(ht_angle),
        fork_crown.y - params.fork_length_mm * math.sin(ht_angle),
    )

    # 8. Eixo dianteiro: offset (rake) perpendicular ao eixo de direção,
    #    aplicado no fim do garfo (dropout), não inclinando a lâmina.
    front_axle = Point(
        fork_axis_end.x + params.fork_offset_mm * math.sin(ht_angle),
        fork_axis_end.y + params.fork_offset_mm * math.cos(ht_angle),
    )

    return FrameGeometry(
        bb=bb,
        seat_tube_top=seat_tube_top,
        head_tube_top=head_tube_top,
        head_tube_base=head_tube_base,
        rear_axle=rear_axle,
        front_axle=front_axle,
        fork_crown=fork_crown,
        fork_axis_end=fork_axis_end,
        params=params,
    )


def axle_steering_line(geom: FrameGeometry) -> tuple[Point, Point]:
    """Linha imaginária paralela ao garfo/direção passando pelo eixo dianteiro.

    Retorna ``(topo, base)``: o topo fica na altura da coroa do garfo e a base
    no nível do solo (``bb_drop - wheel_radius``). A direção topo → base é a
    mesma da lâmina do garfo (coroa → eixo), ou seja, paralela ao tubo de
    direção; o eixo dianteiro fica sobre a reta.
    """
    ang = _deg(geom.params.head_tube_angle_deg)
    ux, uy = math.cos(ang), math.sin(ang)
    axle = geom.front_axle
    ground_y = geom.params.bb_drop_mm - geom.params.wheel_radius_mm

    t_up = (geom.fork_crown.y - axle.y) / uy
    top = Point(axle.x - t_up * ux, geom.fork_crown.y)
    t_down = (axle.y - ground_y) / uy
    bottom = Point(axle.x + t_down * ux, ground_y)
    return top, bottom


def segments(geom: FrameGeometry) -> Dict[str, tuple[Point, Point]]:
    """Retorna os segmentos (tubos) do quadro como pares de pontos."""
    return {
        "seat_tube": (geom.bb, geom.seat_tube_top),
        "top_tube": (geom.seat_tube_top, geom.head_tube_top),
        "head_tube": (geom.head_tube_top, geom.head_tube_base),
        "down_tube": (geom.head_tube_base, geom.bb),
        "chainstay": (geom.bb, geom.rear_axle),
        "seat_stay": (geom.seat_tube_top, geom.rear_axle),
        "fork": (geom.fork_crown, geom.fork_axis_end),
        "fork_offset": (geom.fork_axis_end, geom.front_axle),
    }
