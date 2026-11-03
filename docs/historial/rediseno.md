---
tipo: doc
estado: hecho
forma: explicacion
titulo: "Rediseño de Git Studio como espacio de trabajo profesional: auditoría del prototipo, referencias, arquitectura de información, distribución de la ventana, prototipo de alta fidelidad, componentes y justificación"
creado: 2026-11-01
---
# Rediseño de Git Studio: un espacio de trabajo, no un panel

> **Sustituido el 2026-11-02 por `reingenieria.md`**: el autor pidió que cada studio deje de parecerse a Dolphin; Git
> Studio es ahora un cliente de control de versiones (grafo, diferencias lado a lado, lotes previsualizados) sobre
> `VentanaBase` de `gui-comun` 3.0. Este documento queda como historia del diseño anterior.

Respuesta al replanteamiento del autor del 2026-11-01: el primer prototipo QML trasladó la concepción anterior a una
tecnología nueva; aquí se rediseña desde cero con criterios de producto de escritorio. Nada de esto está implementado:
el prototipo vive fuera del repo y el código de `studio/` no ha cambiado. Siete entregables, en el orden pedido. El
marco técnico (Qt Quick + Kirigami, binding del sistema, `gui-comun` 2.0) es el de
`~/Documents/gui-comun/docs/arquitectura-qml-kirigami.md`; este documento es el diseño del piloto sobre ese marco.

![Rediseño en Lliphi Oscuro](../figuras/rediseno-oscuro.png)

## 1. Auditoría crítica del prototipo anterior

Lo que tenía el primer prototipo (`gui-comun/docs/figuras/git-studio-kirigami-*.png`) y por qué no cumple:

| lo que hacía | por qué está mal | qué hace el rediseño |
|---|---|---|
| Cajón lateral con el nombre «Git Studio» en grande, con icono de marca, encabezando la navegación | La aplicación se promociona a sí misma y gasta la zona más valiosa de la ventana. Dolphin, Kate, KDevelop o VS Code no muestran su nombre dentro: está en la barra de título, en el lanzador y en «Acerca de» | **Ningún nombre ni logotipo dentro.** El título de la ventana (KWin) dice `filesystem-studio — Git Studio`, como Dolphin pone la carpeta |
| Una lista de repos con icono, rama y estado en una sola columna de texto | Es la lista del dashboard anterior con otro aspecto: sin columnas, sin orden, sin densidad; no se puede comparar ni ordenar | **Tabla** con cabecera, columnas ordenables y redimensionables, filas densas (1,7 × unidad), columnas secundarias que se ocultan al estrecharse |
| Mensaje en línea verde permanente arriba («Sincronización terminada…») | Un resumen no es una alerta; ocupaba una franja fija y de color. Es el patrón «banner» de la web | El resumen va a la **barra de estado**; los mensajes en línea se reservan para lo que exige atención (conflicto, remoto caído) y se cierran |
| Acciones como botones en la cabecera de la página (Kirigami `actions`) y botón por fila | Mezcla de barra de herramientas y botones: sin menú, sin atajos descubribles, sin menú contextual | **Menú completo** (Archivo, Editar, Ver, Repositorio, Herramientas, Ajustes, Ayuda), **barra de herramientas contextual** de cinco acciones, menú contextual por fila, paleta de órdenes |
| Consola como cajón modal que tapa la ventana (`OverlayDrawer`) | Mientras se lee la salida no se ve la tabla; lo contrario de un panel de salida | **Panel inferior acoplable y redimensionable** (como el terminal de Dolphin con F4 o la salida de Kate), con pestañas Salida y Registro |
| Una sola vista; nada sobre el repo seleccionado | Seleccionar no servía para nada: toda operación era global | **Panel de detalles** del repo seleccionado con Resumen, Cambios, Historial y Ramas, y el campo de commit donde están los cambios |
| Botón «Close Sidebar» en inglés, anchos de columna solapados | Descuido de acabado | Traducciones de Kirigami cargadas; anchos calculados; nada en inglés |
| Pie con barra de progreso y botón «Consola» | Correcto en idea, mal colocado (dentro de la página) | **Barra de estado de ventana** con resumen, tarea en curso y selección |
| Cifras, tarjetas y mosaicos (heredados del dashboard de Widgets) | Decoración: números grandes que no responden a ninguna tarea | **No hay dashboard.** Las «cifras» son el resumen de la barra de estado y los contadores del panel de navegación |

