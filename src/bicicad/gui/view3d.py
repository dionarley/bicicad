"""Visualizador 3D paramétrico em perspectiva (Fase 1 do 3D).

Desenha a malha de ``bicicad.model3d`` com QPainter: projeção perspectiva,
câmera em órbita (arrastar), zoom (roda do mouse) e enquadramento (duplo
clique / tecla R ou 0). Não depende de Qt3D/QtQuick3D.
"""

from __future__ import annotations

import math

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QPushButton, QWidget

from ..bikefit import FitResult
from ..geometry import FrameGeometry
from ..model3d import Face3D, Model3D, build_model
from .theme import MUTED, PANEL

_FOV_DEG = 35.0
_AMBIENT = 0.42
_LIGHT_DIR = (-0.35, -0.75, 0.55)


def _normalize(v):
    length = math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2)
    if length < 1e-12:
        return (0.0, 0.0, 1.0)
    return (v[0] / length, v[1] / length, v[2] / length)


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


class _CachedFace:
    __slots__ = ("indices", "normal", "center", "rgb")

    def __init__(self, face: Face3D, vertices) -> None:
        a = vertices[face.indices[0]]
        b = vertices[face.indices[1]]
        c = vertices[face.indices[2]]
        n = _normalize(_cross(_sub(b, a), _sub(c, a)))
        self.normal = n
        self.center = (
            (a[0] + b[0] + c[0]) / 3.0,
            (a[1] + b[1] + c[1]) / 3.0,
            (a[2] + b[2] + c[2]) / 3.0,
        )
        color = QColor(face.color)
        self.rgb = (color.red(), color.green(), color.blue())
        self.indices = face.indices


