"""
services/git_service.py — Operaciones Git de bajo nivel.

Port fiel de script_git_sync_respos (este repo, git-studio)/lib/git_ops.sh: conserva las
correcciones documentadas allí (Bug 1: detección de cambios en repos sin
HEAD; Bug 2: fetch previo antes de contar ahead/behind; contadores en 0
cuando no hay upstream en vez de fallar) y añade la construcción de URLs
y flags de clonado de script_git_download_respos (este repo, git-studio)/lib/cloner.sh.

Es la ÚNICA implementación de comandos git de la aplicación: sincroniza-
ción, estado, clonado y reportes la reutilizan. Ningún otro módulo debe
invocar git directamente.
"""

import shutil
import subprocess
from dataclasses import dataclass


@dataclass
class GitResult:
    ok: bool
    output: str = ""


def _run(path: str | None, *args: str, timeout: int = 300) -> GitResult:
    """Ejecuta git (-C path) capturando stdout+stderr combinados."""
    argv = ["git"]
    if path:
        argv += ["-C", path]
    argv += list(args)
    try:
        proc = subprocess.run(
            argv, capture_output=True, text=True, errors="replace",
            timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return GitResult(False, str(exc))
    output = (proc.stdout + proc.stderr).strip()
    return GitResult(proc.returncode == 0, output)


def git_available() -> bool:
    return shutil.which("git") is not None


# ------------------------------------------------------------------ estado

def is_repo(path: str) -> bool:
    """Port de git_is_repo()."""
    import os
    return os.path.isdir(os.path.join(path, ".git"))


def current_branch(path: str) -> str:
    return _run(path, "branch", "--show-current").output


def has_upstream(path: str, branch: str) -> bool:
    """Port de git_has_upstream()."""
    return _run(path, "rev-parse", "--abbrev-ref",
                f"{branch}@{{upstream}}").ok


def fetch_remote(path: str) -> bool:
    """Port de git_fetch_remote(): fetch silencioso; si no hay red los
    contadores quedarán en 0 (fallo silencioso, igual que el Bash)."""
    return _run(path, "fetch", "--quiet", "origin", timeout=120).ok


def has_local_changes(path: str) -> bool:
    """Port de git_has_local_changes(), con una corrección adicional al
    original: diff-index HEAD no ve archivos NUEVOS sin trackear, por lo
    que sync.sh omitía repos cuyo único cambio era un archivo nuevo
    (mientras status.sh sí los contaba como «CAMBIOS SIN COMMIT»).
    status --porcelain detecta modificados, staged y nuevos por igual, y
    además funciona en repos sin ningún commit (Bug 1 del original)."""
    return bool(_run(path, "status", "--porcelain").output)


def count_uncommitted(path: str) -> int:
    """Port de git_count_uncommitted(). `--porcelain`, no `--short`: el formato corto obedece a la configuración del
    usuario (`status.branch=true` añade la línea `## rama...origin/rama`, que contaba como un cambio y marcaba
    «CAMBIOS SIN COMMIT» en repos limpios; corregido el 2026-11-01 con el piloto QML, también en lib/git_ops.sh)."""
    output = _run(path, "status", "--porcelain").output
    return len(output.splitlines()) if output else 0


def count_ahead(path: str, branch: str) -> int:
    """Port de git_count_ahead(): 0 si no hay upstream (no falla)."""
    if not has_upstream(path, branch):
        return 0
    result = _run(path, "rev-list", f"origin/{branch}..{branch}", "--count")
    return int(result.output) if result.ok and result.output.isdigit() else 0


def count_behind(path: str, branch: str) -> int:
    """Port de git_count_behind(): 0 si no hay upstream (no falla)."""
    if not has_upstream(path, branch):
        return 0
    result = _run(path, "rev-list", f"{branch}..origin/{branch}", "--count")
    return int(result.output) if result.ok and result.output.isdigit() else 0


def last_commit_summary(path: str) -> str:
    """Port de git_last_commit_summary()."""
    result = _run(path, "log", "-1", "--format=%h – %s (%cr)")
    return result.output if result.ok and result.output else "(sin commits)"


def recent_commit_count(path: str, days: int = 7) -> int:
    """Port de git_recent_commit_count()."""
    result = _run(path, "log", f"--since={days} days ago", "--oneline")
    return len(result.output.splitlines()) if result.output else 0


def status_short(path: str) -> str:
    return _run(path, "status", "--short").output


# ------------------------------------------------------------ mutaciones

def pull(path: str) -> GitResult:
    """Port de git_pull()."""
    return _run(path, "pull", timeout=600)


def add_all(path: str) -> GitResult:
    """Port de git_add_all()."""
    return _run(path, "add", "-A")


def commit(path: str, message: str) -> GitResult:
    """Port de git_commit()."""
    return _run(path, "commit", "-m", message)


def push(path: str) -> GitResult:
    """Port de git_push()."""
    return _run(path, "push", timeout=600)


# ---------------------------------------------------------------- clonado

def build_clone_url(user: str, repo_name: str, protocol: str = "ssh") -> str:
    """Port de build_clone_url() (lib/cloner.sh)."""
    if protocol == "ssh":
        return f"git@github.com:{user}/{repo_name}.git"
    return f"https://github.com/{user}/{repo_name}.git"


def build_clone_flags(depth: str = "1", branch: str = "") -> list[str]:
    """Port de build_clone_flags() (lib/cloner.sh): lista real de
    argumentos, no string spliteado, para que ramas con espacios o
    caracteres glob no se rompan."""
    flags: list[str] = []
    if depth not in ("full", "0"):
        flags += ["--depth", depth]
    if branch:
        flags += ["--branch", branch, "--single-branch"]
    return flags


def clone(url: str, dest_path: str, flags: list[str]) -> GitResult:
    return _run(None, "clone", *flags, url, dest_path, timeout=1800)


# ------------------------------------------------- detalles del repo (piloto QML, 2026-11-01; añadido sin quitar)

_CONFLICTOS = {"DD", "AU", "UD", "UA", "DU", "AA", "UU"}


def changed_files(path: str) -> list[dict]:
    """Los archivos con cambios (`status --porcelain`): tipo (M, A, D, R, ?, U…), ruta y si está en conflicto."""
    salida = _run(path, "status", "--porcelain", "--untracked-files=all").output
    archivos: list[dict] = []
    for linea in salida.splitlines():
        if len(linea) < 4:
            continue
        xy, ruta = linea[:2], linea[3:]
        if " -> " in ruta:
            ruta = ruta.split(" -> ", 1)[1]
        conflicto = xy in _CONFLICTOS
        tipo = "U" if conflicto else ("?" if xy == "??" else (xy[0] if xy[0] != " " else xy[1]))
        archivos.append({"tipo": tipo, "ruta": ruta, "conflicto": conflicto, "preparado": xy[0] not in (" ", "?")})
    return archivos


def numstat(path: str) -> dict[str, str]:
    """{ruta: «+a −b»} de los cambios respecto a HEAD (los archivos nuevos sin seguimiento no aparecen)."""
    resultado = _run(path, "diff", "--numstat", "HEAD")
    cifras: dict[str, str] = {}
    if not resultado.ok:
        return cifras
    for linea in resultado.output.splitlines():
        partes = linea.split("\t")
        if len(partes) == 3:
            mas, menos, ruta = partes
            cifras[ruta] = f"+{mas} −{menos}" if mas != "-" else "binario"
    return cifras


def conflicted_files(path: str) -> list[str]:
    return [a["ruta"] for a in changed_files(path) if a["conflicto"]]


def relativo(marca: int | str, ahora: float | None = None) -> str:
    """«hace 3 d» en español a partir de una marca de tiempo unix (git imprime `%cr` en el idioma del sistema)."""
    import time
    try:
        segundos = int((ahora or time.time()) - int(marca))
    except (TypeError, ValueError):
        return ""
    if segundos < 60:
        return "hace un momento"
    if segundos < 3600:
        return f"hace {segundos // 60} min"
    if segundos < 86400:
        return f"hace {segundos // 3600} h"
    if segundos < 86400 * 30:
        return f"hace {segundos // 86400} d"
    if segundos < 86400 * 365:
        return f"hace {segundos // (86400 * 30)} meses"
    return f"hace {segundos // (86400 * 365)} años"


def log_entries(path: str, count: int = 50) -> list[dict]:
    """Los últimos commits: hash corto, mensaje, hace cuánto (español), autor, fecha ISO."""
    resultado = _run(path, "log", f"-n{count}", "--format=%h%x1f%s%x1f%ct%x1f%an%x1f%ci")
    entradas: list[dict] = []
    if not resultado.ok:
        return entradas
    for linea in resultado.output.splitlines():
        partes = linea.split("\x1f")
        if len(partes) == 5:
            entradas.append({"hash": partes[0], "mensaje": partes[1], "hace": relativo(partes[2]), "autor": partes[3], "fecha": partes[4]})
    return entradas


def branches(path: str) -> dict:
    """{'actual': str, 'locales': [str], 'remotas': [str], 'etiquetas': [str]}."""
    actual = current_branch(path)
    locales = [l for l in _run(path, "for-each-ref", "--format=%(refname:short)", "refs/heads").output.splitlines() if l]
    remotas = [l for l in _run(path, "for-each-ref", "--format=%(refname:short)", "refs/remotes").output.splitlines()
               if l and not l.endswith("/HEAD")]
    etiquetas = [l for l in _run(path, "tag", "--list", "--sort=-creatordate").output.splitlines() if l]
    return {"actual": actual, "locales": locales, "remotas": remotas, "etiquetas": etiquetas}


def upstream_of(path: str, branch: str) -> str:
    resultado = _run(path, "rev-parse", "--abbrev-ref", f"{branch}@{{upstream}}")
    return resultado.output if resultado.ok else ""


def remotes(path: str) -> list[dict]:
    """[{nombre, url}] (la URL de fetch)."""
    vistos: dict[str, str] = {}
    for linea in _run(path, "remote", "-v").output.splitlines():
        partes = linea.split()
        if len(partes) >= 2 and partes[0] not in vistos:
            vistos[partes[0]] = partes[1]
    return [{"nombre": n, "url": u} for n, u in vistos.items()]


def add_remote(path: str, name: str, url: str) -> GitResult:
    return _run(path, "remote", "add", name, url)


def remove_remote(path: str, name: str) -> GitResult:
    return _run(path, "remote", "remove", name)


def checkout(path: str, branch: str) -> GitResult:
    return _run(path, "checkout", branch)


def create_branch(path: str, name: str) -> GitResult:
    return _run(path, "checkout", "-b", name)


def commit_all(path: str, message: str) -> GitResult:
    """`add -A` + `commit -m` (lo que hace la sincronización, sin pull ni push)."""
    resultado = add_all(path)
    if not resultado.ok:
        return resultado
    return commit(path, message)


def file_diff(path: str, ruta: str, untracked: bool = False) -> str:
    if untracked:
        return _run(path, "diff", "--no-index", "--", "/dev/null", ruta).output
    return _run(path, "diff", "HEAD", "--", ruta).output


def last_commit_relative(path: str) -> str:
    """«hace 3 d»: la fecha relativa del último commit (en español), para la columna Actividad."""
    resultado = _run(path, "log", "-1", "--format=%ct")
    return relativo(resultado.output) if resultado.ok and resultado.output else ""
