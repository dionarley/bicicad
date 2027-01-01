"""Testes P1: camadas, perfis de tubo, detalhes e destaque (parte pura/SVG)."""

from __future__ import annotations

import xml.etree.ElementTree as ET

from bicicad.bikefit import FitInput, compute_bike_fit
from bicicad.details import build_details
from bicicad.geometry import FrameParams, calculate_geometry
from bicicad.layers import TUBE_WIDTHS_MM, Layers
from bicicad.svg_export import SvgConfig, export_frame_svg


def test_perfis_de_tubo_tem_espessura_por_tubo() -> None:
    for name in (
        "seat_tube",
        "top_tube",
        "head_tube",
        "down_tube",
        "chainstay",
        "seat_stay",
        "fork",
    ):
        assert TUBE_WIDTHS_MM[name] >= 8.0
    assert TUBE_WIDTHS_MM["down_tube"] > TUBE_WIDTHS_MM["seat_stay"]


def test_svg_marca_camadas_e_respeita_desligadas(tmp_path) -> None:
    geom = calculate_geometry(FrameParams())
    fit = compute_bike_fit(geom.params, FitInput())
    out = tmp_path / "layers.svg"
    export_frame_svg(geom, str(out), fit=fit)
    root = ET.parse(str(out)).getroot()
    layers_seen = {el.get("data-layer") for el in root.iter() if el.get("data-layer")}
    for layer in ("frame", "wheels", "bikefit", "dimensions", "aux_line", "ground", "details"):
        assert layer in layers_seen

    out2 = tmp_path / "off.svg"
    cfg = SvgConfig(
        layers=Layers(wheels=False, aux_line=False, bikefit=False, details=False),
    )
    export_frame_svg(geom, str(out2), cfg=cfg, fit=fit)
    root2 = ET.parse(str(out2)).getroot()
    seen2 = {el.get("data-layer") for el in root2.iter() if el.get("data-layer")}
    assert "wheels" not in seen2
    assert "aux_line" not in seen2
    assert "bikefit" not in seen2
    assert "details" not in seen2
    assert "frame" in seen2


def test_svg_desenha_tubos_com_duas_linhas_e_detalhes(tmp_path) -> None:
    geom = calculate_geometry(FrameParams())
    fit = compute_bike_fit(geom.params, FitInput())
    out = tmp_path / "profiles.svg"
    export_frame_svg(geom, str(out), fit=fit)
    root = ET.parse(str(out)).getroot()
    ns = "{http://www.w3.org/2000/svg}"
    frame_lines = [
        el
        for el in root.findall(f"{ns}line")
        if el.get("data-layer") == "frame"
    ]
    # 8 segmentos x 2 linhas (contorno + miolo)
    assert len(frame_lines) >= 16
    widths = {float(el.get("stroke-width", "0")) for el in frame_lines}
    assert max(widths) > 5.0
    details = [el for el in root.iter() if el.get("data-layer") == "details"]
    tags = {el.tag for el in details}
    assert f"{ns}line" in tags
    assert f"{ns}polygon" in tags
    assert f"{ns}circle" in tags


def test_detalhes_incluem_selim_guidao_pedivela_e_dropouts() -> None:
    geom = calculate_geometry(FrameParams())
    details = build_details(geom)
    roles = {shape.role for shape in details.lines} | {
        shape.role for shape in details.circles
    } | {shape.role for shape in details.polygons}
    for role in ("seatpost", "stem", "chainring", "crank", "rear_dropout", "front_dropout"):
        assert role in roles
    assert any(shape.role == "saddle" for shape in details.polygons)
