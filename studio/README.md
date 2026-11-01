---
tipo: readme
estado: activo
---
# studio/ — Git Studio, aplicación de escritorio para ver el estado, sincronizar y clonar los repos de su registro
<!-- suite:inicio -->
**Suite `git_studio`** · objetivo *sistema* · estado *activo* · python · interfaz gui

Aplicación de escritorio (PySide6) para administrar los repositorios del workspace: estado, sincronización, clonado y reportes (repos-config.yml).

- Escribe en: git · simula por defecto: no
- Depende de: PySide6, git

Comandos:

```bash
main.py
main.py --smoke
```

<sub>Bloque generado desde `suite.yml` por `core/suites.py generar` (2026-10-04); no se edita a mano.</sub>
<!-- suite:fin -->

## Qué es

Aplicación PySide6 con cinco páginas (Dashboard, Repositorios, Sincronizar, Clonar y Reportes), una consola
acoplada y un diálogo de preferencias. Trabaja sobre los repos que lista
`../script_git_sync_respos/repos-config.yml`, el inventario propio de Git Studio (ver Límite honesto), y
porta a Python la lógica de sus dos backends de terminal, que siguen funcionando por su cuenta:
`../script_git_sync_respos/` (sincronizar y estado) y
`../script_git_download_respos/` (clonar desde GitHub).

Qué escribe y dónde:

- **En los repos**: Sincronizar hace `git pull`, `git add -A`, `git commit` y `git push` de verdad; Clonar crea
  una carpeta por repo en el destino elegido y, con «snapshot», le borra `.git`.
- **En `../script_git_sync_respos/repos-config.yml`**: lo reescribe entero al añadir, quitar o habilitar un
  repo, al cambiar la carpeta base y al registrar los repos recién clonados.
- **Reportes** Markdown o CSV, por defecto en la carpeta `reports` de esta herramienta (se crea al generar el
  primero; git la ignora; se cambia en Preferencias).
- **Preferencias e historial** de operaciones y reportes en QSettings del usuario (aplicación `GitStudio`).
  El token de GitHub no se guarda: se lee de `GITHUB_TOKEN` o del campo de la página Clonar, por sesión.

No simula por defecto. Las vistas previas son la casilla «solo verificar» de Sincronizar (equivale a
`../script_git_sync_respos/sync.sh --check`), la tabla de Repositorios y la casilla «dry-run» de
Clonar. No gestiona ramas, etiquetas ni remotos: si la rama activa no es la del registro, sincroniza la
activa y lo avisa, sin `checkout`.

## Uso

```bash
python3 studio/main.py         # desde git-studio/: abre la aplicación
python3 studio/main.py --smoke # construye la interfaz y sale (prueba de humo)
```

La ventana sigue el diseño común de los studios (`core/py-common/gui_comun`, decisiones §2.11 de `core`): barra lateral
con la marca, plegable a solo iconos; tema claro, oscuro o el del sistema; la consola, oculta hasta que se pide, y un
aviso en la esquina cuando una tarea termina o falla.

| atajo | qué hace |
|---|---|
| Ctrl+K | paleta de comandos: escribir el nombre de una página o una acción y pulsar Intro |
| Ctrl+1 … Ctrl+9 | ir a la página de ese número de la barra lateral |
| Ctrl+J | mostrar u ocultar la consola (también el botón «Consola» de la barra de estado) |
| Ctrl+B | plegar o desplegar la barra lateral |
| Ctrl+Mayús+L | pasar de tema claro a oscuro y al revés |
| Ctrl+, | preferencias |

| opción | qué hace |
|---|---|
| `--smoke` | construye la ventana y sale en cuanto arranca el bucle de eventos |

Requisitos: Python ≥ 3.10, PySide6 y `git`. Los backends no necesitan PySide6.

| página | qué hace | controller | service |
|---|---|---|---|
| Dashboard | resumen del último análisis de estado, repos que necesitan atención, operaciones recientes | `git_app/controllers/dashboard_controller.py` | `core/py-common/gui_comun/history_service.py` |
| Repositorios | tabla de estado (con `git fetch` opcional); alta, baja y habilitación de repos; carpeta base; abrir la carpeta; pasar la selección a Sincronizar | `git_app/controllers/repos_controller.py` | `git_app/services/status_service.py`, `git_app/services/config_service.py` |
| Sincronizar | pull → add → commit → push sobre los repos marcados; «solo verificar» y «sin pull»; un botón ejecuta sync.sh con las mismas opciones y muestra su salida en la consola | `git_app/controllers/sync_controller.py` | `git_app/services/sync_service.py` |
| Clonar | lista los repos de un usuario de GitHub y clona los marcados con profundidad, protocolo, rama, exclusiones, forks, snapshot sin `.git` y dry-run; registra los clonados | `git_app/controllers/clone_controller.py` | `git_app/services/github_service.py`, `git_app/services/clone_service.py` |
| Reportes | genera el reporte de estado en Markdown o CSV, lista los generados, los abre o los borra | `git_app/controllers/reports_controller.py` | `git_app/services/report_service.py` |

Preferencias (menú): usuario de GitHub, protocolo y profundidad por defecto, días de actividad, formato y
carpeta de reportes, `fetch` antes del estado, tema y tamaño de iconos.

## Estructura

