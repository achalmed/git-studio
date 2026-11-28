"""git_app/services/editor_service.py — abrir un archivo del repositorio en el editor (Positron), en la ventana que ya
está abierta (2026-11-28, pedido del autor: «sin abrir varios Positron»).

Positron es una variante de VS Code y su orden `positron` habla con la instancia que ya corre: con `--reuse-window`
el archivo va a la ventana cuyo espacio de trabajo lo contiene o, si ninguna lo contiene, a la última activa; nunca a
una ventana nueva. Si Positron no está abierto, se abre una sola. `--goto archivo:línea` lo deja en la primera línea
cambiada. No escribe nada: solo lanza el proceso, desprendido de la ventana (si Git Studio se cierra, Positron sigue).
"""

from __future__ import annotations

import os
import shutil
import subprocess

NOMBRE = "Positron"
ORDENES = ("positron",)          # la orden de terminal de Positron (/usr/bin/positron)


def ejecutable() -> str:
    """La ruta de la orden del editor, o "" si no está instalado."""
    for orden in ORDENES:
        ruta = shutil.which(orden)
        if ruta:
            return ruta
    return ""


def disponible() -> bool:
    return bool(ejecutable())


def orden(ruta: str, linea: int = 0) -> list[str]:
    """La orden que abre `ruta` (absoluta) en la ventana de Positron ya abierta, en `linea` si se da (desde 1)."""
    exe = ejecutable() or ORDENES[0]
    if linea and linea > 0:
        return [exe, "--reuse-window", "--goto", f"{ruta}:{int(linea)}"]
    return [exe, "--reuse-window", ruta]


def abrir(ruta: str, linea: int = 0) -> tuple[bool, str]:
    """Abre `ruta` en Positron. Devuelve (hecho, motivo si no se pudo)."""
    if not disponible():
        return False, f"No se encontró {NOMBRE} (la orden «positron» no está en el PATH)."
    if not ruta or not os.path.isfile(ruta):
        return False, f"El archivo no existe en el árbol de trabajo: {ruta or '(ninguno)'}"
    try:
        subprocess.Popen(orden(ruta, linea), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True, cwd=os.path.dirname(ruta))
    except OSError as exc:
        return False, f"No se pudo lanzar {NOMBRE}: {exc}"
    return True, ""
