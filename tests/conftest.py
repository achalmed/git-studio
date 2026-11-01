"""conftest.py — utilidades de las pruebas de git-studio (sesión 9, 2026-10-27; venía del repo que reunía los studios, retirado).

Cada prueba que abre la GUI corre en un proceso aparte con `QT_QPA_PLATFORM=offscreen` y un `XDG_CONFIG_HOME`
temporal: QSettings no toca la configuración del autor. Nada escribe en el workspace.

    tests/run.sh            # = python3 -m pytest tests --basetemp ~/.cache/pytest/git-studio -p no:cacheprovider
"""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
STUDIO = REPO / "studio"

HAY_PYSIDE = importlib.util.find_spec("PySide6") is not None
requiere_pyside = pytest.mark.skipif(not HAY_PYSIDE, reason="sin PySide6")

# Variables de core/env que el entorno del autor podría traer exportadas y que apuntarían a lo real.
_VARIABLES_CORE = ("DOCS_ROOT", "INDEX_DIR", "CORE_DIR", "META_DIR", "RESPALDOS_DIR", "GIT_DIR", "GIT_WORK_TREE")


def entorno_gui(tmp_path: Path, **extra: str) -> dict:
    """Entorno de un proceso hijo con GUI: sin pantalla, QSettings y cachés en temporal."""
    env = {k: v for k, v in os.environ.items() if k not in _VARIABLES_CORE}
    env.update({
        "QT_QPA_PLATFORM": "offscreen",
        "XDG_CONFIG_HOME": str(tmp_path / "config"),
        "XDG_CACHE_HOME": str(tmp_path / "cache"),
        "XDG_STATE_HOME": str(tmp_path / "state"),
        "PYTHONDONTWRITEBYTECODE": "1",
        "LC_ALL": "C.UTF-8",
    })
    env.update(extra)
    return env


def correr_python(guion: str, env: dict, *args: str, plazo: int = 90) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-c", guion, str(STUDIO), *args], env=env, capture_output=True,
                          text=True, timeout=plazo)
