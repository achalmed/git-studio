"""git_app/aplicacion.py — arma Git Studio: la aplicación (gui_comun.nucleo), los servicios, los controladores, el
registro de acciones (menú, barra, menú contextual, paleta, atajos) y carga `qml/Main.qml`.

Toda operación existe una sola vez, aquí, en `Acciones`; lo que necesita un diálogo lo pide a QML por
`Interfaz.pedir(nombre)`, y QML llama de vuelta a los controladores. Python no construye interfaz.
"""

from __future__ import annotations

import os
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
from git_app.controladores.espacio import Espacio
from git_app.controladores.informes import Informes
from git_app.controladores.operaciones import Operaciones
from git_app.controladores.repositorios import Repositorios
from git_app.services.config_service import ConfigService
from git_app.services.settings_service import SettingsService
from git_app.utils.paths import QML_DIR, RECURSOS_DIR, REPO

APP_ID = "git-studio"
NOMBRE = "Git Studio"
APP_VERSION = "3.0.0"
ORG_NAME = "EdisonAchalma"
APP_NAME = "GitStudio"            # el applicationName de QSettings de 1.x: las preferencias se conservan
DESCRIPCION = ("Un cliente de Git para muchos repositorios: el grafo de ramas y la diferencia lado a lado de cada commit, "
               "preparar por archivo y por trozo, ramas y etiquetas, conflictos lado a lado, y el estado de todos los "
               "repositorios del espacio de trabajo con lotes previsualizados (pull · commit · push), clonado desde "
               "GitHub e informes. Sus herramientas de terminal (sync.sh, status.sh y el clonador) siguen funcionando por su cuenta.")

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
    espacio = Espacio(repos, consola, tareas)
    acciones = Acciones()
    # 3.0: sin los conmutadores de paneles de VentanaStudio; F11 es pantalla completa (Ctrl+Mayús+F es Traer, como en Fork)
    acciones.estandar(NOMBRE, paneles=False, atajos={"ventana.pantalla_completa": "F11"})
    pedir = lambda nombre: (lambda *_: interfaz.pedir.emit(nombre, {}))

    def _carpeta_actual() -> str:
        return espacio.ruta if espacio.ruta and os.path.isdir(espacio.ruta) else ""

    def _quitar_consecuencias() -> str:
        nombres = repos.seleccion or ([repos.actual] if repos.actual else [])
        if not nombres:
            return "No hay ningún repositorio elegido."
        return ("Se quitan de repos-config.yml (dejan de analizarse y de sincronizarse); las carpetas y su historial no se "
                "tocan y se pueden volver a añadir: " + ", ".join(nombres) + ".")

    # --- Archivo
    acciones.registrar("archivo.anadir", "&Añadir repositorio…", "list-add", StandardKey.New, "Archivo", al_disparar=pedir("anadir"),
                       descripcion="Da de alta una carpeta del directorio base en repos-config.yml", operacion="escritura")
    acciones.registrar("archivo.descubrir", "&Buscar repositorios sin registrar…", "edit-find", "Ctrl+Alt+N", "Archivo",
                       al_disparar=lambda: (repos.descubrir(), interfaz.pedir.emit("descubrir", {})), operacion="lectura",
                       descripcion="Recorre el directorio base y lista los repositorios que no están en repos-config.yml; "
                                   "se registran solo los que marques")
    acciones.registrar("archivo.clonar", "&Clonar desde GitHub…", "download", "Ctrl+Shift+N", "Archivo", al_disparar=pedir("clonar"),
                       descripcion="Trae tus repositorios de GitHub (lista marcable) y los registra", operacion="escritura")
    acciones.registrar("archivo.dolphin", "Mostrar en &Dolphin", "folder-open", None, "Archivo",
                       al_disparar=lambda: _carpeta_actual() and app.escritorio.mostrarEnDolphin(_carpeta_actual()),
                       descripcion="Abre Dolphin con la carpeta del repositorio señalada", operacion="lectura")
    acciones.registrar("archivo.terminal", "Abrir &terminal aquí", "utilities-terminal-symbolic", "Shift+F4", "Archivo", al_disparar=repos.abrirTerminal,
                       descripcion="Abre una terminal en la carpeta del repositorio", operacion="lectura")
    # 2026-11-28: el archivo elegido, en la ventana de Positron que ya está abierta (nunca una nueva)
    acciones.registrar("archivo.editor", "Abrir en &Positron", "document-edit", "Ctrl+Shift+E", "Archivo",
                       al_disparar=espacio.abrirEnEditor, operacion="lectura",
                       descripcion="Abre el archivo elegido (en Cambios, en un commit o en un guardado) en la ventana de "
                                   "Positron ya abierta, en su primera línea cambiada")
    # --- Editar
    acciones.registrar("editar.filtrar", "&Buscar repositorio", "edit-find", StandardKey.Find, "Editar", al_disparar=pedir("filtrar"))
    acciones.registrar("editar.todo", "Seleccionar &todo (panorama)", "edit-select-all", StandardKey.SelectAll, "Editar", al_disparar=pedir("seleccionar_todo"))
    acciones.registrar("editar.invertir", "&Invertir selección (panorama)", "edit-select-invert", "Ctrl+Shift+A", "Editar", al_disparar=pedir("invertir_seleccion"))
    # --- Ver
    # 2026-11-18: el grafo es el centro (la forma de Fork): Historial es Ctrl+1 y Cambios Ctrl+2
    acciones.registrar("ver.historial", "&Historial", "view-history", "Ctrl+1", "Ver", al_disparar=pedir("pestana_historial"))
    acciones.registrar("ver.cambios", "&Cambios", "document-edit", "Ctrl+2", "Ver", al_disparar=pedir("pestana_cambios"))
    acciones.registrar("ver.ramas", "&Ramas y etiquetas", "vcs-branch", "Ctrl+3", "Ver", al_disparar=pedir("pestana_ramas"))
    acciones.registrar("ver.conflictos", "C&onflictos", "vcs-conflicting", "Ctrl+4", "Ver", al_disparar=pedir("pestana_conflictos"))
    acciones.registrar("ver.guardados", "&Guardados (stash)", "document-save", "Ctrl+5", "Ver", al_disparar=pedir("pestana_guardados"))
    acciones.registrar("ver.panorama", "&Panorama de todos", "view-list-details", "Ctrl+0", "Ver", al_disparar=pedir("panorama"),
                       descripcion="Todos los repositorios en una tabla, para operar por lotes")
    acciones.registrar("ver.informes", "&Informes", "view-list-text", None, "Ver", marcable=True, al_disparar=lambda marcada: pedir("informes")())
    acciones.registrar("ver.repositorios", "Panel de &repositorios", "view-sidetree", "F9", "Ver", marcable=True, marcada=True,
                       al_disparar=lambda marcada: pedir("repositorios")())
    acciones.registrar("ver.salida", "&Salida de git", "utilities-terminal", "F4", "Ver", marcable=True,
                       al_disparar=lambda marcada: pedir("salida")(), descripcion="La salida íntegra de cada orden y el registro")
    for clave, texto, marcada in (("rama", "&Rama", True), ("cambios", "&Cambios", True), ("ultimo", "Ú&ltimo commit", True),
                                  ("actividad", "&Actividad", True), ("ruta", "R&uta", False), ("remoto", "Re&moto", False)):
        acciones.registrar(f"ver.col.{clave}", texto, "", None, "Ver › Columnas del panorama", marcable=True, marcada=marcada)
    # --- Repositorio
    acciones.registrar("repo.analizar", "&Actualizar", "view-refresh", "F5", "Repositorio",
                       al_disparar=lambda: (espacio.recargar(), repos.analizar(), repos.descubrir()), operacion="lectura",
                       descripcion="Relee el repositorio abierto y el estado de todos (sin traer de los remotos) y busca los "
                                   "repositorios sin registrar")
    acciones.registrar("repo.traer", "&Traer (fetch)", "vcs-pull", "Ctrl+Shift+F", "Repositorio", al_disparar=espacio.traer,
                       operacion="preparacion", descripcion="git fetch --all --prune: qué hay de nuevo en los remotos, sin tocar el árbol")
    acciones.registrar("repo.obtener", "&Obtener cambios (pull)…", "download", "Ctrl+Shift+L", "Repositorio", al_disparar=pedir("obtener"),
                       operacion="preparacion", descripcion="Previsualiza y ejecuta git pull en el abierto, la selección o todos")
    acciones.registrar("repo.enviar", "&Enviar cambios (push)…", "vcs-push", "Ctrl+Shift+P", "Repositorio", al_disparar=pedir("enviar"),
                       operacion="preparacion", descripcion="Previsualiza y ejecuta git push (publica en los remotos)")
    acciones.registrar("repo.sincronizar", "&Sincronizar…", "folder-sync", "Ctrl+Shift+S", "Repositorio", al_disparar=pedir("sincronizar"),
                       operacion="preparacion", descripcion="pull · commit · push con previsualización del plan por repositorio")
    acciones.registrar("repo.confirmar", "&Confirmar (commit)", "vcs-commit", "Ctrl+Return", "Repositorio", habilitada=False,
                       al_disparar=pedir("confirmar"), operacion="escritura", descripcion="Confirma lo preparado con el mensaje escrito")
    acciones.registrar("repo.preparar_todo", "&Preparar todo", "list-add", None, "Repositorio", al_disparar=espacio.prepararTodo, operacion="escritura")
    acciones.registrar("repo.quitar_todo", "&Quitar todo del índice", "list-remove", None, "Repositorio", al_disparar=espacio.quitarTodo, operacion="escritura")
    acciones.registrar("repo.guardar", "&Guardar los cambios (stash)…", "document-save", None, "Repositorio", al_disparar=pedir("guardar_cambios"),
                       operacion="escritura", descripcion="Aparta lo no confirmado (git stash) y deja el árbol limpio; se aplica después desde Guardados")
    acciones.registrar("repo.autoria", "A&utoría del archivo (blame)…", "view-history", "Ctrl+Alt+B", "Repositorio", al_disparar=pedir("autoria"),
                       operacion="lectura", descripcion="Quién escribió cada línea del archivo elegido en Cambios, y en qué commit")
    acciones.registrar("conflicto.guardar", "Guardar el &resultado del conflicto", "document-save", StandardKey.Save, "Repositorio",
                       habilitada=False, al_disparar=pedir("guardar_conflicto"), operacion="escritura",
                       descripcion="Escribe en el archivo lo editado en la pestaña Conflictos")
    acciones.registrar("repo.remotos", "Administrar remo&tos…", "network-server", None, "Repositorio", al_disparar=pedir("remotos"))
    acciones.registrar("repo.configurar", "Configurar en el re&gistro…", "configure", None, "Repositorio", al_disparar=pedir("configurar"))
    acciones.registrar("repo.agrupar", "Poner en un g&rupo…", "folder-new", None, "Repositorio", al_disparar=pedir("agrupar"),
                       operacion="escritura", descripcion="El grupo del panel de repositorios para el elegido o la selección "
                                                         "(se guarda en repos-config.yml; los scripts lo ignoran)")
    acciones.registrar("repo.habilitar", "Activar o &desactivar", "dialog-ok-apply", None, "Repositorio", al_disparar=repos.alternarHabilitado,
                       operacion="escritura", descripcion="Un repositorio desactivado no entra en los lotes")
    acciones.registrar("repo.quitar", "Quitar del re&gistro…", "list-remove", None, "Repositorio", al_disparar=repos.quitarSeleccion,
                       operacion="escritura", confirmar=True, consecuencias=_quitar_consecuencias,
                       descripcion="Lo quita de repos-config.yml; la carpeta no se borra")
    # --- Rama
    acciones.registrar("rama.nueva", "&Nueva rama…", "vcs-branch", "Ctrl+Shift+B", "Rama", al_disparar=pedir("rama_nueva"), operacion="escritura")
    acciones.registrar("rama.etiqueta", "Nueva &etiqueta…", "tag", None, "Rama", al_disparar=pedir("etiqueta_nueva"), operacion="escritura")
    acciones.registrar("rama.cambiar", "&Cambiar de rama…", "vcs-branch", None, "Rama", al_disparar=pedir("pestana_ramas"))
    acciones.registrar("rama.abortar", "&Abortar la fusión o el cherry-pick…", "dialog-cancel", None, "Rama", habilitada=False, al_disparar=espacio.abortarFusion,
                       operacion="escritura", confirmar=True,
                       consecuencias=lambda: ("Se deshace el cherry-pick en curso: el árbol y el índice vuelven a como estaban antes de copiar el "
                                              "commit y lo resuelto hasta ahora se pierde (git cherry-pick --abort)."
                                              if espacio.estado.get("cherryPick") else
                                              "Se deshace la fusión en curso: el árbol y el índice vuelven a como estaban antes de fusionar y "
                                              "lo resuelto hasta ahora se pierde (git merge --abort)."))
    # --- Herramientas
    acciones.registrar("herr.informe", "&Informe de sincronización…", "view-list-details", None, "Herramientas", al_disparar=pedir("informes"),
                       descripcion="Genera un informe de estado (Markdown o CSV) y revisa los anteriores", operacion="escritura")
    acciones.registrar("herr.estadisticas", "&Estadísticas de actividad", "office-chart-line", None, "Herramientas", al_disparar=pedir("actividad"),
                       descripcion="Commits por repositorio en los últimos días", operacion="lectura")
    acciones.registrar("herr.sync_cli", "Ejecutar s&ync.sh (terminal)…", "utilities-terminal", None, "Herramientas", al_disparar=pedir("sincronizar_cli"),
                       descripcion="La herramienta original, con su salida íntegra", operacion="preparacion")
    acciones.registrar("herr.directorio_base", "Cambiar el &directorio base…", "folder", None, "Herramientas", al_disparar=pedir("directorio_base"))
    # --- Ayuda
    acciones.registrar("ayuda.manual", "&Manual de Git Studio", "help-contents", StandardKey.HelpContents, "Ayuda",
                       al_disparar=lambda: app.escritorio.abrirConAplicacion(str(REPO / "studio" / "README.md")))

    acciones.definir_menus([
        ("&Archivo", ["archivo.anadir", "archivo.descubrir", "archivo.clonar", "|", "archivo.dolphin", "archivo.terminal", "archivo.editor", "|", "app.salir"]),
        ("&Editar", ["editar.filtrar", "|", "editar.todo", "editar.invertir"]),
        ("&Ver", ["ver.historial", "ver.cambios", "ver.ramas", "ver.conflictos", "ver.guardados", "|", "ver.panorama", "ver.informes", "|",
                  "ver.repositorios", "ver.salida",
                  ("C&olumnas del panorama", ["ver.col.rama", "ver.col.cambios", "ver.col.ultimo", "ver.col.actividad", "ver.col.ruta", "ver.col.remoto"]),
                  "|", "ventana.pantalla_completa"]),
        ("&Repositorio", ["repo.analizar", "repo.traer", "repo.obtener", "repo.enviar", "repo.sincronizar", "|", "repo.confirmar",
                          "repo.preparar_todo", "repo.quitar_todo", "repo.guardar", "|", "repo.autoria", "conflicto.guardar", "|", "repo.remotos", "|", "repo.configurar", "repo.agrupar", "repo.habilitar", "repo.quitar"]),
        ("Ra&ma", ["rama.cambiar", "rama.nueva", "rama.etiqueta", "|", "rama.abortar"]),
        ("&Herramientas", ["ventana.paleta", "|", "herr.informe", "herr.estadisticas", "|", "herr.sync_cli", "herr.directorio_base"]),
        ("A&justes", ["app.ajustes"]),
        ("Ay&uda", ["ayuda.manual", "app.acerca"]),
    ])
    acciones.definir_barra(["repo.analizar", "repo.traer", "repo.obtener", "repo.enviar", "repo.sincronizar"])
    acciones.anadir_fuente(repos.entradas_paleta)

    # habilitar según el repo abierto
    def _estado_cambiado():
        hay = espacio.hayRepo
        acciones.habilitar("repo.confirmar", hay and espacio.cuantosCambios > 0 and espacio.conflictos.filas == 0)
        acciones.habilitar("rama.abortar", hay and bool(espacio.estado.get("fusion")))
        for n in ("archivo.dolphin", "archivo.terminal", "repo.traer", "repo.preparar_todo", "repo.quitar_todo", "repo.remotos",
                  "rama.nueva", "rama.etiqueta", "rama.cambiar", "ver.cambios", "ver.historial", "ver.ramas", "ver.guardados"):
            acciones.habilitar(n, hay)
        acciones.habilitar("repo.guardar", hay and espacio.cuantosCambios > 0 and espacio.conflictos.filas == 0)
        acciones.habilitar("archivo.editor", hay and espacio.hayEditor and bool(espacio.archivoEditor))
        acciones.habilitar("repo.autoria", hay and bool(espacio.diferencia.ruta) and not espacio.diferencia.nuevo)
        acciones.habilitar("conflicto.guardar", hay and espacio.conflictos.filas > 0)
        acciones.habilitar("ver.conflictos", hay and (espacio.conflictos.filas > 0 or bool(espacio.estado.get("fusion"))))
        for n in ("repo.configurar", "repo.agrupar", "repo.habilitar", "repo.quitar"):
            acciones.habilitar(n, bool(repos.actual) or bool(repos.seleccion))
    espacio.cambiado.connect(_estado_cambiado)
    espacio.diferencia.cambiada.connect(_estado_cambiado)
    espacio.archivoElegidoCambiado.connect(_estado_cambiado)
    app.app.aboutToQuit.connect(espacio.editor_conflictos.soltar)      # el vigía de inotify, dentro del bucle
    repos.actualCambiado.connect(_estado_cambiado)
    repos.seleccionCambiada.connect(_estado_cambiado)
    _estado_cambiado()

    piezas = dict(settings=settings, config=config, history=history, consola=consola, tareas=tareas, interfaz=interfaz,
                  repositorios=repos, espacio=espacio, operaciones=ops, clonado=clon, informes=informes, ajustes=ajustes, acciones=acciones)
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
    piezas = construir(app)
    app.exponer("descripcionStudio", DESCRIPCION)
    if "--smoke" not in argv:
        piezas["repositorios"].descubrir()       # 2026-11-10: el aviso del panel, ya al abrir (solo lee el disco)
    return app.ejecutar(QML_DIR / "Main.qml", humo="--smoke" in argv)
