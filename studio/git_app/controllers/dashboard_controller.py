"""
controllers/dashboard_controller.py — Página inicial «Inicio».

Contenido dinámico (se reconstruye al entrar a la página), por eso se
construye en código y no en .ui: cifras del registro y del último análisis
de estado, mosaicos de las herramientas, repos que necesitan atención y
operaciones recientes, con las piezas comunes de gui_comun.widgets.tarjetas.
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QListWidgetItem, QPushButton, QVBoxLayout, QWidget

from git_app.controllers.base import PageController
from git_app.services.status_service import STATUS_CLEAN
from git_app.utils.icons import get_icon
from gui_comun.diseno import variante
from gui_comun.widgets.tarjetas import (Cifra, ListaConVacio, Mosaico, Tarjeta, encabezado, pagina_desplazable,
                                        rejilla_pareja, seccion)

# (título, para qué sirve, icono, página)
_HERRAMIENTAS = [
    ("Repositorios", "El registro de repos-config.yml y su estado", "repos", "repos"),
    ("Sincronizar", "pull → commit → push de los repos elegidos", "sync", "sync"),
    ("Clonar", "Trae tus repositorios de GitHub de una vez", "clone", "clone"),
    ("Reportes", "Informes de estado en Markdown, HTML o PDF", "reports", "reports"),
]


class DashboardController(PageController):
    def __init__(self, ctx):
        super().__init__(ctx)
        contenido = QWidget()
        root = QVBoxLayout(contenido)
        root.setSpacing(14)

        cabeza = QHBoxLayout()
        cabeza.addWidget(encabezado("Inicio", "Clonar, sincronizar y vigilar el estado de todos tus repositorios Git."), 1)
        btn_analyze = variante(QPushButton("Analizar estado"), "primario")
        btn_analyze.setCursor(Qt.PointingHandCursor)
        btn_analyze.clicked.connect(lambda: self.ctx.navigate("repos"))
        cabeza.addWidget(btn_analyze, 0, Qt.AlignTop)
        root.addLayout(cabeza)

        # ------------------------------------------------------------ cifras
        cifras = rejilla_pareja(4)
        self.cifra_total = Cifra("Registrados", detalle="Repos en repos-config.yml")
        self.cifra_limpios = Cifra("Sincronizados", detalle="Sin cambios ni commits pendientes")
        self.cifra_cambios = Cifra("Con cambios", detalle="Cambios locales sin confirmar o sin subir")
        self.cifra_detras = Cifra("Detrás de origin", detalle="Les falta un pull")
        for i, c in enumerate((self.cifra_total, self.cifra_limpios, self.cifra_cambios, self.cifra_detras)):
            cifras.addWidget(c, 0, i)
        root.addLayout(cifras)

        # ------------------------------------------------------ herramientas
        root.addSpacing(4)
        root.addWidget(seccion("Herramientas"))
        rejilla = rejilla_pareja(4)
        for i, (titulo, descripcion, icono, page_id) in enumerate(_HERRAMIENTAS):
            rejilla.addWidget(Mosaico(get_icon(icono), titulo, descripcion,
                                      lambda p=page_id: self.ctx.navigate(p)), 0, i)
        root.addLayout(rejilla)

        # --------------------------------------------- atención y actividad
        root.addSpacing(4)
        fila = QHBoxLayout()
        fila.setSpacing(12)
        self.attention = ListaConVacio("Analiza el estado para ver qué repos piden atención.")
        self.attention.lista.itemDoubleClicked.connect(lambda _item: self.ctx.navigate("repos"))
        self.ops = ListaConVacio("Todavía no hay operaciones.\nLo que hagan las herramientas aparecerá aquí.")
        for titulo, lista in (("Necesitan atención · doble clic para ir a Repositorios", self.attention),
                              ("Actividad reciente", self.ops)):
            tarjeta = Tarjeta(titulo)
            tarjeta.setMinimumHeight(240)
            tarjeta.cuerpo.addWidget(lista, 1)
            fila.addWidget(tarjeta, 1)
        root.addLayout(fila, 1)

        # alias de los nombres anteriores
        self.list_attention, self.list_ops = self.attention.lista, self.ops.lista
        self.widget = pagina_desplazable(contenido)
        self.refresh()

    # ------------------------------------------------------------- refresh
    def refresh(self) -> None:
        try:
            registrados = len(self.ctx.config.load().repos)
            self.cifra_total.poner(str(registrados))
        except Exception:   # un repos-config.yml ilegible no debe tumbar la portada
            self.cifra_total.poner("—", "No se pudo leer repos-config.yml")

        statuses = self.ctx.last_statuses
        if statuses:
            clean = sum(1 for s in statuses if s.status == STATUS_CLEAN)
            behind = sum(1 for s in statuses if s.behind > 0)
            self.cifra_limpios.poner(str(clean))
            self.cifra_cambios.poner(str(len(statuses) - clean))
            self.cifra_detras.poner(str(behind))
        else:
            for c in (self.cifra_limpios, self.cifra_cambios, self.cifra_detras):
                c.poner("—")

        self.list_attention.clear()
        for repo in statuses:
            if repo.status == STATUS_CLEAN:
                continue
            item = QListWidgetItem(get_icon("repos"), f"{repo.name}\n{repo.status} · {repo.changes_summary()}")
            item.setData(Qt.UserRole, repo.name)
            self.list_attention.addItem(item)
        if statuses and self.list_attention.count() == 0:
            self.attention.vacio.setText("Todos los repos están sincronizados ✓")
        self.attention.actualizar()

        self.list_ops.clear()
        for op in self.ctx.history.recent_operations(12):
            self.list_ops.addItem(f"{op['description']}\n{op['when']} · {op['module']}")
        self.ops.actualizar()
