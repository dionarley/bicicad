"""Cartão de verificações de montagem (folgas, toe overlap e orçamentos)."""

from __future__ import annotations

from PySide6.QtWidgets import QGridLayout, QGroupBox, QLabel, QVBoxLayout

from ..checks import BuildChecks, TIRE_CLEARANCE_MIN_MM


class ChecksPanel(QGroupBox):
    """Mostra as métricas de montagem e avisos de folga/orçamento."""

    ROWS: tuple[tuple[str, str], ...] = (
        ("tire_clearance_mm", "Folga lateral do pneu (mm)"),
        ("fork_crown_gap_mm", "Folga pneu–coroa do garfo (mm)"),
        ("toe_overlap_mm", "Toe overlap (mm)"),
        ("steerer_required_mm", "Tubo de direção necessário (mm)"),
        ("steerer_remaining_mm", "Sobra no tubo de direção (mm)"),
        ("seatpost_min_length_mm", "Canote total necessário (mm)"),
    )

    def __init__(self, parent=None) -> None:
        super().__init__("Verificações de montagem", parent)
        layout = QVBoxLayout(self)
        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(4)
        self._values: dict[str, QLabel] = {}
        for row, (attr, label) in enumerate(self.ROWS):
            name = QLabel(label)
            name.setProperty("role", "muted")
            value = QLabel("—")
            value.setProperty("role", "value")
            grid.addWidget(name, row, 0)
            grid.addWidget(value, row, 1)
            self._values[attr] = value
        layout.addLayout(grid)

        self._status_label = QLabel("—")
        self._status_label.setWordWrap(True)
        self._status_label.setProperty("role", "ok")
        layout.addWidget(self._status_label)

        self._warnings_label = QLabel("")
        self._warnings_label.setWordWrap(True)
        self._warnings_label.setProperty("role", "warn")
        layout.addWidget(self._warnings_label)

    def set_checks(self, checks: BuildChecks | None) -> None:
        if checks is None:
            for label in self._values.values():
                label.setText("—")
            self._status_label.setText("—")
            self._warnings_label.setText("")
            return
        for attr, _label in self.ROWS:
            self._values[attr].setText(f"{getattr(checks, attr):.1f}")
        # Destaca o menor valor de folga na linha de resumo.
        min_clear = min(checks.tire_clearance_mm, checks.fork_crown_gap_mm)
        if checks.warnings:
            self._status_label.setText(
                f"{len(checks.warnings)} aviso(s) — revise os itens abaixo"
            )
            self._status_label.setProperty("role", "warn")
        else:
            self._status_label.setText(
                f"Sem avisos — folga mínima de pneu {min_clear:.1f} mm "
                f"(mínimo {TIRE_CLEARANCE_MIN_MM:.0f} mm)"
            )
            self._status_label.setProperty("role", "ok")
        self._status_label.style().unpolish(self._status_label)
        self._status_label.style().polish(self._status_label)
        self._warnings_label.setText("\n".join(f"• {w}" for w in checks.warnings))

    def value_text(self, attr: str) -> str:
        return self._values[attr].text()

    @property
    def status_label(self) -> QLabel:
        return self._status_label

    @property
    def warnings_label(self) -> QLabel:
        return self._warnings_label
