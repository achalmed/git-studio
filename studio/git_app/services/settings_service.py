"""
services/settings_service.py — Envoltorio tipado sobre QSettings.

Las preferencias propias de Git Studio; las comunes (tema, formato de exportación, rutas de reportes y
último directorio) viven en gui_comun.ajustes.AjustesBase.
Los valores por defecto de clonado provienen de config.sh del script
original (script_git_download_respos): profundidad 1, protocolo ssh.

El token de GitHub NO se persiste aquí: se lee de la variable de
entorno GITHUB_TOKEN o se introduce por sesión en la página Clonar
(QSettings guarda en texto plano y un token no debe quedar en disco).
"""

import os

from gui_comun.ajustes import AjustesBase
from git_app.utils.paths import DOCS_ROOT, REPORTS_DIR

DEFAULT_DEPTH = "1"        # solo el último commit, como config.sh
DEFAULT_PROTOCOL = "ssh"
DEFAULT_EXPORT_FORMAT = "md"
DEFAULT_ACTIVITY_DAYS = 7


class SettingsService(AjustesBase):
    DEFAULT_EXPORT_FORMAT = DEFAULT_EXPORT_FORMAT
    REPORTS_DIR = REPORTS_DIR

    # --------------------------------------------------------------- github
    def github_user(self) -> str:
        return str(self._s.value("github/user", "achalmed"))

    def set_github_user(self, user: str) -> None:
        self._s.setValue("github/user", user)

    @staticmethod
    def github_token_from_env() -> str:
        return os.environ.get("GITHUB_TOKEN", "")

    # -------------------------------------------------------------- clonado
    def clone_depth(self) -> str:
        return str(self._s.value("clone/depth", DEFAULT_DEPTH))

    def set_clone_depth(self, depth: str) -> None:
        self._s.setValue("clone/depth", depth)

    def clone_protocol(self) -> str:
        return str(self._s.value("clone/protocol", DEFAULT_PROTOCOL))

    def set_clone_protocol(self, protocol: str) -> None:
        self._s.setValue("clone/protocol", protocol)

    def clone_dest_dir(self) -> str:
        return str(self._s.value("clone/dest_dir",
                                 str(DOCS_ROOT)))

    def set_clone_dest_dir(self, path: str) -> None:
        self._s.setValue("clone/dest_dir", path)

    def clone_exclude(self) -> list[str]:
        return self._get_list("clone/exclude", [])

    def set_clone_exclude(self, repos: list[str]) -> None:
        self._set_list("clone/exclude", repos)

    # 2026-11-10: los repos sin registrar que el autor no quiere en el registro (el aviso del panel no los cuenta)
    def discover_ignored(self) -> list[str]:
        return self._get_list("descubrir/ignorados", [])

    def set_discover_ignored(self, nombres: list[str]) -> None:
        self._set_list("descubrir/ignorados", sorted(set(nombres)))

    # -------------------------------------------------------------- estado
    def activity_days(self) -> int:
        return int(self._s.value("status/activity_days",
                                 DEFAULT_ACTIVITY_DAYS))

    def set_activity_days(self, days: int) -> None:
        self._s.setValue("status/activity_days", days)

    def fetch_on_status(self) -> bool:
        """git fetch antes de calcular ahead/behind (corrección Bug 2).
        Desactivable para análisis rápidos sin red."""
        return self._s.value("status/fetch", "true") in ("true", True)

    def set_fetch_on_status(self, fetch: bool) -> None:
        self._s.setValue("status/fetch", "true" if fetch else "false")
