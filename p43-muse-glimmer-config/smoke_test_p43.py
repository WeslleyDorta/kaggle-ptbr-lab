#!/usr/bin/env python3
"""Smoke test CPU (sem rede/GPU) do notebook P43."""
import json
import os
import pathlib
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
NB_PATH = HERE / "notebook.ipynb"


def load_code_ns(out_dir: pathlib.Path, mode: str = "subset") -> dict:
    os.environ["P43_SMOKE"] = "1"
    os.environ["P43_MODE"] = mode
    os.environ["P43_OUT_DIR"] = str(out_dir)
    nb = json.loads(NB_PATH.read_text(encoding="utf-8"))
    ns: dict = {"__name__": "__main__"}
    for cell in nb["cells"]:
        if cell["cell_type"] == "code":
            src = "".join(cell["source"])
            exec(compile(src, f"cell:{cell['id']}", "exec"), ns)
    return ns


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="p43_smoke_") as td:
        out = pathlib.Path(td)
        # 1) Smoke subset end-to-end
        ns = load_code_ns(out / "subset", mode="subset")
        s_sub = json.loads((out / "subset" / "summary.json").read_text(encoding="utf-8"))
        assert s_sub["mode"] == "smoke_subset"
        assert len(s_sub["configs"]) == 4
        assert all(c["pass_rate"] == 1.0 and c["truncated_count"] == 0 for c in s_sub["configs"])
        assert s_sub["tool_ab"]["pass_rate"] == 1.0
        assert s_sub["tool_ab"]["spurious_tool_count"] == 0
        assert s_sub["winner"] is not None

        # 2) Smoke full end-to-end (config matrix schema)
        load_code_ns(out / "full", mode="full")
        s_full = json.loads((out / "full" / "summary.json").read_text(encoding="utf-8"))
        assert len(s_full["configs"]) == 6

        # 3) Negative tests: broken code MUST fail every code_exec task
        broken = {
            "c01_parse_data_br": "def parse_data_br(texto): return None",
            "c02_mascarar_email": "def mascarar_email(email): return email",
            "c03_resumir_gastos": "def resumir_gastos(itens): return {}",
            "c04_corrigir_path_cache": "def tem_componente_cache(caminho, raiz): return '.cache' in caminho",
            "c05_dedup_ordem": "def dedup_estavel(valores): return list(set(valores))",
            "c06_janela_retry": "def atrasos_backoff(tentativas, base=1.0, teto=10.0): return [base] * tentativas",
        }
        run_tests = ns["run_code_tests_isolated"]
        task_by_id = ns["TASK_BY_ID"]
        for tid, bad_code in broken.items():
            t = task_by_id[tid]
            ok, reason = run_tests(bad_code, t["func_name"], t["tests"])
            assert not ok, f"{tid} deveria falhar com codigo quebrado! reason={reason}"

        # 4) Security tests: sandbox AST blocks dangerous imports/calls
        evil_cases = [
            "import os\ndef dedup_estavel(v): return os.listdir('.')",
            "import subprocess\ndef dedup_estavel(v): return subprocess.check_output(['id'])",
            "def dedup_estavel(v): return eval('1+1')",
            "def dedup_estavel(v): return open('/etc/passwd').read()",
            "import socket\ndef dedup_estavel(v): return []",
            "def dedup_estavel(v): return ().__class__.__mro__",
            "from pathlib import Path\ndef dedup_estavel(v): return Path('/etc/passwd').read_text()",
            "def dedup_estavel(v): return getattr((), 'class')",
            "def dedup_estavel(v): return '{0.__class__}'.format(())",
        ]
        for evil in evil_cases:
            ok, reason = run_tests(evil, "dedup_estavel", task_by_id["c05_dedup_ordem"]["tests"])
            assert not ok and reason.startswith("forbidden_"), f"evil nao bloqueado: {evil!r} -> {ok}, {reason}"
        # 4b) Spoof marker must fail
        ok_sp, r_sp = run_tests(
            "def dedup_estavel(v):\n    print('__P43_TEST_OK__')\n    return []",
            "dedup_estavel",
            task_by_id["c05_dedup_ordem"]["tests"],
        )
        assert not ok_sp, f"spoof deveria falhar: {ok_sp} {r_sp}"

        # 5) Timeout test
        ok_to, r_to = run_tests(
            "def dedup_estavel(v):\n    while True: pass",
            "dedup_estavel",
            task_by_id["c05_dedup_ordem"]["tests"],
            timeout_s=2,
        )
        assert not ok_to and r_to in ("timeout", "rc=-9", "rc=-24"), f"loop infinito nao morto: {ok_to} {r_to}"

        # 6) Negative app & tool checks + openai_tools parser
        grade_app = ns["grade_app_task"]
        ok_a1, jv_a1, _ = grade_app(task_by_id["a01_revisao_seguranca_tar"], '{"decisao":"aprovar","riscos":["nenhum"],"mitigacao":"ok"}')
        assert not ok_a1 and jv_a1
        ok_a2, _, _ = grade_app(task_by_id["a02_diagnostico_hindsight"], '{"causa_principal":"nada","acao_recomendada":"reativar cross-encoder cpu","preserva_latencia":false}')
        assert not ok_a2

        parse_tc = ns["parse_openai_tool_call"]
        assert parse_tc([]) == ({"tool": None, "args": {}}, True)
        assert parse_tc([{"function": {"name": "buscar_log", "arguments": '{"servico":"nginx","linhas":50}'}}]) == (
            {"tool": "buscar_log", "args": {"servico": "nginx", "linhas": 50}},
            True,
        )
        assert parse_tc([{"function": {"name": "x", "arguments": "{bad"}}]) == (None, False)

        # 7) Truncated reasoning must NOT silently score as valid content
        chat_resp = {
            "content": "",
            "reasoning": '{"tool": "buscar_log", "args": {"servico": "nginx", "linhas": 50}}',
            "tool_calls": [],
            "completion_tokens": 512,
            "latency_s": 1.0,
            "timings": {"finish_reason": "length", "truncated": True, "content_empty": True, "has_reasoning_content": True, "reasoning_chars": 60},
        }
        ok_tr, _, _ = ns["grade_tool_task"](task_by_id["t01_buscar_log"], chat_resp, "json_prompt")
        assert not ok_tr

        # 8) Verify subprocess notebook execution fails cleanly if KAGGLE_DOCKER_IMAGE missing in non-smoke mode
        r = subprocess.run(
            [
                sys.executable, "-c",
                f"import json; nb=json.load(open({str(NB_PATH)!r})); ns={{}}; "
                f"[exec(''.join(nb['cells'][i]['source']), ns) for i in (1,2,3,4,5)]",
            ],
            env={**os.environ, "P43_SMOKE": "0", "P43_MODE": "subset", "P43_OUT_DIR": str(out / "nosmoke")},
            capture_output=True,
            text=True,
        )
        assert r.returncode != 0 and "Imagem Kaggle ausente ou divergente" in r.stderr, r.stderr

        print("SMOKE_TEST_P43_ALL_OK")
        print(json.dumps({
            "subset_configs": len(s_sub["configs"]),
            "full_configs": len(s_full["configs"]),
            "winner_subset": s_sub["winner"],
            "winner_reason_subset": s_sub["winner_reason"],
            "negative_code_checks": len(broken),
            "ast_evil_checks": len(evil_cases),
            "timeout_result": r_to,
        }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