En una frase: el primer prototipo era la portada de una app web con componentes de Kirigami; este es una herramienta.

## 2. Referencias estudiadas

Patrones tomados de aplicaciones consolidadas (ninguna se copia; de cada una se extrae un principio). Dolphin y Kate
están instaladas en esta máquina y se pueden abrir para comparar (Dolphin: F4 abre el terminal inferior; Kate:
Ctrl+Alt+I abre la barra de órdenes). Intenté capturarlas para incluirlas aquí, pero la herramienta de captura tomó
la ventana activa equivocada; no incluyo capturas de terceros.

| aplicación | patrón | principio aplicado a Git Studio |
|---|---|---|
| **Dolphin** | menú y barra de herramientas con navegador de ruta y búsqueda a la derecha; panel «Lugares» a la izquierda; vista de detalles con columnas; panel «Información» a la derecha (F11); terminal abajo (F4); barra de estado con el resumen de la carpeta; menú contextual rico; vista dividida | la **estructura entera**: navegación compacta izquierda (filtros por estado y grupos), tabla central, detalles derecha (F11), consola abajo (F4), resumen en la barra de estado; buscador en la barra de herramientas; emblemas `vcs-*` de Breeze, los mismos que el complemento de git de Dolphin |
| **Kate** | paneles laterales de herramientas con pestañas verticales; el **panel Git** de Kate: archivos modificados y preparados en lista con su estado, y el mensaje de commit en el propio panel; salida y terminal abajo; barra de órdenes Ctrl+Alt+I; barra de estado con línea, columna, codificación y modo | la pestaña **Cambios** del panel de detalles con el campo de commit al pie; la consola con pestañas Salida y Registro; la paleta de órdenes con el mismo atajo; la barra de estado como lugar de la información de contexto (repo y rama seleccionados) |
| **KDevelop** | ventanas de herramientas acoplables en cuatro bordes; árbol de proyectos; barra de herramientas sensible al contexto; conjuntos de trabajo | paneles acoplables y redimensionables (`SplitView`) con estado recordado; la barra de herramientas habilita y deshabilita según la selección (Confirmar solo con cambios; Resolver conflictos solo si hay) |
| **GitKraken** | panel izquierdo con ramas locales y remotas, etiquetas y stashes; grafo de commits central; panel derecho de commit con archivos staged/unstaged y mensaje; pestañas por repositorio | la pestaña **Ramas** (locales, remotas, etiquetas) y la de **Historial** del panel de detalles; el campo de commit junto a los archivos; la idea de que la operación de commit se hace **en el contexto del repo**, no en una página aparte |
| **Visual Studio Code** | barra de actividad + barra lateral de vistas; área central; panel inferior con pestañas (terminal, salida, problemas); paleta de órdenes Ctrl+Mayús+P; barra de estado con rama y sincronización | la **paleta de órdenes** con grupo y atajo por orden; el panel inferior con pestañas; la rama del repo seleccionado en la barra de estado |
| **JetBrains (IntelliJ, PyCharm)** | ventanas de herramientas ancladas en los bordes con botones de franja; ventana Git abajo con Log y Console; ventana de commit con archivos y mensaje; «Search Everywhere» | el **registro** de operaciones como pestaña del panel inferior; «Search Everywhere» como modelo de la paleta: todo (órdenes, repos) por nombre |

Lo que estas seis tienen en común y el primer prototipo no tenía: **menú visible, barra de herramientas corta,
paneles acoplables, una vista central densa y una barra de estado informativa; el nombre de la app, en ninguna parte.**

## 3. Arquitectura de información

### 3.1 Las ocho preguntas de producto

1. **Tarea principal**: saber de un vistazo cuáles de los ~40 repositorios del espacio de trabajo necesitan atención
   (cambios sin confirmar, commits sin enviar, commits por traer, divergidos) y ponerlos al día con el mínimo de pasos.
