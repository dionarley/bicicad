"""Canvas de visualização do quadro (side view) usando QGraphicsView."""

from __future__ import annotations

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QPen, QColor, QPainter
from PySide6.QtWidgets import QGraphicsView, QGraphicsScene, QGraphicsLineItem, QGraphicsEllipseItem

from ..geometry import FrameGeometry, calculate_geometry, segments
from ..svg_export import SvgConfig


class FrameCanvas(QGraphicsView):
    """Desenha o quadro de bicicleta em 2D."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._scene = QGraphicsScene(self)
        self.setScene(self._scene)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setInteractive(True)

        self._pen = QPen(QColor("#1a1a2e"), 2)
        self._pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        self._pen.setCapStyle(Qt.PenCapStyle.RoundCap)

        self._dot_pen = QPen(QColor("#1a1a2e"), 1)
        self._dot_brush = QColor("#1a1a2e")

        self._wheel_radius_mm: float = 335.0
        self._scale: float = 1.0
        self._offset_x: float = 0.0
        self._offset_y: float = 0.0

        self._geom: FrameGeometry | None = None

    def set_geometry(self, geom: FrameGeometry) -> None:
        """Atualiza a geometria e redesenha o canvas."""
        self._geom = geom
        self._wheel_radius_mm = geom.params.wheel_radius_mm
        self._redraw()

    def _redraw(self) -> None:
        if self._geom is None:
            return

        self._scene.clear()

        segs = segments(self._geom)
        pts: list[tuple[float, float]] = []

        # Desenha tubos
        for _name, (p1, p2) in segs.items():
            item = QGraphicsLineItem(p1.x, -p1.y, p2.x, -p2.y)  # inverte Y para tela
            item.setPen(self._pen)
            self._scene.addItem(item)
            pts.extend([(p1.x, p1.y), (p2.x, p2.y)])

        # Rodas
        geom = self._geom
        for axle in (geom.rear_axle, geom.front_axle):
            circle = QGraphicsEllipseItem(
                axle.x - self._wheel_radius_mm,
                -(axle.y + self._wheel_radius_mm),
                2 * self._wheel_radius_mm,
                2 * self._wheel_radius_mm,
            )
            circle.setPen(self._pen)
            circle.setBrush(Qt.BrushStyle.NoBrush)
            self._scene.addItem(circle)
            pts.append((axle.x, axle.y))

        # Pontos principais
        for p in (geom.bb, geom.rear_axle, geom.front_axle):
            r = 4 if p is geom.bb else 3
            dot = QGraphicsEllipseItem(p.x - r / 2, -p.y - r / 2, r, r)
            dot.setPen(self._dot_pen)
            dot.setBrush(self._dot_brush)
            self._scene.addItem(dot)
            pts.append((p.x, p.y))

        # Ajusta viewport para caber tudo com margem
        if pts:
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            min_x, max_x = min(xs), max(xs)
            min_y, max_y = min(ys), max(ys)

            margin = 40
            rect = QRectF(
                min_x - margin,
                min_y - margin,
                (max_x - min_x) + 2 * margin,
                (max_y - min_y) + 2 * margin,
            )
            self._scene.setSceneRect(rect)
            self.fitInView(rect, Qt.AspectRatioMode.KeepAspectRatio)
