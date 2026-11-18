"""git_app/controladores/repositorios.py — el registro de repositorios visto desde QML.

Lo que antes eran las páginas «Inicio» y «Repositorios»: carga `repos-config.yml` (único registro), analiza el estado
en segundo plano (`status_service.collect_all`, con fetch opcional), guarda el último análisis en la caché del
usuario para que al abrir ya esté, filtra por estado y por grupo (prefijo de ruta), da los contadores del panel de
navegación y el resumen de la barra de estado, y expone los detalles del repositorio actual (resumen, cambios,
historial, ramas, remotos, conflictos). El alta, la baja y la activación reescriben el registro por `ConfigService`.
Ninguna llamada a git aquí: todo por `services/`.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
from pathlib import Path

from gui_comun.modelos import ModeloFiltrado, ModeloLista
from gui_comun.qt import QObject, QStandardPaths, Property, Signal, Slot

from git_app.modelos.repos import C_NOMBRE, ModeloRepos, fila_de
from git_app.services import config_service, git_service, status_service
from git_app.services.config_service import ConfigService, RepoEntry, ReposConfig

FILTROS = (("todos", "Todos", "folder-git"), ("cambios", "Con cambios", "document-edit"),
           ("enviar", "Sin enviar", "vcs-push"), ("traer", "Por traer", "download"),
           ("problemas", "Con problemas", "dialog-warning"), ("wip", "Wip vencidas", "vcs-branch"),
           ("desactivados", "Desactivados", "dialog-cancel"))


def hace(segundos: float) -> str:
    s = int(segundos)
    if s < 60:
        return "hace un momento"
    if s < 3600:
        return f"hace {s // 60} min"
    if s < 86400:
        return f"hace {s // 3600} h"
    return f"hace {s // 86400} d"


class Repositorios(QObject):
    cambiado = Signal()                 # resumen, contadores, filtros, último análisis
    actualCambiado = Signal()           # el repo actual y sus detalles
    seleccionCambiada = Signal()
    aviso = Signal(str, str)            # texto, tipo (informacion · positivo · aviso · error) → Mensajes
    registroCambiado = Signal()         # repos-config.yml reescrito
    analizado = Signal(str)             # 2026-11-18: el resumen al terminar un análisis (la ventana sin foco lo notifica)

    def __init__(self, settings, config: ConfigService, consola, tareas, parent=None):
        super().__init__(parent)
        self.settings, self.config_service, self.consola, self.tareas = settings, config, consola, tareas
        self.config: ReposConfig = ReposConfig()
        self._modelo = ModeloRepos(self)
        self._filtrado = ModeloFiltrado(self._modelo, self)
        self._filtro = "todos"
        self._grupo = ""
        self._seleccion: list[str] = []
        self._actual = ""
        self._detalles: dict = {}
        self._analisis_en = 0.0
        self._estados: dict[str, status_service.RepoStatus] = {}
        self._extras: dict[str, dict] = {}          # por repo: actividad, remoto, upstream, sin_seguimiento, conflictos
        self._cambios = ModeloLista(("tipo", "ruta", "detalle", "conflicto", "preparado"), parent=self)
        self._historial = ModeloLista(("hash", "mensaje", "hace", "autor", "fecha"), parent=self)
        self._ramas = ModeloLista(("nombre", "tipo", "actual"), parent=self)
        self._remotos = ModeloLista(("nombre", "url"), parent=self)
        self._conflictos = ModeloLista(("ruta",), parent=self)
        self._hallazgos = ModeloLista(("nombre", "rama", "tipo", "valido", "ignorado", "marcado"), parent=self)
        self._buscando = False
        self.filtrado.aceptar_con(self._acepta)
        self.recargar()
        self.cargar_cache()

    # los modelos, como propiedades constantes: QML los ve (`studio.repositorios.cambios`) y Python también
    modelo = Property(QObject, lambda self: self._modelo, constant=True)
    filtrado = Property(QObject, lambda self: self._filtrado, constant=True)
    cambios = Property(QObject, lambda self: self._cambios, constant=True)
    historial = Property(QObject, lambda self: self._historial, constant=True)
    ramas = Property(QObject, lambda self: self._ramas, constant=True)
    remotos = Property(QObject, lambda self: self._remotos, constant=True)
    conflictos = Property(QObject, lambda self: self._conflictos, constant=True)
    hallazgos = Property(QObject, lambda self: self._hallazgos, constant=True)

    # ------------------------------------------------------- descubrimiento
    # 2026-11-10: lo que hay en el directorio base y no está en el registro (`config_service.descubrir`). Nada se
    # registra sin que alguien lo marque; los no deseados se ignoran (preferencias del usuario, no el registro).
    descubiertoCambiado = Signal()

    @Property(bool, notify=descubiertoCambiado)
    def buscando(self) -> bool:
        return self._buscando

    @Property(int, notify=descubiertoCambiado)
    def sinRegistrar(self) -> int:
        """Los sanos y no ignorados: lo que cuenta el aviso del panel."""
        return sum(1 for h in self._hallazgos.todas() if h["valido"] and not h["ignorado"])

    @Property(int, notify=descubiertoCambiado)
    def hallazgosMarcados(self) -> int:
        return sum(1 for h in self._hallazgos.todas() if h["marcado"])

    @Slot()
    def descubrir(self) -> None:
        if self._buscando:
            return
        self._buscando = True
        self.descubiertoCambiado.emit()
        config = self.config_service.load()

        def trabajo(progress_cb=None, cancel_cb=None, message_cb=None):
            return config_service.descubrir(config, cancel_cb=cancel_cb)

        def fallo(e):
            self._buscando = False
            self.descubiertoCambiado.emit()
            self.aviso.emit(f"No se pudo buscar repositorios: {e}", "error")

        self.tareas.funcion("Buscando repositorios sin registrar…", trabajo, al_terminar=self._descubierto, al_fallar=fallo)

    def _descubierto(self, hallazgos) -> None:
        ignorados = set(self.settings.discover_ignored())
        self._hallazgos.poner([{"nombre": h.name, "rama": h.branch, "tipo": h.tipo, "valido": h.valido,
                                "ignorado": h.name in ignorados, "marcado": h.valido and h.name not in ignorados}
                               for h in hallazgos])
        self._buscando = False
        self.descubiertoCambiado.emit()

    @Slot(int, bool)
    def marcarHallazgo(self, indice: int, valor: bool) -> None:
        if valor and not self._hallazgos.fila(indice).get("valido"):
            return                                          # un dañado no se marca (no tiene commits que sincronizar)
        self._hallazgos.actualizar(indice, marcado=bool(valor))
        self.descubiertoCambiado.emit()

    @Slot(bool)
    def marcarHallazgos(self, valor: bool) -> None:
        """Todos o ninguno; «todos» deja fuera los dañados (HEAD no resuelve) y los ignorados."""
        for i, h in enumerate(self._hallazgos.todas()):
            self._hallazgos.actualizar(i, marcado=bool(valor) and h["valido"] and not h["ignorado"])
        self.descubiertoCambiado.emit()

    @Slot(result=int)
    def registrarHallazgos(self) -> int:
        """Alta de los marcados en una sola escritura de repos-config.yml; devuelve cuántos."""
        marcados = [h for h in self._hallazgos.todas() if h["marcado"] and h["valido"]]     # un dañado no se registra
        nuevos = [h for h in marcados if not self.config.find(h["nombre"])]
        if not nuevos:
            return 0
        self.config.repos.extend(RepoEntry(name=h["nombre"], branch=h["rama"]) for h in nuevos)
        self._guardar(f"alta de {len(nuevos)} descubiertos")
        if ignorados := set(self.settings.discover_ignored()) & {h["nombre"] for h in nuevos}:
            self.settings.set_discover_ignored([n for n in self.settings.discover_ignored() if n not in ignorados])
        self._hallazgos.poner([h for h in self._hallazgos.todas() if h not in nuevos])
        self.descubiertoCambiado.emit()
        self.reanalizar([h["nombre"] for h in nuevos])      # 2026-11-10: sin esto quedaban «sin analizar» (?) hasta F5
        return len(nuevos)

    @Slot(result=int)
    def ignorarNoMarcados(self) -> int:
        """Los sanos sin marcar dejan de contar en el aviso (siguen en la lista, como ignorados)."""
        nombres = [h["nombre"] for h in self._hallazgos.todas() if h["valido"] and not h["marcado"] and not h["ignorado"]]
        if nombres:
            self.settings.set_discover_ignored(self.settings.discover_ignored() + nombres)
            for i, h in enumerate(self._hallazgos.todas()):
                if h["nombre"] in nombres:
                    self._hallazgos.actualizar(i, ignorado=True)
            self.descubiertoCambiado.emit()
        return len(nombres)

    @Slot()
    def olvidarIgnorados(self) -> None:
        self.settings.set_discover_ignored([])
        for i in range(self._hallazgos.filas):
            self._hallazgos.actualizar(i, ignorado=False)
        self.descubiertoCambiado.emit()

    # ------------------------------------------------------------ registro
    def recargar(self) -> None:
        self.config = self.config_service.load()
        self._reconstruir()

    def _reconstruir(self) -> None:
        filas = []
        for r in self.config.repos:
            e = self._extras.get(r.name, {})
            filas.append(fila_de(r.name, self.config.repo_path(r.name), r.branch, r.enabled, self._estados.get(r.name),
                                 conflictos=e.get("conflictos", 0), actividad=e.get("actividad", ""),
                                 remoto=e.get("remoto", ""), upstream=e.get("upstream", ""),
                                 sin_seguimiento=e.get("sin_seguimiento", 0), grupo=r.group, wip=e.get("wip", [])))
        # por grupo (la raíz primero) y nombre: el panel de repositorios los muestra por secciones contiguas
        filas.sort(key=lambda f: (f["grupo"] != "(raíz)", f["grupo"].lower(), f["nombre"].lower()))
        self.modelo.poner(filas)
        self.filtrado.invalidate()
        self.cambiado.emit()
        if self._actual and self.modelo.indice_de(self._actual) < 0:
            self._actual = ""
            self.actualCambiado.emit()

    def _guardar(self, mensaje: str) -> None:
        self.config_service.save(self.config)
        self.consola.registrar("ok", f"repos-config.yml actualizado: {mensaje}")
        self.recargar()
        self.registroCambiado.emit()

    @Slot(str, str, result=str)
    def anadir(self, nombre: str, rama: str) -> str:
        """Alta en el registro; devuelve el error (vacío si fue bien)."""
        nombre = nombre.strip().strip("/")
        if not nombre:
            return "Indica el nombre de la carpeta del repositorio."
        if self.config.find(nombre):
            return f"«{nombre}» ya está en el registro."
        self.config.repos.append(RepoEntry(name=nombre, branch=rama.strip() or "main"))
        self._guardar(f"alta de {nombre}")
        return ""

    @Slot(result=int)
    def quitarSeleccion(self) -> int:
        nombres = set(self._seleccion or ([self._actual] if self._actual else []))
        if not nombres:
            return 0
        self.config.repos = [r for r in self.config.repos if r.name not in nombres]
        self._seleccion = []
        self._guardar("baja de " + ", ".join(sorted(nombres)))
        self.seleccionCambiada.emit()
        self.descubrir()                     # los quitados vuelven a la lista de sin registrar
        return len(nombres)

    @Slot()
    def alternarHabilitado(self) -> None:
        nombres = self._seleccion or ([self._actual] if self._actual else [])
        cambiados = []
        for n in nombres:
            e = self.config.find(n)
            if e:
                e.enabled = not e.enabled
                cambiados.append(n)
        if cambiados:
            self._guardar("activar/desactivar " + ", ".join(cambiados))

    @Slot(str, str, bool, str, result=str)
    def configurar(self, nombre: str, rama: str, habilitado: bool, grupo: str = "") -> str:
        e = self.config.find(nombre)
        if not e:
            return f"«{nombre}» no está en el registro."
        e.branch, e.enabled, e.group = (rama.strip() or "main"), bool(habilitado), grupo.strip()
        self._guardar(f"configuración de {nombre}")
        return ""

    @Slot(str, result=int)
    def agruparSeleccion(self, grupo: str) -> int:
        """2026-11-10: pone el mismo grupo a la selección (o al actual); vacío lo quita. Una sola escritura."""
        nombres = self._seleccion or ([self._actual] if self._actual else [])
        entradas = [e for e in (self.config.find(n) for n in nombres) if e]
        for e in entradas:
            e.group = grupo.strip()
        if entradas:
            self._guardar(f"grupo «{grupo.strip() or '(sin grupo)'}» para {len(entradas)}")
        return len(entradas)

    @Property("QVariantList", notify=cambiado)
    def gruposRegistro(self) -> list:
        """Los grupos que ya usa el registro (para elegir uno al configurar)."""
        return sorted({r.group for r in self.config.repos if r.group}, key=str.lower)

    @Slot(str, result=str)
    def fijarDirectorioBase(self, ruta: str) -> str:
        ruta = ruta.strip()
        if not ruta:
            return "Indica el directorio base."
        self.config.base_dir = os.path.expanduser(ruta)
        self._guardar(f"directorio base {ruta}")
        return ""

    # ------------------------------------------------------------ análisis
    @Slot()
    def analizar(self) -> None:
        self._analizar([r.name for r in self.config.repos])

    def reanalizar(self, nombres: list[str]) -> None:
        self._analizar([n for n in nombres if self.config.find(n)])

    def _analizar(self, nombres: list[str]) -> None:
        if not nombres:
            return
        self.recargar()
        fetch = self.settings.fetch_on_status()
        config = self.config
        entradas = [config.find(n) for n in nombres]

        def trabajo(progress_cb=None, cancel_cb=None, message_cb=None):
            parcial = ReposConfig(base_dir=config.base_dir, default_commit_message=config.default_commit_message,
                                  repos=[e for e in entradas if e])
            estados = status_service.collect_all(parcial, fetch=fetch, progress_cb=progress_cb, cancel_cb=cancel_cb,
                                                 message_cb=message_cb)
            extras = {}
            for s in estados:
                if s.status in (status_service.STATUS_MISSING, status_service.STATUS_NOT_REPO):
                    continue
                archivos = git_service.changed_files(s.path) if s.uncommitted else []
                remotos = git_service.remotes(s.path)
                extras[s.name] = {
                    "conflictos": sum(1 for a in archivos if a["conflicto"]),
                    "sin_seguimiento": sum(1 for a in archivos if a["tipo"] == "?"),
                    "actividad": git_service.last_commit_relative(s.path),
                    "remoto": (remotos[0]["url"] if remotos else ""),
                    "upstream": git_service.upstream_of(s.path, s.branch) if s.branch not in ("", "?") else "",
                    "wip": git_service.wip_branches(s.path),          # 2026-11-18: N 11.9, las de más de 7 días
                }
            return estados, extras

        self.tareas.funcion("Analizando repositorios…", trabajo, al_terminar=self._analizado,
                            al_fallar=lambda e: self.aviso.emit(f"No se pudo analizar: {e}", "error"))

    def _analizado(self, resultado) -> None:
        estados, extras = resultado
        for s in estados:
            self._estados[s.name] = s
        self._extras.update(extras)
        self._analisis_en = time.time()
        self._reconstruir()
        self.guardar_cache()
        c = self.modelo.contadores()
        texto = (f"Analizados {len(estados)} repositorios · {c['sincronizados']} sincronizados · "
                 f"{c['con_cambios']} con cambios · {c['sin_enviar']} sin enviar · {c['por_traer']} por traer")
        if c["wip_vencidas"]:
            texto += f" · {c['wip_vencidas']} con ramas wip de más de 7 días"
        self.consola.registrar("ok", texto)
        self.analizado.emit(texto)
        if self._actual:
            self.recargarDetalles()
        for s in estados:
            e = extras.get(s.name, {})
            if e.get("conflictos"):
                self.aviso.emit(f"{s.name}: {e['conflictos']} archivo(s) en conflicto; resuélvelos antes de sincronizar.", "aviso")

    # --------------------------------------------------------------- caché
    def _ruta_cache(self) -> Path:
        base = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.CacheLocation) or os.path.expanduser("~/.cache")
        return Path(base) / "estado-repositorios.json"

    def guardar_cache(self) -> None:
        try:
            datos = {"cuando": self._analisis_en,
                     "estados": {n: s.__dict__ for n, s in self._estados.items()},
                     "extras": self._extras}
            self._ruta_cache().parent.mkdir(parents=True, exist_ok=True)
            self._ruta_cache().write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
        except OSError as exc:
            self.consola.registrar("warn", f"No se pudo guardar la caché del análisis: {exc}")

    def cargar_cache(self) -> None:
        ruta = self._ruta_cache()
        if not ruta.is_file():
            return
        try:
            datos = json.loads(ruta.read_text(encoding="utf-8"))
            self._estados = {n: status_service.RepoStatus(**s) for n, s in datos.get("estados", {}).items()}
            self._extras = datos.get("extras", {})
            self._analisis_en = float(datos.get("cuando", 0))
            self._reconstruir()
        except (OSError, ValueError, TypeError) as exc:
            self.consola.registrar("warn", f"Caché del análisis ilegible: {exc}")

    # ------------------------------------------------------ filtros y grupos
    def _acepta(self, fila: int) -> bool:
        f = self.modelo.fila(fila)
        if not f:
            return False
        if self._grupo and f["grupo"] != self._grupo:
            return False
        if self._filtro == "cambios":
            return f["habilitado"] and (f["modificados"] > 0 or f["clave"] in ("cambios", "conflicto"))
        if self._filtro == "enviar":
            return f["habilitado"] and f["adelante"] > 0
        if self._filtro == "traer":
            return f["habilitado"] and f["atras"] > 0
        if self._filtro == "problemas":
            return f["habilitado"] and f["clave"] in ("no_encontrado", "no_repo", "conflicto", "divergido")
        if self._filtro == "wip":
            return bool(f["wip_vencidas"])
        if self._filtro == "desactivados":
            return not f["habilitado"]
        return True

    @Slot(str)
    def fijarFiltro(self, nombre: str) -> None:
        if nombre.startswith("grupo:"):
            self._grupo = nombre[6:]
            self._filtro = "todos"
        else:
            self._filtro = nombre if nombre in dict((f[0], f) for f in FILTROS) else "todos"
            self._grupo = ""
        self.filtrado.aceptar_con(self._acepta)
        self.cambiado.emit()

    @Property(str, notify=cambiado)
    def filtro(self) -> str:
        return f"grupo:{self._grupo}" if self._grupo else self._filtro

    @Property("QVariantList", notify=cambiado)
    def filtros(self) -> list:
        c = self.modelo.contadores()
        cuenta = {"todos": c["total"], "cambios": c["con_cambios"], "enviar": c["sin_enviar"], "traer": c["por_traer"],
                  "problemas": c["problemas"] + c["conflictos"], "wip": c["wip_vencidas"], "desactivados": c["desactivados"]}
        return [{"nombre": n, "texto": t, "icono": i, "contador": cuenta[n]} for n, t, i in FILTROS
                if n not in ("problemas", "wip") or cuenta[n] > 0]

    @Property("QVariantList", notify=cambiado)
    def grupos(self) -> list:
        filas = self.modelo.todas()
        return [{"nombre": f"grupo:{g}", "texto": g, "icono": "folder",
                 "contador": sum(1 for f in filas if f["grupo"] == g)} for g in self.modelo.contadores()["grupos"]]

    @Property(str, notify=cambiado)
    def resumen(self) -> str:
        c = self.modelo.contadores()
        partes = [f"{c['total']} repositorios"]
        if c["sin_analizar"] == c["total"] - c["desactivados"] and c["total"]:
            partes.append("sin analizar (F5)")
        else:
            partes += [f"{c['sincronizados']} sincronizados", f"{c['con_cambios']} con cambios",
                       f"{c['sin_enviar']} sin enviar", f"{c['por_traer']} por traer"]
            if c["conflictos"]:
                partes.append(f"{c['conflictos']} en conflicto")
            if c["problemas"]:
                partes.append(f"{c['problemas']} con problemas")
            if c["wip_vencidas"]:
                partes.append(f"{c['wip_vencidas']} con ramas wip vencidas")
        if c["desactivados"]:
            partes.append(f"{c['desactivados']} desactivados")
        if self._analisis_en:
            partes.append(f"analizado {hace(time.time() - self._analisis_en)}")
        return " · ".join(partes)

    @Property(str, notify=cambiado)
    def haceAnalisis(self) -> str:
        """«hace 3 min» desde el último análisis («nunca» si no lo hubo)."""
        return hace(time.time() - self._analisis_en) if self._analisis_en else "nunca"

    @Property(str, notify=cambiado)
    def directorioBase(self) -> str:
        return self.config.base_dir

    @Property(str, notify=cambiado)
    def mensajePorOmision(self) -> str:
        return self.config.default_commit_message

    @Property(int, notify=cambiado)
    def total(self) -> int:
        return self.modelo.rowCount()

    # ----------------------------------------------------- selección y actual
    @Slot("QVariantList")
    def fijarSeleccion(self, filas_visibles) -> None:
        nombres = []
        for v in filas_visibles:
            f = self.modelo.fila(self.filtrado.filaOrigen(int(v)))
            if f:
                nombres.append(f["nombre"])
        if nombres != self._seleccion:
            self._seleccion = nombres
            self.seleccionCambiada.emit()

    @Slot(int)
    def fijarActual(self, fila_visible: int) -> None:
        f = self.modelo.fila(self.filtrado.filaOrigen(fila_visible)) if fila_visible >= 0 else {}
        nombre = f.get("nombre", "")
        if nombre != self._actual:
            self._actual = nombre
            self.recargarDetalles()

    @Slot(str, result=int)
    def filaVisibleDe(self, nombre: str) -> int:
        i = self.modelo.indice_de(nombre)
        return self.filtrado.filaVisible(i) if i >= 0 else -1

    @Property("QVariantList", notify=seleccionCambiada)
    def seleccion(self) -> list:
        return list(self._seleccion)

    def nombres_objetivo(self) -> list[str]:
        """Sobre qué opera una orden: la selección, si no el actual, si no todos los habilitados."""
        if self._seleccion:
            return list(self._seleccion)
        if self._actual:
            return [self._actual]
        return [r.name for r in self.config.enabled_repos()]

    @Property(str, notify=actualCambiado)
    def actual(self) -> str:
        return self._actual

    @Property("QVariantMap", notify=actualCambiado)
    def detalles(self) -> dict:
        return dict(self._detalles)

    @Property(str, notify=actualCambiado)
    def contexto(self) -> str:
        d = self._detalles
        if not d:
            return ""
        return d["nombre"] + (f" · {d['rama']}" if d.get("rama") else "")

    @Property(bool, notify=actualCambiado)
    def hayCambios(self) -> bool:
        return self.cambios.filas > 0

    @Property(bool, notify=actualCambiado)
    def hayConflictos(self) -> bool:
        return self.conflictos.filas > 0

    @Slot()
    def recargarDetalles(self) -> None:
        i = self.modelo.indice_de(self._actual)
        if i < 0:
            self._detalles = {}
            for m in (self.cambios, self.historial, self.ramas, self.remotos, self.conflictos):
                m.poner([])
            self.actualCambiado.emit()
            return
        fila = self.modelo.fila(i)
        ruta = fila["ruta"]
        if not git_service.is_repo(ruta):
            self._detalles = dict(fila, ultimo_analisis=hace(time.time() - self._analisis_en) if self._analisis_en else "nunca")
            for m in (self.cambios, self.historial, self.ramas, self.remotos, self.conflictos):
                m.poner([])
            self.actualCambiado.emit()
            return

        def trabajo(progress_cb=None, cancel_cb=None, message_cb=None):
            archivos = git_service.changed_files(ruta)
            cifras = git_service.numstat(ruta)
            for a in archivos:
                a["detalle"] = "nuevo" if a["tipo"] == "?" else cifras.get(a["ruta"], "")
            return {"archivos": archivos, "historial": git_service.log_entries(ruta, 50), "ramas": git_service.branches(ruta),
                    "remotos": git_service.remotes(ruta), "upstream": git_service.upstream_of(ruta, fila["rama"])}

        nombre = fila["nombre"]
        self.tareas.funcion(f"Detalles de {nombre}", trabajo, silenciosa=True,
                            al_terminar=lambda d, n=nombre: self._detalles_listos(n, d))

    def _detalles_listos(self, nombre: str, d: dict) -> None:
        if nombre != self._actual:
            return
        fila = self.modelo.fila(self.modelo.indice_de(nombre))
        self.cambios.poner(d["archivos"])
        self.historial.poner(d["historial"])
        r = d["ramas"]
        self.ramas.poner([{"nombre": b, "tipo": "local", "actual": b == r["actual"]} for b in r["locales"]]
                         + [{"nombre": b, "tipo": "remota", "actual": False} for b in r["remotas"]]
                         + [{"nombre": t, "tipo": "etiqueta", "actual": False} for t in r["etiquetas"]])
        self.remotos.poner(d["remotos"])
        self.conflictos.poner([{"ruta": a["ruta"]} for a in d["archivos"] if a["conflicto"]])
        self._detalles = dict(fila, upstream=d["upstream"], locales=len(r["locales"]), remotas=len(r["remotas"]),
                              etiquetas=len(r["etiquetas"]), remoto=(d["remotos"][0]["url"] if d["remotos"] else "—"),
                              ultimo_analisis=hace(time.time() - self._analisis_en) if self._analisis_en else "nunca",
                              sin_seguimiento=sum(1 for a in d["archivos"] if a["tipo"] == "?"),
                              modificados=sum(1 for a in d["archivos"] if a["tipo"] != "?"))
        self.actualCambiado.emit()

    # ---------------------------------------------------- operaciones locales
    @Slot(str, result=str)
    def diferencia(self, ruta: str) -> str:
        d = self._detalles
        if not d:
            return ""
        archivo = next((a for a in self.cambios.todas() if a["ruta"] == ruta), None)
        return git_service.file_diff(d["ruta"], ruta, untracked=bool(archivo and archivo["tipo"] == "?"))

    @Slot(str, result=str)
    def cambiarRama(self, rama: str) -> str:
        d = self._detalles
        if not d:
            return "Ningún repositorio seleccionado."
        r = git_service.checkout(d["ruta"], rama)
        self.consola.escribir(f"$ git -C {d['ruta']} checkout {rama}", "cmd")
        self.consola.escribir(r.output, "out" if r.ok else "err")
        if r.ok:
            self.reanalizar([d["nombre"]])
        return "" if r.ok else r.output

    @Slot(str, result=str)
    def crearRama(self, nombre: str) -> str:
        d = self._detalles
        if not d or not nombre.strip():
            return "Indica el nombre de la rama."
        r = git_service.create_branch(d["ruta"], nombre.strip())
        self.consola.escribir(f"$ git -C {d['ruta']} checkout -b {nombre.strip()}", "cmd")
        self.consola.escribir(r.output, "out" if r.ok else "err")
        if r.ok:
            self.reanalizar([d["nombre"]])
        return "" if r.ok else r.output

    @Slot(str, str, result=str)
    def anadirRemoto(self, nombre: str, url: str) -> str:
        d = self._detalles
        if not d or not nombre.strip() or not url.strip():
            return "Indica nombre y URL."
        r = git_service.add_remote(d["ruta"], nombre.strip(), url.strip())
        if r.ok:
            self.recargarDetalles()
        return "" if r.ok else r.output

    @Slot(str, result=str)
    def quitarRemoto(self, nombre: str) -> str:
        d = self._detalles
        if not d:
            return "Ningún repositorio seleccionado."
        r = git_service.remove_remote(d["ruta"], nombre)
        if r.ok:
            self.recargarDetalles()
        return "" if r.ok else r.output

    @Slot()
    def abrirTerminal(self) -> None:
        ruta = self.config.repo_path(self._actual) if self._actual else ""
        if not ruta or not os.path.isdir(ruta):
            return
        if shutil.which("konsole"):
            subprocess.Popen(["konsole", "--workdir", ruta])
        elif shutil.which("x-terminal-emulator"):
            subprocess.Popen(["x-terminal-emulator"], cwd=ruta)
        else:
            self.aviso.emit("No se encontró un emulador de terminal (konsole).", "aviso")

    # ---------------------------------------------------------------- paleta
    def entradas_paleta(self, texto: str) -> list[dict]:
        """«Ir a <repo>» para la paleta de órdenes."""
        salida = []                     # la afinidad con el texto la mide la paleta (gui_comun.acciones.buscar)
        for f in self.modelo.todas()[:300]:
            salida.append({"nombre": f"ir.{f['nombre']}", "texto": f"Ir a {f['nombre']}", "grupo": "Repositorios",
                           "icono": "folder-git", "ejecutar": lambda n=f["nombre"]: self._ir_a(n)})
        return salida

    irA = Signal(str)        # QML selecciona la fila y abre los detalles

    def _ir_a(self, nombre: str) -> None:
        self.fijarFiltro("todos")
        self.irA.emit(nombre)
