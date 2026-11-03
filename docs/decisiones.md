---
tipo: decision
titulo: "Decisiones de git-studio"
estado: activo
genero: explicacion
---
# Decisiones de git-studio

Por qué el repo es como es. Una entrada por decisión, con su fecha; lo pendiente está en `../estado.md` §Por hacer.
Las entradas anteriores al 2026-10-27 vienen de `scripts-linux/docs/decisiones.md` (§2.1–§2.5) y de `gui-suites`, y
se resumen aquí con su fecha de origen.

**1. La GUI porta, no envuelve** (2026-07-13, en `scripts-linux` §2.2). Para tener progreso, cancelación y datos
estructurados, los servicios de `studio/git_app/services/` reescriben en Python la lógica de `sync.sh`, `status.sh` y
del clonado. Consecuencia: un cambio de comportamiento se hace en la herramienta y en el servicio que la porta.

**2. Un registro de repos propio** (2026-07-13; precisada el 2026-10-04, en `scripts-linux` §2.3).
`script_git_sync_respos/repos-config.yml` lo leen `sync.sh`, `status.sh` y la GUI, que lo reescribe entero al añadir
o clonar. Es un inventario escrito a mano, paralelo a `meta/workspace.yml`, y no coincide con él.

**3. Lo común de los studios, una sola vez** (2026-10-06, ola 4; en `core` desde el 2026-10-27; repo propio
`gui-comun` desde el 2026-10-31). Filesystem Studio y Git Studio llevaban copias idénticas del cargador de `.ui`, los
temas, el formato, los workers y la consola integrada; en la ola 4 pasaron a la carpeta comun/ de gui-suites, el
2026-10-27 a `core/py-common/gui_comun` y el 2026-10-31 al repo público `gui-comun` (paquete `gui_comun`), que importan
los studios.

**4. Cada studio, un proyecto con su GUI y su lógica** (2026-10-27, pedido del autor del 2026-10-25). Git Studio
deja `gui-suites` y sus dos herramientas dejan `scripts-linux`: el repo nuevo une un clon filtrado de cada uno
(`git filter-repo`: la GUI desde `git/`, renombrada a `studio/`; las herramientas con sus rutas viejas
`scripts_git_studio/` y `script_sync_respos/`) por un merge sin historia común, así que `git log` muestra la historia
de cada parte. La GUI encuentra las herramientas por la raíz del repo y no por `SCRIPTS_LINUX`, que sale de
`core/env.sh` sin lector (N 5.19). Etiqueta previa en los repos de origen: `antes-studios-independientes-2026-10-27`;
propuesta en `meta/programa/08-mantenimiento/studios-independientes-2026-10-27.md`.

**5. Un espacio de trabajo QML + Kirigami, piloto de la familia** (2026-11-01; `docs/historial/rediseno.md`, aprobado por el
autor). La GUI de Widgets (páginas Inicio, Repositorios, Sincronizar, Clonar, Reportes con barra lateral y marca)
se reescribe como una sola ventana de trabajo sobre `GuiComun.VentanaStudio` (`gui-comun` 2.0): tabla densa,
navegación con filtros y grupos, detalles del seleccionado, panel inferior, barra de estado, paleta; Sincronizar es
una operación sobre la selección, Clonar un diálogo en dos pasos, Informes una vista alternativa. Python solo expone
modelos, propiedades y `@Slot` (`git_app/controladores/`); QML pinta; `services/` sigue intacto salvo lo añadido
(consultas de detalle: archivos cambiados, historial, ramas, remotos) y una corrección: `count_uncommitted` y
`git_count_uncommitted` cuentan con `--porcelain` (el formato `--short` obedece a `status.branch` del usuario y
marcaba «CAMBIOS SIN COMMIT» en repos limpios). El studio corre con `/usr/bin/python3`: el Qt del sistema es el que
trae Kirigami. Las preferencias conservan sus claves de QSettings (`GitStudio`); «tema» y «tamaño de iconos» dejan de
usarse (el tema es el del escritorio). Lo que la validación P3 del autor diga vuelve a `gui-comun` (fase 4).
