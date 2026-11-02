"""git_app/aplicacion.py — arma Git Studio: la aplicación (gui_comun.nucleo), los servicios, los controladores, el
registro de acciones (menú, barra, menú contextual, paleta, atajos) y carga `qml/Main.qml`.

Toda operación existe una sola vez, aquí, en `Acciones`; lo que necesita un diálogo lo pide a QML por
`Interfaz.pedir(nombre)`, y QML llama de vuelta a los controladores. Python no construye interfaz.
"""

from __future__ import annotations

import sys
from pathlib import Path

from gui_comun.acciones import Acciones, StandardKey
from gui_comun.consola import Consola
from gui_comun.history_service import HistoryService
from gui_comun.nucleo import Aplicacion
from gui_comun.qt import QObject, Signal, Slot
from gui_comun.tareas import Tareas

from git_app.controladores.ajustes import Ajustes
from git_app.controladores.clonado import Clonado
from git_app.controladores.informes import Informes
from git_app.controladores.operaciones import Operaciones
from git_app.controladores.repositorios import Repositorios
from git_app.services.config_service import ConfigService
from git_app.services.settings_service import SettingsService
from git_app.utils.paths import QML_DIR, RECURSOS_DIR, REPO

APP_ID = "git-studio"
NOMBRE = "Git Studio"
APP_VERSION = "2.0.0"
ORG_NAME = "EdisonAchalma"
APP_NAME = "GitStudio"            # el applicationName de QSettings de 1.x: las preferencias se conservan
DESCRIPCION = ("Clonar, sincronizar y vigilar los repositorios Git del espacio de trabajo: el estado de todos de un "
               "vistazo, pull · commit · push sobre la selección, clonado desde GitHub e informes. Sus herramientas de "
               "terminal (sync.sh, status.sh y el clonador) siguen funcionando por su cuenta.")

# el icono del lanzador: la única marca del studio (el acento, solo ahí)
ACENTO = "naranja"


def datos_lanzador() -> dict:
    return dict(app_id=APP_ID, nombre=NOMBRE, comentario="Clonar, sincronizar y vigilar tus repositorios Git",
                orden=["/usr/bin/python3", str(Path(__file__).resolve().parents[1] / "main.py")],
                logo_svg=(RECURSOS_DIR / "marca.svg").read_text(encoding="utf-8"), acento=ACENTO,
                categorias="Development;RevisionControl;", palabras="git;github;repositorios;sincronizar;clonar;")


class Interfaz(QObject):
    """Lo que Python pide a QML (abrir un diálogo, enfocar el filtro, cambiar de vista) y poco más."""

    pedir = Signal(str, "QVariantMap")      # nombre del diálogo o acción de interfaz, datos

    @Slot(str)
    def abrir(self, nombre: str) -> None:
        self.pedir.emit(nombre, {})


