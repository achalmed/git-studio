---
tipo: guia_ia
estado: activo
---
# CLAUDE.md — git-studio

Guía para el asistente. Rige la del raíz (`~/Documents/CLAUDE.md`); aquí solo lo propio. `AGENTS.md` es un enlace
a este archivo. Léase antes: `estado.md`, `README.md`, `docs/rediseno.md` (el diseño aprobado del studio) y el
README de lo que se toque (`studio/README.md` o el de la herramienta).

## Reglas que no se negocian

- **La GUI y su lógica viven juntas.** `studio/` es la GUI; `script_git_sync_respos/` y `script_git_download_respos/`
  son suites de terminal autónomas (patrón `main` + `config` + `lib`, `suite.yml`, README). La GUI las encuentra
  por la raíz de este repo (`studio/git_app/utils/paths.py`, `BACKENDS`): si una se mueve, se toca ahí y nada más.
- **Los servicios portan, no envuelven** (`docs/decisiones.md` §1): un cambio de comportamiento se hace en la
  herramienta y en su servicio de `studio/git_app/services/`, en el mismo commit.
- **`script_git_sync_respos/repos-config.yml` es uno solo**: lo leen `sync.sh`, `status.sh` y la GUI, que lo
  reescribe entero al guardar. No se copia ni se crea otro, y no se presenta como registro de repos del workspace.
- **Lo común de los studios es de `gui-comun`** (repo `~/Documents/gui-comun`, paquete `gui_comun` 2.x): la
  ventana de trabajo y sus paneles (módulo QML `GuiComun`), las acciones, las tareas, la consola, los modelos. Un
  arreglo ahí se hace en `gui-comun` y lo prueban los studios; aquí solo quedan `studio/git_app/utils/paths.py` y lo propio.
- **Python no construye interfaz y QML no ejecuta procesos** (`gui-comun/docs/arquitectura-qml-kirigami.md` §4.2):
  los controladores (`studio/git_app/controladores/`) exponen modelos, propiedades y `@Slot`; el QML (`studio/git_app/qml/`) pinta
  y pide. Toda escritura pasa por `services/`; lo largo corre en `gui_comun.tareas` con progreso y cancelación.
  Cada operación existe una sola vez, en `studio/git_app/aplicacion.py` (`Acciones`), y aparece en menú, barra, menú
  contextual y paleta desde ahí. Cero colores propios en QML; ningún nombre ni logotipo dentro de la ventana.
- **Corre con el Python del sistema** (`/usr/bin/python3`: `main.py`, `install.sh`, el `.desktop`, `suite.yml`):
  su Qt es el que trae Kirigami. El PySide6 de Anaconda no sirve.
- Repo **privado y sin remoto**: el autor decide si se publica; nunca se añade un remoto ni se empuja sin él.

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

Con RAM limitada, la GUI se abre solo con `QT_QPA_PLATFORM=offscreen`; pytest nunca en `/tmp`.