2. **Información que se consulta constantemente**: nombre, rama, estado, qué cambios hay, cuántos commits hay por
   enviar y por traer. → **columnas fijas de la tabla.**
3. **Acciones más frecuentes**: analizar estado, sincronizar (pull · commit · push) los seleccionados, obtener, enviar,
   confirmar con mensaje. → **las cinco de la barra de herramientas**, con atajo.
4. **Lo que debe permanecer visible**: la tabla y el resumen de la barra de estado. El resto (navegación, detalles,
   consola) se pliega.
5. **Operaciones contextuales** (sobre un repo o una selección): abrir en Dolphin, abrir terminal aquí, consultar
   cambios, revisar historial, cambiar de rama, administrar remotos, resolver conflictos, configurar, quitar de la
   lista. → **menú contextual de la fila, menú Repositorio y panel de detalles.**
6. **Información solo cuando se pide**: ruta local, remoto, último commit completo, última actividad, historial,
   ramas y etiquetas, diferencias de un archivo. → **panel de detalles y columnas opcionales (menú Ver › Columnas).**
7. **Una sesión de trabajo completa**: abrir → el estado de la última vez ya está (caché) y «Analizar estado» lo
   refresca en segundo plano con progreso en la barra de estado → filtrar «Con cambios» en el panel izquierdo →
   seleccionar un repo → pestaña Cambios → escribir el mensaje → Ctrl+Intro → «Sincronizar seleccionados» → la salida
   corre en la consola, el resumen cambia en la barra de estado → cerrar la consola con F4.
8. **Tamaños de ventana**: §4.2.

### 3.2 Entidades y dónde vive cada dato

| entidad | datos | dónde se muestra |
|---|---|---|
| Repositorio (lista: `repos-config.yml`; estado: `status_service.RepoStatus`) | nombre, ruta, grupo, habilitado, rama, upstream, estado, modificados, sin seguimiento, ↑ por enviar, ↓ por traer, último commit, última actividad, remoto | **tabla**: nombre, rama, estado, cambios, ↑, ↓ (siempre); último commit, actividad (si cabe); ruta, remoto (opcionales). **Detalles › Resumen**: todo en formulario etiqueta: valor |
| Cambio (archivo) | tipo (M, A, D, ?), ruta, +/− | **Detalles › Cambios**, con el campo de commit al pie; doble clic abre la diferencia (en Kate o en un diálogo) |
| Commit | hash, mensaje, autor, fecha | **Detalles › Historial**; doble clic muestra el detalle |
| Rama y etiqueta | nombre, local/remota, actual | **Detalles › Ramas**; «Cambiar de rama…» desde ahí y desde el menú |
| Remoto | nombre, URL, protocolo | **Detalles › Resumen** y «Administrar remotos…» (diálogo) |
| Operación (analizar, sincronizar, clonar) | progreso, elemento actual, salida, resultado por repo | **barra de estado** (progreso) + **consola › Salida** (texto) + **consola › Registro** (tabla de resultados por repo, lo que hoy es `tableResult`) |
| Informe | fecha, resultados, exportación | **Herramientas › Informe de sincronización…**: vista central alternativa (la tabla cede su sitio) con la lista de informes y su contenido; vuelve con Esc o desde el panel izquierdo |
| Clonado | usuario, protocolo, lista remota marcable, destino, opciones | **Archivo › Clonar desde GitHub…**: diálogo en dos pasos (elegir · opciones), no una página permanente |
| Conflicto | repo, archivos en conflicto | estado «Conflicto» en la tabla (negativo) + pestaña **Conflictos** en detalles **solo cuando existe** + «Resolver conflictos…» habilitado solo entonces |

Las páginas de hoy (Inicio, Repositorios, Sincronizar, Clonar, Reportes) desaparecen como páginas: **Inicio** es la
tabla con el filtro «Todos»; **Sincronizar** es una operación sobre la selección, no un lugar; **Clonar** es un
diálogo; **Reportes** es una vista alternativa del centro. Hay una sola ventana de trabajo.

### 3.3 Dónde vive cada operación

