"""
git_app/utils/icons.py — Iconos SVG del studio: la lógica (y el repintado con el tema) vive en gui_comun.icons.
"""

from gui_comun.icons import cargador_iconos, svg_de
from git_app.utils.paths import ICONS_DIR

get_icon = cargador_iconos(ICONS_DIR)


def svg_icono(name: str) -> str:
    """El texto SVG de un icono (para la marca del studio, que se pinta sobre el acento)."""
    return svg_de(ICONS_DIR, name)
