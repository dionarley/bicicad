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

Referências clássicas de ajuste (Adriano Leonardi, "Bike Fit: como ajustar a
sua bike ao seu corpo e prevenir lesões"; escola "Onde Pedalar"):

- Entreperna medida com o calçado de pedal (ou entreperna descalça +
  ``shoe_stack_mm``).
- Razão altura total / entreperna: < 2,0 tronco curto; 2,0–2,2 proporcional;
  > 2,2 tronco longo.
- Pedivela por entreperna (tabela clássica): < 74 cm → 170 mm; 74–86 cm →
  175 mm; > 86 cm → 180 mm; +5 mm para estilo força, -5 mm para cadência.
- Largura do guidão como ponto de partida = largura dos ombros.
- Recuo do selim (KOPS clássico): rótula sobre o eixo do pedal com o pedivela
  na horizontal (3h). Faixa recomendada: 1–6 cm atrás ou até 1–2 cm à frente.
- Inclinação do selim: ponta 1–2° para baixo.
- Taquino: eixo do pedal alinhado à bola do pé (limite anterior do primeiro
  metatarso); evitar eixo avançado.
- Mesa: ângulo ombro entre tronco e braço próximo de 90°.

As estimativas de joelho, tronco e braço usam um manequim 2D simplificado
(constantes abaixo) e servem de orientação, não de diagnóstico clínico.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from enum import Enum

from .geometry import FrameParams, ParamField, calculate_geometry

# Cor dos marcadores de bike fit no canvas e no SVG.
FIT_MARKER_COLOR = "#1f6feb"

# Cor do manequim do ciclista no canvas e no SVG.
FIT_BODY_COLOR = "#2e7d32"

# Limites de plausibilidade do resultado (avisos, não erros).
SEATPOST_EXPOSED_MIN_MM = 70.0
SEATPOST_EXPOSED_MAX_MM = 350.0
SPACER_STACK_MAX_MM = 40.0

# Manequim 2D simplificado (mm): quadril ~80 mm acima do ponto de referência
# do selim; tornozelo ~80 mm acima e ~80 mm atrás do eixo do pedal.
HIP_ABOVE_SADDLE_MM = 80.0
ANKLE_ABOVE_PEDAL_MM = 80.0
ANKLE_BEHIND_PEDAL_MM = 80.0
# Estimativas antropométricas (fração da altura total) quando o campo é 0.
FEMUR_RATIO = 0.266
TORSO_RATIO = 0.30
ARM_RATIO = 0.34

# Referências clássicas (avisos apenas fora destas faixas).
KOPS_BEHIND_MIN_MM = 60.0   # 6 cm atrás do eixo do pedal
KOPS_BEHIND_MAX_MM = 10.0   # 1 cm atrás
KOPS_AHEAD_MAX_MM = 20.0    # 2 cm à frente
KNEE_FLEXION_MIN_DEG = 20.0
KNEE_FLEXION_MAX_DEG = 42.0
SHOULDER_ANGLE_MIN_DEG = 75.0
SHOULDER_ANGLE_MAX_DEG = 105.0
SADDLE_TILT_REC_MIN_DEG = -2.0  # ponta para baixo
SADDLE_TILT_REC_MAX_DEG = -1.0
SADDLE_TILT_MIN_OK_DEG = -4.0
SADDLE_TILT_MAX_OK_DEG = 0.0
CRANK_SUGGESTION_TOLERANCE_MM = 5.0

_EPS = 1e-9


class FitMethod(str, Enum):
    """Método de cálculo da altura do selim."""

    LEMOND = "lemond"
    RULE_109 = "109"


class RidingStyle(str, Enum):
    """Estilo de pedalada para ajuste do pedivela sugerido."""

    BALANCED = "balanced"
    POWER = "power"
    CADENCE = "cadence"


@dataclass(frozen=True)
class RiderPreset:
    """Preset de medidas do ciclista (não altera componentes da bicicleta)."""

    key: str
    label: str
    rider_height_mm: float
    inseam_mm: float
    shoulder_width_mm: float
    foot_length_mm: float


# Pontos de partida antropométricos usuais; o usuário pode editar tudo.
# São apenas valores iniciais dentro das faixas de FIT_FIELDS, não laudos.
RIDER_PRESETS: tuple[RiderPreset, ...] = (
    RiderPreset("estrada_178", "Estrada · 178 cm / entreperna 84 cm", 1780.0, 840.0, 420.0, 260.0),
    RiderPreset("estrada_166", "Estrada · 166 cm / entreperna 77 cm", 1660.0, 770.0, 390.0, 245.0),
    RiderPreset("mtb_180", "MTB · 180 cm / entreperna 85 cm", 1800.0, 850.0, 440.0, 265.0),
    RiderPreset("urbano_170", "Urbano · 170 cm / entreperna 79 cm", 1700.0, 790.0, 410.0, 255.0),
    RiderPreset("passeio_160", "Passeio · 160 cm / entreperna 74 cm", 1600.0, 740.0, 380.0, 240.0),
)


def apply_rider_preset(fit: FitInput, preset: RiderPreset) -> FitInput:
    """Aplica as medidas do ciclista do preset, preservando os componentes."""
    return replace(
        fit,
        rider_height_mm=preset.rider_height_mm,
        inseam_mm=preset.inseam_mm,
        shoulder_width_mm=preset.shoulder_width_mm,
        foot_length_mm=preset.foot_length_mm,
    )


@dataclass(frozen=True)
class FitInput:
    """Medidas do ciclista e ajustes de componentes."""

    inseam_mm: float = 840.0
    crank_length_mm: float = 172.5
    stem_length_mm: float = 100.0
    stem_angle_deg: float = -6.0
    spacer_stack_mm: float = 20.0
    saddle_rail_offset_mm: float = 0.0
    shoe_stack_mm: float = 0.0
    rider_height_mm: float = 1780.0
    shoulder_width_mm: float = 420.0
    femur_length_mm: float = 0.0
    torso_length_mm: float = 0.0
    arm_length_mm: float = 0.0
    saddle_tilt_deg: float = 0.0
    cleat_offset_mm: float = 0.0
    foot_length_mm: float = 260.0
    fork_steerer_length_mm: float = 300.0
    headset_stack_mm: float = 15.0
    stem_clamp_height_mm: float = 40.0
    seatpost_min_insertion_mm: float = 100.0
    method: FitMethod | str = FitMethod.LEMOND
    riding_style: RidingStyle | str = RidingStyle.BALANCED


FIT_FIELDS: tuple[ParamField, ...] = (
    ParamField(
        "inseam_mm",
        "Entreperna c/ calçado (mm)",
        840.0,
        650.0,
        1000.0,
        5.0,
        "Distância do chão ao períneo com o calçado de pedal (pernas "
        "estendidas). Se medir descalço, acrescente a altura do solado em "
        "'Solado/calçado'.",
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
    ParamField(
        "shoe_stack_mm",
        "Solado / calçado (mm)",
        0.0,
        0.0,
        40.0,
        1.0,
        "Acréscimo do calçado de pedal quando a entreperna foi medida descalço "
        "(0 se já mediu com o calçado).",
    ),
    ParamField(
        "rider_height_mm",
        "Altura total (mm)",
        1780.0,
        1400.0,
        2100.0,
        5.0,
        "Estatura do ciclista; usada com a entreperna para classificar o tronco "
        "(curto < 2,0; proporcional 2,0–2,2; longo > 2,2).",
    ),
    ParamField(
        "shoulder_width_mm",
        "Largura dos ombros (mm)",
        420.0,
        320.0,
        560.0,
        10.0,
        "Ponto externo a ponto externo dos ombros; ponto de partida para a "
        "largura do guidão.",
    ),
    ParamField(
        "femur_length_mm",
        "Fêmur (mm, 0 = auto)",
        0.0,
        0.0,
        600.0,
        5.0,
        "Comprimento do fêmur para a estimativa do joelho; 0 usa 0,266 × altura.",
    ),
    ParamField(
        "torso_length_mm",
        "Tronco (mm, 0 = auto)",
        0.0,
        0.0,
        800.0,
        5.0,
        "Distância quadril–ombro; 0 usa 0,30 × altura.",
    ),
    ParamField(
        "arm_length_mm",
        "Braço (mm, 0 = auto)",
        0.0,
        0.0,
        900.0,
        5.0,
        "Distância ombro–punho; 0 usa 0,34 × altura.",
    ),
    ParamField(
        "saddle_tilt_deg",
        "Inclinação do selim (°)",
        0.0,
        -6.0,
        6.0,
        0.5,
        "0 = nivelado; negativo = ponta para baixo (recomendado 1–2° para "
        "baixo, ou seja, -2° a -1°).",
    ),
    ParamField(
        "cleat_offset_mm",
        "Eixo do pedal vs bola (mm)",
        0.0,
        -20.0,
        20.0,
        1.0,
        "0 = eixo do pedal alinhado à bola do pé; positivo = eixo avançado "
        "em relação à bola (evite); negativo = atrasado.",
    ),
    ParamField(
        "foot_length_mm",
        "Comprimento do pé (mm)",
        260.0,
        220.0,
        330.0,
        5.0,
        "Comprimento do pé/calçado, usado na verificação de toe overlap.",
    ),
    ParamField(
        "fork_steerer_length_mm",
        "Tubo de direção do garfo (mm)",
        300.0,
        200.0,
        400.0,
        5.0,
        "Comprimento total do tubo de direção (steerer) do garfo, antes do corte.",
    ),
    ParamField(
        "headset_stack_mm",
        "Caixa de direção (mm)",
        15.0,
        0.0,
        40.0,
        1.0,
        "Altura somada pela caixa de direção (cones/copos) no eixo de direção.",
    ),
    ParamField(
        "stem_clamp_height_mm",
        "Altura do avanço (mm)",
        40.0,
        25.0,
        60.0,
        1.0,
        "Altura da abraçadeira do avanço no tubo de direção.",
    ),
    ParamField(
        "seatpost_min_insertion_mm",
        "Inserção mínima do canote (mm)",
        100.0,
        50.0,
        200.0,
        5.0,
        "Comprimento mínimo do canote que deve entrar no tubo do selim.",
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

    # Sugestões clássicas (artigo Leonardi / escola clássica)
    effective_inseam_mm: float
    torso_ratio: float
    torso_type: str
    recommended_crank_mm: float
    recommended_bar_width_mm: float
    recommended_saddle_tilt_min_deg: float
    recommended_saddle_tilt_max_deg: float

    # Manequim 2D simplificado (coordenadas em relação ao BB)
    hip_x_mm: float
    hip_y_mm: float
    knee_x_mm: float
    knee_y_mm: float
    ankle_x_mm: float
    ankle_y_mm: float
    shoulder_x_mm: float
    shoulder_y_mm: float
    knee_over_pedal_mm: float
    knee_flexion_bdc_deg: float
    shoulder_angle_deg: float

    # Entrada efetiva (usada também pelas verificações de montagem)
    input: FitInput | None = None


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
    try:
        RidingStyle(fit.riding_style)
    except ValueError:
        errors.append(
            f"riding_style: {fit.riding_style!r} desconhecido "
            "(use 'balanced', 'power' ou 'cadence')"
        )
    if errors:
        raise ValueError("Parâmetros de bike fit inválidos: " + "; ".join(errors))


def effective_inseam(inseam_mm: float, shoe_stack_mm: float = 0.0) -> float:
    """Entreperna efetiva com calçado de pedal."""
    return inseam_mm + shoe_stack_mm


def classify_torso(rider_height_mm: float, effective_inseam_mm: float) -> tuple[float, str]:
    """Razão altura/entreperna e classificação do tronco (artigo Leonardi)."""
    ratio = rider_height_mm / effective_inseam_mm
    if ratio < 2.0:
        return ratio, "curto"
    if ratio > 2.2:
        return ratio, "longo"
    return ratio, "proporcional"


def suggested_crank_length(
    effective_inseam_mm: float, riding_style: RidingStyle | str = "balanced"
) -> float:
    """Pedivela sugerido pela tabela clássica + estilo de pedalada.

    Tabela do artigo: < 74 cm → 170 mm; 74–86 cm → 175 mm; > 86 cm → 180 mm.
    Estilo força: +5 mm; cadência: -5 mm. É uma referência aproximada.
    """
    style = RidingStyle(riding_style)
    if effective_inseam_mm < 740.0:
        base = 170.0
    elif effective_inseam_mm <= 860.0:
        base = 175.0
    else:
        base = 180.0
    if style is RidingStyle.POWER:
        base += 5.0
    elif style is RidingStyle.CADENCE:
        base -= 5.0
    return base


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


def _two_link_joint(
    a_xy: tuple[float, float],
    b_xy: tuple[float, float],
    link_a: float,
    link_b: float,
    prefer: str,
) -> tuple[float, float]:
    """Junta de dois elos entre A e B (IK planar), escolhendo o lado.

    ``prefer="forward"`` escolhe a solução com maior X; ``prefer="up"`` a de
    maior Y. Se a distância exceder a soma dos elos, devolve o ponto no
    segmento (perna/braço esticado).
    """
    dx = b_xy[0] - a_xy[0]
    dy = b_xy[1] - a_xy[1]
    d = math.hypot(dx, dy)
    if d < _EPS:
        return a_xy
    ux, uy = dx / d, dy / d
    if d >= link_a + link_b:
        return (a_xy[0] + link_a * ux, a_xy[1] + link_a * uy)
    if d <= abs(link_a - link_b):
        return (a_xy[0] + link_a * ux, a_xy[1] + link_a * uy)
    along = (link_a * link_a - link_b * link_b + d * d) / (2.0 * d)
    height = math.sqrt(max(link_a * link_a - along * along, 0.0))
    mx = a_xy[0] + along * ux
    my = a_xy[1] + along * uy
    px, py = -uy, ux
    c1 = (mx + height * px, my + height * py)
    c2 = (mx - height * px, my - height * py)
    if prefer == "forward":
        return c1 if c1[0] >= c2[0] else c2
    return c1 if c1[1] >= c2[1] else c2


def _angle_deg(
    a_xy: tuple[float, float], vertex_xy: tuple[float, float], b_xy: tuple[float, float]
) -> float:
    """Ângulo interno em ``vertex`` entre os pontos A e B."""
    v1 = (a_xy[0] - vertex_xy[0], a_xy[1] - vertex_xy[1])
    v2 = (b_xy[0] - vertex_xy[0], b_xy[1] - vertex_xy[1])
    n1 = math.hypot(*v1)
    n2 = math.hypot(*v2)
    if n1 < _EPS or n2 < _EPS:
        return 0.0
    cosang = (v1[0] * v2[0] + v1[1] * v2[1]) / (n1 * n2)
    return math.degrees(math.acos(max(-1.0, min(1.0, cosang))))


def compute_bike_fit(frame: FrameParams, fit: FitInput) -> FitResult:
    """Calcula o bike fit completo e aponta avisos de ajuste do quadro/componentes."""
    validate_fit_input(fit)
    method = FitMethod(fit.method)
    style = RidingStyle(fit.riding_style)

    efit = effective_inseam(fit.inseam_mm, fit.shoe_stack_mm)
    torso_ratio, torso_type = classify_torso(fit.rider_height_mm, efit)
    rec_crank = suggested_crank_length(efit, style)

    h_lemond = saddle_height_lemond(efit)
    h_109 = saddle_height_109(efit, fit.crank_length_mm)
    saddle_height = h_lemond if method is FitMethod.LEMOND else h_109

    saddle = saddle_position(frame, saddle_height, fit.saddle_rail_offset_mm)
    bar = handlebar_position(
        frame, fit.stem_length_mm, fit.stem_angle_deg, fit.spacer_stack_mm
    )

    # Manequim 2D simplificado: quadril, joelho (3h), tornozelo (3h), ombro.
    height = fit.rider_height_mm
    femur = fit.femur_length_mm if fit.femur_length_mm > 0 else FEMUR_RATIO * height
    tibia = FEMUR_RATIO * height
    torso = fit.torso_length_mm if fit.torso_length_mm > 0 else TORSO_RATIO * height
    arm = fit.arm_length_mm if fit.arm_length_mm > 0 else ARM_RATIO * height

    hip = (saddle.x_mm, saddle.y_mm + HIP_ABOVE_SADDLE_MM)
    pedal = (fit.crank_length_mm, 0.0)
    ankle = (
        pedal[0] - ANKLE_BEHIND_PEDAL_MM,
        pedal[1] + ANKLE_ABOVE_PEDAL_MM + fit.shoe_stack_mm,
    )
    knee = _two_link_joint(hip, ankle, femur, tibia, prefer="forward")
    knee_over_pedal = knee[0] - pedal[0]

    pedal_bdc = (0.0, -fit.crank_length_mm)
    ankle_bdc = (
        pedal_bdc[0] - ANKLE_BEHIND_PEDAL_MM,
        pedal_bdc[1] + ANKLE_ABOVE_PEDAL_MM + fit.shoe_stack_mm,
    )
    knee_bdc = _two_link_joint(hip, ankle_bdc, femur, tibia, prefer="forward")
    knee_interior = _angle_deg(hip, knee_bdc, ankle_bdc)
    knee_flexion = 180.0 - knee_interior

    bar_xy = (bar.bar_x_mm, bar.bar_y_mm)
    shoulder = _two_link_joint(hip, bar_xy, torso, arm, prefer="up")
    shoulder_angle = _angle_deg(hip, shoulder, bar_xy)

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
    if knee_over_pedal > KOPS_AHEAD_MAX_MM + _EPS:
        warnings.append(
            f"joelho: {knee_over_pedal:.1f} mm à frente do eixo do pedal "
            f"(referência: até {KOPS_AHEAD_MAX_MM:.0f} mm à frente ou "
            f"{KOPS_BEHIND_MAX_MM:.0f}–{KOPS_BEHIND_MIN_MM:.0f} mm atrás) — "
            "recue o selim ou verifique o ângulo do tubo do selim"
        )
    elif knee_over_pedal < -KOPS_BEHIND_MIN_MM - _EPS:
        warnings.append(
            f"joelho: {abs(knee_over_pedal):.1f} mm atrás do eixo do pedal "
            f"(referência: {KOPS_BEHIND_MAX_MM:.0f}–{KOPS_BEHIND_MIN_MM:.0f} mm "
            "atrás) — avance o selim"
        )
    if knee_flexion > KNEE_FLEXION_MAX_DEG + _EPS:
        warnings.append(
            f"joelho: flexão de {knee_flexion:.1f}° no BDC acima de "
            f"{KNEE_FLEXION_MAX_DEG:.0f}° — selim pode estar baixo demais"
        )
    elif knee_flexion < KNEE_FLEXION_MIN_DEG - _EPS:
        warnings.append(
            f"joelho: extensão de {knee_flexion:.1f}° no BDC (flexão abaixo de "
            f"{KNEE_FLEXION_MIN_DEG:.0f}°) — selim pode estar alto demais"
        )
    if shoulder_angle < SHOULDER_ANGLE_MIN_DEG - _EPS:
        warnings.append(
            f"tronco/braço: ângulo do ombro {shoulder_angle:.1f}° abaixo de "
            f"{SHOULDER_ANGLE_MIN_DEG:.0f}° (referência ~90°) — mesa curta/alta "
            "demais para o tronco"
        )
    elif shoulder_angle > SHOULDER_ANGLE_MAX_DEG + _EPS:
        warnings.append(
            f"tronco/braço: ângulo do ombro {shoulder_angle:.1f}° acima de "
            f"{SHOULDER_ANGLE_MAX_DEG:.0f}° (referência ~90°) — mesa "
            "longa/baixa demais para o tronco"
        )
    if fit.saddle_tilt_deg > SADDLE_TILT_MAX_OK_DEG + _EPS:
        warnings.append(
            f"selim: inclinação {fit.saddle_tilt_deg:.1f}° com a ponta para "
            "cima (recomendado 1–2° para baixo)"
        )
    elif fit.saddle_tilt_deg < SADDLE_TILT_MIN_OK_DEG - _EPS:
        warnings.append(
            f"selim: inclinação {fit.saddle_tilt_deg:.1f}° muito para baixo "
            "(recomendado 1–2° para baixo)"
        )
    if fit.cleat_offset_mm > _EPS:
        warnings.append(
            f"taquino/pedal: eixo do pedal {fit.cleat_offset_mm:.1f} mm "
            "avançado em relação à bola do pé — alinhe o eixo à bola do pé "
            "(limite anterior do primeiro metatarso)"
        )
    if abs(fit.crank_length_mm - rec_crank) > CRANK_SUGGESTION_TOLERANCE_MM + _EPS:
        warnings.append(
            f"pedivela: {fit.crank_length_mm:.1f} mm difere do sugerido "
            f"{rec_crank:.1f} mm para entreperna de {efit:.0f} mm"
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
        effective_inseam_mm=efit,
        torso_ratio=torso_ratio,
        torso_type=torso_type,
        recommended_crank_mm=rec_crank,
        recommended_bar_width_mm=fit.shoulder_width_mm,
        recommended_saddle_tilt_min_deg=SADDLE_TILT_REC_MIN_DEG,
        recommended_saddle_tilt_max_deg=SADDLE_TILT_REC_MAX_DEG,
        hip_x_mm=hip[0],
        hip_y_mm=hip[1],
        knee_x_mm=knee[0],
        knee_y_mm=knee[1],
        ankle_x_mm=ankle[0],
        ankle_y_mm=ankle[1],
        shoulder_x_mm=shoulder[0],
        shoulder_y_mm=shoulder[1],
        knee_over_pedal_mm=knee_over_pedal,
        knee_flexion_bdc_deg=knee_flexion,
        shoulder_angle_deg=shoulder_angle,
        input=fit,
    )
