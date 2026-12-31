"""Painel de parâmetros de entrada da geometria."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from ..geometry import PARAM_FIELDS, FrameParams, validate_params


class ParametersPanel(QWidget):
    """Painel com spinboxes para editar parâmetros do quadro.

    As faixas vêm de ``PARAM_FIELDS`` e cada alteração é validada por
    ``validate_params``: se a combinação gerar uma geometria irreal, o valor
    é revertido ao último estado válido e um aviso é exibido.
    """

    parameters_changed = Signal(object)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)

        self._last_valid = FrameParams()
        self._updating = False

        layout = QVBoxLayout(self)

        group = QGroupBox("Geometria do Quadro (mm / graus)")
        form = QFormLayout(group)

        self.spins: dict[str, QDoubleSpinBox] = {}

        for field in PARAM_FIELDS:
            spin = QDoubleSpinBox()
            spin.setRange(field.min, field.max)
            spin.setSingleStep(field.step)
            spin.setDecimals(1)
            spin.setValue(field.default)
            spin.valueChanged.connect(self._emit_changed)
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

    def get_parameters(self) -> FrameParams:
        return FrameParams(**{name: spin.value() for name, spin in self.spins.items()})
