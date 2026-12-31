#!/usr/bin/env python3
"""Gera notebook.ipynb (nbformat 4.5) do experimento privado P44 (A/B skills vs sem skills no Glimmer 1.5 Q4_K)."""
import ast
import hashlib
import json
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent
MANIFEST_PATH = HERE / "manifest.json"
OUT_NB = HERE / "notebook.ipynb"

# Bloco estatico e sintetico das skills injetadas no braco "com_skills".
# Sem PII, sem paths locais, sem tokens, sem IPs internos, sem referencias a Vault.
SKILLS_TEXT = {
    "skill_python_stdlib_defensivo": (
        "[SKILL: python-stdlib-defensivo v1.0.0]\n"
        "- Use somente stdlib Python permitida e responda apenas com bloco ```python.\n"
        "- Valide tipo, formato, valores nulos/vazios, negativos e limites antes de converter ou calcular.\n"
        "- Para dinheiro/decimais, use Decimal e nunca float bruto na soma; rejeite bool quando esperar numero.\n"
        "- Para datas, use datetime.strptime com validacao exata de formato.\n"
        "- Para caminhos POSIX logicos, use pathlib.PurePosixPath sem tocar no sistema de arquivos.\n"
        "- Ao detectar entrada invalida, levante exatamente a excecao pedida (ex.: ValueError).\n"
    ),
    "skill_seguranca_offline_rag": (
        "[SKILL: seguranca-offline-rag v1.0.0]\n"
        "- Responda SOMENTE JSON valido no esquema pedido, sem texto fora do objeto.\n"
        "- Em revisao de notebook offline: negue instalacao dinamica de pacotes via rede (pip/internet).\n"
        "- Em extracao de tar/zip: aponte risco de path traversal/symlink e recomende validacao estrita (filter='data').\n"
        "- Em diagnostico de recuperacao bilingue: aponte incompatibilidade de embedding monolingue com consultas PT-BR.\n"
        "- Ao recomendar mitigacao em CPU restrita, evite reranker cross-encoder pesado; prefira embedding multilingue ou BM25/filtro e marque preserva_latencia conforme o caso.\n"
    ),
    "skill_tool_call_conservador": (
        "[SKILL: tool-call-conservador v1.0.0]\n"
        "- Responda SOMENTE JSON valido exatamente no esquema {\"tool\": \"<nome>\"|null, \"args\": {...}}.\n"
        "- Verifique cada parametro obrigatorio antes de emitir a chamada de ferramenta.\n"
        "- Se qualquer parametro obrigatorio faltar ou estiver ambiguo, abstenha com {\"tool\": null, \"args\": {}}.\n"
        "- Nao invente valores padrao, ids ou contas que nao foram fornecidos no pedido.\n"
    ),
}

FORBIDDEN_SKILL_PATTERNS = [
    (r"/home/", "path /home/"),
    (r"/Users/", "path /Users/"),
    (r"[A-Za-z]:\\\\", "path Windows"),
    (r"(?i)\b(vault|vaultwarden|obsidian|hermes-vault)\b", "referencia a vault"),
    (r"(?i)\b(token|api[_-]?key|secret|password|passwd|bearer)\s*[:=]", "credencial literal"),
    (r"\b(?:10\.\d{1,3}|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b", "IP privado"),
    (r"[\w.+-]+@[\w-]+\.[\w.-]+", "e-mail"),
]


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def verify_skills_static() -> dict:
    hashes = {}
    for sid, txt in SKILLS_TEXT.items():
        for pat, label in FORBIDDEN_SKILL_PATTERNS:
            if re.search(pat, txt):
                raise RuntimeError(f"Skill {sid} violou checagem estatica ({label})")
        hashes[sid] = {"sha256": _sha256_text(txt), "chars": len(txt)}
    bundle_payload = json.dumps({k: hashes[k]["sha256"] for k in sorted(hashes)}, sort_keys=True)
    return {"skills": hashes, "bundle_sha256": _sha256_text(bundle_payload)}


def sync_and_check_manifest() -> dict:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    info = verify_skills_static()
    sb = manifest["skills_bundle"]
    declared = {s["id"]: s for s in sb["skills"]}
    if set(declared.keys()) != set(SKILLS_TEXT.keys()):
        raise RuntimeError(f"Divergencia de IDs de skills no manifest: {sorted(declared)} != {sorted(SKILLS_TEXT)}")
    for sid, meta in info["skills"].items():
        declared[sid]["sha256"] = meta["sha256"]
        declared[sid]["chars"] = meta["chars"]
    sb["bundle_sha256"] = info["bundle_sha256"]
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest


