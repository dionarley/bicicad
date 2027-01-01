"""Exportação da geometria do quadro para SVG 2D."""

from __future__ import annotations

from dataclasses import dataclass

from .bikefit import FIT_BODY_COLOR, FIT_MARKER_COLOR, FitResult
from .geometry import (
    AXLE_LINE_COLOR,
    AXLE_LINE_DASHARRAY,
    FrameGeometry,
    Point,
    axle_steering_line,
    segments,
)


@dataclass
class SvgConfig:
    width_mm: float = 800.0
    height_mm: float = 600.0
    margin_mm: float = 40.0
    stroke_width: float = 2.0
    stroke_color: str = "#1a1a2e"
    fill_color: str = "none"


def _bounds(points: list[Point]) -> tuple[float, float, float, float]:
    """Retorna (min_x, min_y, max_x, max_y) dos pontos."""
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


def _point_str(p: Point, cfg: SvgConfig) -> str:
    return f"{p[0]:.2f},{p[1]:.2f}"


def export_frame_svg(
    geom: FrameGeometry,
    path: str,
    cfg: SvgConfig | None = None,
    fit: FitResult | None = None,
) -> None:
    """Gera um arquivo SVG com o desenho lateral do quadro."""

    if cfg is None:
        cfg = SvgConfig()

    segs = segments(geom)
    params = geom.params

    # Coleta todos os pontos para calcular bounds e escala
    all_points: list[Point] = []
    for p1, p2 in segs.values():
        all_points.extend([p1, p2])
    all_points.append(geom.rear_axle)
    all_points.append(geom.front_axle)
    all_points.append(geom.bb)
    axle_top, axle_bottom = axle_steering_line(geom)
    all_points.extend([axle_top, axle_bottom])
    if fit is not None:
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

    min_x, min_y, max_x, max_y = _bounds(all_points)

    # Adiciona espaço para as rodas (raio)
    min_x -= params.wheel_radius_mm
    max_x += params.wheel_radius_mm
    min_y -= params.wheel_radius_mm
    max_y += params.wheel_radius_mm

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
    lines.append(f'  <title>bicicad - frame side view</title>')
    lines.append(
        f'  <rect width="{cfg.width_mm}" height="{cfg.height_mm}" '
        f'fill="white" stroke="none"/>'
    )

    def t(p: Point) -> tuple[float, float]:
        return _transform(p, min_x, min_y, scale, scale, cfg)

    # Linha imaginária paralela à direção/garfo passando pelo eixo dianteiro
    ax1, ay1 = t(axle_top)
    ax2, ay2 = t(axle_bottom)
    lines.append(
        f'  <line x1="{ax1:.2f}" y1="{ay1:.2f}" x2="{ax2:.2f}" y2="{ay2:.2f}" '
        f'stroke="{AXLE_LINE_COLOR}" stroke-width="{cfg.stroke_width * 0.75:.2f}" '
        f'stroke-dasharray="{AXLE_LINE_DASHARRAY}" stroke-linecap="round" />'
    )

    # Tubos do quadro
    for name, (p1, p2) in segs.items():
        x1, y1 = t(p1)
        x2, y2 = t(p2)
        lines.append(
            f'  <line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
            f'stroke="{cfg.stroke_color}" stroke-width="{cfg.stroke_width}" '
            f'stroke-linecap="round" />'
        )

    # Rodas
    rx, ry = t(geom.rear_axle)
    lines.append(
        f'  <circle cx="{rx:.2f}" cy="{ry:.2f}" r="{params.wheel_radius_mm * scale:.2f}" '
        f'fill="none" stroke="{cfg.stroke_color}" stroke-width="{cfg.stroke_width}"/>'
    )
    fx, fy = t(geom.front_axle)
    lines.append(
        f'  <circle cx="{fx:.2f}" cy="{fy:.2f}" r="{params.wheel_radius_mm * scale:.2f}" '
        f'fill="none" stroke="{cfg.stroke_color}" stroke-width="{cfg.stroke_width}"/>'
    )

    # Manequim simplificado do ciclista (quadril–joelho–tornozelo e
    # quadril–ombro–guidão)
    if fit is not None:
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
                    f'stroke-linecap="round" />'
                )

    # Marcadores de bike fit: referência do selim e centro do guidão
    if fit is not None:
        sx, sy = t(Point(fit.saddle_x_mm, fit.saddle_y_mm))
        bx, by = t(Point(fit.bar_x_mm, fit.bar_y_mm))
        for cx, cy in ((sx, sy), (bx, by)):
            lines.append(
                f'  <circle cx="{cx:.2f}" cy="{cy:.2f}" r="6" '
                f'stroke="{FIT_MARKER_COLOR}" fill="{FIT_MARKER_COLOR}" '
                f'stroke-width="{cfg.stroke_width:.2f}"/>'
            )

    # Pontos principais
    bmx, bmy = t(geom.bb)
    lines.append(f'  <circle cx="{bmx:.2f}" cy="{bmy:.2f}" r="4" fill="{cfg.stroke_color}"/>')
    lines.append(f'  <circle cx="{rx:.2f}" cy="{ry:.2f}" r="3" fill="{cfg.stroke_color}"/>')
    lines.append(f'  <circle cx="{fx:.2f}" cy="{fy:.2f}" r="3" fill="{cfg.stroke_color}"/>')

    lines.append('</svg>')

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
