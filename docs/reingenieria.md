---
tipo: doc
estado: activo
forma: explicacion
titulo: "Reingeniería de Git Studio (2026-11-02): diagnóstico del studio de la fase 5, referencias y la arquitectura de un cliente de control de versiones"
creado: 2026-11-02
---
# Reingeniería de Git Studio

Encargo del autor del 2026-11-02: cada studio deja de ser una variación de Dolphin y toma la arquitectura de su
disciplina. Para Git Studio: «una herramienta profesional de control de versiones» donde **el historial y las
diferencias tienen protagonismo**, con cambios preparados y no preparados, editor de commit, ramas y etiquetas,
conflictos lado a lado y operaciones por lotes con previsualización, sin perder nada de lo que ya hace. La base común
es `gui-comun` 3.0 (`VentanaBase`, `Escritorio`, diálogos de KDE, errores presentables, estados de operación). El
diseño anterior, aprobado el 2026-11-01, está en `rediseno.md`; este documento lo sustituye como guía de la ventana.

## 1. Diagnóstico (leído en el código de `respaldo/antes-reingenieria-2026-11-02`)

![Antes: Git Studio en la fase 5](figuras/antes/git-studio-oscuro.png)

### 1.1 Visual y de arquitectura de interacción

- **Es Dolphin con datos de Git.** `studio/git_app/qml/Main.qml` es una `VentanaStudio`: navegación de filtros a la izquierda, tabla de
  repositorios en el centro, panel de detalles a la derecha con cinco pestañas, consola abajo y barra de estado. La
  tabla es la experiencia principal; el historial y la diferencia, lo que importa en Git, viven en pestañas de un panel
  lateral de 24 unidades de ancho.
- **El historial es una lista plana** (`ListaHistorial.qml`: hash, mensaje, hace cuánto) de los 50 últimos commits de la
  rama actual: sin grafo, sin ramas ni etiquetas sobre los commits, sin otras ramas, sin poder abrir un commit.
- **La diferencia es un diálogo modal** (`DialogoDiferencia.qml`) con el `git diff HEAD` unificado de un archivo, en un
  `TextArea`. Nada lado a lado, nada por trozo, y cierra la vista de cambios mientras se lee.
- **No hay comparación de estados**: no se puede ver qué cambió un commit, ni comparar dos.

### 1.2 Funcional

- **No hay área de preparación.** «Confirmar» hace `git add -A && git commit` (`git_service.commit_all`): no se puede
  preparar un archivo ni un trozo, ni quitarlo; `ListaCambios` mezcla preparados y no preparados (el campo
  `preparado` existe en el modelo, pero la vista no lo usa).
- **El editor de commit es un `TextField` de una línea**: sin cuerpo, sin guía de 50/72, sin «modificar el último».
- **Ramas a medias**: cambiar y crear, sí (`DialogoRama`); borrar, fusionar, crear o borrar etiquetas, no. Las ramas no
  dicen cuántos commits llevan por delante o por detrás de su remoto.
- **Conflictos sin herramienta**: `VistaConflictos.qml` lista los archivos y dice «resuélvelos en tu editor»; no hay
  vista lado a lado de las dos versiones ni «usar la nuestra / la suya», ni abortar la fusión.
- **Sin `fetch` suelto**: solo «Analizar» con fetch opcional en preferencias, o `pull`.
- **Lotes sin previsualización**: «Obtener» y «Enviar» corren `pull` y `push` sobre la selección (o sobre todos los
  habilitados si no hay selección) **sin mostrar antes qué va a pasar**; «Sincronizar» tiene un diálogo con opciones
  pero no dice qué repo va a traer, confirmar o enviar qué.
- Lo que sí funciona y se conserva: el registro `repos-config.yml` (alta, baja, configurar, activar, directorio base),
  el análisis en segundo plano con caché, los filtros y grupos, Sincronizar (`sync_service`, con «solo verificar», «sin
  pull» y el `sync.sh` original), Clonar desde GitHub en dos pasos, remotos, informes Markdown/CSV y estadísticas, la
  paleta con «Ir a <repo>».