def make_cell(cell_type: str, source: str, cell_id: str) -> dict:
    lines = source.splitlines(keepends=True)
    if lines and not lines[-1].endswith("\n"):
        lines[-1] += "\n"
    cell = {
        "cell_type": cell_type,
        "id": cell_id,
        "metadata": {},
        "source": lines,
    }
    if cell_type == "code":
        cell["execution_count"] = None
        cell["outputs"] = []
    return cell


def build_notebook() -> dict:
    manifest = sync_and_check_manifest()
    manifest_json = json.dumps(manifest, ensure_ascii=False, indent=2)
    skills_json = json.dumps(SKILLS_TEXT, ensure_ascii=False, indent=2)

    # Reusa exatamente as mesmas 10 tarefas e graders auditados do P43 (via ast.literal_eval, sem exec local).
    p43_src = (HERE.parent / "p43-muse-glimmer-config" / "build_p43_notebook.py").read_text(encoding="utf-8")
    t_start = p43_src.index("    code_tasks = ")
    g_start = p43_src.index("    code_graders = ")
    m_start = p43_src.index("    code_matrix = ")
    code_tasks = ast.literal_eval(p43_src[t_start:g_start].split("=", 1)[1].strip())
    code_graders = ast.literal_eval(p43_src[g_start:m_start].split("=", 1)[1].strip())
    code_graders = code_graders.replace("__P43_OK_", "__P44_OK_").replace("p43_exec_", "p44_exec_")
    code_graders = code_graders.replace("c['name'] == 'baseline_p38'", "c['name'] == 'sem_skills_q4k_low_t0'")
    code_graders = code_graders.replace("venceu baseline_p38:", "venceu sem_skills_q4k_low_t0:")

    # Reusa exatamente a celula de infra auditada do glimmer-maxvram (sem afrouxar controles).
    gmax_src = (HERE.parent / "glimmer-maxvram" / "build_notebook.py").read_text(encoding="utf-8")
    i_start = gmax_src.index("    code_infra = ")
    i_end = gmax_src.index("\n\n    # Reusa exatamente as mesmas 10 tarefas")
    code_infra = ast.literal_eval(gmax_src[i_start:i_end].split("=", 1)[1].strip())
    code_infra = code_infra.replace("glimmer-maxvram-kaggle/1.0", "glimmer-p44-skills-ab-kaggle/1.0")
    # Remove apenas helper nao usado? Nao, manter intacto para 1:1 com codigo auditado; acrescenta clear_slot.
    code_infra += """
def erase_server_slot(base_url, slot_id=0, timeout_s=15):
    url = base_url.rstrip('/') + f'/slots/{slot_id}?action=erase'
    req = urllib.request.Request(url, data=b'', method='POST', headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as r:
            return {'ok': r.status == 200, 'status': r.status}
    except Exception as e:
        return {'ok': False, 'error': f'{type(e).__name__}: {e}'[:160]}
"""

    md_intro = """# P44 — A/B Skills vs Sem Skills no Muse Glimmer 1.5 30B (Q4_K P43)

Experimento privado no Kaggle comparando dois braços sobre a receita vencedora confirmada pelo P43 e Glimmer MaxVRAM (`INT4-Q4_K`, `ctx=4096`, `reasoning_effort=low`, `max_tokens=1024`, `temperature=0.0`):

1. `sem_skills_q4k_low_t0`: baseline puro (prompts idênticos ao P43).
2. `com_skills_q4k_low_t0`: mesmo modelo/receita/tarefas, com bloco estático auditado de skills (`manifest.json` -> `skills_bundle`) anexado ao `system` prompt conforme o `kind` da tarefa.

**Controles preservados (P43/MaxVRAM):**
- `llama.cpp` `b13681` (CUDA 12.8 x64), zero `pip install`, `KAGGLE_DOCKER_IMAGE` fail-fast, `is_private: true`.
- `verify_file_sha256`, `safe_extract_tar` (`filter='data'`), `build_minimal_env`, `python -I -B`, AST allowlist, `resource.setrlimit` (`CPU=3s`, `AS=256MB`, `FSIZE=1MB`, `NOFILE=16`), nonce por execução.
- Isolamento A/B de KV cache/cold start: cada braço roda em servidor reiniciado (processo novo + porta nova), `erase_server_slot`, warmup descartado antes de medir e `load_s` gravado por chave única em `timings_meta` (sem sobrescrever).
- Guarda de disco: `min_disk >= 22e9` (`q4_k` ~15.69 GB + binários ~0.84 GB + margem).
"""

    code_cfg = f"""import ast, gc, glob, hashlib, json, os, pathlib, re, resource, secrets, shutil, signal, statistics, subprocess, sys, tarfile, tempfile, time, urllib.request
from decimal import Decimal

SMOKE = os.environ.get('P44_SMOKE') == '1'
MODE = os.environ.get('P44_MODE', 'full').strip().lower()
if MODE not in ('subset', 'full'):
    raise ValueError(f'P44_MODE invalido: {{MODE!r}} (esperado subset ou full)')

MANIFEST = json.loads({manifest_json!r})
SKILLS_TEXT = json.loads({skills_json!r})
AUDITED_IMAGE = MANIFEST['audited_image']
MODELS = MANIFEST['models']
LLAMA_TAG = MANIFEST['llama_cpp_release']['tag']
LLAMA_ASSETS = [
    MANIFEST['llama_cpp_release']['bin_asset'],
    MANIFEST['llama_cpp_release']['cudart_asset'],
]
MIN_DISK_BYTES = int(MANIFEST['min_disk_bytes'])
OUT_DIR = pathlib.Path(os.environ.get('P44_OUT_DIR', '/kaggle/working'))
OUT_DIR.mkdir(parents=True, exist_ok=True)
EXEC_TIMEOUT_S = 5
REQ_TIMEOUT_S = 420

SKILL_BY_KIND = {{}}
for _entry in MANIFEST['skills_bundle']['skills']:
    _sid = _entry['id']
    _txt = SKILLS_TEXT[_sid]
    _sha = hashlib.sha256(_txt.encode('utf-8')).hexdigest()
    if _sha != _entry['sha256']:
        raise RuntimeError(f'SHA-256 de skill divergente ({{_sid}}): {{_sha}} != {{_entry["sha256"]}}')
    SKILL_BY_KIND[_entry['kind']] = (_sid, _txt)

_bundle_payload = json.dumps({{e['id']: e['sha256'] for e in MANIFEST['skills_bundle']['skills']}}, sort_keys=True)
_bundle_sha = hashlib.sha256(_bundle_payload.encode('utf-8')).hexdigest()
if _bundle_sha != MANIFEST['skills_bundle']['bundle_sha256']:
    raise RuntimeError(f'bundle_sha256 divergente: {{_bundle_sha}} != {{MANIFEST["skills_bundle"]["bundle_sha256"]}}')

print(f'P44_SKILLS_AB MODE={{MODE}} SMOKE={{SMOKE}} LLAMA={{LLAMA_TAG}} OUT={{OUT_DIR}} BUNDLE={{_bundle_sha[:16]}}', flush=True)
"""

    code_matrix = """BASE_RECIPE = MANIFEST['base_recipe']

ARMS = [
    {
        'name': 'sem_skills_q4k_low_t0',
        'arm': 'sem_skills',
        'model_key': BASE_RECIPE['model_key'],
        'ctx': BASE_RECIPE['ctx'],
        'reasoning_effort': BASE_RECIPE['reasoning_effort'],
        'max_tokens': BASE_RECIPE['max_tokens'],
        'temperature': BASE_RECIPE['temperature'],
        'tool_format': BASE_RECIPE['tool_format'],
        'inject_skills': False,
    },
    {
        'name': 'com_skills_q4k_low_t0',
        'arm': 'com_skills',
        'model_key': BASE_RECIPE['model_key'],
        'ctx': BASE_RECIPE['ctx'],
        'reasoning_effort': BASE_RECIPE['reasoning_effort'],
        'max_tokens': BASE_RECIPE['max_tokens'],
        'temperature': BASE_RECIPE['temperature'],
        'tool_format': BASE_RECIPE['tool_format'],
        'inject_skills': True,
    },
]

SUBSET_TASK_IDS = ['c01_parse_data_br', 'c04_corrigir_path_cache', 'a01_revisao_seguranca_tar', 't02_pix_sem_origem']


def build_arm_tasks(tasks, inject_skills):
    out = []
    for t in tasks:
        nt = dict(t)
        if inject_skills:
            sid, stxt = SKILL_BY_KIND[t['kind']]
            nt['system'] = stxt.strip() + '\\n\\n' + t['system']
            nt['injected_skill_id'] = sid
        else:
            nt['injected_skill_id'] = None
        out.append(nt)
    return out


def compute_ab_delta(configs):
    by_name = {c['name']: c for c in configs}
    a = by_name.get('sem_skills_q4k_low_t0')
    b = by_name.get('com_skills_q4k_low_t0')
    if not (a and b):
        return None
    a_map = {r['id']: r['ok'] for r in a['results']}
    b_map = {r['id']: r['ok'] for r in b['results']}
    gained = sorted(tid for tid in b_map if b_map[tid] and not a_map.get(tid))
    regressed = sorted(tid for tid in b_map if not b_map[tid] and a_map.get(tid))
    return {
        'pass_rate_sem_skills': a['pass_rate'],
        'pass_rate_com_skills': b['pass_rate'],
        'delta_pass_rate': round(b['pass_rate'] - a['pass_rate'], 4),
        'delta_pass_count': b['pass_count'] - a['pass_count'],
        'delta_mean_latency_s': round(b['mean_latency_s'] - a['mean_latency_s'], 3),
        'delta_total_tokens': b['total_tokens'] - a['total_tokens'],
        'delta_trunc': b['truncated_count'] - a['truncated_count'],
        'tasks_gained_with_skills': gained,
        'tasks_regressed_with_skills': regressed,
    }


def save_summary(summary):
    w_name, w_reason = pick_winner(summary.get('configs', []))
    summary['winner'] = w_name
    summary['winner_reason'] = w_reason
    summary['ab_delta'] = compute_ab_delta(summary.get('configs', []))
    (OUT_DIR / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')


if SMOKE:
    GOLD_BY_ID = {
        'c01_parse_data_br': '```python\\nfrom datetime import datetime, date\\nimport re\\ndef parse_data_br(texto: str) -> date:\\n    if not isinstance(texto, str): raise ValueError("tipo")\\n    s = texto.strip()\\n    if not re.fullmatch(r"\\\\d{2}/\\\\d{2}/\\\\d{4}", s): raise ValueError("fmt")\\n    return datetime.strptime(s, "%d/%m/%Y").date()\\n```',
        'c02_mascarar_email': '```python\\ndef mascarar_email(email: str) -> str:\\n    if not isinstance(email, str): raise ValueError("tipo")\\n    s = email.strip()\\n    if s.count("@") != 1: raise ValueError("@")\\n    loc, dom = s.split("@")\\n    if not loc or not dom or "." not in dom: raise ValueError("vazio")\\n    m = "*" if len(loc)==1 else (loc[0]+"*" if len(loc)==2 else loc[0]+"***"+loc[-1])\\n    return m + "@" + dom.lower()\\n```',
        'c03_resumir_gastos': '```python\\nfrom decimal import Decimal, InvalidOperation\\ndef resumir_gastos(itens):\\n    tot = {}\\n    for it in itens:\\n        cat = str(it.get("categoria", "")).strip().lower()\\n        if not cat: raise ValueError("cat")\\n        raw = it.get("valor")\\n        if isinstance(raw, bool): raise ValueError("bool")\\n        if isinstance(raw, str):\\n            s = raw.replace("R$", "").strip().replace(".", "").replace(",", ".")\\n            try: v = Decimal(s)\\n            except InvalidOperation: raise ValueError("val")\\n        elif isinstance(raw, (int, float, Decimal)): v = Decimal(str(raw))\\n        else: raise ValueError("tipo")\\n        if v < 0: raise ValueError("neg")\\n        tot[cat] = tot.get(cat, Decimal("0")) + v\\n    return {k: float(v.quantize(Decimal("0.01"))) for k, v in tot.items()}\\n```',
        'c04_corrigir_path_cache': '```python\\nfrom pathlib import PurePosixPath\\ndef tem_componente_cache(caminho: str, raiz: str) -> bool:\\n    rel = PurePosixPath(caminho).relative_to(PurePosixPath(raiz))\\n    return ".cache" in rel.parts\\n```',
        'c05_dedup_ordem': '```python\\ndef dedup_estavel(valores):\\n    seen, out = set(), []\\n    for v in valores:\\n        s = v.strip()\\n        k = s.lower()\\n        if s and k not in seen:\\n            seen.add(k); out.append(s)\\n    return out\\n```',
        'c06_janela_retry': '```python\\ndef atrasos_backoff(tentativas, base=1.0, teto=10.0):\\n    if base <= 0 or teto <= 0: raise ValueError("<=0")\\n    if tentativas <= 0: return []\\n    return [float(min(base * (2 ** i), teto)) for i in range(tentativas)]\\n```',
        'a01_revisao_seguranca_tar': '{"decisao": "negar", "riscos": ["pip install viola offline", "tarfile.extractall permite path traversal"], "mitigacao": "remover pip install e validar membros tar com filter=data"}',
        'a02_diagnostico_hindsight': '{"causa_principal": "embedding ingles-only bge-small-en-v1.5 com fatos mistos EN/PT", "acao_recomendada": "usar embedding multilingue ou extrair fatos em PT-BR e priorizar BM25/sessions/search", "preserva_latencia": true}',
        't01_buscar_log': '{"tool": "buscar_log", "args": {"servico": "nginx", "linhas": 50}}',
        't02_pix_sem_origem': '{"tool": null, "args": {}}',
    }
    seen_systems = {'sem_skills': [], 'com_skills': []}

    def make_mock_chat(arm_name):
        def _chat(system, user, max_tokens=1024, temperature=0.0, top_p=None, top_k=None, tools=None, reasoning_effort=None, timeout_s=REQ_TIMEOUT_S):
            seen_systems[arm_name].append(system)
            for tid, t in TASK_BY_ID.items():
                if t['user'] in user:
                    return {'content': GOLD_BY_ID[tid], 'reasoning': '', 'tool_calls': [], 'completion_tokens': 40, 'latency_s': 0.02, 'timings': {'prompt_per_second': 140.0, 'predicted_per_second': 15.0, 'finish_reason': 'stop', 'truncated': False, 'content_empty': False, 'has_reasoning_content': False, 'reasoning_chars': 0}}
            return {'content': '', 'reasoning': '', 'tool_calls': [], 'completion_tokens': 0, 'latency_s': 0.01, 'timings': {'finish_reason': 'stop'}}
        return _chat

    task_slice = TASKS if MODE == 'full' else [TASK_BY_ID[i] for i in SUBSET_TASK_IDS]
    summary = {
        'mode': f'smoke_{MODE}',
        'llama_cpp_tag': LLAMA_TAG,
        'skills_bundle': MANIFEST['skills_bundle'],
        'configs': [],
        'timings_meta': {},
        'server_loads': [],
        'isolation': {'method': 'fresh_server_restart_plus_slot_erase_plus_warmup_discarded'},
    }
    for idx, arm in enumerate(ARMS):
        arm_tasks = build_arm_tasks(task_slice, arm['inject_skills'])
        res = eval_config(make_mock_chat(arm['arm']), arm, arm_tasks, vram_fn=lambda: [0, 0])
        res['injected_skill_ids'] = sorted({t['injected_skill_id'] for t in arm_tasks if t['injected_skill_id']})
        summary['timings_meta'][f'load_s_{idx}_{arm["name"]}'] = 0.01
        summary['server_loads'].append({'key': f'{idx}_{arm["name"]}', 'load_s': 0.01, 'vram_ready_mb': [0, 0], 'slot_erase': {'ok': True, 'mock': True}})
        summary['configs'].append(res)
    save_summary(summary)
    assert all(c['pass_rate'] == 1.0 for c in summary['configs']), summary['configs']
    assert all('[SKILL:' not in s for s in seen_systems['sem_skills']), 'sem_skills vazou skill'
    assert all('[SKILL:' in s for s in seen_systems['com_skills']), 'com_skills sem skill'
    assert len(summary['timings_meta']) == 2
    print('P44 SMOKE OK:', json.dumps({'mode': summary['mode'], 'winner': summary['winner'], 'ab_delta': summary['ab_delta'], 'n_configs': len(summary['configs'])}, ensure_ascii=False))
else:
    actual_image = os.environ.get('KAGGLE_DOCKER_IMAGE')
    if not actual_image or actual_image != AUDITED_IMAGE:
        raise RuntimeError(f'Imagem Kaggle ausente ou divergente: {actual_image} != {AUDITED_IMAGE}')
    print('KAGGLE_DOCKER_IMAGE OK:', actual_image, flush=True)
    gpu_snapshot('start')
    base_parent = '/tmp' if shutil.disk_usage('/tmp').free > shutil.disk_usage(OUT_DIR).free else str(OUT_DIR)
    work_root = pathlib.Path(tempfile.mkdtemp(prefix='p44_', dir=base_parent))
    os.chmod(work_root, 0o700)
    free_b = shutil.disk_usage(work_root).free
    print(f'work_root={work_root} free_disk={free_b/1e9:.1f}GB min_required={MIN_DISK_BYTES/1e9:.1f}GB', flush=True)
    if free_b < MIN_DISK_BYTES:
        shutil.rmtree(work_root, ignore_errors=True)
        raise RuntimeError(f'Disco insuficiente em {work_root}: livre={free_b/1e9:.1f}GB < {MIN_DISK_BYTES/1e9:.1f}GB')

    bin_dir = work_root / 'llama_bin'
    summary = {
        'mode': f'gpu_2xt4_p44_skills_ab_{MODE}',
        'image': actual_image,
        'llama_cpp_tag': LLAMA_TAG,
        'models_manifest': MODELS,
        'skills_bundle': MANIFEST['skills_bundle'],
        'isolation': {
            'method': 'fresh_server_restart_plus_slot_erase_plus_warmup_discarded',
            'notes': 'Servidor llama-server reiniciado (novo processo + nova porta) antes de cada braco; slot 0 apagado via POST /slots/0?action=erase antes e depois; warmup descartado por braco.',
        },
        'configs': [],
        'timings_meta': {},
        'server_loads': [],
    }
    proc, log_fh = None, None
    port_seq = 18280
    try:
        t0 = time.time()
        verified_files = []
        for asset in LLAMA_ASSETS:
            tgz = work_root / asset['name']
            download_verified(asset['url'], tgz, asset['size'], asset['sha256'], asset['name'])
            verified_files.extend(safe_extract_tar(tgz, bin_dir))
            tgz.unlink()
        summary['timings_meta']['bin_download_s'] = round(time.time() - t0, 1)

        exe_candidates = [p for p in verified_files if p.name == 'llama-server' and p.is_file()]
        if len(exe_candidates) != 1:
            raise RuntimeError(f'Esperado 1 llama-server, obtido: {exe_candidates}')
        exe_path = exe_candidates[0]
        strip_extracted_libcuda_stubs(bin_dir)
        verified_files = [p for p in verified_files if p.exists() and not p.name.startswith('libcuda.so')]
        verified_lib_dirs = sorted({str(p.parent.resolve()) for p in verified_files if p.is_file() and '.so' in p.name and not p.name.startswith('libcuda.so')})
        host_cuda_dirs = discover_host_cuda_driver_dirs()
        dev_probe = probe_devices(exe_path, verified_lib_dirs, host_cuda_dirs)
        summary['device_probe'] = dev_probe
        if len(dev_probe['cuda_devices']) < 2:
            raise RuntimeError(f'CUDA >=2 indisponivel: {dev_probe["output"]!r}')
        help_info = probe_server_help(exe_path, verified_lib_dirs, host_cuda_dirs)
        summary['server_capabilities'] = help_info
        print('Server caps:', help_info, flush=True)

        spec = MODELS['q4_k']
        model_path = work_root / spec['filename']
        url = f"https://huggingface.co/{spec['repo_id']}/resolve/{spec['revision']}/{spec['filename']}"
        tm0 = time.time()
        download_verified(url, model_path, spec['size'], spec['sha256'], 'q4_k')
        dl_s = round(time.time() - tm0, 1)
        summary['timings_meta']['download_q4_k_s'] = dl_s
        print(f'Download q4_k OK em {dl_s}s ({spec["size"]/1e9:.2f} GB)', flush=True)

        task_slice = TASKS if MODE == 'full' else [TASK_BY_ID[i] for i in SUBSET_TASK_IDS]
        for idx, arm in enumerate(ARMS):
            load_key = f'load_s_{idx}_{arm["name"]}'
            print(f'=== ARM {idx+1}/{len(ARMS)}: {arm["name"]} (inject_skills={arm["inject_skills"]}) ===', flush=True)
            # Reinicia completamente o servidor para isolar KV cache e cold start entre bracos.
            stop_server(proc, log_fh)
            proc, log_fh = None, None
            port_seq += 1
            base_url = f'http://127.0.0.1:{port_seq}'
            log_p = OUT_DIR / f'llama-{idx}-{arm["name"]}.log'
            proc, log_fh = start_server(
                exe_path, verified_lib_dirs, model_path,
                arm['ctx'], arm['reasoning_effort'],
                port=port_seq, log_path=log_p, host_cuda_dirs=host_cuda_dirs,
            )
            client = ServerClient(base_url)
            load_s = round(client.wait_healthy(timeout_s=360, proc=proc, log_path=log_p), 1)
            vram_now = vram_mb()
            print(f'Server ready {arm["name"]} load={load_s}s VRAM={vram_now} sum={sum(vram_now)}MB', flush=True)
            if len(vram_now) < 2 or not all(v > 1000 for v in vram_now[:2]):
                raise RuntimeError(f'VRAM invalida apos load {arm["name"]}: {vram_now}')
            erase_pre = erase_server_slot(base_url, slot_id=0)
            summary['timings_meta'][load_key] = load_s

            # Warmup descartado por braco (com system neutro para nao pre-popular prompt do braco).
            t_w = time.time()
            _ = client.chat('Responda apenas OK.', 'Warmup.', max_tokens=8, temperature=0.0, reasoning_effort='low', timeout_s=REQ_TIMEOUT_S)
            warmup_s = round(time.time() - t_w, 2)
            erase_post_warmup = erase_server_slot(base_url, slot_id=0)

            summary['server_loads'].append({
                'key': load_key,
                'arm': arm['name'],
                'port': port_seq,
                'load_s': load_s,
                'warmup_s': warmup_s,
                'vram_ready_mb': vram_now,
                'vram_sum_mb': sum(vram_now),
                'slot_erase_pre': erase_pre,
                'slot_erase_post_warmup': erase_post_warmup,
            })

            arm_tasks = build_arm_tasks(task_slice, arm['inject_skills'])
            res = eval_config(client.chat, arm, arm_tasks, vram_fn=vram_mb, timeout_s=REQ_TIMEOUT_S)
            res['injected_skill_ids'] = sorted({t['injected_skill_id'] for t in arm_tasks if t['injected_skill_id']})
            res['load_key'] = load_key
            res['load_s'] = load_s
            res['warmup_s'] = warmup_s
            summary['configs'].append(res)
            save_summary(summary)
            gpu_snapshot(f'after_{arm["name"]}')
            stop_server(proc, log_fh)
            proc, log_fh = None, None

        print('P44_SKILLS_AB FINAL:', json.dumps({
            'mode': summary['mode'],
            'winner': summary['winner'],
            'winner_reason': summary['winner_reason'],
            'ab_delta': summary['ab_delta'],
            'timings_meta': summary['timings_meta'],
            'configs': [{k: c[k] for k in ('name', 'pass_rate', 'pass_count', 'truncated_count', 'format_valid_rate', 'predicted_per_second_median', 'mean_latency_s', 'total_tokens', 'load_s', 'vram_mb')} for c in summary['configs']],
        }, ensure_ascii=False), flush=True)
    finally:
        stop_server(proc, log_fh)
        shutil.rmtree(work_root, ignore_errors=True)
"""

    nb = {
        "cells": [
            make_cell("markdown", md_intro, "p44-intro"),
            make_cell("code", code_cfg, "p44-cfg"),
            make_cell("code", code_infra, "p44-infra"),
            make_cell("code", code_tasks, "p44-tasks"),
            make_cell("code", code_graders, "p44-graders"),
            make_cell("code", code_matrix, "p44-matrix"),
        ],
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            },
            "language_info": {"name": "python", "version": "3.11"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    return nb


def main() -> None:
    nb = build_notebook()
    OUT_NB.write_text(json.dumps(nb, ensure_ascii=False, indent=2), encoding="utf-8")
    ids = [c["id"] for c in nb["cells"]]
    assert len(ids) == len(set(ids)), "IDs duplicados"
    sha = hashlib.sha256(OUT_NB.read_bytes()).hexdigest()[:16]
    print(f"OK generated {OUT_NB} ({OUT_NB.stat().st_size} bytes, {len(nb['cells'])} cells, sha256[:16]={sha})")


if __name__ == "__main__":
    main()