| operación | menú | barra | contextual (fila) | detalles | paleta | atajo |
|---|---|---|---|---|---|---|
| Analizar estado | Repositorio | ● | | | ● | F5 |
| Obtener (pull) · Enviar (push) · Sincronizar | Repositorio | ● | ● | | ● | Ctrl+Mayús+S (sincronizar) |
| Confirmar cambios… | Repositorio | ● (habilitada con cambios) | ● | ● (campo + botón en Cambios) | ● | Ctrl+Intro |
| Abrir en Dolphin · Abrir terminal aquí | Archivo | | ● | ● (dos botones de icono) | ● | Mayús+F4 (terminal) |
| Consultar cambios · Revisar historial · Ramas | | | ● (abre la pestaña) | ● (pestañas) | ● | |
| Cambiar de rama… · Administrar remotos… · Configurar repositorio… · Quitar de la lista | Repositorio | | ● | (Ramas, Resumen) | ● | |
| Resolver conflictos… | Repositorio (solo si hay) | | ● (solo si hay) | pestaña Conflictos | ● | |
| Añadir repositorio… · Clonar desde GitHub… | Archivo | | | | ● | Ctrl+N · Ctrl+Mayús+N |
| Informe de sincronización… · Estadísticas | Herramientas | | | | ● | |
| Paneles: navegación · detalles · consola | Ver | ● (tres conmutadores a la derecha) | | | ● | F9 · F11 · F4 |
| Filtrar · Seleccionar todo · Invertir | Editar | ● (campo) | | | ● | Ctrl+F · Ctrl+A · Ctrl+Mayús+A |
| Paleta de órdenes | Herramientas | | | | — | Ctrl+Alt+I (y Ctrl+K) |
| Configurar atajos · barras · Git Studio | Ajustes | | | | ● | Ctrl+Mayús+, |

Regla: **toda operación existe como acción una sola vez** (`gui_comun.acciones`) y aparece en los lugares de la tabla;
ningún lugar tiene una operación que no esté en el menú.

## 4. Distribución de la ventana

### 4.1 Anatomía (1280 × 800, la de las capturas)

```text
┌ filesystem-studio — Git Studio ───────────────────────────────────────────────────────── (KWin) ┐
│ Archivo  Editar  Ver  Repositorio  Herramientas  Ajustes  Ayuda                                  │ menú
│ ⟳ Analizar estado  ⤓ Obtener  ⤒ Enviar  ⇄ Sincronizar │ ✎ Confirmar…     [🔍 Filtrar (Ctrl+F)] ▯▯▯ ⋯ │ barra
├──────────────┬───────────────────────────────────────────────────────┬───────────────────────────┤
│ ESTADO       │ Repositorio   Rama   Estado        Cambios   ↑  ↓  …  │ ⎇ filesystem-studio  ▯ ▯  │
│ ▸ Todos   23 │ gui-comun     main   ● Sincronizado   —              │ ~/Documents/filesystem-…  │
│   Con cambios│ git-studio    main   ● Sincronizado   —              │ Resumen  Cambios(3)  Hist…│
│   Sin enviar │▌filesystem-s… wip/…  ● Cambios sin c… 2 mod · 1 sin  │ M studio/fs_app/main_…    │
│   Por traer  │ raphi         main   ● Commits por tr… —          1  │ M studio/fs_app/ui/ma…    │
│   Desactivad.│ …                                                     │ ? docs/figuras/           │
│ GRUPOS       │                                                       │                           │
│   Studios  10│                                                       │                           │
│   Plataforma │                                                       │ [Mensaje del commit    ] ✎│
├──────────────┴───────────────────────────────────────────────────────┴───────────────────────────┤
│ Salida │ Registro                                                                        ⌫  ✕     │ consola
│ $ git -C ~/Documents/filesystem-studio fetch --all --prune                                       │ (F4)
│ ## wip/2026-11-01-kde...origin/wip/2026-11-01-kde                                                 │
├──────────────────────────────────────────────────────────────────────────────────────────────────┤
│ 23 repositorios · 17 sincronizados · 2 con cambios · …   Analizando… 19 de 23 ▰▰▰▰▱  filesystem-studio · wip/… │ estado
└──────────────────────────────────────────────────────────────────────────────────────────────────┘
```

