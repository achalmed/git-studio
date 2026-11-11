---
tipo: estado
estado: activo
actualizado: 2026-11-10
---
# estado.md — git-studio (privado y sin remoto)

Lo primero que se lee y lo último que se escribe en cada sesión (regla 10 de la guía raíz). Lo pendiente, aquí, en
§Por hacer, con fecha y dueño.

## Hecho

| fecha | qué | dónde se ve |
|---|---|---|
| 2026-11-10 | **Lo que el autor vio en la sesión real**: (1) el historial se rehacía en bucle (25 veces en 10 s en `biblioteca-studio`: cada lectura de git reescribía `.git/index` y el vigilante volvía a leer), parpadeaba y perdía el clic: las lecturas van con `GIT_OPTIONAL_LOCKS=0` y una relectura igual no rehace la lista; (2) un clic elige el commit (MouseArea; ↑ ↓ Re Pág Av Pág Inicio Fin también) y, si la lista se rehace, vuelve al elegido; (3) el mensaje largo del commit tiene su propio desplazamiento y no tapa los archivos; (4) las divisiones de todos los paneles se ven (`Divisor.qml`); (5) la barra de desplazamiento ya no tapa la última columna (el código del commit): en las 12 listas con barra, las filas dejan libre su ancho mientras se ve (`anchoFila`); grupos del panel por `group:` en `repos-config.yml` (los scripts lo ignoran), plegables con contador, en «Configurar…» y «Poner en un grupo…» para la selección; menú del botón derecho en el panel; los registrados desde el descubrimiento se analizan al momento; un dañado no se puede marcar. Registro: fuera `git-cv`, `scripts_for_linux` y `website-achalma` (un `git init` vacío cada uno) y los 69 repartidos en 12 grupos; 69 pruebas | `tests/test_vigilante_y_grupos.py`; `docs/figuras/git-studio-historial-claro.png` |
| 2026-11-10 | **Descubrir los repos que faltan en el registro** (decisión del autor: «que los descubra solo»; el registro tenía 24 y en `~/Documents` había 72): `config_service.descubrir()` y `config_discover` de `lib/config.sh` (`status.sh --descubrir`) recorren `base_directory` hasta tres niveles sin carpetas ocultas ni generadas, omiten los worktrees, marcan submódulos y dañados y proponen `main` o `master`; no escriben. En la ventana: aviso en el panel de repositorios (al abrir, con F5 y tras quitar), «Buscar repositorios sin registrar…» (Ctrl+Alt+N) con la lista marcable, alta de los marcados en una sola escritura e «Ignorar los no marcados» (en las preferencias, no en el registro); la muestra trae tres sin registrar; 61 pruebas | `tests/test_descubrir.py`; `docs/figuras/git-studio-descubrir-claro.png`; `script_git_sync_respos/README.md` §El registro |
| 2026-11-03 | **Pendientes de la reingeniería** (carril A): preparar, quitar y descartar **líneas sueltas**; **guardados** (stash: guardar con o sin lo nuevo, ver, aplicar, aplicar y quitar, borrar, verificados); **cherry-pick** desde el historial (con sus conflictos y su aborto); **autoría** (blame) en el árbol o en un commit; el **resultado de un conflicto editable** en la ventana (`EditorTexto` de `gui-comun`); la diferencia es la `VistaComparacion` de la base (retiradas la copia propia y `Resaltado.qml`); `docs/rediseno.md` a `docs/historial/`; arreglados N-03 (comentario en línea del registro), N-06 (`sync.sh` y los archivos nuevos), N-07 (el token en los argumentos de `curl`), N-13 (`--init-config`) y `.git` como archivo; 56 pruebas | `docs/reingenieria.md` §6; `tests/test_espacio.py`, `tests/test_registro_y_token.py` |
| 2026-11-02 | **Reingeniería (carril A, pieza 2)**: Git Studio pasa de variación de Dolphin a cliente de control de versiones sobre `gui-comun` 3.0 (`VentanaBase`): panel de repositorios; cabecera del repo con rama, remoto, traer · obtener · enviar · sincronizar; Cambios (preparar y quitar por archivo y por trozo, descartar, diferencia lado a lado, commit con descripción y amend), Historial (grafo de carriles, commit, comparación de dos), Ramas y etiquetas (seguimiento, cambiar, crear, fusionar, borrar), Conflictos (nuestra y suya lado a lado, usar una, abortar); Panorama con lotes **previsualizados** (enviar verifica ↑0); errores presentables, estados de operación, Dolphin por `escritorio`, diálogos de KDE; atajos de Git; 44 pruebas (+ las 2 de las suites de terminal, que solo pasan en `~/Documents`); capturas con repos de muestra. Rama `wip/2026-11-02-reingenieria` (worktree `~/.cache/reingenieria/git-studio`), sin fusionar ni empujar | `docs/reingenieria.md`; `docs/figuras/git-studio-*.png` (antes en `docs/figuras/antes/`); `studio/README.md` |
| 2026-11-01 | El autor dio por buenas las fases 2 y 3 con las capturas: `wip/2026-11-01-qml` fusionada a `main` (`b1965e5`) y retirada; `gui-comun` 2.0.1 en su remoto. Sigue la P3 en la sesión real | `git log` |
| 2026-11-01 | **Piloto QML + Kirigami (fase 3)**: `studio/` reescrito según `docs/rediseno.md` sobre `gui-comun` 2.0 (rama `wip/2026-11-01-qml`): una sola ventana de trabajo (`GuiComun.VentanaStudio`) con navegación por estado y grupos, tabla densa con emblemas y color semántico, detalles (Resumen, Cambios con el commit al pie, Historial, Ramas, Conflictos si hay), panel inferior (Salida, Registro, Resultados), barra de estado, paleta; Sincronizar como operación con sus opciones y el `sync.sh` original, Clonar en dos pasos, Informes como vista alternativa, Añadir/Configurar/Quitar/Activar, ramas, remotos, preferencias; `main.py` sin lógica, `aplicacion.py`, `controladores/`, `modelos/`, `services/` intactos (más consultas de detalle); corre con `/usr/bin/python3` (`main.py`, `install.sh`, `suite.yml`, `.desktop`); 30 pruebas (`tests/run.sh`: modelos y controladores sobre repos temporales, cada QML y `--smoke` con el Python del sistema); capturas reales en Lliphi Claro y Oscuro y con la paleta; `CLAUDE.md`, READMEs y `docs/decisiones.md` §5 al día | `docs/figuras/git-studio-{claro,oscuro,paleta}.png`; `studio/README.md`; `/usr/bin/python3 studio/main.py` |
| 2026-11-01 | Corrección en el servicio y la herramienta (`decisiones.md` §1): `count_uncommitted` y `git_count_uncommitted` cuentan con `--porcelain`; con `--short` el `status.branch=true` del autor añadía la línea de rama y marcaba 23 de 24 repos como «CAMBIOS SIN COMMIT» (hoy: 18 sincronizados · 5 con cambios) | `studio/git_app/services/git_service.py`; `script_git_sync_respos/lib/git_ops.sh` |
| 2026-10-31 | Interfaz renovada con el diseño común de `gui_comun` 1.x (acento naranja): barra lateral con marca, paleta Ctrl+K, avisos, consola, portada «Inicio» (superada por el piloto) | `git log` |
| 2026-10-27 | nace el repo (sesión 9 de la cola de la auditoría posterior): la GUI de la carpeta git/ de gui-suites y las dos herramientas de `scripts-linux`, cada una con su historia; lo común, en `core/py-common/gui_comun` | `docs/decisiones.md` §1; `meta/programa/08-mantenimiento/studios-independientes-2026-10-27.md` |

