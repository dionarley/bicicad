"""Canvas de visualização do quadro (side view) usando QGraphicsView."""

from __future__ import annotations

import math
from dataclasses import replace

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

from ..bikefit import FIT_MARKER_COLOR, FitResult
from ..details import build_details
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
from ..layers import (
    DETAIL_COLOR,
    DETAIL_FILL,
    HIGHLIGHT_COLOR,
    PARAM_HIGHLIGHTS,
    TUBE_WIDTHS_MM,
    Layers,
)
from ..rider import (
    RIDER_FILL_COLOR,
    RIDER_OUTLINE_COLOR,
    build_rider_silhouette,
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
        self.setBackgroundBrush(QColor("#fffdf8"))
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        self._pen = QPen(QColor("#1b2a2f"), 2)
        self._pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        self._pen.setCapStyle(Qt.PenCapStyle.RoundCap)

        self._wheel_pen = QPen(QColor("#5a6a70"), 1.5)
        self._dot_pen = QPen(QColor("#1b2a2f"), 1)
        self._dot_brush = QColor("#1b2a2f")

        self._aux_pen = QPen(QColor(AXLE_LINE_COLOR), 1.5, Qt.PenStyle.DashLine)
        self._aux_pen.setCapStyle(Qt.PenCapStyle.RoundCap)

        self._fit_pen = QPen(QColor(FIT_MARKER_COLOR), 2)
        self._fit_brush = QColor(FIT_MARKER_COLOR)

        self._rider_outline_pen = QPen(QColor(RIDER_OUTLINE_COLOR), 12.0)
        self._rider_outline_pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        self._rider_outline_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        self._rider_fill_brush = QColor(RIDER_FILL_COLOR)

        self._dim_pen = QPen(QColor(DIM_COLOR), 1.1)
        self._dim_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        self._dim_brush = QColor(DIM_COLOR)
        self._dim_text_brush = QColor(DIM_TEXT_COLOR)
        self._ground_pen = QPen(QColor(GROUND_COLOR), 1.2)
        self._dim_font = QFont("DejaVu Sans")
        self._dim_font.setPixelSize(22)

        self._detail_pen = QPen(QColor(DETAIL_COLOR), 1.2)
        self._detail_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        self._detail_brush = QColor(DETAIL_FILL)

        self._ghost_pen = QPen(QColor("#9a9588"), 2.4, Qt.PenStyle.DashLine)
        self._ghost_pen.setCapStyle(Qt.PenCapStyle.RoundCap)

        self._highlight_pen = QPen(QColor(HIGHLIGHT_COLOR), 2.4)
        self._highlight_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        self._highlight_brush = QColor(HIGHLIGHT_COLOR)
        self._highlight_text_brush = QColor(HIGHLIGHT_COLOR)

        self._wheel_radius_mm: float = 336.0
        self._geom: FrameGeometry | None = None
        self._fit: FitResult | None = None
        self._layers = Layers()
        self._ghost: FrameGeometry | None = None
        self._highlight: str | None = None
        self._user_zoomed = False

    # ------------------------------------------------------------ estado
    @property
    def layers(self) -> Layers:
        return self._layers

    @property
    def highlighted_attribute(self) -> str | None:
        return self._highlight

    def set_geometry(self, geom: FrameGeometry) -> None:
        """Atualiza a geometria e redesenha o canvas."""
        self._geom = geom
        self._wheel_radius_mm = geom.params.wheel_radius_mm
        self._redraw()

    def set_fit(self, fit: FitResult | None) -> None:
        """Atualiza os marcadores de bike fit (selim e guidão) e redesenha."""
        self._fit = fit
        self._redraw()

    def set_layers(self, layers: Layers) -> None:
        """Aplica o estado das camadas ligáveis/desligáveis."""
        self._layers = layers
        self._redraw()

    def set_show_dimensions(self, visible: bool) -> None:
        """Liga/desliga a camada de cotas no canvas."""
        self._layers = replace(self._layers, dimensions=bool(visible))
        self._redraw()

    @property
    def show_dimensions(self) -> bool:
        return self._layers.dimensions

    @property
    def ghost_geometry(self) -> FrameGeometry | None:
        return self._ghost

    def set_ghost_geometry(self, geom: FrameGeometry | None) -> None:
        """Sobrepõe um quadro fantasma tracejado (modo comparação)."""
        self._ghost = geom
        self._redraw()

    def set_highlight(self, attr: str | None) -> None:
        """Acende tubo/cota correspondente ao parâmetro focado no painel."""
        self._highlight = attr
        self._redraw()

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

    # ------------------------------------------------------------- desenho
    def _add(self, item, layer: str, highlighted: bool = False):
        item.setData(0, layer)
        if highlighted:
            item.setData(1, True)
        self._scene.addItem(item)
        return item

    def _redraw(self) -> None:
        if self._geom is None:
            return

        self._scene.clear()

        geom = self._geom
        layers = self._layers
        highlight = PARAM_HIGHLIGHTS.get(self._highlight or "")
        hl_tubes = set(highlight.tubes) if highlight else set()
        hl_dims = set(highlight.dimensions) if highlight else set()
        hl_angles = set(highlight.angles) if highlight else set()
        hl_wheels = bool(highlight and highlight.wheels)

        segs = segments(geom)
        # Pontos já em coordenadas de cena (Y para baixo: cena_y = -y_mm).
        pts: list[Point] = []

        # Linha imaginária paralela à direção/garfo passando pelo eixo dianteiro
        if layers.aux_line:
            axle_top, axle_bottom = axle_steering_line(geom)
            aux = QGraphicsLineItem(
                axle_top.x, -axle_top.y, axle_bottom.x, -axle_bottom.y
            )
            aux.setPen(self._aux_pen)
            self._add(aux, "aux_line")
            pts.extend(
                [
                    Point(axle_top.x, -axle_top.y),
                    Point(axle_bottom.x, -axle_bottom.y),
                ]
            )

        # Quadro fantasma (comparação), tracejado e alinhado pelo BB.
        if self._ghost is not None:
            for p1, p2 in segments(self._ghost).values():
                ghost_line = QGraphicsLineItem(p1.x, -p1.y, p2.x, -p2.y)
                ghost_line.setPen(self._ghost_pen)
                self._add(ghost_line, "ghost")
                pts.extend([Point(p1.x, -p1.y), Point(p2.x, -p2.y)])

        # Tubos com perfil: linha externa (contorno) + miolo claro.
        if layers.frame:
            for name, (p1, p2) in segs.items():
                width_mm = TUBE_WIDTHS_MM.get(name, 14.0)
                hl = name in hl_tubes
                outer_pen = QPen(
                    self._highlight_pen if hl else self._pen
                )
                if hl:
                    outer_pen.setWidthF(max(width_mm, 3.0) + 3.0)
                    outer_pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
                    outer_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                else:
                    outer_pen.setWidthF(width_mm)
                    outer_pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
                    outer_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                outer = QGraphicsLineItem(p1.x, -p1.y, p2.x, -p2.y)
                outer.setPen(outer_pen)
                self._add(outer, "frame", highlighted=hl)

                inner_pen = QPen(
                    QColor("#fffdf8"),
                    max(1.0, width_mm - 3.0),
                )
                inner_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                inner = QGraphicsLineItem(p1.x, -p1.y, p2.x, -p2.y)
                inner.setPen(inner_pen)
                self._add(inner, "frame", highlighted=hl)
                pts.extend([Point(p1.x, -p1.y), Point(p2.x, -p2.y)])

        # Rodas (círculos centrados nos eixos)
        if layers.wheels:
            radius = self._wheel_radius_mm
            wheel_pen = self._highlight_pen if hl_wheels else self._wheel_pen
            for axle in (geom.rear_axle, geom.front_axle):
                cy = -axle.y
                circle = QGraphicsEllipseItem(
                    axle.x - radius,
                    cy - radius,
                    2 * radius,
                    2 * radius,
                )
                circle.setPen(wheel_pen)
                circle.setBrush(Qt.BrushStyle.NoBrush)
                self._add(circle, "wheels", highlighted=hl_wheels)
                pts.extend(
                    [
                        Point(axle.x - radius, cy - radius),
                        Point(axle.x + radius, cy + radius),
                    ]
                )

        # Pontos principais
        if layers.frame:
            for p in (geom.bb, geom.rear_axle, geom.front_axle):
                r = 4 if p is geom.bb else 3
                dot = QGraphicsEllipseItem(p.x - r / 2, -p.y - r / 2, r, r)
                dot.setPen(self._dot_pen)
                dot.setBrush(self._dot_brush)
                self._add(dot, "frame")

        # Detalhes de fábrica (selim, guidão, pedivela, dropouts)
        if layers.details:
            details = build_details(geom, self._fit)
            for ln in details.lines:
                pen = QPen(self._detail_pen)
                pen.setWidthF(max(1.2, ln.width))
                pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                item = QGraphicsLineItem(ln.a.x, -ln.a.y, ln.b.x, -ln.b.y)
                item.setPen(pen)
                self._add(item, "details")
                pts.extend([Point(ln.a.x, -ln.a.y), Point(ln.b.x, -ln.b.y)])
            for ci in details.circles:
                pen = QPen(self._detail_pen)
                pen.setWidthF(max(1.0, ci.width))
                item = QGraphicsEllipseItem(
                    ci.center.x - ci.radius,
                    -ci.center.y - ci.radius,
                    2 * ci.radius,
                    2 * ci.radius,
                )
                item.setPen(pen)
                item.setBrush(
                    self._detail_brush if ci.fill else Qt.BrushStyle.NoBrush
                )
                self._add(item, "details")
                pts.extend(
                    [
                        Point(
                            ci.center.x - ci.radius,
                            -(ci.center.y + ci.radius),
                        ),
                        Point(
                            ci.center.x + ci.radius,
                            -(ci.center.y - ci.radius),
                        ),
                    ]
                )
            for poly in details.polygons:
                qp = QPolygonF(
                    [QPointF(pt.x, -pt.y) for pt in poly.points]
                )
                item = QGraphicsPolygonItem(qp)
                item.setPen(self._detail_pen)
                item.setBrush(
                    self._detail_brush if poly.fill else Qt.BrushStyle.NoBrush
                )
                self._add(item, "details")
                pts.extend(Point(pt.x, -pt.y) for pt in poly.points)

        # Silhueta 1:1 do ciclista (atrás do quadro): primeiro o contorno
        # grosso de todas as partes, depois o preenchimento sólido por cima.
        if layers.bikefit and self._fit is not None:
            silhouette = build_rider_silhouette(self._fit)
            polygons = [
                QPolygonF([QPointF(pt.x, -pt.y) for pt in part.points])
                for part in silhouette.parts
            ]
            for qp in polygons:
                outline = QGraphicsPolygonItem(qp)
                outline.setPen(self._rider_outline_pen)
                outline.setBrush(Qt.BrushStyle.NoBrush)
                outline.setZValue(-1)
                self._add(outline, "bikefit")
            for qp in polygons:
                fill = QGraphicsPolygonItem(qp)
                fill.setPen(Qt.PenStyle.NoPen)
                fill.setBrush(self._rider_fill_brush)
                fill.setZValue(-1)
                self._add(fill, "bikefit")
            for part in silhouette.parts:
                pts.extend(Point(pt.x, -pt.y) for pt in part.points)

            fit = self._fit
            for x_mm, y_mm in (
                (fit.saddle_x_mm, fit.saddle_y_mm),
                (fit.bar_x_mm, fit.bar_y_mm),
            ):
                r = 8.0
                marker = QGraphicsEllipseItem(
                    x_mm - r, -y_mm - r, 2 * r, 2 * r
                )
                marker.setPen(self._fit_pen)
                marker.setBrush(self._fit_brush)
                self._add(marker, "bikefit")
                pts.extend(
                    [Point(x_mm - r, -y_mm - r), Point(x_mm + r, -y_mm + r)]
                )

        # Cotas lineares, angulares e linha do solo.
        dims = build_dimensions(geom)
        if layers.ground:
            g1, g2 = dims.ground
            ground = QGraphicsLineItem(g1.x, -g1.y, g2.x, -g2.y)
            ground.setPen(self._ground_pen)
            self._add(ground, "ground")
            pts.extend([Point(g1.x, -g1.y), Point(g2.x, -g2.y)])

        if layers.dimensions:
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
                hl = dim.key in hl_dims
                pen = self._highlight_pen if hl else self._dim_pen
                brush = self._highlight_brush if hl else self._dim_brush
                text_brush = (
                    self._highlight_text_brush if hl else self._dim_text_brush
                )
                line = QGraphicsLineItem(a.x, -a.y, b.x, -b.y)
                line.setPen(pen)
                self._add(line, "dimensions", highlighted=hl)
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
                    p1 = Point(
                        base_x + nx * arrow_half, base_y + ny * arrow_half
                    )
                    p2 = Point(
                        base_x - nx * arrow_half, base_y - ny * arrow_half
                    )
                    poly = QGraphicsPolygonItem(
                        QPolygonF(
                            [
                                QPointF(tip.x, -tip.y),
                                QPointF(p1.x, -p1.y),
                                QPointF(p2.x, -p2.y),
                            ]
                        )
                    )
                    poly.setPen(QPen(brush))
                    poly.setBrush(brush)
                    self._add(poly, "dimensions", highlighted=hl)
                mid = Point(
                    a.x + dx * 0.5 + nx * 22.0,
                    a.y + dy * 0.5 + ny * 22.0,
                )
                text = QGraphicsSimpleTextItem(dim.text)
                text.setFont(self._dim_font)
                text.setBrush(text_brush)
                text.setTransformOriginPoint(text.boundingRect().center())
                text.setPos(
                    mid.x - text.boundingRect().width() / 2.0,
                    -mid.y - text.boundingRect().height() / 2.0,
                )
                self._add(text, "dimensions", highlighted=hl)
                pts.append(Point(mid.x, -mid.y))

            for angle in dims.angles:
                arc = arc_points(
                    angle.vertex,
                    angle.start_deg,
                    angle.end_deg,
                    angle.radius,
                )
                path = QPainterPath()
                path.moveTo(arc[0].x, -arc[0].y)
                for pt in arc[1:]:
                    path.lineTo(pt.x, -pt.y)
                hl = angle.key in hl_angles
                pen = self._highlight_pen if hl else self._dim_pen
                item = QGraphicsPathItem(path)
                item.setPen(pen)
                self._add(item, "dimensions", highlighted=hl)
                pts.extend(Point(pt.x, -pt.y) for pt in arc)
                mid_deg = math.radians(
                    (angle.start_deg + angle.end_deg) / 2.0
                )
                lx = angle.vertex.x + (angle.radius + 40.0) * math.cos(mid_deg)
                ly = angle.vertex.y + (angle.radius + 40.0) * math.sin(mid_deg)
                label = QGraphicsSimpleTextItem(angle.text)
                label.setFont(self._dim_font)
                label.setBrush(
                    self._highlight_text_brush if hl else self._dim_text_brush
                )
                label.setPos(
                    lx - label.boundingRect().width() / 2.0,
                    -ly - label.boundingRect().height() / 2.0,
                )
                self._add(label, "dimensions", highlighted=hl)
                pts.append(Point(lx, -ly))

        # Enquadra tudo que está visível com margem; refeito a cada resize.
        if not pts:
            pts = [Point(geom.bb.x, -geom.bb.y)]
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
