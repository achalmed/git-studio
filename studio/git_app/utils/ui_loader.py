"""
git_app/utils/ui_loader.py — Carga de los .ui del studio: la lógica vive en gui_comun.ui_loader.
"""

from gui_comun.ui_loader import cargador
from git_app.utils.paths import UI_DIR

load_ui = cargador(UI_DIR)