Proporciones: navegación 13 unidades de rejilla (≈ 230 px, mínimo 9); detalles 24 (≈ 420 px, mínimo 18); consola 9 de
alto (mínimo 5); el centro toma el resto y nunca baja de 28. Los tres divisores son `SplitView` y recuerdan su posición.

### 4.2 Comportamiento según el tamaño

| ancho de ventana | navegación | tabla | detalles | consola |
|---|---|---|---|---|
| ≥ 1 200 px | abierta | todas las columnas (nombre, rama, estado, cambios, ↑, ↓, último commit, actividad) | abierto | plegada hasta que una operación escribe; F4 |
| 900–1 200 px | abierta | sin «último commit» y «actividad» (se ocultan solas; vuelven en Ver › Columnas si se quiere forzar) | abierto si cabe el mínimo del centro; si no, se cierra y se recuerda | igual |
| < 900 px | se pliega a iconos con contador | nombre, estado, ↑, ↓ | cerrado; se abre con F11 **sobre** la tabla como hoja deslizante | igual |
| pantalla completa | la última configuración | | | |

Todo estado de paneles, columnas, orden, anchos y filtro activo se guarda por `QSettings` (como hace Dolphin con cada
vista), y la ventana restaura geometría y disposición.

## 5. Prototipo de alta fidelidad

Tres capturas del prototipo corriendo en esta máquina con el tema real (Qt 6.10 del sistema, PyQt6, Kirigami 6.24,
estilo `org.kde.desktop`; el estilo Breeze QML de Plasma 6.6 entra por él). Datos de muestra; sin git real.

| | |
|---|---|
| ![Lliphi Oscuro](../figuras/rediseno-oscuro.png) | ![Lliphi Claro](../figuras/rediseno-claro.png) |

![Paleta de órdenes (Ctrl+Alt+I) filtrando «sinc»](../figuras/rediseno-paleta.png)

Qué es real en el prototipo: la estructura entera (menú, barra, tres paneles, consola, barra de estado, paleta), los
modelos en Python (`QAbstractTableModel` de repos con roles semánticos, listas de cambios, historial y órdenes), el
tema (colores, fuentes, iconos y emblemas del sistema; cambio claro/oscuro sin tocar nada), las columnas adaptables,
los atajos declarados en los menús. Qué es simulado: los datos, la selección (fija en `filesystem-studio`), la
operación en curso. Código: 330 líneas de QML y 120 de Python, fuera del repo (área temporal de la sesión); si el
autor aprueba, es el punto de partida de `studio/qml/`.

## 6. Componentes y sus funciones

