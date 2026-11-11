"""
services/config_service.py — Registro central de repositorios.

Port fiel del parser YAML ligero de script_git_sync_respos (este repo, git-studio)/
lib/config.sh: mismo archivo (repos-config.yml), mismo formato de dos y
cuatro espacios, mismos valores por defecto. La GUI y los scripts CLI
sync.sh / status.sh comparten este archivo, por lo que un repo agregado
desde la aplicación queda disponible de inmediato en la línea de comandos
y viceversa.

Añade lo que la GUI exige: escritura del archivo (alta/baja/edición de
repos) conservando el formato documentado que el parser Bash entiende, y
el descubrimiento de los repos del directorio base que no están en él
(`descubrir`, el mismo que `status.sh --descubrir`).
"""

import os
import re
from dataclasses import dataclass, field
from pathlib import Path

from git_app.utils.paths import REPOS_CONFIG_FILE

DEFAULT_COMMIT_MESSAGE = "update: sincronización automática de contenidos"

_RE_BASE_DIR = re.compile(r"^base_directory:\s*(.*?)\s*$")
_RE_DEFAULT_MSG = re.compile(r'^default_commit_message:\s*"?(.*?)"?\s*$')
_RE_NAME = re.compile(r"^  - name:\s*(.*?)\s*$")
_RE_BRANCH = re.compile(r"^    branch:\s*(.*?)\s*$")
_RE_ENABLED = re.compile(r"^    enabled:\s*(.*?)\s*$")
_RE_GROUP = re.compile(r"^    group:\s*(.*?)\s*$")
_RE_COMENTARIO = re.compile(r"\s+#.*$")


def _sin_comentario(linea: str) -> str:
    """N-03 (2026-11-03): un comentario en la misma línea (« # …», con espacio antes) no es parte del valor; un valor
    entre comillas se toma entero (puede llevar #). Igual que `lib/config.sh`."""
    clave, sep, valor = linea.partition(":")
    if sep and valor.strip().startswith('"'):
        cierre = valor.find('"', valor.find('"') + 1)
        return linea if cierre < 0 else clave + sep + valor[:cierre + 1]
    return _RE_COMENTARIO.sub("", linea)


@dataclass
class RepoEntry:
    name: str
    branch: str = "main"
    enabled: bool = True
    group: str = ""            # 2026-11-10: el grupo del panel; vacío, el de la carpeta (`web/_pubs`) o «(raíz)»


@dataclass
class ReposConfig:
    base_dir: str = ""
    default_commit_message: str = DEFAULT_COMMIT_MESSAGE
    repos: list[RepoEntry] = field(default_factory=list)

    def repo_path(self, name: str) -> str:
        return os.path.join(self.base_dir, name)

    def enabled_repos(self) -> list[RepoEntry]:
        return [r for r in self.repos if r.enabled]

    def find(self, name: str) -> RepoEntry | None:
        for repo in self.repos:
            if repo.name == name:
                return repo
        return None


class ConfigService:
    """Lee y escribe repos-config.yml (el mismo que usan los scripts CLI)."""

    def __init__(self, config_file: str | Path | None = None):
        self.config_file = Path(config_file or REPOS_CONFIG_FILE)

    # ------------------------------------------------------------- lectura
    def load(self) -> ReposConfig:
        """Port de config_load(): parsea base_directory,
        default_commit_message y la lista de repositorios."""
        config = ReposConfig()
        if not self.config_file.is_file():
            return config

        current: RepoEntry | None = None
        for line in self.config_file.read_text(encoding="utf-8").splitlines():
            if line.lstrip().startswith("#"):
                continue
            line = _sin_comentario(line)
            if match := _RE_NAME.match(line):
                current = RepoEntry(name=match.group(1))
                config.repos.append(current)
            elif (match := _RE_BRANCH.match(line)) and current:
                current.branch = match.group(1)
            elif (match := _RE_ENABLED.match(line)) and current:
                current.enabled = match.group(1) == "true"
            elif (match := _RE_GROUP.match(line)) and current:
                current.group = match.group(1)
            elif match := _RE_BASE_DIR.match(line):
                # Expandir ~ sin depender de eval (igual que el Bash)
                config.base_dir = os.path.expanduser(match.group(1))
            elif match := _RE_DEFAULT_MSG.match(line):
                config.default_commit_message = (
                    match.group(1) or DEFAULT_COMMIT_MESSAGE)
        return config

    # ------------------------------------------------------------ escritura
    def save(self, config: ReposConfig) -> None:
        """Regenera repos-config.yml en el FORMATO REQUERIDO que documenta
        el propio archivo (2 espacios + '- name:', 4 espacios para branch
        y enabled), para que el parser ligero de lib/config.sh lo siga
        entendiendo sin cambios."""
        lines = [
            "# =============================================================================",
            "# repos-config.yml — Configuración de git-sync",
            "# =============================================================================",
            "# Compartido entre Git Studio (GUI) y los scripts CLI sync.sh / status.sh.",
            "# Editable a mano o desde la página «Repositorios» de la aplicación.",
            "#",
            "# FORMATO REQUERIDO (el parser es ligero, no es YAML genérico):",
            "#   - 'name' con exactamente 2 espacios + \"- \" antes",
            "#   - 'branch', 'enabled' y 'group' con exactamente 4 espacios antes",
            "#   - 'group' (opcional) solo agrupa en Git Studio; los scripts lo ignoran",
            "#   - No uses comillas, anchors, listas inline ni anidación adicional",
            "# =============================================================================",
            "",
            "# Directorio base donde están todos los repositorios (una carpeta por repo)",
            f"base_directory: {self._contract_home(config.base_dir)}",
            "",
            "# Lista de repositorios a gestionar",
            "repositories:",
            "",
        ]
        for repo in config.repos:
            lines.append(f"  - name: {repo.name}")
            lines.append(f"    branch: {repo.branch}")
            lines.append(f"    enabled: {'true' if repo.enabled else 'false'}")
            if repo.group:
                lines.append(f"    group: {repo.group}")
            lines.append("")

        lines.append("# Mensaje de commit por defecto cuando no se pasa -m")
        lines.append(
            f'default_commit_message: "{config.default_commit_message}"')
        lines.append("")
        self.config_file.write_text("\n".join(lines), encoding="utf-8")

    @staticmethod
    def _contract_home(path: str) -> str:
        home = os.path.expanduser("~")
        if path.startswith(home):
            return "~" + path[len(home):]
        return path


