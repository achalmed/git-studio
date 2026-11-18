#!/usr/bin/python3
"""studio/muestra.py — repositorios de muestra para las capturas y las pruebas de interfaz de Git Studio: inventados,
en una carpeta temporal, con un remoto local (`git init --bare`), ramas, una fusión, una etiqueta, commits por enviar y
por traer, cambios en varios trozos, un archivo preparado, uno nuevo con espacios, un repo con una fusión en conflicto y
dos ramas wip, una de más de 7 días (N 11.9).
Nada toca los repositorios ni la configuración del autor.

    /usr/bin/python3 studio/muestra.py <carpeta>      # crea <carpeta>/Documentos/… y <carpeta>/repos-config.yml
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

DIA = 86400


class Repo:
    def __init__(self, ruta: Path, reloj: list[float]):
        self.ruta, self.reloj = ruta, reloj

    def git(self, *args: str, entrada: str | None = None, ok: bool = True) -> str:
        fecha = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(self.reloj[0]))
        env = dict(os.environ, GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_DATE=fecha,
                   GIT_COMMITTER_DATE=fecha, GIT_AUTHOR_NAME=self.autor, GIT_COMMITTER_NAME=self.autor,
                   GIT_AUTHOR_EMAIL="autor@example.invalid", GIT_COMMITTER_EMAIL="autor@example.invalid")
        r = subprocess.run(["git", "-C", str(self.ruta), *args], input=entrada, capture_output=True, text=True, env=env)
        if ok and r.returncode != 0:
            raise RuntimeError(f"git {' '.join(args)}: {r.stderr}")
        return r.stdout

    autor = "Ana Quispe"

    def escribir(self, nombre: str, texto: str) -> None:
        archivo = self.ruta / nombre
        archivo.parent.mkdir(parents=True, exist_ok=True)
        archivo.write_text(texto, encoding="utf-8")

    def commit(self, mensaje: str, avance: float = 0.6, **archivos: str) -> None:
        for nombre, texto in archivos.items():
            self.escribir(nombre.replace("__", "/").replace("_DOT_", "."), texto)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", mensaje)
        self.reloj[0] += avance * DIA


def _capitulo(n: int, extra: str = "") -> str:
    lineas = [f"\\chapter{{Capítulo {n}}}", "", "\\section{Planteamiento}", "El consumo de los hogares responde al ingreso permanente.",
              "La hipótesis se contrasta con la encuesta de hogares.", "", "\\section{Datos}", "Se usan los módulos de gasto y de ingreso.",
              "Las series se deflactan con el índice de precios.", "", "\\section{Resultados}", "La propensión marginal a consumir es 0,62.",
              "El efecto es mayor en los hogares rurales.", "", "\\section{Discusión}", "Los resultados coinciden con la literatura reciente.",
              "Quedan abiertas las preguntas sobre el ahorro precautorio."]
    return "\n".join(lineas) + "\n" + extra


def crear(base: Path) -> Path:
    docs = base / "Documentos"
    remotos = base / "remotos"
    docs.mkdir(parents=True, exist_ok=True)
    remotos.mkdir(parents=True, exist_ok=True)
    reloj = [time.time() - 40 * DIA]

    def nuevo(nombre: str, con_remoto: bool = True) -> Repo:
        ruta = docs / nombre
        ruta.mkdir(parents=True, exist_ok=True)
        r = Repo(ruta, reloj)
        r.git("init", "-q", "-b", "main")
        if con_remoto:
            remoto = remotos / (nombre.replace("/", "-") + ".git")
            subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remoto)], check=True)
            r.git("remote", "add", "origin", str(remoto))
        return r

    # 1 · la tesis: historia con ramas, fusión, etiqueta; commits por enviar; cambios en varios trozos, uno preparado y uno nuevo
    t = nuevo("tesis-economia")
    t.commit("Estructura inicial de la tesis", main_DOT_tex="\\documentclass{book}\n\\begin{document}\n\\input{capitulo1}\n\\end{document}\n")
    t.commit("Capítulo 1: planteamiento del problema", capitulo1_DOT_tex=_capitulo(1))
    t.commit("Bibliografía base con 14 referencias", referencias_DOT_bib="@book{friedman1957,\n  title = {A Theory of the Consumption Function},\n  year = {1957}\n}\n")
    t.git("push", "-q", "-u", "origin", "main")
    t.git("switch", "-q", "-c", "capitulo-2")
    t.commit("Capítulo 2: marco teórico", capitulo2_DOT_tex=_capitulo(2))
    t.commit("Capítulo 2: hipótesis del ingreso permanente", capitulo2_DOT_tex=_capitulo(2, "\\section{Hipótesis}\nEl consumo se suaviza.\n"))
    t.git("switch", "-q", "main")
    t.commit("Corrige la portada", main_DOT_tex="\\documentclass{book}\n\\title{Consumo y bienestar}\n\\begin{document}\n\\input{capitulo1}\n\\end{document}\n")
    t.git("merge", "-q", "--no-ff", "-m", "Fusiona el capítulo 2", "capitulo-2")
    t.reloj[0] += DIA
    t.git("tag", "-a", "v1.0", "-m", "Primera versión para el asesor")
    t.git("push", "-q", "origin", "main", "--tags")
    t.git("switch", "-q", "-c", "revision-jurado")
    t.commit("Responde a las observaciones del jurado (1)", capitulo1_DOT_tex=_capitulo(1, "Nota: se amplía la muestra.\n"))
    t.commit("Responde a las observaciones del jurado (2)", referencias_DOT_bib="@book{friedman1957,\n  title = {A Theory of the Consumption Function},\n  year = {1957}\n}\n@article{hall1978,\n  year = {1978}\n}\n")
    t.git("switch", "-q", "main")
    # 2026-11-18: una rama wip vencida (N 11.9: «wip/<fecha>-<tema>, de 7 días como mucho») y una al día
    vieja = time.strftime("%Y-%m-%d", time.localtime(time.time() - 12 * DIA))
    t.git("switch", "-q", "-c", f"wip/{vieja}-capitulo-4")
    t.commit("Borrador del capítulo 4", capitulo4_DOT_tex=_capitulo(4))
    t.git("switch", "-q", "main")
    t.git("branch", f"wip/{time.strftime('%Y-%m-%d', time.localtime(time.time() - 2 * DIA))}-resumen")
    t.commit("Capítulo 3: datos y métodos", capitulo3_DOT_tex=_capitulo(3))
    t.commit("Capítulo 3: tablas de resultados", capitulo3_DOT_tex=_capitulo(3, "\\begin{table}\\end{table}\n"))
    texto = _capitulo(1).replace("0,62", "0,64").replace("La hipótesis se contrasta", "La hipótesis se contrasta de nuevo")
    t.escribir("capitulo1.tex", texto.replace("Quedan abiertas las preguntas sobre el ahorro precautorio.",
                                              "Quedan abiertas las preguntas sobre el ahorro precautorio y el crédito informal."))
    t.escribir("referencias.bib", "@book{friedman1957,\n  title = {A Theory of the Consumption Function},\n  year = {1957}\n}\n@book{deaton1992,\n  title = {Understanding Consumption},\n  year = {1992}\n}\n")
    t.git("add", "referencias.bib")
    t.escribir("notas de campo.md", "# Notas de campo\n\n- Entrevistas en Huamanga.\n- Revisar el módulo 34.\n")

    # 2 · el curso: limpio, con un commit por traer (el remoto avanzó desde otra copia)
    c = nuevo("docencia/curso-macroeconomia")
    c.commit("Silabo del curso", silabo_DOT_md="# Macroeconomía I\n")
    c.commit("Sesión 1: cuentas nacionales", sesion01_DOT_md="# Cuentas nacionales\n")
    c.git("push", "-q", "-u", "origin", "main")
    otra = Repo(base / "copia", reloj)
    subprocess.run(["git", "clone", "-q", str(remotos / "docencia-curso-macroeconomia.git"), str(otra.ruta)], check=True)
    otra.commit("Sesión 2: el modelo IS-LM", sesion02_DOT_md="# IS-LM\n")
    otra.git("push", "-q", "origin", "main")
    c.git("fetch", "-q", "origin")

    # 3 · el simulador: una fusión en conflicto
    s = nuevo("simuladores/modelo-islm")
    s.commit("Modelo IS-LM base", modelo_DOT_py="ALFA = 0.5\nBETA = 1.2\n\ndef equilibrio(g, m):\n    return g * ALFA + m * BETA\n")
    s.git("push", "-q", "-u", "origin", "main")
    s.git("switch", "-q", "-c", "parametros-bcrp")
    s.commit("Calibra con datos del BCRP", modelo_DOT_py="ALFA = 0.62\nBETA = 1.1\n\ndef equilibrio(g, m):\n    return g * ALFA + m * BETA\n")
    s.git("switch", "-q", "main")
    s.commit("Parámetros del libro de texto", modelo_DOT_py="ALFA = 0.55\nBETA = 1.3\n\ndef equilibrio(g, m):\n    return g * ALFA + m * BETA\n")
    s.git("merge", "parametros-bcrp", ok=False)

    # 4 · los blogs: uno sincronizado, otro con cambios
    for nombre, cambios in (("web/blog-aequilibria", False), ("web/blog-numerus", True)):
        b = nuevo(nombre)
        b.commit("Primera entrada", index_DOT_qmd="---\ntitle: Inicio\n---\n")
        b.git("push", "-q", "-u", "origin", "main")
        if cambios:
            b.escribir("index.qmd", "---\ntitle: Inicio\n---\n\nUna entrada nueva sobre la inflación.\n")

    # 5 · desactivado
    d = nuevo("datos-encuestas", con_remoto=False)
    d.commit("Inventario de módulos", inventario_DOT_csv="modulo,anio\n34,2024\n")

    # 6 · 2026-11-10: en el disco y no en el registro (los halla «Buscar repositorios sin registrar…»): dos sanos, uno sin commits
    for nombre in ("apuntes-econometria", "web/blog-methodica"):
        nuevo(nombre, con_remoto=False).commit("Primera versión", README_DOT_md=f"# {nombre}\n")
    nuevo("borrador-vacio", con_remoto=False)

    nombres = ["tesis-economia", "docencia/curso-macroeconomia", "simuladores/modelo-islm", "web/blog-aequilibria",
               "web/blog-numerus", "datos-encuestas"]
    lineas = [f"base_directory: {docs}", "repositories:"]
    for n in nombres:
        lineas += [f"  - name: {n}", "    branch: main", f"    enabled: {'false' if n == 'datos-encuestas' else 'true'}"]
        if n in ("tesis-economia", "datos-encuestas"):          # 2026-11-10: un grupo del registro (los demás, por carpeta)
            lineas.append("    group: Investigación")
    lineas.append('default_commit_message: "chore: sincronización"')
    config = base / "repos-config.yml"
    config.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    return config


if __name__ == "__main__":
    print(crear(Path(sys.argv[1]).resolve()))
