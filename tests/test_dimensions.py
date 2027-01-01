"""Testes das cotas gráficas do desenho 2D (fase P0)."""

from __future__ import annotations

import math
import xml.etree.ElementTree as ET

import pytest

from bicicad.dimensions import (
    DIM_COLOR,
    DIM_TEXT_COLOR,
    GROUND_COLOR,
    arc_points,
    build_dimensions,
)
from bicicad.geometry import FrameParams, calculate_geometry, geometry_metrics
from bicicad.svg_export import export_frame_svg


def test_cotas_principais_estao_presentes_e_coerentes() -> None:
    params = FrameParams()
    geom = calculate_geometry(params)
    m = geometry_metrics(geom)
    dims = build_dimensions(geom)
    by_key = {d.key: d for d in dims.linear}

    for key in (
        "stack",
        "reach",
        "ett",
        "wheelbase",
        "front_center",
        "chainstay",
        "bb_drop",
        "standover",
        "offset",
    ):
        assert key in by_key, key

    # Stack: vertical do nível do BB ao topo da direção, à direita do quadro.
    stack = by_key["stack"]
    assert stack.dim_a.x == pytest.approx(stack.dim_b.x)
    assert stack.dim_a.x > geom.head_tube_top.x
    assert abs(stack.dim_b.y - stack.dim_a.y) == pytest.approx(m.stack_mm)
    assert f"{m.stack_mm:.0f}" in stack.text

    # Reach: horizontal do eixo do BB ao topo da direção.
    reach = by_key["reach"]
    assert reach.dim_a.y == pytest.approx(reach.dim_b.y)
    assert reach.dim_b.x - reach.dim_a.x == pytest.approx(m.reach_mm)
    assert f"{m.reach_mm:.0f}" in reach.text

    # ETT: horizontal entre o eixo do selim e o topo da direção na altura do stack.
    ett = by_key["ett"]
    assert ett.dim_b.x - ett.dim_a.x == pytest.approx(m.ett_mm)
    assert f"{m.ett_mm:.0f}" in ett.text

    # Wheelbase e front center horizontais.
    wb = by_key["wheelbase"]
    assert wb.dim_b.x - wb.dim_a.x == pytest.approx(m.wheelbase_mm)
    assert f"{m.wheelbase_mm:.0f}" in wb.text
    fc = by_key["front_center"]
    assert fc.dim_b.x - fc.dim_a.x == pytest.approx(m.front_center_mm)
    assert f"{m.front_center_mm:.0f}" in fc.text

    # Chainstay: comprimento do segmento da cota = chainstay real.
    cs = by_key["chainstay"]
    cs_len = math.hypot(cs.dim_b.x - cs.dim_a.x, cs.dim_b.y - cs.dim_a.y)
    assert cs_len == pytest.approx(params.chainstay_length_mm, rel=1e-6)
    assert f"{params.chainstay_length_mm:.0f}" in cs.text

    # Queda do BB e standover.
    bb = by_key["bb_drop"]
    assert abs(bb.dim_b.y - bb.dim_a.y) == pytest.approx(abs(m.bb_drop_mm))
    assert f"{m.bb_drop_mm:.0f}" in bb.text
    st = by_key["standover"]
    assert abs(st.dim_b.y - st.dim_a.y) == pytest.approx(m.standover_mm)
    assert f"{m.standover_mm:.0f}" in st.text

    # Offset do garfo: entre o fim do eixo do garfo e o eixo dianteiro.
    off = by_key["offset"]
    off_len = math.hypot(off.dim_b.x - off.dim_a.x, off.dim_b.y - off.dim_a.y)
    assert off_len == pytest.approx(params.fork_offset_mm)


def test_cotas_de_angulo_e_linha_do_solo() -> None:
    params = FrameParams()
    geom = calculate_geometry(params)
    dims = build_dimensions(geom)
    angles = {a.key: a for a in dims.angles}
    assert "seat_angle" in angles and "head_angle" in angles
    assert f"{params.seat_tube_angle_deg:.1f}" in angles["seat_angle"].text
    assert f"{params.head_tube_angle_deg:.1f}" in angles["head_angle"].text
    assert angles["seat_angle"].vertex == geom.bb

    ground_y = params.bb_drop_mm - params.wheel_radius_mm
    g1, g2 = dims.ground
    assert g1.y == pytest.approx(ground_y)
    assert g2.y == pytest.approx(ground_y)
    assert g1.x < geom.rear_axle.x - params.wheel_radius_mm
    assert g2.x > geom.front_axle.x + params.wheel_radius_mm

    pts = arc_points(angles["seat_angle"].vertex, angles["seat_angle"].start_deg,
                     angles["seat_angle"].end_deg, angles["seat_angle"].radius)
    assert len(pts) >= 8
    for p in pts:
        r = math.hypot(p.x - angles["seat_angle"].vertex.x, p.y - angles["seat_angle"].vertex.y)
        assert r == pytest.approx(angles["seat_angle"].radius, rel=1e-6)


def test_svg_exporta_cotas_com_setas_textos_e_solo(tmp_path) -> None:
    geom = calculate_geometry(FrameParams())
    out = tmp_path / "frame.svg"
    export_frame_svg(geom, str(out))
    root = ET.parse(str(out)).getroot()
    ns = "{http://www.w3.org/2000/svg}"

    lines = root.findall(f"{ns}line")
    assert any(line.get("stroke") == GROUND_COLOR for line in lines)
    dim_lines = [line for line in lines if line.get("stroke") == DIM_COLOR]
    assert len(dim_lines) >= 9  # pelo menos uma linha por cota linear
    arrows = root.findall(f"{ns}polygon")
    assert len(arrows) >= 18  # duas setas por cota linear
    texts = root.findall(f"{ns}text")
    labels = {t.text for t in texts}
    for fragment in ("Stack", "Reach", "ETT", "Wheelbase", "Front center", "Chainstay"):
        assert any(fragment in (label or "") for label in labels), fragment
    assert all(t.get("fill") == DIM_TEXT_COLOR for t in texts)
    paths = root.findall(f"{ns}path")
    assert len(paths) >= 2  # arcos dos ângulos


def test_svg_pode_omitir_cotas_para_exportacao_limpa(tmp_path) -> None:
    from bicicad.svg_export import SvgConfig

    geom = calculate_geometry(FrameParams())
    out = tmp_path / "clean.svg"
    export_frame_svg(geom, str(out), SvgConfig(show_dimensions=False))
    root = ET.parse(str(out)).getroot()
    ns = "{http://www.w3.org/2000/svg}"
    assert not root.findall(f"{ns}text")
    lines = root.findall(f"{ns}line")
    assert not any(line.get("stroke") == GROUND_COLOR for line in lines)
