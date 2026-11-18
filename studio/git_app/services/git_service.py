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
import os
import subprocess
import time
from dataclasses import dataclass


@dataclass
class GitResult:
    ok: bool
    output: str = ""


def _entorno() -> dict:
    """2026-11-10: las lecturas no toman bloqueos opcionales (GIT_OPTIONAL_LOCKS=0, git ≥ 2.15, pensado para las
    interfaces): `git status` ya no reescribe `.git/index` ni crea `index.lock` al refrescarlo. Sin esto, cada lectura
    tocaba `.git`, el vigilante del repo abierto lo veía y volvía a leer: el historial se rehacía en bucle (25 veces en
    10 s en un repo con cambios), parpadeaba y perdía el clic. Las escrituras (add, commit…) no cambian: sus bloqueos
    no son opcionales."""
    return dict(os.environ, GIT_OPTIONAL_LOCKS="0")


def _run(path: str | None, *args: str, timeout: int = 300) -> GitResult:
    """Ejecuta git (-C path) capturando stdout+stderr combinados."""
    argv = ["git"]
    if path:
        argv += ["-C", path]
    argv += list(args)
    try:
        proc = subprocess.run(
            argv, capture_output=True, text=True, errors="replace",
            timeout=timeout, env=_entorno())
    except (OSError, subprocess.TimeoutExpired) as exc:
        return GitResult(False, str(exc))
    output = (proc.stdout + proc.stderr).strip()
    return GitResult(proc.returncode == 0, output)


def git_available() -> bool:
    return shutil.which("git") is not None


# ------------------------------------------------------------------ estado

def is_repo(path: str) -> bool:
    """Port de git_is_repo(). `.git` puede ser una carpeta o un archivo (`gitdir: …`: un worktree o un submódulo con
    el gitdir fuera; pendientes 2026-11-03: antes se rechazaban)."""
    import os
    marca = os.path.join(path, ".git")
    if os.path.isdir(marca):
        return True
    if os.path.isfile(marca):
        try:
            with open(marca, encoding="utf-8", errors="replace") as f:
                return f.read(200).startswith("gitdir:")
        except OSError:
            return False
    return False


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
        meses = segundos // (86400 * 30)
        return "hace 1 mes" if meses == 1 else f"hace {meses} meses"
    anios = segundos // (86400 * 365)
    return "hace 1 año" if anios == 1 else f"hace {anios} años"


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


# ------------------------------------------- reingeniería 2026-11-02: el espacio de un repositorio (añadido sin quitar)
# Cambios preparados y no preparados, diferencias por trozo, grafo, ramas con seguimiento, etiquetas y conflictos.
# Las órdenes que leen salida para interpretarla separan stdout de stderr (`_salida`): un aviso de git en stderr no
# debe colarse en una diferencia ni en el grafo.

