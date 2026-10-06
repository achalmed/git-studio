"""
git_app/utils/theming.py — Temas QSS del studio: la lógica vive en comun.theming; aquí solo la carpeta de temas.
"""

from PySide6.QtWidgets import QApplication

from comun.theming import aplicar_tema
from git_app.utils.paths import THEMES_DIR


def apply_theme(app: QApplication, theme: str) -> None:
    aplicar_tema(app, theme, THEMES_DIR)
