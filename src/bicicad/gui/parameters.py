"""Painel de parâmetros de entrada da geometria."""

from __future__ import annotations

from PySide6.QtCore import QEvent, Signal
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

from ..geometry import (
    FRAME_PRESETS,
    PARAM_FIELDS,
    WHEEL_PRESETS,
    FrameParams,
    validate_params,
)


class ParametersPanel(QWidget):
    """Painel com spinboxes para editar parâmetros do quadro.

    As faixas vêm de ``PARAM_FIELDS`` e cada alteração é validada por
    ``validate_params``: se a combinação gerar uma geometria irreal, o valor
    é revertido ao último estado válido e um aviso é exibido. O seletor de
    roda usa presets ISO/ETRTO (diâmetro do aro + largura do pneu).
    """

    parameters_changed = Signal(object)
    parameter_focused = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)

        self._last_valid = FrameParams()
        self._updating = False

        layout = QVBoxLayout(self)

        model_group = QGroupBox("Modelo e roda")
        model_form = QFormLayout(model_group)
        model_form.setVerticalSpacing(8)

        self.category_combo = QComboBox()
        self.category_combo.setPlaceholderText("Personalizado")
        self.category_combo.setToolTip(
            "Modelo de geometria por categoria (estrada, gravel, MTB, pista, "
            "BMX, urbana, dobrável). Editar um valor volta para Personalizado."
        )
        for preset in FRAME_PRESETS:
            self.category_combo.addItem(f"{preset.label}", preset.key)
        self.category_combo.setMaximumWidth(230)
        self.category_combo.currentIndexChanged.connect(self._on_category_changed)
        model_form.addRow("Categoria / modelo", self.category_combo)

        self.wheel_combo = QComboBox()
        self.wheel_combo.setPlaceholderText("Personalizado")
        self.wheel_combo.setToolTip(
            "Tamanho de pneu ISO/ETRTO (aro x largura). "
            "Raio = diâmetro de assento do aro / 2 + largura do pneu."
        )
        for preset in WHEEL_PRESETS:
            self.wheel_combo.addItem(
                preset.label,
                preset.radius_mm,
            )
        self.wheel_combo.setMaximumWidth(230)
        self.wheel_combo.currentIndexChanged.connect(self._on_wheel_preset_changed)
        model_form.addRow("Roda (ISO/ETRTO)", self.wheel_combo)
        layout.addWidget(model_group)

        group = QGroupBox("Geometria do quadro (mm / graus)")
        form = QFormLayout(group)
        form.setVerticalSpacing(6)
        self.spins: dict[str, QDoubleSpinBox] = {}

        for field in PARAM_FIELDS:
            spin = QDoubleSpinBox()
            spin.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
            spin.setRange(field.min, field.max)
            spin.setSingleStep(field.step)
            spin.setDecimals(1)
            spin.setMaximumWidth(130)
            spin.setValue(field.default)
            spin.setToolTip(field.help)
            spin.setKeyboardTracking(False)
            spin.valueChanged.connect(self._emit_changed)
            spin.installEventFilter(self)
            self.spins[field.attr] = spin
            form.addRow(field.label, spin)

        group.setLayout(form)
        layout.addWidget(group)

        self.error_label = QLabel("")
        self.error_label.setWordWrap(True)
        self.error_label.setStyleSheet("color: #b00020;")
        self.error_label.setVisible(False)
        layout.addWidget(self.error_label)

        layout.addStretch()

        self._sync_wheel_combo(self._last_valid.wheel_radius_mm)
        self._sync_category_combo(self._last_valid)

    def eventFilter(self, obj, event) -> bool:  # noqa: N802 (API Qt)
        if event.type() == QEvent.Type.FocusIn:
            for attr, spin in self.spins.items():
                if spin is obj:
                    self.parameter_focused.emit(attr)
                    break
        return super().eventFilter(obj, event)

    def _sync_category_combo(self, params: FrameParams) -> None:
        index = -1
        for i, preset in enumerate(FRAME_PRESETS):
            if preset.params == params:
                index = i
                break
        self._updating = True
        try:
            self.category_combo.setCurrentIndex(index)
        finally:
            self._updating = False

    def _on_category_changed(self, index: int) -> None:
        if self._updating or index < 0:
            return
        preset = FRAME_PRESETS[index]
        self._updating = True
        try:
            for name, spin in self.spins.items():
                spin.setValue(getattr(preset.params, name))
        finally:
            self._updating = False
        self._emit_changed()

    def _sync_wheel_combo(self, radius_mm: float) -> None:
        index = -1
        for i, preset in enumerate(WHEEL_PRESETS):
            if abs(preset.radius_mm - radius_mm) < 0.05:
                index = i
                break
        self._updating = True
        try:
            self.wheel_combo.setCurrentIndex(index)
        finally:
            self._updating = False

    def _on_wheel_preset_changed(self, index: int) -> None:
        if self._updating or index < 0:
            return
        radius = float(self.wheel_combo.itemData(index))
        self.spins["wheel_radius_mm"].setValue(radius)

    def _emit_changed(self) -> None:
        if self._updating:
            return

        params = self.get_parameters()
        try:
            validate_params(params)
        except ValueError as exc:
            self.error_label.setText(str(exc))
            self.error_label.setVisible(True)
            self._restore_last_valid()
            return

        self._last_valid = params
        self.error_label.setText("")
        self.error_label.setVisible(False)
        self._sync_wheel_combo(params.wheel_radius_mm)
        self._sync_category_combo(params)
        self.parameters_changed.emit(params)

    def set_parameters(self, params: FrameParams) -> None:
        """Aplica um conjunto de parâmetros validado (abrir projeto)."""
        validate_params(params)
        self._updating = True
        try:
            for name, spin in self.spins.items():
                spin.setValue(getattr(params, name))
            self._last_valid = params
            self.error_label.setText("")
            self.error_label.setVisible(False)
            self._sync_wheel_combo(params.wheel_radius_mm)
            self._sync_category_combo(params)
        finally:
            self._updating = False
        self.parameters_changed.emit(params)

    def _restore_last_valid(self) -> None:
        self._updating = True
        try:
            for name, spin in self.spins.items():
                value = getattr(self._last_valid, name)
                if abs(spin.value() - value) > 1e-9:
                    spin.setValue(value)
        finally:
            self._updating = False
        self._sync_wheel_combo(self._last_valid.wheel_radius_mm)
        self._sync_category_combo(self._last_valid)

    def get_parameters(self) -> FrameParams:
        return FrameParams(**{name: spin.value() for name, spin in self.spins.items()})
