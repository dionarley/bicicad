"""Ponto de entrada do bicicad (CLI e GUI)."""

from __future__ import annotations

import argparse
from pathlib import Path

from .geometry import FrameParams, calculate_geometry
from .svg_export import SvgConfig, export_frame_svg


def _cli() -> None:
    parser = argparse.ArgumentParser(description="bicicad - CAD para quadros de bicicleta")
    parser.add_argument("--gui", action="store_true", help="Abre a interface gráfica")
    parser.add_argument("--output", default="output/frame_side.svg", help="Caminho do SVG de saída")
    args = parser.parse_args()

    if args.gui:
        from .gui_app import main as gui_main

        gui_main()
        return

    params = FrameParams(
        seat_tube_angle_deg=73.0,
        head_tube_angle_deg=72.5,
        seat_tube_length_mm=520.0,
        head_tube_length_mm=120.0,
        chainstay_length_mm=410.0,
        fork_length_mm=390.0,
        fork_offset_mm=50.0,
        bb_drop_mm=70.0,
        wheel_radius_mm=336.0,
    )

    geom = calculate_geometry(params)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    export_frame_svg(geom, str(output_path))

    print(f"Geometria calculada e salva em: {output_path.resolve()}")
    print(f"  BB:               ({geom.bb.x:.1f}, {geom.bb.y:.1f})")
    print(f"  Seat tube top:    ({geom.seat_tube_top.x:.1f}, {geom.seat_tube_top.y:.1f})")
    print(f"  Head tube top:    ({geom.head_tube_top.x:.1f}, {geom.head_tube_top.y:.1f})")
    print(f"  Rear axle:        ({geom.rear_axle.x:.1f}, {geom.rear_axle.y:.1f})")
    print(f"  Front axle:       ({geom.front_axle.x:.1f}, {geom.front_axle.y:.1f})")


def main() -> None:
    _cli()
