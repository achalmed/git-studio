"""test_espacio.py — la reingeniería de 2026-11-02 sobre repositorios temporales (nada del autor):

- servicios puros: la diferencia lado a lado por trozos y los carriles del grafo;
- el espacio de un repositorio (`Espacio`): preparado y no preparado, preparar y quitar por archivo y por trozo,
  descartar (lo nuevo va a la papelera, aquí sustituida), confirmar con verificación, amend, el grafo con una fusión,
  un commit y la comparación de dos, ramas (crear, cambiar, fusionar, borrar), etiquetas, conflictos (versiones, usar la
  nuestra, abortar) y traer de un remoto;
- los lotes con previsualización: el plan de obtener, enviar y sincronizar y el envío con su verificación (↑ en 0).
"""

from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path

import pytest

from conftest import requiere_binding

ENV_GIT = dict(GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_NAME="prueba", GIT_COMMITTER_NAME="prueba",
               GIT_AUTHOR_EMAIL="prueba@example.invalid", GIT_COMMITTER_EMAIL="prueba@example.invalid")


def git(ruta: Path, *args: str, ok: bool = True) -> str:
    r = subprocess.run(["git", "-C", str(ruta), *args], capture_output=True, text=True, env=dict(os.environ, **ENV_GIT))
    if ok:
        assert r.returncode == 0, r.stderr
    return r.stdout


def _esperar(app, tareas, plazo=30.0):
    """Hasta que no quede ningún hilo vivo, también las lecturas silenciosas del espacio (y lo que encadenan)."""
    fin = time.time() + plazo
    quietos = 0
    while time.time() < fin and quietos < 5:
        app.processEvents()
        quietos = quietos + 1 if not tareas._vivos else 0
        time.sleep(0.02)
    app.processEvents()
    assert not tareas._vivos


def _hasta(app, cond, plazo=20.0):
    fin = time.time() + plazo
    while not cond() and time.time() < fin:
        app.processEvents()
        time.sleep(0.01)
    assert cond()


LINEAS = "".join(f"linea {i}\n" for i in range(1, 31))


# ---------------------------------------------------------------- servicios puros
def test_diferencia_lado_a_lado_y_parche_de_un_trozo():
    from gui_comun import diferencias                    # 2026-11-03: la de gui-comun 3.1 (era una copia en services/)
    texto = ("diff --git a/x b/x\nindex 1..2 100644\n--- a/x\n+++ b/x\n@@ -1,3 +1,3 @@ titulo\n uno\n-dos\n+DOS\n tres\n"
             "@@ -10,2 +10,3 @@\n diez\n+nueva\n once\n\\ No newline at end of file\n")
    d = diferencias.analizar(texto)
    assert len(d["trozos"]) == 2 and d["anadidas"] == 2 and d["quitadas"] == 1
    cambio = [f for f in d["filas"] if f["tipo"] == "cambio"][0]
    assert (cambio["izqNum"], cambio["izq"], cambio["derNum"], cambio["der"]) == (2, "dos", 2, "DOS")   # emparejadas
    anadida = [f for f in d["filas"] if f["tipo"] == "anadida"][0]
    assert anadida["derNum"] == 11 and anadida["izqTipo"] == "vacia"
    assert [f["tipo"] for f in d["filas"]].count("trozo") == 2 and d["filas"][-1]["tipo"] == "aviso"
    parche = diferencias.parche_de_trozo(d, 1)
    assert parche.startswith("diff --git a/x b/x") and "@@ -10,2 +10,3 @@" in parche and "-dos" not in parche
    assert diferencias.parche_de_trozo(d, 5) == ""
    assert diferencias.analizar("Binary files a/x and b/x differ\n")["binario"]


