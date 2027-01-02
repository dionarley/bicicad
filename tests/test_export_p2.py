"""Testes P2: PDF 1:1, DXF 1:1, exportação limpa e comparação."""

from __future__ import annotations

import math
import re

from bicicad.bikefit import FitInput, compute_bike_fit
from bicicad.comparison import compare_frames
from bicicad.dxf_export import export_frame_dxf, render_frame_dxf  # noqa: F401
from bicicad.geometry import FrameParams, calculate_geometry
from bicicad.layers import Layers
from bicicad.pdf_export import export_frame_pdf, render_frame_pdf
from bicicad.svg_export import SvgConfig, export_frame_svg


def test_pdf_1_1_tem_mediabox_em_mm_e_vetores(tmp_path) -> None:
    geom = calculate_geometry(FrameParams())
    fit = compute_bike_fit(geom.params, FitInput())
    out = tmp_path / "frame.pdf"
    export_frame_pdf(geom, str(out), fit=fit)
    data = out.read_bytes()
    assert data.startswith(b"%PDF-1.4")
    assert b"%%EOF" in data[-16:]
    match = re.search(rb"/MediaBox \[0 0 ([0-9.]+) ([0-9.]+)\]", data)
    assert match
    # 800 mm x 600 mm em pontos (72/25.4)
    assert abs(float(match.group(1)) - 800 * 72 / 25.4) < 0.1
    assert abs(float(match.group(2)) - 600 * 72 / 25.4) < 0.1
    stream = data.split(b"stream\n", 1)[1].split(b"endstream", 1)[0]
    assert stream.count(b" l ") > 20
    assert b"BT /F1" in stream
    # Texto latino-1 preserva acentos no PDF.
    assert b"Dire" in stream


def test_pdf_limpo_nao_desenha_cotas(tmp_path) -> None:
    geom = calculate_geometry(FrameParams())
    cfg = SvgConfig(
        show_dimensions=False,
        layers=Layers(dimensions=False, bikefit=False, details=False),
    )
    data = render_frame_pdf(geom, cfg)
    stream = data.split(b"stream\n", 1)[1].split(b"endstream", 1)[0]
    assert b"BT /F1" not in stream


def test_dxf_1_1_em_mm_com_camadas_e_circulos(tmp_path) -> None:
    geom = calculate_geometry(FrameParams())
    out = tmp_path / "frame.dxf"
    export_frame_dxf(geom, str(out))
    text = out.read_text(encoding="utf-8")
    assert "AC1009" in text
    assert "$INSUNITS\n70\n4" in text
    assert "ENTITIES" in text
    assert "LINE" in text and "CIRCLE" in text and "TEXT" in text
    assert "FRAME\n" in text and "WHEELS\n" in text and "DIMENSIONS\n" in text
    assert text.rstrip().endswith("EOF")

    # Comprimento do chainstay confere em 1:1 (mm reais).
    lines = text.splitlines()
    chainstay_lengths = []
    i = 0
    while i < len(lines):
        if lines[i] == "LINE":
            # lê pares seguintes até próximo 0
            j = i + 1
            vals = {}
            while j + 1 < len(lines) and lines[j] != "0":
                vals[lines[j]] = lines[j + 1]
                j += 2
            if vals.get("8") == "FRAME":
                x1, y1 = float(vals["10"]), float(vals["20"])
                x2, y2 = float(vals["11"]), float(vals["21"])
                if abs(x1) < 1e-6 and abs(y1) < 1e-6:
                    chainstay_lengths.append(math.hypot(x2 - x1, y2 - y1))
            i = j
        else:
            i += 1
    assert any(
        abs(length - FrameParams().chainstay_length_mm) < 1e-3
        for length in chainstay_lengths
    )

    # Rodas com raio real em mm.
    assert f"{FrameParams().wheel_radius_mm:.4f}" in text


def test_dxf_respeita_camadas_e_ghost() -> None:
    base = FrameParams()
    other = FrameParams(reach_mm=395.0)
    geom = calculate_geometry(base)
    ghost = calculate_geometry(other)
    text = render_frame_dxf(
        geom,
        layers=Layers(wheels=False, dimensions=False, details=False, aux_line=False),
        ghost=ghost,
    )
    assert "GHOST" in text
    assert "WHEELS" not in text
    assert "DIMENSIONS" not in text
    assert "CIRCLE" not in text  # sem rodas, detalhes fica só linha


def test_exportacao_limpa_remove_cotas_e_linha_do_solo(tmp_path) -> None:
    geom = calculate_geometry(FrameParams())
    out = tmp_path / "clean.svg"
    clean = SvgConfig(
        show_dimensions=False,
        layers=Layers(
            dimensions=False,
            ground=False,
            bikefit=False,
            aux_line=False,
            details=False,
        ),
    )
    export_frame_svg(geom, str(out), clean)
    content = out.read_text(encoding="utf-8")
    assert "<text" not in content
    assert 'data-layer="dimensions"' not in content
    assert 'data-layer="ground"' not in content
    assert 'data-layer="aux_line"' not in content
    assert 'data-layer="frame"' in content


def test_dxf_exporta_silhueta_do_ciclista_em_polilinhas_fechadas() -> None:
    geom = calculate_geometry(FrameParams())
    fit = compute_bike_fit(FrameParams(), FitInput())
    text = render_frame_dxf(geom, fit=fit)
    assert text.count("POLYLINE\n8\nBIKE_FIT") >= 10
    assert text.count("SEQEND\n8\nBIKE_FIT") >= 10
    # Polilinha fechada (flag 70 = 1).
    assert "POLYLINE\n8\nBIKE_FIT\n66\n1\n70\n1" in text


def test_pdf_da_silhueta_emite_poligonos_preenchidos() -> None:
    geom = calculate_geometry(FrameParams())
    fit = compute_bike_fit(FrameParams(), FitInput())
    data = render_frame_pdf(geom, fit=fit)
    stream = data.split(b"stream\n", 1)[1].split(b"endstream", 1)[0]
    # Preenchimento da cor da silhueta (#cfe3df).
    assert b"0.812 0.890 0.875 rg" in stream


def test_comparacao_calcula_diferencas_entre_quadros() -> None:
    base = FrameParams()
    other = FrameParams(reach_mm=395.0, stack_mm=555.0)
    rows = {r.key: r for r in compare_frames(base, other)}
    assert rows["reach_mm"].base == 380.0
    assert rows["reach_mm"].other == 395.0
    assert rows["reach_mm"].delta == 15.0
    assert rows["stack_mm"].delta == 555.0 - rows["stack_mm"].base
    assert rows["reach_mm"].unit == "mm"
    assert "wheelbase_mm" in rows


def test_svg_com_ghost_desenha_quadro_fantasma(tmp_path) -> None:
    geom = calculate_geometry(FrameParams())
    ghost = calculate_geometry(FrameParams(reach_mm=395.0))
    out = tmp_path / "ghost.svg"
    export_frame_svg(geom, str(out), ghost=ghost)
    content = out.read_text(encoding="utf-8")
    assert 'data-layer="ghost"' in content
    assert content.count('data-layer="ghost"') == 8