| región | componente (Kirigami / QQC2 `org.kde.desktop`) | función | comportamiento |
|---|---|---|---|
| Barra de menú | `QQC2.MenuBar` con `Menu` y `Action` | todas las operaciones, organizadas por objeto (Archivo, Editar, Ver, Repositorio, Herramientas, Ajustes, Ayuda) con mnemónicos y atajos; es la fuente de verdad descubrible | las acciones se generan desde `gui_comun.acciones` (una sola definición) |
| Barra de herramientas | `QQC2.ToolBar` con `ToolButton` (texto junto al icono), `ToolSeparator`, `Kirigami.SearchField`, tres conmutadores de paneles y menú de desbordamiento | lo frecuente: Analizar, Obtener, Enviar, Sincronizar · Confirmar · filtro · paneles | Confirmar se habilita solo con cambios en la selección; se puede ocultar y configurar (Ajustes) |
| Navegación | `QQC2.ItemDelegate` bajo `Kirigami.ListSectionHeader` («Estado», «Grupos»), con contador tenue a la derecha | filtros rápidos por estado (Todos, Con cambios, Sin enviar, Por traer, Desactivados) y por grupo (prefijo de ruta y, cuando el autor decida, `meta/workspace.yml`) | un clic filtra la tabla; el contador se actualiza con cada análisis; F9 o el conmutador la pliega a iconos |
| Tabla | `TableView` + `QQC2.HorizontalHeaderView` (producción: `Addons.ListTableView` o `TableView.resizableColumns`), filas con `Kirigami.Icon` + `Label`, colores semánticos solo en la columna Estado | la vista principal: comparar y seleccionar | ordenable por columna, columnas opcionales, selección múltiple con Ctrl y Mayús, menú contextual, doble clic abre los detalles, Supr pregunta antes de quitar; filas alternas con `alternateBackgroundColor`; selección con `highlightColor` |
| Emblemas de estado | `vcs-normal`, `vcs-locally-modified`, `vcs-update-required`, `vcs-conflicting`, `emblem-pause` del tema | el estado legible sin leer texto y coherente con el complemento de git de Dolphin | color del texto de estado: positivo, neutro, activo, negativo, inactivo (`Kirigami.Theme`) |
| Panel de detalles | `Kirigami.Heading` (nivel 4) + ruta en `smallFont` + dos `ToolButton` (Dolphin, terminal); `QQC2.TabBar` + `StackLayout`; **Resumen** en `Kirigami.FormLayout`; **Cambios** en `ListView` con tipo (mono, color), ruta y +/−, y `TextField` + `Button` de confirmar al pie; **Historial** en `ListView`; **Ramas** en árbol (local, remota, etiquetas) | todo lo del repo seleccionado, sin llenar la pantalla de botones | la pestaña inicial es Cambios si hay cambios, si no Resumen; F11 lo pliega; con varios repos seleccionados muestra el resumen agregado |
| Consola | `QQC2.ToolBar` con `TabBar` (Salida, Registro) y botones limpiar/cerrar; `TextArea` de solo lectura con `fixedWidthFont` y, en producción, `org.kde.syntaxhighlighting` para la salida de git; Registro como tabla de resultados por repo | la salida íntegra de cada operación (nada se oculta) y el resultado por repo | se abre sola cuando una operación escribe; F4 la pliega; el alto se recuerda |
| Barra de estado | `QQC2.ToolBar` de pie: resumen de la colección · tarea en curso con `ProgressBar` y «n de m» · repo y rama seleccionados | la información de contexto que antes eran cifras y tarjetas | el progreso aparece solo mientras hay tarea; clic en el progreso abre la consola |
| Paleta de órdenes | `QQC2.Popup` modal centrado arriba con `Kirigami.SearchField` y `ListView` (icono, título, grupo, atajo) | ejecutar cualquier orden o ir a cualquier repo por nombre | Ctrl+Alt+I (KDE) y Ctrl+K (costumbre del autor); ↑ ↓ Intro Esc; coincidencia difusa |
| Diálogos | `Kirigami.PromptDialog` (confirmaciones con verbo), `Kirigami.Dialog` con `standardButtons` (Clonar en dos pasos, Añadir repositorio, Remotos, Configurar repositorio), `Addons.ConfigurationView` (Configurar Git Studio) | lo que se pide y se cierra | nunca una página permanente para una tarea puntual |
| Menú contextual | `QQC2.Menu` sobre la fila con las operaciones de §3.3 | operar sin ir al menú | las mismas `Action` que el menú principal |

Teclado completo: Tab recorre barra → navegación → tabla → detalles → consola; en la tabla, ↑ ↓ cambian la selección
(y el panel de detalles), Intro abre detalles, Espacio marca, Ctrl+A selecciona todo, Supr quita; cada control sin
texto declara `Accessible.name`.

## 7. Justificación de las decisiones de diseño