# ------------------------------------------------------------ descubrimiento
# 2026-11-10: el registro se escribía a mano y se quedaba atrás (24 de unos 70 repos). `descubrir()` recorre el
# directorio base y dice qué repositorios hay en el disco que no están en el registro; no escribe nada: el alta la
# decide quien mira la lista. Port de `config_discover` de lib/config.sh (`status.sh --descubrir`): mismas reglas.

PROFUNDIDAD_DESCUBRIR = 3          # web/_pubs/axiomata está a 3 niveles del directorio base
# además de toda carpeta oculta (.git, .worktrees, .quarto, .build, .venv, .obsidian…), que tampoco se recorre
NO_SE_RECORRE = frozenset({"node_modules", "_site", "_freeze", "site_libs", "__pycache__", "venv"})

ESTADO_OK = "ok"
ESTADO_DANADO = "dañado"           # .git presente, pero HEAD no resuelve (sin commits o rama rota)


@dataclass
class Hallazgo:
    name: str                      # relativo al directorio base, como en el registro
    branch: str = "main"
    tipo: str = "repositorio"      # repositorio · submódulo
    estado: str = ESTADO_OK

    @property
    def valido(self) -> bool:
        return self.estado == ESTADO_OK


def _tipo_de_git(carpeta: str) -> str | None:
    """`repositorio`, `submódulo` o None (sin `.git`, o un worktree: es otra copia de un repo que ya está)."""
    marca = os.path.join(carpeta, ".git")
    if os.path.isdir(marca):
        return "repositorio"
    if not os.path.isfile(marca):
        return None
    try:
        with open(marca, encoding="utf-8", errors="replace") as f:
            contenido = f.read(400)
    except OSError:
        return None
    if not contenido.startswith("gitdir:"):
        return None
    if "/worktrees/" in contenido:
        return None
    return "submódulo" if "/modules/" in contenido else "repositorio"


def carpetas_con_git(base: str, profundidad: int = PROFUNDIDAD_DESCUBRIR) -> list[tuple[str, str]]:
    """(nombre relativo, tipo) de cada carpeta con `.git` hasta `profundidad` niveles bajo `base`, sin seguir enlaces
    simbólicos ni entrar en carpetas ocultas o generadas. Entra en los repos: hay repos dentro de repos (submódulos)."""
    base = os.path.abspath(os.path.expanduser(base))
    hallados: list[tuple[str, str]] = []
    pila = [(base, 0)]
    while pila:
        carpeta, nivel = pila.pop()
        if nivel > 0 and (tipo := _tipo_de_git(carpeta)):
            hallados.append((os.path.relpath(carpeta, base), tipo))
        if nivel >= profundidad:
            continue
        try:
            entradas = list(os.scandir(carpeta))
        except OSError:
            continue
        for e in entradas:
            if e.name.startswith(".") or e.name in NO_SE_RECORRE:
                continue
            try:
                if e.is_dir(follow_symlinks=False):
                    pila.append((e.path, nivel + 1))
            except OSError:
                continue
    return sorted(hallados)


def descubrir(config: ReposConfig, profundidad: int = PROFUNDIDAD_DESCUBRIR, cancel_cb=None) -> list[Hallazgo]:
    """Los repositorios del directorio base que no están en el registro, con su rama actual y si están sanos."""
    from git_app.services import git_service    # aquí: config_service no depende de git para leer y escribir

    if not config.base_dir or not os.path.isdir(config.base_dir):
        return []
    registrados = {r.name.strip().strip("/") for r in config.repos}
    hallazgos = []
    for nombre, tipo in carpetas_con_git(config.base_dir, profundidad):
        if cancel_cb and cancel_cb():
            break
        if nombre in registrados:
            continue
        ruta = config.repo_path(nombre)
        estado = ESTADO_OK if git_service.has_head(ruta) else ESTADO_DANADO
        hallazgos.append(Hallazgo(name=nombre, branch=rama_principal(ruta) if estado == ESTADO_OK else "main", tipo=tipo,
                                  estado=estado))
    return hallazgos


def rama_principal(ruta: str) -> str:
    """La rama que el registro sincroniza: `main` o `master` si existen en local; si no, la actual. Un repo que hoy está
    en una `wip/…` no debe quedar registrado con ella (sync.sh empujaría ahí)."""
    from git_app.services import git_service
    for rama in ("main", "master"):
        if git_service._run(ruta, "rev-parse", "--verify", "--quiet", f"refs/heads/{rama}").ok:
            return rama
    return git_service.current_branch(ruta).strip() or "main"
