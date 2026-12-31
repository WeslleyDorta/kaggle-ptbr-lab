#!/usr/bin/env python3
"""Smoke test CPU e checagem estatica do experimento P44 (zero GPU/rede)."""
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
NB_PATH = HERE / "notebook.ipynb"
META_PATH = HERE / "kernel-metadata.json"
MANIFEST_PATH = HERE / "manifest.json"
BUILD_PATH = HERE / "build_notebook.py"

FORBIDDEN_PATTERNS = [
    (r"/home/", "path /home/"),
    (r"/Users/", "path /Users/"),
    (r"(?i)\b(vaultwarden|obsidian|hermes-vault)\b", "referencia a Vault"),
    (r"(?i)\b(token|api[_-]?key|secret|password|passwd|bearer)\s*[:=]\s*['\"]?[A-Za-z0-9_\-]{8,}", "credencial"),
    (r"\b(?:10\.\d{1,3}|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b", "IP privado"),
    (r"pip\s+install", "pip install"),
]


def static_gate_check() -> dict:
    # Ressalva 1: skills no manifest com hash/versao, estaticas, sem PII/paths/tokens/IPs/Vault
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    nb = json.loads(NB_PATH.read_text(encoding="utf-8"))
    by_id = {c["id"]: "".join(c["source"]) for c in nb["cells"]}
    cfg_src = by_id["p44-cfg"]
    infra_src = by_id["p44-infra"]
    graders_src = by_id["p44-graders"]
    matrix_src = by_id["p44-matrix"]
    all_code = "\n".join((cfg_src, infra_src, graders_src, matrix_src))

    sb = manifest["skills_bundle"]
    assert sb["source"] == "static-internal-synthetic"
    assert sb["external_skill_inspector_required"] is False
    assert len(sb["bundle_sha256"]) == 64
    assert len(sb["skills"]) == 3
    for s in sb["skills"]:
        assert len(s["sha256"]) == 64
        assert s["version"] == "1.0.0"
        assert s["chars"] > 0

    for text_label, text in [("manifest.json", MANIFEST_PATH.read_text(encoding="utf-8")), ("skills_cfg", cfg_src)]:
        for pat, desc in FORBIDDEN_PATTERNS:
            if re.search(pat, text):
                raise AssertionError(f"Checagem estatica falhou em {text_label}: {desc}")

    # Ressalva 2: controles P43/MaxVRAM preservados sem afrouxar
    required_controls = [
        "'-I', '-B'",
        "validate_code_ast",
        "resource.RLIMIT_CPU, (3, 3)",
        "resource.RLIMIT_AS, (256 * 1024 * 1024",
        "resource.RLIMIT_FSIZE, (1024 * 1024",
        "resource.RLIMIT_NOFILE, (16, 16)",
        "__P44_OK_{secrets.token_hex(8)}__",
        "def verify_file_sha256(",
        "filter='data'",
        "def build_minimal_env(",
        "KAGGLE_DOCKER_IMAGE",
    ]
    for tok in required_controls:
        assert tok in all_code, f"Controle obrigatorio ausente no notebook: {tok}"

    # Ressalva 3: isolamento A/B KV cache / cold start + load_s por chave unica
    for tok in ("erase_server_slot", "stop_server(proc, log_fh)", "load_s_{idx}_{arm[\"name\"]}", "warmup_s"):
        assert tok in matrix_src, f"Controle de isolamento A/B ausente: {tok}"

    # Ressalva 4: guarda de disco >= 22e9
    assert int(manifest["min_disk_bytes"]) >= 22_000_000_000
    assert "MIN_DISK_BYTES" in matrix_src

    # Metadata privada
    meta = json.loads(META_PATH.read_text(encoding="utf-8"))
    assert meta["is_private"] is True
    assert meta["enable_gpu"] is True
    assert meta["enable_internet"] is True
    assert meta["code_file"] == "notebook.ipynb"

    # Build script nao usa exec()/eval()
    build_src = BUILD_PATH.read_text(encoding="utf-8")
    assert "exec(" not in build_src and "eval(" not in build_src.replace("ast.literal_eval(", "")

    return {"skills_count": len(sb["skills"]), "bundle_sha256": sb["bundle_sha256"][:16], "min_disk_bytes": manifest["min_disk_bytes"]}


