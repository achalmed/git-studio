"""git_app/controladores/operaciones.py — obtener, enviar, sincronizar, confirmar: las operaciones sobre repositorios.

Lo que antes era la página «Sincronizar»: ahora son órdenes sobre la selección (o sobre todos los habilitados) que
corren en segundo plano con progreso en la barra de estado, su salida íntegra en el panel inferior y el resultado
por repositorio en la pestaña «Resultados» (lo que era `tableResult`). Sincronizar (pull · commit · push) conserva
sus opciones: mensaje, solo verificar (`--check`), sin pull (`--no-pull`) y la ejecución del `sync.sh` original
(modo CLI, por ProcessWorker). Ninguna llamada a git aquí: `sync_service` y `git_service`.

Reingeniería 2026-11-02: **lotes con previsualización**. `plan(tipo, …)` dice, repo por repo y según el último análisis,
qué hará obtener, enviar o sincronizar (traer N, confirmar M, enviar K, o por qué se salta); la ventana lo muestra y
solo `ejecutarLote` lo ejecuta, con el estado de la operación (`escritura`; `publicacion` si envía; `simulacion` si
solo verifica) y, tras enviar, la verificación aparte (↑ en 0).
"""

from __future__ import annotations

from gui_comun.modelos import ModeloLista
from gui_comun.qt import QObject, Property, Signal, Slot

from git_app.services import git_service, sync_service
from git_app.utils.paths import BACKEND_SYNC


