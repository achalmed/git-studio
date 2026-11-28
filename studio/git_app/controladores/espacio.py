"""git_app/controladores/espacio.py — el espacio de trabajo de un repositorio (reingeniería 2026-11-02).

Lo que la ventana muestra del repositorio actual (`Repositorios.actual`), al estilo de Sublime Merge, Fork y GitKraken:
- **Cambios**: lo no preparado y lo preparado por separado; preparar, quitar y descartar por archivo y por trozo; la
  diferencia lado a lado del archivo elegido; el commit (resumen, descripción, «modificar el último»);
- **Historial**: el grafo de todas las ramas (carriles de `services/grafo.py`), un commit con sus archivos y su
  diferencia, o la comparación entre dos commits;
- **Ramas y etiquetas**: con su seguimiento (↑↓); cambiar, crear, fusionar, borrar; crear y borrar etiquetas;
- **Conflictos**: la versión nuestra y la suya, quedarse con una, editar el resultado aquí mismo (el `EditorTexto` de
  la base), marcar resuelto, abortar la fusión o el cherry-pick;
- **Guardados** (stash, 2026-11-03): guardar los cambios, ver cada guardado con sus archivos y su diferencia,
  aplicarlo (y quitarlo) o borrarlo; **cherry-pick** de un commit del historial; la **autoría** (blame) de un archivo;
  **preparar, quitar o descartar líneas sueltas** de un trozo (`gui_comun.diferencias.parche_de_lineas`).

Las lecturas van en una tarea silenciosa; las escrituras rápidas (preparar, quitar) en el acto; las que pueden tardar o
ejecutan ganchos (confirmar, cambiar de rama, fusionar, traer) como tareas con su estado (`operacion=`). Un fallo de git
se presenta como error (causa, recurso, acción, detalle). Ninguna llamada a git aquí: todo por `services/git_service`.
"""

from __future__ import annotations

import os
import time

from gui_comun import diferencias
from gui_comun import errores as _errores
from gui_comun.editor import ControladorEditor
from gui_comun.modelos import ModeloLista
from gui_comun.qt import QFileSystemWatcher, QObject, QTimer, Property, Signal, Slot

from git_app.services import editor_service, git_service, grafo, papelera

ROLES_ARCHIVO = ("ruta", "origen", "tipo", "conflicto", "preparado", "nombre", "carpeta")
ROLES_FILA = ("tipo", "trozo", "izqNum", "izq", "izqTipo", "derNum", "der", "derTipo", "izqLinea", "derLinea")
ROLES_GUARDADO = ("ref", "mensaje", "rama", "hace", "hash")
ROLES_AUTORIA = ("numero", "texto", "hash", "corto", "autor", "hace", "resumen")
ROLES_COMMIT = ("hash", "corto", "resumen", "autor", "hace", "refs", "columna", "segmentos", "colores", "carriles", "cabeza")
ROLES_RAMA = ("nombre", "tipo", "actual", "upstream", "adelante", "atras", "sinRemoto", "objeto", "asunto", "hace",
              "dias", "vencida")                      # 2026-11-18: días de una rama wip/… y si pasa de 7 (N 11.9)
ROLES_ARCHIVO_COMMIT = ("tipo", "ruta", "origen", "nombre", "carpeta", "anadidas", "quitadas")
LIMITE_HISTORIAL = 400


def _archivo(e: dict) -> dict:
    carpeta, _, nombre = e["ruta"].rpartition("/")
    return {"ruta": e["ruta"], "origen": e.get("origen", ""), "tipo": e["tipo"], "conflicto": e["conflicto"],
            "preparado": e["preparado"], "nombre": nombre, "carpeta": carpeta}



def _poner(modelo, filas: list[dict]) -> None:
    """2026-11-10: rehace la lista solo si cambió: una relectura igual no recrea las filas (la vista no parpadea ni
    pierde el desplazamiento, la fila actual ni el clic que estaba en curso)."""
    if modelo.todas() != filas:
        modelo.poner(filas)


