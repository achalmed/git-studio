#!/usr/bin/python3
"""studio/capturar.py — una captura de Git Studio con datos reales para la documentación, sin tocar el escritorio ni
las preferencias del autor: configuración y caché en una carpeta temporal (sin fetch), el esquema de color que se pida.

    /usr/bin/python3 studio/capturar.py docs/figuras/git-studio-oscuro.png
    /usr/bin/python3 studio/capturar.py docs/figuras/git-studio-claro.png --esquema ~/Documents/lliphi/generado/esquema/LliphiClaro.colors
    /usr/bin/python3 studio/capturar.py salida.png --repo raphi --paleta "sinc"
"""

import argparse
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))


def main() -> int:
    parser = argparse.ArgumentParser(description="Captura de Git Studio con datos reales")
    parser.add_argument("salida")
    parser.add_argument("--esquema", help="archivo .colors de KDE (relanza con XDG_CONFIG_HOME temporal)")
    parser.add_argument("--repo", default="", help="repositorio que queda seleccionado (por omisión, el primero con cambios)")
    parser.add_argument("--paleta", default=None, help="abre la paleta de órdenes con este texto")
    parser.add_argument("--ancho", type=int, default=1360)
    parser.add_argument("--alto", type=int, default=860)
    parser.add_argument("--muestra", action="store_true", help="repositorios de muestra en una carpeta temporal (HOME temporal: ninguna ruta de la máquina)")
    parser.add_argument("--pestana", default="cambios", choices=("cambios", "historial", "ramas", "conflictos", "guardados", "panorama"))
    parser.add_argument("--archivo", default="", help="el archivo cuya diferencia se muestra en Cambios")
    parser.add_argument("--commit", default="", help="el commit (por su mensaje) que queda elegido en Historial")
    parser.add_argument("--descubrir", action="store_true", help="abre «Repositorios sin registrar» (2026-11-10)")
    parser.add_argument("--lote", default="", choices=("", "obtener", "enviar", "sincronizar"), help="abre la previsualización de ese lote")
    args = parser.parse_args()

    if "GIT_STUDIO_CAPTURA" not in os.environ:          # primera pasada: entorno temporal (y esquema) y relanzar
        from git_app import aplicacion  # noqa: F401  (localiza gui_comun)
        from gui_comun.galeria.esquema import entorno_con_esquema
        carpeta = Path(tempfile.mkdtemp(prefix="git-studio-captura-"))
        import shutil
        (carpeta / "config").mkdir(parents=True, exist_ok=True)
        config_usuario = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
        for nombre in ("kdeglobals", "kcminputrc", "Kvantum"):      # el aspecto del usuario, copiado; sus preferencias no
            origen = config_usuario / nombre
            if origen.is_dir():
                shutil.copytree(origen, carpeta / "config" / nombre, dirs_exist_ok=True)
            elif origen.is_file():
                shutil.copy2(origen, carpeta / "config" / nombre)
        if args.esquema:
            # con QApplication (gui-comun 3.0) los controles los pinta el QStyle (Kvantum) con la paleta de su tema: el tema
            # de Kvantum ha de ir a juego con el esquema forzado (LliphiOscuro.colors → LliphiOscuro), o salen claros
            env = entorno_con_esquema(Path(args.esquema).expanduser(), carpeta / "config")    # copia Kvantum: después
            tema = Path(args.esquema).stem
            kv = carpeta / "config" / "Kvantum"
            if (kv / tema).is_dir():
                (kv / "kvantum.kvconfig").write_text(f"[General]\ntheme={tema}\n", encoding="utf-8")
        else:
            env = dict(os.environ, XDG_CONFIG_HOME=str(carpeta / "config"))
        env["XDG_CACHE_HOME"] = str(carpeta / "cache")
        env["GIT_STUDIO_CAPTURA"] = "1"
        # sin pantalla (QT_QPA_PLATFORM=offscreen), sin el tema de plataforma de KDE no se leen la fuente ni el tema de
        # iconos del kdeglobals temporal (2026-11-19; entorno_con_esquema ya lo pone con --esquema)
        env.setdefault("QT_QPA_PLATFORMTHEME", "kde")
        if args.muestra:                                 # reingeniería 2026-11-02: datos inventados, HOME temporal
            import muestra
            env["GIT_STUDIO_REPOS_CONFIG"] = str(muestra.crear(carpeta / "casa"))
            env["XDG_DATA_HOME"] = env.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")   # las fuentes del usuario
            env["HOME"] = str(carpeta / "casa")
        orden = [sys.executable, str(AQUI / "capturar.py")] + [a for a in sys.argv[1:] if not a.startswith("--esquema") and a != args.esquema]
        codigo = subprocess.run(orden, env=env).returncode
        shutil.rmtree(carpeta, ignore_errors=True)        # el temporal está en /tmp, que es RAM
        return codigo

    from git_app import aplicacion
    from gui_comun.nucleo import Aplicacion
    from gui_comun.qt import QTimer

    app = Aplicacion(aplicacion.APP_ID, aplicacion.NOMBRE, version=aplicacion.APP_VERSION, nombre_ajustes=aplicacion.APP_NAME)
    piezas = aplicacion.construir(app)
    app.exponer("descripcionStudio", aplicacion.DESCRIPCION)
    piezas["settings"].set_fetch_on_status(False)
    if not app.cargar(aplicacion.QML_DIR / "Main.qml"):
        return 1
    raiz = app.motor.rootObjects()[0]
    raiz.setProperty("width", args.ancho)
    raiz.setProperty("height", args.alto)
    repos, tareas = piezas["repositorios"], piezas["tareas"]
    repos.analizar()
    if args.descubrir:
        repos.descubrir()

    def listo():
        if tareas.activa:
            QTimer.singleShot(100, listo)
            return
        nombre = args.repo or next((f["nombre"] for f in repos.modelo.todas() if f["clave"] in ("cambios", "conflicto")), "")
        if nombre:
            repos._ir_a(nombre)
        espacio, interfaz = piezas["espacio"], piezas["interfaz"]
        if args.pestana == "panorama":
            interfaz.pedir.emit("panorama", {})
        else:
            interfaz.pedir.emit("pestana_" + args.pestana, {})

        intentos = [0]

        def segundo_paso():
            intentos[0] += 1                 # un nombre que no está (p. ej. sin su grupo) ya no espera para siempre
            if intentos[0] < 150 and (tareas.activa or (nombre and not espacio.historial.filas)):
                QTimer.singleShot(100, segundo_paso)
                return
            if args.archivo:
                preparado = any(a["ruta"] == args.archivo for a in espacio.preparados.todas())
                espacio.verArchivo(args.archivo, preparado)
            if args.commit:
                c = next((c for c in espacio.historial.todas() if args.commit in c["resumen"]), None)
                if c:
                    interfaz.pedir.emit("commit", {"hash": c["hash"]})
            if args.lote:
                interfaz.pedir.emit(args.lote, {})
            if args.descubrir:
                interfaz.pedir.emit("descubrir", {})
            if args.paleta is not None:
                QTimer.singleShot(600, lambda: interfaz.pedir.emit("paleta", {"texto": args.paleta}))
            app.capturar(args.salida, espera_ms=1800)

        QTimer.singleShot(300, segundo_paso)

    QTimer.singleShot(300, listo)
    codigo = app.app.exec()
    app.cerrar()
    print("CAPTURA", args.salida)
    return codigo


if __name__ == "__main__":
    sys.exit(main())
