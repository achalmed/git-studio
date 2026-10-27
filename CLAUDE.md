---
tipo: guia_ia
estado: activo
---
# CLAUDE.md — git-studio

Guía para el asistente. Rige la del raíz (`~/Documents/CLAUDE.md`); aquí solo lo propio. `AGENTS.md` es un enlace
a este archivo. Léase antes: `estado.md`, `README.md` y el README de lo que se toque (`studio/README.md` o el de
la herramienta).

## Reglas que no se negocian

- **La GUI y su lógica viven juntas.** `studio/` es la GUI; `script_git_sync_respos/` y `script_git_download_respos/`
  son suites de terminal autónomas (patrón `main` + `config` + `lib`, `suite.yml`, README). La GUI las encuentra
  por la raíz de este repo (`studio/git_app/utils/paths.py`, `BACKENDS`): si una se mueve, se toca ahí y nada más.
- **Los servicios portan, no envuelven** (`docs/decisiones.md` §1): un cambio de comportamiento se hace en la
  herramienta y en su servicio de `studio/git_app/services/`, en el mismo commit.
- **`script_git_sync_respos/repos-config.yml` es uno solo**: lo leen `sync.sh`, `status.sh` y la GUI, que lo
  reescribe entero al guardar. No se copia ni se crea otro, y no se presenta como registro de repos del workspace.
- **Lo común de los studios es de `core`** (`core/py-common/gui_comun`): workers, consola, historial, formato, tema,
  iconos, cargador de `.ui` y base de ajustes. Un arreglo ahí se hace en `core` y lo prueban los tres studios;
  aquí quedan solo las fachadas finas de `studio/git_app/utils/`.
- **Toda escritura pasa por `studio/git_app/services/`**; lo largo corre en un worker (`QThread`) con progreso y
  cancelación. Las vistas `.ui` se cargan con `QUiLoader` (sin compilar).
- Repo **privado y sin remoto**: el autor decide si se publica; nunca se añade un remoto ni se empuja sin él.

## Cómo se verifica un cambio

```bash
# desde ~/Documents/git-studio
tests/run.sh                                   # GUI sin pantalla (QSettings en temporal) y simulación de las herramientas
QT_QPA_PLATFORM=offscreen python3 studio/main.py --smoke
bash -n script_git_sync_respos/sync.sh script_git_download_respos/main.sh
# desde ~/Documents
python3 core/archivos.py validar git-studio
python3 core/suites.py validar
```

Con RAM limitada, la GUI se abre solo con `QT_QPA_PLATFORM=offscreen`; pytest nunca en `/tmp`.