class Operaciones(QObject):
    terminada = Signal(str, "QVariantList")      # qué (obtener · enviar · sincronizar · confirmar), repos tocados
    aviso = Signal(str, str)                     # texto, tipo

    def __init__(self, repositorios, history, consola, tareas, parent=None):
        super().__init__(parent)
        self.repos, self.history, self.consola, self.tareas = repositorios, history, consola, tareas
        self._resultados = ModeloLista(("repo", "resultado", "detalle", "nivel"), parent=self)
        self._ultimo_resumen = ""

    resumenCambiado = Signal()
    resultados = Property(QObject, lambda self: self._resultados, constant=True)

    @Property(str, notify=resumenCambiado)
    def ultimoResumen(self) -> str:
        return self._ultimo_resumen

    def _poner_resultados(self, filas: list[dict], resumen: str) -> None:
        self.resultados.poner(filas)
        self._ultimo_resumen = resumen
        self.resumenCambiado.emit()

    # ------------------------------------------------------- pull y push
    # ----------------------------------------------- lotes con previsualización
    @Slot(str, bool, bool, "QVariantList", result="QVariantList")
    def plan(self, tipo: str, sin_pull: bool = False, solo_verificar: bool = False, nombres=None) -> list:
        """El plan por repositorio de `tipo` (obtener · enviar · sincronizar) sobre `nombres` (la ventana los da: el repo
        abierto, o la selección del panorama); vacío = todos los del registro (los desactivados aparecen, sin marcar).
        Cada fila: {repo, incluido, pasos, motivo, nivel}. Según el último análisis (la ventana ofrece reanalizar)."""
        filas = []
        nombres = [str(n) for n in (nombres or [])] or [r.name for r in self.repos.config.repos]
        for nombre in nombres:
            f = self.repos.modelo.fila(self.repos.modelo.indice_de(nombre))
            if not f:
                continue
            pasos, motivo, nivel, incluido = [], "", "positivo", True
            if not f["habilitado"]:
                incluido, motivo, nivel = False, "desactivado: no entra en los lotes", "inactivo"
            elif f["clave"] in ("no_encontrado", "no_repo"):
                incluido, motivo, nivel = False, f["estado"].lower(), "negativo"
            elif f["conflictos"]:
                incluido, motivo, nivel = False, "tiene conflictos: resuélvalos antes", "negativo"
            elif not f["analizado"]:
                motivo, nivel = "sin analizar: el plan se sabrá al ejecutar", "neutro"
                pasos = {"obtener": ["pull"], "enviar": ["push"], "sincronizar": ["pull", "commit", "push"]}.get(tipo, [])
            elif tipo == "obtener":
                if f["atras"]:
                    pasos.append(f"traer {f['atras']} commit(s)")
                else:
                    motivo, nivel = "nada que traer según el análisis (se ejecuta igual: pull)", "neutro"
                if f["modificados"]:
                    motivo, nivel = f"{f['modificados']} cambio(s) locales: el pull falla si tocan los mismos archivos", "neutro"
            elif tipo == "enviar":
                if f["atras"] and f["adelante"]:
                    incluido, motivo, nivel = False, "divergido: el remoto rechazaría el envío; obtenga primero", "negativo"
                elif f["adelante"]:
                    pasos.append(f"enviar {f['adelante']} commit(s) a {f.get('upstream') or 'su remoto'}")
                else:
                    incluido, motivo, nivel = False, "nada que enviar", "inactivo"
            else:
                if not sin_pull:
                    pasos.append(f"traer {f['atras']} commit(s)" if f["atras"] else "pull")
                if f["modificados"]:
                    pasos.append(f"confirmar {f['modificados']} archivo(s)")
                if f["adelante"] or f["modificados"]:
                    pasos.append("enviar")
                if not pasos or pasos == ["pull"] and not f["modificados"] and not f["adelante"]:
                    motivo, nivel = "sin cambios que confirmar ni enviar", "neutro"
                if solo_verificar:
                    motivo, nivel = "solo verificación: no se escribe nada", "neutro"
            filas.append({"repo": nombre, "incluido": incluido, "pasos": " · ".join(pasos), "motivo": motivo, "nivel": nivel})
        return filas

    @Slot(str, "QVariantList", str, bool, bool, bool)
    def ejecutarLote(self, tipo: str, nombres, mensaje: str = "", solo_verificar: bool = False, sin_pull: bool = False,
                     por_cli: bool = False) -> None:
        """Ejecuta el plan que el usuario aceptó en la previsualización, sobre esos repositorios."""
        nombres = [str(n) for n in nombres]
        if not nombres:
            self.aviso.emit("El plan no incluye ningún repositorio.", "informacion")
            return
        if tipo == "obtener":
            self._por_repo("obtener", nombres, git_service.pull, "pull", estado="escritura")
        elif tipo == "enviar":
            self._por_repo("enviar", nombres, git_service.push, "push", estado="publicacion",
                           verificar=self._verificar_enviados(nombres))
        elif tipo == "sincronizar":
            self._sincronizar(nombres, mensaje, solo_verificar, sin_pull, por_cli)

    def _verificar_enviados(self, nombres: list[str]):
        """Tras un push: cada repo enviado sin errores debe quedar con ↑ 0 respecto a su remoto."""
        config = self.repos.config

        def verificar(filas):
            pendientes = []
            for f in filas:
                if f["resultado"] != "hecho":
                    continue
                ruta = config.repo_path(f["repo"])
                rama = git_service.current_branch(ruta)
                if rama and git_service.count_ahead(ruta, rama):
                    pendientes.append(f["repo"])
            hechos = sum(1 for f in filas if f["resultado"] == "hecho")
            return (not pendientes, f"{hechos} repo(s) al día con su remoto" if not pendientes
                    else "siguen con commits sin enviar: " + ", ".join(pendientes))
        return verificar

    def _por_repo(self, que: str, nombres: list[str], funcion, verbo: str, estado: str = "", verificar=None) -> None:
        """`funcion(ruta)` (pull o push de git_service) en cada repo, con su resultado por repo en «Resultados»."""
        config = self.repos.config
        rutas = [(n, config.repo_path(n)) for n in nombres]

        def trabajo(progress_cb=None, cancel_cb=None, message_cb=None):
            filas = []
            for i, (nombre, ruta) in enumerate(rutas, 1):
                if cancel_cb and cancel_cb():
                    from gui_comun.workers.function_worker import OperationCancelled
                    raise OperationCancelled()
                progress_cb(int((i - 1) * 100 / max(len(rutas), 1)), nombre)
                if not git_service.is_repo(ruta):
                    message_cb("error", f"{nombre}: no es un repositorio git ({ruta})")
                    filas.append({"repo": nombre, "resultado": "error", "detalle": "no es un repositorio git", "nivel": "negativo"})
                    continue
                message_cb("cmd", f"$ git -C {ruta} {verbo}")
                r = funcion(ruta)
                message_cb("out" if r.ok else "err", r.output or "(sin salida)")
                filas.append({"repo": nombre, "resultado": "hecho" if r.ok else "error",
                              "detalle": (r.output.splitlines() or [""])[-1][:120], "nivel": "positivo" if r.ok else "negativo"})
            progress_cb(100, "completado")
            return filas

        def listo(filas):
            errores = sum(1 for f in filas if f["resultado"] == "error")
            resumen = f"{que.capitalize()}: {len(filas) - errores} bien · {errores} con error"
            self._poner_resultados(filas, resumen)
            self.history.add_operation("repos", resumen)
            self.aviso.emit(resumen, "error" if errores else "positivo") if errores else None
            self.repos.reanalizar(nombres)
            self.terminada.emit(que, nombres)

        self.tareas.funcion(f"{que.capitalize()} ({len(nombres)})…", trabajo, al_terminar=listo, operacion=estado,
                            verificar=verificar, error=False)        # los fallos por repo van a Resultados y al aviso

    @Slot()
    def obtener(self) -> None:
        self._por_repo("obtener", self.repos.nombres_objetivo(), git_service.pull, "pull")

    @Slot()
    def enviar(self) -> None:
        self._por_repo("enviar", self.repos.nombres_objetivo(), git_service.push, "push")

    # ------------------------------------------------------- sincronizar
    @Slot(str, bool, bool, bool)
    def sincronizar(self, mensaje: str, solo_verificar: bool, sin_pull: bool, por_cli: bool) -> None:
        self._sincronizar(self.repos.nombres_objetivo(), mensaje, solo_verificar, sin_pull, por_cli)

    def _sincronizar(self, nombres: list[str], mensaje: str, solo_verificar: bool, sin_pull: bool, por_cli: bool) -> None:
        nombres = [n for n in nombres if (e := self.repos.config.find(n)) and e.enabled]
        if not nombres:
            self.aviso.emit("No hay repositorios habilitados que sincronizar.", "aviso")
            return
        config = self.repos.config
        mensaje = mensaje.strip() or config.default_commit_message
        if por_cli:
            self._sincronizar_cli(nombres, mensaje, solo_verificar, sin_pull)
            return

        def listo(informe: sync_service.SyncReport):
            filas = [{"repo": i.name, "resultado": i.result, "detalle": i.detail,
                      "nivel": "positivo" if i.result == sync_service.RESULT_SYNCED else "negativo" if i.result == sync_service.RESULT_ERROR else "neutro"}
                     for i in informe.items]
            resumen = (f"Sincronizados: {informe.count(sync_service.RESULT_SYNCED)} · Sin cambios: "
                       f"{informe.count(sync_service.RESULT_NO_CHANGES)} · Errores: {informe.count(sync_service.RESULT_ERROR)}")
            self._poner_resultados(filas, resumen)
            modo = "verificación" if informe.check_only else "sincronización"
            self.history.add_operation("sync", f"{modo}: {resumen}")
            if informe.count(sync_service.RESULT_ERROR):
                self.aviso.emit(resumen, "error")
            self.repos.reanalizar(nombres)
            self.terminada.emit("sincronizar", nombres)

        nombre_tarea = "Verificando repositorios…" if solo_verificar else "Sincronizando repositorios…"
        self.tareas.funcion(nombre_tarea, sync_service.sync_repos, config, nombres, mensaje, check_only=solo_verificar,
                            no_pull=sin_pull, al_terminar=listo, operacion="simulacion" if solo_verificar else "publicacion",
                            error={"descripcion": "La sincronización no pudo terminar"})

    def _sincronizar_cli(self, nombres: list[str], mensaje: str, solo_verificar: bool, sin_pull: bool) -> None:
        """El `sync.sh` original con las mismas opciones; su salida, íntegra, en el panel inferior."""
        argv = [str(BACKEND_SYNC / "sync.sh")]
        if len(nombres) != len(self.repos.config.enabled_repos()):
            argv += ["-r", ",".join(nombres)]
        if mensaje and mensaje != self.repos.config.default_commit_message:
            argv += ["-m", mensaje]
        if solo_verificar:
            argv.append("-c")
        if sin_pull:
            argv.append("-n")

        def listo(codigo: int):
            resumen = f"sync.sh terminó con código {codigo}"
            self._poner_resultados([{"repo": n, "resultado": "ver salida", "detalle": resumen, "nivel": "neutro"} for n in nombres], resumen)
            self.history.add_operation("sync", "ejecución de sync.sh (CLI)")
            self.repos.reanalizar(nombres)
            self.terminada.emit("sincronizar", nombres)

        self.tareas.proceso("sync.sh (CLI)", argv, cwd=str(BACKEND_SYNC), al_terminar=listo,
                            operacion="simulacion" if solo_verificar else "publicacion")

    # ---------------------------------------------------------- confirmar
    @Slot(str, result=str)
    def confirmar(self, mensaje: str) -> str:
        """`git add -A` + `git commit` en el repositorio actual (sin pull ni push). Devuelve el error, si lo hay."""
        d = self.repos.detalles
        if not d:
            return "Selecciona un repositorio."
        mensaje = mensaje.strip()
        if not mensaje:
            return "Escribe el mensaje del commit."
        if self.repos.hayConflictos:
            return "Hay archivos en conflicto; resuélvelos antes de confirmar."
        ruta, nombre = d["ruta"], d["nombre"]
        self.consola.escribir(f"$ git -C {ruta} add -A && git commit -m {mensaje!r}", "cmd")
        r = git_service.commit_all(ruta, mensaje)
        self.consola.escribir(r.output or "(sin salida)", "out" if r.ok else "err")
        if r.ok:
            self.history.add_operation("repos", f"commit en {nombre}: {mensaje}")
            self._poner_resultados([{"repo": nombre, "resultado": "confirmado", "detalle": mensaje, "nivel": "positivo"}], f"Commit en {nombre}")
            self.repos.reanalizar([nombre])
            self.terminada.emit("confirmar", [nombre])
            return ""
        return r.output or "git commit falló"
