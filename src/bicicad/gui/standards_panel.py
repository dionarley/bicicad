"""Painel de padrões de montagem: BB, eixos, freio e caixa de direção."""

from __future__ import annotations

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QComboBox, QFormLayout, QGroupBox, QVBoxLayout

from ..standards import (
    AXLE_FRONT_OPTIONS,
    AXLE_REAR_OPTIONS,
    BB_OPTIONS,
    BRAKE_OPTIONS,
    HEADSET_OPTIONS,
    FrameStandards,
    validate_standards,
)


class StandardsPanel(QGroupBox):
    """Combos dos padrões de montagem do quadro."""

    standards_changed = Signal(object)

    def __init__(self, parent=None) -> None:
        super().__init__("Padrões de montagem", parent)
        self._updating = False
        layout = QVBoxLayout(self)
        form = QFormLayout()
        form.setVerticalSpacing(6)
        self.combos: dict[str, QComboBox] = {}
        specs = (
            ("bb", "Movimento central", BB_OPTIONS),
            ("axle_rear", "Eixo traseiro", AXLE_REAR_OPTIONS),
            ("axle_front", "Eixo dianteiro", AXLE_FRONT_OPTIONS),
            ("brake", "Freio", BRAKE_OPTIONS),
            ("headset", "Caixa de direção", HEADSET_OPTIONS),
        )
        for attr, label, options in specs:
            combo = QComboBox()
            combo.setMaximumWidth(230)
            for option in options:
                combo.addItem(option.label, option.key)
            combo.setToolTip(option_note(options))
            combo.currentIndexChanged.connect(self._emit_changed)
            self.combos[attr] = combo
            form.addRow(label, combo)
        layout.addLayout(form)
        self.set_standards(FrameStandards())

    def get_standards(self) -> FrameStandards:
        return FrameStandards(
            **{attr: combo.currentData() for attr, combo in self.combos.items()}
        )

    def set_standards(self, standards: FrameStandards) -> None:
        validate_standards(standards)
        self._updating = True
        try:
            for attr, combo in self.combos.items():
                index = combo.findData(getattr(standards, attr))
                if index >= 0:
                    combo.setCurrentIndex(index)
        finally:
            self._updating = False

    def _emit_changed(self, *_args) -> None:
        if self._updating:
            return
        standards = self.get_standards()
        try:
            validate_standards(standards)
        except ValueError:
            return
        self.standards_changed.emit(standards)


def option_note(options) -> str:
    return "\n".join(
        f"{o.label}" + (f" — {o.note}" if o.note else "") for o in options
    )
