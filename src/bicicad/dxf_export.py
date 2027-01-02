"""Exportação DXF 1:1 (R12 ASCII) do quadro, em milímetros (P2).

O DXF sai em coordenadas reais do modelo (origem no BB, Y para cima), sem
escala de página, para conferência e uso em CAD. As camadas lógicas do app
são mapeadas para layers DXF.
"""

from __future__ import annotations

import math

from .bikefit import FitResult
from .details import build_details
from .dimensions import arc_points, build_dimensions
from .geometry import FrameGeometry, Point, axle_steering_line, segments
from .layers import TUBE_WIDTHS_MM, Layers
from .rider import build_rider_silhouette

_LAYER_TABLE = {
    "frame": ("FRAME", 7),
    "frame_outline": ("FRAME_OUTLINE", 8),
    "wheels": ("WHEELS", 5),
    "details": ("DETAILS", 8),
    "bikefit": ("BIKE_FIT", 3),
    "dimensions": ("DIMENSIONS", 6),
    "aux_line": ("AUX_LINE", 1),
    "ground": ("GROUND", 9),
    "ghost": ("GHOST", 8),
}


class _Dxf:
    def __init__(self) -> None:
        self.pairs: list[tuple[int, object]] = []
        self.used_layers: set[str] = set()

    def add(self, code: int, value: object) -> None:
        self.pairs.append((code, value))

    def line(self, layer: str, a: Point, b: Point) -> None:
        name = _LAYER_TABLE[layer][0]
        self.used_layers.add(name)
        self.add(0, "LINE")
        self.add(8, name)
        self.add(10, f"{a.x:.4f}")
        self.add(20, f"{a.y:.4f}")
        self.add(30, "0.0")
        self.add(11, f"{b.x:.4f}")
        self.add(21, f"{b.y:.4f}")
        self.add(31, "0.0")

    def circle(self, layer: str, center: Point, radius: float) -> None:
        name = _LAYER_TABLE[layer][0]
        self.used_layers.add(name)
        self.add(0, "CIRCLE")
        self.add(8, name)
        self.add(10, f"{center.x:.4f}")
        self.add(20, f"{center.y:.4f}")
        self.add(30, "0.0")
        self.add(40, f"{radius:.4f}")

    def polyline(self, layer: str, points: tuple[Point, ...], closed: bool = True) -> None:
        """Polilinha 2D R12 (POLYLINE + VERTEX + SEQEND)."""
        if len(points) < 2:
            return
        name = _LAYER_TABLE[layer][0]
        self.used_layers.add(name)
        self.add(0, "POLYLINE")
        self.add(8, name)
        self.add(66, 1)
        self.add(70, 1 if closed else 0)
        for pt in points:
            self.add(0, "VERTEX")
            self.add(8, name)
            self.add(10, f"{pt.x:.4f}")
            self.add(20, f"{pt.y:.4f}")
            self.add(30, "0.0")
        self.add(0, "SEQEND")
        self.add(8, name)

    def text(self, layer: str, pos: Point, height: float, text: str) -> None:
        name = _LAYER_TABLE[layer][0]
        self.used_layers.add(name)
        self.add(0, "TEXT")
        self.add(8, name)
        self.add(10, f"{pos.x:.4f}")
        self.add(20, f"{pos.y:.4f}")
        self.add(30, "0.0")
        self.add(40, f"{height:.4f}")
        self.add(1, text)
        self.add(72, 1)
        self.add(11, f"{pos.x:.4f}")
        self.add(21, f"{pos.y:.4f}")
        self.add(31, "0.0")


def _tube_outline(geom: FrameGeometry) -> list[tuple[Point, Point]]:
    edges: list[tuple[Point, Point]] = []
    for name, (p1, p2) in segments(geom).items():
        dx, dy = p2.x - p1.x, p2.y - p1.y
        length = math.hypot(dx, dy)
        if length < 1e-9:
            continue
        half = TUBE_WIDTHS_MM.get(name, 14.0) / 2.0
        nx, ny = -dy / length * half, dx / length * half
        c1 = Point(p1.x + nx, p1.y + ny)
        c2 = Point(p2.x + nx, p2.y + ny)
        c3 = Point(p2.x - nx, p2.y - ny)
        c4 = Point(p1.x - nx, p1.y - ny)
        edges.extend([(c1, c2), (c2, c3), (c3, c4), (c4, c1)])
    return edges


