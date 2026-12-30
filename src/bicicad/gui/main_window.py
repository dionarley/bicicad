"""Janela principal do bicicad."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QStandardPaths, Qt
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QMainWindow,
    QMessageBox,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from ..geometry import FrameParams, calculate_geometry
from ..svg_export import SvgConfig, export_frame_svg
from .canvas import FrameCanvas
from .parameters import ParametersPanel


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()

        self.setWindowTitle("bicicad — CAD paramétrico para quadros de bicicleta")
        self.resize(1200, 800)

        self._params = FrameParams()
        self._geom = calculate_geometry(self._params)

        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        self._params_panel = ParametersPanel()
        self._params_panel.parameters_changed.connect(self._on_parameters_changed)

        self._canvas = FrameCanvas()
        self._canvas.set_geometry(self._geom)

        splitter.addWidget(self._params_panel)
        splitter.addWidget(self._canvas)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)

        root.addWidget(splitter)

        self._create_menu()

    def _create_menu(self) -> None:
        menu_bar = self.menuBar()

        file_menu = menu_bar.addMenu("&Arquivo")

        export_action = QAction("&Exportar SVG...", self)
        export_action.setShortcut(QKeySequence.StandardKey.Save)
        export_action.triggered.connect(self._export_svg)
        file_menu.addAction(export_action)

        file_menu.addSeparator()

        exit_action = QAction("&Sair", self)
        exit_action.setShortcut(QKeySequence.StandardKey.Quit)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        help_menu = menu_bar.addMenu("&Ajuda")
        about_action = QAction("&Sobre", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)

    def _on_parameters_changed(self, params: FrameParams) -> None:
        self._params = params
        self._geom = calculate_geometry(params)
        self._canvas.set_geometry(self._geom)

    def _export_svg(self) -> None:
        if self._geom is None:
            return

        default_name = "frame_side.svg"
        documents = QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.DocumentsLocation
        )
        default_path = Path(documents) / default_name

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Exportar SVG",
            str(default_path),
            "Scalable Vector Graphics (*.svg)",
        )

        if not path:
            return

        try:
            export_frame_svg(self._geom, path, SvgConfig())
            QMessageBox.information(
                self, "Exportação concluída", f"Arquivo salvo em:\n{path}"
            )
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(
                self, "Erro ao exportar", f"Não foi possível salvar o SVG:\n{exc}"
            )

    def _show_about(self) -> None:
        QMessageBox.about(
            self,
            "Sobre o bicicad",
            "bicicad — CAD paramétrico 2D para quadros de bicicleta\n\n"
            "Versão: 0.1.0 (MVP)\n"
            "Licença: MIT\n"
            "Criado do zero, sem depender do rattleCAD.\n",
        )
