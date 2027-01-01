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
