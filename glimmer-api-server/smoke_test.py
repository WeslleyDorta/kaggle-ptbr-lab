#!/usr/bin/env python3
"""Smoke test estatico e CPU local do glimmer-api-server (zero GPU / zero downloads)."""
import http.server
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import threading

HERE = pathlib.Path(__file__).resolve().parent
NB_PATH = HERE / "notebook.ipynb"
META_PATH = HERE / "kernel-metadata.json"
MANIFEST_PATH = HERE / "manifest.json"


def load_code(nb_path: pathlib.Path) -> str:
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    parts = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
    return "\n\n".join(parts)


def main() -> None:
    meta = json.loads(META_PATH.read_text(encoding="utf-8"))
    assert meta["is_private"] is True, "kernel deve ser privado"
    assert meta["enable_gpu"] is True, "enable_gpu deve ser True"
    assert meta["enable_internet"] is True, "enable_internet deve ser True"
    assert meta["code_file"] == "notebook.ipynb"

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    for label, asset in [
        ("llama_bin", manifest["llama_cpp_release"]["bin_asset"]),
        ("llama_cudart", manifest["llama_cpp_release"]["cudart_asset"]),
        ("cloudflared", manifest["cloudflared_release"]["bin_asset"]),
    ]:
        assert asset["url"].startswith("https://"), f"{label} nao HTTPS"
        assert len(asset["sha256"]) == 64, f"{label} sha256 invalido"
        assert int(asset["size"]) > 0, f"{label} size invalido"
    assert len(manifest["model"]["sha256"]) == 64
    assert int(manifest["recipe"]["ctx_size"]) == 16384
    assert manifest["recipe"]["reasoning_effort"] == "low"
    assert manifest["recipe"]["temperature"] == 1.0
    assert manifest["recipe"]["top_p"] == 0.95
    assert manifest["recipe"]["top_k"] == 64
    assert manifest["recipe"]["host"] == "127.0.0.1"
    assert manifest["recipe"]["port"] == 8080

    code = load_code(NB_PATH)
    assert "pip install" not in code, "pip install proibido"
    assert "--api-key-file" in code, "api-key-file obrigatorio"
    assert "--jinja" in code, "--jinja obrigatorio"
    assert "eval(" not in code and "exec(" not in code, "eval/exec proibido"
    assert "verify_file_sha256" in code or "download_verified" in code
    compile(code, str(NB_PATH), "exec")

    # Executa celulas em dry-run para validar helpers localmente
    env_old = os.environ.get("GLIMMER_API_DRY_RUN")
    out_old = os.environ.get("GLIMMER_API_OUT_DIR")
    os.environ["GLIMMER_API_DRY_RUN"] = "1"
    tmp_out = tempfile.TemporaryDirectory()
    os.environ["GLIMMER_API_OUT_DIR"] = tmp_out.name
    ns = {}
    try:
        # smoke test local executa apenas o notebook gerado por build_notebook.py em dry-run
        exec(compile(code, str(NB_PATH), "exec"), ns)
    finally:
        tmp_out.cleanup()
        if env_old is None:
            os.environ.pop("GLIMMER_API_DRY_RUN", None)
        else:
            os.environ["GLIMMER_API_DRY_RUN"] = env_old
        if out_old is None:
            os.environ.pop("GLIMMER_API_OUT_DIR", None)
        else:
            os.environ["GLIMMER_API_OUT_DIR"] = out_old

    # Testa build_server_cmd
    cmd = ns["build_server_cmd"]("/tmp/llama-server", "/tmp/model.gguf", "/tmp/api.key")
    for flag in ["--alias", "--host", "127.0.0.1", "--port", "8080", "--api-key-file", "--jinja", "--reasoning-effort", "low", "--temp", "1.0", "--top-p", "0.95", "--top-k", "64", "-c", "16384", "--no-webui"]:
        assert flag in cmd, f"flag ausente: {flag} em {cmd}"
    assert "--api-key" not in cmd, "usar --api-key-file, nao --api-key na cmdline"

    # Testa parse_trycloudflare_url
    sample = "2026-12-31 INF |  https://foo-bar-123.trycloudflare.com  |"
    assert ns["parse_trycloudflare_url"](sample) == "https://foo-bar-123.trycloudflare.com"
    assert ns["parse_trycloudflare_url"]("sem url aqui") is None

    # Testa wait_server_ready com mock HTTP exigindo Bearer token
    secret = "test-secret-xyz"

    class AuthHandler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            if self.headers.get("Authorization") != f"Bearer {secret}":
                self.send_response(401)
                self.end_headers()
                return
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"data":[{"id":"muse-glimmer-1.5-30b-q4_k"}]}')

        def log_message(self, *args):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 0), AuthHandler)
    port = srv.server_address[1]
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        dt, st_unauth, body = ns["wait_server_ready"](f"http://127.0.0.1:{port}", secret, timeout_s=10)
        assert st_unauth == 401
        assert "muse-glimmer-1.5-30b-q4_k" in body
    finally:
        srv.shutdown()
        srv.server_close()

    # Testa falha se servidor responder 200 sem api-key
    class OpenHandler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"{}")

        def log_message(self, *args):
            pass

    srv2 = http.server.HTTPServer(("127.0.0.1", 0), OpenHandler)
    port2 = srv2.server_address[1]
    th2 = threading.Thread(target=srv2.serve_forever, daemon=True)
    th2.start()
    try:
        failed = False
        try:
            ns["wait_server_ready"](f"http://127.0.0.1:{port2}", secret, timeout_s=10)
        except RuntimeError as e:
            failed = "FALHA SEGURANCA" in str(e)
        assert failed, "wait_server_ready deve falhar quando servidor aceita sem api-key"
    finally:
        srv2.shutdown()
        srv2.server_close()

    print("SMOKE_TEST_GLIMMER_API_ALL_OK")


if __name__ == "__main__":
    main()
