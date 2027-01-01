"""Exportação PDF vetorial 1:1 a partir do desenho SVG (P2).

Gera um PDF 1.4 mínimo com MediaBox do tamanho físico em mm (1:1 para
impressão) desenhando as mesmas primitivas vetoriais do SVG: linhas, arcos,
círculos/polígonos (Bézier) e textos. Não depende de bibliotecas externas.
"""

from __future__ import annotations

import math
import xml.etree.ElementTree as ET

from .bikefit import FitResult
from .geometry import FrameGeometry
from .svg_export import SvgConfig, render_frame_svg

_MM_TO_PT = 72.0 / 25.4
_NS = "{http://www.w3.org/2000/svg}"
_KAPPA = 0.5522847498307936


def _rgb(hex_color: str) -> str:
    c = hex_color.lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    r, g, b = (int(c[i : i + 2], 16) / 255.0 for i in (0, 2, 4))
    return f"{r:.3f} {g:.3f} {b:.3f}"


def _escape_text(text: str) -> bytes:
    raw = text.encode("latin-1", errors="replace")
    out = bytearray()
    for byte in raw:
        if byte in (0x28, 0x29, 0x5C):  # ( ) \
            out.append(0x5C)
            out.append(byte)
        else:
            out.append(byte)
    return bytes(out)


def _circle_ops(cx: float, cy: float, r: float) -> str:
    k = _KAPPA * r
    return (
        f"{cx + r:.3f} {cy:.3f} m "
        f"{cx + r:.3f} {cy + k:.3f} {cx + k:.3f} {cy + r:.3f} {cx:.3f} {cy + r:.3f} c "
        f"{cx - k:.3f} {cy + r:.3f} {cx - r:.3f} {cy + k:.3f} {cx - r:.3f} {cy:.3f} c "
        f"{cx - r:.3f} {cy - k:.3f} {cx - k:.3f} {cy - r:.3f} {cx:.3f} {cy - r:.3f} c "
        f"{cx + k:.3f} {cy - r:.3f} {cx + r:.3f} {cy - k:.3f} {cx + r:.3f} {cy:.3f} c "
    )


