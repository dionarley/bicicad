"""Comparação entre dois quadros pelo mesmo alinhamento do BB (P2)."""

from __future__ import annotations

from dataclasses import dataclass

from .geometry import FrameParams, GeometryMetrics, calculate_geometry, geometry_metrics


@dataclass(frozen=True)
class DiffRow:
    key: str
    label: str
    base: float
    other: float
    delta: float
    unit: str


_METRIC_ROWS: tuple[tuple[str, str, str], ...] = (
    ("stack_mm", "Stack", "mm"),
    ("reach_mm", "Reach", "mm"),
    ("ett_mm", "Top tube efetivo (ETT)", "mm"),
    ("seat_tube_angle_virtual_deg", "Ângulo do selim virtual", "°"),
    ("top_tube_length_mm", "Tubo superior (real)", "mm"),
    ("top_tube_angle_deg", "Ângulo do tubo superior", "°"),
    ("wheelbase_mm", "Wheelbase", "mm"),
    ("front_center_mm", "Front center", "mm"),
    ("rear_center_mm", "Rear center (chainstay)", "mm"),
    ("bb_height_mm", "Altura do BB", "mm"),
    ("bb_drop_mm", "Queda do BB", "mm"),
    ("trail_mm", "Trail", "mm"),
    ("fork_effective_length_mm", "Garfo A-C efetivo", "mm"),
    ("standover_mm", "Standover", "mm"),
)


def compare_metrics(base: GeometryMetrics, other: GeometryMetrics) -> list[DiffRow]:
    rows: list[DiffRow] = []
    for key, label, unit in _METRIC_ROWS:
        a = getattr(base, key)
        b = getattr(other, key)
        rows.append(DiffRow(key, label, a, b, b - a, unit))
    return rows


def compare_frames(
    base_params: FrameParams, other_params: FrameParams
) -> list[DiffRow]:
    base = geometry_metrics(calculate_geometry(base_params))
    other = geometry_metrics(calculate_geometry(other_params))
    return compare_metrics(base, other)