class Diferencia(QObject):
    """La diferencia de un archivo, lista para la vista lado a lado (una para Cambios, otra para Historial)."""

    cambiada = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._filas = ModeloLista(ROLES_FILA, parent=self)
        self._d: dict = {"cabecera": [], "trozos": [], "filas": []}
        self._ruta = ""
        self._preparado = False
        self._nuevo = False

    filas = Property(QObject, lambda self: self._filas, constant=True)

    def poner(self, ruta: str, texto: str, preparado: bool = False, nuevo: bool = False) -> None:
        self._ruta, self._preparado, self._nuevo = ruta, preparado, nuevo
        self._d = diferencias.analizar(texto)
        self._filas.poner(self._d["filas"])
        self.cambiada.emit()

    def limpiar(self) -> None:
        self.poner("", "")

    def parche(self, indice: int) -> str:
        return diferencias.parche_de_trozo(self._d, indice)

    def parche_lineas(self, filas: list, inverso: bool) -> str:
        return diferencias.parche_de_lineas(self._d, {int(f) for f in filas}, inverso=inverso)

    def primera_linea(self) -> int:
        """La primera línea añadida o cambiada del lado nuevo (desde 1), para abrir el archivo ahí; 0 si no hay."""
        filas = [f for f in self._d["filas"] if f.get("tipo") != "trozo"]
        for f in filas:
            if f.get("derTipo") == "anadida" and f.get("derNum", 0) > 0:
                return int(f["derNum"])
        return next((int(f["derNum"]) for f in filas if f.get("derNum", 0) > 0), 0)

    @Property(str, notify=cambiada)
    def ruta(self) -> str:
        return self._ruta

    @Property(bool, notify=cambiada)
    def preparado(self) -> bool:
        return self._preparado

    @Property(bool, notify=cambiada)
    def nuevo(self) -> bool:
        return self._nuevo

    @Property(int, notify=cambiada)
    def trozos(self) -> int:
        return len(self._d["trozos"])

    @Property(int, notify=cambiada)
    def anadidas(self) -> int:
        return self._d.get("anadidas", 0)

    @Property(int, notify=cambiada)
    def quitadas(self) -> int:
        return self._d.get("quitadas", 0)

    @Property(bool, notify=cambiada)
    def binario(self) -> bool:
        return bool(self._d.get("binario"))

    @Property(bool, notify=cambiada)
    def recortado(self) -> bool:
        return bool(self._d.get("recortado"))

    @Property(bool, notify=cambiada)
    def vacia(self) -> bool:
        return not self._d["filas"]