### 1.3 Usabilidad

- Seleccionar un repo y verlo exige tres zonas a la vez (tabla, panel, pestaña); con la ventana estrecha los detalles
  se van a una hoja.
- `F5` es «Analizar» (todos los repos); `Supr` es «Quitar de la lista» (atajo de borrar para una baja del registro).
- Los errores llegan como un `InlineMessage` con la salida cruda de git (`ops.confirmar` devuelve `r.output`) o solo a
  la consola.

### 1.4 Integración con KDE

- «Abrir en Dolphin» es `subprocess.Popen(["xdg-open", ruta])` (`repositorios.py:491`): abre la carpeta, no señala nada.
  El manual, igual (`aplicacion.py:128`).
- Los selectores de carpeta (`DialogoDirectorio`, `DialogoClonar`) y el de guardar informe (`Informes.qml`) son
  `FolderDialog`/`FileDialog` con `replace("file://", "")`: con la `QGuiApplication` de 2.x eran el diálogo de QML, y una
  ruta con espacios volvía como `%20`.

### 1.5 Capacidades que faltan para su propósito

Grafo de ramas; diferencia lado a lado; preparar y quitar por archivo y por trozo; descartar cambios; cuerpo del commit
y `--amend`; ramas con seguimiento, borrar y fusionar; etiquetas; conflictos lado a lado con resolución; comparar dos
commits; `fetch`; previsualización de lotes; confirmación redactada de lo que publica (`push`) o borra.

### 1.6 Riesgos

- **Datos del autor**: Git Studio opera sobre los repos reales del registro (`repos-config.yml`). Toda escritura nueva (preparar, descartar, borrar rama,
  fusionar, resolver) pasa por `git_service` y por confirmación cuando no se puede deshacer; descartar un archivo nuevo
  lo manda a la **papelera** (`gio trash`), no lo borra.
- **Rendimiento**: el grafo de un repo grande; se limita a los 400 últimos commits (`--max-count`) con «cargar más».
- **Diferencias enormes o binarias**: se recortan a 6 000 filas y se avisa; un binario dice «binario».
- **Pruebas**: todo sobre repos temporales (`git init` en `tmp_path`), nunca sobre los del autor.

## 2. Referencias

| aplicación | lo que resuelve bien | qué se toma |
|---|---|---|
| **Sublime Merge** | la vista de un repositorio: a la izquierda ramas, remotos, etiquetas; en el centro el **grafo de commits**; a la derecha el commit o los cambios con **trozos que se preparan con un botón** y la diferencia en línea o lado a lado; el editor de commit arriba de los cambios | el espacio de un repo con pestañas Cambios · Historial; preparar por trozo desde la cabecera del trozo; diferencia lado a lado |
| **Fork** | barra lateral de **repositorios** con su rama y contadores ↑↓; dentro de un repo, «Local Changes» con dos listas (*Unstaged* / *Staged*), botón *Stage* por archivo, el mensaje con *Amend* y el grafo en el centro; **resolución de conflictos** con «Take ours / Take theirs» | el panel de repositorios con búsqueda; las dos listas con preparar/quitar por archivo; «usar la nuestra / la suya» |
| **GitKraken** | el grafo como protagonista, con colores por carril y etiquetas de rama sobre los commits; panel de commit a la derecha con *Unstaged/Staged* | carriles de colores (del tema, no propios) y referencias (`HEAD`, ramas, etiquetas) como chips en la fila del commit |
| **GitHub Desktop** | lo simple: una sola vista de cambios con casillas, resumen y descripción del commit separados, **un botón principal que dice qué va a pasar** («Push origin», «Fetch origin», «Pull 3») | resumen + descripción con guía 50/72; la cabecera del repo con un botón principal según el estado (traer, enviar) y contadores |

Lo que ninguna hace y Git Studio necesita: **muchos repositorios a la vez**. Por eso queda la vista **Panorama** (la tabla
de todos, con filtros y grupos) para las operaciones por lotes, ahora con previsualización del plan.

## 3. Arquitectura nueva