class View3D(QWidget):
    """Widget interativo com projeção perspectiva do modelo 3D."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("view3d")
        self.setMinimumHeight(300)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(False)

        self._geom: FrameGeometry | None = None
        self._fit: FitResult | None = None
        self._show_rider = False
        self._model: Model3D | None = None
        self._faces: list[_CachedFace] = []
        self._target = (0.0, 0.0, 0.0)
        self._radius = 1000.0
        self._distance = 3600.0
        self._yaw_deg = -32.0
        self._pitch_deg = 14.0
        self._drag_last: QPoint | None = None

        self._light = _normalize(_LIGHT_DIR)
        self._hud_font = QFont("Carlito")
        self._hud_font.setPixelSize(11)

        self._rider_button = QPushButton("Ciclista", self)
        self._rider_button.setObjectName("view3dRiderButton")
        self._rider_button.setCheckable(True)
        self._rider_button.setChecked(self._show_rider)
        self._rider_button.setToolTip(
            "Mostrar ou ocultar o manequim 1:1 gerado do bike fit"
        )
        self._rider_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._rider_button.clicked.connect(self._on_rider_clicked)
        self._rider_button.setGeometry(12, 12, 92, 28)

    # ------------------------------------------------------------ estado
    @property
    def model(self) -> Model3D | None:
        return self._model

    @property
    def yaw_deg(self) -> float:
        return self._yaw_deg

    @property
    def pitch_deg(self) -> float:
        return self._pitch_deg

    @property
    def distance(self) -> float:
        return self._distance

    @property
    def show_rider(self) -> bool:
        return self._show_rider

    @property
    def rider_button(self) -> QPushButton:
        return self._rider_button

    def set_show_rider(self, show: bool) -> None:
        """Liga/desliga o ciclista 3D preservando órbita e enquadramento."""
        show = bool(show)
        if self._rider_button.isChecked() != show:
            self._rider_button.setChecked(show)
        if show == self._show_rider:
            return
        self._show_rider = show
        if self._geom is not None:
            self._rebuild(reset=False)
            self._distance = self._fit_distance()
        self.update()

    def _on_rider_clicked(self, checked: bool) -> None:
        self.set_show_rider(checked)

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._rider_button.move(12, 12)

    def set_geometry(self, geom: FrameGeometry) -> None:
        self._geom = geom
        self._rebuild(reset=True)

    def set_fit(self, fit: FitResult | None) -> None:
        self._fit = fit
        if self._geom is not None:
            self._rebuild(reset=False)
            # O bike fit altera selim/guidão e, com isso, os bounds: reenquadra
            # a distância mantendo o ângulo de órbita escolhido pelo usuário.
            self._distance = self._fit_distance()
            self.update()

    def _rebuild(self, reset: bool) -> None:
        if self._geom is None:
            return
        self._model = build_model(
            self._geom, self._fit, show_rider=self._show_rider
        )
        cached: list[_CachedFace] = []
        for face in self._model.faces:
            cached.append(_CachedFace(face, self._model.vertices))
        self._faces = cached
        low, high = self._model.bounds()
        self._target = (
            (low[0] + high[0]) / 2.0,
            (low[1] + high[1]) / 2.0,
            (low[2] + high[2]) / 2.0,
        )
        self._radius = (
            math.sqrt(
                (high[0] - low[0]) ** 2
                + (high[1] - low[1]) ** 2
                + (high[2] - low[2]) ** 2
            )
            / 2.0
        )
        if reset:
            self.reset_view()

    def _fit_distance(self) -> float:
        half_fov = math.radians(_FOV_DEG / 2.0)
        return max(500.0, self._radius / math.tan(half_fov) * 1.08)

    def reset_view(self) -> None:
        self._yaw_deg = -32.0
        self._pitch_deg = 14.0
        self._distance = self._fit_distance()
        self.update()

    def orbit(self, dx: float, dy: float) -> None:
        """Orbita a câmera (dx/dy em pixels)."""
        self._yaw_deg = (self._yaw_deg + dx * 0.55) % 360.0
        self._pitch_deg = max(-10.0, min(82.0, self._pitch_deg + dy * 0.45))
        self.update()

    def zoom(self, factor: float) -> None:
        """Aproxima (factor > 1) ou afasta (factor < 1)."""
        base = self._fit_distance()
        self._distance = max(base * 0.35, min(base * 2.5, self._distance / factor))
        self.update()

    # ------------------------------------------------------------ eventos
    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_last = event.position().toPoint()
            self.setFocus()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        if self._drag_last is not None:
            pos = event.position().toPoint()
            dx = pos.x() - self._drag_last.x()
            dy = pos.y() - self._drag_last.y()
            self._drag_last = pos
            self.orbit(dx, dy)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_last = None
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:  # noqa: N802
        self.reset_view()
        event.accept()

    def wheelEvent(self, event) -> None:  # noqa: N802
        delta = event.angleDelta().y()
        if delta > 0:
            self.zoom(1.12)
        elif delta < 0:
            self.zoom(1 / 1.12)
        event.accept()

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if event.key() in (Qt.Key.Key_R, Qt.Key.Key_0):
            self.reset_view()
            return
        if event.key() in (Qt.Key.Key_Plus, Qt.Key.Key_Equal):
            self.zoom(1.15)
            return
        if event.key() in (Qt.Key.Key_Minus, Qt.Key.Key_Underscore):
            self.zoom(1 / 1.15)
            return
        super().keyPressEvent(event)

    # ------------------------------------------------------------ pintura
    def _camera(self):
        yaw = math.radians(self._yaw_deg)
        pitch = math.radians(self._pitch_deg)
        direction = (
            math.sin(yaw) * math.cos(pitch),
            -math.cos(yaw) * math.cos(pitch),
            math.sin(pitch),
        )
        target = self._target
        cam = (
            target[0] + direction[0] * self._distance,
            target[1] + direction[1] * self._distance,
            target[2] + direction[2] * self._distance,
        )
        forward = _normalize(_sub(target, cam))
        right = _normalize(_cross(forward, (0.0, 0.0, 1.0)))
        up = _cross(right, forward)
        return cam, forward, right, up

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.fillRect(self.rect(), QColor(PANEL))

        if self._model is None or not self._faces:
            painter.setPen(QColor(MUTED))
            painter.setFont(self._hud_font)
            painter.drawText(
                self.rect(),
                Qt.AlignmentFlag.AlignCenter,
                "Sem geometria para exibir em 3D",
            )
            painter.end()
            return

        w = max(1, self.width())
        h = max(1, self.height())
        cam, forward, right, up = self._camera()
        focal = (min(w, h) * 0.5) / math.tan(math.radians(_FOV_DEG / 2.0))
        cx, cy = w / 2.0, h / 2.0
        near = 1.0

        projected: list[tuple[float, float, float] | None] = []
        for v in self._model.vertices:
            rel = _sub(v, cam)
            depth = _dot(rel, forward)
            if depth <= near:
                projected.append(None)
                continue
            sx = _dot(rel, right)
            sy = _dot(rel, up)
            projected.append(
                (cx + focal * sx / depth, cy - focal * sy / depth, depth)
            )

        draw_list = []
        for face in self._faces:
            view = _sub(cam, face.center)
            if _dot(face.normal, view) <= 0.0:
                continue
            points = []
            depth_sum = 0.0
            for idx in face.indices:
                p = projected[idx]
                if p is None:
                    points = []
                    break
                points.append(p)
                depth_sum += p[2]
            if not points:
                continue
            diffuse = max(0.0, _dot(face.normal, self._light))
            intensity = min(1.0, _AMBIENT + (1.0 - _AMBIENT) * diffuse)
            r, g, b = face.rgb
            color = QColor(
                min(255, int(r * intensity + 12)),
                min(255, int(g * intensity + 12)),
                min(255, int(b * intensity + 12)),
            )
            draw_list.append((depth_sum / len(points), points, color))

        draw_list.sort(key=lambda item: item[0], reverse=True)
        for _depth, points, color in draw_list:
            poly = QPolygonF([QPointF(p[0], p[1]) for p in points])
            pen = QPen(color.darker(112))
            pen.setWidthF(0.4)
            painter.setPen(pen)
            painter.setBrush(color)
            painter.drawPolygon(poly)

        # Moldura discreta e legenda de interação.
        painter.setPen(QPen(QColor("#d5d0c3")))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(self.rect().adjusted(0, 0, -1, -1))
        painter.setPen(QColor(MUTED))
        painter.setFont(self._hud_font)
        painter.drawText(
            self.rect().adjusted(10, 0, -10, -8),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom,
            "Arraste para orbitar · roda do mouse para zoom · duplo clique enquadra",
        )
        painter.end()
