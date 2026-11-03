"""test_studio.py — Git Studio (QML + Kirigami sobre gui-comun 3.x, VentanaBase) abre su ventana sin pantalla con el Python del
sistema y encuentra sus backends en este mismo repo (sesión 9; piloto QML el 2026-11-01).

- los backends cuelgan de la raíz de este repo y existen; ninguno se busca por SCRIPTS_LINUX (retirada de core/env);
- `gui_comun` (lo común de los studios) se importa del repo `gui-comun/` (o instalado);
- la ventana principal se carga y se cierra con `QT_QPA_PLATFORM=offscreen`, y `studio/main.py --smoke` sale con 0;
- cada página y diálogo QML del studio se instancia sin errores; ningún color propio en el QML.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import PYTHON_SISTEMA, REPO, STUDIO, correr_python, entorno_gui, requiere_binding, requiere_sistema

QML = STUDIO / "git_app" / "qml"

RUTAS = """
import sys, json; sys.path.insert(0, sys.argv[1])
from git_app.utils import paths
import gui_comun
print(json.dumps({"gui_comun": gui_comun.__file__, **{n: str(getattr(paths, n)) for n in ['BACKEND_DOWNLOAD', 'BACKEND_SYNC']}}))
"""

ABRIR = """
import sys, json; sys.path.insert(0, sys.argv[1])
from git_app import aplicacion
from gui_comun.nucleo import Aplicacion
from gui_comun.qt import QTimer
app = Aplicacion("git-studio", "Git Studio", version="prueba", nombre_ajustes="GitStudio")
piezas = aplicacion.construir(app); app.exponer("descripcionStudio", "prueba")
errores = []
app.motor.warnings.connect(lambda avisos: errores.extend(a.toString() for a in avisos))
ok = app.cargar(aplicacion.QML_DIR / "Main.qml")
raiz = app.motor.rootObjects()[0] if ok else None
titulo = raiz.property("title") if raiz else ""
QTimer.singleShot(600, app.app.quit); app.app.exec(); app.cerrar()
a = piezas["acciones"]
print(json.dumps({"ok": ok, "titulo": titulo, "errores": errores, "acciones": a.nombres(),
                  "menus": [m["titulo"] for m in a.menus], "barra": a.barra, "atajos": {n: a[n].atajo for n in a.nombres()},
                  "operaciones": {n: [a[n].operacion, a[n].requiereConfirmacion] for n in a.nombres()}}))
"""

COMPONENTE = """
import sys, json, os; sys.path.insert(0, sys.argv[1])
from git_app import aplicacion
from gui_comun.nucleo import Aplicacion
from gui_comun.qt import QTimer, QUrl
app = Aplicacion("git-studio", "Git Studio", version="prueba", nombre_ajustes="GitStudio")
aplicacion.construir(app); app.exponer("descripcionStudio", "prueba")
app.motor.addImportPath(str(aplicacion.QML_DIR))
errores = []
app.motor.warnings.connect(lambda avisos: errores.extend(a.toString() for a in avisos))
nombre, carpeta = sys.argv[2], sys.argv[3]
ruta = os.path.join(os.environ["XDG_CACHE_HOME"], "Prueba_" + nombre + ".qml")
os.makedirs(os.path.dirname(ruta), exist_ok=True)
props = sys.argv[4]
open(ruta, "w").write('import QtQuick\\nimport GuiComun\\nimport "file://%s/%s"\\nVentanaBase { id: ventana; acciones: studio.acciones; visible: false; %s { id: objeto; %s } }\\n' % (str(aplicacion.QML_DIR), carpeta, nombre, props))
ok = app.cargar(ruta)
QTimer.singleShot(400, app.app.quit); app.app.exec(); app.cerrar()
print(json.dumps({"ok": ok, "errores": errores}))
"""


@requiere_sistema
def test_backends_en_este_repo(tmp_path):
    r = correr_python(RUTAS, entorno_gui(tmp_path))
    assert r.returncode == 0, r.stderr
    s = json.loads(r.stdout.strip().splitlines()[-1])
    assert s.pop("gui_comun").endswith("gui-comun/gui_comun/__init__.py")
    for nombre, ruta in s.items():
        p = Path(ruta)
        assert p.parent == REPO and p.is_dir(), f"{nombre}: {ruta} no es una suite de primer nivel de {REPO}"


def test_ningun_backend_por_core_env():
    """Ni SCRIPTS_LINUX (retirada de core/env) ni subir carpetas con parents[n] para llegar a otro repo."""
    malos = []
    for f in STUDIO.rglob("*.py"):
        for n, linea in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if "SCRIPTS_LINUX" in linea or re.search(r"parents\[[3-9]\]", linea):
                malos.append(f"{f.relative_to(REPO)}:{n}: {linea.strip()}")
    assert not malos, "\n".join(malos)


@requiere_binding
def test_comparte_repos_config_con_la_suite_cli(tmp_path):
    guion = """
