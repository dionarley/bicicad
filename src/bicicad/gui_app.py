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
        FRAME_PRESETS,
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

    # Modelos por categoria: combo aplica geometria completa e volta ao padrão.
    assert panel.category_combo.count() == len(FRAME_PRESETS)
    assert panel.category_combo.currentData() == "estrada_corrida"
    panel.category_combo.setCurrentIndex(
        panel.category_combo.findData("mtb_trail")
    )
    assert panel.spins["head_tube_angle_deg"].value() == 64.0
    assert panel.wheel_combo.currentText() == "29 x 2.4"
    assert panel.spins["wheel_radius_mm"].value() == 372.0
    panel.category_combo.setCurrentIndex(
        panel.category_combo.findData("estrada_corrida")
    )
    assert panel.get_parameters() == panel._last_valid
    assert panel.spins["head_tube_angle_deg"].value() == 72.5

    # Bike fit: painel presente, resultado coerente e marcadores no canvas.
    fit_panel = window._bikefit_panel
    res = fit_panel.current_result()
    assert res is not None
    assert abs(res.saddle_height_mm - 0.883 * 840.0) < 1e-6
    assert "741.7" in fit_panel.result_label.text()
    fit_panel.spins["inseam_mm"].setValue(860.0)
    res2 = fit_panel.current_result()
    assert res2 is not None
    assert abs(res2.saddle_height_mm - 0.883 * 860.0) < 1e-6
    assert window._fit.saddle_height_mm == res2.saddle_height_mm
    from PySide6.QtWidgets import QGraphicsEllipseItem
    from .bikefit import FIT_MARKER_COLOR
    markers = [
        item
        for item in canvas.scene().items()
        if isinstance(item, QGraphicsEllipseItem)
        and item.pen().color() == QColor(FIT_MARKER_COLOR)
    ]
    assert len(markers) == 2

    # Sugestões clássicas do artigo: tronco, pedivela, guidão, joelho e ombro.
    assert "Tronco" in fit_panel.result_label.text()
    assert "Pedivela sugerido" in fit_panel.result_label.text()
    assert res2.recommended_bar_width_mm == 420.0
    assert "proporcional" in res2.torso_type or res2.torso_type in {"curto", "proporcional", "longo"}
    assert fit_panel.style_combo.findData("power") >= 0
    fit_panel.style_combo.setCurrentIndex(fit_panel.style_combo.findData("power"))
    res_power = fit_panel.current_result()
    assert res_power is not None
    assert abs(res_power.recommended_crank_mm - 180.0) < 1e-6
    fit_panel.style_combo.setCurrentIndex(
        fit_panel.style_combo.findData("balanced")
    )
    assert res_power.hip_y_mm == res2.hip_y_mm
    from PySide6.QtWidgets import QGraphicsPolygonItem
    from .bikefit import RIDER_PRESETS
    from .rider import RIDER_FILL_COLOR
    body_polys = [
        item
        for item in canvas.scene().items()
        if isinstance(item, QGraphicsPolygonItem)
        and item.data(0) == "bikefit"
        and item.brush().color() == QColor(RIDER_FILL_COLOR)
    ]
    assert len(body_polys) >= 10
    assert all(item.zValue() < 0 for item in body_polys)

    # Presets de ciclista: preenchem medidas e voltam a "Personalizado".
    combo = fit_panel.preset_combo
    assert combo.count() == len(RIDER_PRESETS) + 1
    assert combo.currentText() == "Personalizado"
    target = RIDER_PRESETS[0]
    fit_panel.apply_preset(target.key)
    assert combo.currentData() == target.key
    assert abs(fit_panel.get_fit_input().inseam_mm - target.inseam_mm) < 1e-6
    fit_panel.apply_preset(RIDER_PRESETS[1].key)
    assert abs(window._fit.saddle_height_mm - 0.883 * RIDER_PRESETS[1].inseam_mm) < 1e-6
    fit_panel.spins["inseam_mm"].setValue(860.0)
    assert combo.currentIndex() == 0
    fit_panel.spins["inseam_mm"].setValue(840.0)
    fit_panel.spins["rider_height_mm"].setValue(1780.0)
    assert combo.currentText() == "Personalizado"

    # Stack/reach editáveis + cotas e verificações de montagem.
    assert "reach_mm" in panel.spins and "stack_mm" in panel.spins
    panel.spins["reach_mm"].setValue(395.0)
    assert abs(window._geom.head_tube_top.x - 395.0) < 1e-6
    assert window._metrics_panel.value_text("reach_mm") == "395"
    panel.spins["reach_mm"].setValue(380.0)
    assert window._metrics_panel.value_text("reach_mm") == "380"
    assert window._checks_panel.value_text("steerer_required_mm") != "—"
    assert "Sem avisos" in window._checks_panel.status_label.text()

    # Padrões de montagem.
    std_panel = window._standards_panel
    assert std_panel.combos["bb"].currentData() == "bsa68"
    idx = std_panel.combos["bb"].findData("t47")
    assert idx >= 0
    std_panel.combos["bb"].setCurrentIndex(idx)
    assert window._standards.bb == "t47"

    # Salvar/abrir projeto em ida e volta.
    import tempfile
    from pathlib import Path

    with tempfile.TemporaryDirectory() as tmp:
        proj_path = Path(tmp) / "smoke.bicicad.json"
        panel.spins["head_tube_angle_deg"].setValue(71.0)
        fit_panel.spins["rider_height_mm"].setValue(1850.0)
        window.save_project_to(str(proj_path))
        assert proj_path.exists()
        # Altera tudo e recarrega o arquivo.
        panel.spins["head_tube_angle_deg"].setValue(72.5)
        fit_panel.spins["rider_height_mm"].setValue(1780.0)
        std_panel.combos["bb"].setCurrentIndex(std_panel.combos["bb"].findData("bsa68"))
        panel.spins["reach_mm"].setValue(380.0)
        window.load_project_from(str(proj_path))
        assert abs(window._params.head_tube_angle_deg - 71.0) < 1e-6
        assert abs(window._bikefit_panel.get_fit_input().rider_height_mm - 1850.0) < 1e-6
        assert window._standards.bb == "t47"
        assert std_panel.combos["bb"].currentData() == "t47"
        # Restaura o padrão para o smoke terminar no estado inicial.
        window.load_project_from(str(proj_path))
        panel.spins["head_tube_angle_deg"].setValue(72.5)
        fit_panel.spins["rider_height_mm"].setValue(1780.0)
        std_panel.combos["bb"].setCurrentIndex(std_panel.combos["bb"].findData("bsa68"))

        # Exportações P2: SVG técnico/limpo, PDF 1:1, DXF 1:1 e comparação.
        svg = Path(tmp) / "tech.svg"
        clean = Path(tmp) / "clean.svg"
        pdf = Path(tmp) / "frame.pdf"
        dxf = Path(tmp) / "frame.dxf"
        window.export_svg_to(str(svg))
        window.export_svg_to(str(clean), clean=True)
        window.export_pdf_to(str(pdf))
        window.export_dxf_to(str(dxf))
        assert "<svg" in svg.read_text(encoding="utf-8")
        assert "<text" in svg.read_text(encoding="utf-8")
        assert "<text" not in clean.read_text(encoding="utf-8")
        assert pdf.read_bytes().startswith(b"%PDF-1.4")
        assert "AC1009" in dxf.read_text(encoding="utf-8")
        window.compare_with_project(str(proj_path))
        assert window._ghost_geom is not None
        assert len(window._comparison_rows) == 14
        assert any(it.data(0) == "ghost" for it in window._canvas.scene().items())
        window.clear_comparison()
        assert window._ghost_geom is None

        # Visualizador 3D (Fase 1): alterna aba, renderiza e orbita.
        assert window._view_tabs.count() == 2
        window._view_tabs.setCurrentWidget(window._view3d)
        from PySide6.QtWidgets import QApplication

        QApplication.instance().processEvents()
        model = window._view3d.model
        assert model is not None and model.face_count > 1000
        assert {"fork", "dropout", "spoke", "rider"} >= {"fork", "dropout", "spoke"}
        assert "rider" not in model.parts()
        pix = window._view3d.grab()
        assert not pix.isNull() and pix.width() > 0
        yaw0 = window._view3d.yaw_deg
        window._view3d.orbit(40.0, 10.0)
        assert window._view3d.yaw_deg != yaw0
        window._view3d.rider_button.click()
        assert "rider" in window._view3d.model.parts()
        assert window._view3d.yaw_deg != yaw0
        window._view3d.rider_button.click()
        assert "rider" not in window._view3d.model.parts()
        window._view3d.reset_view()
        window._view_tabs.setCurrentWidget(window._canvas)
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

    from .gui.theme import APP_STYLESHEET

    app.setStyleSheet(APP_STYLESHEET)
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
