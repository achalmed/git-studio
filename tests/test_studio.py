"""test_studio.py — Git Studio abre su ventana sin pantalla y encuentra sus backends en este mismo repo (sesión 9).

Vino de las pruebas del repo que reunía los studios (retirado el 2026-10-31) (la parte de Git Studio) el 2026-10-27:
- los backends cuelgan de la raíz de este repo y existen; ninguno se busca por SCRIPTS_LINUX (retirada de core/env);
- `gui_comun` (lo común de los studios) se importa del repo `gui-comun/` (o instalado);
- la ventana principal se abre y se cierra con `QT_QPA_PLATFORM=offscreen` y `studio/main.py --smoke` sale con 0.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

from conftest import REPO, STUDIO, correr_python, entorno_gui, requiere_pyside

RUTAS = """
import sys, json; sys.path.insert(0, sys.argv[1])
from git_app.utils import paths
import gui_comun
print(json.dumps({"gui_comun": gui_comun.__file__, **{n: str(getattr(paths, n)) for n in ['BACKEND_DOWNLOAD', 'BACKEND_SYNC']}}))
"""

ABRIR = """
import sys; sys.path.insert(0, sys.argv[1])
from PySide6.QtWidgets import QApplication
QApplication.setOrganizationName("EdisonAchalma"); QApplication.setApplicationName("GitStudio")
app = QApplication([])
from git_app.main_window import MainWindow
from git_app.services.settings_service import SettingsService
from git_app.utils.theming import apply_theme
s = SettingsService(); apply_theme(app, s.theme())
w = MainWindow(s); w.show(); app.processEvents()
print(w.ui.windowTitle()); w.ui.close(); app.processEvents()
"""


@requiere_pyside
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


@requiere_pyside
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


@requiere_pyside
def test_abre_y_cierra_su_ventana(tmp_path):
    r = correr_python(ABRIR, entorno_gui(tmp_path))
    assert r.returncode == 0, f"código {r.returncode}\n{r.stderr[-3000:]}"
    assert "Studio" in r.stdout


@requiere_pyside
def test_main_smoke(tmp_path):
    r = subprocess.run([sys.executable, str(STUDIO / "main.py"), "--smoke"], env=entorno_gui(tmp_path),
                       capture_output=True, text=True, timeout=90, cwd=tmp_path)
    assert r.returncode == 0, f"código {r.returncode}\n{r.stderr[-3000:]}"
