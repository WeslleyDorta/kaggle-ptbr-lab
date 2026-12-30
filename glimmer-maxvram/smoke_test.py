#!/usr/bin/env python3
"""Smoke test CPU do experimento Glimmer 1.5 MaxVRAM (zero GPU/rede)."""
import json
import os
import pathlib
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
NB_PATH = HERE / "notebook.ipynb"
META_PATH = HERE / "kernel-metadata.json"
MANIFEST_PATH = HERE / "manifest.json"


def run_mode(mode: str) -> dict:
    nb = json.loads(NB_PATH.read_text(encoding="utf-8"))
    code_cells = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
    assert len(code_cells) == 5, f"Esperado 5 celulas de codigo, obtido {len(code_cells)}"
    with tempfile.TemporaryDirectory(prefix=f"gmax_smoke_{mode}_") as td:
        env = dict(os.environ)
        env["GMAX_SMOKE"] = "1"
        env["GMAX_MODE"] = mode
        env["GMAX_OUT_DIR"] = td
        script = "\n\n".join(code_cells)
        r = subprocess.run([sys.executable, "-c", script], env=env, capture_output=True, text=True, timeout=60)
        assert r.returncode == 0, f"Smoke {mode} falhou (rc={r.returncode}):\n{r.stdout}\n{r.stderr}"
        summary = json.loads((pathlib.Path(td) / "summary.json").read_text(encoding="utf-8"))
        return summary


def main() -> None:
    meta = json.loads(META_PATH.read_text(encoding="utf-8"))
    assert meta["is_private"] is True, "kernel precisa ser privado"
    assert meta["enable_gpu"] is True
    assert meta["enable_internet"] is True
    assert meta["code_file"] == "notebook.ipynb"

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

    s_full = run_mode("full")
    assert s_full["mode"] == "smoke_full"
    assert len(s_full["configs"]) == 3
    assert all(c["pass_rate"] == 1.0 for c in s_full["configs"])
    assert s_full["context_probes"][0]["ok"] is True

    # Verifica fail-fast da imagem Docker ausente/divergente e bloqueio de AST/nonce
    nb = json.loads(NB_PATH.read_text(encoding="utf-8"))
    all_code = "\n\n".join("".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code")
    with tempfile.TemporaryDirectory(prefix="gmax_ast_") as td_ast:
        ns = {"__name__": "__main__"}
        os.environ["GMAX_SMOKE"] = "1"
        os.environ["GMAX_OUT_DIR"] = td_ast
        exec(compile(all_code, "gmax_nb", "exec"), ns)
        ok_evil, why = ns["validate_code_ast"]("import os\nos.system('id')")
        assert not ok_evil and "forbidden" in why
        ok_spoof, why2 = ns["run_code_tests_isolated"](
            "def parse_data_br(x):\n    print('__GMAX_OK_0000000000000000__')\n    return None",
            "parse_data_br",
            ns["TASK_BY_ID"]["c01_parse_data_br"]["tests"],
        )
        assert not ok_spoof, f"Spoof de nonce nao deveria passar: {why2}"

    # Fail-fast sem KAGGLE_DOCKER_IMAGE
    with tempfile.TemporaryDirectory(prefix="gmax_ff_") as td:
        env = dict(os.environ)
        env.pop("GMAX_SMOKE", None)
        env.pop("KAGGLE_DOCKER_IMAGE", None)
        env["GMAX_OUT_DIR"] = td
        r = subprocess.run([sys.executable, "-c", all_code], env=env, capture_output=True, text=True, timeout=30)
        assert r.returncode != 0 and "Imagem Kaggle ausente" in (r.stderr + r.stdout), f"fail-fast falhou: {r.stderr}"

    print("SMOKE_TEST_GMAX_ALL_OK", json.dumps({
        "subset_configs": len(s_sub["configs"]),
        "full_configs": len(s_full["configs"]),
        "winner_smoke": s_full["winner"],
        "models": list(manifest["models"].keys()),
    }))


if __name__ == "__main__":
    main()
