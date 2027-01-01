"""Canvas de visualização do quadro (side view) usando QGraphicsView."""

from __future__ import annotations

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QGraphicsEllipseItem,
    QGraphicsLineItem,
    QGraphicsScene,
    QGraphicsView,
)

from ..bikefit import FIT_BODY_COLOR, FIT_MARKER_COLOR, FitResult
from ..geometry import (
    AXLE_LINE_COLOR,
    FrameGeometry,
    Point,
    axle_steering_line,
    segments,
)


class FrameCanvas(QGraphicsView):
    """Desenha o quadro de bicicleta em 2D, com as duas rodas enquadradas."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._scene = QGraphicsScene(self)
        self.setScene(self._scene)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setInteractive(True)
        self.setObjectName("frameCanvas")
        self.setBackgroundBrush(QColor("#ffffff"))

        self._pen = QPen(QColor("#212529"), 2)
        self._pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        self._pen.setCapStyle(Qt.PenCapStyle.RoundCap)

        self._wheel_pen = QPen(QColor("#5d6572"), 1.5)
        self._dot_pen = QPen(QColor("#212529"), 1)
        self._dot_brush = QColor("#212529")

        self._aux_pen = QPen(QColor(AXLE_LINE_COLOR), 1.5, Qt.PenStyle.DashLine)
        self._aux_pen.setCapStyle(Qt.PenCapStyle.RoundCap)

        self._fit_pen = QPen(QColor(FIT_MARKER_COLOR), 2)
        self._fit_brush = QColor(FIT_MARKER_COLOR)

        self._body_pen = QPen(QColor(FIT_BODY_COLOR), 1.6)
        self._body_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        self._body_pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)

        self._wheel_radius_mm: float = 336.0
        self._geom: FrameGeometry | None = None
        self._fit: FitResult | None = None

    def set_geometry(self, geom: FrameGeometry) -> None:
        """Atualiza a geometria e redesenha o canvas."""
        self._geom = geom
        self._wheel_radius_mm = geom.params.wheel_radius_mm
        self._redraw()

    def set_fit(self, fit: FitResult | None) -> None:
        """Atualiza os marcadores de bike fit (selim e guidão) e redesenha."""
        self._fit = fit
        self._redraw()

    def resizeEvent(self, event) -> None:  # noqa: N802 (API Qt)
        super().resizeEvent(event)
        self._fit_scene()

    def showEvent(self, event) -> None:  # noqa: N802 (API Qt)
        super().showEvent(event)
        self._fit_scene()

    def _fit_scene(self) -> None:
        if self._geom is None:
            return
        rect = self._scene.sceneRect()
        if not rect.isEmpty():
            self.fitInView(rect, Qt.AspectRatioMode.KeepAspectRatio)

    def _redraw(self) -> None:
        if self._geom is None:
            return

        self._scene.clear()

        geom = self._geom
        segs = segments(geom)
        # Pontos já em coordenadas de cena (Y para baixo: cena_y = -y_mm).
        pts: list[Point] = []

        # Linha imaginária paralela à direção/garfo passando pelo eixo dianteiro
        axle_top, axle_bottom = axle_steering_line(geom)
        aux = QGraphicsLineItem(
            axle_top.x, -axle_top.y, axle_bottom.x, -axle_bottom.y
        )
        aux.setPen(self._aux_pen)
        self._scene.addItem(aux)
        pts.extend(
            [
                Point(axle_top.x, -axle_top.y),
                Point(axle_bottom.x, -axle_bottom.y),
            ]
        )

        # Tubos
        for _name, (p1, p2) in segs.items():
            item = QGraphicsLineItem(p1.x, -p1.y, p2.x, -p2.y)
            item.setPen(self._pen)
            self._scene.addItem(item)
            pts.extend([Point(p1.x, -p1.y), Point(p2.x, -p2.y)])

        # Rodas (círculos centrados nos eixos)
        radius = self._wheel_radius_mm
        for axle in (geom.rear_axle, geom.front_axle):
            cy = -axle.y
            circle = QGraphicsEllipseItem(
                axle.x - radius,
                cy - radius,
                2 * radius,
                2 * radius,
            )
            circle.setPen(self._wheel_pen)
            circle.setBrush(Qt.BrushStyle.NoBrush)
            self._scene.addItem(circle)
            pts.extend(
                [
                    Point(axle.x - radius, cy - radius),
                    Point(axle.x + radius, cy + radius),
                ]
            )

        # Pontos principais
        for p in (geom.bb, geom.rear_axle, geom.front_axle):
            r = 4 if p is geom.bb else 3
            dot = QGraphicsEllipseItem(p.x - r / 2, -p.y - r / 2, r, r)
            dot.setPen(self._dot_pen)
            dot.setBrush(self._dot_brush)
            self._scene.addItem(dot)

        # Manequim simplificado do ciclista: quadril–joelho–tornozelo e
        # quadril–ombro–guidão.
        if self._fit is not None:
            fit = self._fit
            chain = [
                (fit.hip_x_mm, fit.hip_y_mm),
                (fit.knee_x_mm, fit.knee_y_mm),
                (fit.ankle_x_mm, fit.ankle_y_mm),
            ]
            upper = [
                (fit.hip_x_mm, fit.hip_y_mm),
                (fit.shoulder_x_mm, fit.shoulder_y_mm),
                (fit.bar_x_mm, fit.bar_y_mm),
            ]
            for path in (chain, upper):
                for (x1, y1), (x2, y2) in zip(path, path[1:]):
                    seg = QGraphicsLineItem(x1, -y1, x2, -y2)
                    seg.setPen(self._body_pen)
                    self._scene.addItem(seg)
                for x_mm, y_mm in path:
                    pts.append(Point(x_mm, -y_mm))

        # Marcadores de bike fit: referência do selim e centro do guidão
        if self._fit is not None:
            for x_mm, y_mm in (
                (self._fit.saddle_x_mm, self._fit.saddle_y_mm),
                (self._fit.bar_x_mm, self._fit.bar_y_mm),
            ):
                r = 8.0
                marker = QGraphicsEllipseItem(
                    x_mm - r, -y_mm - r, 2 * r, 2 * r
                )
                marker.setPen(self._fit_pen)
                marker.setBrush(self._fit_brush)
                self._scene.addItem(marker)
                pts.extend(
                    [Point(x_mm - r, -y_mm - r), Point(x_mm + r, -y_mm + r)]
                )

        # Enquadra tubos + rodas com margem; refeito a cada resize.
        if pts:
            xs = [p.x for p in pts]
            ys = [p.y for p in pts]
            margin = 40
            rect = QRectF(
                min(xs) - margin,
                min(ys) - margin,
                (max(xs) - min(xs)) + 2 * margin,
                (max(ys) - min(ys)) + 2 * margin,
            )
            self._scene.setSceneRect(rect)
            self._fit_scene()
