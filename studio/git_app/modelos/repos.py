"""git_app/modelos/repos.py — la tabla de repositorios: un QAbstractTableModel con roles semánticos para QML.

Cada fila nace de una entrada de `repos-config.yml` (nombre, rama, habilitado) y, cuando hay análisis, de su
`status_service.RepoStatus` (rama real, estado, modificados, ↑, ↓, último commit). El estado se traduce a una
clave (`ok`, `cambios`, `enviar`, `traer`, `divergido`, `conflicto`, `no_encontrado`, `no_repo`, `off`,
`sin_analizar`), un texto, un nivel semántico (positivo · neutro · activo · negativo · inactivo) y un emblema del
tema de iconos (los mismos que el complemento de git de Dolphin). El color lo pone QML a partir del nivel.
"""

from __future__ import annotations

from gui_comun.qt import QAbstractTableModel, QByteArray, QModelIndex, Qt, Signal, Slot, rol

from git_app.services.status_service import (STATUS_BEHIND, STATUS_CLEAN, STATUS_DIVERGED, STATUS_MISSING,
                                             STATUS_NOT_REPO, STATUS_UNCOMMITTED, STATUS_UNPUSHED, RepoStatus)

COLUMNAS = ("Repositorio", "Rama", "Estado", "Cambios", "↑", "↓", "Último commit", "Actividad", "Ruta", "Remoto")
C_NOMBRE, C_RAMA, C_ESTADO, C_CAMBIOS, C_ADELANTE, C_ATRAS, C_ULTIMO, C_ACTIVIDAD, C_RUTA, C_REMOTO = range(10)

# clave → (texto, nivel, emblema)
ESTADOS = {
    "ok": ("Sincronizado", "positivo", "vcs-normal"),
    "cambios": ("Cambios sin confirmar", "neutro", "vcs-locally-modified"),
    "enviar": ("Commits sin enviar", "neutro", "vcs-push"),
    "traer": ("Commits por traer", "activo", "vcs-update-required"),
    "divergido": ("Divergido: traer y enviar", "negativo", "vcs-conflicting"),
    "conflicto": ("Conflicto", "negativo", "vcs-conflicting"),
    "no_encontrado": ("No encontrado", "negativo", "emblem-error"),
    "no_repo": ("No es un repositorio git", "negativo", "emblem-warning"),
    "off": ("Desactivado", "inactivo", "emblem-pause"),
    "sin_analizar": ("Sin analizar", "inactivo", "emblem-question"),
}
_CLAVE_DE_ESTADO = {STATUS_CLEAN: "ok", STATUS_UNCOMMITTED: "cambios", STATUS_UNPUSHED: "enviar", STATUS_BEHIND: "traer",
                    STATUS_DIVERGED: "divergido", STATUS_MISSING: "no_encontrado", STATUS_NOT_REPO: "no_repo"}


def grupo_de(nombre: str) -> str:
    """El grupo por prefijo de ruta: `web/_pubs/actus-mercator` → `web/_pubs`; un nombre sin barra → «(raíz)». Es el de
    un repo sin `group:` en el registro (2026-11-10)."""
    return nombre.rsplit("/", 1)[0] if "/" in nombre else "(raíz)"


def fila_de(nombre: str, ruta: str, rama: str, habilitado: bool, estado: RepoStatus | None = None,
            conflictos: int = 0, actividad: str = "", remoto: str = "", upstream: str = "", sin_seguimiento: int = 0,
            grupo: str = "", wip: list | None = None) -> dict:
    """Una fila del modelo a partir de la entrada del registro y, si lo hay, del análisis. `wip` (2026-11-18): las ramas
    `wip/…` del repo con sus días (`git_service.wip_branches`); las que pasan de 7 (N 11.9) van en `wip_vencidas`."""
    if not habilitado:
        clave = "off"
    elif estado is None:
        clave = "sin_analizar"
    elif conflictos:
        clave = "conflicto"
    else:
        clave = _CLAVE_DE_ESTADO.get(estado.status, "sin_analizar")
    texto, nivel, emblema = ESTADOS[clave]
    ultimo = estado.last_commit if estado else ""
    if " – " in ultimo and ultimo.endswith(")"):                 # «c9ec7fe – mensaje (hace 3 días)» → mensaje
        ultimo = ultimo.split(" – ", 1)[1].rsplit(" (", 1)[0]
    return {
        "nombre": nombre, "ruta": ruta, "grupo": grupo.strip() or grupo_de(nombre), "grupo_registro": grupo.strip(),
        "habilitado": habilitado,
        "rama": (estado.branch if estado and estado.branch not in ("", "?") else rama), "rama_registro": rama,
        "upstream": upstream, "clave": clave, "estado": texto, "nivel": nivel, "icono": emblema,
        "modificados": estado.uncommitted if estado else 0, "sin_seguimiento": sin_seguimiento,
        "adelante": estado.ahead if estado else 0, "atras": estado.behind if estado else 0,
        "conflictos": conflictos, "ultimo": ultimo, "ultimo_completo": estado.last_commit if estado else "",
        "actividad": actividad, "remoto": remoto, "analizado": estado is not None,
        "wip": list(wip or []), "wip_vencidas": [w for w in (wip or []) if w.get("vencida")] if habilitado else [],
    }


