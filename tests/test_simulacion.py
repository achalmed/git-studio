# tests/test_simulacion.py — cada suite que escribe, en simulación sobre un HOME temporal, no escribe nada (ola 4, L1b).
# Vino de scripts-linux/tests/test_simulacion.py con las herramientas (sesión 9, 2026-10-27).
"""Prueba de simulación de las suites de git-studio.

Para cada suite que escribe (``escribe_en`` distinto de ``[ninguno]`` en su ``suite.yml``) y admite
simulación (``--dry-run``, ``--simulate``, ``-d``, ``-n``, ``--check`` o «sin ``--execute``»), la
ejecuta sobre un ``HOME`` temporal y una carpeta de trabajo temporal con entradas mínimas, y compara
un listado con tamaño y mtime de la carpeta temporal y del propio repo antes y después: nada se crea,
nada se modifica, nada se borra.

Las suites que necesitan red, GUI o hardware se marcan ``skip`` con su motivo o se
prueban solo con ``--help`` (que tampoco debe escribir).

Se corre con ``tests/run.sh`` (fija ``--basetemp`` fuera de /tmp y ``-p no:cacheprovider``).
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
# los backends de Git Studio son suites de primer nivel de este repo
GIT = REPO

# Carpetas que no forman parte del contenido que una suite podría tocar: el propio git y los
# cachés que crea pytest al importar este archivo.
IGNORAR = {".git", ".pytest_cache", "__pycache__"}


def instantanea(raiz: Path) -> dict[str, tuple[int, int, str]]:
    """{ruta relativa: (tamaño, mtime_ns, tipo)} de todo lo que cuelga de ``raiz`` (sin seguir enlaces)."""
    foto: dict[str, tuple[int, int, str]] = {}
    for dirpath, dirnames, filenames in os.walk(raiz, followlinks=False):
        dirnames[:] = [d for d in dirnames if d not in IGNORAR]
        for nombre in dirnames + filenames:
            p = Path(dirpath) / nombre
            st = p.lstat()
            tipo = "l" if p.is_symlink() else ("d" if p.is_dir() else "f")
            # el mtime de una carpeta cambia si se crea o borra algo dentro: también cuenta
            foto[str(p.relative_to(raiz))] = (0 if tipo == "d" else st.st_size, st.st_mtime_ns, tipo)
    return foto


def diferencias(antes: dict, despues: dict) -> list[str]:
    nuevas = sorted(set(despues) - set(antes))
    borradas = sorted(set(antes) - set(despues))
    cambiadas = sorted(k for k in set(antes) & set(despues) if antes[k] != despues[k])
    return [f"+ {k}" for k in nuevas] + [f"- {k}" for k in borradas] + [f"~ {k}" for k in cambiadas]


@pytest.fixture
def entorno(tmp_path: Path):
    """HOME, XDG_* y carpeta de trabajo temporales; devuelve (home, trabajo, env)."""
    home = tmp_path / "home"
    trabajo = tmp_path / "trabajo"
    for d in (home, trabajo, home / ".config", home / ".cache", home / ".local" / "share", home / ".local" / "state"):
        d.mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.startswith(("LOG_FILE", "SGDP_USB", "GITHUB_TOKEN"))}
    env.update({
        "HOME": str(home),
        "XDG_CONFIG_HOME": str(home / ".config"),
        "XDG_CACHE_HOME": str(home / ".cache"),
        "XDG_DATA_HOME": str(home / ".local" / "share"),
        "XDG_STATE_HOME": str(home / ".local" / "state"),
        "PYTHONDONTWRITEBYTECODE": "1",
        "TERM": env.get("TERM") or "dumb",
        "NO_COLOR": "1",
        "LC_ALL": "C.UTF-8",
    })
    return home, trabajo, env


def correr_sin_escribir(cmd: list[str], raiz_tmp: Path, cwd: Path, env: dict, *, rc_esperado=(0,), entrada="",
                        timeout=120) -> subprocess.CompletedProcess:
    """Corre ``cmd`` y falla si cambió algo en ``raiz_tmp`` o en el repo, o si el código de salida no es el esperado."""
    antes_tmp, antes_repo = instantanea(raiz_tmp), instantanea(REPO)
    r = subprocess.run(cmd, cwd=cwd, env=env, input=entrada, capture_output=True, text=True, timeout=timeout)
    salida = f"\n--- stdout ---\n{r.stdout[-3000:]}\n--- stderr ---\n{r.stderr[-3000:]}"
    cambios = diferencias(antes_tmp, instantanea(raiz_tmp)) + [f"repo: {c}" for c in diferencias(antes_repo, instantanea(REPO))]
    assert not cambios, "la simulación escribió:\n" + "\n".join(cambios) + salida
    assert r.returncode in rc_esperado, f"código de salida {r.returncode}{salida}"
    return r


def requiere(*binarios: str):
    falta = [b for b in binarios if shutil.which(b) is None]
    return pytest.mark.skipif(bool(falta), reason=f"falta en PATH: {', '.join(falta)}")


def requiere_modulos(*modulos: str):
    import importlib.util
    falta = [m for m in modulos if importlib.util.find_spec(m) is None]
    return pytest.mark.skipif(bool(falta), reason=f"faltan módulos de Python: {', '.join(falta)}")


PY = sys.executable


# --------------------------------------------------------------------------- git

def _repo_git(ruta: Path, env: dict) -> None:
    ruta.mkdir(parents=True)
    g = ["git", "-C", str(ruta), "-c", "user.name=prueba", "-c", "user.email=prueba@example.invalid"]
    subprocess.run(["git", "init", "-q", "-b", "main", str(ruta)], check=True, env=env)
    (ruta / "a.txt").write_text("uno\n", encoding="utf-8")
    subprocess.run(g + ["add", "a.txt"], check=True, env=env)
    subprocess.run(g + ["commit", "-q", "-m", "inicio"], check=True, env=env)
    (ruta / "a.txt").write_text("dos\n", encoding="utf-8")            # cambio sin confirmar


@requiere("git")
def test_git_sync_respos_check(entorno):
    """``sync.sh --check`` sobre un repo temporal sin remoto con un cambio sin confirmar: no commitea ni toca nada."""
    home, trabajo, env = entorno
    _repo_git(trabajo / "repos" / "uno", env)
    config = trabajo / "repos-config.yml"
    config.write_text(
        f"base_directory: {trabajo / 'repos'}\n"
        "default_commit_message: chore: prueba\n"
        "repositories:\n"
        "  - name: uno\n"
        "    branch: main\n"
        "    enabled: true\n",
        encoding="utf-8")
    r = correr_sin_escribir(["bash", str(GIT / "script_git_sync_respos" / "sync.sh"), "--check", "--config",
                             str(config)], home.parent, trabajo, env)
    assert "uno" in r.stdout + r.stderr


@requiere("git")
def test_git_download_respos_dry_run(entorno):
    """``-n`` en modo ``list`` (sin API): ni clona ni crea la carpeta destino."""
    home, trabajo, env = entorno
    correr_sin_escribir(["bash", str(GIT / "script_git_download_respos" / "main.sh"), "-u", "prueba", "-m", "list",
                         "-r", "uno,dos", "-n", "-o", str(trabajo / "destino")], home.parent, trabajo, env)
