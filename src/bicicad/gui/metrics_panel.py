"""Cartão de cotas calculadas do quadro (data sheet)."""

from __future__ import annotations

from PySide6.QtWidgets import QGridLayout, QGroupBox, QLabel, QVBoxLayout, QWidget

from ..geometry import GeometryMetrics


class MetricsPanel(QGroupBox):
    """Mostra as cotas de catálogo calculadas a partir da geometria."""

    ROWS: tuple[tuple[str, str, str], ...] = (
        ("stack_mm", "Stack", "mm"),
        ("reach_mm", "Reach", "mm"),
        ("ett_mm", "Top tube efetivo (ETT)", "mm"),
        ("seat_tube_angle_virtual_deg", "Ângulo do selim virtual", "°"),
        ("top_tube_length_mm", "Tubo superior (real)", "mm"),
        ("top_tube_angle_deg", "Ângulo do tubo superior", "°"),
        ("wheelbase_mm", "Wheelbase", "mm"),
        ("front_center_mm", "Front center", "mm"),
        ("rear_center_mm", "Rear center (chainstay)", "mm"),
        ("bb_height_mm", "Altura do BB", "mm"),
        ("bb_drop_mm", "Queda do BB", "mm"),
        ("trail_mm", "Trail", "mm"),
        ("fork_effective_length_mm", "Garfo A-C efetivo", "mm"),
        ("standover_mm", "Standover", "mm"),
    )

    def __init__(self, parent=None) -> None:
        super().__init__("Cotas do quadro", parent)
        layout = QVBoxLayout(self)
        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(4)
        self._values: dict[str, QLabel] = {}
        for row, (attr, label, unit) in enumerate(self.ROWS):
            name = QLabel(label)
            name.setProperty("role", "muted")
            value = QLabel("—")
            value.setProperty("role", "value")
            grid.addWidget(name, row, 0)
            grid.addWidget(value, row, 1)
            unit_label = QLabel(unit)
            unit_label.setProperty("role", "muted")
            grid.addWidget(unit_label, row, 2)
            self._values[attr] = value
        layout.addLayout(grid)

    def set_metrics(self, metrics: GeometryMetrics | None) -> None:
        if metrics is None:
            for label in self._values.values():
                label.setText("—")
            return
        for attr, _label, _unit in self.ROWS:
            value = getattr(metrics, attr)
            decimals = 0 if attr in {
                "stack_mm",
                "reach_mm",
                "ett_mm",
                "top_tube_length_mm",
                "wheelbase_mm",
                "front_center_mm",
                "rear_center_mm",
                "bb_height_mm",
                "bb_drop_mm",
                "fork_effective_length_mm",
                "standover_mm",
            } else 1
            self._values[attr].setText(f"{value:.{decimals}f}")

    def value_text(self, attr: str) -> str:
        return self._values[attr].text()
