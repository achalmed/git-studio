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

**Git Studio** es una aplicación de escritorio (QML + Kirigami sobre `gui-comun` 2.x, con el Python y el Qt del
sistema) para ver el estado de los repos de su registro de un vistazo, sincronizarlos (pull → commit → push), confirmar,
clonar desde GitHub y generar informes; es el piloto de la arquitectura QML de la familia de studios
(`docs/historial/rediseno.md`). Su lógica vive aquí mismo, en dos herramientas de terminal que siguen funcionando por su cuenta:

| carpeta | qué es | simulación |
|---|---|---|
| `studio/` | la GUI (`main.py`, paquete `git_app`); su manual es `studio/README.md` | «solo verificar» en Sincronizar y «simular» en Clonar |
| `script_git_sync_respos/` | `sync.sh` (pull, commit y push de los repos habilitados) y `status.sh`; dueña de `repos-config.yml` | `sync.sh --check` |
| `script_git_download_respos/` | clonado de los repos de un usuario de GitHub | `-n` |

`repos-config.yml` es el registro que comparten la GUI, `sync.sh` y `status.sh`: un inventario propio, escrito a
mano, paralelo a `meta/workspace.yml` (el manifiesto del workspace). Lo común de los studios (la ventana de trabajo y
sus paneles, las acciones, las tareas, la consola, los modelos, rutas por `core/env.sh`) no se copia: es el paquete
`gui_comun` del repo `gui-comun` (2.x), que el paquete `git_app` encuentra subiendo carpetas o instalado con pip.

Nació el 2026-10-27 de la carpeta git/ de gui-suites (la GUI) y de `scripts-linux` (las dos herramientas), cada parte con su
historia (`docs/decisiones.md` §1). Es **público** desde el 06/12/2026 en `github.com/achalmed/git-studio`;
el workspace conserva además su copia en bundles (`meta/respaldos`).

![El historial: el grafo de ramas y el detalle del commit](docs/figuras/git-studio-historial-oscuro.png)

![Cambios: las diferencias lado a lado antes de confirmar](docs/figuras/git-studio-cambios-claro.png)

![Conflictos: las dos versiones y el resultado](docs/figuras/git-studio-conflictos-oscuro.png)

![Descubrir: los repositorios del equipo y su estado](docs/figuras/git-studio-descubrir-claro.png)

Todas las capturas del proyecto, en [docs/capturas.md](docs/capturas.md).

## Uso

```bash
sudo apt install python3-pyside6.qtquick python3-pyside6.qtquickcontrols2 qml6-module-org-kde-kirigami \
     qml6-module-org-kde-kirigamiaddons-formcard qml6-module-org-kde-desktop qml6-module-org-kde-syntaxhighlighting   # ver requirements.txt
/usr/bin/python3 studio/main.py                        # la GUI; --smoke la abre y la cierra; ./install.sh pone el lanzador
script_git_sync_respos/status.sh                       # estado de los repos del registro
script_git_sync_respos/sync.sh --check                 # qué sincronizaría, sin tocar nada
script_git_download_respos/main.sh -u <usuario> -m list -n
tests/run.sh                                           # pruebas (GUI sin pantalla y simulación)
```

## Estructura

| carpeta / archivo | qué es | dueño / generador |
|---|---|---|
| `studio/` | Git Studio: `main.py`, `git_app/` (`aplicacion.py`, `controladores/`, `modelos/`, `services/`, `qml/`, `recursos/`), `suite.yml`, README | a mano; `reports/` ignorado |
| `script_git_sync_respos/`, `script_git_download_respos/` | suites de terminal (patrón `main` + `config` + `lib`, `suite.yml`, README) | a mano |
| `tests/` | pytest: modelos y controladores sobre repos temporales, cada QML y la GUI sin pantalla con `/usr/bin/python3`, cada herramienta en simulación sobre un `HOME` temporal | a mano |
| `docs/decisiones.md` · `docs/reingenieria.md` · `docs/historial/rediseno.md` | por qué el repo es así · la arquitectura del studio desde el 2026-11-02 (cliente de Git: grafo, diferencias, lotes previsualizados) · el diseño anterior (2026-11-01); capturas en `docs/figuras/` (las de antes, en `docs/figuras/antes/`) | a mano |
| `requirements.txt` | los paquetes del sistema (PySide6 y Kirigami de apt) y `gui-comun` | a mano |

## Límite honesto

- **Los servicios de la GUI son ports, no los mismos módulos**: un cambio de comportamiento se hace en la
  herramienta y en el servicio de `studio/git_app/services/` que la porta. Hoy divergen en un punto: la GUI ve los
  archivos nuevos sin seguimiento y `sync.sh` no (`estado.md` §Por hacer).
- **El registro no es el del workspace**: no coincide con `meta/workspace.yml` ni se genera desde él.
- Las demás limitaciones, en `studio/README.md` y en el README de cada herramienta.

## Licencia

[MIT](LICENSE).