| archivo | qué hace |
|---|---|
| `main.py` | crea la `QApplication`, aplica el tema guardado y abre la ventana |
| `git_app/main_window.py` | barra lateral, pila de páginas, consola acoplada, menús y registro de workers activos |
| `git_app/context.py` | `AppContext`: servicios compartidos, navegación y último análisis de estado |
| `git_app/controllers/base.py` | clase base de los controladores de página |
| `git_app/controllers/` (resto) | un controlador por página (tabla de Uso) |
| `git_app/dialogs/preferences_dialog.py` | diálogo de preferencias sobre `git_app/ui/dialog_preferences.ui` |
| `git_app/models/repo_status_model.py` | modelo de tabla del estado de los repos, con el color por estado |
| `git_app/services/git_service.py` | única implementación de comandos git de la aplicación |
| `git_app/services/config_service.py` | lee y reescribe repos-config.yml con el formato que entiende el parser Bash |
| `git_app/services/status_service.py` | estado por repo (cambios, ahead/behind con `fetch` previo) y actividad reciente |
| `git_app/services/sync_service.py` | motor de sincronización, port de `../script_git_sync_respos/lib/sync_engine.sh` |
| `git_app/services/clone_service.py` | clonado, exclusiones, forks, snapshot y dry-run, port de `../script_git_download_respos/lib/cloner.sh` |
| `git_app/services/github_service.py` | lista paginada de repos por la API de GitHub, con `urllib` |
| `git_app/services/report_service.py` | escribe el reporte en Markdown o CSV |
| `git_app/services/settings_service.py` | preferencias en QSettings, sobre `core/py-common/gui_comun/ajustes.py` |
| `core/py-common/gui_comun/history_service.py` | historial de operaciones y reportes en QSettings |
| `core/py-common/gui_comun/workers/function_worker.py` | hilo para funciones Python, con progreso y cancelación |
| `core/py-common/gui_comun/workers/process_worker.py` | hilo para procesos externos (sync.sh), con su salida en la consola |
| `core/py-common/gui_comun/widgets/console_dock.py` | consola, registro y barra de progreso con cancelar |
| `git_app/utils/paths.py` | rutas del studio y de sus backends, incluida la de repos-config.yml (los backends, por la raíz de este repo; `DOCS_ROOT`, por `gui_comun.rutas`) |
| `git_app/utils/ui_loader.py` | carga de las vistas de `git_app/ui/` en tiempo de ejecución (fachada de `core/py-common/gui_comun/ui_loader.py`) |
| `git_app/utils/theming.py` | tema oscuro, claro o del sistema con el acento naranja (fachada de `core/py-common/gui_comun/diseno.py`) |
| `git_app/utils/icons.py` | iconos SVG de `resources/icons/` (o los compilados con pyside6-rcc, si se generan; fachada de `core/py-common/gui_comun/icons.py`) |
| `core/py-common/gui_comun/format.py` | formato de fechas, tamaños y duraciones |
| `git_app/ui/` | vistas de Qt Designer: ventana, cuatro páginas y preferencias |
| `resources/icons/` | iconos SVG (se repintan con el tema) |
| `../script_git_sync_respos/` | suite de terminal sync.sh y status.sh, dueña de repos-config.yml (en este repo; la localiza `git_app/utils/paths.py`) |
| `../script_git_download_respos/` | suite de terminal de clonado desde GitHub (en este repo) |
| `suite.yml` | manifiesto de la suite (genera el bloque de arriba) |

## Límite honesto

- **El registro (repos-config.yml) es el inventario propio de Git Studio, no el del workspace.** Lo leen
  sync.sh, status.sh y la GUI; está escrito a mano, es paralelo al manifiesto del workspace
  (`meta/workspace.yml`, fuera de este repo) y no coincide con él. Si debe generarse desde allí está por
  decidir: ver `../estado.md` §Por hacer.
- **La GUI reescribe el registro entero** cada vez que lo guarda: pierde los comentarios y deja un cambio en
  este repo (ver `../estado.md` §Por hacer).
- **El parser del registro es estricto**: `- name:` con dos espacios delante, `branch:` y `enabled:` con
  cuatro, sin comillas ni anidación, y **sin comentarios en la misma línea de una entrada**: el comentario pasa
  a formar parte del nombre y ese repo no se encuentra. Hoy le ocurre a la entrada de «docencia/docencia» (ver
  `../estado.md` §Por hacer).
- **La GUI y sync.sh no detectan los cambios igual**: `git_app/services/git_service.py` usa
  `git status --porcelain` y ve los archivos nuevos sin seguimiento; sync.sh usa `git diff-index` y no los ve.
  El botón que ejecuta sync.sh puede dar «sin cambios» donde la página no.
- **Los servicios son ports, no los mismos módulos**: un cambio de comportamiento se hace en el backend y en
  el servicio que lo porta (`../docs/decisiones.md` §1). Desde la ola 4 (fase B) los workers, la consola, el historial,
  el formato, el tema, los iconos, el cargador de `.ui` y la base de ajustes se comparten con Filesystem Studio en
  `gui_comun` de `core/py-common/` (antes eran copias; `../docs/decisiones.md` §3).
- **Un repo se reconoce por una carpeta `.git`**: si `.git` es un archivo (worktree, submódulo con el gitdir
  fuera) se rechaza como «no es un repositorio Git».
- **Clonar solo habla con GitHub** y consulta `users/<usuario>/repos`, que lista los repos públicos; no está
  verificado contra la API si un token cambia eso. El usuario por defecto está escrito en
  `git_app/services/settings_service.py` y se cambia en la página o en Preferencias. Los clonados solo se registran
  si el destino coincide con `base_directory`.
- **Abrir carpeta y abrir reporte llaman a `xdg-open`** desde el controlador; fuera de un escritorio Linux no
  funcionan. «Eliminar» en Reportes borra el archivo, no solo la entrada del historial.
- **La prueba automática solo abre la ventana** (`tests/run.sh -k studio`, sin pantalla), comprueba que los backends
  existen y que el registro es el mismo `repos-config.yml` de la suite CLI; no prueba sincronizar ni clonar.
