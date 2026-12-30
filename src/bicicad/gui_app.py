"""Launcher da interface gráfica do bicicad."""

from __future__ import annotations

from PySide6.QtWidgets import QApplication

from .gui.main_window import MainWindow


def main() -> None:
    app = QApplication([])
    app.setApplicationName("bicicad")
    app.setOrganizationName("bicicad")

    window = MainWindow()
    window.show()

    app.exec()
