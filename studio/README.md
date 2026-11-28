---
tipo: readme
estado: activo
---
# studio/ — Git Studio, la aplicación de escritorio (QML + Kirigami sobre `gui-comun` 3.x)

<!-- suite:inicio -->
**Suite `git_studio`** · objetivo *sistema* · estado *activo* · python · interfaz gui

Aplicación de escritorio (QML + Kirigami sobre gui-comun) para administrar los repositorios del workspace: estado, sincronización, clonado e informes (repos-config.yml).

- Escribe en: git · simula por defecto: no
- Depende de: python3-pyside6 (sistema), qml6-module-org-kde-kirigami, git

Comandos:

```bash
main.py
main.py --smoke
```

<sub>Bloque generado desde `suite.yml` por `core/suites.py generar` (2026-11-02); no se edita a mano.</sub>
<!-- suite:fin -->

## Qué es

Un cliente de control de versiones para muchos repositorios, los de `../script_git_sync_respos/repos-config.yml` (el
único registro). Desde la reingeniería del 2026-11-02 (`../docs/reingenieria.md`) no es una variación de Dolphin: el
historial con su grafo y las diferencias lado a lado son lo principal, como en Sublime Merge, Fork o GitKraken; la
tabla de todos queda como **Panorama**, para los lotes. Sin nombre ni logotipo dentro de la ventana; sin colores
propios: el esquema, las fuentes y los iconos son los del escritorio (el cambio de claro a oscuro se ve sin reiniciar).
Desde el rediseño aprobado del 2026-11-18 tiene la forma de Fork: los repositorios a la izquierda, el **grafo al centro**
y las **diferencias a la derecha** (`../docs/decisiones.md` §6). Los avisos sin botones van a las notificaciones de KDE.

![Git Studio: Cambios, en Lliphi Oscuro](../docs/figuras/git-studio-cambios-oscuro.png)

| región | qué hay |
|---|---|
| menú | Archivo · Editar · Ver · Repositorio · Rama · Herramientas · Ajustes · Ayuda: todas las órdenes con sus atajos |
| repositorios (F9) | búsqueda (Ctrl+F), filtros por estado con contador, los repos por grupo con su emblema, rama, cambios y ↑↓, un **punto** si hay cambios sin confirmar y, en color negativo, las **ramas wip de más de 7 días** (N 11.9; filtro «Wip vencidas»); «Panorama de todos» (Ctrl+0); añadir (Ctrl+N) y clonar (Ctrl+Mayús+N); los grupos del registro (`group:`, o la carpeta si no lo hay) plegables con su contador y el
menú del botón derecho; un aviso cuando hay repos en el directorio base que no están en el registro, que abre «Buscar repositorios sin registrar…» (Ctrl+Alt+N) |
| cabecera del repo | nombre y ruta, rama actual (menú para cambiar), remoto que sigue, «fusión en curso»; Actualizar (F5); Traer (Ctrl+Mayús+F), Obtener ↓n (Ctrl+Mayús+L), Enviar ↑n (Ctrl+Mayús+P), Sincronizar (Ctrl+Mayús+S); Abrir en Positron (Ctrl+Mayús+E: el último archivo elegido en Cambios, en un commit o en un guardado, en la ventana de Positron ya abierta —`positron --reuse-window --goto archivo:línea`—, en su primera línea cambiada; también en el menú contextual de cada archivo), Dolphin, terminal (Mayús+F4) |
| Historial (Ctrl+1) | al centro, el grafo de carriles de todas las ramas (colores de la paleta categórica del tema) con HEAD, ramas y etiquetas sobre cada commit (una wip vencida, en negativo) y, encima, «Cambios sin confirmar», que lleva a Cambios; a la derecha, el commit elegido con sus archivos (lo añadido y lo quitado de cada uno en verde y rojo del tema) y su diferencia debajo; Ctrl+clic en otro compara los dos; crear rama o etiqueta en un commit; **cherry-pick** a la rama actual (clic derecho, confirmado); la autoría de un archivo en ese commit |
| Cambios (Ctrl+2) | no preparados y preparados por archivo (botón, Intro; Supr descarta), por trozo y **por líneas sueltas** (clic en una línea cambiada; Ctrl suma, Mayús un rango; la barra prepara, quita o descarta solo esas), la diferencia lado a lado, el commit: resumen (guía 50), descripción, «Modificar el último commit», Confirmar (Ctrl+Intro); la **autoría** del archivo (Ctrl+Alt+B) |
| Ramas y etiquetas (Ctrl+3) | locales con su remoto y ↑↓ (una wip/… con sus días; pasados 7, en negativo), remotas, etiquetas; cambiar (doble clic), seguir una remota, crear, fusionar en la actual, borrar; crear y borrar etiquetas |
| Conflictos (Ctrl+4, si hay) | la versión nuestra y la suya lado a lado y **el resultado editable aquí mismo** (Ctrl+S lo guarda; no pisa un cambio hecho fuera sin preguntar); usar una, abrir fuera, marcar resuelto (guarda antes y exige que no queden marcas); abortar la fusión o el cherry-pick |
| Guardados (Ctrl+5) | los cambios guardados (stash) con su mensaje, rama y fecha; sus archivos y su diferencia; guardar los cambios (con o sin los archivos nuevos), aplicar, aplicar y quitar, borrar (confirmado) |
| Panorama (Ctrl+0) | la tabla de todos (ordenable, columnas en Ver › Columnas del panorama, selección múltiple, menú contextual) |
| salida (F4) | Salida de cada orden, íntegra · Registro · Resultados por repositorio |
| barra de estado | resumen de la colección · tarea en curso (con su estado: escritura, publicación…) · repo y rama |
| paleta (Ctrl+Alt+I · Ctrl+K) | cualquier orden o «Ir a <repositorio>» |

