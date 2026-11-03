"""test_registro_y_token.py — defectos N-xx arreglados el 2026-11-03, con las dos implementaciones a la vez:

- N-03: un comentario en la misma línea de `repos-config.yml` ya no rompe la entrada (ni en `lib/config.sh` ni en
  `config_service.py`), y un valor entre comillas conserva su `#`;
- N-07: el token de GitHub ya no viaja en los argumentos de `curl` (se veía en `ps`): va por su entrada estándar.
  Un `curl` falso en el PATH anota sus argumentos y su entrada y llama al de verdad, contra un servidor local que
  comprueba la cabecera. Sin red.
"""

from __future__ import annotations

import http.server
import json
import os
import shutil
import subprocess
import threading
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]

REGISTRO = """base_directory: ~/repos   # la raíz
repositories:
  - name: docencia/contenido            # M6: submódulo
    branch: main   # la de siempre
    enabled: false # apagado
  - name: tesis
default_commit_message: "fix #12: guardado"   # con almohadilla dentro
"""


def test_comentarios_en_linea_del_registro_bash_y_python(tmp_path):
    archivo = tmp_path / "repos-config.yml"
    archivo.write_text(REGISTRO, encoding="utf-8")
    r = subprocess.run(["bash", "-c", 'source "$1"; _config_parse_base_dir "$2"; _config_parse_default_msg "$2"; _config_parse_repos "$2"',
                        "_", str(REPO / "script_git_sync_respos" / "lib" / "config.sh"), str(archivo)],
                       capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    assert r.stdout.splitlines() == ["~/repos", "fix #12: guardado", "docencia/contenido|main|false", "tesis|main|true"]
    from git_app.services.config_service import ConfigService
    c = ConfigService(archivo).load()
    assert c.base_dir == os.path.expanduser("~/repos") and c.default_commit_message == "fix #12: guardado"
    assert [(x.name, x.branch, x.enabled) for x in c.repos] == [("docencia/contenido", "main", False), ("tesis", "main", True)]


@pytest.mark.skipif(not (shutil.which("curl") and shutil.which("jq")), reason="sin curl o jq")
def test_el_token_no_va_en_los_argumentos_de_curl(tmp_path):
    recibidas = []

    class Api(http.server.BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            recibidas.append(self.headers.get("Authorization", ""))
            cuerpo = json.dumps([{"name": "uno", "fork": False}] if "&page=1&" in self.path else []).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(cuerpo)

        def log_message(self, *a):
            pass

    servidor = http.server.HTTPServer(("127.0.0.1", 0), Api)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    anotado = tmp_path / "curl.txt"
    (bin_ / "curl").write_text(f'#!/usr/bin/env bash\nentrada=$(cat)\nprintf "ARGS %s\\n" "$*" >> "{anotado}"\n'
                               f'printf "%s" "$entrada" | {shutil.which("curl")} "$@"\n', encoding="utf-8")
    (bin_ / "curl").chmod(0o755)
    secreto = "ghp_" + "x" * 8 + "PRUEBA"                     # armado al vuelo: ningún secreto escrito entero
    guion = ('source "$1"; GITHUB_API_URL="$2"; GITHUB_API_PER_PAGE=100; OPT_GH_USER=alguien; OPT_GH_TOKEN="$3"; '
             'log_error() { echo "$*" >&2; }; fetch_all_repos')
    r = subprocess.run(["bash", "-c", guion, "_", str(REPO / "script_git_download_respos" / "lib" / "github_api.sh"),
                        f"http://127.0.0.1:{servidor.server_port}", secreto],
                       capture_output=True, text=True, timeout=60, env=dict(os.environ, PATH=f"{bin_}:{os.environ['PATH']}"))
    servidor.shutdown()
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == "uno|false"
    assert recibidas and all(h == f"Bearer {secreto}" for h in recibidas)       # la cabecera llegó
    assert secreto not in anotado.read_text(encoding="utf-8")                    # y no estuvo en los argumentos
