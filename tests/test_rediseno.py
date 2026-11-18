"""test_rediseno.py — el rediseño aprobado del 2026-11-18 (la forma de Fork) sobre repositorios temporales:

- las ramas wip y sus días (N 11.9: «wip/<fecha>-<tema>, de 7 días como mucho»): por la fecha del nombre o, sin ella,
  por su primer commit propio; la fila del panel con sus vencidas, el filtro «Wip vencidas» y el resumen;
- lo añadido y lo quitado de cada archivo de un commit (también un renombrado y un binario);
- ningún color propio en el QML del studio.
"""

from __future__ import annotations

import os
import re
import subprocess
import time
from pathlib import Path

from conftest import STUDIO

ENV_GIT = dict(GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_NAME="prueba", GIT_COMMITTER_NAME="prueba",
               GIT_AUTHOR_EMAIL="prueba@example.invalid", GIT_COMMITTER_EMAIL="prueba@example.invalid")
DIA = 86400


def git(ruta: Path, *args: str, fecha: float | None = None) -> str:
    env = dict(os.environ, **ENV_GIT)
    if fecha is not None:
        marca = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(fecha))
        env.update(GIT_AUTHOR_DATE=marca, GIT_COMMITTER_DATE=marca)
    r = subprocess.run(["git", "-C", str(ruta), *args], capture_output=True, text=True, env=env)
    assert r.returncode == 0, r.stderr
    return r.stdout


def _repo(tmp_path: Path) -> Path:
    ruta = tmp_path / "repo"
    ruta.mkdir()
    git(ruta, "init", "-q", "-b", "main")
    (ruta / "a.txt").write_text("uno\n", encoding="utf-8")
    git(ruta, "add", "-A")
    git(ruta, "commit", "-q", "-m", "inicio", fecha=time.time() - 30 * DIA)
    return ruta


def test_dias_de_wip_por_el_nombre_o_por_el_inicio():
    from git_app.services import git_service as g
    ahora = time.mktime((2026, 11, 18, 12, 0, 0, 0, 0, -1))
    assert g.dias_de_wip("wip/2026-11-10-tema", 0, ahora) == 8
    assert g.dias_de_wip("wip/2026-11-15-tema", 0, ahora) == 3
    assert g.dias_de_wip("wip/sin-fecha", ahora - 9 * DIA, ahora) == 9
    assert g.dias_de_wip("wip/2026-13-40-mala", ahora - 2 * DIA, ahora) == 2      # fecha imposible: cuenta el inicio
    assert g.dias_de_wip("wip/x", "no", ahora) == 0


def test_ramas_wip_vencidas_en_un_repo(tmp_path):
    from git_app.services import git_service as g
    ruta = _repo(tmp_path)
    vieja = time.strftime("%Y-%m-%d", time.localtime(time.time() - 12 * DIA))
    nueva = time.strftime("%Y-%m-%d", time.localtime(time.time() - 2 * DIA))
    git(ruta, "branch", f"wip/{vieja}-capitulo")
    git(ruta, "branch", f"wip/{nueva}-resumen")
    git(ruta, "branch", "otra-rama")                     # no es wip: no cuenta
    # sin fecha en el nombre: cuenta desde su primer commit que no está en main
    git(ruta, "switch", "-q", "-c", "wip/sin-fecha")
    (ruta / "b.txt").write_text("dos\n", encoding="utf-8")
    git(ruta, "add", "-A")
    git(ruta, "commit", "-q", "-m", "propio", fecha=time.time() - 10 * DIA)
    git(ruta, "switch", "-q", "main")
    ramas = {w["rama"]: w for w in g.wip_branches(str(ruta))}
    assert set(ramas) == {f"wip/{vieja}-capitulo", f"wip/{nueva}-resumen", "wip/sin-fecha"}
    assert ramas[f"wip/{vieja}-capitulo"]["vencida"] and ramas[f"wip/{vieja}-capitulo"]["dias"] >= 11
    assert not ramas[f"wip/{nueva}-resumen"]["vencida"]
    assert ramas["wip/sin-fecha"]["vencida"] and ramas["wip/sin-fecha"]["dias"] in (9, 10)


def test_fila_filtro_y_resumen_de_las_wip_vencidas():
    from git_app.modelos.repos import ModeloRepos, fila_de
    from git_app.services.status_service import STATUS_CLEAN, RepoStatus
    wip = [{"rama": "wip/2026-11-01-x", "dias": 17, "vencida": True}, {"rama": "wip/2026-11-17-y", "dias": 1, "vencida": False}]
    f = fila_de("a", "/a", "main", True, RepoStatus("a", "/a", "main", STATUS_CLEAN), wip=wip)
    assert [w["rama"] for w in f["wip_vencidas"]] == ["wip/2026-11-01-x"] and len(f["wip"]) == 2
    apagado = fila_de("b", "/b", "main", False, None, wip=wip)
    assert apagado["wip_vencidas"] == []                  # un repo desactivado no avisa
    m = ModeloRepos()
    m.poner([f, apagado, fila_de("c", "/c", "main", True, None)])
    assert m.contadores()["wip_vencidas"] == 1


def test_cifras_por_archivo_de_un_commit(tmp_path):
    from git_app.services import git_service as g
    ruta = _repo(tmp_path)
    (ruta / "a.txt").write_text("uno\ndos\ntres\n", encoding="utf-8")
    (ruta / "binario.bin").write_bytes(bytes(range(256)))
    git(ruta, "add", "-A")
    git(ruta, "commit", "-q", "-m", "crece")
    cifras = g.commit_numstat(str(ruta), "HEAD")
    assert cifras["a.txt"] == (2, 0) and cifras["binario.bin"] == (-1, -1)
    git(ruta, "mv", "a.txt", "renombrado con espacio.txt")
    git(ruta, "commit", "-q", "-m", "renombra")
    cifras = g.commit_numstat(str(ruta), "HEAD")
    assert cifras == {"renombrado con espacio.txt": (0, 0)}
    rutas = [a["ruta"] for a in g.commit_files(str(ruta), "HEAD")]
    assert rutas == ["renombrado con espacio.txt"]          # la misma clave que usa la lista de archivos


def test_qml_sin_colores_propios():
    patron = re.compile(r'"#[0-9a-fA-F]{3,8}"|Qt\.rgba?\(|Qt\.hsla?\(|Qt\.lighter|Qt\.darker')
    hallados = [f"{q.relative_to(STUDIO)}:{n}" for q in (STUDIO / "git_app" / "qml").rglob("*.qml")
                for n, linea in enumerate(q.read_text(encoding="utf-8").splitlines(), 1) if patron.search(linea)]
    assert hallados == []
