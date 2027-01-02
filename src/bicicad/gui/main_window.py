"""Janela principal do bicicad — bancada de projeto de quadros."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QStandardPaths, Qt
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSplitter,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..bikefit import FitInput, FitResult, compute_bike_fit
from ..checks import check_build
from ..comparison import DiffRow, compare_frames
from ..dxf_export import export_frame_dxf
from ..geometry import (
    FrameGeometry,
    FrameParams,
    calculate_geometry,
    geometry_metrics,
)
from ..layers import Layers
from ..pdf_export import export_frame_pdf
from ..project import Project, load_project, save_project
from ..standards import FrameStandards
from ..svg_export import SvgConfig, export_frame_svg
from .bikefit_panel import BikeFitPanel
from .canvas import FrameCanvas
from .checks_panel import ChecksPanel
from .metrics_panel import MetricsPanel
from .parameters import ParametersPanel
from .standards_panel import StandardsPanel
from .theme import APP_STYLESHEET
from .view3d import View3D


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setStyleSheet(APP_STYLESHEET)

        self.setWindowTitle("bicicad — CAD paramétrico para quadros de bicicleta")
        self.resize(1320, 860)

        self._params = FrameParams()
        self._geom = calculate_geometry(self._params)
        self._fit: FitResult = compute_bike_fit(self._params, FitInput())
        self._standards = FrameStandards()
        self._ghost_params: FrameParams | None = None
        self._ghost_geom: FrameGeometry | None = None
        self._comparison_rows: list[DiffRow] = []
        self._comparison_name: str = ""

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(18, 12, 18, 14)
        root.setSpacing(12)

        root.addWidget(self._build_header())

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)

        # --- Coluna esquerda: ficha de especificação (rolável) ---
        self._params_panel = ParametersPanel()
        self._params_panel.parameters_changed.connect(self._on_parameters_changed)
        self._params_panel.parameter_focused.connect(self._on_parameter_focused)

        self._standards_panel = StandardsPanel()
        self._standards_panel.standards_changed.connect(self._on_standards_changed)

        self._bikefit_panel = BikeFitPanel()
        self._bikefit_panel.fit_changed.connect(self._on_fit_changed)

        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(10)
        left_layout.addWidget(self._params_panel)
        left_layout.addWidget(self._standards_panel)
        left_layout.addWidget(self._bikefit_panel)
        left_layout.addStretch()

        left_scroll = QScrollArea()
        left_scroll.setWidgetResizable(True)
        left_scroll.setWidget(left)
        left_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        left_scroll.setMinimumWidth(450)

        # --- Coluna direita: desenho técnico + folhas de dados ---
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(10)

        drawing_header = QHBoxLayout()
        self._drawing_title = QLabel("DESENHO TÉCNICO — VISTA LATERAL")
        self._drawing_title.setProperty("role", "muted")
        drawing_header.addWidget(self._drawing_title)
        drawing_header.addStretch()
        self._drawing_info = QLabel("")
        self._drawing_info.setProperty("role", "muted")
        drawing_header.addWidget(self._drawing_info)
        right_layout.addLayout(drawing_header)

        self._canvas = FrameCanvas()
        self._canvas.setMinimumHeight(360)
        self._view3d = View3D()
        self._view3d.setMinimumHeight(360)
        self._view_tabs = QTabWidget()
        self._view_tabs.addTab(self._canvas, "2D técnico")
        self._view_tabs.addTab(self._view3d, "3D")
        self._view_tabs.currentChanged.connect(self._on_view_tab_changed)
        right_layout.addWidget(self._view_tabs, stretch=3)

        data_splitter = QSplitter(Qt.Orientation.Horizontal)
        data_splitter.setChildrenCollapsible(False)
        self._metrics_panel = MetricsPanel()
        self._checks_panel = ChecksPanel()
        data_splitter.addWidget(self._metrics_panel)
        data_splitter.addWidget(self._checks_panel)
        data_splitter.setStretchFactor(0, 1)
        data_splitter.setStretchFactor(1, 1)
        right_layout.addWidget(data_splitter, stretch=2)

        splitter.addWidget(left_scroll)
        splitter.addWidget(right)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([450, 870])

        root.addWidget(splitter, stretch=1)

        self._create_menu()
        self._apply_initial_state()

    # ------------------------------------------------------------------ UI
    def _build_header(self) -> QWidget:
        header = QFrame()
        header.setObjectName("headerBar")
        layout = QHBoxLayout(header)
        layout.setContentsMargins(2, 4, 2, 10)
        layout.setSpacing(12)

        titles = QVBoxLayout()
        titles.setSpacing(0)
        brand = QLabel(
            "Bicicad <span style='color:#0f665e'>CAD</span>"
        )
        brand.setObjectName("brand")
        brand.setTextFormat(Qt.TextFormat.RichText)
        titles.addWidget(brand)
        subtitle = QLabel(
            "Projeto paramétrico de quadros · geometria, bike fit e verificação de montagem"
        )
        subtitle.setObjectName("subtitle")
        titles.addWidget(subtitle)
        layout.addLayout(titles)
        layout.addStretch()

        self._status_label = QLabel("Pronto")
        self._status_label.setObjectName("status")
        self._status_label.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        layout.addWidget(self._status_label)

        self._open_button = QPushButton("Abrir projeto")
        self._open_button.setProperty("role", "secondary")
        self._open_button.clicked.connect(self._open_project_dialog)
        layout.addWidget(self._open_button)

        self._save_button = QPushButton("Salvar projeto")
        self._save_button.setProperty("role", "secondary")
        self._save_button.clicked.connect(self._save_project_dialog)
        layout.addWidget(self._save_button)

        self._export_button = QPushButton("Exportar SVG")
        self._export_button.clicked.connect(self._export_svg)
        layout.addWidget(self._export_button)
        return header

    def _create_menu(self) -> None:
        menu_bar = self.menuBar()

        file_menu = menu_bar.addMenu("&Arquivo")

        open_action = QAction("&Abrir projeto...", self)
        open_action.setShortcut(QKeySequence.StandardKey.Open)
        open_action.triggered.connect(self._open_project_dialog)
        file_menu.addAction(open_action)

        save_action = QAction("&Salvar projeto como...", self)
        save_action.setShortcut(QKeySequence.StandardKey.Save)
        save_action.triggered.connect(self._save_project_dialog)
        file_menu.addAction(save_action)

        file_menu.addSeparator()

        export_action = QAction("Exportar SVG &técnico...", self)
        export_action.setShortcut(QKeySequence("Ctrl+E"))
        export_action.triggered.connect(lambda: self._export_svg(clean=False))
        file_menu.addAction(export_action)

        export_clean_action = QAction("Exportar SVG &limpo...", self)
        export_clean_action.triggered.connect(lambda: self._export_svg(clean=True))
        file_menu.addAction(export_clean_action)

        export_pdf_action = QAction("Exportar &PDF 1:1...", self)
        export_pdf_action.setShortcut(QKeySequence("Ctrl+P"))
        export_pdf_action.triggered.connect(self._export_pdf)
        file_menu.addAction(export_pdf_action)

        export_dxf_action = QAction("Exportar &DXF 1:1...", self)
        export_dxf_action.setShortcut(QKeySequence("Ctrl+D"))
        export_dxf_action.triggered.connect(self._export_dxf)
        file_menu.addAction(export_dxf_action)

        file_menu.addSeparator()

        exit_action = QAction("&Sair", self)
        exit_action.setShortcut(QKeySequence.StandardKey.Quit)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        view_menu = menu_bar.addMenu("E&xibir")

        zoom_in_action = QAction("Aumentar &zoom", self)
        zoom_in_action.setShortcuts([QKeySequence("+"), QKeySequence("Ctrl+=")])
        zoom_in_action.triggered.connect(lambda: self._canvas.zoom_in())
        view_menu.addAction(zoom_in_action)

        zoom_out_action = QAction("Diminuir &zoom", self)
        zoom_out_action.setShortcuts([QKeySequence("-"), QKeySequence("Ctrl+-")])
        zoom_out_action.triggered.connect(lambda: self._canvas.zoom_out())
        view_menu.addAction(zoom_out_action)

        fit_action = QAction("&Enquadrar tudo", self)
        fit_action.setShortcuts([QKeySequence("0"), QKeySequence("Ctrl+0")])
        fit_action.triggered.connect(self._canvas.fit_all)
        view_menu.addAction(fit_action)

        view_menu.addSeparator()

        layers_menu = view_menu.addMenu("&Camadas")
        layer_labels = (
            ("frame", "Quadro e tubos"),
            ("wheels", "Rodas"),
            ("details", "Detalhes (selim, guidão, pedivela, dropouts)"),
            ("bikefit", "Bike fit / manequim"),
            ("dimensions", "Cotas"),
            ("aux_line", "Linha auxiliar do eixo dianteiro"),
            ("ground", "Linha do solo"),
        )
        self._layer_actions: dict[str, QAction] = {}
        for key, label in layer_labels:
            action = QAction(label, self)
            action.setCheckable(True)
            action.setChecked(getattr(Layers(), key))
            action.toggled.connect(
                lambda checked, k=key: self._on_layer_toggled(k, checked)
            )
            if key == "dimensions":
                action.setShortcut(QKeySequence("D"))
                self._dims_action = action
            layers_menu.addAction(action)
            self._layer_actions[key] = action

        view_menu.addSeparator()

        compare_action = QAction("&Comparar com projeto...", self)
        compare_action.triggered.connect(self._compare_project_dialog)
        view_menu.addAction(compare_action)

        redraw_ghost = QAction("&Limpar comparação", self)
        redraw_ghost.triggered.connect(self.clear_comparison)
        view_menu.addAction(redraw_ghost)

        help_menu = menu_bar.addMenu("&Ajuda")
        about_action = QAction("&Sobre", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)

    # ------------------------------------------------------------- state
    def _on_view_tab_changed(self, index: int) -> None:
        if index == 1:
            self._drawing_title.setText("MODELO 3D — PERSPECTIVA PARAMÉTRICA")
        else:
            self._drawing_title.setText("DESENHO TÉCNICO — VISTA LATERAL")

    def _on_parameter_focused(self, attr: str) -> None:
        self._canvas.set_highlight(attr)

    def _on_layer_toggled(self, key: str, checked: bool) -> None:
        if key == "dimensions":
            self._canvas.set_show_dimensions(checked)
            return
        values = {
            name: action.isChecked()
            for name, action in self._layer_actions.items()
        }
        values[key] = checked
        self._canvas.set_layers(Layers(**values))

    def _apply_initial_state(self) -> None:
        self._canvas.set_geometry(self._geom)
        self._canvas.set_fit(self._fit)
        self._view3d.set_geometry(self._geom)
        self._view3d.set_fit(self._fit)
        self._metrics_panel.set_metrics(geometry_metrics(self._geom))
        self._checks_panel.set_checks(check_build(self._geom, self._fit))
        self._update_drawing_info()

    def _update_drawing_info(self) -> None:
        m = geometry_metrics(self._geom)
        self._drawing_info.setText(
            f"Reach {m.reach_mm:.0f} · Stack {m.stack_mm:.0f} · "
            f"Wheelbase {m.wheelbase_mm:.0f} mm"
        )

    def _on_parameters_changed(self, params: FrameParams) -> None:
        self._params = params
        self._geom = calculate_geometry(params)
        self._canvas.set_geometry(self._geom)
        self._view3d.set_geometry(self._geom)
        self._metrics_panel.set_metrics(geometry_metrics(self._geom))
        self._update_drawing_info()
        self._bikefit_panel.set_frame_params(params)
        self._update_checks()
        if self._ghost_params is not None:
            self._comparison_rows = compare_frames(params, self._ghost_params)

    def _on_fit_changed(self, fit: FitResult) -> None:
        self._fit = fit
        self._canvas.set_fit(fit)
        self._view3d.set_fit(fit)
        self._update_checks()

    def _on_standards_changed(self, standards: FrameStandards) -> None:
        self._standards = standards

    def _update_checks(self) -> None:
        if self._fit is None:
            self._checks_panel.set_checks(None)
            return
        self._checks_panel.set_checks(check_build(self._geom, self._fit))

    def _current_fit_input(self) -> FitInput:
        return self._bikefit_panel.get_fit_input()

    # ------------------------------------------------------------ project
    def _default_dir(self) -> Path:
        documents = QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.DocumentsLocation
        )
        return Path(documents)

    def save_project_to(self, path: str) -> None:
        """Salva o estado atual em ``path`` (sem diálogo)."""
        project = Project(
            params=self._params,
            fit=self._current_fit_input(),
            standards=self._standards,
        )
        save_project(project, path)
        self._status_label.setText(f"Projeto salvo: {Path(path).name}")

    def load_project_from(self, path: str) -> None:
        """Carrega um projeto de ``path`` e aplica aos painéis (sem diálogo)."""
        project = load_project(path)
        # Ordem: parâmetros primeiro (recalcula geometria/bike fit),
        # depois medidas do bike fit e padrões de montagem.
        self._params_panel.set_parameters(project.params)
        self._bikefit_panel.set_fit_input(project.fit)
        self._standards_panel.set_standards(project.standards)
        self._standards = project.standards
        self._status_label.setText(f"Projeto carregado: {Path(path).name}")

    def _save_project_dialog(self) -> None:
        default_path = self._default_dir() / "quadro.bicicad.json"
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Salvar projeto",
            str(default_path),
            "Projeto bicicad (*.bicicad.json *.json)",
        )
        if not path:
            return
        try:
            self.save_project_to(path)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(
                self,
                "Erro ao salvar",
                f"Não foi possível salvar o projeto:\n{exc}",
            )

    def _open_project_dialog(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Abrir projeto",
            str(self._default_dir()),
            "Projeto bicicad (*.bicicad.json *.json);;Todos os arquivos (*)",
        )
        if not path:
            return
        try:
            self.load_project_from(path)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(
                self,
                "Erro ao abrir",
                f"Não foi possível abrir o projeto:\n{exc}",
            )

    # --------------------------------------------------------------- SVG
    def _svg_config(self, clean: bool = False) -> SvgConfig:
        if not clean:
            return SvgConfig()
        return SvgConfig(
            show_dimensions=False,
            layers=Layers(
                frame=True,
                wheels=True,
                details=False,
                bikefit=False,
                dimensions=False,
                aux_line=False,
                ground=False,
            ),
        )

    # ------------------------------------------------------ comparison
    def set_ghost_params(
        self, params: FrameParams, source: str = "projeto"
    ) -> None:
        """Sobrepõe um quadro fantasma e calcula a tabela de diferenças."""
        ghost = calculate_geometry(params)
        self._ghost_params = params
        self._ghost_geom = ghost
        self._comparison_name = source
        self._comparison_rows = compare_frames(self._params, params)
        self._canvas.set_ghost_geometry(ghost)
        self._status_label.setText(f"Comparando com {source}")

    def clear_comparison(self) -> None:
        self._ghost_params = None
        self._ghost_geom = None
        self._comparison_rows = []
        self._comparison_name = ""
        self._canvas.set_ghost_geometry(None)
        self._status_label.setText("Comparação removida")

    def compare_with_project(self, path: str) -> Project:
        project = load_project(path)
        self.set_ghost_params(project.params, source=Path(path).name)
        return project

    def _compare_project_dialog(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Comparar com projeto",
            str(self._default_dir()),
            "Projeto bicicad (*.bicicad.json *.json);;Todos os arquivos (*)",
        )
        if not path:
            return
        try:
            self.compare_with_project(path)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(
                self,
                "Erro ao comparar",
                f"Não foi possível carregar o projeto:\n{exc}",
            )
            return
        self._show_comparison_dialog()

    def _show_comparison_dialog(self) -> None:
        dialog = QDialog(self)
        dialog.setWindowTitle(
            f"Comparação — atual × {self._comparison_name}"
        )
        layout = QVBoxLayout(dialog)
        table = QTableWidget(len(self._comparison_rows), 5, dialog)
        table.setHorizontalHeaderLabels(
            ["Cota", "Atual", "Comparado", "Diferença", "Unidade"]
        )
        for row, diff in enumerate(self._comparison_rows):
            values = (
                diff.label,
                f"{diff.base:.1f}",
                f"{diff.other:.1f}",
                f"{diff.delta:+.1f}",
                diff.unit,
            )
            for col, value in enumerate(values):
                table.setItem(row, col, QTableWidgetItem(value))
        table.resizeColumnsToContents()
        layout.addWidget(table)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        dialog.exec()

    # --------------------------------------------------------------- exports
    def export_svg_to(self, path: str, clean: bool = False) -> None:
        export_frame_svg(
            self._geom,
            path,
            self._svg_config(clean),
            fit=self._fit,
            ghost=self._ghost_geom,
        )
        kind = "SVG limpo" if clean else "SVG técnico"
        self._status_label.setText(f"{kind} exportado: {Path(path).name}")

    def export_pdf_to(self, path: str, clean: bool = False) -> None:
        export_frame_pdf(
            self._geom,
            path,
            self._svg_config(clean),
            fit=self._fit,
            ghost=self._ghost_geom,
        )
        kind = "PDF limpo" if clean else "PDF técnico 1:1"
        self._status_label.setText(f"{kind} exportado: {Path(path).name}")

    def export_dxf_to(self, path: str, clean: bool = False) -> None:
        layers = self._svg_config(clean).layers
        export_frame_dxf(
            self._geom,
            path,
            fit=self._fit,
            layers=layers,
            ghost=self._ghost_geom,
        )
        self._status_label.setText(f"DXF 1:1 exportado: {Path(path).name}")

    def _export_svg(self, clean: bool = False) -> None:
        if self._geom is None:
            return
        default_name = "frame_clean.svg" if clean else "frame_side.svg"
        default_path = self._default_dir() / default_name
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Exportar SVG limpo" if clean else "Exportar SVG técnico",
            str(default_path),
            "Scalable Vector Graphics (*.svg)",
        )
        if not path:
            return
        try:
            self.export_svg_to(path, clean=clean)
            QMessageBox.information(
                self, "Exportação concluída", f"Arquivo salvo em:\n{path}"
            )
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(
                self, "Erro ao exportar", f"Não foi possível salvar o SVG:\n{exc}"
            )

    def _export_pdf(self) -> None:
        if self._geom is None:
            return
        default_path = self._default_dir() / "frame_1to1.pdf"
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Exportar PDF 1:1",
            str(default_path),
            "Documento PDF (*.pdf)",
        )
        if not path:
            return
        try:
            self.export_pdf_to(path)
            QMessageBox.information(
                self, "Exportação concluída", f"Arquivo salvo em:\n{path}"
            )
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(
                self, "Erro ao exportar", f"Não foi possível salvar o PDF:\n{exc}"
            )

    def _export_dxf(self) -> None:
        if self._geom is None:
            return
        default_path = self._default_dir() / "frame_1to1.dxf"
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Exportar DXF 1:1",
            str(default_path),
            "AutoCAD DXF (*.dxf)",
        )
        if not path:
            return
        try:
            self.export_dxf_to(path)
            QMessageBox.information(
                self, "Exportação concluída", f"Arquivo salvo em:\n{path}"
            )
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(
                self, "Erro ao exportar", f"Não foi possível salvar o DXF:\n{exc}"
            )

    def _show_about(self) -> None:
        QMessageBox.about(
            self,
            "Sobre o bicicad",
            "bicicad — CAD paramétrico 2D para quadros de bicicleta\n\n"
            "Versão: 0.1.0 (MVP)\n"
            "Licença: MIT\n"
            "Criado do zero, sem depender do rattleCAD.",
        )