def test_carriles_de_una_fusion():
    from git_app.services import grafo
    # m fusiona b (rama) en a; c es el ancestro común
    commits = [{"hash": "m", "padres": ["a", "b"]}, {"hash": "b", "padres": ["c"]}, {"hash": "a", "padres": ["c"]},
               {"hash": "c", "padres": []}]
    filas = {f["hash"]: f for f in grafo.carriles(commits)}
    assert filas["m"]["columna"] == 0 and [0.0, 0.5, 1.0, 1.0] in [list(map(float, s)) for s in filas["m"]["segmentos"]]
    assert filas["b"]["columna"] == 1 and filas["a"]["columna"] == 0
    # a apunta a c, que ya esperaba el carril 1: de su nodo sale un trazo al carril 1, y el carril 1 sigue de largo
    assert [0, 0.5, 1, 1] in filas["a"]["segmentos"] and [1, 0.5, 1, 1] in filas["a"]["segmentos"]
    assert filas["c"]["columna"] == 1 and filas["c"]["segmentos"] == [[1, 0, 1, 0.5]]
    assert grafo.carriles([]) == []


# ------------------------------------------------------------------------ espacio
@pytest.fixture
def espacio(app, tmp_path, monkeypatch):
    """Un registro temporal con `tesis` (con remoto bare) y su `Espacio` abierto en ella."""
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    for k, v in ENV_GIT.items():
        monkeypatch.setenv(k, v)
    from gui_comun import errores as gc_errores
    from gui_comun.consola import Consola
    from gui_comun.qt import QSettings
    from gui_comun.tareas import Tareas
    from git_app.controladores.espacio import Espacio
    from git_app.controladores.operaciones import Operaciones
    from git_app.controladores.repositorios import Repositorios
    from git_app.services.config_service import ConfigService
    from git_app.services.settings_service import SettingsService
    from gui_comun.history_service import HistoryService
    QSettings.setPath(QSettings.Format.NativeFormat, QSettings.Scope.UserScope, str(tmp_path / "config"))
    base = tmp_path / "repos"
    tesis, remoto = base / "tesis", tmp_path / "remoto.git"
    tesis.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remoto)], check=True)
    git(tesis, "init", "-q", "-b", "main")
    (tesis / "a.txt").write_text(LINEAS, encoding="utf-8")
    git(tesis, "add", "-A")
    git(tesis, "commit", "-q", "-m", "inicio")
    git(tesis, "remote", "add", "origin", str(remoto))
    git(tesis, "push", "-q", "-u", "origin", "main")
    archivo = tmp_path / "repos-config.yml"
    archivo.write_text(f"base_directory: {base}\nrepositories:\n  - name: tesis\n    branch: main\n    enabled: true\n"
                       'default_commit_message: "chore: prueba"\n', encoding="utf-8")
    consola = Consola()
    errores = gc_errores.Errores(consola)
    gc_errores.fijar_predeterminado(errores)
    tareas = Tareas(consola, errores=errores)
    settings = SettingsService()
    settings.set_fetch_on_status(False)
    repos = Repositorios(settings, ConfigService(archivo), consola, tareas)
    esp = Espacio(repos, consola, tareas)
    ops = Operaciones(repos, HistoryService(), consola, tareas)
    repos.fijarActual(repos.filaVisibleDe("tesis"))
    _esperar(app, tareas)
    _hasta(app, lambda: esp.historial.filas == 1)
    yield dict(esp=esp, repos=repos, ops=ops, tareas=tareas, errores=errores, ruta=tesis, remoto=remoto, consola=consola)
    gc_errores.fijar_predeterminado(None)


def _releer(app, p):
    p["esp"].recargar()
    _esperar(app, p["tareas"])


