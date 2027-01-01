"""Exportação da geometria do quadro para SVG 2D."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from .bikefit import FIT_BODY_COLOR, FIT_MARKER_COLOR, FitResult
from .details import DetailCircle, DetailLine, DetailPolygon, build_details
from .dimensions import (
    DIM_COLOR,
    DIM_TEXT_COLOR,
    GROUND_COLOR,
    arc_points,
    build_dimensions,
)
from .geometry import (
    AXLE_LINE_COLOR,
    AXLE_LINE_DASHARRAY,
    FrameGeometry,
    Point,
    axle_steering_line,
    segments,
)
from .layers import DETAIL_COLOR, DETAIL_FILL, TUBE_WIDTHS_MM, Layers


@dataclass
class SvgConfig:
    width_mm: float = 800.0
    height_mm: float = 600.0
    margin_mm: float = 40.0
    stroke_width: float = 2.0
    stroke_color: str = "#1a1a2e"
    fill_color: str = "none"
    show_dimensions: bool = True
    layers: Layers = field(default_factory=Layers)


def _bounds(points: list[Point]) -> tuple[float, float, float, float]:
    xs = [p.x for p in points]
    ys = [p.y for p in points]
    return min(xs), min(ys), max(xs), max(ys)


def _transform(
    point: Point,
    min_x: float,
    min_y: float,
    scale_x: float,
    scale_y: float,
    cfg: SvgConfig,
) -> tuple[float, float]:
    """Converte coordenadas matemáticas (Y para cima) para SVG (Y para baixo)."""
    x = cfg.margin_mm + (point.x - min_x) * scale_x
    y = cfg.margin_mm + (cfg.height_mm - 2 * cfg.margin_mm) - (
        (point.y - min_y) * scale_y
    )
    return x, y


def render_frame_svg(
    geom: FrameGeometry,
    cfg: SvgConfig | None = None,
    fit: FitResult | None = None,
    ghost: FrameGeometry | None = None,
) -> str:
    """Monta o conteúdo SVG do desenho lateral como string."""

    if cfg is None:
        cfg = SvgConfig()

    layers = cfg.layers
    annotations = cfg.show_dimensions
    show_dims = annotations and layers.dimensions
    show_ground = annotations and layers.ground
    show_bikefit = layers.bikefit and fit is not None

    segs = segments(geom)
    params = geom.params
    dims = build_dimensions(geom)
    details = build_details(geom, fit) if layers.details else None

    # Coleta todos os pontos visíveis para calcular bounds e escala
    all_points: list[Point] = []
    if layers.frame:
        for p1, p2 in segs.values():
            all_points.extend([p1, p2])
        all_points.extend([geom.bb, geom.rear_axle, geom.front_axle])
    if layers.aux_line:
        axle_top, axle_bottom = axle_steering_line(geom)
        all_points.extend([axle_top, axle_bottom])
    if layers.wheels:
        all_points.extend([geom.rear_axle, geom.front_axle])
    if show_bikefit and fit is not None:
        all_points.extend(
            [
                Point(fit.saddle_x_mm, fit.saddle_y_mm),
                Point(fit.bar_x_mm, fit.bar_y_mm),
                Point(fit.hip_x_mm, fit.hip_y_mm),
                Point(fit.knee_x_mm, fit.knee_y_mm),
                Point(fit.ankle_x_mm, fit.ankle_y_mm),
                Point(fit.shoulder_x_mm, fit.shoulder_y_mm),
            ]
        )
    if details is not None:
        for ln in details.lines:
            all_points.extend([ln.a, ln.b])
        for ci in details.circles:
            all_points.extend(
                [
                    Point(ci.center.x - ci.radius, ci.center.y - ci.radius),
                    Point(ci.center.x + ci.radius, ci.center.y + ci.radius),
                ]
            )
        for poly in details.polygons:
            all_points.extend(poly.points)
    if show_dims:
        for dim in dims.linear:
            all_points.extend([dim.dim_a, dim.dim_b])
        for angle in dims.angles:
            all_points.extend(
                arc_points(
                    angle.vertex, angle.start_deg, angle.end_deg, angle.radius * 1.5
                )
            )
    if show_ground:
        all_points.extend(dims.ground)
    if ghost is not None:
        for p1, p2 in segments(ghost).values():
            all_points.extend([p1, p2])

    if not all_points:
        all_points.extend([geom.bb, geom.rear_axle, geom.front_axle])

    min_x, min_y, max_x, max_y = _bounds(all_points)

    # Adiciona espaço para as rodas (raio) quando visíveis
    if layers.wheels:
        min_x -= params.wheel_radius_mm
        max_x += params.wheel_radius_mm
        min_y -= params.wheel_radius_mm
        max_y += params.wheel_radius_mm
    else:
        pad = 60.0
        min_x -= pad
        max_x += pad
        min_y -= pad
        max_y += pad

    range_x = max_x - min_x
    range_y = max_y - min_y

    # Escala para caber na área disponível (preservando proporção)
    available_x = cfg.width_mm - 2 * cfg.margin_mm
    available_y = cfg.height_mm - 2 * cfg.margin_mm
    scale = min(available_x / range_x, available_y / range_y)

    lines: list[str] = []
    lines.append('<?xml version="1.0" encoding="UTF-8"?>')
    lines.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{cfg.width_mm}mm" height="{cfg.height_mm}mm" '
        f'viewBox="0 0 {cfg.width_mm} {cfg.height_mm}">'
    )
    lines.append('  <title>bicicad - frame side view</title>')
    lines.append(
        f'  <rect width="{cfg.width_mm}" height="{cfg.height_mm}" '
        f'fill="white" stroke="none"/>'
    )

    def t(p: Point) -> tuple[float, float]:
        return _transform(p, min_x, min_y, scale, scale, cfg)

    # Quadro fantasma (modo comparação): tracejado cinza, alinhado pelo BB.
    if ghost is not None:
        for p1, p2 in segments(ghost).values():
            x1, y1 = t(p1)
            x2, y2 = t(p2)
            lines.append(
                f'  <line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
                f'stroke="#9aa3af" stroke-width="2.4" '
                f'stroke-dasharray="10 7" stroke-linecap="round" '
                f'data-layer="ghost" />'
            )

    # Linha imaginária paralela à direção/garfo passando pelo eixo dianteiro
    if layers.aux_line:
        axle_top, axle_bottom = axle_steering_line(geom)
        ax1, ay1 = t(axle_top)
        ax2, ay2 = t(axle_bottom)
        lines.append(
            f'  <line x1="{ax1:.2f}" y1="{ay1:.2f}" x2="{ax2:.2f}" y2="{ay2:.2f}" '
            f'stroke="{AXLE_LINE_COLOR}" stroke-width="{cfg.stroke_width * 0.75:.2f}" '
            f'stroke-dasharray="{AXLE_LINE_DASHARRAY}" stroke-linecap="round" '
            f'data-layer="aux_line" />'
        )

    # Tubos do quadro com perfil (contorno + miolo) em duas linhas
    if layers.frame:
        for name, (p1, p2) in segs.items():
            x1, y1 = t(p1)
            x2, y2 = t(p2)
            width_mm = TUBE_WIDTHS_MM.get(name, 14.0)
            outer = max(cfg.stroke_width, width_mm * scale)
            inner = max(0.6, (width_mm - 3.0) * scale)
            lines.append(
                f'  <line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
                f'stroke="{cfg.stroke_color}" stroke-width="{outer:.2f}" '
                f'stroke-linecap="round" data-layer="frame" />'
            )
            lines.append(
                f'  <line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
                f'stroke="#ffffff" stroke-width="{inner:.2f}" '
                f'stroke-linecap="round" data-layer="frame" />'
            )

    # Rodas
    if layers.wheels:
        for axle in (geom.rear_axle, geom.front_axle):
            cx, cy = t(axle)
            lines.append(
                f'  <circle cx="{cx:.2f}" cy="{cy:.2f}" '
                f'r="{params.wheel_radius_mm * scale:.2f}" '
                f'fill="none" stroke="{cfg.stroke_color}" '
                f'stroke-width="{cfg.stroke_width:.2f}" data-layer="wheels"/>'
            )

    # Detalhes de fábrica (selim, guidão, pedivela, dropouts)
    if details is not None:
        for ln in details.lines:
            x1, y1 = t(ln.a)
            x2, y2 = t(ln.b)
            lines.append(
                f'  <line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
                f'stroke="{DETAIL_COLOR}" stroke-width="{max(1.0, ln.width * scale):.2f}" '
                f'stroke-linecap="round" data-layer="details" />'
            )
        for ci in details.circles:
            cx, cy = t(ci.center)
            lines.append(
                f'  <circle cx="{cx:.2f}" cy="{cy:.2f}" '
                f'r="{ci.radius * scale:.2f}" '
                f'fill="{DETAIL_FILL if ci.fill else "none"}" '
                f'stroke="{DETAIL_COLOR}" '
                f'stroke-width="{max(1.0, ci.width * scale):.2f}" '
                f'data-layer="details" />'
            )
        for poly in details.polygons:
            pts_str = " ".join(
                f"{t(pt)[0]:.2f},{t(pt)[1]:.2f}" for pt in poly.points
            )
            lines.append(
                f'  <polygon points="{pts_str}" '
                f'fill="{DETAIL_FILL if poly.fill else "none"}" '
                f'stroke="{DETAIL_COLOR}" stroke-width="1.2" '
                f'data-layer="details" />'
            )

    # Manequim simplificado do ciclista
    if show_bikefit and fit is not None:
        paths = (
            (
                (fit.hip_x_mm, fit.hip_y_mm),
                (fit.knee_x_mm, fit.knee_y_mm),
                (fit.ankle_x_mm, fit.ankle_y_mm),
            ),
            (
                (fit.hip_x_mm, fit.hip_y_mm),
                (fit.shoulder_x_mm, fit.shoulder_y_mm),
                (fit.bar_x_mm, fit.bar_y_mm),
            ),
        )
        for body_path in paths:
            for (x1m, y1m), (x2m, y2m) in zip(body_path, body_path[1:]):
                x1, y1 = t(Point(x1m, y1m))
                x2, y2 = t(Point(x2m, y2m))
                lines.append(
                    f'  <line x1="{x1:.2f}" y1="{y1:.2f}" '
                    f'x2="{x2:.2f}" y2="{y2:.2f}" '
                    f'stroke="{FIT_BODY_COLOR}" '
                    f'stroke-width="{cfg.stroke_width * 0.8:.2f}" '
                    f'stroke-linecap="round" data-layer="bikefit" />'
                )

    # Marcadores de bike fit: referência do selim e centro do guidão
    if show_bikefit and fit is not None:
        sx, sy = t(Point(fit.saddle_x_mm, fit.saddle_y_mm))
        bx, by = t(Point(fit.bar_x_mm, fit.bar_y_mm))
        for cx, cy in ((sx, sy), (bx, by)):
            lines.append(
                f'  <circle cx="{cx:.2f}" cy="{cy:.2f}" r="6" '
                f'stroke="{FIT_MARKER_COLOR}" fill="{FIT_MARKER_COLOR}" '
                f'stroke-width="{cfg.stroke_width:.2f}" data-layer="bikefit"/>'
            )

    # Pontos principais
    if layers.frame:
        for point, radius in (
            (geom.bb, 4.0),
            (geom.rear_axle, 3.0),
            (geom.front_axle, 3.0),
        ):
            px, py = t(point)
            lines.append(
                f'  <circle cx="{px:.2f}" cy="{py:.2f}" r="{radius:g}" '
                f'fill="{cfg.stroke_color}" data-layer="frame"/>'
            )

    # Linha do solo, cotas lineares e angulares
    if show_ground:
        g1 = t(dims.ground[0])
        g2 = t(dims.ground[1])
        lines.append(
            f'  <line x1="{g1[0]:.2f}" y1="{g1[1]:.2f}" '
            f'x2="{g2[0]:.2f}" y2="{g2[1]:.2f}" '
            f'stroke="{GROUND_COLOR}" stroke-width="1.2" data-layer="ground" />'
        )

    if show_dims:
        arrow_len = 14.0
        arrow_half = 5.0
        for dim in dims.linear:
            a = Point(dim.dim_a.x, dim.dim_a.y)
            b = Point(dim.dim_b.x, dim.dim_b.y)
            dx = b.x - a.x
            dy = b.y - a.y
            length = math.hypot(dx, dy)
            if length < 1e-6:
                continue
            ux, uy = dx / length, dy / length
            nx, ny = -uy, ux
            ax, ay = t(a)
            bx, by = t(b)
            lines.append(
                f'  <line x1="{ax:.2f}" y1="{ay:.2f}" x2="{bx:.2f}" y2="{by:.2f}" '
                f'stroke="{DIM_COLOR}" stroke-width="1.1" data-layer="dimensions" />'
            )
            for tip, sign in ((a, 1.0), (b, -1.0)):
                base = Point(
                    tip.x + sign * ux * arrow_len,
                    tip.y + sign * uy * arrow_len,
                )
                p1 = Point(base.x + nx * arrow_half, base.y + ny * arrow_half)
                p2 = Point(base.x - nx * arrow_half, base.y - ny * arrow_half)
                pts = [t(tip), t(p1), t(p2)]
                pts_str = " ".join(f"{px:.2f},{py:.2f}" for px, py in pts)
                lines.append(
                    f'  <polygon points="{pts_str}" fill="{DIM_COLOR}" '
                    f'stroke="none" data-layer="dimensions" />'
                )
            mid = Point(
                a.x + dx * 0.5 + nx * 12.0,
                a.y + dy * 0.5 + ny * 12.0,
            )
            mx, my = t(mid)
            lines.append(
                f'  <text x="{mx:.2f}" y="{my:.2f}" text-anchor="middle" '
                f'font-family="DejaVu Sans, sans-serif" font-size="13" '
                f'fill="{DIM_TEXT_COLOR}" data-layer="dimensions">{dim.text}</text>'
            )

        for angle in dims.angles:
            pts = arc_points(
                angle.vertex,
                angle.start_deg,
                angle.end_deg,
                angle.radius,
            )
            d = " ".join(
                ("M" if i == 0 else "L") + f" {t(pt)[0]:.2f} {t(pt)[1]:.2f}"
                for i, pt in enumerate(pts)
            )
            lines.append(
                f'  <path d="{d}" fill="none" stroke="{DIM_COLOR}" '
                f'stroke-width="1.1" data-layer="dimensions" />'
            )
            mid_deg = math.radians((angle.start_deg + angle.end_deg) / 2.0)
            label_pt = Point(
                angle.vertex.x + (angle.radius + 26.0) * math.cos(mid_deg),
                angle.vertex.y + (angle.radius + 26.0) * math.sin(mid_deg),
            )
            lx, ly = t(label_pt)
            lines.append(
                f'  <text x="{lx:.2f}" y="{ly:.2f}" text-anchor="middle" '
                f'font-family="DejaVu Sans, sans-serif" font-size="13" '
                f'fill="{DIM_TEXT_COLOR}" data-layer="dimensions">{angle.text}</text>'
            )

    lines.append('</svg>')
    return "\n".join(lines) + "\n"


def export_frame_svg(
    geom: FrameGeometry,
    path: str,
    cfg: SvgConfig | None = None,
    fit: FitResult | None = None,
    ghost: FrameGeometry | None = None,
) -> None:
    """Gera um arquivo SVG com o desenho lateral do quadro."""
    content = render_frame_svg(geom, cfg, fit, ghost)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