def _salida(path: str, *args: str, entrada: str | None = None, timeout: int = 120) -> tuple[bool, str, str]:
    """git -C path args… → (ok, stdout, stderr), sin mezclar; `entrada` va a la entrada estándar (un parche)."""
    try:
        proc = subprocess.run(["git", "-C", path, *args], input=entrada, capture_output=True, text=True, env=_entorno(),
                              errors="replace", timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, "", str(exc)
    return proc.returncode == 0, proc.stdout, proc.stderr.strip()


def _resultado(ok: bool, out: str, err: str) -> GitResult:
    return GitResult(ok, (out.strip() + ("\n" + err if err else "")).strip())


def has_head(path: str) -> bool:
    return _run(path, "rev-parse", "--verify", "--quiet", "HEAD").ok


def status_entries(path: str) -> list[dict]:
    """Cada archivo con cambios, separado en lo preparado y lo no preparado (`status --porcelain=v1 -z`).

    Un archivo puede aparecer dos veces (preparado y además modificado después). Claves: ruta, origen (si se renombró),
    x (índice), y (árbol), preparado (bool: esta entrada es del índice), tipo (M A D R C ? U), conflicto."""
    ok, out, _ = _salida(path, "status", "--porcelain=v1", "-z", "--untracked-files=all")
    entradas: list[dict] = []
    if not ok:
        return entradas
    trozos = out.split("\0")
    i = 0
    while i < len(trozos):
        t = trozos[i]
        i += 1
        if len(t) < 4:
            continue
        xy, ruta, origen = t[:2], t[3:], ""
        if xy[0] in "RC":                     # con -z, el origen del renombrado es el campo siguiente
            origen = trozos[i] if i < len(trozos) else ""
            i += 1
        if xy in _CONFLICTOS:
            entradas.append({"ruta": ruta, "origen": "", "x": xy[0], "y": xy[1], "preparado": False, "tipo": "U", "conflicto": True})
            continue
        if xy == "??":
            entradas.append({"ruta": ruta, "origen": "", "x": "?", "y": "?", "preparado": False, "tipo": "?", "conflicto": False})
            continue
        if xy[0] not in (" ", "?"):
            entradas.append({"ruta": ruta, "origen": origen, "x": xy[0], "y": xy[1], "preparado": True, "tipo": xy[0], "conflicto": False})
        if xy[1] not in (" ", "?"):
            entradas.append({"ruta": ruta, "origen": "", "x": xy[0], "y": xy[1], "preparado": False, "tipo": xy[1], "conflicto": False})
    return entradas


def diff_text(path: str, ruta: str, preparado: bool = False, nuevo: bool = False, contexto: int = 3) -> str:
    """La diferencia unificada de un archivo: preparada (`--cached`), no preparada, o la de un archivo nuevo."""
    if nuevo:
        ok, out, _ = _salida(path, "diff", "--no-index", "--no-color", f"-U{contexto}", "--", "/dev/null", ruta)
        return out                                   # --no-index sale con 1 cuando hay diferencias
    args = ["diff", "--no-color", "--no-ext-diff", f"-U{contexto}"] + (["--cached"] if preparado else []) + ["--", ruta]
    return _salida(path, *args)[1]


def apply_patch(path: str, parche: str, cached: bool = False, reverse: bool = False) -> GitResult:
    """`git apply` de un parche por la entrada estándar (preparar, quitar o descartar un trozo)."""
    args = ["apply", "--whitespace=nowarn", "--recount"] + (["--cached"] if cached else []) + (["-R"] if reverse else []) + ["-"]
    return _resultado(*_salida(path, *args, entrada=parche))


def stage(path: str, rutas: list[str]) -> GitResult:
    return _resultado(*_salida(path, "add", "--", *rutas)) if rutas else GitResult(True)


def stage_all(path: str) -> GitResult:
    return add_all(path)


def unstage(path: str, rutas: list[str]) -> GitResult:
    """Quita del índice; en un repo sin commits, `rm --cached`."""
    if not rutas:
        return GitResult(True)
    if has_head(path):
        return _resultado(*_salida(path, "restore", "--staged", "--", *rutas))
    return _resultado(*_salida(path, "rm", "--cached", "-q", "--", *rutas))


def unstage_all(path: str) -> GitResult:
    if has_head(path):
        return _resultado(*_salida(path, "reset", "-q"))
    return _resultado(*_salida(path, "rm", "-r", "--cached", "-q", "."))


def discard(path: str, rutas: list[str]) -> GitResult:
    """Descarta los cambios no preparados de archivos con seguimiento (vuelven a lo del índice)."""
    return _resultado(*_salida(path, "restore", "--worktree", "--", *rutas)) if rutas else GitResult(True)


def commit_staged(path: str, resumen: str, cuerpo: str = "", amend: bool = False) -> GitResult:
    """Confirma lo preparado: resumen y, si hay, cuerpo separados (dos `-m`); `--amend` reescribe el último."""
    args = ["commit", "-m", resumen]
    if cuerpo.strip():
        args += ["-m", cuerpo.strip()]
    if amend:
        args.append("--amend")
    return _resultado(*_salida(path, *args))


def last_commit_message(path: str) -> tuple[str, str]:
    ok, out, _ = _salida(path, "log", "-1", "--format=%s%x1f%b")
    if not ok or "\x1f" not in out:
        return "", ""
    resumen, cuerpo = out.split("\x1f", 1)
    return resumen.strip(), cuerpo.strip()


def fetch_all(path: str) -> GitResult:
    return _run(path, "fetch", "--all", "--prune", timeout=300)


def graph_log(path: str, limite: int = 400) -> list[dict]:
    """Los commits de todas las ramas en orden topológico para el grafo: hash, padres, abreviado, resumen, autor,
    marca de tiempo y referencias (`%D`)."""
    ok, out, _ = _salida(path, "log", "--all", "--topo-order", f"--max-count={limite}", "--no-color",
                         "--format=%H%x1f%P%x1f%h%x1f%s%x1f%an%x1f%ct%x1f%D%x1e")
    commits: list[dict] = []
    if not ok:
        return commits
    for registro in out.split("\x1e"):
        partes = registro.strip("\n").split("\x1f")
        if len(partes) != 7:
            continue
        h, padres, corto, resumen, autor, marca, refs = partes
        commits.append({"hash": h, "padres": padres.split(), "corto": corto, "resumen": resumen, "autor": autor,
                        "marca": marca, "refs": [r.strip() for r in refs.split(",") if r.strip()]})
    return commits


def commit_info(path: str, ref: str) -> dict:
    ok, out, _ = _salida(path, "show", "-s", "--format=%H%x1f%h%x1f%an%x1f%ae%x1f%ci%x1f%s%x1f%b%x1f%P", ref)
    partes = out.split("\x1f") if ok else []
    if len(partes) < 8:
        return {}
    return {"hash": partes[0], "corto": partes[1], "autor": partes[2], "correo": partes[3], "fecha": partes[4],
            "resumen": partes[5], "cuerpo": partes[6].strip(), "padres": partes[7].split()}


def _base_de(path: str, ref: str) -> str:
    """El primer padre de `ref` o, en el commit raíz, el árbol vacío."""
    ok, out, _ = _salida(path, "rev-parse", "--verify", "--quiet", f"{ref}^1")
    return out.strip() if ok and out.strip() else "4b825dc642cb6eb9a060e54bf8d69288fbee4904"


def commit_files(path: str, ref: str, otra: str = "") -> list[dict]:
    """Los archivos que cambia un commit (contra su primer padre) o entre dos (`otra` → `ref`): tipo y ruta."""
    base = otra or _base_de(path, ref)
    ok, out, _ = _salida(path, "diff", "--name-status", "-z", "--no-color", base, ref)
    archivos: list[dict] = []
    if not ok:
        return archivos
    trozos = out.split("\0")
    i = 0
    while i < len(trozos) - 1:
        estado = trozos[i]
        i += 1
        if not estado:
            continue
        if estado[0] in "RC":
            origen, ruta = trozos[i], trozos[i + 1] if i + 1 < len(trozos) else ""
            i += 2
            archivos.append({"tipo": estado[0], "ruta": ruta, "origen": origen})
        else:
            archivos.append({"tipo": estado[0], "ruta": trozos[i], "origen": ""})
            i += 1
    return archivos


def commit_numstat(path: str, ref: str, otra: str = "") -> dict[str, tuple[int, int]]:
    """2026-11-18: {ruta: (añadidas, quitadas)} de un commit (o entre dos), como `commit_files`; un binario da (−1, −1).
    Con `-z`, un renombrado llega como «a TAB b TAB» y luego el origen y el destino, cada uno terminado en NUL."""
    base = otra or _base_de(path, ref)
    ok, out, _ = _salida(path, "diff", "--numstat", "-z", "--no-color", base, ref)
    cifras: dict[str, tuple[int, int]] = {}
    if not ok:
        return cifras
    trozos = out.split("\0")
    i = 0
    while i < len(trozos):
        partes = trozos[i].split("\t")
        i += 1
        if len(partes) != 3:
            continue
        mas, menos, ruta = partes
        if not ruta:                                   # renombrado: el destino es el segundo de los dos que siguen
            ruta = trozos[i + 1] if i + 1 < len(trozos) else ""
            i += 2
        cifras[ruta] = (-1, -1) if mas == "-" else (int(mas), int(menos))
    return cifras


def commit_file_diff(path: str, ref: str, ruta: str, otra: str = "") -> str:
    base = otra or _base_de(path, ref)
    return _salida(path, "diff", "--no-color", "--no-ext-diff", "-M", base, ref, "--", ruta)[1]


def branches_detail(path: str) -> list[dict]:
    """Ramas locales y remotas con su upstream y ↑↓ (`for-each-ref`), y etiquetas; tipo local · remota · etiqueta."""
    ok, out, _ = _salida(path, "for-each-ref", "--format=%(refname)%1f%(refname:short)%1f%(HEAD)%1f%(upstream:short)"
                                                "%1f%(upstream:track)%1f%(objectname:short)%1f%(contents:subject)%1f%(creatordate:unix)",
                         "refs/heads", "refs/remotes", "refs/tags")
    ramas: list[dict] = []
    if not ok:
        return ramas
    import re
    for linea in out.splitlines():
        p = linea.split("\x1f")
        if len(p) != 8 or p[0].endswith("/HEAD"):
            continue
        completo, corto, cabeza, upstream, pista, objeto, asunto, marca = p
        tipo = "local" if completo.startswith("refs/heads/") else "remota" if completo.startswith("refs/remotes/") else "etiqueta"
        adelante = int(m.group(1)) if (m := re.search(r"ahead (\d+)", pista)) else 0
        atras = int(m.group(1)) if (m := re.search(r"behind (\d+)", pista)) else 0
        ramas.append({"nombre": corto, "tipo": tipo, "actual": cabeza == "*", "upstream": upstream, "adelante": adelante,
                      "atras": atras, "sinRemoto": "gone" in pista, "objeto": objeto, "asunto": asunto,
                      "hace": relativo(marca) if marca else ""})
    return ramas


WIP_MAX_DIAS = 7          # N 11.9: ramas `main` y `wip/<fecha>-<tema>`, de 7 días como mucho


def _fecha_en_nombre(nombre: str) -> float | None:
    """La fecha de `wip/2026-11-02-tema` como marca de tiempo (medianoche local); None si el nombre no la trae."""
    import datetime
    import re
    m = re.match(r"wip/(\d{4})-(\d{2})-(\d{2})", nombre)
    if not m:
        return None
    try:
        return time.mktime(datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3))).timetuple())
    except (ValueError, OverflowError):
        return None