def construir(app: Aplicacion) -> dict:
    """Crea servicios, controladores y acciones, y los expone al QML. Devuelve lo creado (para las pruebas)."""
    settings = SettingsService()
    config = ConfigService()
    history = HistoryService()
    consola = Consola()
    tareas = Tareas(consola)
    interfaz = Interfaz()
    repos = Repositorios(settings, config, consola, tareas)
    ops = Operaciones(repos, history, consola, tareas)
    clon = Clonado(settings, repos, history, consola, tareas, ops)
    informes = Informes(settings, repos, history, consola, tareas)
    ajustes = Ajustes(settings)
    acciones = Acciones()
    acciones.estandar(NOMBRE)
    pedir = lambda nombre: (lambda *_: interfaz.pedir.emit(nombre, {}))

    # --- Archivo
    acciones.registrar("archivo.anadir", "&Añadir repositorio…", "list-add", StandardKey.New, "Archivo", al_disparar=pedir("anadir"),
                       descripcion="Da de alta una carpeta del directorio base en repos-config.yml")
    acciones.registrar("archivo.clonar", "&Clonar desde GitHub…", "download", "Ctrl+Shift+N", "Archivo", al_disparar=pedir("clonar"),
                       descripcion="Trae tus repositorios de GitHub (lista marcable) y los registra")
    acciones.registrar("archivo.dolphin", "Abrir en &Dolphin", "system-file-manager", None, "Archivo", al_disparar=repos.abrirCarpeta,
                       descripcion="Abre la carpeta del repositorio seleccionado en el gestor de archivos")
    acciones.registrar("archivo.terminal", "Abrir &terminal aquí", "utilities-terminal", "Shift+F4", "Archivo", al_disparar=repos.abrirTerminal,
                       descripcion="Abre una terminal en la carpeta del repositorio seleccionado")
    # --- Editar
    acciones.registrar("editar.filtrar", "&Filtrar repositorios", "edit-find", StandardKey.Find, "Editar", al_disparar=pedir("filtrar"))
    acciones.registrar("editar.todo", "Seleccionar &todo", "edit-select-all", StandardKey.SelectAll, "Editar", al_disparar=pedir("seleccionar_todo"))
    acciones.registrar("editar.invertir", "&Invertir selección", "edit-select-invert", "Ctrl+Shift+A", "Editar", al_disparar=pedir("invertir_seleccion"))
    # --- Ver › Columnas (marcables; QML las aplica)
    for clave, texto, marcada in (("rama", "&Rama", True), ("cambios", "&Cambios", True), ("ultimo", "Ú&ltimo commit", True),
                                  ("actividad", "&Actividad", True), ("ruta", "R&uta", False), ("remoto", "Re&moto", False)):
        acciones.registrar(f"ver.col.{clave}", texto, "", None, "Ver › Columnas", marcable=True, marcada=marcada)
    acciones.registrar("ver.informes", "Vista de &informes", "view-list-details", None, "Ver", marcable=True,
                       descripcion="La lista de informes en lugar de la tabla (Esc vuelve)")
    # --- Repositorio
    acciones.registrar("repo.analizar", "&Analizar estado", "view-refresh", StandardKey.Refresh, "Repositorio", al_disparar=repos.analizar,
                       descripcion="Vuelve a leer el estado de todos los repositorios")
    acciones.registrar("repo.obtener", "&Obtener cambios (pull)", "download", None, "Repositorio", al_disparar=ops.obtener,
                       descripcion="git pull en los seleccionados (o en todos los habilitados)")
    acciones.registrar("repo.enviar", "&Enviar cambios (push)", "upload-media", None, "Repositorio", al_disparar=ops.enviar,
                       descripcion="git push en los seleccionados (o en todos los habilitados)")
    acciones.registrar("repo.sincronizar", "&Sincronizar…", "folder-sync", "Ctrl+Shift+S", "Repositorio", al_disparar=pedir("sincronizar"),
                       descripcion="pull · commit · push de los seleccionados, con mensaje, solo verificar o sin pull")
    acciones.registrar("repo.confirmar", "&Confirmar cambios…", "vcs-commit", "Ctrl+Return", "Repositorio", habilitada=False,
                       al_disparar=pedir("confirmar"), descripcion="git add -A y git commit en el repositorio seleccionado")
    acciones.registrar("repo.cambios", "Consultar ca&mbios", "document-properties", None, "Repositorio", al_disparar=pedir("pestana_cambios"))
    acciones.registrar("repo.historial", "Revisar &historial", "view-history", None, "Repositorio", al_disparar=pedir("pestana_historial"))
    acciones.registrar("repo.ramas", "&Ramas y etiquetas", "vcs-branch", None, "Repositorio", al_disparar=pedir("pestana_ramas"))
    acciones.registrar("repo.cambiar_rama", "Cambiar de rama…", "vcs-branch", None, "Repositorio", al_disparar=pedir("rama"))
    acciones.registrar("repo.remotos", "Administrar remo&tos…", "network-server", None, "Repositorio", al_disparar=pedir("remotos"))
    acciones.registrar("repo.conflictos", "Resolver con&flictos…", "dialog-warning", None, "Repositorio", habilitada=False, al_disparar=pedir("conflictos"),
                       descripcion="Los archivos en conflicto del repositorio seleccionado")
    acciones.registrar("repo.configurar", "Configurar re&positorio…", "configure", None, "Repositorio", al_disparar=pedir("configurar"))
    acciones.registrar("repo.habilitar", "Activar o &desactivar", "dialog-ok-apply", None, "Repositorio", al_disparar=repos.alternarHabilitado,
                       descripcion="Un repositorio desactivado no entra en la sincronización")
    acciones.registrar("repo.quitar", "&Quitar de la lista", "list-remove", StandardKey.Delete, "Repositorio", al_disparar=pedir("quitar"),
                       descripcion="Lo quita de repos-config.yml; la carpeta no se borra")
    # --- Herramientas
    acciones.registrar("herr.informe", "&Informe de sincronización…", "view-list-details", None, "Herramientas", al_disparar=pedir("informes"),
                       descripcion="Genera un informe de estado (Markdown o CSV) y revisa los anteriores")
    acciones.registrar("herr.estadisticas", "&Estadísticas de actividad", "office-chart-line", None, "Herramientas", al_disparar=pedir("actividad"),
                       descripcion="Commits por repositorio en los últimos días")
    acciones.registrar("herr.sync_cli", "Ejecutar s&ync.sh (terminal)", "utilities-terminal", None, "Herramientas", al_disparar=pedir("sincronizar_cli"),
                       descripcion="La herramienta original, con su salida íntegra en el panel inferior")
    acciones.registrar("herr.directorio_base", "Cambiar el &directorio base…", "folder", None, "Herramientas", al_disparar=pedir("directorio_base"))
    # --- Ayuda
    acciones.registrar("ayuda.manual", "&Manual de Git Studio", "help-contents", StandardKey.HelpContents, "Ayuda",
                       al_disparar=lambda: __import__("subprocess").Popen(["xdg-open", str(REPO / "studio" / "README.md")]))

    acciones.definir_menus([
        ("&Archivo", ["archivo.anadir", "archivo.clonar", "|", "archivo.dolphin", "archivo.terminal", "|", "app.salir"]),
        ("&Editar", ["editar.filtrar", "|", "editar.todo", "editar.invertir"]),
        ("&Ver", ["ventana.navegacion", "ventana.detalles", "ventana.inferior", "|",
                  ("C&olumnas", ["ver.col.rama", "ver.col.cambios", "ver.col.ultimo", "ver.col.actividad", "ver.col.ruta", "ver.col.remoto"]),
                  "ver.informes", "|", "ventana.pantalla_completa"]),
        ("&Repositorio", ["repo.analizar", "repo.obtener", "repo.enviar", "repo.sincronizar", "|", "repo.confirmar", "repo.cambios",
                          "repo.historial", "repo.ramas", "|", "repo.cambiar_rama", "repo.remotos", "repo.conflictos", "|",
                          "repo.configurar", "repo.habilitar", "repo.quitar"]),
        ("&Herramientas", ["ventana.paleta", "|", "herr.informe", "herr.estadisticas", "|", "herr.sync_cli", "herr.directorio_base"]),
        ("A&justes", ["app.ajustes"]),
        ("Ay&uda", ["ayuda.manual", "app.acerca"]),
    ])
    acciones.definir_barra(["repo.analizar", "repo.obtener", "repo.enviar", "repo.sincronizar", "|", "repo.confirmar"])
    acciones.anadir_fuente(repos.entradas_paleta)

    # habilitar según el repo actual
    def _actual_cambiado():
        d = repos.detalles
        acciones.habilitar("repo.confirmar", bool(d) and repos.hayCambios and not repos.hayConflictos)
        acciones.habilitar("repo.conflictos", bool(d) and repos.hayConflictos)
        for n in ("archivo.dolphin", "archivo.terminal", "repo.cambiar_rama", "repo.remotos", "repo.configurar", "repo.cambios",
                  "repo.historial", "repo.ramas"):
            acciones.habilitar(n, bool(d))
    repos.actualCambiado.connect(_actual_cambiado)
    _actual_cambiado()

    piezas = dict(settings=settings, config=config, history=history, consola=consola, tareas=tareas, interfaz=interfaz,
                  repositorios=repos, operaciones=ops, clonado=clon, informes=informes, ajustes=ajustes, acciones=acciones)
    for nombre, objeto in piezas.items():
        app.exponer(nombre, objeto)
    app._piezas = piezas           # que vivan lo que la aplicación
    return piezas


def main(argv: list[str]) -> int:
    from gui_comun import lanzador
    atendido = lanzador.desde_main(argv, **datos_lanzador())         # --instalar-lanzador / --quitar-lanzador
    if atendido is not None:
        return atendido
    app = Aplicacion(APP_ID, NOMBRE, version=APP_VERSION, organizacion=ORG_NAME, nombre_ajustes=APP_NAME)
    construir(app)
    app.exponer("descripcionStudio", DESCRIPCION)
    return app.ejecutar(QML_DIR / "Main.qml", humo="--smoke" in argv)