class ModeloRepos(QAbstractTableModel):
    R_NIVEL, R_HABILITADO, R_ICONO, R_GRUPO, R_NOMBRE, R_CLAVE = (rol(i) for i in range(1, 7))

    filasCambiadas = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._filas: list[dict] = []

    # ------------------------------------------------------------- API
    def poner(self, filas: list[dict]) -> None:
        self.beginResetModel()
        self._filas = list(filas)
        self.endResetModel()
        self.filasCambiadas.emit()

    def actualizar(self, nombre: str, fila: dict) -> None:
        i = self.indice_de(nombre)
        if i < 0:
            return
        self._filas[i] = fila
        self.dataChanged.emit(self.index(i, 0), self.index(i, len(COLUMNAS) - 1))
        self.filasCambiadas.emit()

    def indice_de(self, nombre: str) -> int:
        for i, f in enumerate(self._filas):
            if f["nombre"] == nombre:
                return i
        return -1

    def todas(self) -> list[dict]:
        return list(self._filas)

    @Slot(int, result="QVariantMap")
    def fila(self, indice: int) -> dict:
        return dict(self._filas[indice]) if 0 <= indice < len(self._filas) else {}

    def contadores(self) -> dict:
        """Los números de la barra de estado y del panel de navegación."""
        f = self._filas
        habilitadas = [x for x in f if x["habilitado"]]
        return {
            "total": len(f),
            "sincronizados": sum(1 for x in habilitadas if x["clave"] == "ok"),
            "con_cambios": sum(1 for x in habilitadas if x["modificados"] > 0 or x["clave"] in ("cambios", "conflicto")),
            "sin_enviar": sum(1 for x in habilitadas if x["adelante"] > 0),
            "por_traer": sum(1 for x in habilitadas if x["atras"] > 0),
            "conflictos": sum(1 for x in habilitadas if x["conflictos"] > 0),
            "problemas": sum(1 for x in habilitadas if x["clave"] in ("no_encontrado", "no_repo")),
            "desactivados": sum(1 for x in f if not x["habilitado"]),
            "wip_vencidas": sum(1 for x in habilitadas if x["wip_vencidas"]),
            "sin_analizar": sum(1 for x in habilitadas if not x["analizado"]),
            "grupos": sorted({x["grupo"] for x in f}),
        }

    # ----------------------------------------------------------- modelo
    def rowCount(self, parent=QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self._filas)

    def columnCount(self, parent=QModelIndex()) -> int:
        return 0 if parent.isValid() else len(COLUMNAS)

    def roleNames(self):
        return {Qt.ItemDataRole.DisplayRole: QByteArray(b"display"), self.R_NIVEL: QByteArray(b"nivel"),
                self.R_HABILITADO: QByteArray(b"habilitado"), self.R_ICONO: QByteArray(b"icono"),
                self.R_GRUPO: QByteArray(b"grupo"), self.R_NOMBRE: QByteArray(b"nombre"), self.R_CLAVE: QByteArray(b"clave")}

    def headerData(self, seccion, orientacion, role=Qt.ItemDataRole.DisplayRole):
        if orientacion == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return COLUMNAS[seccion]
        return None

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or not 0 <= index.row() < len(self._filas):
            return None
        f = self._filas[index.row()]
        c = index.column()
        if role == self.R_NIVEL:
            return f["nivel"]
        if role == self.R_HABILITADO:
            return f["habilitado"]
        if role == self.R_GRUPO:
            return f["grupo"]
        if role == self.R_NOMBRE:
            return f["nombre"]
        if role == self.R_CLAVE:
            return f["clave"]
        if role == self.R_ICONO:
            return "folder-git" if c == C_NOMBRE else f["icono"] if c == C_ESTADO else ""
        if role == Qt.ItemDataRole.EditRole:            # para ordenar: números como números
            if c in (C_ADELANTE, C_ATRAS):
                return f["adelante"] if c == C_ADELANTE else f["atras"]
            if c == C_CAMBIOS:
                return f["modificados"]
            if c == C_ESTADO:
                return list(ESTADOS).index(f["clave"])
            return None
        if role == Qt.ItemDataRole.ToolTipRole:
            return f"{f['ruta']}\n{f['estado']} · {f['modificados']} modificados · ↑{f['adelante']} ↓{f['atras']}"
        if role != Qt.ItemDataRole.DisplayRole:
            return None
        if c == C_NOMBRE:
            return f["nombre"]
        if c == C_RAMA:
            return f["rama"] if f["habilitado"] else "—"
        if c == C_ESTADO:
            return f["estado"]
        if c == C_CAMBIOS:
            if not f["habilitado"] or not f["analizado"]:
                return ""
            partes = [f"{f['modificados']} mod." if f["modificados"] else "", f"{f['sin_seguimiento']} sin seg." if f["sin_seguimiento"] else ""]
            texto = " · ".join(p for p in partes if p)
            return texto or "—"
        if c == C_ADELANTE:
            return str(f["adelante"]) if f["adelante"] else ""
        if c == C_ATRAS:
            return str(f["atras"]) if f["atras"] else ""
        if c == C_ULTIMO:
            return f["ultimo"]
        if c == C_ACTIVIDAD:
            return f["actividad"]
        if c == C_RUTA:
            return f["ruta"]
        return f["remoto"]
