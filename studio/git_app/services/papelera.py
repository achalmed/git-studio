"""services/papelera.py — mandar un archivo a la papelera del escritorio en vez de borrarlo (descartar un archivo nuevo
sin seguimiento: lo que git no puede recuperar, la papelera sí). `gio trash` (GLib, en Kubuntu) o `kioclient`."""

from __future__ import annotations

import shutil
import subprocess


def a_la_papelera(ruta: str) -> tuple[bool, str]:
    for orden in (["gio", "trash", "--", ruta], ["kioclient", "move", ruta, "trash:/"]):
        if shutil.which(orden[0]):
            try:
                r = subprocess.run(orden, capture_output=True, text=True, timeout=30)
            except (OSError, subprocess.TimeoutExpired) as exc:
                return False, str(exc)
            return r.returncode == 0, (r.stdout + r.stderr).strip()
    return False, "no hay «gio» ni «kioclient» para mandar el archivo a la papelera"