## En curso

nada en curso

## Por hacer

- 2026-11-02 · dueño: **el autor** · probar la reingeniería en la sesión real con sus repositorios (`/usr/bin/python3
  studio/main.py` tras la fusión): preparar por trozo y por líneas, descartar (va a la papelera si es nuevo), el grafo de
  un repo grande (se cargan 400 commits y «Cargar más»), los lotes previsualizados, los guardados, el cherry-pick y la
  edición de un conflicto. Queda fuera el **rebase interactivo** (recomendación: una pestaña propia con el plan editable
  —reordenar, unir, editar el mensaje— previsualizado y confirmado como escritura; no se empezó sin su visto bueno).

- 2026-11-01 · dueño: **el autor** · **P3, validar el piloto** antes de pasar al resto de la familia (fase 5: Filesystem,
  Dotfiles, Huella, LaTeX, Biblioteca, Quarto, Simuladores, Raphi, Lliphi): rendimiento (análisis de 24 repos sin
  fetch, 2 s; con fetch depende de la red), accesibilidad por teclado (Tab entre paneles, ↑ ↓ en la tabla, Intro,
  Supr, Ctrl+A, atajos del menú, `Accessible.name` en cada control sin texto), Wayland (`/usr/bin/python3 studio/main.py`
  en la sesión real; la ventana se agrupa con su lanzador por `setDesktopFileName`) y comportamiento (ventana estrecha:
  la navegación se pliega y los detalles se abren como hoja con F11). Lo que salga vuelve a `gui-comun` (fase 4, 2.1).
  Decisiones abiertas de `docs/historial/rediseno.md` §8 ya aplicadas: R3 grupos por prefijo de ruta; R4 Ctrl+Alt+I y Ctrl+K; R5
  partió del prototipo y lo común subió a la galería.