Sobre `VentanaBase` (sin navegación, tabla, detalles ni consola impuestos):

```text
┌ menú (Archivo · Editar · Ver · Repositorio · Rama · Herramientas · Ajustes · Ayuda) ─────────────────────────────┐
├ Repositorios ┬ cabecera del repo: nombre · rama ▾ · → upstream · ↑2 ↓1 · [Traer] [Obtener] [Enviar] [Sincronizar] ┤
│ [buscar]     ├ Cambios │ Historial │ Ramas y etiquetas │ Conflictos (si hay) ─────────────────────────────────────┤
│ Todos 24     │ No preparados   [Preparar todo] │ diferencia lado a lado del archivo, por trozos                  │
│ Cambios 5    │  M a.py  [+]                    │  -- @@ -1,4 +1,5 @@  [Preparar trozo] [Descartar trozo]       │
│ ↑ 2 · ↓ 1    │ Preparados      [Quitar todo]   │  12  antes          │ 12  después                              │
│ ──────────── │  A b.py  [−]                    │                                                                  │
│ ● git-studio │ resumen del commit (50)         │                                                                  │
│   main ↑1    │ descripción (72)  [Modificar el último] [Confirmar (Ctrl+Intro)]                                   │
│ ● raphi …    │                                                                                                   │
│ ▤ Panorama   ├ (Salida y registro, F4, plegados)                                                                 │
└──────────────┴───────────────────────────────────────────────────────────────────────────────────────────────────┘
```

- **Panel de repositorios** (izquierda, plegable): búsqueda, filtros por estado con contador y grupos por prefijo de
  ruta; cada repo con su emblema `vcs-*`, la rama y ↑↓. «Panorama» abre la tabla de todos.
- **Cabecera del repo**: rama actual (menú para cambiar), upstream, ↑↓, cambios; botones Traer · Obtener · Enviar ·
  Sincronizar; Dolphin y terminal.
- **Cambios** (Sublime Merge + Fork): no preparados y preparados, por archivo (preparar, quitar, descartar, abrir,
  mostrar en Dolphin) y por trozo; diferencia lado a lado; editor de commit con resumen, descripción y *amend*.
- **Historial** (GitKraken): grafo de carriles de todas las ramas, referencias como chips; al elegir un commit, sus
  datos, sus archivos y la diferencia lado a lado; con dos commits elegidos (Ctrl+clic), la comparación entre ellos.
- **Ramas y etiquetas**: locales con ↑↓ respecto a su remoto, remotas, etiquetas; cambiar, crear (desde la actual o un
  commit), fusionar en la actual, borrar (confirmación de eliminación); crear y borrar etiquetas.
- **Conflictos** (Fork): archivos en conflicto; la versión nuestra y la suya lado a lado; «usar la nuestra», «usar la
  suya», abrir en el editor, marcar resuelto (solo si no quedan marcas `<<<<<<<`), abortar la fusión.
- **Panorama** (lo de antes, sin perderlo): la tabla de todos los repos con filtros y grupos; Obtener, Enviar y
  Sincronizar **con previsualización**: un diálogo con el plan por repositorio (qué se trae, se confirma, se envía, qué
  se salta y por qué) antes de ejecutar; el resultado por repo después.
- **Estados de operación** (`operacion=`): análisis y fetch = lectura/preparación; preparar, confirmar, cambiar de rama,
  fusionar, pull = escritura; push y sincronizar = publicación (la previsualización es su confirmación redactada);
  descartar, borrar rama o etiqueta, quitar del registro = eliminación (confirmación siempre). La verificación aparte:
  tras un `push`, ↑ debe quedar en 0; tras confirmar, el árbol sin lo preparado.
- **Atajos de Git**: F5 actualizar (el repo y el estado de todos), Ctrl+Mayús+S sincronizar, Ctrl+Intro confirmar,
  Ctrl+Mayús+F traer, Ctrl+Mayús+L obtener, Ctrl+Mayús+P enviar, Ctrl+1 · 2 · 3 · 4 pestañas (desde el 2026-11-18, Ctrl+1 es Historial y Ctrl+2 Cambios), Ctrl+0 panorama,
  Ctrl+Mayús+B nueva rama, F4 salida, F11 pantalla completa, Ctrl+F buscar repositorio; en las listas de archivos,
  Intro prepara o quita y Supr descarta.