def render_frame_pdf(
    geom: FrameGeometry,
    cfg: SvgConfig | None = None,
    fit: FitResult | None = None,
    ghost: FrameGeometry | None = None,
) -> bytes:
    if cfg is None:
        cfg = SvgConfig()
    svg = render_frame_svg(geom, cfg, fit=fit, ghost=ghost)
    root = ET.fromstring(svg)

    page_w = cfg.width_mm * _MM_TO_PT
    page_h = cfg.height_mm * _MM_TO_PT

    def x(v: float) -> float:
        return v * _MM_TO_PT

    def y(v: float) -> float:
        return page_h - v * _MM_TO_PT

    ops: list[str] = []

    for el in root:
        tag = el.tag.replace(_NS, "") if el.tag.startswith(_NS) else el.tag
        if tag == "line":
            x1 = x(float(el.get("x1", 0)))
            y1 = y(float(el.get("y1", 0)))
            x2 = x(float(el.get("x2", 0)))
            y2 = y(float(el.get("y2", 0)))
            stroke = el.get("stroke", "#000000")
            width = float(el.get("stroke-width", 1.0)) * _MM_TO_PT
            dash = el.get("stroke-dasharray")
            ops.append("q")
            ops.append(f"{_rgb(stroke)} RG")
            ops.append(f"{width:.3f} w 1 J")
            if dash:
                parts = [float(p) * _MM_TO_PT for p in dash.split()]
                ops.append("[" + " ".join(f"{p:.3f}" for p in parts) + "] 0 d")
            ops.append(f"{x1:.3f} {y1:.3f} m {x2:.3f} {y2:.3f} l S")
            ops.append("Q")
        elif tag == "circle":
            cx, cy = x(float(el.get("cx", 0))), y(float(el.get("cy", 0)))
            r = float(el.get("r", 0)) * _MM_TO_PT
            if r <= 0:
                continue
            fill = el.get("fill", "none")
            stroke = el.get("stroke", "none")
            width = float(el.get("stroke-width", 1.0)) * _MM_TO_PT
            ops.append("q")
            if fill != "none":
                ops.append(f"{_rgb(fill)} rg")
            if stroke != "none":
                ops.append(f"{_rgb(stroke)} RG")
                ops.append(f"{width:.3f} w")
            paint = "B" if (fill != "none" and stroke != "none") else (
                "f" if fill != "none" else "S"
            )
            ops.append(_circle_ops(cx, cy, r) + paint)
            ops.append("Q")
        elif tag == "polygon":
            raw = el.get("points", "").split()
            coords: list[tuple[float, float]] = []
            for pair in raw:
                px, py = pair.split(",")
                coords.append((x(float(px)), y(float(py))))
            if not coords:
                continue
            fill = el.get("fill", "none")
            stroke = el.get("stroke", "none")
            width = float(el.get("stroke-width", 1.0)) * _MM_TO_PT
            ops.append("q")
            if fill != "none":
                ops.append(f"{_rgb(fill)} rg")
            if stroke != "none":
                ops.append(f"{_rgb(stroke)} RG")
                ops.append(f"{width:.3f} w 1 J")
            path_ops = [f"{coords[0][0]:.3f} {coords[0][1]:.3f} m"]
            for px, py in coords[1:]:
                path_ops.append(f"{px:.3f} {py:.3f} l")
            path_ops.append("h")
            paint = "B" if (fill != "none" and stroke != "none") else (
                "f" if fill != "none" else "S"
            )
            ops.append(" ".join(path_ops) + " " + paint)
            ops.append("Q")
        elif tag == "path":
            tokens = el.get("d", "").replace(",", " ").split()
            stroke = el.get("stroke", "#000000")
            width = float(el.get("stroke-width", 1.0)) * _MM_TO_PT
            path_parts: list[str] = []
            i = 0
            while i < len(tokens):
                cmd = tokens[i]
                i += 1
                if cmd in ("M", "L") and i + 1 < len(tokens):
                    px, py = x(float(tokens[i])), y(float(tokens[i + 1]))
                    i += 2
                    path_parts.append(
                        f"{px:.3f} {py:.3f} " + ("m" if cmd == "M" else "l")
                    )
            if path_parts:
                ops.append("q")
                ops.append(f"{_rgb(stroke)} RG {width:.3f} w 1 J")
                ops.append(" ".join(path_parts) + " S")
                ops.append("Q")
        elif tag == "text":
            tx = x(float(el.get("x", 0)))
            ty = y(float(el.get("y", 0)))
            size = float(el.get("font-size", 12)) * _MM_TO_PT
            fill = el.get("fill", "#000000")
            text = (el.text or "").strip()
            if not text:
                continue
            if el.get("text-anchor") == "middle":
                tx -= 0.5 * size * 0.52 * len(text)
            ops.append("q")
            ops.append(f"{_rgb(fill)} rg")
            ops.append(
                f"BT /F1 {size:.3f} Tf {tx:.3f} {ty:.3f} Td "
            )
            pdf_string = _escape_text(text)
            # Concatena comandos como bytes para preservar latin-1 no texto.
            ops[-1] = ops[-1].encode("latin-1") + b"(" + pdf_string + b") Tj ET"
            ops.append("Q")

    content_parts: list[bytes] = []
    for op in ops:
        if isinstance(op, bytes):
            content_parts.append(op)
        else:
            content_parts.append(op.encode("latin-1"))
    content = b"\n".join(content_parts) + b"\n"

    objects: list[bytes] = []
    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objects.append(b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>")
    page_dict = (
        f"<< /Type /Page /Parent 2 0 R "
        f"/MediaBox [0 0 {page_w:.3f} {page_h:.3f}] "
        f"/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>"
    ).encode("ascii")
    objects.append(page_dict)
    objects.append(
        f"<< /Length {len(content)} >>\nstream\n".encode("ascii")
        + content
        + b"endstream"
    )
    objects.append(
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica "
        b"/Encoding /WinAnsiEncoding >>"
    )

    out = bytearray()
    out += b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"
    offsets: list[int] = [0]
    for idx, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{idx} 0 obj\n".encode("ascii")
        out += body
        out += b"\nendobj\n"
    xref_pos = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode("ascii")
    out += b"0000000000 65535 f \n"
    for off in offsets[1:]:
        out += f"{off:010d} 00000 n \n".encode("ascii")
    out += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_pos}\n%%EOF\n"
    ).encode("ascii")
    return bytes(out)


def export_frame_pdf(
    geom: FrameGeometry,
    path: str,
    cfg: SvgConfig | None = None,
    fit: FitResult | None = None,
    ghost: FrameGeometry | None = None,
) -> None:
    data = render_frame_pdf(geom, cfg, fit=fit, ghost=ghost)
    with open(path, "wb") as f:
        f.write(data)
