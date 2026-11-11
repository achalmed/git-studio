"""test_vigilante_y_grupos.py — 2026-11-10, lo que el autor vio en su sesión real:

- el historial se rehacía en bucle (parpadeaba y perdía el clic): cada lectura de git reescribía `.git/index` y el
  vigilante del repo abierto volvía a leer. Ahora las lecturas van con GIT_OPTIONAL_LOCKS=0 y una relectura igual no
  rehace la lista;
- los grupos del panel: `group:` en repos-config.yml (lo leen la GUI y su servicio; sync.sh lo ignora), «Configurar…»
  y «Poner en un grupo…» para la selección;
- un repo dañado del descubrimiento (HEAD no resuelve) no se puede marcar ni registrar.
"""

from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path

import pytest

from conftest import REPO, config_temporal, repo_git, requiere_binding

ENV_GIT = dict(GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_NAME="prueba", GIT_COMMITTER_NAME="prueba",
               GIT_AUTHOR_EMAIL="prueba@example.invalid", GIT_COMMITTER_EMAIL="prueba@example.invalid")


@pytest.fixture
def entorno(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    for k, v in ENV_GIT.items():
        monkeypatch.setenv(k, v)
    return tmp_path


def _ensuciar_indice(ruta: Path) -> None:
    """Cambia la fecha de un archivo seguido sin cambiar su contenido: un `git status` normal reescribe el índice."""
    archivo = ruta / "a.txt"
    futuro = time.time() + 5
    os.utime(archivo, (futuro, futuro))


def test_leer_el_estado_no_toca_el_indice(entorno):
    from git_app.services import git_service
    ruta = repo_git(entorno / "repos" / "uno", con_cambio=False)
    _ensuciar_indice(ruta)
    indice = ruta / ".git" / "index"
    antes = indice.stat().st_mtime_ns
    git_service.status_entries(str(ruta))
    git_service.count_uncommitted(str(ruta))
    assert indice.stat().st_mtime_ns == antes, "una lectura reescribió .git/index (el vigilante volvería a leer)"
    # sin GIT_OPTIONAL_LOCKS sí lo reescribe: la prueba mide lo que dice
    subprocess.run(["git", "-C", str(ruta), "status", "--porcelain"], capture_output=True, check=True)
    assert indice.stat().st_mtime_ns != antes


@requiere_binding
def test_el_historial_no_se_rehace_en_bucle(app, entorno):
    from gui_comun.consola import Consola
    from gui_comun.qt import QSettings
    from gui_comun.tareas import Tareas
    from git_app.controladores.espacio import Espacio
    from git_app.controladores.repositorios import Repositorios
    from git_app.services.config_service import ConfigService
    from git_app.services.settings_service import SettingsService
    QSettings.setPath(QSettings.Format.NativeFormat, QSettings.Scope.UserScope, str(entorno / "config"))
    archivo = config_temporal(entorno, ["uno"])
    ruta = repo_git(entorno / "repos" / "uno", con_cambio=True)
    _ensuciar_indice(ruta)
    consola = Consola()
    tareas = Tareas(consola)
    repos = Repositorios(SettingsService(), ConfigService(archivo), consola, tareas)
    esp = Espacio(repos, consola, tareas)
    lecturas, rehechas = [0], [0]
    esp.historialCambiado.connect(lambda: lecturas.__setitem__(0, lecturas[0] + 1))
    esp.historial.modelReset.connect(lambda: rehechas.__setitem__(0, rehechas[0] + 1))
    repos.fijarActual(repos.filaVisibleDe("uno"))
    fin = time.time() + 4
    while time.time() < fin:
        app.processEvents()
        time.sleep(0.02)
    assert esp.historial.filas == 1
    assert lecturas[0] <= 2, f"{lecturas[0]} lecturas en 4 s: el vigilante vuelve a leer en bucle"
    assert rehechas[0] == 1
    esp.recargar()                                   # releer lo mismo no rehace la lista (la vista no parpadea)
    fin = time.time() + 2
    while time.time() < fin:
        app.processEvents()
        time.sleep(0.02)
    assert rehechas[0] == 1
    assert esp.indiceDeCommit(esp.historial.fila(0)["hash"]) == 0 and esp.indiceDeCommit("no-existe") == -1


def test_el_grupo_va_y_vuelve_por_el_registro_y_sync_lo_ignora(entorno):
    from git_app.services.config_service import ConfigService, RepoEntry
    archivo = config_temporal(entorno, ["uno", "web/_pubs/axiomata"])
    cs = ConfigService(archivo)
    c = cs.load()
    c.find("uno").group = "Plataforma Qillqa"
    c.repos.append(RepoEntry(name="dos", branch="master", enabled=False))
    cs.save(c)
    texto = archivo.read_text(encoding="utf-8")
    assert "    group: Plataforma Qillqa\n" in texto and texto.count("group:") == 1      # solo si lo tiene
    c2 = cs.load()
    assert [(r.name, r.branch, r.enabled, r.group) for r in c2.repos] == [
        ("uno", "main", True, "Plataforma Qillqa"), ("web/_pubs/axiomata", "main", True, ""), ("dos", "master", False, "")]
    lib = REPO / "script_git_sync_respos" / "lib"
    r = subprocess.run(["bash", "-c", f'source "{lib}/logging.sh"; source "{lib}/config.sh"; config_load "{archivo}" && '
                                      'printf "%s\\n" "${ALL_REPO_LINES[@]}"'], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    assert r.stdout.split() == ["uno|main|true", "web/_pubs/axiomata|main|true", "dos|master|false"]


def test_el_grupo_del_registro_manda_sobre_la_carpeta():
    from git_app.modelos.repos import fila_de
    assert fila_de("web/_pubs/axiomata", "/x", "main", True)["grupo"] == "web/_pubs"
    assert fila_de("raphi", "/x", "main", True)["grupo"] == "(raíz)"
    f = fila_de("raphi", "/x", "main", True, grupo="Herramientas")
    assert f["grupo"] == "Herramientas" and f["grupo_registro"] == "Herramientas"


@requiere_binding
def test_configurar_y_agrupar_la_seleccion(app, entorno):
    from gui_comun.consola import Consola
    from gui_comun.qt import QSettings
    from gui_comun.tareas import Tareas
    from git_app.controladores.repositorios import Repositorios
    from git_app.services.config_service import ConfigService
    from git_app.services.settings_service import SettingsService
    QSettings.setPath(QSettings.Format.NativeFormat, QSettings.Scope.UserScope, str(entorno / "config"))
    archivo = config_temporal(entorno, ["uno", "dos", "tres"])
    repos = Repositorios(SettingsService(), ConfigService(archivo), Consola(), Tareas(Consola()))
    assert repos.configurar("uno", "main", True, "  Docencia ") == ""
    assert ConfigService(archivo).load().find("uno").group == "Docencia"
    repos.fijarSeleccion([repos.filaVisibleDe("dos"), repos.filaVisibleDe("tres")])
    assert repos.agruparSeleccion("Web") == 2
    assert {r.name: r.group for r in ConfigService(archivo).load().repos} == {"uno": "Docencia", "dos": "Web", "tres": "Web"}
    assert repos.gruposRegistro == ["Docencia", "Web"]
    assert sorted({f["grupo"] for f in repos.modelo.todas()}) == ["Docencia", "Web"]
    repos.fijarSeleccion([repos.filaVisibleDe("tres")])
    assert repos.agruparSeleccion("") == 1                        # vacío: vuelve al de su carpeta
    assert next(f for f in repos.modelo.todas() if f["nombre"] == "tres")["grupo"] == "(raíz)"


@requiere_binding
def test_un_danado_no_se_marca_ni_se_registra(app, entorno):
    from gui_comun.consola import Consola
    from gui_comun.qt import QSettings
    from gui_comun.tareas import Tareas
    from git_app.controladores.repositorios import Repositorios
    from git_app.services.config_service import ConfigService
    from git_app.services.settings_service import SettingsService
    QSettings.setPath(QSettings.Format.NativeFormat, QSettings.Scope.UserScope, str(entorno / "config"))
    archivo = config_temporal(entorno, [])
    subprocess.run(["git", "init", "-q", "-b", "main", str(entorno / "repos" / "vacio")], check=True, capture_output=True)
    consola = Consola()
    tareas = Tareas(consola)
    settings = SettingsService()
    settings.set_discover_ignored([])
    repos = Repositorios(settings, ConfigService(archivo), consola, tareas)
    repos.descubrir()
    fin = time.time() + 30
    while (tareas.activa or repos.buscando) and time.time() < fin:
        app.processEvents()
        time.sleep(0.01)
    assert [h["nombre"] for h in repos.hallazgos.todas()] == ["vacio"]
    repos.marcarHallazgo(0, True)
    assert repos.hallazgosMarcados == 0
    repos.hallazgos.actualizar(0, marcado=True)                   # aunque llegara marcado, no se registra
    assert repos.registrarHallazgos() == 0
    assert ConfigService(archivo).load().repos == []
