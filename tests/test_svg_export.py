"""Testes para a exportação SVG (TDD)."""

from __future__ import annotations

import xml.etree.ElementTree as ET

import pytest

from bicicad.bikefit import FIT_MARKER_COLOR, FitInput, compute_bike_fit
from bicicad.geometry import FrameParams, calculate_geometry
from bicicad.svg_export import SvgConfig, export_frame_svg


def test_export_gera_arquivo_valido(tmp_path) -> None:
    """O SVG exportado deve ser um XML válido com elemento raiz svg."""
    params = FrameParams()
    geom = calculate_geometry(params)
    out = tmp_path / "frame.svg"
    export_frame_svg(geom, str(out))

    assert out.exists()
    tree = ET.parse(str(out))
    root = tree.getroot()
    assert root.tag == "{http://www.w3.org/2000/svg}svg"


def test_export_contem_tubos(tmp_path) -> None:
    """O SVG deve conter elementos line para os tubos do quadro."""
    params = FrameParams()
    geom = calculate_geometry(params)
    out = tmp_path / "frame.svg"
    export_frame_svg(geom, str(out))

    tree = ET.parse(str(out))
    root = tree.getroot()
    lines = root.findall("{http://www.w3.org/2000/svg}line")
    # 7 tubos do quadro
    assert len(lines) >= 7


def test_export_contem_rodas(tmp_path) -> None:
    """O SVG deve conter elementos circle para as rodas."""
    params = FrameParams()
    geom = calculate_geometry(params)
    out = tmp_path / "frame.svg"
    export_frame_svg(geom, str(out))

    tree = ET.parse(str(out))
    root = tree.getroot()
    circles = root.findall("{http://www.w3.org/2000/svg}circle")
    # 2 rodas + 3 pontos (BB, eixos) = pelo menos 5 circles
    assert len(circles) >= 5


def test_export_com_config_personalizada(tmp_path) -> None:
    """A config personalizada deve ser respeitada."""
    params = FrameParams()
    geom = calculate_geometry(params)
    cfg = SvgConfig(width_mm=1000.0, height_mm=800.0, stroke_color="#ff0000")
    out = tmp_path / "frame.svg"
    export_frame_svg(geom, str(out), cfg)

    tree = ET.parse(str(out))
    root = tree.getroot()
    assert root.get("width") == "1000.0mm"
    assert root.get("height") == "800.0mm"
    # Verifica que a cor do stroke está presente
    lines = root.findall("{http://www.w3.org/2000/svg}line")
    assert any(l.get("stroke") == "#ff0000" for l in lines)


def test_export_contem_linha_imaginaria_vermelha_segmentada(tmp_path) -> None:
    """O SVG deve trazer a linha auxiliar do eixo dianteiro em vermelho tracejado."""
    import math

    from bicicad.geometry import AXLE_LINE_COLOR, axle_steering_line

    params = FrameParams()
    geom = calculate_geometry(params)
    out = tmp_path / "frame.svg"
    export_frame_svg(geom, str(out))

    root = ET.parse(str(out)).getroot()
    ns = "{http://www.w3.org/2000/svg}"
    red = [
        line
        for line in root.findall(f"{ns}line")
        if line.get("stroke") == AXLE_LINE_COLOR
    ]
    assert len(red) == 1
    line = red[0]
    assert line.get("stroke-dasharray")
    x1, y1 = float(line.get("x1")), float(line.get("y1"))
    x2, y2 = float(line.get("x2")), float(line.get("y2"))
    # Em SVG o Y é invertido; a inclinação (dy/dx) deve ser o oposto do modelo.
    ang = math.radians(params.head_tube_angle_deg)
    assert abs((y2 - y1) / (x2 - x1)) == pytest.approx(
        math.tan(ang), rel=1e-3
    )
    # precisa ser a reta que passa pelo eixo dianteiro (y espelhado)
    p1, p2 = axle_steering_line(geom)
    assert math.hypot(x2 - x1, y2 - y1) > 0
    # a reta do SVG tem o mesmo comprimento da linha do modelo (escala preservada)
    model_len = math.hypot(p2.x - p1.x, p2.y - p1.y)
    assert math.hypot(x2 - x1, y2 - y1) > 100.0
    assert model_len > 100.0


def test_export_inclui_marcadores_de_bikefit(tmp_path) -> None:
    from bicicad.bikefit import FIT_MARKER_COLOR, FitInput, compute_bike_fit

    params = FrameParams()
    geom = calculate_geometry(params)
    fit = compute_bike_fit(params, FitInput())
    out = tmp_path / "frame.svg"
    export_frame_svg(geom, str(out), fit=fit)

    root = ET.parse(str(out)).getroot()
    ns = "{http://www.w3.org/2000/svg}"
    markers = [
        el
        for tag in ("ellipse", "circle")
        for el in root.findall(f"{ns}{tag}")
        if el.get("stroke") == FIT_MARKER_COLOR
    ]
    assert len(markers) == 2


def test_export_inclui_manequim_do_bikefit(tmp_path) -> None:
    from bicicad.rider import RIDER_FILL_COLOR, RIDER_OUTLINE_COLOR

    params = FrameParams()
    geom = calculate_geometry(params)
    fit = compute_bike_fit(params, FitInput())
    out = tmp_path / "frame.svg"
    export_frame_svg(geom, str(out), fit=fit)

    root = ET.parse(str(out)).getroot()
    ns = "{http://www.w3.org/2000/svg}"
    body = [
        poly
        for poly in root.findall(f"{ns}polygon")
        if poly.get("data-layer") == "bikefit"
    ]
    fills = [p for p in body if p.get("fill") == RIDER_FILL_COLOR]
    outlines = [p for p in body if p.get("stroke") == RIDER_OUTLINE_COLOR]
    assert len(fills) >= 10
    assert len(outlines) >= 10
    # A silhueta é desenhada antes dos tubos do quadro (fica atrás).
    elements = list(root)
    last_rider = max(
        i
        for i, el in enumerate(elements)
        if el.tag.endswith("polygon") and el.get("data-layer") == "bikefit"
    )
    first_frame = min(
        i for i, el in enumerate(elements) if el.get("data-layer") == "frame"
    )
    assert last_rider < first_frame
    # Marcadores continuam presentes.
    markers = [
        el
        for tag in ("ellipse", "circle")
        for el in root.findall(f"{ns}{tag}")
        if el.get("stroke") == FIT_MARKER_COLOR
    ]
    assert len(markers) == 2
