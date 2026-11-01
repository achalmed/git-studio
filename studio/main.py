#!/usr/bin/env python3
"""
main.py — Punto de entrada de Git Studio.

Orquestación mínima: crea la QApplication, aplica el tema guardado en
QSettings y muestra la ventana principal. Toda la lógica vive en git_app/ y en gui_comun (el repo gui-comun).

Uso:
    python3 main.py            # ejecución normal
    python3 main.py --smoke    # construye la UI y sale (prueba de humo)
"""

import sys
from pathlib import Path

_AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(_AQUI))          # el paquete del studio y su resources_rc.py

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from git_app.main_window import MainWindow
from git_app.services.settings_service import SettingsService
from git_app.utils.theming import apply_theme
from gui_comun.diseno import preparar_plataforma   # importable tras el paquete, que encuentra gui_comun

ORG_NAME = "EdisonAchalma"
APP_NAME = "GitStudio"


APP_ID = "git-studio"


def datos_lanzador() -> dict:
    """El acceso directo en el menú de aplicaciones (gui_comun.lanzador)."""
    from git_app.utils.icons import svg_icono
    from git_app.utils.theming import ACENTO
    return dict(app_id=APP_ID, nombre="Git Studio", comentario="Clonar, sincronizar y vigilar tus repositorios Git",
                orden=[sys.executable, str(_AQUI / "main.py")], logo_svg=svg_icono("repos"), acento=ACENTO,
                categorias="Development;RevisionControl;", palabras="git;github;repositorios;sincronizar;clonar;")


def main() -> int:
    from gui_comun import lanzador
    atendido = lanzador.desde_main(sys.argv[1:], **datos_lanzador())   # --instalar-lanzador / --quitar-lanzador
    if atendido is not None:
        return atendido
    smoke = "--smoke" in sys.argv

    preparar_plataforma()                 # sin el plugin de Wayland, XWayland sin aviso
    QApplication.setOrganizationName(ORG_NAME)
    QApplication.setApplicationName(APP_NAME)
    QApplication.setDesktopFileName(APP_ID)    # la ventana se agrupa con su acceso directo (Wayland)
    app = QApplication(sys.argv)

    settings = SettingsService()
    apply_theme(app, settings.theme())

    window = MainWindow(settings)
    window.show()

    if smoke:
        QTimer.singleShot(0, app.quit)

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
