"""Detalhes de fábrica simplificados do desenho 2D (P1).

Silhuetas parametrizadas a partir dos mesmos nós da geometria e, quando há
bike fit, dos pontos de selim/guidão do ciclista. O objetivo é leitura visual
(selim, mesa/guidão, pedivela, coroa e dropouts), não fabricação.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .bikefit import FitResult
from .geometry import FrameGeometry, Point


@dataclass(frozen=True)
class DetailLine:
    role: str
    a: Point
    b: Point
    width: float


@dataclass(frozen=True)
class DetailCircle:
    role: str
    center: Point
    radius: float
    width: float
    fill: bool = False


@dataclass(frozen=True)
class DetailPolygon:
    role: str
    points: tuple[Point, ...]
    fill: bool = True


@dataclass(frozen=True)
class Details:
    lines: tuple[DetailLine, ...]
    circles: tuple[DetailCircle, ...]
    polygons: tuple[DetailPolygon, ...]


def _rect_around(p: Point, half_w: float, half_h: float) -> tuple[Point, ...]:
    return (
        Point(p.x - half_w, p.y - half_h),
        Point(p.x + half_w, p.y - half_h),
        Point(p.x + half_w, p.y + half_h),
        Point(p.x - half_w, p.y + half_h),
    )


def build_details(geom: FrameGeometry, fit: FitResult | None = None) -> Details:
    p = geom.params
    ang_s = math.radians(p.seat_tube_angle_deg)
    axis = Point(-math.cos(ang_s), math.sin(ang_s))

    # --- Canote e selim ---
    saddle = (
        Point(fit.saddle_x_mm, fit.saddle_y_mm)
        if fit is not None
        else Point(
            geom.seat_tube_top.x + axis.x * 140.0,
            geom.seat_tube_top.y + axis.y * 140.0,
        )
    )
    seatpost_top = Point(saddle.x - axis.x * 12.0, saddle.y - axis.y * 12.0)
    seatpost = DetailLine("seatpost", geom.seat_tube_top, seatpost_top, 13.0)
    sx, sy = saddle.x, saddle.y
    saddle_poly = DetailPolygon(
        "saddle",
        (
            Point(sx - 115.0, sy + 2.0),
            Point(sx - 105.0, sy + 14.0),
            Point(sx - 15.0, sy + 12.0),
            Point(sx + 55.0, sy + 6.0),
            Point(sx + 72.0, sy + 2.0),
            Point(sx + 65.0, sy - 5.0),
            Point(sx - 25.0, sy - 9.0),
            Point(sx - 105.0, sy - 8.0),
        ),
    )

    # --- Mesa e guidão ---
    if fit is not None:
        bar = Point(fit.bar_x_mm, fit.bar_y_mm)
    else:
        bar = Point(geom.head_tube_top.x + 85.0, geom.head_tube_top.y + 32.0)
    clamp_top = Point(geom.head_tube_top.x, geom.head_tube_top.y + 28.0)
    stem = DetailLine("stem", geom.head_tube_top, clamp_top, 14.0)
    stem_forward = DetailLine("stem_forward", clamp_top, bar, 14.0)
    bar_circle = DetailCircle("handlebar", bar, 24.0, 9.0)
    bar_drop = DetailLine(
        "handlebar_drop",
        Point(bar.x + 18.0, bar.y - 6.0),
        Point(bar.x + 4.0, bar.y - 55.0),
        7.0,
    )

    # --- Pedivela, coroa e pedal ---
    crank_len = (
        fit.input.crank_length_mm
        if fit is not None and fit.input is not None
        else 172.5
    )
    chainring = DetailCircle("chainring", geom.bb, 100.0, 3.0)
    pedal_pos = Point(geom.bb.x + crank_len, geom.bb.y)
    crank = DetailLine("crank", geom.bb, pedal_pos, 9.0)
    pedal = DetailPolygon("pedal", _rect_around(pedal_pos, 34.0, 6.0))

    # --- Dropouts e coroa do garfo ---
    rear_dropout = DetailCircle("rear_dropout", geom.rear_axle, 17.0, 4.0)
    front_dropout = DetailCircle("front_dropout", geom.front_axle, 15.0, 4.0)
    crown = DetailCircle("fork_crown", geom.fork_crown, 12.0, 3.0)

    return Details(
        lines=(seatpost, stem, stem_forward, bar_drop, crank),
        circles=(chainring, bar_circle, rear_dropout, front_dropout, crown),
        polygons=(saddle_poly, pedal),
    )