| decisión | justificación funcional |
|---|---|
| Sin nombre ni logotipo dentro de la ventana | La zona superior izquierda es la de mayor valor de lectura; la ocupa la navegación. La identidad la dan el título de KWin, el icono del lanzador y «Acerca de». Es lo que hacen todas las referencias (§2) |
| Menú visible y completo | Es el inventario descubrible de todo lo que la aplicación sabe hacer, con sus atajos; sin él, los atajos son secretos y las operaciones poco frecuentes no tienen sitio |
| Barra de herramientas de cinco acciones + filtro + tres conmutadores | Lo frecuente a un clic; lo demás en el menú o en el menú contextual. Más botones = menos valor por botón. El filtro vive donde Dolphin pone la búsqueda |
| Tabla en lugar de lista o tarjetas | La tarea es **comparar** 40 repos y encontrar los que piden atención: una tabla densa con columnas ordenables es la única forma que lo permite; una tarjeta por repo cabe seis veces menos y no se ordena |
| Columnas que se ocultan solas al estrecharse | Conservar la información principal a cualquier tamaño sin desplazamiento horizontal (el patrón de la vista de detalles de Dolphin) |
| Color solo en la columna Estado, y solo semántico | El color señala, no decora: positivo, neutro, activo, negativo del esquema del usuario; en el resto de la fila, texto normal y secundario (`disabledTextColor`). Cambiar de tema no rompe nada porque no hay colores propios |
| Emblemas `vcs-*` de Breeze | Son los que el usuario ya ve en Dolphin con el complemento de git: el mismo significado con el mismo dibujo; además siguen al tema de iconos |
| Panel de detalles con pestañas, campo de commit en Cambios | Seleccionar debe servir para algo: ver y operar sobre ese repo sin cambiar de vista. El mensaje de commit junto a los archivos es el patrón de Kate, GitKraken y JetBrains: la operación vive con su contexto, no en una página «Sincronizar» |
| Sincronizar como operación, no como página | Una página «Sincronizar» obliga a ir a otro sitio para lo que se hace sobre la tabla; la operación corre en segundo plano con progreso en la barra de estado y su salida en la consola |
| Consola como panel inferior acoplable | La salida se lee **mientras** se mira la tabla; un cajón modal lo impedía. Es el terminal de Dolphin (F4) y la salida de Kate |
| Barra de estado con el resumen | Las «cifras» del dashboard anterior eran esto: cuántos hay y cuántos piden atención. En la barra de estado cuestan una línea, están siempre y no distraen |
| Panel de navegación con filtros y grupos | Los filtros por estado son la pregunta que el usuario se hace («¿qué tengo que atender?»); los grupos ordenan 40 repos por su naturaleza (studios, plataforma, sitios…); los contadores son información, no decoración |
| Clonar e informes fuera de la vista principal | Son tareas puntuales (un diálogo en dos pasos) o de consulta (una vista alternativa del centro); como páginas permanentes solo ocupaban la navegación |
| Paleta de órdenes con Ctrl+Alt+I y Ctrl+K | Ctrl+Alt+I es la convención de KDE (Kate, Dolphin); Ctrl+K es la costumbre del autor en los studios; las dos cuestan lo mismo |
| Paneles recordados y divisores libres | Cada usuario fija su distribución una vez; la aplicación no decide por él en cada arranque |
| Tipografía: solo `defaultFont`, `smallFont`, `fixedWidthFont` y `Heading` nivel 4 | Jerarquía discreta con tres tamaños del sistema: el usuario que cambia su fuente en Preferencias del sistema cambia la de Git Studio |
| Separadores y superficies del tema, sin bordes ni radios propios | `Kirigami.Theme.View` para la tabla y la consola, `Window` para los paneles: el mismo contraste que Dolphin entre vista y paneles, sin dibujar un solo borde |
| Animaciones: las de Kirigami | Transiciones de paneles y de la paleta con `Units.shortDuration`; nada más. Un gestor de repos no necesita espectáculo |

## 8. Lo que el autor decide ahora

| id | decisión | recomendación |
|---|---|---|
| R1 | Aprobar la arquitectura de información (§3) y la distribución (§4): una sola ventana de trabajo; Sincronizar como operación; Clonar como diálogo; Informes como vista alternativa | sí |
| R2 | Aprobar el lenguaje visual del prototipo (§5–7) como el del piloto y, por extensión, de la familia: sin marca dentro, menú visible, barra corta, tabla densa, detalles, consola inferior, barra de estado | sí |
| R3 | Grupos del panel de navegación: por prefijo de ruta (hoy) o leídos de `meta/workspace.yml` (capa o dominio); se liga al pendiente del 2026-10-04 sobre `repos-config.yml` | prefijo ahora; `workspace.yml` cuando se resuelva ese pendiente |
| R4 | Paleta de órdenes: solo Ctrl+Alt+I, o también Ctrl+K | las dos |
| R5 | Conservar el prototipo como `studio/qml/` de partida (fase 3) o rehacerlo desde la galería de `GuiComun` (fase 2) | partir del prototipo; lo que sea común sube a la galería |

Hasta la aprobación no se implementa nada. Pendiente registrado en `estado.md` §Por hacer.
