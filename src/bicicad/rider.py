"""Silhueta 1:1 do ciclista gerada a partir do bike fit.

As articulações principais (quadril, joelho, tornozelo, ombro e guidão) são
exatamente os pontos de ``FitResult``. Cotovelo, cabeça, mãos e pés são
derivados das medidas do ciclista em ``FitResult.input``. O resultado são
polígonos fechados em mm (X para frente, Y para cima), prontos para desenho
no canvas, SVG, PDF, DXF e para a versão 3D.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .bikefit import ARM_RATIO, TORSO_RATIO, FitResult
from .geometry import Point

# Paleta própria do bicicad para o ciclista.
RIDER_OUTLINE_COLOR = "#0a4c46"
RIDER_FILL_COLOR = "#cfe3df"

_EPS = 1e-9


@dataclass(frozen=True)
class RiderPart:
    """Polígono fechado de uma parte do corpo (mm, Y para cima)."""

    role: str
    points: tuple[Point, ...]
    closed: bool = True


@dataclass(frozen=True)
class RiderSilhouette:
    parts: tuple[RiderPart, ...]
    joints: dict[str, Point]


def _unit(dx: float, dy: float) -> tuple[float, float]:
    length = math.hypot(dx, dy)
    if length < _EPS:
        return (1.0, 0.0)
    return (dx / length, dy / length)


def _point(cx: float, cy: float, dx: float, dy: float) -> Point:
    return Point(cx + dx, cy + dy)


def _capsule(
    a: Point,
    b: Point,
    radius_a: float,
    radius_b: float,
    cap_steps: int = 6,
) -> tuple[Point, ...]:
    """Cápsula afunilada de A até B com pontas arredondadas."""
    ux, uy = _unit(b.x - a.x, b.y - a.y)
    nx, ny = -uy, ux
    points: list[Point] = []
    for i in range(cap_steps + 1):
        ang = math.pi * i / cap_steps
        dx = -ux * math.sin(ang) + nx * math.cos(ang)
        dy = -uy * math.sin(ang) + ny * math.cos(ang)
        points.append(_point(a.x, a.y, dx * radius_a, dy * radius_a))
    for i in range(cap_steps + 1):
        ang = math.pi * i / cap_steps
        dx = ux * math.sin(ang) - nx * math.cos(ang)
        dy = uy * math.sin(ang) - ny * math.cos(ang)
        points.append(_point(b.x, b.y, dx * radius_b, dy * radius_b))
    return tuple(points)


def _ellipse(
    center: Point,
    radius_along: float,
    radius_across: float,
    axis_angle_rad: float,
    steps: int = 20,
) -> tuple[Point, ...]:
    """Elipse orientada: eixo ``along`` no ângulo dado e ``across`` a 90°."""
    ca, sa = math.cos(axis_angle_rad), math.sin(axis_angle_rad)
    points: list[Point] = []
    for i in range(steps):
        ang = 2.0 * math.pi * i / steps
        along = radius_along * math.cos(ang)
        across = radius_across * math.sin(ang)
        points.append(
            Point(
                center.x + along * ca - across * sa,
                center.y + along * sa + across * ca,
            )
        )
    return tuple(points)


def _two_link_joint(
    a: Point,
    b: Point,
    link_a: float,
    link_b: float,
    prefer_low: bool = True,
) -> Point:
    """Junta de dois elos entre A e B, escolhendo o lado mais baixo."""
    dx, dy = b.x - a.x, b.y - a.y
    d = math.hypot(dx, dy)
    if d < _EPS:
        return a
    ux, uy = dx / d, dy / d
    if d >= link_a + link_b or d <= abs(link_a - link_b):
        reach = link_a if d >= link_a + link_b else link_a
        return Point(a.x + reach * ux, a.y + reach * uy)
    along = (link_a * link_a - link_b * link_b + d * d) / (2.0 * d)
    height = math.sqrt(max(link_a * link_a - along * along, 0.0))
    mx = a.x + along * ux
    my = a.y + along * uy
    px, py = -uy, ux
    c1 = Point(mx + height * px, my + height * py)
    c2 = Point(mx - height * px, my - height * py)
    if prefer_low:
        return c1 if c1.y <= c2.y else c2
    return c1 if c1.y >= c2.y else c2


def rider_joints(fit: FitResult) -> dict[str, Point]:
    """Pontos articulares usados na silhueta 2D e no manequim 3D."""
    inp = fit.input
    height = inp.rider_height_mm if inp is not None else 1780.0
    arm = inp.arm_length_mm if inp is not None and inp.arm_length_mm > 0 else ARM_RATIO * height
    foot_len = inp.foot_length_mm if inp is not None else 260.0
    torso = fit.shoulder_x_mm - fit.hip_x_mm
    torso_len = (
        inp.torso_length_mm
        if inp is not None and inp.torso_length_mm > 0
        else TORSO_RATIO * height
    )
    # O fit já posiciona o ombro; usamos a direção quadril→ombro como eixo.
    ux, uy = _unit(fit.shoulder_x_mm - fit.hip_x_mm, fit.shoulder_y_mm - fit.hip_y_mm)
    # Normal frontal (para o lado da frente da bicicleta, +X).
    fx, fy = uy, -ux

    hip = Point(fit.hip_x_mm, fit.hip_y_mm)
    knee = Point(fit.knee_x_mm, fit.knee_y_mm)
    ankle = Point(fit.ankle_x_mm, fit.ankle_y_mm)
    shoulder = Point(fit.shoulder_x_mm, fit.shoulder_y_mm)
    hand = Point(fit.bar_x_mm, fit.bar_y_mm)

    # Braço levemente flexionado: elos um pouco maiores que a corda ombro–mão.
    link = 0.52 * arm
    elbow = _two_link_joint(shoulder, hand, link, link, prefer_low=True)

    head_rx = 0.052 * height
    head_ry = 0.064 * height
    neck_len = 0.035 * height
    head_center = Point(
        shoulder.x + ux * (neck_len + head_ry * 0.82) + fx * head_rx * 0.55,
        shoulder.y + uy * (neck_len + head_ry * 0.82) + fy * head_rx * 0.55,
    )
    neck_base = Point(
        shoulder.x + ux * 0.02 * torso_len - fx * 0.015 * height,
        shoulder.y + uy * 0.02 * torso_len - fy * 0.015 * height,
    )

    # Pontos do pé/sapato derivados do tornozelo e do comprimento do pé.
    ax, ay = ankle.x, ankle.y
    heel_back = Point(ax - 0.28 * foot_len, ay - 0.025 * height)
    heel_top = Point(ax - 0.22 * foot_len, ay + 0.003 * height)
    instep = Point(ax + 0.10 * foot_len, ay + 0.007 * height)
    toe_top = Point(ax + 0.60 * foot_len, ay - 0.006 * height)
    toe_front = Point(ax + 0.82 * foot_len, ay - 0.019 * height)
    sole_front = Point(ax + 0.70 * foot_len, ay - 0.039 * height)
    sole_heel = Point(ax - 0.24 * foot_len, ay - 0.038 * height)
    heel_bottom = Point(ax - 0.32 * foot_len, ay - 0.032 * height)

    return {
        "hip": hip,
        "knee": knee,
        "ankle": ankle,
        "shoulder": shoulder,
        "elbow": elbow,
        "hand": hand,
        "head": head_center,
        "neck": neck_base,
        "heel": heel_back,
        "toe": toe_front,
        "sole_front": sole_front,
        "sole_heel": sole_heel,
        "heel_top": heel_top,
        "instep": instep,
        "toe_top": toe_top,
        "heel_bottom": heel_bottom,
    }


def rider_measures(fit: FitResult) -> dict[str, float]:
    """Medidas derivadas do fit usadas para dimensionar a silhueta."""
    inp = fit.input
    height = inp.rider_height_mm if inp is not None else 1780.0
    torso_len = (
        inp.torso_length_mm
        if inp is not None and inp.torso_length_mm > 0
        else TORSO_RATIO * height
    )
    ux, uy = _unit(fit.shoulder_x_mm - fit.hip_x_mm, fit.shoulder_y_mm - fit.hip_y_mm)
    return {
        "height": height,
        "torso_len": torso_len,
        "torso_angle": math.atan2(uy, ux),
        "head_rx": 0.052 * height,
        "head_ry": 0.064 * height,
        "head_axis": math.radians(82.0),
    }


def build_rider_silhouette(fit: FitResult) -> RiderSilhouette:
    """Monta os polígonos da silhueta do ciclista em coordenadas do quadro."""
    j = rider_joints(fit)
    m = rider_measures(fit)
    hip, knee, ankle = j["hip"], j["knee"], j["ankle"]
    shoulder, elbow, hand = j["shoulder"], j["elbow"], j["hand"]
    head = j["head"]
    torso_len = m["torso_len"]
    height = m["height"]
    ux, uy = _unit(fit.shoulder_x_mm - fit.hip_x_mm, fit.shoulder_y_mm - fit.hip_y_mm)
    u = Point(ux, uy)
    torso_angle = m["torso_angle"]
    head_axis = m["head_axis"]

    parts: list[RiderPart] = []

    def add(role: str, points: tuple[Point, ...]) -> None:
        parts.append(RiderPart(role=role, points=points))

    # Tronco e pelve: cápsula central + elipses de quadril e tórax.
    add(
        "torso",
        _capsule(hip, shoulder, 0.150 * torso_len, 0.165 * torso_len),
    )
    add(
        "torso",
        _ellipse(
            Point(hip.x + u.x * 0.05 * torso_len, hip.y + u.y * 0.05 * torso_len),
            0.165 * torso_len,
            0.170 * torso_len,
            torso_angle,
        ),
    )
    add(
        "torso",
        _ellipse(
            Point(
                hip.x + u.x * 0.78 * torso_len,
                hip.y + u.y * 0.78 * torso_len,
            ),
            0.200 * torso_len,
            0.170 * torso_len,
            torso_angle,
        ),
    )

    # Cabeça e pescoço.
    add("neck", _capsule(j["neck"], head, 0.034 * height, 0.032 * height))
    add(
        "head",
        _ellipse(
            head,
            m["head_ry"],
            m["head_rx"],
            head_axis,
            steps=24,
        ),
    )

    # Braços, antebraços e mãos.
    add("upper_arm", _capsule(shoulder, elbow, 0.048 * height, 0.040 * height))
    add("forearm", _capsule(elbow, hand, 0.040 * height, 0.029 * height))
    forearm_angle = math.atan2(hand.y - elbow.y, hand.x - elbow.x)
    add(
        "hand",
        _ellipse(hand, 0.044 * height, 0.031 * height, forearm_angle),
    )

    # Coxas, pernas e pés.
    add("thigh", _capsule(hip, knee, 0.064 * height, 0.046 * height))
    add("calf", _capsule(knee, ankle, 0.046 * height, 0.031 * height))
    add(
        "foot",
        (
            j["heel_top"],
            j["instep"],
            j["toe_top"],
            j["toe"],
            j["sole_front"],
            j["sole_heel"],
            j["heel_bottom"],
            j["heel"],
        ),
    )

    return RiderSilhouette(parts=tuple(parts), joints=j)