@requiere_binding
def test_cambios_por_archivo_y_por_trozo(app, espacio):
    esp, ruta = espacio["esp"], espacio["ruta"]
    assert esp.hayRepo and esp.nombre == "tesis" and esp.estado["rama"] == "main" and esp.estado["upstream"] == "origin/main"
    (ruta / "a.txt").write_text(LINEAS.replace("linea 2\n", "LINEA 2\n").replace("linea 28\n", "LINEA 28\n"), encoding="utf-8")
    (ruta / "nuevo con espacio.md").write_text("hola\n", encoding="utf-8")
    _releer(app, espacio)
    assert sorted(a["ruta"] for a in esp.noPreparados.todas()) == ["a.txt", "nuevo con espacio.md"] and esp.preparados.filas == 0
    # la diferencia del archivo: dos trozos; preparar solo el segundo
    esp.verArchivo("a.txt", False)
    assert esp.diferencia.trozos == 2 and esp.diferencia.ruta == "a.txt" and not esp.diferencia.preparado
    assert esp.prepararTrozo(1)
    _esperar(app, espacio["tareas"])
    preparado = git(ruta, "diff", "--cached")
    assert "LINEA 28" in preparado and "LINEA 2\n" not in preparado
    assert [a["ruta"] for a in esp.preparados.todas()] == ["a.txt"] and "a.txt" in [a["ruta"] for a in esp.noPreparados.todas()]
    # quitar el trozo preparado
    esp.verArchivo("a.txt", True)
    assert esp.diferencia.preparado and esp.diferencia.trozos == 1
    assert esp.quitarTrozo(0)
    _esperar(app, espacio["tareas"])
    assert git(ruta, "diff", "--cached") == ""
    # por archivo: preparar, quitar, preparar todo, quitar todo
    assert esp.preparar("nuevo con espacio.md")
    _esperar(app, espacio["tareas"])
    assert [a["ruta"] for a in esp.preparados.todas()] == ["nuevo con espacio.md"]
    assert esp.quitar("nuevo con espacio.md")
    assert esp.prepararTodo()
    _esperar(app, espacio["tareas"])
    assert esp.preparados.filas == 2 and esp.noPreparados.filas == 0
    assert esp.quitarTodo()
    _esperar(app, espacio["tareas"])
    assert esp.preparados.filas == 0 and esp.noPreparados.filas == 2


@requiere_binding
def test_descartar_un_trozo_un_archivo_y_lo_nuevo_a_la_papelera(app, espacio, monkeypatch):
    from git_app.services import papelera
    esp, ruta = espacio["esp"], espacio["ruta"]
    a_papelera = []
    monkeypatch.setattr(papelera, "a_la_papelera", lambda r: (a_papelera.append(r), (True, ""))[1])
    (ruta / "a.txt").write_text(LINEAS.replace("linea 2\n", "LINEA 2\n").replace("linea 28\n", "LINEA 28\n"), encoding="utf-8")
    (ruta / "borrador.md").write_text("x\n", encoding="utf-8")
    _releer(app, espacio)
    esp.verArchivo("a.txt", False)
    assert esp.descartarTrozo(0)
    _esperar(app, espacio["tareas"])
    texto = (ruta / "a.txt").read_text(encoding="utf-8")
    assert "linea 2\n" in texto and "LINEA 28" in texto                 # solo el primer trozo volvió atrás
    assert esp.descartar("a.txt")
    _esperar(app, espacio["tareas"])
    assert (ruta / "a.txt").read_text(encoding="utf-8") == LINEAS
    assert esp.descartar("borrador.md") and a_papelera == [str(ruta / "borrador.md")]   # lo nuevo, a la papelera
    assert not esp.descartar("no-esta.txt")


@requiere_binding
def test_confirmar_con_verificacion_y_amend(app, espacio):
    esp, ruta, tareas = espacio["esp"], espacio["ruta"], espacio["tareas"]
    assert esp.confirmar("", "", False, False) and esp.confirmar("x", "", False, False)      # sin resumen · nada preparado
    (ruta / "b.txt").write_text("b\n", encoding="utf-8")
    _releer(app, espacio)
    verificadas, confirmados = [], []
    tareas.verificada.connect(lambda n, ok, d: verificadas.append(ok))
    esp.confirmado.connect(lambda: confirmados.append(1))
    assert esp.confirmar("Añade b", "El porqué del cambio.", False, True) == ""             # preparar todo y confirmar
    _esperar(app, tareas)
    assert git(ruta, "log", "-1", "--format=%B").strip() == "Añade b\n\nEl porqué del cambio."
    assert verificadas == [True] and confirmados == [1]
    assert esp.ultimoMensaje()["resumen"] == "Añade b"
    assert esp.confirmar("Añade b (corregido)", "", True, False) == ""                     # amend
    _esperar(app, tareas)
    assert git(ruta, "log", "--format=%s").splitlines() == ["Añade b (corregido)", "inicio"]


