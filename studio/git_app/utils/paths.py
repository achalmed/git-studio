"""
git_app/utils/paths.py — Rutas canónicas de Git Studio.

Las propias (qml/, recursos/, reports/) cuelgan de la carpeta del studio; las de los backends salen de
la raíz de este repo (git-studio): son sus suites de primer nivel, junto a studio/ (sesión 9, 2026-10-27).
La raíz del workspace (DOCS_ROOT) sale de core/env por gui_comun.rutas.
"""

import os
from pathlib import Path

from gui_comun import rutas

PROJECT_ROOT = Path(__file__).resolve().parents[2]       # git-studio/studio
REPO = PROJECT_ROOT.parent                                # git-studio
APP_DIR = PROJECT_ROOT / "git_app"
QML_DIR = APP_DIR / "qml"
RECURSOS_DIR = APP_DIR / "recursos"
REPORTS_DIR = PROJECT_ROOT / "reports"                    # ignorado por git
DOCS_ROOT = rutas.docs_root()

# Backends: suites de primer nivel de este repo. Si uno se mueve, se toca aquí y nada más.
BACKENDS = {
    "download": "script_git_download_respos",
    "sync": "script_git_sync_respos",
}

BACKEND_DOWNLOAD = REPO / BACKENDS["download"]
BACKEND_SYNC = REPO / BACKENDS["sync"]

# Archivo de configuración de repos COMPARTIDO con la suite CLI git_sync_respos
# (en este mismo repo): la GUI y sync.sh/status.sh leen y escriben el mismo
# archivo, de modo que nunca se desincronizan.
# `GIT_STUDIO_REPOS_CONFIG` lo cambia **solo para pruebas y capturas** (un registro de muestra en una carpeta temporal);
# no es un segundo registro del espacio de trabajo.
REPOS_CONFIG_FILE = Path(os.environ.get("GIT_STUDIO_REPOS_CONFIG") or BACKEND_SYNC / "repos-config.yml")
