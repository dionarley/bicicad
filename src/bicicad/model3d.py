"""Modelo 3D paramétrico do quadro, gerado dos mesmos nós do desenho 2D.

Coordenadas em mm: X para frente, Y lateral (esquerda positivo), Z para cima.
O modelo é uma malha de faces poligonais (quads) com cor por parte, pensada
para o visualizador em perspectiva (Fase 1 do 3D) e para exportação futura.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .bikefit import FitResult
from .geometry import FrameGeometry, Point, segments
from .layers import TUBE_WIDTHS_MM

# Paleta própria do bicicad aplicada ao 3D.
FRAME_COLOR = "#1f5f58"
FORK_COLOR = "#174a45"
TIRE_COLOR = "#2b2f33"
RIM_COLOR = "#9aa19d"
METAL_COLOR = "#6b7472"
SADDLE_COLOR = "#2f3a3d"
POST_COLOR = "#3b4648"
BAR_COLOR = "#3b4648"
CHAINRING_COLOR = "#6b7472"

Vec3 = tuple[float, float, float]


@dataclass(frozen=True)
class Face3D:
    indices: tuple[int, ...]
    color: str
    part: str


@dataclass(frozen=True)
class Model3D:
    vertices: tuple[Vec3, ...]
    faces: tuple[Face3D, ...]

    def bounds(self) -> tuple[Vec3, Vec3]:
        xs = [v[0] for v in self.vertices]
        ys = [v[1] for v in self.vertices]
        zs = [v[2] for v in self.vertices]
        return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))

    @property
    def face_count(self) -> int:
        return len(self.faces)

    def parts(self) -> set[str]:
        return {f.part for f in self.faces}


def _sub(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _cross(a: Vec3, b: Vec3) -> Vec3:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _normalize(v: Vec3) -> Vec3:
    length = math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2)
    if length < 1e-12:
        return (0.0, 0.0, 1.0)
    return (v[0] / length, v[1] / length, v[2] / length)


def _p3(p: Point) -> Vec3:
    return (p.x, 0.0, p.y)


class _Builder:
    def __init__(self) -> None:
        self.vertices: list[Vec3] = []
        self.faces: list[Face3D] = []

    def vertex(self, v: Vec3) -> int:
        self.vertices.append(v)
        return len(self.vertices) - 1

    def face(self, indices: tuple[int, ...], color: str, part: str) -> None:
        self.faces.append(Face3D(indices, color, part))

    def cylinder(
        self,
        a: Vec3,
        b: Vec3,
        radius: float,
        color: str,
        part: str,
        sides: int = 12,
        caps: bool = True,
    ) -> None:
        direction = _sub(b, a)
        if math.sqrt(sum(c * c for c in direction)) < 1e-9:
            return
        d = _normalize(direction)
        ref = (0.0, 0.0, 1.0) if abs(d[2]) < 0.9 else (1.0, 0.0, 0.0)
        u = _normalize(_cross(d, ref))
        v = _normalize(_cross(d, u))
        ring_a: list[int] = []
        ring_b: list[int] = []
        for i in range(sides):
            ang = 2.0 * math.pi * i / sides
            ca, sa = math.cos(ang), math.sin(ang)
            offset = (
                (u[0] * ca + v[0] * sa) * radius,
                (u[1] * ca + v[1] * sa) * radius,
                (u[2] * ca + v[2] * sa) * radius,
            )
            ring_a.append(
                self.vertex((a[0] + offset[0], a[1] + offset[1], a[2] + offset[2]))
            )
            ring_b.append(
                self.vertex((b[0] + offset[0], b[1] + offset[1], b[2] + offset[2]))
            )
        for i in range(sides):
            j = (i + 1) % sides
            self.face((ring_a[i], ring_a[j], ring_b[j], ring_b[i]), color, part)
        if caps:
            center_a = self.vertex(a)
            center_b = self.vertex(b)
            for i in range(sides):
                j = (i + 1) % sides
                self.face((center_a, ring_a[j], ring_a[i]), color, part)
                self.face((center_b, ring_b[i], ring_b[j]), color, part)

    def torus(
        self,
        center: Vec3,
        major: float,
        minor: float,
        color: str,
        part: str,
        major_seg: int = 28,
        minor_seg: int = 7,
    ) -> None:
        """Toro em torno do eixo Y (plano da roda XZ)."""
        rings: list[list[int]] = []
        for i in range(major_seg):
            u = 2.0 * math.pi * i / major_seg
            cu, su = math.cos(u), math.sin(u)
            ring: list[int] = []
            for j in range(minor_seg):
                v = 2.0 * math.pi * j / minor_seg
                cv, sv = math.cos(v), math.sin(v)
                radial = major + minor * cv
                ring.append(
                    self.vertex(
                        (
                            center[0] + radial * cu,
                            center[1] + minor * sv,
                            center[2] + radial * su,
                        )
                    )
                )
            rings.append(ring)
        for i in range(major_seg):
            i2 = (i + 1) % major_seg
            for j in range(minor_seg):
                j2 = (j + 1) % minor_seg
                self.face(
                    (rings[i][j], rings[i][j2], rings[i2][j2], rings[i2][j]),
                    color,
                    part,
                )

    def box(
        self,
        center: Vec3,
        size: tuple[float, float, float],
        color: str,
        part: str,
    ) -> None:
        hx, hy, hz = size[0] / 2.0, size[1] / 2.0, size[2] / 2.0
        c = [
            (center[0] - hx, center[1] - hy, center[2] - hz),
            (center[0] + hx, center[1] - hy, center[2] - hz),
            (center[0] + hx, center[1] + hy, center[2] - hz),
            (center[0] - hx, center[1] + hy, center[2] - hz),
            (center[0] - hx, center[1] - hy, center[2] + hz),
            (center[0] + hx, center[1] - hy, center[2] + hz),
            (center[0] + hx, center[1] + hy, center[2] + hz),
            (center[0] - hx, center[1] + hy, center[2] + hz),
        ]
        idx = [self.vertex(v) for v in c]
        for quad in (
            (0, 3, 2, 1),  # baixo
            (4, 5, 6, 7),  # cima
            (0, 1, 5, 4),  # frente
            (1, 2, 6, 5),  # direita
            (2, 3, 7, 6),  # trás
            (3, 0, 4, 7),  # esquerda
        ):
            self.face(tuple(idx[k] for k in quad), color, part)


def build_model(geom: FrameGeometry, fit: FitResult | None = None) -> Model3D:
    """Constrói a malha 3D paramétrica do quadro e componentes principais."""
    b = _Builder()
    p = geom.params

    # Tubos do quadro e garfo.
    for name, (p1, p2) in segments(geom).items():
        radius = TUBE_WIDTHS_MM.get(name, 14.0) / 2.0
        color = FORK_COLOR if name.startswith("fork") else FRAME_COLOR
        part = "fork" if name.startswith("fork") else "frame"
        b.cylinder(_p3(p1), _p3(p2), radius, color, part)

    # Rodas: pneu (toro), aro (toro mais fino) e cubo.
    tire_minor = max(14.0, min(24.0, p.wheel_radius_mm * 0.06))
    rim_major = p.wheel_radius_mm - tire_minor * 2.4
    for axle in (geom.rear_axle, geom.front_axle):
        c = _p3(axle)
        b.torus(
            c,
            p.wheel_radius_mm - tire_minor,
            tire_minor,
            TIRE_COLOR,
            "wheel",
            major_seg=28,
            minor_seg=7,
        )
        b.torus(
            c, rim_major, 7.0, RIM_COLOR, "wheel", major_seg=24, minor_seg=5
        )
        b.cylinder(
            (c[0], c[1] - 55.0, c[2]),
            (c[0], c[1] + 55.0, c[2]),
            18.0,
            METAL_COLOR,
            "wheel",
            sides=10,
        )

    # Canote e selim.
    ang_s = math.radians(p.seat_tube_angle_deg)
    axis = (-math.cos(ang_s), 0.0, math.sin(ang_s))
    seat_top = geom.seat_tube_top
    if fit is not None:
        saddle = (fit.saddle_x_mm, 0.0, fit.saddle_y_mm)
    else:
        saddle = (
            seat_top.x + axis[0] * 140.0,
            0.0,
            seat_top.y + axis[2] * 140.0,
        )
    post_bottom = (seat_top.x, 0.0, seat_top.y)
    post_top = (
        saddle[0] - axis[0] * 18.0,
        saddle[1],
        saddle[2] - axis[2] * 18.0,
    )
    b.cylinder(post_bottom, post_top, 13.5, POST_COLOR, "seatpost", sides=10)
    # Selim: caixa alongada em X, com largura lateral e pouca espessura.
    b.box(saddle, (255.0, 140.0, 28.0), SADDLE_COLOR, "saddle")
    b.box(
        (saddle[0] + 105.0, saddle[1], saddle[2] - 2.0),
        (90.0, 42.0, 26.0),
        SADDLE_COLOR,
        "saddle",
    )

    # Mesa e guidão (usa o ponto do bike fit quando disponível).
    if fit is not None:
        bar = (fit.bar_x_mm, 0.0, fit.bar_y_mm)
    else:
        bar = (
            geom.head_tube_top.x + 75.0,
            0.0,
            geom.head_tube_top.y + 32.0,
        )
    clamp = (geom.head_tube_top.x, 0.0, geom.head_tube_top.y + 28.0)
    b.cylinder((geom.head_tube_top.x, 0.0, geom.head_tube_top.y), clamp, 17.0, BAR_COLOR, "handlebar", sides=10)
    b.cylinder(clamp, bar, 15.0, BAR_COLOR, "handlebar", sides=10)
    b.cylinder(
        (bar[0], bar[1] - 210.0, bar[2]),
        (bar[0], bar[1] + 210.0, bar[2]),
        12.0,
        BAR_COLOR,
        "handlebar",
        sides=10,
    )

    # Coroa/pedivela simplificados no movimento central.
    b.cylinder(
        (0.0, -8.0, 0.0), (0.0, 8.0, 0.0), 100.0, CHAINRING_COLOR, "drivetrain", sides=24
    )
    crank_len = (
        fit.input.crank_length_mm
        if fit is not None and fit.input is not None
        else 172.5
    )
    b.cylinder(
        (0.0, 30.0, 0.0), (crank_len, 30.0, 0.0), 8.0, METAL_COLOR, "drivetrain", sides=8
    )

    return Model3D(vertices=tuple(b.vertices), faces=tuple(b.faces))