@requiere_binding
def test_grafo_commit_y_comparacion(app, espacio):
    esp, ruta = espacio["esp"], espacio["ruta"]
    git(ruta, "switch", "-q", "-c", "capitulo")
    (ruta / "c.txt").write_text("c\n", encoding="utf-8")
    git(ruta, "add", "-A"); git(ruta, "commit", "-q", "-m", "capítulo")
    git(ruta, "switch", "-q", "main")
    (ruta / "d.txt").write_text("d\n", encoding="utf-8")
    git(ruta, "add", "-A"); git(ruta, "commit", "-q", "-m", "portada")
    git(ruta, "merge", "-q", "--no-ff", "-m", "fusiona", "capitulo")
    git(ruta, "tag", "v1")
    _releer(app, espacio)
    filas = esp.historial.todas()
    assert [f["resumen"] for f in filas][0] == "fusiona" and len(filas) == 4
    assert filas[0]["cabeza"] and "tag: v1" in filas[0]["refs"] and max(f["carriles"] for f in filas) == 2
    fusion, inicio = filas[0]["hash"], filas[-1]["hash"]
    esp.elegirCommit(fusion)
    assert esp.commit["resumen"] == "fusiona" and [a["ruta"] for a in esp.archivosCommit.todas()] == ["c.txt"]
    assert esp.diferenciaCommit.ruta == "c.txt" and esp.diferenciaCommit.anadidas == 1
    esp.compararCon(inicio)
    assert sorted(a["ruta"] for a in esp.archivosCommit.todas()) == ["c.txt", "d.txt"] and esp.commit["comparando"]
    esp.elegirCommit(inicio)                                                     # el commit raíz: contra el árbol vacío
    assert [a["ruta"] for a in esp.archivosCommit.todas()] == ["a.txt"]


@requiere_binding
def test_ramas_y_etiquetas(app, espacio):
    esp, ruta, tareas = espacio["esp"], espacio["ruta"], espacio["tareas"]
    assert esp.crearRama("con espacio", "", True)                              # nombre inválido
    assert esp.crearRama("tema", "", True) == ""
    _esperar(app, tareas)
    assert git(ruta, "branch", "--show-current").strip() == "tema" and esp.estado["rama"] == "tema"
    (ruta / "t.txt").write_text("t\n", encoding="utf-8")
    git(ruta, "add", "-A"); git(ruta, "commit", "-q", "-m", "tema")
    esp.cambiarRama("main", "local")
    _esperar(app, tareas)
    assert git(ruta, "branch", "--show-current").strip() == "main"
    esp.borrarRama("tema", False)                                              # sin fusionar: git se niega y se presenta
    _esperar(app, tareas)
    assert "tema" in git(ruta, "branch") and espacio["errores"].cuantos >= 1
    assert "tema" in espacio["errores"].actual["descripcion"]
    esp.fusionar("tema")
    _esperar(app, tareas)
    assert (ruta / "t.txt").is_file()
    esp.borrarRama("tema", False)
    _esperar(app, tareas)
    assert "tema" not in git(ruta, "branch")
    ramas = {r["nombre"]: r for r in esp.ramas.todas()}
    assert ramas["main"]["actual"] and ramas["main"]["adelante"] == 1 and ramas["origin/main"]["tipo"] == "remota"
    assert esp.crearEtiqueta("v2", "", "versión dos") == ""
    _esperar(app, tareas)
    assert git(ruta, "tag").split() == ["v2"] and git(ruta, "cat-file", "-t", "v2").strip() == "tag"   # anotada
    esp.borrarEtiqueta("v2")
    _esperar(app, tareas)
    assert git(ruta, "tag").strip() == ""