def dias_de_wip(nombre: str, inicio: float | str, ahora: float | None = None) -> int:
    """Los días que lleva una rama wip: desde la fecha de su nombre (N 11.9) o, si no la trae, desde `inicio` (su primer
    commit propio). Puro: la prueba lo mira sin git."""
    desde = _fecha_en_nombre(nombre)
    if desde is None:
        try:
            desde = float(inicio)
        except (TypeError, ValueError):
            return 0
    return max(0, int(((ahora if ahora is not None else time.time()) - desde) // 86400))


def wip_branches(path: str, ahora: float | None = None) -> list[dict]:
    """2026-11-18: las ramas locales `wip/…` con los días que llevan y si pasan de `WIP_MAX_DIAS` (vencida). Sin fecha en
    el nombre, cuenta desde su primer commit que no está en `main` (o `master`); si no hay, desde su último commit."""
    ok, out, _ = _salida(path, "for-each-ref", "--format=%(refname:short)%1f%(committerdate:unix)", "refs/heads/wip")
    if not ok:
        return []
    base = next((b for b in ("main", "master") if _salida(path, "rev-parse", "--verify", "--quiet", f"refs/heads/{b}")[0]), "")
    ramas: list[dict] = []
    for linea in out.splitlines():
        partes = linea.split("\x1f")
        if len(partes) != 2 or not partes[0].startswith("wip/"):
            continue
        nombre, inicio = partes
        if _fecha_en_nombre(nombre) is None and base:
            ok_log, propios, _ = _salida(path, "log", "--format=%ct", f"{base}..{nombre}")
            if ok_log and propios.split():
                inicio = propios.split()[-1]
        dias = dias_de_wip(nombre, inicio, ahora)
        ramas.append({"rama": nombre, "dias": dias, "vencida": dias > WIP_MAX_DIAS})
    return ramas


def create_branch_at(path: str, nombre: str, desde: str = "", cambiar: bool = True) -> GitResult:
    args = (["switch", "-c", nombre] if cambiar else ["branch", nombre]) + ([desde] if desde else [])
    return _resultado(*_salida(path, *args))


def switch(path: str, rama: str) -> GitResult:
    """Cambia a una rama local, o crea la local que sigue a una remota (`origin/x` → `x`)."""
    return _resultado(*_salida(path, "switch", rama))


def switch_tracking(path: str, remota: str) -> GitResult:
    local = remota.split("/", 1)[1] if "/" in remota else remota
    return _resultado(*_salida(path, "switch", "--track", "-c", local, remota))


def delete_branch(path: str, rama: str, forzar: bool = False) -> GitResult:
    return _resultado(*_salida(path, "branch", "-D" if forzar else "-d", rama))


def merge(path: str, rama: str) -> GitResult:
    return _resultado(*_salida(path, "merge", "--no-edit", rama, timeout=300))


def merge_in_progress(path: str) -> bool:
    """Una fusión o un cherry-pick a medias (los dos dejan conflictos que se resuelven igual)."""
    return _run(path, "rev-parse", "--verify", "--quiet", "MERGE_HEAD").ok or cherry_pick_in_progress(path)


def merge_abort(path: str) -> GitResult:
    """Aborta lo que esté a medias: el cherry-pick (`cherry-pick --abort`) o la fusión (`merge --abort`)."""
    if cherry_pick_in_progress(path):
        return _resultado(*_salida(path, "cherry-pick", "--abort"))
    return _resultado(*_salida(path, "merge", "--abort"))


# --------------------------------------------- pendientes 2026-11-03: guardados (stash), cherry-pick y autoría (blame)

def stash_list(path: str) -> list[dict]:
    """Los cambios guardados: ref (`stash@{n}`), mensaje, rama en que se guardaron, fecha relativa y hash."""
    ok, out, _ = _salida(path, "stash", "list", "--format=%gd%x1f%gs%x1f%ct%x1f%H")
    guardados: list[dict] = []
    if not ok:
        return guardados
    for linea in out.splitlines():
        p = linea.split("\x1f")
        if len(p) != 4:
            continue
        ref, asunto, marca, hash_ = p
        rama = ""
        if asunto.startswith(("WIP on ", "On ")):
            cabeza, _, resto = asunto.partition(": ")
            rama = cabeza.split(" ", 2)[-1]
            asunto = resto if asunto.startswith("On ") else f"(sin mensaje) {resto}"
        guardados.append({"ref": ref, "mensaje": asunto, "rama": rama, "hace": relativo(marca), "hash": hash_})
    return guardados


def stash_push(path: str, mensaje: str = "", incluir_nuevos: bool = False) -> GitResult:
    """Guarda los cambios del árbol y del índice y deja el árbol limpio; con `incluir_nuevos`, también los archivos sin
    seguimiento (`-u`)."""
    args = ["stash", "push"] + (["--include-untracked"] if incluir_nuevos else []) + (["-m", mensaje] if mensaje else [])
    return _resultado(*_salida(path, *args))


def stash_apply(path: str, ref: str, quitar: bool = False) -> GitResult:
    """Aplica un guardado al árbol; con `quitar`, además lo borra de la lista (`pop`, solo si se aplicó sin conflicto)."""
    orden = "pop" if quitar else "apply"
    ok, out, err = _salida(path, "stash", orden, "--index", ref)
    if not ok and "without --index" in (out + err):      # lo preparado no se puede reponer tal cual: solo el árbol
        ok, out, err = _salida(path, "stash", orden, ref)
    return _resultado(ok, out, err)


def stash_drop(path: str, ref: str) -> GitResult:
    return _resultado(*_salida(path, "stash", "drop", ref))


def stash_files(path: str, ref: str) -> list[dict]:
    """Los archivos de un guardado, contra el commit en que se guardó (los sin seguimiento, si los hay, aparte)."""
    archivos = commit_files(path, ref, otra=f"{ref}^1")
    ok, out, _ = _salida(path, "rev-parse", "--verify", "--quiet", f"{ref}^3")
    if ok and out.strip():
        conocidas = {a["ruta"] for a in archivos}
        archivos += [{**a, "tipo": "?"} for a in commit_files(path, f"{ref}^3") if a["ruta"] not in conocidas]
    return archivos


def stash_file_diff(path: str, ref: str, ruta: str) -> str:
    texto = commit_file_diff(path, ref, ruta, otra=f"{ref}^1")
    if not texto.strip():                          # un archivo sin seguimiento guardado con -u
        texto = commit_file_diff(path, f"{ref}^3", ruta)
    return texto


def cherry_pick_in_progress(path: str) -> bool:
    return _run(path, "rev-parse", "--verify", "--quiet", "CHERRY_PICK_HEAD").ok


def cherry_pick(path: str, ref: str) -> GitResult:
    """Copia un commit sobre la rama actual (`-x` deja en el mensaje de qué commit viene). Si choca, quedan conflictos
    que se resuelven en Conflictos y se termina con un commit (o se aborta)."""
    return _resultado(*_salida(path, "cherry-pick", "-x", ref, timeout=300))


def blame(path: str, ruta: str, ref: str = "") -> list[dict]:
    """La autoría de cada línea de un archivo (`blame --line-porcelain`): número, texto, commit, autor, fecha y
    resumen del commit que la escribió por última vez. Sin `ref`, el árbol de trabajo (lo no confirmado sale como
    «sin confirmar»)."""
    args = ["blame", "--line-porcelain"] + ([ref] if ref else []) + ["--", ruta]
    ok, out, _ = _salida(path, *args, timeout=120)
    lineas: list[dict] = []
    if not ok:
        return lineas
    actual: dict = {}
    for linea in out.split("\n"):
        if not actual:
            partes = linea.split(" ")
            if len(partes) >= 3 and len(partes[0]) >= 40:
                actual = {"hash": partes[0], "numero": int(partes[2])}
            continue
        if linea.startswith("\t"):
            sin = set(actual["hash"]) == {"0"}
            lineas.append({"numero": actual["numero"], "texto": linea[1:], "hash": "" if sin else actual["hash"],
                           "corto": "" if sin else actual["hash"][:8], "autor": "sin confirmar" if sin else actual.get("autor", ""),
                           "hace": "" if sin else relativo(actual.get("marca", "0")),
                           "resumen": "cambio aún no confirmado" if sin else actual.get("resumen", "")})
            actual = {}
        elif linea.startswith("author "):
            actual["autor"] = linea[7:]
        elif linea.startswith("author-time "):
            actual["marca"] = linea[12:]
        elif linea.startswith("summary "):
            actual["resumen"] = linea[8:]
    return lineas


def create_tag(path: str, nombre: str, ref: str = "", mensaje: str = "") -> GitResult:
    args = ["tag"] + (["-a", nombre, "-m", mensaje] if mensaje else [nombre]) + ([ref] if ref else [])
    return _resultado(*_salida(path, *args))


def delete_tag(path: str, nombre: str) -> GitResult:
    return _resultado(*_salida(path, "tag", "-d", nombre))


def conflict_versions(path: str, ruta: str) -> dict:
    """Las tres versiones de un archivo en conflicto: base (:1), nuestra (:2), suya (:3); vacío si no existe."""
    versiones = {}
    for clave, etapa in (("base", 1), ("nuestra", 2), ("suya", 3)):
        ok, out, _ = _salida(path, "show", f":{etapa}:{ruta}")
        versiones[clave] = out if ok else ""
    return versiones


def resolve_with(path: str, ruta: str, lado: str) -> GitResult:
    """Resuelve un conflicto quedándose con `ours` o `theirs` y lo prepara."""
    ok, out, err = _salida(path, "checkout", f"--{lado}", "--", ruta)
    if not ok:
        return _resultado(ok, out, err)
    return stage(path, [ruta])


def merge_heads(path: str) -> dict:
    """Qué se está fusionando: la rama actual y lo que entra (MERGE_HEAD), para nombrar «nuestra» y «suya»."""
    nuestra = current_branch(path) or "HEAD"
    if cherry_pick_in_progress(path):
        ok, out, _ = _salida(path, "log", "-1", "--format=%h %s", "CHERRY_PICK_HEAD")
        return {"nuestra": nuestra, "suya": f"el commit {out.strip()}" if ok and out.strip() else "el commit copiado",
                "tipo": "cherry-pick"}
    ok, out, _ = _salida(path, "name-rev", "--name-only", "MERGE_HEAD")
    return {"nuestra": nuestra, "suya": out.strip() if ok and out.strip() else "la otra rama"}
