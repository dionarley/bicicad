"""Testes para a exportação SVG (TDD)."""

from __future__ import annotations

import xml.etree.ElementTree as ET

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