@requiere_binding
def test_conflictos_usar_la_nuestra_y_abortar(app, espacio):
    esp, ruta, tareas = espacio["esp"], espacio["ruta"], espacio["tareas"]

    def conflicto(vuelta=""):
        git(ruta, "switch", "-q", "-c", "otra")
        (ruta / "a.txt").write_text(f"de la otra{vuelta}\n", encoding="utf-8")
        git(ruta, "commit", "-q", "-am", "otra")
        git(ruta, "switch", "-q", "main")
        (ruta / "a.txt").write_text(f"de main{vuelta}\n", encoding="utf-8")
        git(ruta, "commit", "-q", "-am", "main")
        git(ruta, "merge", "otra", ok=False)
        _releer(app, espacio)

    conflicto()
    assert esp.estado["fusion"] and esp.rutasConflicto == ["a.txt"] and esp.estado["nuestra"] == "main"
    v = esp.versiones("a.txt")
    assert v["nuestra"] == "de main\n" and v["suya"] == "de la otra\n" and v["marcas"] and "otra" in v["nombreSuya"]
    assert esp.marcarResuelto("a.txt")                                          # con marcas: no
    assert esp.usarVersion("a.txt", "ours")
    _esperar(app, tareas)
    assert (ruta / "a.txt").read_text(encoding="utf-8") == "de main\n" and esp.conflictos.filas == 0
    git(ruta, "commit", "-q", "--no-edit")
    git(ruta, "branch", "-D", "otra")
    conflicto(" 2")
    assert esp.estado["fusion"]
    esp.abortarFusion()
    _esperar(app, tareas)
    assert not git_service_fusion(ruta) and (ruta / "a.txt").read_text(encoding="utf-8") == "de main 2\n"


def git_service_fusion(ruta) -> bool:
    from git_app.services import git_service
    return git_service.merge_in_progress(str(ruta))


@requiere_binding
def test_traer_y_lotes_con_previsualizacion(app, espacio, tmp_path):
    esp, repos, ops, tareas, ruta, remoto = (espacio[k] for k in ("esp", "repos", "ops", "tareas", "ruta", "remoto"))
    # otra copia empuja un commit: tras «traer», ↓1
    copia = tmp_path / "copia"
    subprocess.run(["git", "clone", "-q", str(remoto), str(copia)], check=True, env=dict(os.environ, **ENV_GIT))
    (copia / "x.txt").write_text("x\n", encoding="utf-8")
    git(copia, "add", "-A"); git(copia, "commit", "-q", "-m", "desde la copia"); git(copia, "push", "-q")
    esp.traer()
    _esperar(app, tareas)
    _hasta(app, lambda: esp.estado.get("atras") == 1)
    repos.analizar()
    _esperar(app, tareas)
    plan = ops.plan("obtener", False, False, ["tesis"])
    assert plan == [{"repo": "tesis", "incluido": True, "pasos": "traer 1 commit(s)", "motivo": "", "nivel": "positivo"}]
    assert ops.plan("enviar", False, False, ["tesis"])[0]["incluido"] is False          # nada que enviar
    ops.ejecutarLote("obtener", ["tesis"], "", False, False, False)
    _esperar(app, tareas)
    assert (ruta / "x.txt").is_file()
    # un commit local: el plan de enviar lo incluye; enviar verifica que ↑ quedó en 0
    (ruta / "y.txt").write_text("y\n", encoding="utf-8")
    git(ruta, "add", "-A"); git(ruta, "commit", "-q", "-m", "local")
    repos.analizar()
    _esperar(app, tareas)
    plan = ops.plan("enviar", False, False, [])
    assert plan[0]["incluido"] and plan[0]["pasos"].startswith("enviar 1 commit(s)")
    sinc = ops.plan("sincronizar", True, False, ["tesis"])
    assert sinc[0]["pasos"] == "enviar"                                            # sin pull, nada que confirmar
    verificadas = []
    tareas.verificada.connect(lambda n, ok, d: verificadas.append((ok, d)))
    ops.ejecutarLote("enviar", ["tesis"], "", False, False, False)
    _esperar(app, tareas)
    assert verificadas and verificadas[-1][0] and "al día" in verificadas[-1][1]
    assert git(ruta, "rev-list", "--count", "origin/main..main").strip() == "0"
    # desactivado: aparece en el plan, sin marcar
    repos.fijarSeleccion([repos.filaVisibleDe("tesis")])
    repos.alternarHabilitado()
    assert ops.plan("obtener", False, False, [])[0]["incluido"] is False


