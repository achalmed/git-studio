---
tipo: readme
estado: activo
---
# git-studio/ — Git Studio y sus dos herramientas de terminal: estado, sincronización y clonado de repos

<!-- suites:inicio -->
Suites de esta carpeta (3); índice global en `meta/INDICE_SCRIPTS.md`. Patrón: M main · C config · L lib.

| Suite | Carpeta | Objetivo | Escribe en | Simula | Timer | Estado | Patrón |
|---|---|---|---|---|---|---|---|
| `git_download_respos` | [git-studio/script_git_download_respos](script_git_download_respos/) | sistema | git | no |  | activo | `MCL` |
| `git_sync_respos` | [git-studio/script_git_sync_respos](script_git_sync_respos/) | sistema | git | no |  | activo | `··L` |
| `git_studio` | [git-studio/studio](studio/) | sistema | git | no |  | activo | `M··` |

<sub>Bloque generado desde los `suite.yml` por `core/suites.py generar` (2026-10-27); no se edita a mano.</sub>
<!-- suites:fin -->

## Qué es

**Git Studio** es una aplicación de escritorio (PySide6) para ver el estado de los repos de su registro,
sincronizarlos (pull → commit → push) y clonar desde GitHub. Su lógica vive aquí mismo, en dos herramientas de
terminal que siguen funcionando por su cuenta:

| carpeta | qué es | simulación |
|---|---|---|
| `studio/` | la GUI (`main.py`, paquete `git_app`); su manual es `studio/README.md` | «solo verificar» y «dry-run» en sus páginas |
| `script_git_sync_respos/` | `sync.sh` (pull, commit y push de los repos habilitados) y `status.sh`; dueña de `repos-config.yml` | `sync.sh --check` |
| `script_git_download_respos/` | clonado de los repos de un usuario de GitHub | `-n` |

`repos-config.yml` es el registro que comparten la GUI, `sync.sh` y `status.sh`: un inventario propio, escrito a
mano, paralelo a `meta/workspace.yml` (el manifiesto del workspace). Lo común de los studios (workers, consola,
tema, ajustes, cargador de `.ui`, rutas por `core/env.sh`) no se copia: es el paquete `gui_comun` de
`core/py-common/`, que el paquete `git_app` encuentra subiendo carpetas hasta `core/`.

Nació el 2026-10-27 de la carpeta git/ de gui-suites (la GUI) y de `scripts-linux` (las dos herramientas), cada parte con su
historia (`docs/decisiones.md` §1). Es **privado y sin remoto** hasta que el autor decida publicarlo; su copia es la
del workspace (bundles de `meta/respaldos`).

## Uso

```bash
pip install -r requirements.txt
python3 studio/main.py                                 # la GUI; --smoke la abre y la cierra
script_git_sync_respos/status.sh                       # estado de los repos del registro
script_git_sync_respos/sync.sh --check                 # qué sincronizaría, sin tocar nada
script_git_download_respos/main.sh -u <usuario> -m list -n
tests/run.sh                                           # pruebas (GUI sin pantalla y simulación)
```

## Estructura

| carpeta / archivo | qué es | dueño / generador |
|---|---|---|
| `studio/` | Git Studio: `main.py`, `git_app/`, `resources/`, `suite.yml`, README | a mano; `reports/` ignorado |
| `script_git_sync_respos/`, `script_git_download_respos/` | suites de terminal (patrón `main` + `config` + `lib`, `suite.yml`, README) | a mano |
| `tests/` | pytest: la GUI sin pantalla y cada herramienta en simulación sobre un `HOME` temporal | a mano |
| `docs/decisiones.md` | por qué el repo es así | a mano |
| `requirements.txt` | PySide6 | a mano |

## Límite honesto

- **Los servicios de la GUI son ports, no los mismos módulos**: un cambio de comportamiento se hace en la
  herramienta y en el servicio de `studio/git_app/services/` que la porta. Hoy divergen en un punto: la GUI ve los
  archivos nuevos sin seguimiento y `sync.sh` no (`estado.md` §Por hacer).
- **El registro no es el del workspace**: no coincide con `meta/workspace.yml` ni se genera desde él.
- Las demás limitaciones, en `studio/README.md` y en el README de cada herramienta.
