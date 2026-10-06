"""
git_app/utils/paths.py — Rutas canónicas de Git Studio.

Las propias (ui/, resources/, reports/) cuelgan de la carpeta del studio; las de los backends salen de
comun.rutas, es decir, de SCRIPTS_LINUX de core/env, nunca de una ruta relativa.
"""

from pathlib import Path

from comun import rutas

PROJECT_ROOT = Path(__file__).resolve().parents[2]       # gui-suites/git
APP_DIR = PROJECT_ROOT / "git_app"
UI_DIR = APP_DIR / "ui"
RESOURCES_DIR = PROJECT_ROOT / "resources"
ICONS_DIR = RESOURCES_DIR / "icons"
THEMES_DIR = RESOURCES_DIR / "themes"
REPORTS_DIR = PROJECT_ROOT / "reports"                    # ignorado por git
DOCS_ROOT = rutas.docs_root()

BACKEND_DOWNLOAD = rutas.backend("git", "download")
BACKEND_SYNC = rutas.backend("git", "sync")

# Archivo de configuración de repos COMPARTIDO con la suite CLI git_sync_respos
# (scripts_for_linux): la GUI y sync.sh/status.sh leen y escriben el mismo
# archivo, de modo que nunca se desincronizan.
REPOS_CONFIG_FILE = BACKEND_SYNC / "repos-config.yml"