- 2026-11-01 · dueño: director · lo que el piloto dejó fuera del diseño (§3.3): «Configurar atajos de teclado…» y
  «Configurar barras de herramientas…» (menú Ajustes) no existen todavía (requieren KXmlGui o un editor propio; en
  2.x con `Acciones`); los anchos de columna no se recuerdan entre sesiones (sí los paneles, los divisores y la
  geometría); la rama de cada fila del historial no abre un detalle del commit (solo la ayuda emergente).
- 2026-10-27 · dueño: el autor · elegir remoto (o dejarlo local) para este repo.
- 2026-11-10 · dueño: **el autor** · `git-cv`, `scripts_for_linux` y `website-achalma` (en `~/Documents`): un `git init` vacío cada uno (HEAD `ref: refs/heads/`, sin objetos), creados a la vez el 2026-11-02 01:00, con solo un README de título (y un AGENTS.md en `website-achalma`); fuera del registro el 2026-11-10. Decidir si se retiran del disco (cambio estructural, regla 4). Revisar los grupos propuestos del registro (Configurar… o Poner en un grupo…). Quedan fuera del registro por su forma los de fuera de `~/Documents` (`~/.dotfiles`, `~/.local/share/koreader-respaldo`). Sigue en él `scripts_for_zotero`, retirado salvo `series_organizer`.
- 2026-10-04 · dueño: el autor · N-08: `studio/git_app/services/config_service.save()` reescribe `repos-config.yml` entero: pierde los comentarios y cada alta desde la GUI deja un cambio en este repo.
- 2026-10-04 · dueño: el autor · N-07 (lo que queda): `users/<usuario>/repos` solo lista los repos públicos (con token habría que consultar `user/repos`; decisión: verificarlo con el token del autor antes de cambiar el modo `all`). El token ya no va en los argumentos de `curl` (2026-11-03); con `-t` sigue en los de `main.sh` (avisa; mejor `GITHUB_TOKEN`).
- 2026-10-04 · dueño: el autor · N-05: `script_git_sync_respos/install.sh` no produce una instalación que funcione (la copia en `~/bin` no encuentra `core/`, solo detecta repos de primer nivel, siempre elige bash y escribe alias en el rc del shell, terreno de `~/.dotfiles`); además es el único fallo que queda en `core/archivos.py validar git-studio` (sin `set -euo pipefail`).
- 2026-10-04 · dueño: el autor · N-09: `repos-config.yml` (`base_directory`) no pasa por `core/env.sh`.
- 2026-10-04 · dueño: el autor · `script_git_download_respos -m single` toma una lista como un solo nombre.
- 2026-10-06 · dueño: el autor · las preferencias guardadas de antes de la ola 4 pueden apuntar a la carpeta de reportes vieja (`scripts-linux/scripts_git_studio/reports`): se cambia en Ajustes › Informes; la nueva por defecto es `studio/reports/` (ignorada).

## Futuro

nada por ahora
