"""Launcher da interface gráfica do bicicad."""

from __future__ import annotations

import argparse
import os
import sys


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="bicicad-gui")
    parser.add_argument(
        "--smoke-test",
        action="store_true",
        help="Cria a janela em modo offscreen, imprime SMOKE_OK e sai",
    )
    args = parser.parse_args(argv)

    if args.smoke_test:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

    from PySide6.QtWidgets import QApplication

    from .gui.main_window import MainWindow

    app = QApplication([])
    app.setApplicationName("bicicad")
    app.setOrganizationName("bicicad")

    window = MainWindow()

    if args.smoke_test:
        app.processEvents()
        print("SMOKE_OK")
        return

    window.show()
    app.exec()


if __name__ == "__main__":
    main(sys.argv[1:])
