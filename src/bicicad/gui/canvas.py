"""Canvas de visualização do quadro (side view) usando QGraphicsView."""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import (
    QGraphicsEllipseItem,
    QGraphicsLineItem,
    QGraphicsPathItem,
    QGraphicsPolygonItem,
    QGraphicsScene,
    QGraphicsSimpleTextItem,
    QGraphicsView,
)

from ..bikefit import FIT_BODY_COLOR, FIT_MARKER_COLOR, FitResult
from ..dimensions import (
    DIM_COLOR,
    DIM_TEXT_COLOR,
    GROUND_COLOR,
    arc_points,
    build_dimensions,
)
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

        self._dim_pen = QPen(QColor(DIM_COLOR), 1.1)
        self._dim_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        self._dim_brush = QColor(DIM_COLOR)
        self._dim_text_brush = QColor(DIM_TEXT_COLOR)
        self._ground_pen = QPen(QColor(GROUND_COLOR), 1.2)
        self._dim_font = QFont("DejaVu Sans")
        self._dim_font.setPixelSize(22)

        self._wheel_radius_mm: float = 336.0
        self._geom: FrameGeometry | None = None
        self._fit: FitResult | None = None
        self._show_dimensions = True
        self._user_zoomed = False

    def set_geometry(self, geom: FrameGeometry) -> None:
        """Atualiza a geometria e redesenha o canvas."""
        self._geom = geom
        self._wheel_radius_mm = geom.params.wheel_radius_mm
        self._redraw()

    def set_fit(self, fit: FitResult | None) -> None:
        """Atualiza os marcadores de bike fit (selim e guidão) e redesenha."""
        self._fit = fit
        self._redraw()

    def set_show_dimensions(self, visible: bool) -> None:
        """Liga/desliga cotas e linha do solo no canvas."""
        self._show_dimensions = bool(visible)
        self._redraw()

    @property
    def show_dimensions(self) -> bool:
        return self._show_dimensions

    # ---------------------------------------------------------- zoom / pan
    def zoom_in(self) -> None:
        self._zoom(1.25)

    def zoom_out(self) -> None:
        self._zoom(1 / 1.25)

    def _zoom(self, factor: float) -> None:
        self._user_zoomed = True
        self.scale(factor, factor)

    def fit_all(self) -> None:
        """Reenquadra o desenho inteiro (atalho 0)."""
        self._user_zoomed = False
        self._fit_scene()

    def keyPressEvent(self, event) -> None:  # noqa: N802 (API Qt)
        key = event.key()
        if key in (Qt.Key.Key_Plus, Qt.Key.Key_Equal):
            self.zoom_in()
            return
        if key in (Qt.Key.Key_Minus, Qt.Key.Key_Underscore):
            self.zoom_out()
            return
        if key == Qt.Key.Key_0:
            self.fit_all()
            return
        super().keyPressEvent(event)

    def wheelEvent(self, event) -> None:  # noqa: N802 (API Qt)
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            delta = event.angleDelta().y()
            if delta > 0:
                self.zoom_in()
            elif delta < 0:
                self.zoom_out()
            event.accept()
            return
        super().wheelEvent(event)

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
        if not rect.isEmpty() and not self._user_zoomed:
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

        # Cotas lineares, angulares e linha do solo.
        if self._show_dimensions:
            dims = build_dimensions(geom)
            g1, g2 = dims.ground
            ground = QGraphicsLineItem(g1.x, -g1.y, g2.x, -g2.y)
            ground.setPen(self._ground_pen)
            self._scene.addItem(ground)
            pts.extend([Point(g1.x, -g1.y), Point(g2.x, -g2.y)])

            arrow_len = 16.0
            arrow_half = 5.5
            for dim in dims.linear:
                a = dim.dim_a
                b = dim.dim_b
                dx, dy = b.x - a.x, b.y - a.y
                length = math.hypot(dx, dy)
                if length < 1e-6:
                    continue
                ux, uy = dx / length, dy / length
                nx, ny = -uy, ux
                line = QGraphicsLineItem(a.x, -a.y, b.x, -b.y)
                line.setPen(self._dim_pen)
                self._scene.addItem(line)
                pts.extend(
                    [
                        Point(a.x, -a.y),
                        Point(b.x, -b.y),
                        Point(a.x, -(a.y + ny * 30.0)),
                        Point(b.x, -(b.y + ny * 30.0)),
                    ]
                )
                for tip, sign in ((a, 1.0), (b, -1.0)):
                    base_x = tip.x + sign * ux * arrow_len
                    base_y = tip.y + sign * uy * arrow_len
                    p1 = Point(base_x + nx * arrow_half, base_y + ny * arrow_half)
                    p2 = Point(base_x - nx * arrow_half, base_y - ny * arrow_half)
                    poly = QGraphicsPolygonItem(
                        QPolygonF(
                            [
                                QPointF(tip.x, -tip.y),
                                QPointF(p1.x, -p1.y),
                                QPointF(p2.x, -p2.y),
                            ]
                        )
                    )
                    poly.setPen(QPen(self._dim_brush))
                    poly.setBrush(self._dim_brush)
                    self._scene.addItem(poly)
                mid = Point(
                    a.x + dx * 0.5 + nx * 22.0,
                    a.y + dy * 0.5 + ny * 22.0,
                )
                text = QGraphicsSimpleTextItem(dim.text)
                text.setFont(self._dim_font)
                text.setBrush(self._dim_text_brush)
                text.setPos(mid.x, -mid.y)
                text.setTransformOriginPoint(
                    text.boundingRect().center()
                )
                text.setPos(
                    mid.x - text.boundingRect().width() / 2.0,
                    -mid.y - text.boundingRect().height() / 2.0,
                )
                self._scene.addItem(text)

            for angle in dims.angles:
                arc = arc_points(
                    angle.vertex, angle.start_deg, angle.end_deg, angle.radius
                )
                path = QPainterPath()
                path.moveTo(arc[0].x, -arc[0].y)
                for pt in arc[1:]:
                    path.lineTo(pt.x, -pt.y)
                item = QGraphicsPathItem(path)
                item.setPen(self._dim_pen)
                self._scene.addItem(item)
                pts.extend(Point(pt.x, -pt.y) for pt in arc)
                mid_deg = math.radians((angle.start_deg + angle.end_deg) / 2.0)
                lx = angle.vertex.x + (angle.radius + 40.0) * math.cos(mid_deg)
                ly = angle.vertex.y + (angle.radius + 40.0) * math.sin(mid_deg)
                label = QGraphicsSimpleTextItem(angle.text)
                label.setFont(self._dim_font)
                label.setBrush(self._dim_text_brush)
                label.setPos(
                    lx - label.boundingRect().width() / 2.0,
                    -ly - label.boundingRect().height() / 2.0,
                )
                self._scene.addItem(label)
                pts.append(Point(lx, -ly))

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
