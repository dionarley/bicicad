"""Painel de bike fit: medidas do ciclista e posição resultante de selim/guidão."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractSpinBox,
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
    RIDER_PRESETS,
    FitInput,
    FitResult,
    RiderPreset,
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
        self._updating = False

        layout = QVBoxLayout(self)
        form = QFormLayout()
        form.setVerticalSpacing(6)

        self._preset_combo = QComboBox()
        self._preset_combo.setMaximumWidth(300)
        self._preset_combo.setToolTip(
            "Preenche altura, entreperna, ombros e pé do ciclista; o restante "
            "do fit e os componentes da bicicleta não mudam."
        )
        self._preset_combo.addItem("Personalizado", None)
        for preset in RIDER_PRESETS:
            self._preset_combo.addItem(preset.label, preset.key)
        self._preset_combo.currentIndexChanged.connect(self._on_preset_selected)
        form.addRow("Preset de ciclista", self._preset_combo)

        for field in FIT_FIELDS:
            spin = QDoubleSpinBox()
            spin.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
            spin.setRange(field.min, field.max)
            spin.setSingleStep(field.step)
            spin.setDecimals(
                1 if field.step < 1 or field.default != int(field.default) else 0
            )
            spin.setValue(field.default)
            spin.setMaximumWidth(130)
            spin.setSuffix(" °" if field.attr.endswith("_deg") else " mm")
            spin.setToolTip(field.help)
            spin.valueChanged.connect(self._on_spin_changed)
            self._spins[field.attr] = spin
            form.addRow(field.label, spin)

        self._method_combo = QComboBox()
        self._method_combo.setMaximumWidth(230)
        self._method_combo.addItem("LeMond (0,883 × entreperna)", "lemond")
        self._method_combo.addItem("Regra dos 109%", "109")
        self._method_combo.currentIndexChanged.connect(self._recompute)
        form.addRow("Método", self._method_combo)

        self._style_combo = QComboBox()
        self._style_combo.setMaximumWidth(230)
        self._style_combo.addItem("Equilibrado", "balanced")
        self._style_combo.addItem("Força (pedivela +5 mm)", "power")
        self._style_combo.addItem("Cadência (pedivela -5 mm)", "cadence")
        self._style_combo.setToolTip(
            "Estilo de pedalada usado na sugestão de comprimento do pedivela."
        )
        self._style_combo.currentIndexChanged.connect(self._recompute)
        form.addRow("Estilo de pedalada", self._style_combo)
        layout.addLayout(form)

        self._result_label = QLabel()
        self._result_label.setObjectName("resultLabel")
        self._result_label.setWordWrap(True)
        self._result_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        layout.addWidget(self._result_label)

        self._warnings_label = QLabel()
        self._warnings_label.setObjectName("warningsLabel")
        self._warnings_label.setWordWrap(True)
        layout.addWidget(self._warnings_label)

        self._recompute()

    @property
    def spins(self) -> dict[str, QDoubleSpinBox]:
        return self._spins

    @property
    def preset_combo(self) -> QComboBox:
        return self._preset_combo

    @property
    def method_combo(self) -> QComboBox:
        return self._method_combo

    @property
    def style_combo(self) -> QComboBox:
        return self._style_combo

    @property
    def result_label(self) -> QLabel:
        return self._result_label

    @property
    def warnings_label(self) -> QLabel:
        return self._warnings_label

    def get_fit_input(self) -> FitInput:
        values = {attr: spin.value() for attr, spin in self._spins.items()}
        return FitInput(
            method=self._method_combo.currentData(),
            riding_style=self._style_combo.currentData(),
            **values,
        )

    def set_frame_params(self, params: FrameParams) -> None:
        self._frame = params
        self._recompute()

    def set_fit_input(self, fit: FitInput) -> None:
        """Aplica medidas do ciclista (abrir projeto) e recalcula."""
        self._updating = True
        try:
            for attr, spin in self._spins.items():
                spin.setValue(getattr(fit, attr))
            self._method_combo.setCurrentIndex(
                max(0, self._method_combo.findData(str(fit.method.value if hasattr(fit.method, "value") else fit.method)))
            )
            self._style_combo.setCurrentIndex(
                max(0, self._style_combo.findData(str(fit.riding_style.value if hasattr(fit.riding_style, "value") else fit.riding_style)))
            )
        finally:
            self._updating = False
        self._sync_preset_combo()
        self._recompute()

    def apply_preset(self, key: str) -> None:
        """Aplica um preset de ciclista (medidas do ciclista apenas)."""
        preset = next((p for p in RIDER_PRESETS if p.key == key), None)
        if preset is None:
            raise ValueError(f"preset de ciclista desconhecido: {key!r}")
        self._updating = True
        try:
            for attr in (
                "rider_height_mm",
                "inseam_mm",
                "shoulder_width_mm",
                "foot_length_mm",
            ):
                self._spins[attr].setValue(getattr(preset, attr))
            index = self._preset_combo.findData(key)
            if index >= 0:
                self._preset_combo.setCurrentIndex(index)
        finally:
            self._updating = False
        self._recompute()

    def _matching_preset(self) -> RiderPreset | None:
        current = self.get_fit_input()
        for preset in RIDER_PRESETS:
            if all(
                abs(getattr(current, attr) - getattr(preset, attr)) < 1e-6
                for attr in (
                    "rider_height_mm",
                    "inseam_mm",
                    "shoulder_width_mm",
                    "foot_length_mm",
                )
            ):
                return preset
        return None

    def _sync_preset_combo(self) -> None:
        preset = self._matching_preset()
        index = self._preset_combo.findData(preset.key) if preset else 0
        if index < 0:
            index = 0
        if self._preset_combo.currentIndex() != index:
            self._updating = True
            try:
                self._preset_combo.setCurrentIndex(index)
            finally:
                self._updating = False

    def _on_preset_selected(self, _index: int) -> None:
        if self._updating:
            return
        key = self._preset_combo.currentData()
        if key:
            self.apply_preset(key)

    def _on_spin_changed(self, *_args) -> None:
        if self._updating:
            return
        self._sync_preset_combo()
        self._recompute()

    def current_result(self) -> FitResult | None:
        try:
            return compute_bike_fit(self._frame, self.get_fit_input())
        except ValueError:
            return None

    def _recompute(self, *_args) -> None:
        if self._updating:
            return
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
            f"{res.saddle_to_bar_reach_mm:.1f} mm\n"
            f"Tronco: {res.torso_type} (razão {res.torso_ratio:.2f}) | "
            f"Pedivela sugerido: {res.recommended_crank_mm:.0f} mm | "
            f"Guidão sugerido: {res.recommended_bar_width_mm:.0f} mm\n"
            f"Joelho (3h): {res.knee_over_pedal_mm:+.0f} mm em relação ao eixo "
            f"do pedal | flexão no BDC: {res.knee_flexion_bdc_deg:.1f}°\n"
            f"Ombro: ângulo tronco–braço {res.shoulder_angle_deg:.1f}° "
            f"(referência ~90°)"
        )
        self._warnings_label.setText("\n".join(f"⚠ {w}" for w in res.warnings))
        self.fit_changed.emit(res)
