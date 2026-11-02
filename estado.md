---
tipo: estado
estado: activo
actualizado: 2026-11-01
---
# estado.md — git-studio (privado y sin remoto)

Lo primero que se lee y lo último que se escribe en cada sesión (regla 10 de la guía raíz). Lo pendiente, aquí, en
§Por hacer, con fecha y dueño.

## Hecho

| fecha | qué | dónde se ve |
|---|---|---|
| 2026-10-31 | **Interfaz renovada** con el diseño común de `gui_comun` (acento naranja): barra lateral plegable con marca, paleta Ctrl+K, avisos, consola oculta que avisa al terminar, portada «Inicio» con cifras del registro y del último análisis; las hojas `.qss`, retiradas | `studio/README.md` §Uso; `python3 -m pytest -q tests` |
| 2026-10-27 | nace el repo (sesión 9 de la cola de la auditoría posterior): la GUI de la carpeta git/ de gui-suites y las dos herramientas de `scripts-linux`, cada una con su historia; lo común, en `core/py-common/gui_comun` | `docs/decisiones.md` §1; `meta/programa/08-mantenimiento/studios-independientes-2026-10-27.md`; `tests/run.sh` (7) |

## En curso

nada en curso

## Por hacer

- 2026-11-01 · dueño: **el autor** · aprobar el rediseño de Git Studio como espacio de trabajo (`docs/rediseno.md`
  §8, R1–R5: una sola ventana, tabla densa, panel de detalles, consola inferior, sin marca dentro; prototipo QML +
  Kirigami capturado en `docs/figuras/`). Es el piloto de la arquitectura QML de la familia
  (`~/Documents/gui-comun/docs/arquitectura-qml-kirigami.md`). Hasta entonces no se toca `studio/`.
- 2026-11-01 · dueño: director · `CLAUDE.md` y `docs/decisiones.md` citan `core/py-common/gui_comun`, que desde el
  2026-10-31 es el repo `gui-comun` (RQ-DOC-06 en el validador); se corrige con la migración del piloto.
- 2026-10-27 · dueño: el autor · elegir remoto (o dejarlo local) para este repo.
- 2026-10-04 · dueño: el autor · ¿se genera `repos-config.yml` desde `meta/workspace.yml` o se acepta como registro propio? Hoy es un inventario a mano que no recoge buena parte de los repos del workspace e incluye uno retirado (`scripts_for_zotero`).
- 2026-10-04 · dueño: el autor · N-03: un comentario en la misma línea rompe una entrada (`docencia/contenido`): ni el `awk` de `script_git_sync_respos/lib/config.sh` ni `studio/git_app/services/config_service.py` lo quitan, y ese repo no se encuentra en `sync.sh`, `status.sh` ni la GUI.
- 2026-10-04 · dueño: el autor · N-08: `studio/git_app/services/config_service.save()` reescribe `repos-config.yml` entero: pierde los comentarios y cada alta desde la GUI deja un cambio en este repo.
- 2026-10-04 · dueño: el autor · N-06: `sync.sh` no ve archivos nuevos sin seguimiento (`lib/git_ops.sh` usa `git diff-index HEAD`); la GUI (`git_service.py`, `git status --porcelain`) sí: las dos implementaciones divergen.
- 2026-10-04 · dueño: el autor · N-07: `script_git_download_respos/lib/github_api.sh` y `studio/git_app/services/github_service.py` consultan `users/<usuario>/repos`, que solo lista repos públicos; `-t` deja el token visible en `ps`.
- 2026-10-04 · dueño: el autor · N-13: `--init-config` no existe, y el mensaje de `script_git_sync_respos/lib/config.sh` lo aconseja.
- 2026-10-04 · dueño: el autor · N-05: `script_git_sync_respos/install.sh` no produce una instalación que funcione (la copia en `~/bin` no encuentra `core/`, solo detecta repos de primer nivel, siempre elige bash y escribe alias en el rc del shell, terreno de `~/.dotfiles`).
- 2026-10-04 · dueño: el autor · N-09: `repos-config.yml` (`base_directory`) no pasa por `core/env.sh`.
- 2026-10-04 · dueño: el autor · `script_git_sync_respos/lib/git_ops.sh` y `studio/git_app/services/git_service.py` exigen que `.git` sea una carpeta (un worktree o un submódulo con el gitdir fuera se rechaza); `script_git_download_respos -m single` toma una lista como un solo nombre.
- 2026-10-06 · dueño: el autor · las preferencias guardadas de antes de la ola 4 pueden apuntar a la carpeta de reportes vieja (`scripts-linux/scripts_git_studio/reports`): se cambia en Preferencias; la nueva por defecto es `studio/reports/` (ignorada).

## Futuro

nada por ahora
