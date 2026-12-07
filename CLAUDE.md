---
tipo: guia_ia
estado: activo
---
# CLAUDE.md — git-studio

Guía para el asistente. Rige la del raíz (`~/Documents/CLAUDE.md`); aquí solo lo propio. `AGENTS.md` es un enlace
a este archivo. Léase antes: `estado.md`, `README.md`, `docs/reingenieria.md` (la arquitectura del studio desde el
2026-11-02; `docs/historial/rediseno.md` es la anterior) y el README de lo que se toque (`studio/README.md` o el de la herramienta).

## Reglas que no se negocian

- **La GUI y su lógica viven juntas.** `studio/` es la GUI; `script_git_sync_respos/` y `script_git_download_respos/`
  son suites de terminal autónomas (patrón `main` + `config` + `lib`, `suite.yml`, README). La GUI las encuentra
  por la raíz de este repo (`studio/git_app/utils/paths.py`, `BACKENDS`): si una se mueve, se toca ahí y nada más.
- **Los servicios portan, no envuelven** (`docs/decisiones.md` §1): un cambio de comportamiento se hace en la
  herramienta y en su servicio de `studio/git_app/services/`, en el mismo commit.
- **`script_git_sync_respos/repos-config.yml` es uno solo**: lo leen `sync.sh`, `status.sh` y la GUI, que lo
  reescribe entero al guardar. No se copia ni se crea otro, y no se presenta como registro de repos del workspace.
- **Lo común de los studios es de `gui-comun`** (repo `~/Documents/gui-comun`, paquete `gui_comun` 3.x): la ventana
  base (`VentanaBase`), los diálogos de archivos de KDE, `escritorio` (Dolphin), los errores presentables, las
  acciones con su estado, las tareas, la consola, los modelos. Un arreglo ahí se hace en `gui-comun` y lo prueban los
  studios; aquí solo queda lo propio de un cliente de Git (`studio/git_app/qml/componentes/`).
- **Es un cliente de Git, no un explorador** (`docs/reingenieria.md`): el historial con su grafo y la diferencia lado a
  lado son lo principal; la tabla de todos es el Panorama, para los lotes, que siempre se previsualizan antes de
  ejecutarse. Lo que publica (push, sincronizar) se previsualiza con sus consecuencias; lo que no se puede deshacer
  (descartar, borrar rama o etiqueta, abortar una fusión) se confirma; descartar un archivo nuevo lo manda a la papelera.
- **Python no construye interfaz y QML no ejecuta procesos** (`gui-comun/docs/arquitectura-qml-kirigami.md` §4.2):
  los controladores (`studio/git_app/controladores/`) exponen modelos, propiedades y `@Slot`; el QML (`studio/git_app/qml/`) pinta
  y pide. Toda escritura pasa por `services/`; lo largo corre en `gui_comun.tareas` con progreso y cancelación.
  Cada operación existe una sola vez, en `studio/git_app/aplicacion.py` (`Acciones`), y aparece en menú, barra, menú
  contextual y paleta desde ahí. Cero colores propios en QML; ningún nombre ni logotipo dentro de la ventana.
- **Corre con el Python del sistema** (`/usr/bin/python3`: `main.py`, `install.sh`, el `.desktop`, `suite.yml`):
  su Qt es el que trae Kirigami. El PySide6 de Anaconda no sirve.
- Repo **público** (`achalmed/git-studio`) desde el 2026-12-06, por decisión del autor; antes privado y sin
  remoto. Licencia **MIT** (`LICENSE`, 2026-12-07), la misma de `gui-comun` y de la familia de los
  studios. Nada del despacho ni de un cliente entra aquí (regla 7 del `CLAUDE.md` raíz). Pendiente del
  autor: la guarda que usa `muyu` (`scripts/escanear.py`).

## Cómo se verifica un cambio

```bash
# desde ~/Documents/git-studio
tests/run.sh                                   # modelos y controladores sobre repos temporales; cada QML y --smoke con /usr/bin/python3
QT_QPA_PLATFORM=offscreen /usr/bin/python3 studio/main.py --smoke
/usr/bin/python3 studio/main.py                # en la sesión real (Wayland)
bash -n script_git_sync_respos/sync.sh script_git_download_respos/main.sh
# desde ~/Documents
python3 core/archivos.py validar git-studio
python3 core/suites.py validar
```

Con RAM limitada, la GUI se abre solo con `QT_QPA_PLATFORM=offscreen`; pytest nunca en `/tmp`. Las capturas, con
datos de muestra y `HOME` temporal: `/usr/bin/python3 studio/capturar.py docs/figuras/x.png --muestra --pestana historial`
(`--esquema <.colors>` elige también el tema de Kvantum a juego). Las pruebas de las suites de terminal
(`tests/test_simulacion.py`) buscan `core/` subiendo carpetas: fallan en un worktree fuera de `~/Documents`.
