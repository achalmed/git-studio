"""test_descubrir.py — 2026-11-10: los repositorios del directorio base que no están en el registro.

El servicio (`config_service.descubrir`) sobre un árbol temporal con los casos que hay en ~/Documents: repos anidados,
submódulos (`.git` archivo hacia …/modules/…), worktrees (se omiten), carpetas ocultas y generadas (no se recorren),
enlaces simbólicos (no se siguen), un `.git` sin commits (dañado), un repo en una rama `wip/…` (se registra con main)
y el límite de profundidad. La herramienta (`config_discover` de lib/config.sh, `status.sh --descubrir`) da lo mismo.
El controlador marca, registra en un repos-config.yml temporal en una sola escritura e ignora en las preferencias."""

from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path

import pytest

from conftest import REPO, config_temporal, repo_git, requiere_binding

ENV_GIT = dict(os.environ, GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1",
               GIT_AUTHOR_NAME="prueba", GIT_COMMITTER_NAME="prueba",
               GIT_AUTHOR_EMAIL="prueba@example.invalid", GIT_COMMITTER_EMAIL="prueba@example.invalid")


def _git(*args: str) -> None:
    subprocess.run(["git", *args], check=True, env=ENV_GIT, capture_output=True)


@pytest.fixture
def arbol(tmp_path, monkeypatch):
    """repos/ con lo que el descubrimiento debe hallar y lo que debe saltarse; registrado solo `registrado`."""
    for k, v in ENV_GIT.items():
        monkeypatch.setenv(k, v)
    archivo = config_temporal(tmp_path, ["registrado"])
    base = tmp_path / "repos"
    repo_git(base / "registrado", con_cambio=False)
    repo_git(base / "suelto", con_cambio=False)
    repo_git(base / "grupo" / "anidado", con_cambio=False)
    repo_git(base / "padre", con_cambio=False)
    (base / "padre" / ".git" / "modules").mkdir()
    _git("init", "-q", "-b", "main", "--separate-git-dir", str(base / "padre" / ".git" / "modules" / "hijo"),
         str(base / "padre" / "hijo"))
    (base / "padre" / "hijo" / "x.txt").write_text("x\n", encoding="utf-8")
    _git("-C", str(base / "padre" / "hijo"), "add", "x.txt")
    _git("-C", str(base / "padre" / "hijo"), "commit", "-q", "-m", "x")
    _git("-C", str(base / "suelto"), "worktree", "add", "-q", "-b", "otra", str(base / "copia"))
    _git("-C", str(base / "suelto"), "switch", "-q", "-c", "wip/2026-11-10-algo")
    repo_git(base / ".oculto" / "escondido", con_cambio=False)
    repo_git(base / "node_modules" / "dependencia", con_cambio=False)
    repo_git(base / "a" / "b" / "c" / "hondo", con_cambio=False)       # 4 niveles: fuera del alcance (3)
    _git("init", "-q", "-b", "main", str(base / "vacio"))                 # sin commits: HEAD no resuelve
    os.symlink(base / "grupo" / "anidado", base / "enlace")
    (base / "sin-git").mkdir()
    return archivo, base


ESPERADO = [("grupo/anidado", "main", "repositorio", "ok"),
            ("padre", "main", "repositorio", "ok"),
            ("padre/hijo", "main", "submódulo", "ok"),
            ("suelto", "main", "repositorio", "ok"),
            ("vacio", "main", "repositorio", "dañado")]


def test_descubrir_halla_lo_que_falta_y_salta_lo_demas(arbol):
    from git_app.services.config_service import ConfigService, descubrir
    archivo, _ = arbol
    hallazgos = descubrir(ConfigService(archivo).load())
    assert [(h.name, h.branch, h.tipo, h.estado) for h in hallazgos] == ESPERADO
    assert [h.valido for h in hallazgos] == [True, True, True, True, False]


def test_descubrir_no_escribe_el_registro(arbol):
    from git_app.services.config_service import ConfigService, descubrir
    archivo, _ = arbol
    antes = archivo.read_text(encoding="utf-8")
    descubrir(ConfigService(archivo).load())
    assert archivo.read_text(encoding="utf-8") == antes


def test_la_herramienta_da_lo_mismo(arbol):
    archivo, base = arbol
    lib = REPO / "script_git_sync_respos" / "lib"
    guion = f'source "{lib}/logging.sh"; source "{lib}/config.sh"; config_load "{archivo}" && config_discover "$BASE_DIR"'
    r = subprocess.run(["bash", "-c", guion], capture_output=True, text=True, env=ENV_GIT, timeout=60)
    assert r.returncode == 0, r.stderr
    assert [tuple(l.split("|")) for l in r.stdout.splitlines()] == ESPERADO
    r = subprocess.run([str(REPO / "script_git_sync_respos" / "status.sh"), "--config", str(archivo), "--descubrir"],
                       capture_output=True, text=True, env=ENV_GIT, timeout=60)
    assert r.returncode == 0, r.stderr
    assert "Sin registrar: 5" in r.stdout and "padre/hijo" in r.stdout and "revísalo" in r.stdout
    assert "registrado " not in r.stdout and "copia" not in r.stdout


def _esperar(app, tareas, plazo=60.0):
    fin = time.time() + plazo
    while tareas.activa and time.time() < fin:
        app.processEvents()
        time.sleep(0.01)
    app.processEvents()
    assert not tareas.activa


@requiere_binding
def test_controlador_marca_registra_e_ignora(app, arbol, tmp_path, monkeypatch):
    from gui_comun.consola import Consola
    from gui_comun.qt import QSettings
    from gui_comun.tareas import Tareas
    from git_app.controladores.repositorios import Repositorios
    from git_app.services.config_service import ConfigService
    from git_app.services.settings_service import SettingsService
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    QSettings.setPath(QSettings.Format.NativeFormat, QSettings.Scope.UserScope, str(tmp_path / "config"))
    archivo, _ = arbol
    settings = SettingsService()
    settings.set_discover_ignored([])
    consola = Consola()
    tareas = Tareas(consola)
    repos = Repositorios(settings, ConfigService(archivo), consola, tareas)

    repos.descubrir()
    _esperar(app, tareas)
    filas = repos.hallazgos.todas()
    assert [f["nombre"] for f in filas] == [e[0] for e in ESPERADO]
    assert [f["marcado"] for f in filas] == [True, True, True, True, False]     # el dañado no viene marcado
    assert repos.sinRegistrar == 4

    repos.marcarHallazgos(True)
    assert repos.hallazgosMarcados == 4                                        # «todo» no marca el dañado
    repos.marcarHallazgo(1, False)                                             # padre
    repos.marcarHallazgo(2, False)                                             # padre/hijo
    assert repos.ignorarNoMarcados() == 2
    assert set(settings.discover_ignored()) == {"padre", "padre/hijo"}
    assert repos.sinRegistrar == 2

    assert repos.registrarHallazgos() == 2
    nombres = [r.name for r in ConfigService(archivo).load().repos]
    assert nombres == ["registrado", "grupo/anidado", "suelto"]
    assert ConfigService(archivo).load().find("suelto").branch == "main"       # no la wip/… en la que está
    assert repos.sinRegistrar == 0 and [f["nombre"] for f in repos.hallazgos.todas()] == ["padre", "padre/hijo", "vacio"]

    repos.descubrir()                                                          # los ignorados lo siguen siendo
    _esperar(app, tareas)
    assert repos.sinRegistrar == 0
    repos.olvidarIgnorados()
    assert repos.sinRegistrar == 2 and settings.discover_ignored() == []