import sys; sys.path.insert(0, sys.argv[1])
from git_app.services.config_service import ConfigService
print(ConfigService().config_file)
"""
    r = correr_python(guion, entorno_gui(tmp_path))
    assert r.returncode == 0, r.stderr
    config = Path(r.stdout.strip().splitlines()[-1])
    assert config == REPO / "script_git_sync_respos" / "repos-config.yml"
    assert config.is_file()
    # sync.sh lee el mismo archivo por defecto (CONFIG_FILE junto a sí mismo)
    sync = (config.parent / "sync.sh").read_text(encoding="utf-8")
    assert 'CONFIG_FILE="${SCRIPT_DIR}/repos-config.yml"' in sync


@requiere_sistema
def test_abre_y_cierra_su_ventana(tmp_path):
    r = correr_python(ABRIR, entorno_gui(tmp_path))
    assert r.returncode == 0, f"código {r.returncode}\n{r.stderr[-3000:]}"
    datos = json.loads(r.stdout.strip().splitlines()[-1])
    assert datos["ok"], r.stderr[-3000:]
    assert "Git Studio" in datos["titulo"]
    graves = [e for e in datos["errores"] if "TypeError" in e or "ReferenceError" in e or "is not a type" in e or "Cannot assign" in e]
    assert not graves, "\n".join(graves)
    # las operaciones de la reingeniería (docs/reingenieria.md §3), cada una registrada una sola vez; sin los paneles
    # de VentanaStudio
    for n in ("repo.analizar", "repo.traer", "repo.obtener", "repo.enviar", "repo.sincronizar", "repo.confirmar",
              "repo.preparar_todo", "repo.quitar_todo", "archivo.anadir", "archivo.clonar", "archivo.dolphin", "archivo.terminal",
              "rama.nueva", "rama.etiqueta", "rama.cambiar", "rama.abortar", "repo.remotos", "repo.configurar", "repo.habilitar",
              "repo.quitar", "ver.cambios", "ver.historial", "ver.ramas", "ver.conflictos", "ver.panorama", "ver.informes",
              "ver.repositorios", "ver.salida", "herr.informe", "herr.estadisticas", "herr.sync_cli", "herr.directorio_base",
              "editar.filtrar", "editar.todo", "editar.invertir", "ventana.paleta", "app.ajustes", "app.acerca", "app.salir"):
        assert n in datos["acciones"], n
    assert not {"ventana.navegacion", "ventana.detalles", "ventana.inferior"} & set(datos["acciones"])
    assert datos["menus"] == ["&Archivo", "&Editar", "&Ver", "&Repositorio", "Ra&ma", "&Herramientas", "A&justes", "Ay&uda"]
    assert datos["barra"] == ["repo.analizar", "repo.traer", "repo.obtener", "repo.enviar", "repo.sincronizar"]
    # los atajos de Git (decisiones del director): F5 actualizar, Ctrl+Mayús+S sincronizar
    assert datos["atajos"]["repo.analizar"] == "F5" and datos["atajos"]["repo.sincronizar"] == "Ctrl+Shift+S"
    assert datos["atajos"]["repo.confirmar"] == "Ctrl+Return" and datos["atajos"]["ventana.pantalla_completa"] == "F11"
    # lo que publica o borra declara su estado; quitar del registro confirma con sus consecuencias
    assert datos["operaciones"]["repo.quitar"] == ["escritura", True] and datos["operaciones"]["rama.abortar"] == ["escritura", True]


@requiere_sistema
def test_main_smoke(tmp_path):
    r = subprocess.run([PYTHON_SISTEMA, str(STUDIO / "main.py"), "--smoke"], env=entorno_gui(tmp_path),
                       capture_output=True, text=True, timeout=120, cwd=tmp_path)
    assert r.returncode == 0, f"código {r.returncode}\n{r.stderr[-3000:]}"
    ruido = [l for l in r.stderr.splitlines() if "TypeError" in l or "ReferenceError" in l]
    assert not ruido, "\n".join(ruido)


COMPONENTES = sorted((p.parent.name, p.stem) for p in QML.glob("*/*.qml"))
# lo que cada componente necesita del espacio (2026-11-02: reciben el controlador y la ventana)
_ESP = "espacio: studio.espacio; ventana: ventana"
PROPIEDADES = {"VistaCambios": _ESP, "VistaHistorial": _ESP, "VistaRamasEtiquetas": _ESP, "VistaConflictos": _ESP,
               "VistaGuardados": _ESP, "DialogoGuardar": "espacio: studio.espacio", "DialogoAutoria": "espacio: studio.espacio",
               "DialogoNombre": _ESP, "CabeceraRepo": "espacio: studio.espacio; acciones: studio.acciones",
               "EditorCommit": "espacio: studio.espacio", "PanelRepositorios": "repos: studio.repositorios",
               "VistaPanorama": "repos: studio.repositorios; acciones: studio.acciones",
               "ListaArchivos": "modelo: studio.espacio.noPreparados"}


@requiere_sistema
@pytest.mark.parametrize("carpeta,nombre", COMPONENTES, ids=[f"{c}/{n}" for c, n in COMPONENTES])
def test_cada_componente_qml(carpeta, nombre, tmp_path):
    r = correr_python(COMPONENTE, entorno_gui(tmp_path), nombre, carpeta, PROPIEDADES.get(nombre, ""))
    assert r.returncode == 0, r.stderr[-3000:]
    datos = json.loads(r.stdout.strip().splitlines()[-1])
    assert datos["ok"], r.stderr[-3000:]
    graves = [e for e in datos["errores"] if "TypeError" in e or "ReferenceError" in e or "is not a type" in e or "Cannot assign" in e]
    assert not graves, "\n".join(graves)


def test_sin_colores_propios_en_qml():
    malos = []
    for qml in QML.rglob("*.qml"):
        for n, linea in enumerate(qml.read_text(encoding="utf-8").splitlines(), 1):
            sin_comentario = linea.split("//")[0]
            if re.search(r'"#[0-9a-fA-F]{3,8}"', sin_comentario) or re.search(r'\bfont\.(pointSize|pixelSize|family)\s*:\s*["\d]', sin_comentario):
                malos.append(f"{qml.relative_to(STUDIO)}:{n}: {linea.strip()}")
    assert not malos, "\n".join(malos)


def test_sin_marca_dentro_de_la_ventana():
    """Ningún nombre ni logotipo del studio dentro de la ventana (rediseno.md §7): el título lo pone KWin."""
    codigo = "\n".join(l.split("//")[0] for l in (QML / "Main.qml").read_text(encoding="utf-8").splitlines())
    assert "logotipo" not in codigo.lower() and "logo_svg" not in codigo and "marca.svg" not in codigo
    assert 'text: "Git Studio"' not in codigo and "Kirigami.Heading" not in codigo.split("centro:")[0]


def test_lanzador_y_suite_con_python_del_sistema():
    assert '"/usr/bin/python3"' in (STUDIO / "git_app" / "aplicacion.py").read_text(encoding="utf-8")
    assert "/usr/bin/python3" in (REPO / "install.sh").read_text(encoding="utf-8")
    assert "/usr/bin/python3" in (STUDIO / "suite.yml").read_text(encoding="utf-8")
    assert (STUDIO / "main.py").read_text(encoding="utf-8").startswith("#!/usr/bin/python3")


@requiere_sistema
def test_atajos_sin_repetir(tmp_path):
    """Cada atajo dispara una sola orden (un atajo repetido es ambiguo y Qt no ejecuta ninguna)."""
    guion = """
import sys, json; sys.path.insert(0, sys.argv[1])
from git_app import aplicacion
from gui_comun.nucleo import Aplicacion
app = Aplicacion("git-studio", "Git Studio", version="prueba", nombre_ajustes="GitStudio")
p = aplicacion.construir(app)
a = p["acciones"]
print(json.dumps({n: a[n].atajo for n in a.nombres() if a[n].atajo}))
app.cerrar()
"""
    r = correr_python(guion, entorno_gui(tmp_path))
    assert r.returncode == 0, r.stderr[-2000:]
    atajos = json.loads(r.stdout.strip().splitlines()[-1])
    repetidos = {s: [n for n, t in atajos.items() if t == s] for s in set(atajos.values()) if list(atajos.values()).count(s) > 1}
    assert not repetidos, repetidos
