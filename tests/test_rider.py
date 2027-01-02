"""Testes da silhueta 1:1 do ciclista e dos presets de bike fit."""

from __future__ import annotations

import math

import pytest

from bicicad.bikefit import (
    FIT_FIELDS,
    RIDER_PRESETS,
    FitInput,
    RiderPreset,
    apply_rider_preset,
    compute_bike_fit,
)
from bicicad.geometry import FrameParams, Point
from bicicad.rider import (
    RIDER_FILL_COLOR,
    RIDER_OUTLINE_COLOR,
    build_rider_silhouette,
)

REQUIRED_PARTS = {
    "torso",
    "head",
    "upper_arm",
    "forearm",
    "hand",
    "thigh",
    "calf",
    "foot",
}


def _point_segment_distance(p: Point, a: Point, b: Point) -> float:
    dx, dy = b.x - a.x, b.y - a.y
    length2 = dx * dx + dy * dy
    if length2 == 0:
        return math.hypot(p.x - a.x, p.y - a.y)
    t = max(0.0, min(1.0, ((p.x - a.x) * dx + (p.y - a.y) * dy) / length2))
    qx, qy = a.x + t * dx, a.y + t * dy
    return math.hypot(p.x - qx, p.y - qy)


def _inside_or_near(p: Point, poly: tuple[Point, ...], tol: float = 1.5) -> bool:
    inside = False
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        if _point_segment_distance(p, a, b) <= tol:
            return True
        if (a.y > p.y) != (b.y > p.y):
            x_cross = (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x
            if p.x < x_cross:
                inside = not inside
    return inside


def _part(sil, role: str) -> tuple[tuple[Point, ...], ...]:
    return tuple(part.points for part in sil.parts if part.role == role)


def test_silhueta_tem_partes_anatomicas_fechadas() -> None:
    fit = compute_bike_fit(FrameParams(), FitInput())
    sil = build_rider_silhouette(fit)
    roles = {part.role for part in sil.parts}
    assert REQUIRED_PARTS <= roles
    for part in sil.parts:
        assert len(part.points) >= 3, part.role
        assert all(math.isfinite(p.x) and math.isfinite(p.y) for p in part.points)
        assert part.closed is True


def test_silhueta_ancora_articulacoes_1_para_1_no_fit() -> None:
    fit = compute_bike_fit(FrameParams(), FitInput())
    sil = build_rider_silhouette(fit)
    anchors = (
        ("hip", Point(fit.hip_x_mm, fit.hip_y_mm), ("torso", "thigh")),
        ("knee", Point(fit.knee_x_mm, fit.knee_y_mm), ("thigh", "calf")),
        ("ankle", Point(fit.ankle_x_mm, fit.ankle_y_mm), ("calf", "foot")),
        ("shoulder", Point(fit.shoulder_x_mm, fit.shoulder_y_mm), ("torso", "upper_arm")),
        ("bar", Point(fit.bar_x_mm, fit.bar_y_mm), ("hand", "forearm")),
    )
    for name, point, roles in anchors:
        assert any(
            any(_inside_or_near(point, poly) for poly in _part(sil, role))
            for role in roles
        ), f"{name} fora da silhueta"


def test_silhueta_acompanha_mudanca_do_fit() -> None:
    base_fit = compute_bike_fit(FrameParams(), FitInput())
    high_fit = compute_bike_fit(FrameParams(), FitInput(inseam_mm=900.0))
    base = build_rider_silhouette(base_fit)
    high = build_rider_silhouette(high_fit)
    base_points = [p for part in base.parts for p in part.points]
    high_points = [p for part in high.parts for p in part.points]
    assert base_points != high_points
    assert high_fit.saddle_y_mm > base_fit.saddle_y_mm
    # O quadril desenhado acompanha o selim mais alto do fit.
    base_hip = _part(base, "torso")
    high_hip = _part(high, "torso")
    assert max(p.y for poly in high_hip for p in poly) > max(
        p.y for poly in base_hip for p in poly
    )


def test_silhueta_extrema_nao_gera_nan() -> None:
    for fit_input in (
        FitInput(rider_height_mm=1400.0, inseam_mm=650.0, arm_length_mm=900.0),
        FitInput(rider_height_mm=2100.0, inseam_mm=1000.0, arm_length_mm=300.0),
    ):
        fit = compute_bike_fit(FrameParams(), fit_input)
        sil = build_rider_silhouette(fit)
        for part in sil.parts:
            assert all(
                math.isfinite(p.x) and math.isfinite(p.y) for p in part.points
            )


def test_cores_da_silhueta_sao_proprias_e_distintas() -> None:
    from bicicad.bikefit import FIT_BODY_COLOR

    assert RIDER_FILL_COLOR != FIT_BODY_COLOR
    assert RIDER_OUTLINE_COLOR != FIT_BODY_COLOR
    assert RIDER_FILL_COLOR.startswith("#") and RIDER_OUTLINE_COLOR.startswith("#")


def test_presets_de_ciclista_sao_validos_e_distintos() -> None:
    assert len(RIDER_PRESETS) == 5
    assert len({p.key for p in RIDER_PRESETS}) == len(RIDER_PRESETS)
    assert all(isinstance(p, RiderPreset) and p.label for p in RIDER_PRESETS)
    specs = {f.attr: f for f in FIT_FIELDS}
    for preset in RIDER_PRESETS:
        for attr in ("rider_height_mm", "inseam_mm", "shoulder_width_mm", "foot_length_mm"):
            value = getattr(preset, attr)
            field = specs[attr]
            assert field.min <= value <= field.max, (preset.key, attr)
        fit = apply_rider_preset(FitInput(), preset)
        compute_bike_fit(FrameParams(), fit)


def test_preset_aplica_so_medidas_do_ciclista_e_preserva_componentes() -> None:
    preset = RIDER_PRESETS[1]
    base = FitInput(
        crank_length_mm=175.0,
        stem_length_mm=110.0,
        spacer_stack_mm=30.0,
        saddle_rail_offset_mm=10.0,
    )
    fit = apply_rider_preset(base, preset)
    assert fit.rider_height_mm == pytest.approx(preset.rider_height_mm)
    assert fit.inseam_mm == pytest.approx(preset.inseam_mm)
    assert fit.shoulder_width_mm == pytest.approx(preset.shoulder_width_mm)
    assert fit.foot_length_mm == pytest.approx(preset.foot_length_mm)
    assert fit.crank_length_mm == 175.0
    assert fit.stem_length_mm == 110.0
    assert fit.spacer_stack_mm == 30.0
    assert fit.saddle_rail_offset_mm == 10.0
    assert fit is not base
