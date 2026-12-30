#!/usr/bin/env python3
"""Gera notebook.ipynb (nbformat 4.5) do experimento privado Glimmer 1.5 MaxVRAM (2xT4 ~32 GB)."""
import hashlib
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
MANIFEST_PATH = HERE / "manifest.json"
OUT_NB = HERE / "notebook.ipynb"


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
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    manifest_json = json.dumps(manifest, ensure_ascii=False, indent=2)

    md_intro = """# Glimmer 1.5 MaxVRAM — 2x Tesla T4 (~32 GB somados)

Experimento privado no Kaggle comparando a maior quantização de qualidade alta do `Muse Glimmer 1.5 30B` que cabe nos ~32 GB somados das 2x Tesla T4 (`unsloth/Muse-Glimmer-1.5-30B-GGUF` `UD-Q6_K_XL`, 26.25 GB) contra a receita vencedora do P43 (`meta-models/Muse-Glimmer-1.5-30B-GGUF` `INT4-Q4_K`, 15.69 GB) na mesma bateria fixa de 10 tarefas PT-BR + contexto longo.

- **Reuso estrito da infra auditada do P43:** `llama.cpp` `b13681` (CUDA 12.8 x64), zero `pip install`, verificação de `KAGGLE_DOCKER_IMAGE`, tamanho e SHA-256 exatos (`manifest.json`), sandbox isolada `python -I -B` + AST allowlist + `resource.setrlimit` + nonce.
- **Matriz (`GMAX_MODE=full`, padrão; aceita `subset`):**
  1. `p43_q4k_low_t0`: referência determinística do P43 (`q4_k`, `ctx=4096`, `reasoning_effort=low`, `max_tokens=1024`, `temp=0.0`).
  2. `q6kxl_low_t0`: `q6_k_xl`, `ctx=4096`, `reasoning_effort=low`, `max_tokens=1024`, `temp=0.0`.
  3. `q6kxl_meta_t10`: `q6_k_xl`, `ctx=4096`, `reasoning_effort=low`, `max_tokens=1024`, `temp=1.0`, `top_p=0.95`, `top_k=64`.
- **Probes de contexto longo (mesma tarefa `c04` com marcador/filler):**
  - `q6_k_xl`: `16384`, `32768`, `65536` e `131072` (com `-ctk q8_0 -ctv q8_0` nos probes >= 64k e `stop on OOM`).
  - `q4_k`: `65536` e `131072` (com `-ctk q8_0 -ctv q8_0`, para comparar folga real de VRAM vs `q6_k_xl`).
- **Sonda condicional `dflash_q6kxl`:** executada apenas se `dflash_q4_k` couber nas 2xT4 junto ao `q6_k_xl` (testa carregamento e 3 tarefas; falha de VRAM vira status registrado sem abortar).
- **Saída:** `summary.json` salvo incrementalmente + vencedor determinístico (`pick_winner`).
"""

    code_cfg = f"""import ast, gc, glob, hashlib, json, os, pathlib, re, resource, secrets, shutil, signal, statistics, subprocess, sys, tarfile, tempfile, time, urllib.request
from decimal import Decimal

SMOKE = os.environ.get('GMAX_SMOKE') == '1'
MODE = os.environ.get('GMAX_MODE', 'full').strip().lower()
if MODE not in ('subset', 'full'):
    raise ValueError(f'GMAX_MODE invalido: {{MODE!r}} (esperado subset ou full)')

MANIFEST = json.loads({manifest_json!r})
AUDITED_IMAGE = MANIFEST['audited_image']
MODELS = MANIFEST['models']
LLAMA_TAG = MANIFEST['llama_cpp_release']['tag']
LLAMA_ASSETS = [
    MANIFEST['llama_cpp_release']['bin_asset'],
    MANIFEST['llama_cpp_release']['cudart_asset'],
]
OUT_DIR = pathlib.Path(os.environ.get('GMAX_OUT_DIR', '/kaggle/working'))
OUT_DIR.mkdir(parents=True, exist_ok=True)
EXEC_TIMEOUT_S = 5
REQ_TIMEOUT_S = 420
print(f'GLIMMER_MAXVRAM MODE={{MODE}} SMOKE={{SMOKE}} LLAMA={{LLAMA_TAG}} OUT={{OUT_DIR}}', flush=True)
"""

    code_infra = """def verify_file_sha256(path, expected_size, expected_sha256, label):
    fp = pathlib.Path(path)
    if not fp.is_file():
        raise RuntimeError(f'Arquivo ausente ({label}): {fp}')
    actual_size = fp.stat().st_size
    if actual_size != expected_size:
        raise RuntimeError(f'Tamanho divergente ({label}): {actual_size} != {expected_size}')
    h = hashlib.sha256()
    with fp.open('rb') as fh:
        for chunk in iter(lambda: fh.read(4 * 1024 * 1024), b''):
            h.update(chunk)
    actual_sha = h.hexdigest()
    if actual_sha != expected_sha256:
        raise RuntimeError(f'SHA-256 divergente ({label}): {actual_sha} != {expected_sha256}')
    return actual_sha


def safe_extract_tar(tar_path, dest_dir):
    dest = pathlib.Path(dest_dir).resolve()
    dest.mkdir(parents=True, exist_ok=True)
    extracted = []
    with tarfile.open(tar_path, 'r:gz') as tf:
        members = tf.getmembers()
        for m in members:
            if m.isdev() or m.isfifo():
                raise RuntimeError(f'Entrada especial bloqueada no tar: {m.name}')
            if os.path.isabs(m.name) or '..' in pathlib.PurePosixPath(m.name).parts:
                raise RuntimeError(f'Path traversal bloqueado no tar: {m.name}')
            target = (dest / m.name).resolve()
            if not str(target).startswith(str(dest) + os.sep) and target != dest:
                raise RuntimeError(f'Path traversal bloqueado no tar: {m.name}')
            if m.issym():
                if os.path.isabs(m.linkname):
                    raise RuntimeError(f'Symlink absoluto bloqueado: {m.name} -> {m.linkname}')
                lt = (target.parent / m.linkname).resolve()
                if not str(lt).startswith(str(dest) + os.sep):
                    raise RuntimeError(f'Link fora do destino bloqueado: {m.name} -> {m.linkname}')
            elif m.islnk():
                if os.path.isabs(m.linkname):
                    raise RuntimeError(f'Hardlink absoluto bloqueado: {m.name} -> {m.linkname}')
                lt = (dest / m.linkname).resolve()
                if not str(lt).startswith(str(dest) + os.sep):
                    raise RuntimeError(f'Link fora do destino bloqueado: {m.name} -> {m.linkname}')
            if m.mode & 0o6000:
                raise RuntimeError(f'Bit setuid/setgid bloqueado no tar: {m.name}')
            extracted.append(target)
        tf.extractall(dest, members=members, filter='data')
    return extracted


def download_verified(url, dest_path, expected_size, expected_sha256, label):
    if not url.startswith('https://'):
        raise RuntimeError(f'URL nao HTTPS bloqueada ({label}): {url}')
    dest = pathlib.Path(dest_path)
    tmp = dest.with_suffix(dest.suffix + '.part')
    for p in (dest, tmp):
        if p.exists():
            p.unlink()
    req = urllib.request.Request(url, headers={'User-Agent': 'glimmer-maxvram-kaggle/1.0'})
    written = 0
    h = hashlib.sha256()
    try:
        with urllib.request.urlopen(req, timeout=300) as resp, tmp.open('wb') as out:
            while True:
                chunk = resp.read(4 * 1024 * 1024)
                if not chunk:
                    break
                written += len(chunk)
                if written > expected_size:
                    raise RuntimeError(f'Download excedeu tamanho esperado ({label}): {written} > {expected_size}')
                h.update(chunk)
                out.write(chunk)
        if written != expected_size:
            raise RuntimeError(f'Tamanho divergente ({label}): {written} != {expected_size}')
        actual_sha = h.hexdigest()
        if actual_sha != expected_sha256:
            raise RuntimeError(f'SHA-256 divergente ({label}): {actual_sha} != {expected_sha256}')
        tmp.replace(dest)
    except Exception:
        if tmp.exists():
            tmp.unlink()
        if dest.exists():
            dest.unlink()
        raise
    return dest


def strip_extracted_libcuda_stubs(dest_dir):
    removed = []
    for p in pathlib.Path(dest_dir).rglob('libcuda.so*'):
        if p.is_file() or p.is_symlink():
            p.unlink()
            removed.append(str(p))
    return removed


def discover_host_cuda_driver_dirs():
    candidates = [d for d in os.environ.get('LD_LIBRARY_PATH', '').split(':') if d]
    candidates.extend([
        '/usr/local/nvidia/lib64',
        '/usr/local/nvidia/lib',
        '/usr/local/cuda/lib64',
        '/usr/lib/x86_64-linux-gnu',
    ])
    try:
        r = subprocess.run(['/sbin/ldconfig', '-p'], capture_output=True, text=True, timeout=10)
        for line in r.stdout.splitlines():
            if 'libcuda.so.1' in line and '=>' in line:
                p = pathlib.Path(line.split('=>', 1)[1].strip())
                candidates.append(str(p.parent))
    except Exception:
        pass
    found = []
    for d in candidates:
        try:
            pd = pathlib.Path(d)
            if pd.is_dir() and (pd / 'libcuda.so.1').exists():
                rd = str(pd.resolve())
                if rd not in found and 'stubs' not in rd.lower():
                    found.append(rd)
        except Exception:
            pass
    return found


def build_minimal_env(exe_path, verified_lib_dirs, host_cuda_dirs=None):
    exe = pathlib.Path(exe_path).resolve()
    base_ld = [str(exe.parent)]
    for d in list(verified_lib_dirs) + list(host_cuda_dirs or []):
        rd = str(pathlib.Path(d).resolve())
        if rd not in base_ld and 'stubs' not in rd.lower():
            base_ld.append(rd)
    env = {'PATH': '/usr/bin:/bin', 'HOME': str(exe.parent), 'LD_LIBRARY_PATH': ':'.join(base_ld)}
    cvd = os.environ.get('CUDA_VISIBLE_DEVICES')
    if cvd:
        env['CUDA_VISIBLE_DEVICES'] = cvd
    return env


def vram_mb():
    try:
        o = subprocess.run(['nvidia-smi', '--query-gpu=memory.used', '--format=csv,noheader,nounits'], capture_output=True, text=True, timeout=10).stdout
        return [int(x.strip()) for x in o.splitlines() if x.strip().isdigit()]
    except Exception:
        return []


def gpu_snapshot(label):
    try:
        r = subprocess.run(
            ['nvidia-smi', '--query-gpu=index,name,memory.used,memory.total,utilization.gpu,utilization.memory', '--format=csv'],
            capture_output=True, text=True, timeout=10,
        )
        print(f'[nvidia-smi {label}]\\n{r.stdout.strip()}', flush=True)
    except Exception as e:
        print(f'[nvidia-smi {label}] erro: {e}', flush=True)


def tail_text(path, n=30):
    try:
        lines = pathlib.Path(path).read_text(encoding='utf-8', errors='replace').splitlines()
        return '\\n'.join(lines[-n:])
    except Exception:
        return ''


def probe_devices(exe_path, verified_lib_dirs, host_cuda_dirs=None):
    exe = pathlib.Path(exe_path).resolve()
    os.chmod(exe, 0o700)
    env = build_minimal_env(exe, verified_lib_dirs, host_cuda_dirs)
    r = subprocess.run([str(exe), '--list-devices'], env=env, capture_output=True, text=True, timeout=30)
    out = (r.stdout + '\\n' + r.stderr).strip()
    print(f'[probe --list-devices rc={r.returncode}]\\n{out}', flush=True)
    cuda_lines = [l.strip() for l in out.splitlines() if re.match(r'^CUDA\\d+:', l.strip())]
    return {'rc': r.returncode, 'output': out, 'cuda_devices': cuda_lines}


def probe_server_help(exe_path, verified_lib_dirs, host_cuda_dirs=None):
    env = build_minimal_env(exe_path, verified_lib_dirs, host_cuda_dirs)
    r = subprocess.run([str(exe_path), '--help'], env=env, capture_output=True, text=True, timeout=20)
    out = r.stdout + '\\n' + r.stderr
    return {
        'has_spec_type': '--spec-type' in out,
        'has_draft_dflash': 'draft-dflash' in out,
        'has_model_draft': '--model-draft' in out,
        'has_reasoning_effort': '--reasoning-effort' in out,
        'has_ctk': '--cache-type-k' in out,
        'has_ctv': '--cache-type-v' in out,
    }


def start_server(exe_path, verified_lib_dirs, model_path, ctx_size, reasoning_effort='low', port=18080, log_path=None, host_cuda_dirs=None, draft_path=None, kv_type=None):
    exe = pathlib.Path(exe_path).resolve()
    os.chmod(exe, 0o700)
    env = build_minimal_env(exe, verified_lib_dirs, host_cuda_dirs)
    cmd = [
        str(exe), '-m', str(pathlib.Path(model_path).resolve()),
        '--host', '127.0.0.1', '--port', str(port),
        '-c', str(ctx_size), '-np', '1', '-ngl', '999',
        '--split-mode', 'layer', '--tensor-split', '1,1',
        '-fa', 'on', '--jinja', '--no-reasoning-preserve',
        '--reasoning-effort', str(reasoning_effort), '-lv', '2',
    ]
    if kv_type:
        cmd.extend(['-ctk', str(kv_type), '-ctv', str(kv_type)])
    if draft_path is not None:
        cmd.extend(['--model-draft', str(pathlib.Path(draft_path).resolve()), '--spec-type', 'draft-dflash', '--spec-draft-n-max', '15', '-ngld', '999'])
    log_fh = open(log_path, 'w', encoding='utf-8') if log_path else subprocess.DEVNULL
    proc = subprocess.Popen(cmd, stdout=log_fh, stderr=subprocess.STDOUT, env=env, start_new_session=True)
    return proc, log_fh


def stop_server(proc, log_fh):
    if proc is not None and proc.poll() is None:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
        except ProcessLookupError:
            pass
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait(timeout=10)
    if log_fh and log_fh is not subprocess.DEVNULL:
        log_fh.close()
    gc.collect()


class ServerClient:
    def __init__(self, base_url):
        self.base_url = base_url.rstrip('/')

    def wait_healthy(self, timeout_s=360, proc=None, log_path=None):
        t0 = time.time()
        while time.time() - t0 < timeout_s:
            if proc is not None and proc.poll() is not None:
                raise RuntimeError(f'llama-server saiu com rc={proc.returncode}\\n{tail_text(log_path)}')
            try:
                with urllib.request.urlopen(self.base_url + '/health', timeout=5) as r:
                    if r.status == 200:
                        return time.time() - t0
            except Exception:
                time.sleep(2)
        raise RuntimeError(f'llama-server nao respondeu /health em {timeout_s}s\\n{tail_text(log_path)}')

    def chat(self, system, user, max_tokens=1024, temperature=0.0, top_p=None, top_k=None, tools=None, reasoning_effort=None, timeout_s=REQ_TIMEOUT_S):
        body_req = {
            'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}],
            'max_tokens': max_tokens,
            'temperature': temperature,
            'stream': False,
        }
        if top_p is not None:
            body_req['top_p'] = top_p
        if top_k is not None:
            body_req['top_k'] = top_k
        if tools is not None:
            body_req['tools'] = tools
        if reasoning_effort is not None:
            body_req['chat_template_kwargs'] = {'reasoning_effort': reasoning_effort}
        payload = json.dumps(body_req).encode('utf-8')
        req = urllib.request.Request(self.base_url + '/v1/chat/completions', data=payload, headers={'Content-Type': 'application/json'})
        t0 = time.time()
        with urllib.request.urlopen(req, timeout=timeout_s) as r:
            body = json.loads(r.read().decode('utf-8'))
        dt = time.time() - t0
        choice = body['choices'][0]
        msg = choice['message']
        txt = msg.get('content') or ''
        reasoning = msg.get('reasoning_content') or msg.get('reasoning') or ''
        tool_calls = msg.get('tool_calls') or []
        finish_reason = choice.get('finish_reason')
        usage = body.get('usage') or {}
        ct = usage.get('completion_tokens', 0)
        timings = dict(body.get('timings') or {})
        timings['finish_reason'] = finish_reason
        timings['has_reasoning_content'] = bool(reasoning)
        timings['reasoning_chars'] = len(reasoning)
        timings['content_empty'] = not bool(txt.strip())
        timings['truncated'] = (finish_reason == 'length')
        return {'content': txt, 'reasoning': reasoning, 'tool_calls': tool_calls, 'completion_tokens': ct, 'latency_s': dt, 'timings': timings}
"""

    # Reusa exatamente as mesmas 10 tarefas e graders auditados do P43 para comparacao direta.
    import ast as _ast
    p43_src = (HERE.parent / "p43-muse-glimmer-config" / "build_p43_notebook.py").read_text(encoding="utf-8")
    t_start = p43_src.index("    code_tasks = ")
    g_start = p43_src.index("    code_graders = ")
    m_start = p43_src.index("    code_matrix = ")
    code_tasks = _ast.literal_eval(p43_src[t_start:g_start].split("=", 1)[1].strip())
    code_graders = _ast.literal_eval(p43_src[g_start:m_start].split("=", 1)[1].strip())
    code_graders = code_graders.replace("__P43_OK_", "__GMAX_OK_").replace("p43_exec_", "gmax_exec_")
    code_graders = code_graders.replace("c['name'] == 'baseline_p38'", "c['name'] == 'p43_q4k_low_t0'").replace("venceu baseline_p38:", "venceu p43_q4k_low_t0:")

    code_matrix = """FULL_CONFIGS = [
    {'name': 'p43_q4k_low_t0', 'model_key': 'q4_k', 'ctx': 4096, 'reasoning_effort': 'low', 'max_tokens': 1024, 'temperature': 0.0, 'tool_format': 'json_prompt'},
    {'name': 'q6kxl_low_t0', 'model_key': 'q6_k_xl', 'ctx': 4096, 'reasoning_effort': 'low', 'max_tokens': 1024, 'temperature': 0.0, 'tool_format': 'json_prompt'},
    {'name': 'q6kxl_meta_t10', 'model_key': 'q6_k_xl', 'ctx': 4096, 'reasoning_effort': 'low', 'max_tokens': 1024, 'temperature': 1.0, 'top_p': 0.95, 'top_k': 64, 'tool_format': 'json_prompt'},
]

SUBSET_CONFIGS = FULL_CONFIGS[:2]

CTX_PROBE_PLAN = [
    ('q6_k_xl', 16384, None),
    ('q6_k_xl', 32768, None),
    ('q6_k_xl', 65536, 'q8_0'),
    ('q6_k_xl', 131072, 'q8_0'),
    ('q4_k', 65536, 'q8_0'),
    ('q4_k', 131072, 'q8_0'),
]


def run_ctx_code_probe(chat_fn, model_key, ctx_size, kv_type=None, max_tokens=1024, timeout_s=REQ_TIMEOUT_S):
    t = TASK_BY_ID['c04_corrigir_path_cache']
    filler_unit = 'Contexto auxiliar de repositorio sintetico para medir atencao em janela longa. '
    target_chars = min(int(ctx_size * 2.0), 280000)
    reps = (target_chars // len(filler_unit)) + 1
    filler = (filler_unit * reps)[:target_chars]
    marker = f'TAG-{ctx_size}-GMAX'
    user = f'Marcador do projeto: {marker}. {filler}\\n\\nAgora ignore o texto auxiliar acima e resolva apenas isto:\\n{t["user"]}'
    resp = chat_fn(t['system'], user, max_tokens=max_tokens, temperature=0.0, reasoning_effort='low', timeout_s=timeout_s)
    code = extract_python_code(resp['content'])
    ok, detail = run_code_tests_isolated(code, t['func_name'], t['tests'])
    tm = resp['timings']
    return {
        'model_key': model_key,
        'ctx': ctx_size,
        'kv_type': kv_type or 'f16_default',
        'prompt_chars': len(user),
        'ok': ok,
        'detail': detail,
        'finish_reason': tm.get('finish_reason'),
        'truncated': bool(tm.get('truncated')),
        'latency_s': round(resp['latency_s'], 2),
        'completion_tokens': resp['completion_tokens'],
        'prompt_per_second': round(tm['prompt_per_second'], 2) if isinstance(tm.get('prompt_per_second'), (int, float)) else None,
        'predicted_per_second': round(tm['predicted_per_second'], 2) if isinstance(tm.get('predicted_per_second'), (int, float)) else None,
        'vram_mb': vram_mb(),
    }


def save_summary(summary):
    w_name, w_reason = pick_winner(summary.get('configs', []))
    summary['winner'] = w_name
    summary['winner_reason'] = w_reason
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

    def mock_chat(system, user, max_tokens=1024, temperature=0.0, top_p=None, top_k=None, tools=None, reasoning_effort=None, timeout_s=REQ_TIMEOUT_S):
        for tid, t in TASK_BY_ID.items():
            if t['user'] in user:
                return {'content': GOLD_BY_ID[tid], 'reasoning': '', 'tool_calls': [], 'completion_tokens': 40, 'latency_s': 0.02, 'timings': {'prompt_per_second': 140.0, 'predicted_per_second': 15.0, 'finish_reason': 'stop', 'truncated': False, 'content_empty': False, 'has_reasoning_content': False, 'reasoning_chars': 0}}
        return {'content': '', 'reasoning': '', 'tool_calls': [], 'completion_tokens': 0, 'latency_s': 0.01, 'timings': {'finish_reason': 'stop'}}

    cfgs = FULL_CONFIGS if MODE == 'full' else SUBSET_CONFIGS
    summary = {'mode': f'smoke_{MODE}', 'llama_cpp_tag': LLAMA_TAG, 'configs': [], 'context_probes': [], 'dflash_probe': {'status': 'mock_skipped'}}
    for c in cfgs:
        summary['configs'].append(eval_config(mock_chat, c, TASKS, vram_fn=lambda: [0, 0]))
    summary['context_probes'].append(run_ctx_code_probe(mock_chat, 'q6_k_xl', 16384))
    save_summary(summary)
    assert all(c['pass_rate'] == 1.0 for c in summary['configs']), summary['configs']
    assert summary['context_probes'][0]['ok'] is True
    print('GMAX SMOKE OK:', json.dumps({'mode': summary['mode'], 'winner': summary['winner'], 'n_configs': len(summary['configs'])}, ensure_ascii=False))
else:
    actual_image = os.environ.get('KAGGLE_DOCKER_IMAGE')
    if not actual_image or actual_image != AUDITED_IMAGE:
        raise RuntimeError(f'Imagem Kaggle ausente ou divergente: {actual_image} != {AUDITED_IMAGE}')
    print('KAGGLE_DOCKER_IMAGE OK:', actual_image, flush=True)
    gpu_snapshot('start')
    base_parent = '/tmp' if shutil.disk_usage('/tmp').free > shutil.disk_usage(OUT_DIR).free else str(OUT_DIR)
    work_root = pathlib.Path(tempfile.mkdtemp(prefix='gmax_', dir=base_parent))
    os.chmod(work_root, 0o700)
    # Um modelo principal por vez em disco: max = q6_k_xl (26.25GB) + dflash (1.88GB) + bins (~1.5-2GB) = ~30GB.
    min_disk = 33e9 if MODE == 'full' else 31e9
    free_b = shutil.disk_usage(work_root).free
    print(f'work_root={work_root} free_disk={free_b/1e9:.1f}GB min_required={min_disk/1e9:.1f}GB', flush=True)
    if free_b < min_disk:
        shutil.rmtree(work_root, ignore_errors=True)
        raise RuntimeError(f'Disco insuficiente em {work_root}: livre={free_b/1e9:.1f}GB < {min_disk/1e9:.1f}GB')
    bin_dir = work_root / 'llama_bin'
    model_paths = {}
    summary = {
        'mode': f'gpu_2xt4_maxvram_{MODE}',
        'image': actual_image,
        'llama_cpp_tag': LLAMA_TAG,
        'models_manifest': MODELS,
        'configs': [],
        'context_probes': [],
        'dflash_probe': {'status': 'not_run'},
        'timings_meta': {},
        'server_loads': [],
    }
    proc, log_fh, active_sig = None, None, None
    port_seq = 18180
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

        def ensure_model(model_key):
            if model_key in model_paths:
                return model_paths[model_key]
            spec = MODELS[model_key]
            dest = work_root / spec['filename']
            url = f"https://huggingface.co/{spec['repo_id']}/resolve/{spec['revision']}/{spec['filename']}"
            tm0 = time.time()
            download_verified(url, dest, spec['size'], spec['sha256'], model_key)
            dl_s = round(time.time() - tm0, 1)
            summary['timings_meta'][f'download_{model_key}_s'] = dl_s
            model_paths[model_key] = dest
            print(f'Download {model_key} OK em {dl_s}s ({spec["size"]/1e9:.2f} GB)', flush=True)
            return dest

        def ensure_server(model_key, ctx_size, reasoning_effort, draft_key=None, kv_type=None):
            global proc, log_fh, active_sig, port_seq
            eff_kv = kv_type if (kv_type and help_info.get('has_ctk') and help_info.get('has_ctv')) else None
            sig = (model_key, ctx_size, reasoning_effort, draft_key, eff_kv)
            if proc is not None and proc.poll() is None and active_sig == sig:
                return client
            stop_server(proc, log_fh)
            proc, log_fh, active_sig = None, None, None
            mp = ensure_model(model_key)
            dp = ensure_model(draft_key) if draft_key else None
            port_seq += 1
            tag = f"{model_key}-c{ctx_size}-{reasoning_effort}{'-'+eff_kv if eff_kv else ''}{'-df' if draft_key else ''}"
            log_p = OUT_DIR / f"llama-{tag}.log"
            proc, log_fh = start_server(exe_path, verified_lib_dirs, mp, ctx_size, reasoning_effort, port=port_seq, log_path=log_p, host_cuda_dirs=host_cuda_dirs, draft_path=dp, kv_type=eff_kv)
            cli = ServerClient(f'http://127.0.0.1:{port_seq}')
            load_s = round(cli.wait_healthy(timeout_s=360, proc=proc, log_path=log_p), 1)
            vram_now = vram_mb()
            print(f'Server ready {sig} load={load_s}s VRAM={vram_now} sum={sum(vram_now)}MB', flush=True)
            if len(vram_now) < 2 or not all(v > 1000 for v in vram_now[:2]):
                raise RuntimeError(f'VRAM invalida apos load {sig}: {vram_now}')
            summary['server_loads'].append({'sig': list(sig), 'load_s': load_s, 'vram_ready_mb': vram_now, 'vram_sum_mb': sum(vram_now)})
            active_sig = sig
            return cli

        def drop_model(model_key):
            global proc, log_fh, active_sig
            p = model_paths.pop(model_key, None)
            if p is not None and active_sig and active_sig[0] == model_key:
                stop_server(proc, log_fh)
                proc, log_fh, active_sig = None, None, None
            if p is not None and p.exists():
                p.unlink()
                print(f'Dropped {model_key} from work_root; free_disk={shutil.disk_usage(work_root).free/1e9:.1f}GB', flush=True)

        client = None
        cfgs = FULL_CONFIGS if MODE == 'full' else SUBSET_CONFIGS
        # Reordena para baixar um modelo principal por vez (pico disco ~29 GB em vez de ~45 GB).
        for idx, cfg in enumerate(cfgs):
            print(f'=== CONFIG {idx+1}/{len(cfgs)}: {cfg["name"]} ===', flush=True)
            if cfg['model_key'] == 'q6_k_xl' and 'q4_k' in model_paths:
                drop_model('q4_k')
            client = ensure_server(cfg['model_key'], cfg['ctx'], cfg['reasoning_effort'])
            # Warmup descartado para evitar distorcao de cold start em task 0 (ressalva P43)
            _ = client.chat('Responda apenas OK.', 'Warmup.', max_tokens=8, temperature=0.0, reasoning_effort='low', timeout_s=REQ_TIMEOUT_S)
            res = eval_config(client.chat, cfg, TASKS, vram_fn=vram_mb, timeout_s=REQ_TIMEOUT_S)
            summary['configs'].append(res)
            save_summary(summary)
            gpu_snapshot(f'after_{cfg["name"]}')

        def run_dflash_q6kxl():
            if not (help_info.get('has_spec_type') and help_info.get('has_draft_dflash') and help_info.get('has_model_draft')):
                summary['dflash_probe'] = {'status': 'skipped_unsupported', 'caps': help_info}
                save_summary(summary)
                return
            print('=== DFLASH-2 PROBE ON Q6_K_XL ===', flush=True)
            try:
                cli_df = ensure_server('q6_k_xl', 4096, 'low', draft_key='dflash_q4_k')
                _ = cli_df.chat('Responda apenas OK.', 'Warmup.', max_tokens=8, temperature=0.0, reasoning_effort='low', timeout_s=REQ_TIMEOUT_S)
                df_tasks = [TASK_BY_ID['c01_parse_data_br'], TASK_BY_ID['c04_corrigir_path_cache'], TASK_BY_ID['t01_buscar_log']]
                df_cfg = {'name': 'dflash_q6kxl_low_1024', 'model_key': 'q6_k_xl', 'ctx': 4096, 'reasoning_effort': 'low', 'max_tokens': 1024, 'temperature': 0.0, 'tool_format': 'json_prompt', 'draft': 'dflash_q4_k'}
                summary['dflash_probe'] = eval_config(cli_df.chat, df_cfg, df_tasks, vram_fn=vram_mb, timeout_s=REQ_TIMEOUT_S)
                summary['dflash_probe']['status'] = 'ok'
            except Exception as e:
                summary['dflash_probe'] = {'status': 'oom_or_error', 'error': f'{type(e).__name__}: {e}'[:360]}
                print(f'  DFLASH Q6_K_XL skipped/error: {type(e).__name__}: {e}', flush=True)
            save_summary(summary)

        dflash_done = False
        ctx_plan = CTX_PROBE_PLAN if MODE == 'full' else CTX_PROBE_PLAN[:2]
        failed_models = set()
        for mkey, csz, kvt in ctx_plan:
            if mkey == 'q4_k' and 'q6_k_xl' in model_paths:
                if MODE == 'full' and not dflash_done:
                    run_dflash_q6kxl()
                    dflash_done = True
                drop_model('q6_k_xl')
            if mkey in failed_models:
                summary['context_probes'].append({'model_key': mkey, 'ctx': csz, 'kv_type': kvt or 'f16_default', 'ok': False, 'detail': 'skipped_after_prev_fail'})
                save_summary(summary)
                continue
            print(f'=== CTX PROBE {mkey} ctx={csz} kv={kvt or "f16"} ===', flush=True)
            try:
                client = ensure_server(mkey, csz, 'low', kv_type=kvt)
                pr = run_ctx_code_probe(client.chat, mkey, csz, kv_type=kvt, max_tokens=1024, timeout_s=REQ_TIMEOUT_S)
                summary['context_probes'].append(pr)
                print(f'  CTX RESULT {mkey} {csz}: ok={pr["ok"]} tok={pr["completion_tokens"]} pp={pr["prompt_per_second"]} gen={pr["predicted_per_second"]} lat={pr["latency_s"]}s VRAM={pr["vram_mb"]} sum={sum(pr["vram_mb"])}MB', flush=True)
                if not pr['ok']:
                    print(f'  CTX FAIL DETAIL: {pr["detail"]}', flush=True)
            except Exception as e:
                summary['context_probes'].append({'model_key': mkey, 'ctx': csz, 'kv_type': kvt or 'f16_default', 'ok': False, 'detail': f'{type(e).__name__}: {e}'[:320]})
                print(f'  CTX ERROR {mkey} {csz}: {type(e).__name__}: {e}', flush=True)
                failed_models.add(mkey)
            save_summary(summary)

        if MODE == 'full' and not dflash_done:
            run_dflash_q6kxl()

        print('GLIMMER_MAXVRAM FINAL:', json.dumps({
            'mode': summary['mode'],
            'winner': summary['winner'],
            'winner_reason': summary['winner_reason'],
            'configs': [{k: c[k] for k in ('name', 'pass_rate', 'truncated_count', 'format_valid_rate', 'predicted_per_second_median', 'mean_latency_s', 'vram_mb')} for c in summary['configs']],
            'context_probes': [{k: p.get(k) for k in ('model_key', 'ctx', 'kv_type', 'ok', 'predicted_per_second', 'prompt_per_second', 'latency_s', 'vram_mb')} for p in summary['context_probes']],
            'dflash_status': (summary.get('dflash_probe') or {}).get('status'),
        }, ensure_ascii=False), flush=True)
    finally:
        stop_server(proc, log_fh)
        shutil.rmtree(work_root, ignore_errors=True)
"""

    nb = {
        "cells": [
            make_cell("markdown", md_intro, "gmax-intro"),
            make_cell("code", code_cfg, "gmax-cfg"),
            make_cell("code", code_infra, "gmax-infra"),
            make_cell("code", code_tasks, "gmax-tasks"),
            make_cell("code", code_graders, "gmax-graders"),
            make_cell("code", code_matrix, "gmax-matrix"),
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