| Historial (Lliphi Oscuro) | Lote con previsualización (Lliphi Claro) |
|---|---|
| ![Historial](../docs/figuras/git-studio-historial-oscuro.png) | ![Sincronizar](../docs/figuras/git-studio-lote-claro.png) |

Operaciones: actualizar (F5: el repo abierto y el estado de todos, sin red; el último análisis queda en caché), traer,
obtener, enviar y sincronizar **con previsualización** (el plan por repositorio: qué se trae, se confirma, se envía o se
salta y por qué; enviar verifica después que no quede nada por enviar), sincronizar con mensaje, «solo verificar», «sin
pull» o el `sync.sh` original, preparar y quitar por archivo y por trozo, descartar (confirmado; un archivo nuevo va a
la papelera), confirmar y modificar el último commit, ramas y etiquetas, resolver conflictos, administrar remotos,
añadir, configurar, poner en un grupo, activar o desactivar y quitar repositorios del registro (confirmado), descubrir los del
directorio base que faltan en él y registrar los marcados (o ignorarlos), clonar desde GitHub,
informes de estado en Markdown o CSV y estadísticas de actividad, y las preferencias. Los errores de git se presentan
con su causa probable, el recurso y qué hacer (el detalle, desplegable; la salida, íntegra en F4).

## Uso

```bash
/usr/bin/python3 studio/main.py            # desde ~/Documents/git-studio; --smoke la abre y la cierra
./install.sh                               # el acceso directo en el menú de aplicaciones (-n simula; --quitar)
tests/run.sh                               # pruebas (sin pantalla, repos temporales)
```

Requisitos: el Python y el Qt del sistema (Kubuntu 26.04): `python3-pyside6.qtquick`, `python3-pyside6.qtquickcontrols2`,
`qml6-module-org-kde-kirigami`, `qml6-module-org-kde-kirigamiaddons-formcard`, `qml6-module-org-kde-desktop`,
`qml6-module-org-kde-syntaxhighlighting`, `qml6-module-qtquick-dialogs`, `python3-pyside6.qtwidgets` (la `QApplication` del
diálogo de archivos de KDE); `gui-comun` 3.x (en `~/Documents/gui-comun` o por pip). El PySide6 de pip no carga Kirigami.

## Estructura

| carpeta / archivo | qué es |
|---|---|
| `main.py` | entrada, sin lógica; `/usr/bin/python3` |
| `git_app/aplicacion.py` | arma la aplicación: servicios, controladores, el registro de acciones (menú, barra, atajos, paleta) y carga `git_app/qml/Main.qml` |
| `git_app/controladores/` | `repositorios` (registro, análisis, caché, filtros, detalles), `espacio` (el repo abierto: cambios por archivo y trozo, diferencias, commit, grafo, ramas, etiquetas, conflictos, traer), `operaciones` (lotes con previsualización: pull, push, sync; confirmar), `clonado`, `informes`, `ajustes`: los QObject que QML ve como `studio.<nombre>` |
| `git_app/modelos/repos.py` | la tabla: `QAbstractTableModel` con roles semánticos (nivel, emblema, habilitado, grupo) |
| `git_app/services/` | la lógica, sin Qt: git (la única puerta a git), estado, sincronización, clonado, GitHub, informes, registro, preferencias (ports de las herramientas de terminal); `diferencias` (lado a lado, parche de un trozo) y `grafo` (carriles), puros; `papelera` |
| `git_app/qml/Main.qml` · `componentes/` · `paginas/` | la ventana (`GuiComun.VentanaBase`): panel de repositorios, cabecera, vistas Cambios · Historial · Ramas · Conflictos · Panorama, diferencia lado a lado, grafo, diálogos (lote, nombre, clonar…); la vista de informes |
| `muestra.py` · `capturar.py` | repositorios inventados en una carpeta temporal · capturas para la documentación (`--muestra`: con ellos y `HOME` temporal) |
| `git_app/recursos/marca.svg` | el icono del lanzador (lo único con el acento del studio) |
| `git_app/utils/paths.py` | rutas canónicas: backends por la raíz del repo, `repos-config.yml` compartido |
| `reports/` | informes por omisión (ignorado por git) |
