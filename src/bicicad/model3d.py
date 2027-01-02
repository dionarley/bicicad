"""Modelo 3D paramétrico de bicicleta, gerado dos mesmos nós do desenho 2D.

Coordenadas em mm: X para frente, Y lateral (esquerda positivo), Z para cima.
A malha é de faces poligonais (triângulos/quads) com cor e parte, usada pelo
visualizador em perspectiva e pela futura exportação glTF/OBJ.

Construção: tubos do quadro com caixa de direção e movimento central, garfo
com coroa e duas lâminas, traseira com dois pares de escoras, dropouts com
rasgo aberto para o eixo, rodas com pneu/aro/cubo/raios, selim e guidão com
forma, transmissão e um manequim opcional gerado do bike fit.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .bikefit import FitResult
from .geometry import FrameGeometry
from .rider import rider_joints, rider_measures

# Paleta própria do bicicad aplicada ao 3D.
FRAME_COLOR = "#1f5f58"
FORK_COLOR = "#174a45"
TIRE_COLOR = "#2b2f33"
RIM_COLOR = "#9aa19d"
METAL_COLOR = "#6b7472"
SADDLE_COLOR = "#2f3a3d"
POST_COLOR = "#3b4648"
BAR_COLOR = "#3b4648"
CHAINRING_COLOR = "#4f5a58"
RIDER_3D_COLOR = "#8fb3ad"

# Larguras laterais (mm) usadas na construção.
_REAR_DROPOUT_Y = 52.0
_FRONT_DROPOUT_Y = 48.0
_DROPOUT_THICKNESS = 8.0
_BB_SHELL_HALF = 36.0
_SPOKE_COUNT = 20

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


def _add(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _scale(a: Vec3, s: float) -> Vec3:
    return (a[0] * s, a[1] * s, a[2] * s)


def _dot(a: Vec3, b: Vec3) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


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


def _p3(p) -> Vec3:
    return (p.x, 0.0, p.y)


def _lerp3(a: Vec3, b: Vec3, t: float) -> Vec3:
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def _basis(d: Vec3, ref: Vec3) -> tuple[Vec3, Vec3]:
    """Base ortonormal destra (u, v) perpendicular a d."""
    u = _cross(d, ref)
    if math.sqrt(_dot(u, u)) < 1e-6:
        alt = (1.0, 0.0, 0.0) if abs(ref[0]) < 0.9 else (0.0, 1.0, 0.0)
        u = _cross(d, alt)
    u = _normalize(u)
    v = _cross(d, u)
    return u, v


class _Builder:
    def __init__(self) -> None:
        self.vertices: list[Vec3] = []
        self.faces: list[Face3D] = []

    def vertex(self, v: Vec3) -> int:
        self.vertices.append(v)
        return len(self.vertices) - 1

    def face(self, indices: tuple[int, ...], color: str, part: str) -> None:
        self.faces.append(Face3D(indices, color, part))

    # ------------------------------------------------------------ primitivas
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
        self.path_loft(
            [a, b],
            [radius, radius],
            color,
            part,
            sides=sides,
            caps=caps,
        )

    def path_loft(
        self,
        points: list[Vec3],
        radii_u: list[float],
        color: str,
        part: str,
        radii_v: list[float] | None = None,
        sides: int = 10,
        caps: bool = True,
        ref: Vec3 = (0.0, 0.0, 1.0),
    ) -> None:
        """Tubo/loft ao longo de uma polilinha com seções elípticas."""
        n = len(points)
        if n < 2:
            return
        if radii_v is None:
            radii_v = radii_u
        rings: list[list[int]] = []
        prev_u: Vec3 | None = None
        for i, center in enumerate(points):
            if i == 0:
                d = _normalize(_sub(points[1], points[0]))
            elif i == n - 1:
                d = _normalize(_sub(points[-1], points[-2]))
            else:
                d = _normalize(_sub(points[i + 1], points[i - 1]))
            if prev_u is None:
                u, v = _basis(d, ref)
            else:
                u = _sub(prev_u, _scale(d, _dot(prev_u, d)))
                if math.sqrt(_dot(u, u)) < 1e-8:
                    u, v = _basis(d, ref)
                else:
                    u = _normalize(u)
                    v = _cross(d, u)
            prev_u = u
            ru, rv = radii_u[i], radii_v[i]
            ring: list[int] = []
            for k in range(sides):
                ang = 2.0 * math.pi * k / sides
                offset = _add(
                    _scale(u, math.cos(ang) * ru),
                    _scale(v, math.sin(ang) * rv),
                )
                ring.append(self.vertex(_add(center, offset)))
            rings.append(ring)
        for ring_a, ring_b in zip(rings, rings[1:]):
            for k in range(sides):
                k2 = (k + 1) % sides
                self.face(
                    (ring_a[k], ring_a[k2], ring_b[k2], ring_b[k]),
                    color,
                    part,
                )
        if caps:
            c0 = self.vertex(points[0])
            c1 = self.vertex(points[-1])
            for k in range(sides):
                k2 = (k + 1) % sides
                self.face((c0, rings[0][k2], rings[0][k]), color, part)
                self.face((c1, rings[-1][k], rings[-1][k2]), color, part)

    def ellipsoid(
        self,
        center: Vec3,
        radii: Vec3,
        color: str,
        part: str,
        rings: int = 6,
        segments: int = 12,
    ) -> None:
        """Elipsoide UV alinhado aos eixos X/Y/Z."""
        cx, cy, cz = center
        rx, ry, rz = radii
        top = self.vertex((cx, cy, cz + rz))
        bottom = self.vertex((cx, cy, cz - rz))
        ring_ids: list[list[int]] = []
        for i in range(1, rings):
            phi = math.pi * i / rings
            r = math.sin(phi)
            z = cz + rz * math.cos(phi)
            ring: list[int] = []
            for k in range(segments):
                theta = 2.0 * math.pi * k / segments
                ring.append(
                    self.vertex(
                        (
                            cx + rx * r * math.cos(theta),
                            cy + ry * r * math.sin(theta),
                            z,
                        )
                    )
                )
            ring_ids.append(ring)
        first = ring_ids[0]
        for k in range(segments):
            k2 = (k + 1) % segments
            self.face((top, first[k], first[k2]), color, part)
        for upper, lower in zip(ring_ids, ring_ids[1:]):
            for k in range(segments):
                k2 = (k + 1) % segments
                self.face((upper[k], lower[k], lower[k2], upper[k2]), color, part)
        last = ring_ids[-1]
        for k in range(segments):
            k2 = (k + 1) % segments
            self.face((bottom, last[k2], last[k]), color, part)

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

    def annulus(
        self,
        center_xz: tuple[float, float],
        y0: float,
        y1: float,
        outer: float,
        inner: float,
        color: str,
        part: str,
        sides: int = 32,
    ) -> None:
        """Anel extrudado ao longo de Y (coroa, flanges, aro chato)."""
        cx, cz = center_xz
        # Base destra para eixo +Y: u = +X, v = -Z.
        outer_pts: list[tuple[float, float, float, float]] = []
        for k in range(sides):
            ang = 2.0 * math.pi * k / sides
            dx = math.cos(ang) * outer
            dz = -math.sin(ang) * outer
            ix = math.cos(ang) * inner
            iz = -math.sin(ang) * inner
            outer_pts.append((cx + dx, cx + ix, cz + dz, cz + iz))
        o0 = [self.vertex((ox, y0, oz)) for ox, _ix, oz, _iz in outer_pts]
        o1 = [self.vertex((ox, y1, oz)) for ox, _ix, oz, _iz in outer_pts]
        i0 = [self.vertex((ix, y0, iz)) for _ox, ix, _oz, iz in outer_pts]
        i1 = [self.vertex((ix, y1, iz)) for _ox, ix, _oz, iz in outer_pts]
        for k in range(sides):
            k2 = (k + 1) % sides
            # Paredes externa e interna.
            self.face((o0[k], o0[k2], o1[k2], o1[k]), color, part)
            self.face((i0[k], i1[k], i1[k2], i0[k2]), color, part)
            # Tampas em y0 (face -Y) e y1 (face +Y).
            self.face((o0[k], i0[k], i0[k2], o0[k2]), color, part)
            self.face((o1[k], o1[k2], i1[k2], i1[k]), color, part)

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


# ---------------------------------------------------------------- quadro
def _add_frame(geom: FrameGeometry, b: _Builder) -> None:
    bb = _p3(geom.bb)
    seat_top = _p3(geom.seat_tube_top)
    head_top = _p3(geom.head_tube_top)
    head_base = _p3(geom.head_tube_base)
    rear = _p3(geom.rear_axle)

    # Tubos principais com diâmetros plausíveis (mm).
    b.cylinder(bb, seat_top, 16.0, FRAME_COLOR, "frame", sides=14)
    b.cylinder(seat_top, head_top, 14.5, FRAME_COLOR, "frame", sides=14)
    b.cylinder(head_base, bb, 19.0, FRAME_COLOR, "frame", sides=14)
    b.cylinder(head_base, head_top, 22.0, FRAME_COLOR, "frame", sides=18)
    # Caixa de direção: anéis de reforço nas extremidades.
    for z_center in (geom.head_tube_top, geom.head_tube_base):
        p = _p3(z_center)
        b.cylinder(
            (p[0], -25.0, p[2]),
            (p[0], 25.0, p[2]),
            25.0,
            FRAME_COLOR,
            "frame",
            sides=16,
        )
    # Movimento central (shell BSA ~68 mm de largura).
    b.cylinder(
        (bb[0], -_BB_SHELL_HALF, bb[2]),
        (bb[0], _BB_SHELL_HALF, bb[2]),
        25.0,
        FRAME_COLOR,
        "frame",
        sides=20,
    )

    # Chainstays: dois tubos laterais, com leve arco para fora.
    cs_mid_x = (bb[0] + rear[0]) * 0.5
    for side in (-1.0, 1.0):
        points = [
            (bb[0], side * 28.0, bb[2]),
            (cs_mid_x, side * 58.0, bb[2] + (rear[2] - bb[2]) * 0.42 + 3.0),
            (rear[0] + 8.0, side * _REAR_DROPOUT_Y, rear[2]),
        ]
        b.path_loft(points, [10.5, 9.0, 7.5], FRAME_COLOR, "frame", sides=10)

    # Seatstays: do tubo de selim até os dropouts, também em par.
    seat_dir = _normalize(_sub(seat_top, bb))
    stay_top = _add(bb, _scale(seat_dir, (geom.params.seat_tube_length_mm - 32.0)))
    for side in (-1.0, 1.0):
        points = [
            (stay_top[0], side * 15.0, stay_top[2]),
            (
                (stay_top[0] + rear[0]) * 0.5,
                side * 38.0,
                (stay_top[2] + rear[2]) * 0.5 + 8.0,
            ),
            (rear[0], side * _REAR_DROPOUT_Y, rear[2]),
        ]
        b.path_loft(points, [8.5, 7.5, 6.5], FRAME_COLOR, "frame", sides=10)

    # Pequena ponte entre as escoras, acima do pneu.
    bridge_x = rear[0] + 90.0
    bridge_z = rear[2] + 110.0
    b.cylinder(
        (bridge_x, -37.0, bridge_z),
        (bridge_x, 37.0, bridge_z),
        4.5,
        FRAME_COLOR,
        "frame",
        sides=8,
    )


def _add_fork(geom: FrameGeometry, b: _Builder) -> None:
    crown = _p3(geom.fork_crown)
    axis_end = _p3(geom.fork_axis_end)
    axle = _p3(geom.front_axle)

    # Coroa do garfo, atravessando de uma lâmina à outra.
    b.cylinder(
        (crown[0], -60.0, crown[2]),
        (crown[0], 60.0, crown[2]),
        26.0,
        FORK_COLOR,
        "fork",
        sides=16,
    )
    # Tubo de direção do garfo (steerer) interno ao head tube.
    b.cylinder(crown, (_p3(geom.head_tube_top) if False else crown), 14.0, FORK_COLOR, "fork")
    # Duas lâminas laterais, afastadas e convergindo para os dropouts.
    for side in (-1.0, 1.0):
        points = [
            (crown[0], side * 42.0, crown[2]),
            (axis_end[0], side * 47.0, axis_end[2]),
            (axle[0], side * _FRONT_DROPOUT_Y, axle[2]),
        ]
        b.path_loft(points, [13.5, 10.5, 8.0], FORK_COLOR, "fork", sides=10)


def _add_dropout(
    b: _Builder,
    axle: Vec3,
    y_center: float,
    color: str,
) -> None:
    """Placa de dropout com rasgo em U aberto para baixo (eixo no centro)."""
    ax, _ay, az = axle
    thick = _DROPOUT_THICKNESS
    # Ponte superior acima do eixo (fundo do rasgo em az + 12).
    b.box((ax, y_center, az + 23.0), (44.0, thick, 22.0), color, "dropout")
    # Laterais do rasgo: vão livre de 14 mm entre x = ax - 7 e ax + 7.
    b.box((ax - 14.5, y_center, az - 12.0), (15.0, thick, 48.0), color, "dropout")
    b.box((ax + 14.5, y_center, az - 12.0), (15.0, thick, 48.0), color, "dropout")


def _add_dropouts(geom: FrameGeometry, b: _Builder) -> None:
    rear = _p3(geom.rear_axle)
    front = _p3(geom.front_axle)
    for side in (-1.0, 1.0):
        _add_dropout(b, rear, side * _REAR_DROPOUT_Y, FRAME_COLOR)
        _add_dropout(b, front, side * _FRONT_DROPOUT_Y, FORK_COLOR)


# ---------------------------------------------------------------- rodas
def _add_wheels(geom: FrameGeometry, b: _Builder) -> None:
    p = geom.params
    tire_minor = max(14.0, min(24.0, p.wheel_radius_mm * 0.06))
    rim_major = p.wheel_radius_mm - tire_minor * 2.4
    for axle in (geom.rear_axle, geom.front_axle):
        c = _p3(axle)
        # Pneu e aro.
        b.torus(
            c,
            p.wheel_radius_mm - tire_minor,
            tire_minor,
            TIRE_COLOR,
            "wheel",
            major_seg=36,
            minor_seg=8,
        )
        b.torus(c, rim_major, 8.0, RIM_COLOR, "wheel", major_seg=36, minor_seg=6)
        # Cubo, flanges e eixo passante pelos dropouts.
        b.cylinder(
            (c[0], -55.0, c[2]),
            (c[0], 55.0, c[2]),
            16.0,
            METAL_COLOR,
            "wheel",
            sides=12,
        )
        for y0, y1 in ((-37.0, -33.0), (33.0, 37.0)):
            b.cylinder(
                (c[0], y0, c[2]),
                (c[0], y1, c[2]),
                27.0,
                METAL_COLOR,
                "wheel",
                sides=14,
            )
        b.cylinder(
            (c[0], -74.0, c[2]),
            (c[0], 74.0, c[2]),
            6.0,
            METAL_COLOR,
            "wheel",
            sides=8,
        )
        # Raios alternando os flanges do cubo até o aro.
        for i in range(_SPOKE_COUNT):
            ang = 2.0 * math.pi * i / _SPOKE_COUNT
            side = -1.0 if i % 2 == 0 else 1.0
            hub_ang = ang + 0.28 * side
            hub = (
                c[0] + 26.0 * math.cos(hub_ang),
                side * 35.0,
                c[2] + 26.0 * math.sin(hub_ang),
            )
            rim = (
                c[0] + (rim_major - 4.0) * math.cos(ang),
                side * 3.0,
                c[2] + (rim_major - 4.0) * math.sin(ang),
            )
            b.cylinder(hub, rim, 1.4, RIM_COLOR, "spoke", sides=5, caps=False)


# ---------------------------------------------------------------- conjunto
def _saddle_reference(geom: FrameGeometry, fit: FitResult | None) -> tuple[Vec3, Vec3]:
    p = geom.params
    ang = math.radians(p.seat_tube_angle_deg)
    axis = (-math.cos(ang), 0.0, math.sin(ang))
    seat_top = _p3(geom.seat_tube_top)
    if fit is not None:
        saddle = (fit.saddle_x_mm, 0.0, fit.saddle_y_mm)
    else:
        saddle = _add(seat_top, _scale(axis, 140.0))
    return saddle, axis


def _add_seatpost_saddle(geom: FrameGeometry, fit: FitResult | None, b: _Builder) -> None:
    saddle, axis = _saddle_reference(geom, fit)
    seat_top = _p3(geom.seat_tube_top)
    post_top = _add(saddle, _scale(axis, -18.0))
    b.cylinder(seat_top, post_top, 13.6, POST_COLOR, "seatpost", sides=12)
    # Abraçadeira do canote, logo abaixo do selim.
    b.box((post_top[0], 0.0, post_top[2] - 4.0), (34.0, 44.0, 18.0), POST_COLOR, "seatpost")

    tilt = 0.0
    if fit is not None and fit.input is not None:
        tilt = math.radians(fit.input.saddle_tilt_deg)
    # Selim com bico estreito e traseira larga: loft de seções elípticas em X.
    stations = (
        (-128.0, 42.0, 8.0),
        (-96.0, 68.0, 10.5),
        (-55.0, 75.0, 12.0),
        (0.0, 70.0, 11.5),
        (55.0, 52.0, 9.0),
        (105.0, 30.0, 8.0),
        (132.0, 16.0, 5.5),
    )
    points: list[Vec3] = []
    radii_u: list[float] = []
    radii_v: list[float] = []
    for dx, half_w, half_h in stations:
        points.append(
            (
                saddle[0] + dx * math.cos(tilt),
                0.0,
                saddle[2] - 4.0 + dx * math.sin(tilt),
            )
        )
        radii_u.append(half_w)
        radii_v.append(half_h)
    b.path_loft(
        points,
        radii_u,
        SADDLE_COLOR,
        "saddle",
        radii_v=radii_v,
        sides=14,
        caps=True,
        ref=(0.0, 0.0, 1.0),
    )
    # Trilhos metálicos sob o selim.
    for side in (-1.0, 1.0):
        z_rail = saddle[2] - 22.0
        b.cylinder(
            (saddle[0] - 65.0, side * 20.0, z_rail),
            (saddle[0] + 65.0, side * 20.0, z_rail),
            4.0,
            METAL_COLOR,
            "saddle",
            sides=8,
        )


def _add_handlebar(geom: FrameGeometry, fit: FitResult | None, b: _Builder) -> None:
    p = geom.params
    alpha = math.radians(p.head_tube_angle_deg)
    steer_dir = (-math.cos(alpha), 0.0, math.sin(alpha))
    head_top = _p3(geom.head_tube_top)

    if fit is not None:
        spacer = fit.input.spacer_stack_mm if fit.input is not None else 20.0
        half = fit.recommended_bar_width_mm / 2.0
        bar = (fit.bar_x_mm, 0.0, fit.bar_y_mm)
    else:
        spacer = 20.0
        half = 210.0
        bar = (geom.head_tube_top.x + 75.0, 0.0, geom.head_tube_top.y + 32.0)
    clamp = _add(head_top, _scale(steer_dir, spacer))

    # Espaçadores/tubo de direção acima do head tube e mesa até o guidão.
    b.cylinder(head_top, clamp, 18.0, POST_COLOR, "handlebar", sides=12)
    b.cylinder(clamp, bar, 15.0, BAR_COLOR, "handlebar", sides=12)
    # Tampa superior do tubo de direção.
    b.cylinder(clamp, _add(clamp, _scale(steer_dir, 8.0)), 19.5, BAR_COLOR, "handlebar", sides=12)

    # Guidão com leve backsweep e elevação nas pontas.
    def bar_point(y: float) -> Vec3:
        f = abs(y) / max(half, 1.0)
        return (bar[0] - 18.0 * f * f, y, bar[2] + 14.0 * f * f)

    fractions = (-1.0, -0.55, 0.0, 0.55, 1.0)
    points = [bar_point(f * half) for f in fractions]
    b.path_loft(
        points,
        [11.0, 11.5, 12.0, 11.5, 11.0],
        BAR_COLOR,
        "handlebar",
        sides=12,
        caps=True,
        ref=(0.0, 0.0, 1.0),
    )
    # Manoplas emborrachadas nas pontas e alavancas de freio.
    for side in (-1.0, 1.0):
        g0 = bar_point(side * (half - 92.0))
        g1 = bar_point(side * half)
        b.cylinder(g0, g1, 15.5, SADDLE_COLOR, "handlebar", sides=12)
        lever_base = bar_point(side * (half - 40.0))
        b.cylinder(
            (lever_base[0] + 18.0, lever_base[1], lever_base[2] - 4.0),
            (lever_base[0] + 92.0, lever_base[1], lever_base[2] - 24.0),
            5.0,
            METAL_COLOR,
            "handlebar",
            sides=8,
        )


def _add_drivetrain(geom: FrameGeometry, fit: FitResult | None, b: _Builder) -> None:
    crank_len = (
        fit.input.crank_length_mm
        if fit is not None and fit.input is not None
        else 172.5
    )
    # Eixo do movimento central e aranha.
    b.cylinder((0.0, -40.0, 0.0), (0.0, 40.0, 0.0), 10.0, METAL_COLOR, "drivetrain", sides=10)
    b.cylinder((0.0, -36.0, 0.0), (0.0, -28.0, 0.0), 22.0, METAL_COLOR, "drivetrain", sides=16)

    # Coroa vazada do lado direito (Y negativo), com aranha de 5 braços.
    b.annulus((0.0, 0.0), -34.0, -30.0, 100.0, 84.0, CHAINRING_COLOR, "drivetrain", sides=36)
    for i in range(5):
        ang = 2.0 * math.pi * i / 5.0 + 0.25
        b.cylinder(
            (0.0, -32.0, 0.0),
            (84.0 * math.cos(ang), -32.0, 84.0 * math.sin(ang)),
            5.0,
            METAL_COLOR,
            "drivetrain",
            sides=6,
        )
    # Cassete na roda traseira.
    rear = geom.rear_axle
    for radius, y0, y1 in ((46.0, -46.0, -42.0), (38.0, -42.0, -38.0), (30.0, -38.0, -34.0)):
        b.cylinder(
            (rear.x, y0, rear.y),
            (rear.x, y1, rear.y),
            radius,
            METAL_COLOR,
            "drivetrain",
            sides=20,
        )

    # Pedivelas opostos (direito em +X, esquerdo em -X) e pedais.
    b.cylinder((0.0, -38.0, 0.0), (crank_len, -38.0, 0.0), 9.0, METAL_COLOR, "drivetrain", sides=8)
    b.cylinder((0.0, 38.0, 0.0), (-crank_len, 38.0, 0.0), 9.0, METAL_COLOR, "drivetrain", sides=8)
    b.box((crank_len, -58.0, 0.0), (90.0, 70.0, 16.0), METAL_COLOR, "drivetrain")
    b.box((-crank_len, 58.0, 0.0), (90.0, 70.0, 16.0), METAL_COLOR, "drivetrain")


# ---------------------------------------------------------------- ciclista 3D
def _add_rider(b: _Builder, fit: FitResult) -> None:
    j = rider_joints(fit)
    m = rider_measures(fit)
    h = m["height"]
    color = RIDER_3D_COLOR

    hip, knee, ankle = j["hip"], j["knee"], j["ankle"]
    shoulder, elbow, hand = j["shoulder"], j["elbow"], j["hand"]
    head, neck = j["head"], j["neck"]

    def v3(p, y: float = 0.0) -> Vec3:
        return (p.x, y, p.y)

    # Tronco: loft elíptico do quadril aos ombros (profundidade em XZ,
    # largura em Y).
    b.path_loft(
        [v3(hip), v3(shoulder)],
        [0.070 * h, 0.088 * h],
        color,
        "rider",
        radii_v=[0.085 * h, 0.112 * h],
        sides=16,
        caps=True,
        ref=(0.0, 1.0, 0.0),
    )
    # Pelve e ombros arredondados.
    b.ellipsoid(v3(hip), (0.085 * h, 0.115 * h, 0.070 * h), color, "rider", rings=6, segments=14)
    b.ellipsoid(v3(shoulder), (0.078 * h, 0.122 * h, 0.066 * h), color, "rider", rings=6, segments=14)

    # Pescoço e cabeça.
    b.path_loft([v3(neck), v3(head)], [0.022 * h, 0.020 * h], color, "rider", sides=12)
    b.ellipsoid(
        v3(head),
        (0.040 * h, 0.038 * h, 0.060 * h),
        color,
        "rider",
        rings=7,
        segments=14,
    )

    # Braços e mãos em par lateral: ombro no tronco, mão na largura do guidão.
    shoulder_y = 0.105 * h
    hand_y = max(160.0, fit.recommended_bar_width_mm * 0.42)
    elbow_y = (shoulder_y + hand_y) * 0.5
    for side in (-1.0, 1.0):
        s_pt = v3(shoulder, side * shoulder_y)
        e_pt = v3(elbow, side * elbow_y)
        h_pt = v3(hand, side * hand_y)
        b.path_loft([s_pt, e_pt], [0.028 * h, 0.022 * h], color, "rider", sides=10)
        b.path_loft([e_pt, h_pt], [0.022 * h, 0.015 * h], color, "rider", sides=10)
        b.ellipsoid(e_pt, (0.024 * h, 0.022 * h, 0.024 * h), color, "rider", rings=5, segments=10)
        b.ellipsoid(h_pt, (0.018 * h, 0.018 * h, 0.016 * h), color, "rider", rings=5, segments=10)

    # Pernas e pés em par lateral.
    hip_y = 0.082 * h
    knee_y = 0.064 * h
    ankle_y = 0.055 * h
    heel, toe = j["heel"], j["toe"]
    foot_len = math.hypot(toe.x - heel.x, toe.y - heel.y)
    foot_mid = ((heel.x + toe.x) / 2.0, (heel.y + toe.y) / 2.0)
    for side in (-1.0, 1.0):
        h_pt = v3(hip, side * hip_y)
        k_pt = v3(knee, side * knee_y)
        a_pt = v3(ankle, side * ankle_y)
        b.path_loft([h_pt, k_pt], [0.040 * h, 0.028 * h], color, "rider", sides=12)
        b.path_loft([k_pt, a_pt], [0.028 * h, 0.018 * h], color, "rider", sides=12)
        b.ellipsoid(k_pt, (0.030 * h, 0.028 * h, 0.030 * h), color, "rider", rings=5, segments=10)
        b.ellipsoid(
            (foot_mid[0], side * ankle_y, foot_mid[1]),
            (0.38 * foot_len, 0.022 * h, 0.018 * h),
            color,
            "rider",
            rings=5,
            segments=10,
        )


def build_rider_model(fit: FitResult) -> Model3D:
    """Manequim 3D do ciclista (parte ``rider``) a partir do bike fit."""
    b = _Builder()
    _add_rider(b, fit)
    return Model3D(vertices=tuple(b.vertices), faces=tuple(b.faces))


def build_model(
    geom: FrameGeometry,
    fit: FitResult | None = None,
    show_rider: bool = False,
) -> Model3D:
    """Constrói a malha 3D paramétrica da bicicleta (e do ciclista opcional)."""
    b = _Builder()
    _add_frame(geom, b)
    _add_fork(geom, b)
    _add_dropouts(geom, b)
    _add_wheels(geom, b)
    _add_seatpost_saddle(geom, fit, b)
    _add_handlebar(geom, fit, b)
    _add_drivetrain(geom, fit, b)
    if show_rider and fit is not None:
        _add_rider(b, fit)
    return Model3D(vertices=tuple(b.vertices), faces=tuple(b.faces))
