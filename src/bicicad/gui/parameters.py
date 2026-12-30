"""Painel de parâmetros de entrada da geometria."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QVBoxLayout,
    QWidget,
)

from ...geometry import FrameParams


class ParametersPanel(QWidget):
    """Painel com spinboxes para editar parâmetros do quadro."""

    parameters_changed = Signal(FrameParams)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)

        layout = QVBoxLayout(self)

        group = QGroupBox("Geometria do Quadro (mm / graus)")
        form = QFormLayout(group)

        self.spins: dict[str, QDoubleSpinBox] = {}

        fields: list[tuple[str, str, float, float, float, float]] = [
            # (label, attr, valor, min, max, passo)
            ("Ângulo canote de selim (°)", "seat_tube_angle_deg", 73.0, 60.0, 80.0, 0.5),
            ("Ângulo direção (°)", "head_tube_angle_deg", 72.5, 60.0, 80.0, 0.5),
            ("Comprimento canote (mm)", "seat_tube_length_mm", 520.0, 300.0, 700.0, 5.0),
            ("Comprimento direção (mm)", "head_tube_length_mm", 120.0, 50.0, 300.0, 5.0),
            ("Escória / chainstay (mm)", "chainstay_length_mm", 410.0, 350.0, 500.0, 5.0),
            ("Comprimento garfo (mm)", "fork_length_mm", 390.0, 300.0, 500.0, 5.0),
            ("Offset garfo (mm)", "fork_offset_mm", 50.0, 0.0, 100.0, 5.0),
            "Queda BB (mm)": ("bb_drop_mm", 70.0, 0.0, 150.0, 5.0),
            "Raio roda (mm)": ("wheel_radius_mm", 335.0, 250.0, 400.0, 5.0),
        ]

        for entry in fields:
            if isinstance(entry, tuple):
                label, attr, val, min_v, max_v, step = entry
            else:
                # fallback para dict-like
                continue

            spin = QDoubleSpinBox()
            spin.setRange(min_v, max_v)
            spin.setSingleStep(step)
            spin.setValue(val)
            spin.setDecimals(1)
            spin.valueChanged.connect(self._emit_changed)
            self.spins[attr] = spin
            form.addRow(label, spin)

        group.setLayout(form)
        layout.addWidget(group)

        btn_export = QWidget()  # placeholder
        layout.addStretch()

    def _emit_changed(self) -> None:
        params = FrameParams(**{name: spin.value() for name, spin in self.spins.items()})
        self.parameters_changed.emit(params)

    def get_parameters(self) -> FrameParams:
        return FrameParams(**{name: spin.value() for name, spin in self.spins.items()})