def render_frame_dxf(
    geom: FrameGeometry,
    fit: FitResult | None = None,
    layers: Layers | None = None,
    ghost: FrameGeometry | None = None,
) -> str:
    if layers is None:
        layers = Layers()
    d = _Dxf()
    params = geom.params

    if ghost is not None:
        for p1, p2 in segments(ghost).values():
            d.line("ghost", p1, p2)

    if layers.aux_line:
        top, bottom = axle_steering_line(geom)
        d.line("aux_line", top, bottom)

    if layers.frame:
        segs = segments(geom)
        for p1, p2 in segs.values():
            d.line("frame", p1, p2)
        for p1, p2 in _tube_outline(geom):
            d.line("frame_outline", p1, p2)

    if layers.wheels:
        for axle in (geom.rear_axle, geom.front_axle):
            d.circle("wheels", axle, params.wheel_radius_mm)

    if layers.details:
        details = build_details(geom, fit)
        for ln in details.lines:
            d.line("details", ln.a, ln.b)
        for ci in details.circles:
            d.circle("details", ci.center, ci.radius)
        for poly in details.polygons:
            pts = poly.points
            for a, b in zip(pts, pts[1:] + pts[:1]):
                d.line("details", a, b)

    if layers.bikefit and fit is not None:
        silhouette = build_rider_silhouette(fit)
        for part in silhouette.parts:
            d.polyline("bikefit", part.points, closed=True)
        for x, y in ((fit.saddle_x_mm, fit.saddle_y_mm),
                     (fit.bar_x_mm, fit.bar_y_mm)):
            d.circle("bikefit", Point(x, y), 12.0)

    dims = build_dimensions(geom)
    if layers.ground:
        g1, g2 = dims.ground
        d.line("ground", g1, g2)

    if layers.dimensions:
        for dim in dims.linear:
            d.line("dimensions", dim.dim_a, dim.dim_b)
            mid = Point(
                (dim.dim_a.x + dim.dim_b.x) / 2.0,
                (dim.dim_a.y + dim.dim_b.y) / 2.0,
            )
            d.text("dimensions", mid, 14.0, dim.text)
        for angle in dims.angles:
            pts = arc_points(
                angle.vertex, angle.start_deg, angle.end_deg, angle.radius
            )
            for a, b in zip(pts, pts[1:]):
                d.line("dimensions", a, b)
            mid_deg = math.radians((angle.start_deg + angle.end_deg) / 2.0)
            label_pos = Point(
                angle.vertex.x + (angle.radius + 30.0) * math.cos(mid_deg),
                angle.vertex.y + (angle.radius + 30.0) * math.sin(mid_deg),
            )
            d.text("dimensions", label_pos, 14.0, angle.text)

    # Monta o arquivo com apenas as layers usadas.
    lines: list[str] = []

    def emit(code: int, value: object) -> None:
        lines.append(str(code))
        lines.append(str(value))

    emit(0, "SECTION")
    emit(2, "HEADER")
    emit(9, "$ACADVER")
    emit(1, "AC1009")
    emit(9, "$INSUNITS")
    emit(70, 4)
    emit(9, "$MEASUREMENT")
    emit(70, 1)
    emit(0, "ENDSEC")

    used = sorted(d.used_layers)
    emit(0, "SECTION")
    emit(2, "TABLES")
    emit(0, "TABLE")
    emit(2, "LAYER")
    emit(70, len(used))
    for name in used:
        color = next(c for n, c in _LAYER_TABLE.values() if n == name)
        emit(0, "LAYER")
        emit(2, name)
        emit(70, 0)
        emit(62, color)
        emit(6, "CONTINUOUS")
    emit(0, "ENDTAB")
    emit(0, "ENDSEC")

    emit(0, "SECTION")
    emit(2, "ENTITIES")
    for code, value in d.pairs:
        emit(code, value)
    emit(0, "ENDSEC")
    emit(0, "EOF")
    return "\n".join(lines) + "\n"


def export_frame_dxf(
    geom: FrameGeometry,
    path: str,
    fit: FitResult | None = None,
    layers: Layers | None = None,
    ghost: FrameGeometry | None = None,
) -> None:
    content = render_frame_dxf(geom, fit=fit, layers=layers, ghost=ghost)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