## 4. El resultado (capturas con repositorios de muestra, `HOME` temporal)

| Cambios: por archivo y por trozo, lado a lado | Historial: el grafo y un commit |
|---|---|
| ![Cambios en Lliphi Oscuro](figuras/git-studio-cambios-oscuro.png) | ![Historial en Lliphi Oscuro](figuras/git-studio-historial-oscuro.png) |
| ![Cambios en Lliphi Claro](figuras/git-studio-cambios-claro.png) | ![Historial en Lliphi Claro](figuras/git-studio-historial-claro.png) |

| Conflictos lado a lado | Ramas y etiquetas | Sincronizar con previsualización |
|---|---|---|
| ![Conflictos](figuras/git-studio-conflictos-oscuro.png) | ![Ramas](figuras/git-studio-ramas-claro.png) | ![Lote](figuras/git-studio-lote-claro.png) |

Antes y después: la de antes (arriba, §1) es la tabla de Dolphin con un panel de detalles; la de ahora se reconoce
como un cliente de Git aunque se le quite el nombre (el criterio del autor). Las capturas se regeneran con
`studio/capturar.py --muestra` (`studio/muestra.py` crea los repositorios inventados).

## 5. Lo que queda fuera

- Rebase interactivo: fuera (una decisión de interfaz propia: reordenar, unir y editar commits con su plan; anotado en
  `estado.md`).
- (Hecho el 2026-11-03, §6: stash, cherry-pick, blame, preparar líneas sueltas y editar el resultado de un conflicto.)

## 6. Lo que se añadió el 2026-11-03 (pendientes de la reingeniería)

Sobre `gui-comun` 3.1–4.0, que subió a la base la diferencia lado a lado (`VistaComparacion` + `gui_comun.diferencias`,
de este studio) y el editor (`EditorTexto` + `ControladorEditor`, de LaTeX): la copia propia de la diferencia
(`services/diferencias.py`, `VistaDiferencia.qml`) y el `Resaltado.qml` que nadie usaba se retiraron.

- **Líneas sueltas**: la diferencia elige líneas cambiadas (clic, Ctrl, Mayús) y `diferencias.parche_de_lineas` arma el
  parche de solo esas (lo no elegido queda como contexto); se aplica con `git apply --recount` al índice (preparar), al
  índice al revés (quitar) o al árbol al revés (descartar, confirmado). Un archivo nuevo se sigue preparando entero.
- **Guardados (stash)**: pestaña propia; guardar es una escritura que verifica que hay un guardado más y que el árbol
  quedó limpio; aplicar repone lo preparado (`--index`) y, si no puede, solo el árbol; borrar es una eliminación
  confirmada y verificada. Los archivos sin seguimiento guardados con `-u` se ven en la lista (están en `stash^3`).
- **Cherry-pick** (`-x`) desde el historial, confirmado; si choca, la pestaña Conflictos lo trata como una fusión
  («copiar el commit …») y «Abortar» hace `cherry-pick --abort`.
- **Autoría** (`blame --line-porcelain`) en un diálogo: el commit, el autor y la fecha de cada línea, agrupados; un
  clic lleva al commit. En el árbol o en un commit del historial.
- **Conflictos**: el resultado se edita en la ventana con el `EditorTexto` común (guardar solo con Ctrl+S o el botón;
  «marcar resuelto» guarda antes y exige que no queden marcas).
- **Defectos de las herramientas de terminal** (con el servicio, en el mismo commit): un comentario en la misma línea
  del registro (N-03), `sync.sh` ciego a los archivos nuevos (N-06), el token de GitHub en los argumentos de `curl`
  (N-07: ahora por su entrada estándar), el consejo de un `--init-config` que no existe (N-13) y `.git` como archivo
  (worktrees y submódulos).
