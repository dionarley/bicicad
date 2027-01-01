"""Launcher da interface gráfica do bicicad."""

from __future__ import annotations

import argparse
import os
import sys


def _run_smoke_checks(window) -> None:
    """Exercita as faixas e a rejeição de geometria inválida sem display."""
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QColor
    from PySide6.QtWidgets import QGraphicsLineItem

    from .geometry import (
        AXLE_LINE_COLOR,
        PARAM_FIELDS,
        WHEEL_PRESETS,
        validate_params,
    )

    panel = window._params_panel

    for field in PARAM_FIELDS:
        spin = panel.spins[field.attr]
        assert spin.minimum() == field.min, f"min de {field.attr}"
        assert spin.maximum() == field.max, f"max de {field.attr}"
        assert spin.value() == field.default, f"default de {field.attr}"

    assert panel.wheel_combo.count() == len(WHEEL_PRESETS)
    assert panel.wheel_combo.currentText() == "700C x 25"
    assert panel.spins["wheel_radius_mm"].value() == 336.0

    # Preset de roda válido atualiza o raio.
    panel.wheel_combo.setCurrentIndex(panel.wheel_combo.findText("29 x 2.25"))
    assert panel.spins["wheel_radius_mm"].value() == 368.0
    validate_params(panel.get_parameters())
    panel.wheel_combo.setCurrentIndex(panel.wheel_combo.findText("700C x 25"))
    assert panel.spins["wheel_radius_mm"].value() == 336.0

    # Combinação irreal (trail ~29 mm): wheel deve ser revertido.
    panel.spins["head_tube_angle_deg"].setValue(75.0)
    panel.spins["wheel_radius_mm"].setValue(300.0)
    assert panel.spins["wheel_radius_mm"].value() == 336.0
    panel.spins["fork_offset_mm"].setValue(65.0)
    assert panel.spins["fork_offset_mm"].value() == 50.0
    assert "trail" in panel.error_label.text()
    validate_params(panel.get_parameters())

    panel.spins["head_tube_angle_deg"].setValue(72.5)
    assert panel.error_label.text() == ""
    assert panel.get_parameters().wheel_radius_mm == 336.0

    # O canvas precisa enquadrar o quadro inteiro incluindo as rodas.
    canvas = window._canvas
    rect = canvas.sceneRect()
    radius = panel.spins["wheel_radius_mm"].value()
    geom = window._geom
    for axle in (geom.rear_axle, geom.front_axle):
        assert rect.left() <= axle.x - radius
        assert rect.right() >= axle.x + radius
        assert rect.top() <= -(axle.y + radius)
        assert rect.bottom() >= -(axle.y - radius)

    # Linha imaginária vermelha tracejada, paralela ao garfo, pelo eixo dianteiro.
    aux = [
        item
        for item in canvas.scene().items()
        if isinstance(item, QGraphicsLineItem)
        and item.pen().color() == QColor(AXLE_LINE_COLOR)
        and item.pen().style() == Qt.PenStyle.DashLine
    ]
    assert len(aux) == 1
    print("GUI_VALIDATION_OK")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="bicicad-gui")
    parser.add_argument(
        "--smoke-test",
        action="store_true",
        help="Cria a janela em modo offscreen, imprime SMOKE_OK e sai",
    )
    args = parser.parse_args(argv)

    if args.smoke_test:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

    from PySide6.QtWidgets import QApplication

    from .gui.main_window import MainWindow

    app = QApplication([])
    app.setApplicationName("bicicad")
    app.setOrganizationName("bicicad")

    window = MainWindow()

    if args.smoke_test:
        app.processEvents()
        _run_smoke_checks(window)
        print("SMOKE_OK")
        return

    window.show()
    app.exec()


if __name__ == "__main__":
    main(sys.argv[1:])