# --------------------------------------------------------- pendientes 2026-11-03: lo que quedó fuera de la jornada
@requiere_binding
def test_preparar_quitar_y_descartar_lineas_sueltas(app, espacio):
    """Dentro de un trozo con dos cambios se prepara uno solo (y se quita), y se descarta otro sin tocar el resto."""
    esp, ruta, tareas = espacio["esp"], espacio["ruta"], espacio["tareas"]
    (ruta / "a.txt").write_text(LINEAS.replace("linea 2\n", "LINEA 2\n").replace("linea 4\n", "LINEA 4\n"), encoding="utf-8")
    _releer(app, espacio)
    esp.verArchivo("a.txt", False)
    filas = esp.diferencia.filas.todas()
    assert esp.diferencia.trozos == 1                                          # un solo trozo con los dos cambios
    fila_4 = next(i for i, f in enumerate(filas) if f["der"] == "LINEA 4")
    assert esp.prepararLineas([fila_4])
    _esperar(app, tareas)
    assert git(ruta, "show", ":a.txt") == LINEAS.replace("linea 4\n", "LINEA 4\n")       # solo esa línea, al índice
    # quitarla del índice desde la diferencia de lo preparado
    esp.verArchivo("a.txt", True)
    fila = next(i for i, f in enumerate(esp.diferencia.filas.todas()) if f["der"] == "LINEA 4")
    assert esp.quitarLineas([fila])
    _esperar(app, tareas)
    assert git(ruta, "diff", "--cached") == ""
    # descartar una línea del árbol: la otra sigue cambiada
    esp.verArchivo("a.txt", False)
    fila_2 = next(i for i, f in enumerate(esp.diferencia.filas.todas()) if f["der"] == "LINEA 2")
    assert esp.descartarLineas([fila_2])
    _esperar(app, tareas)
    assert (ruta / "a.txt").read_text(encoding="utf-8") == LINEAS.replace("linea 4\n", "LINEA 4\n")
    assert not esp.prepararLineas([])                                          # sin filas: nada
    fila_contexto = next(i for i, f in enumerate(esp.diferencia.filas.todas()) if f["tipo"] == "igual")
    assert not esp.prepararLineas([fila_contexto])                             # una fila sin cambio: aviso, nada


@requiere_binding
def test_guardar_aplicar_y_borrar_guardados(app, espacio):
    esp, ruta, tareas = espacio["esp"], espacio["ruta"], espacio["tareas"]
    (ruta / "a.txt").write_text(LINEAS + "nueva\n", encoding="utf-8")
    (ruta / "suelto.md").write_text("sin seguimiento\n", encoding="utf-8")
    _releer(app, espacio)
    verificadas = []
    tareas.verificada.connect(lambda nombre, ok, detalle: verificadas.append((nombre, ok)))
    esp.guardarCambios("antes de cambiar de rama", True)
    _esperar(app, tareas)
    _releer(app, espacio)
    assert verificadas[-1] == ("Guardar los cambios", True)
    assert esp.guardados.filas == 1 and esp.noPreparados.filas == 0 and not (ruta / "suelto.md").exists()
    g = esp.guardados.fila(0)
    assert g["ref"] == "stash@{0}" and g["mensaje"] == "antes de cambiar de rama" and g["rama"] == "main"
    esp.elegirGuardado("stash@{0}")
    assert sorted(a["ruta"] for a in esp.archivosGuardado.todas()) == ["a.txt", "suelto.md"]
    assert esp.diferenciaGuardado.ruta in ("a.txt", "suelto.md") and esp.diferenciaGuardado.anadidas >= 1
    esp.verArchivoGuardado("suelto.md")
    assert esp.diferenciaGuardado.anadidas == 1                                # el sin seguimiento, también
    # aplicar sin quitar: los cambios vuelven y el guardado sigue
    esp.aplicarGuardado("stash@{0}", False)
    _esperar(app, tareas)
    _releer(app, espacio)
    assert (ruta / "a.txt").read_text(encoding="utf-8").endswith("nueva\n") and (ruta / "suelto.md").exists()
    assert esp.guardados.filas == 1
    # borrar: un guardado menos (verificado)
    esp.borrarGuardado("stash@{0}")
    _esperar(app, tareas)
    _releer(app, espacio)
    assert esp.guardados.filas == 0 and verificadas[-1] == ("Borrar el guardado", True) and esp.guardado == ""
    # aplicar y quitar (pop) en otro guardado, con lo preparado repuesto
    git(ruta, "add", "a.txt")
    esp.guardarCambios("", False)
    _esperar(app, tareas)
    _releer(app, espacio)
    assert esp.guardados.filas == 1 and (ruta / "suelto.md").exists()          # sin -u, lo sin seguimiento se queda
    esp.aplicarGuardado("stash@{0}", True)
    _esperar(app, tareas)
    _releer(app, espacio)
    assert esp.guardados.filas == 0 and "a.txt" in [a["ruta"] for a in esp.preparados.todas()]


