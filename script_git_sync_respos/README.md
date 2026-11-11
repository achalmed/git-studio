---
tipo: readme
estado: activo
---
# script_git_sync_respos/ — sincronización (pull, commit, push) y estado de los repos del registro de Git Studio

<!-- suite:inicio -->
**Suite `git_sync_respos`** · objetivo *sistema* · estado *activo* · - · interfaz cli

Sincroniza (pull, add, commit, push) y reporta el estado de los repos del workspace listados en repos-config.yml, el registro que comparte con Git Studio.

- Escribe en: git · simula por defecto: no
- Entrada: repos-config.yml (base_directory y lista de repos habilitados)
- Depende de: bash >= 4, git
- Nota: Backend de Git Studio (páginas Sincronizar, Repositorios y Reportes); sigue siendo utilizable desde la terminal. Sin main.sh a propósito, dos entradas (sync.sh y status.sh) y config en lib/config.sh; repos-config.yml es el registro de repos que comparte con la GUI.

Comandos:

```bash
sync.sh --check
sync.sh -m "mensaje" -r "repo1,repo2"
status.sh --days 30
sync.sh --help
```

<sub>Bloque generado desde `suite.yml` por `core/suites.py generar` (2026-10-04); no se edita a mano.</sub>
<!-- suite:fin -->

## Qué es

Dos entradas de terminal sobre los repos que lista `repos-config.yml`, el inventario propio de Git Studio:

- **`sync.sh`** recorre los repos habilitados (o los que se le pidan con `-r`) y en cada uno hace `git pull`,
  detecta cambios, y si los hay `git add -A`, `git commit -m` y `git push`. Si el `pull` falla (ramas
  divergentes, conflictos) marca ese repo como error y sigue con el siguiente; no intenta fusionar. No hace
  `checkout`: si la rama activa no es la del registro, lo avisa y sigue en la activa.
- **`status.sh`** hace `git fetch` en cada repo habilitado y muestra el resumen global, la tabla de estado
  (cambios sin commit, commits sin push, commits remotos, divergencia), los repos que necesitan atención,
  la leyenda, las acciones sugeridas y la actividad de los últimos días. Limpia la pantalla al empezar.

Qué escribe: solo en los repos (commits y push) y solo `sync.sh`. Ninguno escribe registro en disco: la salida
va a la terminal. `status.sh` no modifica nada salvo las referencias remotas que actualiza `git fetch`.

No simula por defecto. `sync.sh --check` es la vista previa: no hace `pull`, `commit` ni `push`, muestra los
cambios pendientes y, si no hay cambios locales, hace `fetch` y avisa de los commits remotos pendientes.

Es el backend de las páginas Sincronizar, Repositorios y Reportes de Git Studio, que lo portan a
`studio/git_app/services/` y comparten con él este mismo `repos-config.yml`.

## Uso

```bash
./status.sh                                   # estado de todos los repos habilitados
./status.sh --days 30                         # con la actividad del último mes
./status.sh --descubrir                       # los repos del directorio base que no están en el registro
./sync.sh --check                             # vista previa: qué se sincronizaría
./sync.sh -m "docs: actualizar índices"       # sincroniza todos los habilitados
./sync.sh -r "web,web/_pubs/axiomata" -m "docs: tema común"
./sync.sh -n -m "docs: cambio rápido"         # sin pull previo
./sync.sh --config "<otro registro>.yml" --check
```

`sync.sh`:

| opción | qué hace | por defecto |
|---|---|---|
| `-m`, `--message "texto"` | mensaje de commit | `default_commit_message` del registro |
| `-r`, `--repos "a,b"` | solo esos repos, por su `name` exacto; también los que tienen `enabled: false` | todos los habilitados |
| `-c`, `--check` | vista previa, sin pull, commit ni push | no |
| `-n`, `--no-pull` | no hace `git pull` antes de commitear | no |
| `-v`, `--verbose` | muestra la salida completa de git | no |
| `--config RUTA` | otro archivo de registro | `repos-config.yml` de esta carpeta |
| `-h`, `--help` | ayuda | — |

`status.sh`:

| opción | qué hace | por defecto |
|---|---|---|
| `--days N` | días de actividad reciente | `7` |
| `--descubrir` | lista los repos del directorio base que no están en el registro (no escribe nada) | no |
| `--config RUTA` | otro archivo de registro | `repos-config.yml` de esta carpeta |
| `-h`, `--help` | ayuda | — |

Salida: `sync.sh` termina con `1` si algún repo dio error o no hay repos que procesar; `status.sh`, con `1` si
no hay repos habilitados.

Requisitos: bash ≥ 4 (usa `mapfile`), `git`, y el logger común del workspace (`core/shell-lib/logger.sh`, en
su raíz), que `lib/logging.sh` busca subiendo carpetas.

