"""
git_app/main_window.py — Ventana principal de Git Studio.

Carga git_app/ui/mainwindow.ui (Qt Designer), construye la barra lateral de
navegación por funcionalidades, apila las páginas y acopla la Consola.
Mantiene vivo el registro de workers activos (evita que el recolector
destruya un QThread en ejecución).
"""

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import QApplication, QListWidgetItem, QMessageBox

from git_app.context import AppContext
from git_app.controllers.clone_controller import CloneController
from git_app.controllers.dashboard_controller import DashboardController
from git_app.controllers.repos_controller import ReposController
from git_app.controllers.reports_controller import ReportsController
from git_app.controllers.sync_controller import SyncController
from git_app.dialogs.preferences_dialog import PreferencesDialog
from git_app.services.config_service import ConfigService
from gui_comun.history_service import HistoryService
from git_app.services.settings_service import SettingsService
from git_app.utils.icons import get_icon, svg_icono
from git_app.utils.theming import apply_theme
from git_app.utils.ui_loader import load_ui
from gui_comun.theming import disenador_de
from gui_comun.widgets.console_dock import ConsoleDock
from gui_comun.widgets.marco import montar_studio

# Botones que llevan la acción principal de su página: van con el color del acento
_PRIMARIOS = {"repos": ("btnAnalyze",), "sync": ("btnSync",), "clone": ("btnClone",), "reports": ("btnGenerate",)}

APP_VERSION = "1.0.0"


class MainWindow:
    """Envoltorio sobre el QMainWindow definido en mainwindow.ui."""

    def __init__(self, settings: SettingsService):
        self.settings = settings
        self.history = HistoryService()
        self.ui = load_ui("mainwindow.ui")
        self.ui.setWindowIcon(get_icon("app"))

        # Consola acoplada abajo (transversal a todas las páginas)
        self.console = ConsoleDock(self.ui)
        self.ui.addDockWidget(Qt.BottomDockWidgetArea, self.console)

        self._workers: list = []
        self.context = AppContext(self.settings, ConfigService(),
                                  self.history, self)

        # ------------------------------------------------ páginas y sidebar
        self.controllers: dict[str, object] = {}
        self._page_order: list[str] = []
        pages = [
            ("dashboard", "Inicio", "dashboard", DashboardController),
            ("repos", "Repositorios", "repos", ReposController),
            ("sync", "Sincronizar", "sync", SyncController),
            ("clone", "Clonar", "clone", CloneController),
            ("reports", "Reportes", "reports", ReportsController),
        ]

        icon_size = self.settings.icon_size()
        self.ui.sidebar.setIconSize(QSize(icon_size, icon_size))
        for page_id, label, icon_name, controller_cls in pages:
            controller = controller_cls(self.context)
            self.controllers[page_id] = controller
            self._page_order.append(page_id)
            self.ui.stack.addWidget(controller.widget)
            item = QListWidgetItem(get_icon(icon_name), label)
            item.setSizeHint(QSize(0, 44))
            self.ui.sidebar.addItem(item)

        self.ui.sidebar.currentRowChanged.connect(self._on_page_changed)
        self.ui.sidebar.setCurrentRow(0)

        # ------------------------------------------- marco común (gui_comun)
        self._montar_marco()

        # ------------------------------------------------------------ menús
        self.ui.actionSalir.triggered.connect(self.ui.close)
        self.ui.actionPreferencias.triggered.connect(self._open_preferences)
        self.ui.actionConsola.toggled.connect(self.console.setVisible)
        self.console.visibilityChanged.connect(
            self.ui.actionConsola.setChecked)
        self.ui.actionAcercaDe.triggered.connect(self._about)

        self.ui.statusbar.showMessage("Listo", 3000)

    # ---------------------------------------------------------------- API
    def show(self) -> None:
        self.ui.show()

    def navigate(self, page_id: str) -> None:
        if page_id in self._page_order:
            self.ui.sidebar.setCurrentRow(self._page_order.index(page_id))

    def run_function_worker(self, worker, task_name: str) -> None:
        self.console.attach_function_worker(worker, task_name)
        self._track(worker)
        worker.start()

    def run_process_worker(self, worker, task_name: str) -> None:
        self.console.attach_process_worker(worker, task_name)
        self._track(worker)
        worker.start()

    def _track(self, worker) -> None:
        self._workers.append(worker)
        worker.finished.connect(lambda: self._untrack(worker))

    def _untrack(self, worker) -> None:
        if worker in self._workers:
            self._workers.remove(worker)

    # ------------------------------------------------------------- private
    def _montar_marco(self) -> None:
        """Barra lateral con marca, paleta (Ctrl+K), avisos y consola plegada hasta que se pida (gui_comun)."""
        app = QApplication.instance()
        disenador = disenador_de(app) or apply_theme(app, self.settings.theme())
        self.marco = montar_studio(
            self, nombre="Git Studio", subtitulo="Repositorios", logo_svg=svg_icono("repos"), disenador=disenador,
            primarios=_PRIMARIOS, peligro=("btnRemoveRepo", "btnDeleteReport"),
            herramientas={"repos": "Analizar el estado de los repositorios", "sync": "Sincronizar repositorios",
                          "clone": "Clonar desde GitHub", "reports": "Generar un reporte de estado"})

    def _on_page_changed(self, row: int) -> None:
        self.ui.stack.setCurrentIndex(row)
        page_id = self._page_order[row]
        controller = self.controllers.get(page_id)
        if controller and hasattr(controller, "refresh"):
            controller.refresh()

    def _open_preferences(self) -> None:
        dialog = PreferencesDialog(self.settings, parent=self.ui)
        if dialog.exec():
            self.console.log("ok", "Preferencias guardadas.")
            self.marco.avisar("Preferencias guardadas", "", "ok")

    def _about(self) -> None:
        QMessageBox.about(
            self.ui, "Acerca de Git Studio",
            f"<b>Git Studio</b> v{APP_VERSION}<br><br>"
            "Administración unificada de repositorios Git:<br>"
            "clonado desde GitHub, sincronización pull→commit→push, "
            "estado y reportes.<br><br>"
            "Los scripts originales son suites de <code>git-studio</code> y siguen "
            "siendo utilizables desde la línea de comandos.<br><br>"
            "Autor: Edison Achalma (@achalmed)")