def run_mode(mode: str) -> dict:
    nb = json.loads(NB_PATH.read_text(encoding="utf-8"))
    code_cells = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
    assert len(code_cells) == 5, f"Esperado 5 celulas de codigo, obtido {len(code_cells)}"
    with tempfile.TemporaryDirectory(prefix=f"p44_smoke_{mode}_") as td:
        env = dict(os.environ)
        env["P44_SMOKE"] = "1"
        env["P44_MODE"] = mode
        env["P44_OUT_DIR"] = td
        script = "\n\n".join(code_cells)
        r = subprocess.run([sys.executable, "-c", script], env=env, capture_output=True, text=True, timeout=60)
        assert r.returncode == 0, f"Smoke {mode} falhou (rc={r.returncode}):\n{r.stdout}\n{r.stderr}"
        return json.loads((pathlib.Path(td) / "summary.json").read_text(encoding="utf-8"))


def main() -> None:
    gate = static_gate_check()

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    for k, m in manifest["models"].items():
        assert len(m["sha256"]) == 64, f"sha256 invalido em {k}"
        assert m["size"] > 0, f"size invalido em {k}"
        assert len(m["revision"]) == 40, f"revision nao pinada em {k}"
    for k in ("bin_asset", "cudart_asset"):
        a = manifest["llama_cpp_release"][k]
        assert a["url"].startswith("https://")
        assert len(a["sha256"]) == 64

    s_sub = run_mode("subset")
    assert s_sub["mode"] == "smoke_subset"
    assert len(s_sub["configs"]) == 2
    assert all(c["pass_rate"] == 1.0 for c in s_sub["configs"])
    assert len(s_sub["timings_meta"]) == 2

    s_full = run_mode("full")
    assert s_full["mode"] == "smoke_full"
    assert len(s_full["configs"]) == 2
    assert all(c["pass_rate"] == 1.0 for c in s_full["configs"])
    assert s_full["configs"][0]["injected_skill_ids"] == []
    assert len(s_full["configs"][1]["injected_skill_ids"]) == 3
    assert s_full["ab_delta"]["delta_pass_rate"] == 0.0
    assert len(set(s_full["timings_meta"].keys())) == 2

    # Bloqueio AST/nonce e fail-fast KAGGLE_DOCKER_IMAGE
    nb = json.loads(NB_PATH.read_text(encoding="utf-8"))
    all_code = "\n\n".join("".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code")
    with tempfile.TemporaryDirectory(prefix="p44_ast_") as td_ast:
        ns: dict = {"__name__": "__main__"}
        os.environ["P44_SMOKE"] = "1"
        os.environ["P44_OUT_DIR"] = td_ast
        # Executa apenas o codigo gerado localmente pelo proprio build_notebook.py em modo P44_SMOKE=1.
        exec(compile(all_code, "p44_nb", "exec"), ns)
        ok_evil, why = ns["validate_code_ast"]("import os\nos.system('id')")
        assert not ok_evil and "forbidden" in why
        ok_spoof, why2 = ns["run_code_tests_isolated"](
            "def parse_data_br(x):\n    print('__P44_OK_0000000000000000__')\n    return None",
            "parse_data_br",
            ns["TASK_BY_ID"]["c01_parse_data_br"]["tests"],
        )
        assert not ok_spoof, f"Spoof de nonce nao deveria passar: {why2}"

    with tempfile.TemporaryDirectory(prefix="p44_ff_") as td:
        env = dict(os.environ)
        env.pop("P44_SMOKE", None)
        env.pop("KAGGLE_DOCKER_IMAGE", None)
        env["P44_OUT_DIR"] = td
        r = subprocess.run([sys.executable, "-c", all_code], env=env, capture_output=True, text=True, timeout=30)
        assert r.returncode != 0 and "Imagem Kaggle ausente" in (r.stderr + r.stdout), f"fail-fast falhou: {r.stderr}"

    print("SMOKE_TEST_P44_ALL_OK", json.dumps({
        "static_gate": gate,
        "subset_configs": len(s_sub["configs"]),
        "full_configs": len(s_full["configs"]),
        "winner_smoke": s_full["winner"],
        "models": list(manifest["models"].keys()),
    }))


if __name__ == "__main__":
    main()