### El registro

```yaml
base_directory: ~/Documents

repositories:

  - name: web/_pubs/axiomata
    branch: main
    enabled: true

  - name: web
    branch: main
    enabled: false

default_commit_message: "update: sincronización automática de contenidos"
```

`name` es la ruta del repo relativa a `base_directory` (que admite `~` al principio) y puede llevar espacios
sin comillas. El parser no es YAML: `- name:` va con exactamente dos espacios delante, `branch:` y `enabled:`
con cuatro; sin comillas, anclas, listas en línea ni anidación; los comentarios solo en líneas propias, **nunca
detrás de una entrada** (pasan a formar parte del nombre). `enabled: false` aparta el repo sin borrarlo.
Una entrada sin `branch` o sin `enabled` toma `main` y `true`. Una entrada puede llevar además `    group: Nombre`
(cuatro espacios; 2026-11-10): el grupo en el panel de Git Studio. Los scripts lo ignoran; sin él, Git Studio agrupa
por la carpeta (`web/_pubs`) o en «(raíz)».

**Lo que falta en el registro** (2026-11-10): `status.sh --descubrir` (y, en Git Studio, «Buscar repositorios sin
registrar…», Ctrl+Alt+N, con el aviso del panel) recorre `base_directory` hasta tres niveles y lista las carpetas con
`.git` que no están en él, con la rama que se registraría (`main` o `master` si existen; si no, la actual) y su
estado. No entra en carpetas ocultas (`.git`, `.worktrees`, `.quarto`…) ni en `node_modules`, `_site`, `_freeze`,
`site_libs`, `__pycache__` o `venv`; no sigue enlaces simbólicos; omite los worktrees (`.git` hacia `…/worktrees/…`)
y marca los submódulos (`…/modules/…`); un `.git` cuyo HEAD no resuelve sale como dañado. La función es
`config_discover` de `lib/config.sh`, la misma regla que `descubrir()` de `studio/git_app/services/config_service.py`
(`tests/test_descubrir.py` comprueba que den lo mismo). La terminal solo lista; el alta, desde la GUI (marcando) o a
mano. Un repo fuera de `base_directory` (como `~/.dotfiles`) no cabe en el registro.

## Estructura

| archivo | qué hace |
|---|---|
| `sync.sh` | entrada de sincronización: opciones, filtro de repos, bucle y resumen |
| `status.sh` | entrada del reporte de estado |
| `repos-config.yml` | el registro: `base_directory`, repos y mensaje de commit por defecto |
| `lib/config.sh` | parser del registro (`grep`, `sed` y `awk`) y filtro de repos habilitados o pedidos |
| `lib/git_ops.sh` | envoltorios de los comandos git (cambios, ahead/behind, pull, add, commit, push) |
| `lib/sync_engine.sh` | proceso de un repo: validaciones, pull, cambios, commit y push |
| `lib/status_reporter.sh` | estado por repo, tabla, atención, sugerencias y actividad |
| `lib/logging.sh` | envoltorio del logger común con cabeceras y resumen propios |
| `install.sh` | instalador interactivo en otra carpeta; no funciona (ver Límite honesto) |
| `suite.yml` | manifiesto de la suite (genera el bloque de arriba) |

## Límite honesto

- **`repos-config.yml` no es el registro del workspace**: es el inventario propio de Git Studio, paralelo al
  manifiesto del workspace (`meta/workspace.yml`, fuera de este repo), y no se genera desde él: lo que hay en el
  disco y falta se descubre (`--descubrir`, arriba) y se registra a elección (decisión del autor, 2026-11-10). Lo
  leen `sync.sh`, `status.sh` y la GUI, y la GUI lo reescribe entero al añadir, descubrir o registrar uno clonado,
  perdiendo los comentarios (N-08 en `estado.md`).
- **Un comentario va con un espacio antes** (« # …»): así se separa del valor; sin espacio («main#x») es parte de
  él. Un valor entre comillas se toma entero.
- **`git add -A` sube todo** lo que el `.gitignore` de cada repo no excluya, con un solo mensaje para todos los
  repos.
- **Sin red, los contadores de commits remotos quedan en 0** y el repo puede salir «SINCRONIZADO»; también sin
  upstream configurado.
- **`install.sh` no es una vía de uso.** La copia que deja en ~/bin/git-sync no arranca, porque `lib/logging.sh`
  no encuentra `core/` fuera del workspace; además solo detecta repos de primer nivel de la carpeta base y
  escribe alias en `~/.bashrc`. Se usa desde esta carpeta (ver `estado.md` §Por hacer).
- **No hay automatización en el repo**: ni unidad systemd ni entrada de cron; si se programa, hay que dar rutas
  absolutas y tener en cuenta que `sync.sh` hace push sin pedir confirmación.
