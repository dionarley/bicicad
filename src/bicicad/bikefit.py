"""Funções de bike fit: posição de selim e guidão a partir de medidas do ciclista.

Métodos e referências:

- Altura do selim (BB → ponto de referência do selim) pelo método de LeMond:
  ``0,883 × entreperna`` (Wikipedia, "Bicycle saddle"; BikeCAD "Saddle Height").
- Regra dos 109% (popularizada por Bernard Hinault): a distância do topo do
  selim ao eixo do pedal no ponto morto inferior é ``1,09 × entreperna``;
  subtraindo o comprimento do pedivela obtém-se a altura em relação ao BB.
- Posição do selim: sobre o eixo do tubo do selim, a ``saddle_height`` do BB;
  o deslocamento no trilho move o selim na horizontal mantendo a altura
  medida a partir do BB (mesma definição do BikeCAD).
- Guidão: a partir do topo do tubo de direção (stack/reach), subindo
  ``spacer_stack`` ao longo do eixo de direção e avançando ``stem_length`` na
  direção da mesa. O ângulo da mesa é medido a partir da perpendicular ao
  tubo de direção (0° = perpendicular; -6° = 6° para baixo; +17° deixa a mesa
  horizontal quando o tubo de direção está a 73°).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum

from .geometry import FrameParams, ParamField, calculate_geometry

# Cor dos marcadores de bike fit no canvas e no SVG.
FIT_MARKER_COLOR = "#1f6feb"

# Limites de plausibilidade do resultado (avisos, não erros).
SEATPOST_EXPOSED_MIN_MM = 70.0
SEATPOST_EXPOSED_MAX_MM = 350.0
SPACER_STACK_MAX_MM = 40.0

_EPS = 1e-9


class FitMethod(str, Enum):
    """Método de cálculo da altura do selim."""

    LEMOND = "lemond"
    RULE_109 = "109"


@dataclass(frozen=True)
class FitInput:
    """Medidas do ciclista e ajustes de componentes."""

    inseam_mm: float = 840.0
    crank_length_mm: float = 172.5
    stem_length_mm: float = 100.0
    stem_angle_deg: float = -6.0
    spacer_stack_mm: float = 20.0
    saddle_rail_offset_mm: float = 0.0
    method: FitMethod | str = FitMethod.LEMOND


FIT_FIELDS: tuple[ParamField, ...] = (
    ParamField(
        "inseam_mm",
        "Entreperna (mm)",
        840.0,
        650.0,
        1000.0,
        5.0,
        "Distância do chão ao períneo, pernas estendidas e sem sapatos.",
    ),
    ParamField(
        "crank_length_mm",
        "Pedivela (mm)",
        172.5,
        150.0,
        200.0,
        2.5,
        "Comprimento do braço do pedivela (centro do BB ao eixo do pedal).",
    ),
    ParamField(
        "stem_length_mm",
        "Mesa (mm)",
        100.0,
        50.0,
        150.0,
        5.0,
        "Comprimento da mesa, do eixo de direção ao centro do guidão.",
    ),
    ParamField(
        "stem_angle_deg",
        "Ângulo da mesa (°)",
        -6.0,
        -25.0,
        25.0,
        1.0,
        "Relativo à perpendicular ao tubo de direção: 0° = perpendicular, "
        "-6° = para baixo, +17° = horizontal com direção a 73°.",
    ),
    ParamField(
        "spacer_stack_mm",
        "Espaçadores (mm)",
        20.0,
        0.0,
        60.0,
        5.0,
        "Altura de espaçadores/caixa de direção acima do topo do tubo de direção.",
    ),
    ParamField(
        "saddle_rail_offset_mm",
        "Avanço do selim (mm)",
        0.0,
        -30.0,
        30.0,
        5.0,
        "Deslocamento horizontal no trilho (+ para frente), mantendo a altura "
        "do selim medida a partir do BB.",
    ),
)


@dataclass(frozen=True)
class SaddlePosition:
    """Ponto de referência do selim em relação ao BB (x para frente, y para cima)."""

    x_mm: float
    y_mm: float
    setback_mm: float


@dataclass(frozen=True)
class HandlebarPosition:
    """Posição do centro do guidão em relação ao BB."""

    clamp_x_mm: float
    clamp_y_mm: float
    bar_x_mm: float
    bar_y_mm: float


@dataclass(frozen=True)
class FitResult:
    """Resultado completo do bike fit para um quadro."""

    saddle_height_mm: float
    saddle_height_lemond_mm: float
    saddle_height_109_mm: float
    saddle_x_mm: float
    saddle_y_mm: float
    saddle_setback_mm: float
    bar_x_mm: float
    bar_y_mm: float
    bar_drop_mm: float
    saddle_to_bar_reach_mm: float
    exposed_seatpost_mm: float
    warnings: tuple[str, ...]
    method: FitMethod


def validate_fit_input(fit: FitInput) -> None:
    """Valida faixas das medidas de bike fit; lança ValueError com o campo."""
    errors: list[str] = []
    for field in FIT_FIELDS:
        value = getattr(fit, field.attr)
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
    try:
        FitMethod(fit.method)
    except ValueError:
        errors.append(
            f"method: {fit.method!r} desconhecido (use 'lemond' ou '109')"
        )
    if errors:
        raise ValueError("Parâmetros de bike fit inválidos: " + "; ".join(errors))


def saddle_height_lemond(inseam_mm: float) -> float:
    """Altura do selim (BB → referência) pelo método de LeMond: 0,883 × entreperna."""
    return 0.883 * inseam_mm


def saddle_height_109(inseam_mm: float, crank_length_mm: float) -> float:
    """Altura do selim pelo método dos 109%, descontando o pedivela.

    ``selim → eixo do pedal no BDC = 1,09 × entreperna``; como o pedal no BDC
    fica ``crank_length`` abaixo do BB, a altura BB → selim é
    ``1,09 × entreperna − crank_length``.
    """
    return 1.09 * inseam_mm - crank_length_mm


def saddle_position(
    frame: FrameParams,
    saddle_height_mm: float,
    rail_offset_mm: float = 0.0,
) -> SaddlePosition:
    """Posição do ponto de referência do selim no quadro."""
    ang = math.radians(frame.seat_tube_angle_deg)
    x = -saddle_height_mm * math.cos(ang) + rail_offset_mm
    if abs(x) >= saddle_height_mm:
        raise ValueError("saddle_rail_offset_mm: deslocamento maior que a altura do selim")
    y = math.sqrt(saddle_height_mm**2 - x**2)
    return SaddlePosition(x_mm=x, y_mm=y, setback_mm=-x)


def handlebar_position(
    frame: FrameParams,
    stem_length_mm: float,
    stem_angle_deg: float,
    spacer_stack_mm: float,
) -> HandlebarPosition:
    """Posição do centro do guidão (clamp da mesa) em relação ao BB."""
    geom = calculate_geometry(frame)
    alpha = math.radians(frame.head_tube_angle_deg)

    # Espaçadores sobem ao longo do eixo de direção (para trás e para cima).
    clamp_x = geom.head_tube_top.x - spacer_stack_mm * math.cos(alpha)
    clamp_y = geom.head_tube_top.y + spacer_stack_mm * math.sin(alpha)

    # Direção da mesa: perpendicular ao eixo de direção girada por stem_angle.
    beta = math.radians(stem_angle_deg)
    bar_x = clamp_x + stem_length_mm * math.sin(alpha - beta)
    bar_y = clamp_y + stem_length_mm * math.cos(alpha - beta)
    return HandlebarPosition(
        clamp_x_mm=clamp_x,
        clamp_y_mm=clamp_y,
        bar_x_mm=bar_x,
        bar_y_mm=bar_y,
    )


def compute_bike_fit(frame: FrameParams, fit: FitInput) -> FitResult:
    """Calcula o bike fit completo e aponta avisos de ajuste do quadro/componentes."""
    validate_fit_input(fit)
    method = FitMethod(fit.method)

    h_lemond = saddle_height_lemond(fit.inseam_mm)
    h_109 = saddle_height_109(fit.inseam_mm, fit.crank_length_mm)
    saddle_height = h_lemond if method is FitMethod.LEMOND else h_109

    saddle = saddle_position(frame, saddle_height, fit.saddle_rail_offset_mm)
    bar = handlebar_position(
        frame, fit.stem_length_mm, fit.stem_angle_deg, fit.spacer_stack_mm
    )

    exposed = saddle_height - frame.seat_tube_length_mm
    warnings: list[str] = []
    if exposed < SEATPOST_EXPOSED_MIN_MM:
        warnings.append(
            f"canote: exposto curto ({exposed:.1f} mm < "
            f"{SEATPOST_EXPOSED_MIN_MM:.0f} mm) — quadro pode ser grande demais "
            "para a entreperna"
        )
    elif exposed > SEATPOST_EXPOSED_MAX_MM:
        warnings.append(
            f"canote: exposto longo ({exposed:.1f} mm > "
            f"{SEATPOST_EXPOSED_MAX_MM:.0f} mm) — quadro pode ser pequeno demais "
            "para a entreperna"
        )
    if fit.spacer_stack_mm > SPACER_STACK_MAX_MM + _EPS:
        warnings.append(
            f"espaçadores: {fit.spacer_stack_mm:.0f} mm acima de "
            f"{SPACER_STACK_MAX_MM:.0f} mm — verifique o limite máximo do "
            "garfo/tubo de direção"
        )

    return FitResult(
        saddle_height_mm=saddle_height,
        saddle_height_lemond_mm=h_lemond,
        saddle_height_109_mm=h_109,
        saddle_x_mm=saddle.x_mm,
        saddle_y_mm=saddle.y_mm,
        saddle_setback_mm=saddle.setback_mm,
        bar_x_mm=bar.bar_x_mm,
        bar_y_mm=bar.bar_y_mm,
        bar_drop_mm=saddle.y_mm - bar.bar_y_mm,
        saddle_to_bar_reach_mm=bar.bar_x_mm - saddle.x_mm,
        exposed_seatpost_mm=exposed,
        warnings=tuple(warnings),
        method=method,
    )