@requiere_binding
def test_cherry_pick_limpio_con_conflicto_y_abortado(app, espacio):
    esp, ruta, tareas = espacio["esp"], espacio["ruta"], espacio["tareas"]
    git(ruta, "switch", "-q", "-c", "otra")
    (ruta / "b.txt").write_text("de la otra\n", encoding="utf-8")
    git(ruta, "add", "b.txt")
    git(ruta, "commit", "-q", "-m", "añade b")
    limpio = git(ruta, "rev-parse", "HEAD").strip()
    (ruta / "a.txt").write_text("choca\n", encoding="utf-8")
    git(ruta, "commit", "-q", "-am", "choca con main")
    choca = git(ruta, "rev-parse", "HEAD").strip()
    git(ruta, "switch", "-q", "main")
    (ruta / "a.txt").write_text("de main\n", encoding="utf-8")
    git(ruta, "commit", "-q", "-am", "main cambia a")
    _releer(app, espacio)
    esp.cherryPick(limpio)
    _esperar(app, tareas)
    assert (ruta / "b.txt").read_text(encoding="utf-8") == "de la otra\n"
    assert f"(cherry picked from commit {limpio})" in git(ruta, "log", "-1", "--format=%B")
    esp.cherryPick(choca)
    _esperar(app, tareas)
    _releer(app, espacio)
    assert esp.estado["fusion"] and esp.estado["cherryPick"] and esp.rutasConflicto == ["a.txt"]
    assert "choca con main" in esp.estado["suya"]
    esp.abortarFusion()
    _esperar(app, tareas)
    _releer(app, espacio)
    assert not esp.estado["fusion"] and (ruta / "a.txt").read_text(encoding="utf-8") == "de main\n"


@requiere_binding
def test_autoria_de_un_archivo(app, espacio):
    esp, ruta = espacio["esp"], espacio["ruta"]
    (ruta / "a.txt").write_text(LINEAS.replace("linea 3\n", "LINEA 3\n"), encoding="utf-8")
    git(ruta, "commit", "-q", "-am", "cambia la 3")
    (ruta / "a.txt").write_text(LINEAS.replace("linea 3\n", "LINEA 3\n").replace("linea 5\n", "sin confirmar\n"), encoding="utf-8")
    _releer(app, espacio)
    esp.verAutoria("a.txt", "")
    filas = esp.autoria.todas()
    assert len(filas) == 30 and esp.autoriaRuta == "a.txt"
    assert filas[2]["texto"] == "LINEA 3" and filas[2]["resumen"] == "cambia la 3" and filas[2]["autor"] == "prueba"
    assert filas[0]["resumen"] == "inicio" and filas[0]["hash"] != filas[2]["hash"]
    assert filas[4]["autor"] == "sin confirmar" and filas[4]["hash"] == ""
    primero = git(ruta, "rev-list", "--max-parents=0", "HEAD").strip()
    esp.verAutoria("a.txt", primero)                                          # en un commit: la versión de entonces
    assert esp.autoria.fila(2)["texto"] == "linea 3"


