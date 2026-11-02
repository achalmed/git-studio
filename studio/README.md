---
tipo: readme
estado: activo
---
# studio/ — Git Studio, la aplicación de escritorio (QML + Kirigami sobre `gui-comun` 2.x)

## Qué es

Un espacio de trabajo al estilo de Dolphin o Kate para los repositorios de `../script_git_sync_respos/repos-config.yml`
(el único registro): la tabla de todos con su estado de un vistazo, las operaciones sobre la selección y los detalles
del repositorio elegido. Diseño aprobado en `../docs/rediseno.md` (2026-11-01); es el piloto de la arquitectura QML
de la familia (`~/Documents/gui-comun/docs/arquitectura-qml-kirigami.md`). Sin nombre ni logotipo dentro de la
ventana; sin colores propios: el esquema, las fuentes y los iconos son los del escritorio.

![Git Studio en Lliphi Oscuro](../docs/figuras/git-studio-oscuro.png)

| región | qué hay |
|---|---|
| menú | Archivo · Editar · Ver · Repositorio · Herramientas · Ajustes · Ayuda: todas las órdenes con sus atajos |
| barra | Analizar estado (F5) · Obtener · Enviar · Sincronizar… (Ctrl+Mayús+S) · Confirmar cambios… (Ctrl+Intro) · filtro (Ctrl+F) · paneles (F9 · F11 · F4) |
| navegación (F9) | filtros por estado (Todos, Con cambios, Sin enviar, Por traer, Con problemas, Desactivados) y grupos por prefijo de ruta, con contador |
| tabla | Repositorio · Rama · Estado (emblema y color semántico) · Cambios · ↑ · ↓ · Último commit · Actividad (Ruta y Remoto en Ver › Columnas); ordenable, columnas redimensionables, selección múltiple, menú contextual, doble clic abre los detalles, Supr quita |
| detalles (F11) | Resumen · Cambios (con el mensaje de commit al pie) · Historial · Ramas · Conflictos (solo si hay); Abrir en Dolphin, Abrir terminal aquí (Mayús+F4) |
| panel inferior (F4) | Salida (lo que escribe cada operación, íntegro, con resaltado) · Registro · Resultados (el resultado por repositorio de la última operación) |
| barra de estado | resumen de la colección · tarea en curso con progreso y cancelar · repositorio y rama seleccionados |
| paleta (Ctrl+Alt+I · Ctrl+K) | cualquier orden o «Ir a <repositorio>» por su nombre |

Operaciones: analizar (con `git fetch` opcional; el último análisis queda en caché y se ve al abrir), obtener (pull),
enviar (push), sincronizar (pull → add → commit → push sobre la selección o todos los habilitados, con mensaje, «solo
verificar» y «sin pull», o el `sync.sh` original), confirmar (add -A + commit en el repositorio actual), cambiar o crear
rama, administrar remotos, añadir, configurar, activar o desactivar y quitar repositorios del registro, clonar desde
GitHub (diálogo en dos pasos con la lista marcable y las opciones del clonador, con alta en el registro), informes de
estado en Markdown o CSV con actividad reciente (vista alternativa del centro), estadísticas de actividad, y las
preferencias (GitHub y clonado, estado, informes).

## Uso

```bash
/usr/bin/python3 studio/main.py            # desde ~/Documents/git-studio; --smoke la abre y la cierra
./install.sh                               # el acceso directo en el menú de aplicaciones (-n simula; --quitar)
tests/run.sh                               # pruebas (sin pantalla, repos temporales)
```

Requisitos: el Python y el Qt del sistema (Kubuntu 26.04): `python3-pyside6.qtquick`, `python3-pyside6.qtquickcontrols2`,
`qml6-module-org-kde-kirigami`, `qml6-module-org-kde-kirigamiaddons-formcard`, `qml6-module-org-kde-desktop`,
`qml6-module-org-kde-syntaxhighlighting`, `qml6-module-qtquick-dialogs`; `gui-comun` 2.x (en `~/Documents/gui-comun` o
por pip). El PySide6 de pip no carga Kirigami.

## Estructura

| carpeta / archivo | qué es |
|---|---|
| `main.py` | entrada, sin lógica; `/usr/bin/python3` |
| `git_app/aplicacion.py` | arma la aplicación: servicios, controladores, el registro de acciones (menú, barra, atajos, paleta) y carga `git_app/qml/Main.qml` |
| `git_app/controladores/` | `repositorios` (registro, análisis, caché, filtros, detalles), `operaciones` (pull, push, sync, confirmar), `clonado`, `informes`, `ajustes`: los QObject que QML ve como `studio.<nombre>` |
| `git_app/modelos/repos.py` | la tabla: `QAbstractTableModel` con roles semánticos (nivel, emblema, habilitado, grupo) |
| `git_app/services/` | la lógica, sin Qt: git, estado, sincronización, clonado, GitHub, informes, registro, preferencias (ports de las herramientas de terminal) |
| `git_app/qml/Main.qml` · `componentes/` · `paginas/` | la ventana (`GuiComun.VentanaStudio`) y sus ranuras; diálogos y listas propias; la vista de informes |
| `git_app/recursos/marca.svg` | el icono del lanzador (lo único con el acento del studio) |
| `git_app/utils/paths.py` | rutas canónicas: backends por la raíz del repo, `repos-config.yml` compartido |
| `reports/` | informes por omisión (ignorado por git) |
