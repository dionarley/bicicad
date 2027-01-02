"""Testes da GUI: faixas dos spinboxes e bloqueio de combinações irreais."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

try:
    from PySide6.QtWidgets import QApplication
except Exception as exc:  # pragma: no cover - ambiente sem Qt/libs gráficas
    pytest.skip(f"PySide6/Qt indisponível: {exc}", allow_module_level=True)

from bicicad.geometry import (  # noqa: E402
    PARAM_FIELDS,
    FrameParams,
    validate_params,
)
from bicicad.gui.canvas import FrameCanvas  # noqa: E402
from bicicad.gui.parameters import ParametersPanel  # noqa: E402
from bicicad.geometry import calculate_geometry  # noqa: E402
from bicicad.geometry import WHEEL_PRESETS  # noqa: E402


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def test_spinboxes_usam_faixas_realistas_da_geometria(app) -> None:
    panel = ParametersPanel()
    for field in PARAM_FIELDS:
        spin = panel.spins[field.attr]
        assert spin.minimum() == pytest.approx(field.min)
        assert spin.maximum() == pytest.approx(field.max)
        assert spin.value() == pytest.approx(field.default)


def test_combinacao_irreal_e_rejeitada_e_revertida(app) -> None:
    panel = ParametersPanel()
    emitted: list[FrameParams] = []
    panel.parameters_changed.connect(emitted.append)

    panel.spins["head_tube_angle_deg"].setValue(75.0)  # ainda válido
    panel.spins["wheel_radius_mm"].setValue(300.0)  # inválido com defaults
    panel.spins["fork_offset_mm"].setValue(65.0)  # inválido com defaults

    # Valores rejeitados voltam ao último válido; o ângulo válido permanece.
    assert panel.spins["wheel_radius_mm"].value() == pytest.approx(336.0)
    assert panel.spins["fork_offset_mm"].value() == pytest.approx(50.0)
    params = panel.get_parameters()
    assert params == FrameParams(head_tube_angle_deg=75.0)
    validate_params(params)  # não pode gerar geometria inválida
    assert panel.error_label.text() != ""
    assert "trail" in panel.error_label.text()
    assert emitted == [FrameParams(head_tube_angle_deg=75.0)]

    # Voltar a um valor válido limpa o aviso.
    panel.spins["head_tube_angle_deg"].setValue(72.5)
    assert panel.error_label.text() == ""
    assert panel.get_parameters() == FrameParams()
    assert len(emitted) == 2


def test_preset_de_roda_atualiza_o_raio(app) -> None:
    panel = ParametersPanel()
    assert panel.wheel_combo.currentText() == "700C x 25"
    index = panel.wheel_combo.findText("29 x 2.25")
    assert index >= 0
    panel.wheel_combo.setCurrentIndex(index)
    assert panel.spins["wheel_radius_mm"].value() == pytest.approx(368.0)
    assert panel.get_parameters().wheel_radius_mm == pytest.approx(368.0)
    # O combo continua sincronizado quando o raio muda manualmente.
    panel.spins["wheel_radius_mm"].setValue(336.0)
    assert panel.wheel_combo.currentText() == "700C x 25"


def test_preset_de_roda_invalido_e_revertido(app) -> None:
    panel = ParametersPanel()
    index = panel.wheel_combo.findText("20 x 1.75")
    assert index >= 0
    panel.wheel_combo.setCurrentIndex(index)
    # 20" com queda de BB padrão (70 mm) deixaria o BB baixo demais (177,5 mm).
    assert panel.spins["wheel_radius_mm"].value() == pytest.approx(336.0)
    assert panel.wheel_combo.currentText() == "700C x 25"
    assert "bb_height" in panel.error_label.text()


def test_todos_presets_de_roda_estao_no_combo(app) -> None:
    panel = ParametersPanel()
    assert [
        panel.wheel_combo.itemText(i) for i in range(panel.wheel_combo.count())
    ] == [p.label for p in WHEEL_PRESETS]


def test_canvas_enquadra_quadro_e_rodas_sem_corte(app) -> None:
    canvas = FrameCanvas()
    canvas.resize(900, 700)
    params = FrameParams()
    geom = calculate_geometry(params)
    canvas.set_geometry(geom)
    canvas.show()
    app.processEvents()

    rect = canvas.sceneRect()
    radius = params.wheel_radius_mm
    for axle in (geom.rear_axle, geom.front_axle):
        assert rect.left() <= axle.x - radius
        assert rect.right() >= axle.x + radius
        assert rect.top() <= -(axle.y + radius)
        assert rect.bottom() >= -(axle.y - radius)

    visible = canvas.mapToScene(canvas.viewport().rect()).boundingRect()
    assert visible.contains(rect)

    # Após redimensionar, a cena deve continuar inteira dentro do viewport.
    canvas.resize(420, 320)
    app.processEvents()
    visible = canvas.mapToScene(canvas.viewport().rect()).boundingRect()
    assert visible.contains(rect)


def test_canvas_desenha_linha_imaginaria_vermelha_segmentada(app) -> None:
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QColor
    from PySide6.QtWidgets import QGraphicsLineItem

    from bicicad.geometry import AXLE_LINE_COLOR, axle_steering_line

    canvas = FrameCanvas()
    canvas.resize(900, 700)
    geom = calculate_geometry(FrameParams())
    canvas.set_geometry(geom)

    red_dashed = [
        item
        for item in canvas.scene().items()
        if isinstance(item, QGraphicsLineItem)
        and item.pen().color() == QColor(AXLE_LINE_COLOR)
        and item.pen().style() == Qt.PenStyle.DashLine
    ]
    assert len(red_dashed) == 1
    line = red_dashed[0].line()
    drawn = {(line.x1(), line.y1()), (line.x2(), line.y2())}
    p1, p2 = axle_steering_line(geom)
    expected = {(p1.x, -p1.y), (p2.x, -p2.y)}
    for (x, y), (ex, ey) in zip(sorted(drawn), sorted(expected)):
        assert x == pytest.approx(ex, abs=1e-6)
        assert y == pytest.approx(ey, abs=1e-6)


def test_bikefit_panel_calcula_e_emite_resultado(app) -> None:
    from bicicad.bikefit import FIT_FIELDS, FitInput, FitResult
    from bicicad.gui.bikefit_panel import BikeFitPanel

    panel = BikeFitPanel()
    assert set(panel.spins.keys()) == {f.attr for f in FIT_FIELDS}
    emitted: list[FitResult] = []
    panel.fit_changed.connect(emitted.append)

    res = panel.current_result()
    assert res is not None
    assert res.saddle_height_mm == pytest.approx(0.883 * 840.0)
    assert "741.7" in panel.result_label.text()
    assert "216.9" in panel.result_label.text()  # recuo do selim

    panel.spins["inseam_mm"].setValue(860.0)
    res2 = panel.current_result()
    assert res2 is not None
    assert res2.saddle_height_mm == pytest.approx(0.883 * 860.0)
    assert emitted and emitted[-1].saddle_height_mm == pytest.approx(0.883 * 860.0)
    assert "759.4" in panel.result_label.text()

    # Método dos 109% selecionável no combo.
    panel.method_combo.setCurrentIndex(panel.method_combo.findData("109"))
    assert panel.get_fit_input().method == "109"
    res3 = panel.current_result()
    assert res3 is not None
    assert res3.saddle_height_mm == pytest.approx(1.09 * 860.0 - 172.5)


def test_bikefit_acompanha_parametros_do_quadro(app) -> None:
    from bicicad.gui.bikefit_panel import BikeFitPanel

    panel = BikeFitPanel()
    r73 = panel.current_result()
    assert r73 is not None
    panel.set_frame_params(FrameParams(seat_tube_angle_deg=67.0))
    r67 = panel.current_result()
    assert r67 is not None
    # Tubo mais slack: selim recua mais (setback maior).
    assert r67.saddle_setback_mm > r73.saddle_setback_mm
    assert "recuo" in panel.result_label.text()


def test_canvas_desenha_marcadores_de_bikefit(app) -> None:
    from PySide6.QtGui import QColor
    from PySide6.QtWidgets import QGraphicsEllipseItem

    from bicicad.bikefit import FIT_MARKER_COLOR, FitInput, compute_bike_fit

    canvas = FrameCanvas()
    canvas.resize(900, 700)
    geom = calculate_geometry(FrameParams())
    fit = compute_bike_fit(FrameParams(), FitInput())
    canvas.set_geometry(geom)
    canvas.set_fit(fit)

    markers = [
        item
        for item in canvas.scene().items()
        if isinstance(item, QGraphicsEllipseItem)
        and item.pen().color() == QColor(FIT_MARKER_COLOR)
    ]
    assert len(markers) == 2
    centers = {
        (round(m.rect().center().x(), 3), round(-m.rect().center().y(), 3))
        for m in markers
    }
    assert (round(fit.saddle_x_mm, 3), round(fit.saddle_y_mm, 3)) in centers
    assert (round(fit.bar_x_mm, 3), round(fit.bar_y_mm, 3)) in centers
    rect = canvas.sceneRect()
    assert rect.contains(fit.saddle_x_mm, -fit.saddle_y_mm)
    assert rect.contains(fit.bar_x_mm, -fit.bar_y_mm)


def test_combo_de_categorias_aplica_modelos_de_quadro(app) -> None:
    from bicicad.geometry import FRAME_PRESETS

    panel = ParametersPanel()
    assert panel.category_combo.count() == len(FRAME_PRESETS)
    assert panel.category_combo.placeholderText() == "Personalizado"

    emitted: list[FrameParams] = []
    panel.parameters_changed.connect(emitted.append)

    # Padrão atual é o modelo de estrada corrida.
    assert panel.category_combo.currentData() == "estrada_corrida"
    assert panel.get_parameters() == FrameParams()

    # Selecionar MTB trail aplica todos os parâmetros do modelo.
    idx = panel.category_combo.findData("mtb_trail")
    assert idx >= 0
    panel.category_combo.setCurrentIndex(idx)
    preset = next(p for p in FRAME_PRESETS if p.key == "mtb_trail")
    assert panel.get_parameters() == preset.params
    assert emitted and emitted[-1] == preset.params
    assert panel.spins["head_tube_angle_deg"].value() == pytest.approx(64.0)
    assert panel.spins["wheel_radius_mm"].value() == pytest.approx(372.0)
    assert panel.wheel_combo.currentText() == "29 x 2.4"
    validate_params(panel.get_parameters())

    # BMX: roda 20" e queda de BB negativa (eixo acima do BB).
    panel.category_combo.setCurrentIndex(panel.category_combo.findData("bmx"))
    assert panel.spins["wheel_radius_mm"].value() == pytest.approx(253.8)
    assert panel.wheel_combo.currentText() == "20 x 2.0"
    assert panel.spins["bb_drop_mm"].value() == pytest.approx(-36.0)

    # Editar manualmente um parâmetro volta para "Personalizado".
    panel.spins["seat_tube_angle_deg"].setValue(71.0)
    assert panel.category_combo.currentIndex() == -1
    assert panel.get_parameters().seat_tube_angle_deg == pytest.approx(71.0)
    # Edição inválida é revertida e o modelo segue como Personalizado.
    before = panel.get_parameters()
    panel.spins["fork_offset_mm"].setValue(80.0)
    assert panel.get_parameters() == before
    assert panel.category_combo.currentIndex() == -1
    assert panel.error_label.text() != ""


def test_bikefit_painel_mostra_sugestoes_classicas_e_estilo(app) -> None:
    from bicicad.bikefit import FIT_BODY_COLOR, FitInput, compute_bike_fit
    from bicicad.gui.bikefit_panel import BikeFitPanel

    panel = BikeFitPanel()
    assert panel.style_combo.currentData() == "balanced"
    assert panel.style_combo.findData("power") >= 0
    assert panel.style_combo.findData("cadence") >= 0

    res = panel.current_result()
    assert res is not None
    text = panel.result_label.text()
    assert "Tronco" in text and "proporcional" in text
    assert "Pedivela sugerido" in text and "175" in text
    assert "Guidão sugerido" in text and "420" in text
    assert "joelho" in text.lower()
    assert "ombro" in text.lower()

    # Estilo força aumenta a sugestão de pedivela e recalcula o resultado.
    panel.style_combo.setCurrentIndex(panel.style_combo.findData("power"))
    assert panel.get_fit_input().riding_style == "power"
    res_power = panel.current_result()
    assert res_power is not None
    assert res_power.recommended_crank_mm == pytest.approx(180.0)
    assert "180" in panel.result_label.text()

    # Novo campo (altura total) chega ao FitInput e ao resultado.
    panel.spins["rider_height_mm"].setValue(2000.0)
    assert panel.get_fit_input().rider_height_mm == pytest.approx(2000.0)
    assert panel.current_result().torso_type == "longo"

    # Manequim do ciclista: silhueta preenchida, atrás do quadro.
    from PySide6.QtGui import QColor
    from PySide6.QtWidgets import QGraphicsLineItem, QGraphicsPolygonItem

    from bicicad.rider import RIDER_FILL_COLOR

    canvas = FrameCanvas()
    canvas.resize(900, 700)
    params = FrameParams()
    geom = calculate_geometry(params)
    fit = compute_bike_fit(params, FitInput())
    canvas.set_geometry(geom)
    canvas.set_fit(fit)
    body_lines = [
        item
        for item in canvas.scene().items()
        if isinstance(item, QGraphicsLineItem)
        and item.pen().color() == QColor(FIT_BODY_COLOR)
    ]
    assert body_lines == []
    body_polys = [
        item
        for item in canvas.scene().items()
        if isinstance(item, QGraphicsPolygonItem)
        and item.data(0) == "bikefit"
        and item.brush().color() == QColor(RIDER_FILL_COLOR)
    ]
    assert len(body_polys) >= 10
    assert all(item.zValue() < 0 for item in body_polys)
    rect = canvas.sceneRect()
    for x_mm, y_mm in (
        (fit.hip_x_mm, fit.hip_y_mm),
        (fit.knee_x_mm, fit.knee_y_mm),
        (fit.ankle_x_mm, fit.ankle_y_mm),
        (fit.shoulder_x_mm, fit.shoulder_y_mm),
    ):
        assert rect.contains(x_mm, -y_mm)


def test_bikefit_presets_preenchem_medidas_e_voltam_a_personalizado(app) -> None:
    from bicicad.bikefit import RIDER_PRESETS
    from bicicad.gui.bikefit_panel import BikeFitPanel

    panel = BikeFitPanel()
    combo = panel.preset_combo
    assert combo.currentIndex() == 0
    assert combo.currentText() == "Personalizado"
    assert [combo.itemData(i) for i in range(1, combo.count())] == [
        p.key for p in RIDER_PRESETS
    ]

    emitted = []
    panel.fit_changed.connect(emitted.append)
    target = RIDER_PRESETS[2]
    panel.apply_preset(target.key)
    fit = panel.get_fit_input()
    assert fit.rider_height_mm == pytest.approx(target.rider_height_mm)
    assert fit.inseam_mm == pytest.approx(target.inseam_mm)
    assert fit.shoulder_width_mm == pytest.approx(target.shoulder_width_mm)
    assert fit.foot_length_mm == pytest.approx(target.foot_length_mm)
    assert combo.currentData() == target.key
    assert emitted and emitted[-1].saddle_y_mm > 0.0

    # Componentes do fit não são sobrescritos pelo preset.
    panel.spins["crank_length_mm"].setValue(175.0)
    panel.apply_preset(RIDER_PRESETS[1].key)
    assert panel.get_fit_input().crank_length_mm == pytest.approx(175.0)
    assert panel.get_fit_input().rider_height_mm == pytest.approx(
        RIDER_PRESETS[1].rider_height_mm
    )

    # Edição manual de qualquer medida volta para "Personalizado".
    panel.spins["inseam_mm"].setValue(800.0)
    assert combo.currentIndex() == 0
    assert combo.currentText() == "Personalizado"

    # Carregar um fit que coincide com um preset reseleciona o preset.
    from dataclasses import replace

    panel.set_fit_input(replace(panel.get_fit_input(), **{
        "rider_height_mm": target.rider_height_mm,
        "inseam_mm": target.inseam_mm,
        "shoulder_width_mm": target.shoulder_width_mm,
        "foot_length_mm": target.foot_length_mm,
    }))
    assert combo.currentData() == target.key


def test_paineis_de_cotas_verificacoes_e_padroes(app) -> None:
    from bicicad.bikefit import FitInput, compute_bike_fit
    from bicicad.checks import check_build
    from bicicad.geometry import geometry_metrics
    from bicicad.gui.checks_panel import ChecksPanel
    from bicicad.gui.metrics_panel import MetricsPanel
    from bicicad.gui.standards_panel import StandardsPanel
    from bicicad.standards import FrameStandards

    params = FrameParams(reach_mm=395.0, stack_mm=555.0)
    geom = calculate_geometry(params)
    fit = compute_bike_fit(params, FitInput())

    metrics = MetricsPanel()
    metrics.set_metrics(geometry_metrics(geom))
    assert metrics.value_text("reach_mm") == "395"
    assert metrics.value_text("stack_mm") == "555"

    checks = ChecksPanel()
    checks.set_checks(check_build(geom, fit))
    assert checks.value_text("steerer_required_mm") != "—"
    assert "Sem avisos" in checks.status_label.text()

    panel = StandardsPanel()
    assert panel.get_standards() == FrameStandards()
    emitted = []
    panel.standards_changed.connect(emitted.append)
    idx = panel.combos["bb"].findData("t47")
    assert idx >= 0
    panel.combos["bb"].setCurrentIndex(idx)
    assert panel.get_standards().bb == "t47"
    assert emitted and emitted[-1].bb == "t47"
    panel.set_standards(FrameStandards(bb="bsa73"))
    assert panel.get_standards().bb == "bsa73"


def test_janela_principal_salva_e_abre_projeto(app, tmp_path) -> None:
    from bicicad.gui.main_window import MainWindow

    window = MainWindow()
    window._params_panel.spins["reach_mm"].setValue(392.0)
    window._params_panel.spins["stack_mm"].setValue(548.0)
    window._bikefit_panel.spins["rider_height_mm"].setValue(1860.0)
    window._bikefit_panel.style_combo.setCurrentIndex(
        window._bikefit_panel.style_combo.findData("power")
    )
    window._standards_panel.combos["brake"].setCurrentIndex(
        window._standards_panel.combos["brake"].findData("disc_flat_180")
    )

    path = tmp_path / "projeto.bicicad.json"
    window.save_project_to(str(path))
    assert path.exists()

    # Estado diferente e recarga.
    window._params_panel.spins["reach_mm"].setValue(380.0)
    window._params_panel.spins["stack_mm"].setValue(0.0)
    window._bikefit_panel.spins["rider_height_mm"].setValue(1780.0)
    window._bikefit_panel.style_combo.setCurrentIndex(
        window._bikefit_panel.style_combo.findData("balanced")
    )
    window._standards_panel.combos["brake"].setCurrentIndex(
        window._standards_panel.combos["brake"].findData("disc_flat_160")
    )

    window.load_project_from(str(path))
    assert window._params.reach_mm == pytest.approx(392.0)
    assert window._params.stack_mm == pytest.approx(548.0)
    assert window._params_panel.spins["reach_mm"].value() == pytest.approx(392.0)
    assert window._geom.head_tube_top.y == pytest.approx(548.0)
    assert window._bikefit_panel.get_fit_input().rider_height_mm == pytest.approx(1860.0)
    assert window._bikefit_panel.get_fit_input().riding_style == "power"
    assert window._standards.brake == "disc_flat_180"
    assert window._metrics_panel.value_text("reach_mm") == "392"
    assert "carregado" in window._status_label.text()


def test_janela_principal_exporta_svg_sem_dialogo(app, tmp_path) -> None:
    from bicicad.gui.main_window import MainWindow

    window = MainWindow()
    out = tmp_path / "frame.svg"
    window.export_svg_to(str(out))
    assert out.exists()
    assert "<svg" in out.read_text(encoding="utf-8")
    assert "exportado" in window._status_label.text()


def test_canvas_desenha_cotas_e_tem_zoom_e_enquadramento(app) -> None:
    from bicicad.gui.canvas import FrameCanvas
    from bicicad.gui.main_window import MainWindow
    from bicicad.dimensions import DIM_COLOR
    from PySide6.QtGui import QColor
    from PySide6.QtWidgets import QGraphicsLineItem, QGraphicsTextItem

    window = MainWindow()
    canvas = window._canvas
    items = canvas.scene().items()
    dim_lines = [
        it
        for it in items
        if isinstance(it, QGraphicsLineItem)
        and it.pen().color() == QColor(DIM_COLOR)
    ]
    assert len(dim_lines) >= 9

    # Zoom altera a transformação; enquadrar restaura o modo automático.
    before = canvas.transform().m11()
    canvas.zoom_in()
    assert canvas.transform().m11() > before
    canvas.zoom_out()
    canvas.zoom_out()
    assert canvas.transform().m11() < before
    canvas.fit_all()
    assert canvas._user_zoomed is False

    # Ação de menu liga/desliga cotas.
    window._dims_action.setChecked(False)
    assert canvas.show_dimensions is False
    assert window._dims_action.isChecked() is False
    window._dims_action.setChecked(True)
    assert canvas.show_dimensions is True


def test_canvas_camadas_perfis_detalhes_e_destaque(app) -> None:
    from PySide6.QtGui import QColor, QFocusEvent
    from PySide6.QtCore import QEvent
    from PySide6.QtWidgets import QGraphicsLineItem
    from bicicad.gui.main_window import MainWindow
    from bicicad.layers import Layers, HIGHLIGHT_COLOR

    window = MainWindow()
    canvas = window._canvas

    def layer_items(name):
        return [it for it in canvas.scene().items() if it.data(0) == name]

    assert layer_items("frame")
    assert layer_items("wheels")
    assert layer_items("details")
    # Perfis de tubo: linha externa mais grossa que a interna.
    frame_lines = [it for it in layer_items("frame") if isinstance(it, QGraphicsLineItem)]
    assert max(it.pen().widthF() for it in frame_lines) >= 10.0

    # Desligar camadas remove os itens do canvas.
    canvas.set_layers(Layers(wheels=False, details=False, dimensions=False))
    assert not layer_items("wheels")
    assert not layer_items("details")
    assert not layer_items("dimensions")
    assert layer_items("frame")
    canvas.set_layers(Layers())
    assert layer_items("wheels")

    # Foco no parâmetro acende tubo/cota correspondente.
    spin = window._params_panel.spins["head_tube_angle_deg"]
    app.sendEvent(spin, QFocusEvent(QEvent.Type.FocusIn))
    app.processEvents()
    assert canvas.highlighted_attribute == "head_tube_angle_deg"
    highlighted = [it for it in canvas.scene().items() if it.data(1) is True]
    assert highlighted
    assert any(
        getattr(it, "pen", None) is not None
        and it.pen().color() == QColor(HIGHLIGHT_COLOR)
        for it in highlighted
    )

    # Ação de menu liga/desliga camada de detalhes.
    assert window._layer_actions["details"].isChecked() is True
    window._layer_actions["details"].setChecked(False)
    assert not layer_items("details")
    window._layer_actions["details"].setChecked(True)
    assert layer_items("details")

    # Destaque some ao focar um parâmetro sem geometria mapeada? (limpa no clear)
    canvas.set_highlight(None)
    assert canvas.highlighted_attribute is None


def test_janela_exporta_pdf_dxf_limpo_e_compara_quadro(app, tmp_path) -> None:
    from bicicad.geometry import FrameParams
    from bicicad.gui.main_window import MainWindow

    window = MainWindow()
    svg = tmp_path / "tech.svg"
    clean = tmp_path / "clean.svg"
    pdf = tmp_path / "frame.pdf"
    dxf = tmp_path / "frame.dxf"
    window.export_svg_to(str(svg))
    window.export_svg_to(str(clean), clean=True)
    window.export_pdf_to(str(pdf))
    window.export_dxf_to(str(dxf))

    assert "<text" in svg.read_text(encoding="utf-8")
    assert "<text" not in clean.read_text(encoding="utf-8")
    assert pdf.read_bytes().startswith(b"%PDF-1.4")
    dxf_text = dxf.read_text(encoding="utf-8")
    assert "AC1009" in dxf_text and "CIRCLE" in dxf_text and "DIMENSIONS" in dxf_text
    assert "PDF" in window._status_label.text() or "DXF" in window._status_label.text()

    # Comparação com outro quadro: fantasma no canvas + linhas de diferença.
    window.set_ghost_params(FrameParams(reach_mm=395.0), source="teste")
    assert window._ghost_geom is not None
    rows = {r.key: r for r in window._comparison_rows}
    assert rows["reach_mm"].delta == pytest.approx(15.0)
    assert any(it.data(0) == "ghost" for it in window._canvas.scene().items())
    # Exportar com fantasma inclui a camada ghost.
    ghost_svg = tmp_path / "ghost.svg"
    window.export_svg_to(str(ghost_svg))
    assert 'data-layer="ghost"' in ghost_svg.read_text(encoding="utf-8")
    # Comparação via arquivo de projeto salvo.
    path = tmp_path / "outro.bicicad.json"
    window.save_project_to(str(path))
    window.clear_comparison()
    assert window._ghost_geom is None
    assert not any(it.data(0) == "ghost" for it in window._canvas.scene().items())
    window.compare_with_project(str(path))
    assert window._ghost_geom is not None
    assert len(window._comparison_rows) == 14
    window.clear_comparison()
    assert window._status_label.text() == "Comparação removida"


def test_visualizador_3d_renderiza_orbita_zoom_e_reage_a_parametros(app) -> None:
    from PySide6.QtGui import QColor
    from bicicad.gui.main_window import MainWindow
    from bicicad.gui.theme import PANEL

    window = MainWindow()
    view = window._view3d
    assert window._view_tabs.count() == 2
    assert window._view_tabs.tabText(0) == "2D técnico"
    assert window._view_tabs.tabText(1) == "3D"
    assert view.model is not None
    assert view.model.face_count > 500

    window._view_tabs.setCurrentWidget(view)
    view.resize(700, 460)
    app.processEvents()
    image = view.grab().toImage()
    assert not image.isNull()
    bg = QColor(PANEL)
    non_bg = 0
    for y in range(0, image.height(), 6):
        for x in range(0, image.width(), 6):
            if image.pixelColor(x, y) != bg:
                non_bg += 1
    # O modelo 3D deve ocupar uma área significativa do widget.
    assert non_bg > 200

    # Órbita e zoom alteram a câmera; enquadrar restaura o padrão.
    yaw0, pitch0 = view.yaw_deg, view.pitch_deg
    view.orbit(50.0, 8.0)
    assert view.yaw_deg != yaw0
    assert view.pitch_deg != pitch0
    view.orbit(0.0, 500.0)
    assert view.pitch_deg <= 82.0
    d0 = view.distance
    view.zoom(1.2)
    assert view.distance < d0
    view.reset_view()
    assert view.yaw_deg == yaw0
    assert view.pitch_deg == pitch0
    assert view.distance == pytest.approx(d0)

    # Parâmetro de geometria reconstrói a malha 3D.
    bounds0 = view.model.bounds()
    window._params_panel.spins["reach_mm"].setValue(400.0)
    app.processEvents()
    assert view.model is not None
    assert view.model.bounds() != bounds0
    window._view_tabs.setCurrentWidget(window._canvas)


def test_visualizador_3d_tem_botao_ciclista_que_reconstroi_a_malha(app) -> None:
    from bicicad.gui.main_window import MainWindow

    window = MainWindow()
    view = window._view3d
    assert view.show_rider is False
    assert view.rider_button.isCheckable()
    assert "Ciclista" in view.rider_button.text()
    assert not view.rider_button.isChecked()
    base_top = view.model.bounds()[1][2]
    assert "rider" not in view.model.parts()
    yaw, pitch = view.yaw_deg, view.pitch_deg

    view.rider_button.click()
    assert view.show_rider is True
    assert "rider" in view.model.parts()
    assert view.model.bounds()[1][2] > base_top + 100.0
    # Alternar o ciclista preserva o ângulo de órbita escolhido.
    assert view.yaw_deg == yaw
    assert view.pitch_deg == pitch

    view.rider_button.click()
    assert view.show_rider is False
    assert "rider" not in view.model.parts()
    assert view.yaw_deg == yaw
    assert view.pitch_deg == pitch