@requiere_binding
def test_editar_el_resultado_de_un_conflicto_y_marcarlo(app, espacio):
    """El resultado se escribe con el editor común (ControladorEditor) y se marca resuelto solo sin marcas."""
    esp, ruta, tareas = espacio["esp"], espacio["ruta"], espacio["tareas"]
    git(ruta, "switch", "-q", "-c", "otra")
    (ruta / "a.txt").write_text("de la otra\n", encoding="utf-8")
    git(ruta, "commit", "-q", "-am", "otra")
    git(ruta, "switch", "-q", "main")
    (ruta / "a.txt").write_text("de main\n", encoding="utf-8")
    git(ruta, "commit", "-q", "-am", "main")
    git(ruta, "merge", "otra", ok=False)
    _releer(app, espacio)
    v = esp.versiones("a.txt")
    assert v["rutaAbsoluta"] == str(ruta / "a.txt")
    ed = esp.editorConflictos
    texto = ed.leer(v["rutaAbsoluta"])
    assert "<<<<<<<" in texto
    assert ed.guardar(v["rutaAbsoluta"], "de main\nde la otra\n", False) == ""
    assert esp.marcarResuelto("a.txt") == ""
    _esperar(app, tareas)
    assert esp.conflictos.filas == 0 and git(ruta, "show", ":a.txt") == "de main\nde la otra\n"
    ed.soltar()


def test_un_worktree_es_un_repositorio(tmp_path):
    """`.git` como archivo (`gitdir: …`, un worktree o un submódulo) ya no se rechaza; un archivo cualquiera, sí."""
    from git_app.services import git_service
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    (repo / "x").write_text("x\n", encoding="utf-8")
    git(repo, "add", "x")
    git(repo, "commit", "-q", "-m", "x")
    git(repo, "worktree", "add", "-q", str(tmp_path / "arbol"), "-b", "otra")
    assert git_service.is_repo(str(repo)) and git_service.is_repo(str(tmp_path / "arbol"))
    falso = tmp_path / "falso"
    falso.mkdir()
    (falso / ".git").write_text("no soy un gitdir\n", encoding="utf-8")
    assert not git_service.is_repo(str(falso)) and not git_service.is_repo(str(tmp_path / "nada"))


@requiere_binding
def test_abrir_el_archivo_elegido_en_positron_ya_abierto(app, espacio, tmp_path, monkeypatch):
    """2026-11-28: el archivo elegido (Cambios o un commit) va a la ventana de Positron abierta (`--reuse-window`), en
    su primera línea cambiada; un borrado no se abre; sin Positron, un aviso. Aquí `positron` es un guion que anota."""
    esp, ruta = espacio["esp"], espacio["ruta"]
    falso, registro = tmp_path / "bin", tmp_path / "positron.log"
    falso.mkdir()
    (falso / "positron").write_text(f'#!/bin/sh\nprintf "%s\\n" "$@" > "{registro}"\n', encoding="utf-8")
    (falso / "positron").chmod(0o755)
    monkeypatch.setenv("PATH", f"{falso}{os.pathsep}{os.environ['PATH']}")
    assert esp.archivoEditor == ""                      # nada elegido aún
    (ruta / "a.txt").write_text(LINEAS.replace("linea 7\n", "LINEA 7\n"), encoding="utf-8")
    _releer(app, espacio)
    esp.verArchivo("a.txt", False)
    assert esp.archivoEditor == "a.txt" and esp.hayEditor
    assert esp.abrirEnEditor()
    _hasta(app, lambda: registro.exists() and registro.read_text(encoding="utf-8").strip() != "")
    assert registro.read_text(encoding="utf-8").split("\n")[:3] == ["--reuse-window", "--goto", f"{ruta / 'a.txt'}:7"]
    # un releer no le quita la elección a un archivo de un commit elegido a mano
    git(ruta, "rm", "-q", "-f", "a.txt"); git(ruta, "commit", "-q", "-m", "fuera a")
    _releer(app, espacio)
    esp.elegirCommit(esp.historial.todas()[0]["hash"])
    assert esp.diferenciaCommit.ruta == "a.txt" and esp.archivoEditor == ""   # borrado: no hay qué abrir
    avisos = []
    esp.aviso.connect(lambda t, _k: avisos.append(t))
    assert not esp.abrirEnEditor() and avisos
    # sin Positron en el PATH
    from git_app.services import editor_service
    monkeypatch.setenv("PATH", "/nonexistent")
    assert not editor_service.disponible()
    assert editor_service.abrir(str(ruta / "x"))[0] is False
