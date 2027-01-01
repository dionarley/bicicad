"""Painel de bike fit: medidas do ciclista e posição resultante de selim/guidão."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from ..bikefit import (
    FIT_FIELDS,
    FitInput,
    FitResult,
    compute_bike_fit,
)
from ..geometry import FrameParams


class BikeFitPanel(QGroupBox):
    """Coleta medidas do ciclista e mostra o resultado do bike fit."""

    fit_changed = Signal(object)

    def __init__(self, parent=None) -> None:
        super().__init__("Bike fit", parent)
        self._frame = FrameParams()
        self._spins: dict[str, QDoubleSpinBox] = {}

        layout = QVBoxLayout(self)
        form = QFormLayout()
        for field in FIT_FIELDS:
            spin = QDoubleSpinBox()
            spin.setRange(field.min, field.max)
            spin.setSingleStep(field.step)
            spin.setDecimals(
                1 if field.step < 1 or field.default != int(field.default) else 0
            )
            spin.setValue(field.default)
            spin.setSuffix(" mm" if field.attr != "stem_angle_deg" else " °")
            spin.setToolTip(field.help)
            spin.valueChanged.connect(self._recompute)
            self._spins[field.attr] = spin
            form.addRow(field.label, spin)

        self._method_combo = QComboBox()
        self._method_combo.addItem("LeMond (0,883 × entreperna)", "lemond")
        self._method_combo.addItem("Regra dos 109%", "109")
        self._method_combo.currentIndexChanged.connect(self._recompute)
        form.addRow("Método", self._method_combo)
        layout.addLayout(form)

        self._result_label = QLabel()
        self._result_label.setWordWrap(True)
        layout.addWidget(self._result_label)

        self._warnings_label = QLabel()
        self._warnings_label.setWordWrap(True)
        self._warnings_label.setStyleSheet("color: #b45309;")
        layout.addWidget(self._warnings_label)

        self._recompute()

    @property
    def spins(self) -> dict[str, QDoubleSpinBox]:
        return self._spins

    @property
    def method_combo(self) -> QComboBox:
        return self._method_combo

    @property
    def result_label(self) -> QLabel:
        return self._result_label

    @property
    def warnings_label(self) -> QLabel:
        return self._warnings_label

    def get_fit_input(self) -> FitInput:
        values = {attr: spin.value() for attr, spin in self._spins.items()}
        return FitInput(method=self._method_combo.currentData(), **values)

    def set_frame_params(self, params: FrameParams) -> None:
        self._frame = params
        self._recompute()

    def current_result(self) -> FitResult | None:
        try:
            return compute_bike_fit(self._frame, self.get_fit_input())
        except ValueError:
            return None

    def _recompute(self, *_args) -> None:
        res = self.current_result()
        if res is None:
            self._result_label.setText("Bike fit indisponível para esta geometria.")
            self._warnings_label.setText("")
            return
        self._result_label.setText(
            f"Altura do selim: {res.saddle_height_mm:.1f} mm "
            f"(recuo {res.saddle_setback_mm:.1f} mm, canote exposto "
            f"{res.exposed_seatpost_mm:.1f} mm)\n"
            f"Guidão: {res.bar_y_mm:.1f} mm de altura, drop "
            f"{res.bar_drop_mm:.1f} mm, alcance selim–guidão "
            f"{res.saddle_to_bar_reach_mm:.1f} mm"
        )
        self._warnings_label.setText("\n".join(f"⚠ {w}" for w in res.warnings))
        self.fit_changed.emit(res)