class Espacio(QObject):
    cambiado = Signal()              # estado del repo (cabecera, contadores, fusión en curso)
    historialCambiado = Signal()
    commitCambiado = Signal()
    aviso = Signal(str, str)         # texto, tipo (informacion · positivo · aviso · error)
    confirmado = Signal()            # un commit hecho: la vista limpia el editor
    archivoElegidoCambiado = Signal()  # 2026-11-28: el último archivo elegido (Cambios, Historial, Guardados), para el editor

    def __init__(self, repositorios, consola, tareas, parent=None):
        super().__init__(parent)
        self.repos, self.consola, self.tareas = repositorios, consola, tareas
        self._ruta = ""
        self._nombre = ""
        self._estado: dict = {}
        self._no_preparados = ModeloLista(ROLES_ARCHIVO, parent=self)
        self._preparados = ModeloLista(ROLES_ARCHIVO, parent=self)
        self._conflictos = ModeloLista(ROLES_ARCHIVO, parent=self)
        self._historial = ModeloLista(ROLES_COMMIT, parent=self)
        self._archivos_commit = ModeloLista(ROLES_ARCHIVO_COMMIT, parent=self)
        self._ramas = ModeloLista(ROLES_RAMA, parent=self)
        self._diff = Diferencia(self)
        self._diff_commit = Diferencia(self)
        self._guardados = ModeloLista(ROLES_GUARDADO, parent=self)
        self._archivos_guardado = ModeloLista(("tipo", "ruta", "origen", "nombre", "carpeta"), parent=self)
        self._diff_guardado = Diferencia(self)
        self._guardado = ""
        self._autoria = ModeloLista(ROLES_AUTORIA, parent=self)
        self._autoria_ruta = ""
        self.editor_conflictos = ControladorEditor(consola)      # el resultado de un conflicto, editable aquí
        self._commit: dict = {}
        self._comparar = ""
        self._elegido: Diferencia | None = None     # la diferencia del último archivo que se eligió a mano
        self._limite = LIMITE_HISTORIAL
        self._cargado_en = 0.0
        self._vigilante = QFileSystemWatcher(self)
        self._pendiente = QTimer(self)
        self._pendiente.setSingleShot(True)
        self._pendiente.setInterval(400)
        self._pendiente.timeout.connect(self.recargar)
        self._vigilante.fileChanged.connect(lambda *_: self._pendiente.start())
        self._vigilante.directoryChanged.connect(lambda *_: self._pendiente.start())
        repositorios.actualCambiado.connect(self._actual_cambiado)

    noPreparados = Property(QObject, lambda self: self._no_preparados, constant=True)
    preparados = Property(QObject, lambda self: self._preparados, constant=True)
    conflictos = Property(QObject, lambda self: self._conflictos, constant=True)
    historial = Property(QObject, lambda self: self._historial, constant=True)
    archivosCommit = Property(QObject, lambda self: self._archivos_commit, constant=True)
    ramas = Property(QObject, lambda self: self._ramas, constant=True)
    diferencia = Property(QObject, lambda self: self._diff, constant=True)
    diferenciaCommit = Property(QObject, lambda self: self._diff_commit, constant=True)

    # ------------------------------------------------------------------ estado
    def _actual_cambiado(self) -> None:
        nombre = self.repos.actual
        ruta = self.repos.config.repo_path(nombre) if nombre else ""
        if ruta == self._ruta:
            return
        self._ruta, self._nombre = ruta, nombre
        self._commit, self._comparar = {}, ""
        self._diff.limpiar()
        self._diff_commit.limpiar()
        self._archivos_commit.poner([])
        self._marcar(None)
        self._vigilar()
        self.recargar()
        self.commitCambiado.emit()

    def _vigilar(self) -> None:
        for lista in (self._vigilante.files(), self._vigilante.directories()):
            if lista:
                self._vigilante.removePaths(lista)
        if self._ruta and os.path.isdir(os.path.join(self._ruta, ".git")):
            git = os.path.join(self._ruta, ".git")
            rutas = [os.path.join(git, n) for n in ("index", "HEAD", "MERGE_HEAD") if os.path.exists(os.path.join(git, n))]
            rutas += [d for d in (git, os.path.join(git, "refs", "heads")) if os.path.isdir(d)]
            self._vigilante.addPaths(rutas)

    @Property(bool, notify=cambiado)
    def hayRepo(self) -> bool:
        return bool(self._ruta) and git_service.is_repo(self._ruta)

    @Property(str, notify=cambiado)
    def nombre(self) -> str:
        return self._nombre

    @Property(str, notify=cambiado)
    def ruta(self) -> str:
        return self._ruta

    @Property(str, notify=cambiado)
    def rutaCorta(self) -> str:
        """La ruta con `~` en vez de la carpeta personal (lo que se muestra; la ruta entera, en la ayuda)."""
        casa = os.path.expanduser("~")
        return "~" + self._ruta[len(casa):] if self._ruta.startswith(casa + os.sep) else self._ruta

    @Property("QVariantMap", notify=cambiado)
    def estado(self) -> dict:
        """rama, upstream, adelante, atras, fusion (bool), nuestra, suya, sinCommits."""
        return dict(self._estado)

    @Property("QVariantList", notify=cambiado)
    def rutasConflicto(self) -> list:
        return [a["ruta"] for a in self._conflictos.todas()]

    @Property(int, notify=cambiado)
    def cuantosCambios(self) -> int:
        return self._no_preparados.filas + self._preparados.filas + self._conflictos.filas

    @Slot()
    def recargar(self) -> None:
        """Vuelve a leer el estado, los cambios, las ramas y el historial del repo actual (en segundo plano)."""
        ruta = self._ruta
        if not ruta or not git_service.is_repo(ruta):
            for m in (self._no_preparados, self._preparados, self._conflictos, self._historial, self._ramas):
                m.poner([])
            self._estado = {}
            self.cambiado.emit()
            self.historialCambiado.emit()
            return
        limite = self._limite

        def trabajo(progress_cb=None, cancel_cb=None, message_cb=None):
            entradas = git_service.status_entries(ruta)
            rama = git_service.current_branch(ruta)
            upstream = git_service.upstream_of(ruta, rama) if rama else ""
            ramas = git_service.branches_detail(ruta)
            wip = {w["rama"]: w for w in git_service.wip_branches(ruta)}
            for r in ramas:
                w = wip.get(r["nombre"]) if r["tipo"] == "local" else None
                r["dias"], r["vencida"] = (w["dias"], w["vencida"]) if w else (-1, False)
            actual = next((r for r in ramas if r["actual"]), {})
            fusion = git_service.merge_in_progress(ruta)
            cabezas = git_service.merge_heads(ruta) if fusion else {}
            commits = grafo.carriles(git_service.graph_log(ruta, limite))
            guardados = git_service.stash_list(ruta)
            return dict(guardados=guardados, entradas=entradas, rama=rama or "(HEAD separada)", upstream=upstream, ramas=ramas,
                        adelante=actual.get("adelante", 0), atras=actual.get("atras", 0), fusion=fusion,
                        cabezas=cabezas, commits=commits, sin_commits=not git_service.has_head(ruta))

        self.tareas.funcion(f"Leyendo {self._nombre}", trabajo, silenciosa=True,
                            al_terminar=lambda d, r=ruta: self._listo(r, d))

    def _listo(self, ruta: str, d: dict) -> None:
        if ruta != self._ruta:
            return
        entradas = d["entradas"]
        _poner(self._no_preparados, [_archivo(e) for e in entradas if not e["preparado"] and not e["conflicto"]])
        _poner(self._preparados, [_archivo(e) for e in entradas if e["preparado"]])
        _poner(self._conflictos, [_archivo(e) for e in entradas if e["conflicto"]])
        _poner(self._ramas, d["ramas"])
        _poner(self._guardados, d.get("guardados", []))
        if self._guardado and not any(g["ref"] == self._guardado for g in d.get("guardados", [])):
            self.elegirGuardado("")
        _poner(self._historial, [{"hash": c["hash"], "corto": c["corto"], "resumen": c["resumen"], "autor": c["autor"],
                                "hace": git_service.relativo(c["marca"]), "refs": c["refs"], "columna": c["columna"],
                                "segmentos": c["segmentos"], "colores": c["colores"], "carriles": c["carriles"],
                                "cabeza": any(r.startswith("HEAD") for r in c["refs"])} for c in d["commits"]])
        self._estado = {"rama": d["rama"], "upstream": d["upstream"], "adelante": d["adelante"], "atras": d["atras"],
                        "fusion": d["fusion"], "nuestra": d["cabezas"].get("nuestra", ""), "suya": d["cabezas"].get("suya", ""),
                        "cherryPick": d["cabezas"].get("tipo") == "cherry-pick", "guardados": len(d.get("guardados", [])),
                        "sinCommits": d["sin_commits"], "commits": len(d["commits"]),
                        "masHistorial": len(d["commits"]) >= self._limite,
                        "wipVencidas": [r["nombre"] for r in d["ramas"] if r.get("vencida")]}
        self._cargado_en = time.time()
        self._vigilar()
        self.cambiado.emit()
        self.historialCambiado.emit()
        self._refrescar_diferencia()

    @Slot()
    def recargarSiAntiguo(self) -> None:
        """Al volver a la ventana: relee si pasaron más de 2 s (lo cambiado fuera, en el editor o la terminal)."""
        if self._ruta and time.time() - self._cargado_en > 2:
            self.recargar()

    @Slot()
    def masHistorial(self) -> None:
        self._limite += LIMITE_HISTORIAL
        self.recargar()

    # ---------------------------------------------------------------- diferencias
    def _refrescar_diferencia(self) -> None:
        """Tras releer: si el archivo de la diferencia sigue en su lista, se relee; si no, se limpia."""
        ruta, preparado = self._diff.ruta, self._diff.preparado
        if not ruta:
            return
        lista = self._preparados if preparado else self._no_preparados
        archivo = next((a for a in lista.todas() if a["ruta"] == ruta), None)
        if archivo is None:
            self._diff.limpiar()
            if self._elegido is self._diff:
                self._marcar(None)
        else:
            self._ver_archivo(ruta, preparado)

    @Slot(str, bool)
    def verArchivo(self, ruta: str, preparado: bool) -> None:
        self._ver_archivo(ruta, preparado)
        self._marcar(self._diff)

    def _ver_archivo(self, ruta: str, preparado: bool) -> None:
        if not self._ruta or not ruta:
            self._diff.limpiar()
            return
        lista = self._preparados if preparado else self._no_preparados
        archivo = next((a for a in lista.todas() if a["ruta"] == ruta), None)
        nuevo = bool(archivo and archivo["tipo"] == "?")
        self._diff.poner(ruta, git_service.diff_text(self._ruta, ruta, preparado=preparado, nuevo=nuevo), preparado, nuevo)

    def _trozo(self, indice: int, cached: bool, reverse: bool, que: str) -> bool:
        parche = self._diff.parche(indice)
        if not parche:
            return False
        r = git_service.apply_patch(self._ruta, parche, cached=cached, reverse=reverse)
        self.consola.escribir(f"$ git -C {self._ruta} apply{' --cached' if cached else ''}{' -R' if reverse else ''} (trozo {indice + 1} de {self._diff.ruta})", "cmd")
        if not r.ok:
            self._fallo(f"No se pudo {que} el trozo", r, self._diff.ruta,
                        "Actualice (F5): el archivo pudo cambiar desde que se leyó la diferencia.")
            return False
        self.recargar()
        return True

    @Slot(int, result=bool)
    def prepararTrozo(self, indice: int) -> bool:
        if self._diff.nuevo:                          # un archivo nuevo se prepara entero
            return self.preparar(self._diff.ruta)
        return self._trozo(indice, cached=True, reverse=False, que="preparar")

    @Slot(int, result=bool)
    def quitarTrozo(self, indice: int) -> bool:
        return self._trozo(indice, cached=True, reverse=True, que="quitar del índice")

    @Slot(int, result=bool)
    def descartarTrozo(self, indice: int) -> bool:
        """Eliminación: devuelve el trozo a como está en el índice. La vista lo confirma antes."""
        return self._trozo(indice, cached=False, reverse=True, que="descartar")

    # ------------------------------------------------- líneas sueltas (pendientes 2026-11-03)
    def _lineas(self, filas: list, cached: bool, reverse: bool, que: str) -> bool:
        """Solo las filas elegidas de la diferencia: preparar (adelante, al índice), quitar del índice o descartar en el
        árbol (al revés: el parche se arma con `inverso` para que lo no elegido quede como contexto)."""
        if not filas:
            return False
        parche = self._diff.parche_lineas(list(filas), inverso=reverse)
        if not parche:
            self.aviso.emit("Las filas elegidas no tienen cambios (elija líneas añadidas o quitadas).", "aviso")
            return False
        r = git_service.apply_patch(self._ruta, parche, cached=cached, reverse=reverse)
        self.consola.escribir(f"$ git -C {self._ruta} apply --recount{' --cached' if cached else ''}{' -R' if reverse else ''} "
                              f"({len(filas)} línea(s) de {self._diff.ruta})", "cmd")
        if not r.ok:
            self._fallo(f"No se pudo {que} las líneas elegidas", r, self._diff.ruta,
                        "Actualice (F5): el archivo pudo cambiar desde que se leyó la diferencia.")
            return False
        self.recargar()
        return True

    @Slot("QVariantList", result=bool)
    def prepararLineas(self, filas: list) -> bool:
        if self._diff.nuevo:                          # un archivo sin seguimiento no tiene índice con el que partir
            self.aviso.emit("Un archivo nuevo se prepara entero (aún no tiene versión en el índice).", "aviso")
            return False
        return self._lineas(filas, cached=True, reverse=False, que="preparar")

    @Slot("QVariantList", result=bool)
    def quitarLineas(self, filas: list) -> bool:
        return self._lineas(filas, cached=True, reverse=True, que="quitar del índice")

    @Slot("QVariantList", result=bool)
    def descartarLineas(self, filas: list) -> bool:
        """Eliminación: esas líneas vuelven a como están en el índice. La vista lo confirma antes."""
        return self._lineas(filas, cached=False, reverse=True, que="descartar")

    # ---------------------------------------------------------------- archivos
    def _hecho(self, r, descripcion: str, recurso: str, accion: str = "") -> bool:
        if not r.ok:
            self._fallo(descripcion, r, recurso, accion)
            return False
        self.recargar()
        return True

    @Slot(str, result=bool)
    def preparar(self, ruta: str) -> bool:
        return self._hecho(git_service.stage(self._ruta, [ruta]), "No se pudo preparar el archivo", ruta)

    @Slot(str, result=bool)
    def quitar(self, ruta: str) -> bool:
        return self._hecho(git_service.unstage(self._ruta, [ruta]), "No se pudo quitar del índice", ruta)

    @Slot(result=bool)
    def prepararTodo(self) -> bool:
        return self._hecho(git_service.stage_all(self._ruta), "No se pudo preparar todo", self._ruta)

    @Slot(result=bool)
    def quitarTodo(self) -> bool:
        return self._hecho(git_service.unstage_all(self._ruta), "No se pudo quitar todo del índice", self._ruta)

    @Slot(str, result=bool)
    def descartar(self, ruta: str) -> bool:
        """Eliminación (la vista la confirma): un archivo con seguimiento vuelve a lo del índice; uno nuevo, sin
        seguimiento, va a la papelera del escritorio (no se borra)."""
        archivo = next((a for a in self._no_preparados.todas() if a["ruta"] == ruta), None)
        if archivo is None:
            return False
        if archivo["tipo"] == "?":
            ok, salida = papelera.a_la_papelera(os.path.join(self._ruta, ruta))
            self.consola.escribir(f"papelera: {ruta}" + (f" · {salida}" if salida else ""), "cmd" if ok else "err")
            if not ok:
                errores = _errores.predeterminado()
                if errores is not None:
                    errores.presentar("No se pudo mandar el archivo a la papelera", causa=salida,
                                      recurso=os.path.join(self._ruta, ruta), accion="Bórrelo a mano desde Dolphin si de verdad sobra.")
                return False
            self.recargar()
            return True
        return self._hecho(git_service.discard(self._ruta, [ruta]), "No se pudo descartar los cambios", ruta)

    @Slot(str, result=str)
    def rutaAbsoluta(self, ruta: str) -> str:
        return os.path.join(self._ruta, ruta) if self._ruta else ""

    # ------------------------------------------------------------- el editor (2026-11-28)
    def _marcar(self, diferencia: "Diferencia | None") -> None:
        self._elegido = diferencia
        self.archivoElegidoCambiado.emit()

    hayEditor = Property(bool, lambda self: editor_service.disponible(), constant=True)
    nombreEditor = Property(str, lambda self: editor_service.NOMBRE, constant=True)

    @Property(str, notify=archivoElegidoCambiado)
    def archivoEditor(self) -> str:
        """El último archivo elegido, si existe en el árbol de trabajo (un borrado no se abre); si no, ""."""
        ruta = self._elegido.ruta if self._elegido is not None else ""
        return ruta if ruta and self._ruta and os.path.isfile(os.path.join(self._ruta, ruta)) else ""

    @Slot(result=bool)
    def abrirEnEditor(self) -> bool:
        """Abre en Positron (la ventana ya abierta) el último archivo elegido, en su primera línea cambiada."""
        return self.abrirArchivoEnEditor(self.archivoEditor)

    @Slot(str, result=bool)
    def abrirArchivoEnEditor(self, ruta: str) -> bool:
        if not ruta or not self._ruta:
            self.aviso.emit("Elija primero un archivo en Cambios, en el historial o en un guardado.", "aviso")
            return False
        d = next((x for x in (self._elegido, self._diff, self._diff_commit, self._diff_guardado)
                  if x is not None and x.ruta == ruta), None)
        hecho, motivo = editor_service.abrir(os.path.join(self._ruta, ruta), d.primera_linea() if d else 0)
        if not hecho:
            self.aviso.emit(motivo, "aviso")
        return hecho

    # ------------------------------------------------------------------ commit
    @Slot(result="QVariantMap")
    def ultimoMensaje(self) -> dict:
        resumen, cuerpo = git_service.last_commit_message(self._ruta) if self._ruta else ("", "")
        return {"resumen": resumen, "cuerpo": cuerpo}

    @Slot(str, str, bool, bool, result=str)
    def confirmar(self, resumen: str, cuerpo: str, amend: bool, preparar_todo: bool) -> str:
        """Confirma lo preparado (con `preparar_todo`, antes `add -A`). Devuelve el motivo si no se puede empezar."""
        resumen = resumen.strip()
        if not self._ruta:
            return "Elija un repositorio."
        if not resumen:
            return "Escriba el resumen del commit."
        if self._conflictos.filas:
            return "Hay archivos en conflicto: resuélvalos antes de confirmar."
        if not preparar_todo and not self._preparados.filas and not amend:
            return "No hay nada preparado: prepare archivos o trozos, o marque «Preparar todo»."
        ruta, nombre = self._ruta, self._nombre

        def trabajo(progress_cb=None, cancel_cb=None, message_cb=None):
            if preparar_todo:
                r = git_service.stage_all(ruta)
                if not r.ok:
                    raise RuntimeError(r.output)
            message_cb("cmd", f"$ git -C {ruta} commit{' --amend' if amend else ''} -m {resumen!r}")
            r = git_service.commit_staged(ruta, resumen, cuerpo, amend=amend)
            message_cb("out" if r.ok else "err", r.output or "(sin salida)")
            if not r.ok:
                raise RuntimeError(r.output or "git commit falló")
            return r.output

        def verificar(_salida):
            preparados = [e for e in git_service.status_entries(ruta) if e["preparado"]]
            return (not preparados, "índice vacío tras el commit" if not preparados else f"quedan {len(preparados)} preparados")

        def listo(_salida):
            self.confirmado.emit()
            self.recargar()
            self.repos.reanalizar([nombre])

        self.tareas.funcion(f"Confirmar en {nombre}", trabajo, operacion="escritura", verificar=verificar,
                            al_terminar=listo, error={"descripcion": f"No se pudo confirmar en «{nombre}»", "recurso": ruta})
        return ""

    # ---------------------------------------------------------------- historial
    @Slot(str)
    def elegirCommit(self, hash_: str) -> None:
        """El commit elegido: sus datos y sus archivos (contra su primer padre, o contra el de `compararCon`)."""
        if not self._ruta or not hash_:
            self._commit = {}
            self._archivos_commit.poner([])
            self._diff_commit.limpiar()
            self.commitCambiado.emit()
            return
        self._commit = git_service.commit_info(self._ruta, hash_)
        self._comparar = ""
        self._poner_archivos_commit()

    @Slot(str, result=int)
    def indiceDeCommit(self, hash_: str) -> int:
        """La fila del historial de ese commit (−1 si no está): la vista vuelve a él cuando la lista se rehace."""
        return next((i for i, c in enumerate(self._historial.todas()) if c["hash"] == hash_), -1)

    @Slot(str)
    def compararCon(self, otro: str) -> None:
        """Comparación de estados: los archivos entre `otro` (el más antiguo) y el commit elegido."""
        if not self._commit:
            return
        self._comparar = otro
        self._poner_archivos_commit()

    def _poner_archivos_commit(self) -> None:
        archivos = git_service.commit_files(self._ruta, self._commit.get("hash", ""), self._comparar)
        cifras = git_service.commit_numstat(self._ruta, self._commit.get("hash", ""), self._comparar)
        for a in archivos:
            a["carpeta"], _, a["nombre"] = a["ruta"].rpartition("/")
            a["anadidas"], a["quitadas"] = cifras.get(a["ruta"], (0, 0))
        self._archivos_commit.poner(archivos)
        self._diff_commit.limpiar()
        self.commitCambiado.emit()
        if archivos:
            self.verArchivoCommit(archivos[0]["ruta"])

    @Slot(str)
    def verArchivoCommit(self, ruta: str) -> None:
        if not self._commit:
            return
        texto = git_service.commit_file_diff(self._ruta, self._commit["hash"], ruta, self._comparar)
        self._diff_commit.poner(ruta, texto)
        self._marcar(self._diff_commit)

    @Property("QVariantMap", notify=commitCambiado)
    def commit(self) -> dict:
        c = dict(self._commit)
        if c:
            c["comparando"] = self._comparar[:10] if self._comparar else ""
        return c

    # ------------------------------------------------------------------- ramas
    def _escritura(self, nombre_tarea: str, fn, descripcion_error: str, accion: str = "", verificar=None,
                   reanalizar: bool = True, operacion: str = "escritura") -> None:
        ruta, nombre = self._ruta, self._nombre

        def trabajo(progress_cb=None, cancel_cb=None, message_cb=None):
            r = fn(ruta)
            message_cb("out" if r.ok else "err", r.output or "(sin salida)")
            if not r.ok:
                raise RuntimeError(r.output)
            return r.output

        def listo(_s):
            self.recargar()
            if reanalizar:
                self.repos.reanalizar([nombre])

        def fallo(_texto):
            self.recargar()

        self.tareas.funcion(nombre_tarea, trabajo, operacion=operacion, verificar=verificar, al_terminar=listo,
                            al_fallar=fallo, error={"descripcion": descripcion_error, "recurso": ruta, **({"accion": accion} if accion else {})})

    @Slot(str, str)
    def cambiarRama(self, nombre: str, tipo: str) -> None:
        if not self._ruta or not nombre:
            return
        if tipo == "remota":
            self._escritura(f"Seguir {nombre}", lambda r: git_service.switch_tracking(r, nombre), f"No se pudo crear la rama que sigue a «{nombre}»",
                            "Si ya existe una rama local con ese nombre, cámbiese a ella.")
        else:
            self._escritura(f"Cambiar a {nombre}", lambda r: git_service.switch(r, nombre), f"No se pudo cambiar a «{nombre}»",
                            "Confirme o descarte los cambios que chocan con la otra rama y vuelva a intentarlo.",
                            verificar=lambda _s, r=self._ruta: (git_service.current_branch(r) == nombre, f"rama actual: {git_service.current_branch(r)}"))

    @Slot(str, str, bool, result=str)
    def crearRama(self, nombre: str, desde: str, cambiar: bool) -> str:
        nombre = nombre.strip()
        if not self._ruta:
            return "Elija un repositorio."
        if not nombre or " " in nombre or nombre.startswith("-"):
            return "Escriba un nombre de rama válido (sin espacios)."
        self._escritura(f"Crear la rama {nombre}", lambda r: git_service.create_branch_at(r, nombre, desde, cambiar),
                        f"No se pudo crear la rama «{nombre}»")
        return ""

    @Slot(str, bool)
    def borrarRama(self, nombre: str, forzar: bool) -> None:
        """Eliminación (la vista la confirma). Sin forzar, git se niega si la rama no está fusionada."""
        self._escritura(f"Borrar la rama {nombre}", lambda r: git_service.delete_branch(r, nombre, forzar),
                        f"No se pudo borrar la rama «{nombre}»",
                        "Si git dice que no está fusionada, fusiónela antes o bórrela forzando (se pierden sus commits).",
                        reanalizar=False)

    @Slot(str)
    def fusionar(self, nombre: str) -> None:
        self._escritura(f"Fusionar {nombre}", lambda r: git_service.merge(r, nombre), f"La fusión de «{nombre}» no terminó",
                        "Si hay conflictos, resuélvalos en la pestaña Conflictos o aborte la fusión.")

    @Slot(str, str, str, result=str)
    def crearEtiqueta(self, nombre: str, ref: str, mensaje: str) -> str:
        nombre = nombre.strip()
        if not self._ruta or not nombre or " " in nombre:
            return "Escriba un nombre de etiqueta válido (sin espacios)."
        self._escritura(f"Etiquetar {nombre}", lambda r: git_service.create_tag(r, nombre, ref, mensaje.strip()),
                        f"No se pudo crear la etiqueta «{nombre}»", reanalizar=False)
        return ""

    @Slot(str)
    def borrarEtiqueta(self, nombre: str) -> None:
        self._escritura(f"Borrar la etiqueta {nombre}", lambda r: git_service.delete_tag(r, nombre),
                        f"No se pudo borrar la etiqueta «{nombre}»", reanalizar=False)

    @Slot()
    def traer(self) -> None:
        """`git fetch --all --prune`: actualiza lo que se sabe de los remotos; no toca el árbol de trabajo."""
        if not self._ruta:
            return
        ruta, nombre = self._ruta, self._nombre

        def trabajo(progress_cb=None, cancel_cb=None, message_cb=None):
            message_cb("cmd", f"$ git -C {ruta} fetch --all --prune")
            r = git_service.fetch_all(ruta)
            message_cb("out" if r.ok else "err", r.output or "(sin salida)")
            if not r.ok:
                raise RuntimeError(r.output)
            return r.output

        self.tareas.funcion(f"Traer {nombre}", trabajo, operacion="preparacion",
                            al_terminar=lambda _s: (self.recargar(), self.repos.reanalizar([nombre])),
                            error={"descripcion": f"No se pudo traer de los remotos de «{nombre}»", "recurso": ruta})

    # ------------------------------------------------------- guardados (stash, pendientes 2026-11-03)
    guardados = Property(QObject, lambda self: self._guardados, constant=True)
    archivosGuardado = Property(QObject, lambda self: self._archivos_guardado, constant=True)
    diferenciaGuardado = Property(QObject, lambda self: self._diff_guardado, constant=True)
    guardadoCambiado = Signal()

    @Property(str, notify=guardadoCambiado)
    def guardado(self) -> str:
        return self._guardado

    @Slot(str)
    def elegirGuardado(self, ref: str) -> None:
        self._guardado = ref
        self._archivos_guardado.poner([] if not ref or not self._ruta else
                                      [{**a, "nombre": a["ruta"].rpartition("/")[2], "carpeta": a["ruta"].rpartition("/")[0]}
                                       for a in git_service.stash_files(self._ruta, ref)])
        self._diff_guardado.limpiar()
        primero = self._archivos_guardado.todas()[:1]
        if primero:
            self.verArchivoGuardado(primero[0]["ruta"])
        self.guardadoCambiado.emit()

    @Slot(str)
    def verArchivoGuardado(self, ruta: str) -> None:
        if self._guardado and ruta:
            self._diff_guardado.poner(ruta, git_service.stash_file_diff(self._ruta, self._guardado, ruta))
            self._marcar(self._diff_guardado)

    @Slot(str, bool)
    def guardarCambios(self, mensaje: str, incluir_nuevos: bool) -> None:
        """Escritura: guarda lo no confirmado (árbol e índice; con `incluir_nuevos`, lo sin seguimiento) y deja el árbol
        limpio. Se verifica que el árbol quedó sin cambios y que hay un guardado más."""
        ruta, antes = self._ruta, self._guardados.filas
        self._escritura("Guardar los cambios", lambda r: git_service.stash_push(r, mensaje.strip(), incluir_nuevos),
                        "No se pudieron guardar los cambios", "Revise la salida de git (F4).",
                        verificar=lambda _s: (len(git_service.stash_list(ruta)) == antes + 1
                                              and not [e for e in git_service.status_entries(ruta) if incluir_nuevos or e["tipo"] != "?"],
                                              "un guardado más y el árbol limpio"))

    @Slot(str, bool)
    def aplicarGuardado(self, ref: str, quitar: bool) -> None:
        """Escritura: aplica un guardado al árbol (y, con `quitar`, lo borra de la lista si se aplicó sin conflicto)."""
        self._escritura("Aplicar el guardado" + (" y quitarlo" if quitar else ""), lambda r: git_service.stash_apply(r, ref, quitar),
                        f"No se pudo aplicar {ref}",
                        "Si chocó con cambios del árbol, guárdelos o confírmelos antes; si quedaron conflictos, resuélvalos en Conflictos.")

    @Slot(str)
    def borrarGuardado(self, ref: str) -> None:
        """Eliminación: borra un guardado de la lista (la vista lo confirma antes; no se puede deshacer desde aquí)."""
        ruta, antes = self._ruta, self._guardados.filas
        self._escritura("Borrar el guardado", lambda r: git_service.stash_drop(r, ref), f"No se pudo borrar {ref}",
                        operacion="eliminacion",
                        verificar=lambda _s: (len(git_service.stash_list(ruta)) == antes - 1, "un guardado menos"))

    # ----------------------------------------------------------- cherry-pick y autoría (pendientes 2026-11-03)
    @Slot(str)
    def cherryPick(self, hash_: str) -> None:
        """Escritura: copia el commit sobre la rama actual. Si choca, la pestaña Conflictos lo resuelve (o lo aborta)."""
        corto = hash_[:8]
        self._escritura(f"Cherry-pick de {corto}", lambda r: git_service.cherry_pick(r, hash_),
                        f"El cherry-pick de {corto} no terminó",
                        "Si hay conflictos, resuélvalos en la pestaña Conflictos y confirme, o aborte el cherry-pick.")

    autoria = Property(QObject, lambda self: self._autoria, constant=True)
    autoriaCambiada = Signal()

    @Property(str, notify=autoriaCambiada)
    def autoriaRuta(self) -> str:
        return self._autoria_ruta

    @Slot(str, str)
    def verAutoria(self, ruta: str, ref: str) -> None:
        """La autoría (blame) de `ruta`: en el árbol de trabajo o, con `ref`, en ese commit. Solo lectura."""
        self._autoria_ruta = ruta
        self._autoria.poner(git_service.blame(self._ruta, ruta, ref) if self._ruta and ruta else [])
        if ruta and self._autoria.filas == 0:
            self.aviso.emit(f"Sin autoría para «{ruta}» (¿archivo nuevo, binario o fuera del historial?).", "aviso")
        self.autoriaCambiada.emit()

    # --------------------------------------------------------------- conflictos
    editorConflictos = Property(QObject, lambda self: self.editor_conflictos, constant=True)

    @Slot(str, result="QVariantMap")
    def versiones(self, ruta: str) -> dict:
        if not self._ruta:
            return {}
        v = git_service.conflict_versions(self._ruta, ruta)
        try:
            with open(os.path.join(self._ruta, ruta), encoding="utf-8", errors="replace") as f:
                v["resultado"] = f.read()
        except OSError:
            v["resultado"] = ""
        v["marcas"] = "<<<<<<<" in v["resultado"]
        v["nombreNuestra"] = self._estado.get("nuestra", "") or "HEAD"
        v["nombreSuya"] = self._estado.get("suya", "") or "la otra rama"
        v["rutaAbsoluta"] = os.path.join(self._ruta, ruta)
        return v

    @Slot(str, str, result=bool)
    def usarVersion(self, ruta: str, lado: str) -> bool:
        """Se queda con la versión nuestra (`ours`) o la suya (`theirs`) y la prepara."""
        if lado not in ("ours", "theirs"):
            return False
        return self._hecho(git_service.resolve_with(self._ruta, ruta, lado), "No se pudo resolver el conflicto", ruta)

    @Slot(str, result=str)
    def marcarResuelto(self, ruta: str) -> str:
        try:
            with open(os.path.join(self._ruta, ruta), encoding="utf-8", errors="replace") as f:
                if "<<<<<<<" in f.read():
                    return "El archivo aún tiene marcas de conflicto (<<<<<<<): termine de editarlo."
        except OSError as exc:
            return str(exc)
        self._hecho(git_service.stage(self._ruta, [ruta]), "No se pudo marcar como resuelto", ruta)
        return ""

    @Slot()
    def abortarFusion(self) -> None:
        self._escritura("Abortar la fusión", git_service.merge_abort, "No se pudo abortar la fusión",
                        verificar=lambda _s, r=self._ruta: (not git_service.merge_in_progress(r), "sin fusión en curso"))

    # ------------------------------------------------------------------ errores
    def _fallo(self, descripcion: str, r, recurso: str, accion: str = "") -> None:
        self.consola.escribir(r.output or "(sin salida)", "err")
        errores = _errores.predeterminado()
        if errores is None:
            self.aviso.emit(f"{descripcion}: {r.output}", "error")
            return
        causa, accion_p = _errores.explicar_codigo(1, r.output)
        errores.presentar(descripcion, causa=causa if "código de salida" not in causa else (r.output.splitlines() or [""])[-1],
                          recurso=os.path.join(self._ruta, recurso) if recurso and not recurso.startswith("/") else recurso,
                          accion=accion or accion_p, detalle=r.output)
