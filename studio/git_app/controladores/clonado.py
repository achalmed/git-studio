"""git_app/controladores/clonado.py — «Clonar desde GitHub…»: el diálogo en dos pasos visto desde QML.

Paso 1: usuario u organización (y un token por sesión o `GITHUB_TOKEN`, nunca guardado), la lista remota marcable
(`github_service.fetch_all_repos`). Paso 2: destino, profundidad, protocolo, rama, exclusiones, forks, instantánea
sin `.git`, simulación y alta en `repos-config.yml`. El clonado corre en segundo plano (`clone_service.clone_repos`)
con su salida en el panel inferior y el resultado por repo en «Resultados». Mismas opciones que
`script_git_download_respos`.
"""

from __future__ import annotations

from gui_comun.modelos import ModeloLista
from gui_comun.qt import QObject, Property, Signal, Slot

from git_app.services import clone_service, github_service
from git_app.services.config_service import RepoEntry


class Clonado(QObject):
    cambiado = Signal()
    aviso = Signal(str, str)
    terminado = Signal(str)        # resumen

    def __init__(self, settings, repositorios, history, consola, tareas, operaciones, parent=None):
        super().__init__(parent)
        self.settings, self.repos, self.history, self.consola, self.tareas, self.ops = settings, repositorios, history, consola, tareas, operaciones
        self._remotos = ModeloLista(("nombre", "descripcion", "fork", "rama", "marcado"), parent=self)
        self._lista: list[github_service.RemoteRepo] = []
        self._consultando = False
        self._resumen = ""

    remotos = Property(QObject, lambda self: self._remotos, constant=True)

    # ------------------------------------------------------------ valores
    @Property(str, notify=cambiado)
    def usuario(self) -> str:
        return self.settings.github_user()

    @Property(str, notify=cambiado)
    def destino(self) -> str:
        return self.settings.clone_dest_dir()

    @Property(str, notify=cambiado)
    def profundidad(self) -> str:
        return self.settings.clone_depth()

    @Property(str, notify=cambiado)
    def protocolo(self) -> str:
        return self.settings.clone_protocol()

    @Property(str, notify=cambiado)
    def excluir(self) -> str:
        return ", ".join(self.settings.clone_exclude())

    @Property(bool, notify=cambiado)
    def hayToken(self) -> bool:
        return bool(self.settings.github_token_from_env())

    @Property(bool, notify=cambiado)
    def consultando(self) -> bool:
        return self._consultando

    @Property(int, notify=cambiado)
    def marcados(self) -> int:
        return sum(1 for r in self.remotos.todas() if r["marcado"])

    @Property(str, notify=cambiado)
    def resumen(self) -> str:
        return self._resumen

    # ------------------------------------------------------------ paso 1
    @Slot(str, str)
    def consultar(self, usuario: str, token: str) -> None:
        usuario = usuario.strip()
        if not usuario:
            self.aviso.emit("Indica el usuario u organización de GitHub.", "aviso")
            return
        self.settings.set_github_user(usuario)
        token = token.strip() or self.settings.github_token_from_env()
        self._consultando = True
        self.cambiado.emit()

        def trabajo(progress_cb=None, cancel_cb=None, message_cb=None):
            progress_cb(-1, f"users/{usuario}/repos")
            lista = github_service.fetch_all_repos(usuario, token)
            message_cb("info", f"Se encontraron {len(lista)} repositorios de {usuario}.")
            return lista

        def listo(lista):
            self._lista = lista
            self.remotos.poner([{"nombre": r.name, "descripcion": r.description, "fork": r.is_fork, "rama": r.default_branch, "marcado": True}
                                for r in lista])
            self._consultando = False
            self.cambiado.emit()

        def fallo(error):
            self._consultando = False
            self.cambiado.emit()
            self.aviso.emit(str(error), "error")

        self.tareas.funcion(f"Consultando repositorios de {usuario}…", trabajo, al_terminar=listo, al_fallar=fallo)

    @Slot(int, bool)
    def marcar(self, indice: int, valor: bool) -> None:
        self.remotos.actualizar(indice, marcado=bool(valor))
        self.cambiado.emit()

    @Slot(bool)
    def marcarTodos(self, valor: bool) -> None:
        for i in range(self.remotos.filas):
            self.remotos.actualizar(i, marcado=bool(valor))
        self.cambiado.emit()

    # ------------------------------------------------------------ paso 2
    @Slot("QVariantMap")
    def clonar(self, opciones: dict) -> None:
        marcados = {r["nombre"] for r in self.remotos.todas() if r["marcado"]}
        seleccion = [r for r in self._lista if r.name in marcados]
        if not seleccion:
            self.aviso.emit("Consulta la lista y marca al menos un repositorio.", "aviso")
            return
        destino = str(opciones.get("destino", "")).strip()
        if not destino:
            self.aviso.emit("Indica la carpeta destino.", "aviso")
            return
        excluir = [p.strip() for p in str(opciones.get("excluir", "")).split(",") if p.strip()]
        o = clone_service.CloneOptions(
            user=self.settings.github_user(), dest_dir=destino,
            depth=str(opciones.get("profundidad", "1")).strip() or "1", protocol=str(opciones.get("protocolo", "ssh")),
            branch=str(opciones.get("rama", "")).strip(), strip_git=bool(opciones.get("sinGit", False)),
            include_forks=bool(opciones.get("forks", False)), exclude=excluir, dry_run=bool(opciones.get("simular", False)))
        registrar = bool(opciones.get("registrar", True))
        self.settings.set_clone_dest_dir(o.dest_dir)
        self.settings.set_clone_depth(o.depth)
        self.settings.set_clone_protocol(o.protocol)
        self.settings.set_clone_exclude(o.exclude)

        def listo(informe: clone_service.CloneReport):
            resumen = (f"Descargados: {informe.count(clone_service.ST_CLONED)} · Omitidos: {informe.count(clone_service.ST_SKIPPED)}"
                       f" · Fallidos: {informe.count(clone_service.ST_FAILED)}")
            if informe.dry_run:
                resumen = "[simulación] " + resumen
            self._resumen = resumen
            self.ops._poner_resultados([{"repo": i.name, "resultado": i.status, "detalle": i.note,
                                         "nivel": "positivo" if i.status == clone_service.ST_CLONED else "negativo" if i.status == clone_service.ST_FAILED else "neutro"}
                                        for i in informe.items], resumen)
            self.history.add_operation("clone", resumen, o.dest_dir)
            if registrar and not informe.dry_run:
                self._registrar(informe, o)
            self.cambiado.emit()
            self.terminado.emit(resumen)

        self.tareas.funcion("Simulando clonado…" if o.dry_run else "Clonando repositorios…", clone_service.clone_repos, o, seleccion,
                            al_terminar=listo, al_fallar=lambda e: self.aviso.emit(f"Clonado fallido: {e}", "error"))

    def _registrar(self, informe: clone_service.CloneReport, o: clone_service.CloneOptions) -> None:
        """Alta de los clonados en repos-config.yml para que la tabla y la sincronización los vean ya."""
        config = self.repos.config_service.load()
        if not config.base_dir:
            config.base_dir = o.dest_dir
        if config.base_dir != o.dest_dir:
            self.consola.registrar("warn", "El destino no coincide con base_directory del registro; no se registran los clonados.")
            return
        por_nombre = {r.name: r for r in self._lista}
        altas = 0
        for item in informe.items:
            if item.status != clone_service.ST_CLONED or config.find(item.name):
                continue
            remoto = por_nombre.get(item.name)
            config.repos.append(RepoEntry(name=item.name, branch=o.branch or (remoto.default_branch if remoto else "main")))
            altas += 1
        if altas:
            self.repos.config_service.save(config)
            self.consola.registrar("ok", f"{altas} repositorios registrados en repos-config.yml.")
            self.repos.recargar()
