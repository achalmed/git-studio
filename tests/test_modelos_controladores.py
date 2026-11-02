"""test_modelos_controladores.py — el modelo de la tabla y los controladores sobre repositorios temporales: alta, baja
y configuración en un repos-config.yml temporal; análisis sin red; detalles del actual; confirmar; sincronizar en
modo verificación; informes. Nada toca el registro real ni el disco del autor (QSettings en XDG temporal)."""

from __future__ import annotations

import os
import time

import pytest

from conftest import config_temporal, repo_git, requiere_binding


def _esperar(app, tareas, plazo=60.0):
    fin = time.time() + plazo
    while tareas.activa and time.time() < fin:
        app.processEvents()
        time.sleep(0.01)
    app.processEvents()
    assert not tareas.activa


def _esperar_a(app, cond, plazo=30.0):
    fin = time.time() + plazo
    while not cond() and time.time() < fin:
        app.processEvents()
        time.sleep(0.01)
    assert cond()


@pytest.fixture
def entorno_temporal(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for v in ("GIT_AUTHOR_NAME", "GIT_COMMITTER_NAME"):
        monkeypatch.setenv(v, "prueba")
    for v in ("GIT_AUTHOR_EMAIL", "GIT_COMMITTER_EMAIL"):
        monkeypatch.setenv(v, "prueba@example.invalid")
    return tmp_path


@pytest.fixture
def piezas(app, entorno_temporal):
    """Controladores sobre un registro temporal con dos repos: `uno` (con cambios) y `dos` (limpio)."""
    from gui_comun.consola import Consola
    from gui_comun.tareas import Tareas
    from gui_comun.qt import QSettings
    from git_app.controladores.informes import Informes
    from git_app.controladores.operaciones import Operaciones
    from git_app.controladores.repositorios import Repositorios
    from git_app.services.config_service import ConfigService
    from git_app.services.settings_service import SettingsService
    from gui_comun.history_service import HistoryService
    QSettings.setPath(QSettings.Format.NativeFormat, QSettings.Scope.UserScope, str(entorno_temporal / "config"))
    archivo = config_temporal(entorno_temporal, ["uno", "dos"])
    repo_git(entorno_temporal / "repos" / "uno", con_cambio=True)
    repo_git(entorno_temporal / "repos" / "dos", con_cambio=False)
    settings = SettingsService()
    settings.set_fetch_on_status(False)
    settings.set_reports_dir(str(entorno_temporal / "informes"))
    consola = Consola()
    tareas = Tareas(consola)
    history = HistoryService()
    repos = Repositorios(settings, ConfigService(archivo), consola, tareas)
    ops = Operaciones(repos, history, consola, tareas)
    inf = Informes(settings, repos, history, consola, tareas)
    return dict(repos=repos, ops=ops, inf=inf, consola=consola, tareas=tareas, archivo=archivo, settings=settings, history=history)


@requiere_binding
def test_fila_y_modelo(app):
    from gui_comun.qt import Qt
    from git_app.modelos.repos import C_ESTADO, C_NOMBRE, ModeloRepos, fila_de, grupo_de
    from git_app.services.status_service import STATUS_BEHIND, STATUS_CLEAN, STATUS_UNCOMMITTED, RepoStatus
    assert grupo_de("web/_pubs/axiomata") == "web/_pubs" and grupo_de("raphi") == "(raíz)"
    f = fila_de("raphi", "/r/raphi", "main", True, RepoStatus("raphi", "/r/raphi", "main", STATUS_CLEAN, 0, 0, 0, "c9ec7fe – msg (hace 2 días)"))
    assert f["clave"] == "ok" and f["nivel"] == "positivo" and f["icono"] == "vcs-normal" and f["ultimo"] == "msg"
    assert fila_de("x", "/x", "main", False)["clave"] == "off"
    assert fila_de("x", "/x", "main", True)["clave"] == "sin_analizar"
    assert fila_de("x", "/x", "main", True, RepoStatus("x", "/x", "main", STATUS_UNCOMMITTED, 3), conflictos=1)["clave"] == "conflicto"
    assert fila_de("x", "/x", "main", True, RepoStatus("x", "/x", "main", STATUS_BEHIND, 0, 0, 2))["nivel"] == "activo"
    m = ModeloRepos()
    m.poner([f, fila_de("web/_pubs/axiomata", "/r/w", "main", True, RepoStatus("w", "/r/w", "main", STATUS_UNCOMMITTED, 2, 1, 0, "h – m (ayer)"))])
    assert m.rowCount() == 2 and m.columnCount() == 10
    assert m.data(m.index(1, C_ESTADO), Qt.ItemDataRole.DisplayRole) == "Cambios sin confirmar"
    assert m.data(m.index(1, C_ESTADO), m.R_NIVEL) == "neutro" and m.data(m.index(1, C_NOMBRE), m.R_ICONO) == "folder-git"
    assert m.data(m.index(1, 3), Qt.ItemDataRole.DisplayRole) == "2 mod." and m.data(m.index(1, 4), Qt.ItemDataRole.DisplayRole) == "1"
    c = m.contadores()
    assert c["total"] == 2 and c["sincronizados"] == 1 and c["con_cambios"] == 1 and c["sin_enviar"] == 1 and c["grupos"] == ["(raíz)", "web/_pubs"]
    assert m.indice_de("raphi") == 0 and m.fila(5) == {}


@requiere_binding
def test_registro_alta_baja_configurar(app, piezas):
    repos, archivo = piezas["repos"], piezas["archivo"]
    # 2026-11-02: ordenados por grupo y nombre (el panel de repositorios los agrupa)
    assert repos.total == 2 and [f["nombre"] for f in repos.modelo.todas()] == ["dos", "uno"]
    assert repos.anadir("", "main") and repos.anadir("uno", "main")          # errores
    assert repos.anadir("tres", "") == ""
    assert repos.total == 3 and "  - name: tres" in archivo.read_text(encoding="utf-8")
    assert repos.configurar("tres", "dev", False) == ""
    assert repos.modelo.fila(repos.modelo.indice_de("tres"))["clave"] == "off" and "    branch: dev" in archivo.read_text(encoding="utf-8")
    assert repos.configurar("nada", "x", True)
    repos.fijarSeleccion([repos.filaVisibleDe("tres")])
    assert repos.seleccion == ["tres"]
    assert repos.quitarSeleccion() == 1 and repos.total == 2 and "tres" not in archivo.read_text(encoding="utf-8")
    repos.fijarSeleccion([0])
    repos.alternarHabilitado()
    assert repos.modelo.fila(0)["habilitado"] is False
    repos.alternarHabilitado()
    assert repos.modelo.fila(0)["habilitado"] is True
    assert repos.fijarDirectorioBase("") and repos.fijarDirectorioBase(str(archivo.parent / "repos")) == ""


@requiere_binding
def test_analisis_detalles_y_filtros(app, piezas):
    repos, tareas = piezas["repos"], piezas["tareas"]
    assert "sin analizar" in repos.resumen
    repos.analizar()
    _esperar(app, tareas)
    filas = {f["nombre"]: f for f in repos.modelo.todas()}
    assert filas["uno"]["clave"] == "cambios" and filas["uno"]["modificados"] == 2 and filas["uno"]["sin_seguimiento"] == 1
    assert filas["dos"]["clave"] == "ok" and filas["dos"]["actividad"].startswith("hace")
    assert "1 sincronizados" in repos.resumen and "1 con cambios" in repos.resumen
    assert [(f["nombre"], f["contador"]) for f in repos.filtros][:2] == [("todos", 2), ("cambios", 1)]
    assert repos.grupos == [{"nombre": "grupo:(raíz)", "texto": "(raíz)", "icono": "folder", "contador": 2}]
    repos.fijarFiltro("cambios")
    assert repos.filtrado.filas == 1 and repos.filtro == "cambios"
    repos.fijarFiltro("grupo:(raíz)")
    assert repos.filtrado.filas == 2 and repos.filtro == "grupo:(raíz)"
    repos.fijarFiltro("todos")
    # la caché queda escrita y se vuelve a leer
    assert repos._ruta_cache().is_file()
    # detalles del actual
    repos.fijarActual(repos.filaVisibleDe("uno"))
    _esperar_a(app, lambda: repos.detalles.get("locales") is not None)
    assert repos.actual == "uno" and repos.hayCambios and not repos.hayConflictos
    tipos = sorted(a["tipo"] for a in repos.cambios.todas())
    assert tipos == ["?", "M"] and repos.historial.filas == 1 and repos.historial.fila(0)["mensaje"] == "inicio"
    assert repos.ramas.fila(0) == {"nombre": "main", "tipo": "local", "actual": True}
    assert repos.contexto == "uno · main" and repos.detalles["modificados"] == 1 and repos.detalles["sin_seguimiento"] == 1
    assert "dos" in repos.diferencia("a.txt") and "tres" in repos.diferencia("nuevo.txt")
    # paleta: ir a
    entradas = repos.entradas_paleta("un")
    assert [e["texto"] for e in entradas] == ["Ir a dos", "Ir a uno"]
    idos = []
    repos.irA.connect(idos.append)
    entradas[1]["ejecutar"]()
    assert idos == ["uno"]
    # ramas: crear y cambiar
    assert repos.crearRama("prueba") == ""
    _esperar(app, tareas)
    _esperar_a(app, lambda: repos.detalles.get("rama") == "prueba")
    assert repos.cambiarRama("main") == ""
    _esperar(app, tareas)
    _esperar_a(app, lambda: repos.detalles.get("rama") == "main")
    assert repos.cambiarRama("no-existe")


@requiere_binding
def test_operaciones_confirmar_y_verificar(app, piezas):
    repos, ops, tareas = piezas["repos"], piezas["ops"], piezas["tareas"]
    repos.analizar()
    _esperar(app, tareas)
    assert ops.confirmar("x")                                      # sin repo actual
    repos.fijarActual(repos.filaVisibleDe("uno"))
    _esperar_a(app, lambda: repos.detalles.get("locales") is not None)
    assert ops.confirmar("") and ops.confirmar("feat: prueba") == ""
    _esperar(app, tareas)
    _esperar_a(app, lambda: repos.modelo.fila(repos.modelo.indice_de("uno"))["clave"] == "ok")
    assert ops.resultados.fila(0)["resultado"] == "confirmado" and "Commit en uno" in ops.ultimoResumen
    # verificación (sync --check) sobre todos los habilitados (sin selección ni actual): un resultado por repo
    repos.fijarSeleccion([])
    repos.fijarActual(-1)
    ops.sincronizar("", True, False, False)
    _esperar(app, tareas)
    assert ops.resultados.filas == 2 and all(f["resultado"] == "sin cambios" for f in ops.resultados.todas())
    assert "Sincronizados: 0" in ops.ultimoResumen
    # pull sin remoto: error por repo, sin excepción
    ops.obtener()
    _esperar(app, tareas)
    assert ops.resultados.filas == 2 and all(f["resultado"] == "error" for f in ops.resultados.todas())


@requiere_binding
def test_informes(app, piezas, tmp_path):
    inf, tareas = piezas["inf"], piezas["tareas"]
    ruta = str(tmp_path / "informes" / "git-status-prueba.md")
    generados = []
    inf.generado.connect(generados.append)
    inf.generar(ruta, "md", 7, False)
    _esperar(app, tareas)
    assert generados == [ruta] and os.path.isfile(ruta) and inf.lista.filas == 1 and inf.lista.fila(0)["existe"]
    texto = open(ruta, encoding="utf-8").read()
    assert "# Reporte de estado" in texto and "| uno |" in texto
    inf.consultarActividad(7)
    _esperar(app, tareas)
    _esperar_a(app, lambda: inf.actividad.filas == 2)
    assert inf.diasActividad == 7
    assert inf.borrar(ruta, inf.lista.fila(0)["cuando"]) == "" and inf.lista.filas == 0 and not os.path.exists(ruta)
    assert inf.rutaSugerida("csv").endswith(".csv")
