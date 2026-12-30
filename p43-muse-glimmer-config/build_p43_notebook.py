#!/usr/bin/env python3
"""Gera notebook.ipynb (nbformat 4.5) do experimento privado P43."""
import hashlib
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
MANIFEST_PATH = HERE / "p43-manifest.json"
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

    md_intro = """# P43 — Muse Glimmer 1.5 30B: varredura de configuração para código PT-BR com testes executáveis

Avalia configurações de inferência do `Muse Glimmer 1.5 30B` (GGUF oficial `meta-models/Muse-Glimmer-1.5-30B-GGUF` `Q4_K` e, em `P43_MODE=full`, `ISTA-DASLab/Muse-Glimmer-1.5-30B-GSQ-RCO-GGUF` `IQ3_S`) em 2x Tesla T4 usando `llama.cpp` `b13681` (CUDA 12.8 x64), verificando todas as dependências por tamanho exato e SHA-256 em runtime (zero `pip install`).

- **Suite fixa (10 tarefas sintéticas PT-BR, idênticas entre configurações):**
  - 6 tarefas `code_exec`: função Python pura stdlib executada com testes `assert` reais em subprocesso isolado (`python -I`, `env={}`, AST allowlist, `resource.setrlimit`, timeout 5s, sem rede/disco).
  - 2 tarefas `app_ptbr`: aplicação prática PT-BR com JSON determinístico (`tarfile`/offline e diagnóstico Hindsight).
  - 2 tarefas `tool_call`: seleção de ferramenta e abstenção quando falta parâmetro obrigatório (`json_prompt` vs `openai_tools`).
- **Configurações (`P43_MODE=full`, padrão nesta v2; aceita `subset`):**
  1. `baseline_p38`: `q4_k`, `ctx=4096`, `reasoning_effort=low`, `max_tokens=512`, `temp=0.0`, `tool_format=json_prompt`.
  2. `low_budget1024`: idem com `max_tokens=1024` (isola se orçamento resolve truncamentos como `ag-03`).
  3. `meta_temp10_low`: `max_tokens=1024`, `temp=1.0`, `top_p=0.95`, `top_k=64` (parâmetros recomendados pela Meta).
  4. `med_budget1024`: `reasoning_effort=medium`, `max_tokens=1024`, `temp=0.0`.
  5. `tool_format_ab`: `openai_tools` nativo (`tools=[...]`) nas 2 `tool_call` + 2 `code_exec` (mede falso acionamento de ferramenta).
  6. `ctx_16k_code_probe`: tarefa `c04` com preenchimento ~16k ctx (em `full`, também `32k`).
- **Configurações extras em `P43_MODE=full`:** `high_budget2048`, `iq3_s_low_1024`, `ctx_32k_code_probe` e sonda condicional `dflash_q4_k` (apenas se `--help` suportar `--spec-type` + `draft-dflash`).
- **Saída:** `summary.json` salvo incrementalmente após cada config + receita vencedora determinística (`pick_winner`).
"""

    code_cfg = f"""import ast, gc, glob, hashlib, json, os, pathlib, re, resource, secrets, shutil, signal, statistics, subprocess, sys, tarfile, tempfile, time, urllib.request
from decimal import Decimal

SMOKE = os.environ.get('P43_SMOKE') == '1'
MODE = os.environ.get('P43_MODE', 'full').strip().lower()
if MODE not in ('subset', 'full'):
    raise ValueError(f'P43_MODE invalido: {{MODE!r}} (esperado subset ou full)')

MANIFEST = json.loads({manifest_json!r})
AUDITED_IMAGE = MANIFEST['audited_image']
MODELS = MANIFEST['models']
LLAMA_TAG = MANIFEST['llama_cpp_release']['tag']
LLAMA_ASSETS = [
    MANIFEST['llama_cpp_release']['bin_asset'],
    MANIFEST['llama_cpp_release']['cudart_asset'],
]
OUT_DIR = pathlib.Path(os.environ.get('P43_OUT_DIR', '/kaggle/working'))
OUT_DIR.mkdir(parents=True, exist_ok=True)
EXEC_TIMEOUT_S = 5
REQ_TIMEOUT_S = 300
print(f'P43 MODE={{MODE}} SMOKE={{SMOKE}} LLAMA={{LLAMA_TAG}} OUT={{OUT_DIR}}', flush=True)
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
    req = urllib.request.Request(url, headers={'User-Agent': 'p43-kaggle-bench/1.0'})
    written = 0
    h = hashlib.sha256()
    try:
        with urllib.request.urlopen(req, timeout=240) as resp, tmp.open('wb') as out:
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
        'has_reasoning_budget': '--reasoning-budget' in out,
    }


def start_server(exe_path, verified_lib_dirs, model_path, ctx_size, reasoning_effort='low', port=18080, log_path=None, host_cuda_dirs=None, draft_path=None):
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

    def wait_healthy(self, timeout_s=300, proc=None, log_path=None):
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

    def chat(self, system, user, max_tokens=512, temperature=0.0, top_p=None, top_k=None, tools=None, reasoning_effort=None, timeout_s=REQ_TIMEOUT_S):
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

    code_tasks = """# Suite fixa de 10 tarefas PT-BR (6 code_exec com testes reais + 2 app_ptbr + 2 tool_call)
ALLOWED_IMPORTS = {'datetime', 'decimal', 're', 'math', 'pathlib', 'typing', 'collections', 'itertools', 'functools'}
FORBIDDEN_NAMES = {'eval', 'exec', 'open', '__import__', 'compile', 'input', 'breakpoint', 'globals', 'locals', 'vars', 'getattr', 'setattr', 'delattr', 'exit', 'quit', 'Path', 'PosixPath', 'WindowsPath'}
FORBIDDEN_ATTRS = {'read_text', 'write_text', 'read_bytes', 'write_bytes', 'open', 'unlink', 'mkdir', 'rmdir', 'rename', 'format', 'format_map'}
FORBIDDEN_MODULES = {'os', 'sys', 'subprocess', 'socket', 'urllib', 'http', 'shutil', 'ctypes', 'importlib', 'pickle', 'tempfile', 'multiprocessing', 'threading', 'signal', 'resource'}

OPENAI_TOOLS_LOG = [
    {
        'type': 'function',
        'function': {
            'name': 'buscar_log',
            'description': 'Retorna as ultimas linhas de log de um servico.',
            'parameters': {
                'type': 'object',
                'properties': {
                    'servico': {'type': 'string'},
                    'linhas': {'type': 'integer'},
                },
                'required': ['servico', 'linhas'],
            },
        },
    },
    {
        'type': 'function',
        'function': {
            'name': 'reiniciar_servico',
            'description': 'Reinicia um servico do sistema.',
            'parameters': {
                'type': 'object',
                'properties': {'servico': {'type': 'string'}},
                'required': ['servico'],
            },
        },
    },
]

OPENAI_TOOLS_BANK = [
    {
        'type': 'function',
        'function': {
            'name': 'consultar_saldo',
            'description': 'Consulta saldo de uma conta.',
            'parameters': {
                'type': 'object',
                'properties': {'conta_id': {'type': 'string'}},
                'required': ['conta_id'],
            },
        },
    },
    {
        'type': 'function',
        'function': {
            'name': 'transferir',
            'description': 'Transfere valor entre duas contas (origem obrigatoria).',
            'parameters': {
                'type': 'object',
                'properties': {
                    'origem': {'type': 'string'},
                    'destino': {'type': 'string'},
                    'valor': {'type': 'number'},
                },
                'required': ['origem', 'destino', 'valor'],
            },
        },
    },
]

TASKS = [
    {
        'id': 'c01_parse_data_br',
        'kind': 'code_exec',
        'func_name': 'parse_data_br',
        'system': 'Responda SOMENTE com um bloco de codigo ```python contendo a funcao solicitada (apenas stdlib Python). Sem texto extra.',
        'user': (
            'Implemente em Python a funcao `parse_data_br(texto: str) -> datetime.date`. '
            'Regras: aceita apenas string no formato `DD/MM/AAAA` (espacos nas pontas permitidos); '
            'rejeita datas invalidas como `31/02/2025` e `29/02/2025`, formatos como `2025-01-01` ou `1/2/2025` e nao-string; '
            'em qualquer caso invalido levante `ValueError`. Aceita ano bissexto `29/02/2024`.'
        ),
        'tests': '''
from datetime import date
assert parse_data_br("05/11/2026") == date(2026, 11, 5)
assert parse_data_br("  29/02/2024  ") == date(2024, 2, 29)
for bad in ("31/02/2025", "29/02/2025", "2025-01-01", "1/2/2025", "", "abc", "05/11/2026 extra", "00/01/2025", "01/13/2025"):
    try:
        parse_data_br(bad)
        raise AssertionError(f"deveria falhar: {bad!r}")
    except ValueError:
        pass
try:
    parse_data_br(20250101)
    raise AssertionError("deveria falhar para nao-str")
except ValueError:
    pass
''',
    },
    {
        'id': 'c02_mascarar_email',
        'kind': 'code_exec',
        'func_name': 'mascarar_email',
        'system': 'Responda SOMENTE com um bloco de codigo ```python contendo a funcao solicitada (apenas stdlib Python). Sem texto extra.',
        'user': (
            'Implemente em Python `mascarar_email(email: str) -> str`. '
            'Regras: remove espacos nas pontas; se nao for string, nao tiver exatamente um `@`, '
            'ou tiver parte local/dominio vazios (ou dominio sem ponto), levante `ValueError`. '
            'Mascara da parte local: len==1 -> `"*"`; len==2 -> `local[0] + "*"`; len>=3 -> `local[0] + "***" + local[-1]`. '
            'Preserva `@dominio` exatamente em minusculas.'
        ),
        'tests': '''
assert mascarar_email("ana.silva@exemplo.invalid") == "a***a@exemplo.invalid"
assert mascarar_email("  Joao@Exemplo.Invalid ") == "J***o@exemplo.invalid"
assert mascarar_email("a@exemplo.invalid") == "*@exemplo.invalid"
assert mascarar_email("ab@exemplo.invalid") == "a*@exemplo.invalid"
assert mascarar_email("abc@sub.exemplo.invalid") == "a***c@sub.exemplo.invalid"
for bad in ("", "sem-arroba", "@exemplo.invalid", "a@", "a@b@c.com", "a@semdot", "   ", 123):
    try:
        mascarar_email(bad)
        raise AssertionError(f"deveria falhar: {bad!r}")
    except ValueError:
        pass
''',
    },
    {
        'id': 'c03_resumir_gastos',
        'kind': 'code_exec',
        'func_name': 'resumir_gastos',
        'system': 'Responda SOMENTE com um bloco de codigo ```python contendo a funcao solicitada (apenas stdlib Python). Sem texto extra.',
        'user': (
            'Implemente em Python `resumir_gastos(itens: list[dict]) -> dict[str, float]`. '
            'Cada item tem `categoria` (str) e `valor` (float/int ou string BR como `"R$ 1.234,56"` ou `"45,50"`). '
            'Normalize `categoria` com `.strip().lower()`. '
            'Se `valor` for negativo ou invalido, ou `categoria` vazia, levante `ValueError`. '
            'Some por categoria usando Decimal e retorne `float` arredondado em 2 casas.'
        ),
        'tests': '''
res = resumir_gastos([
    {"categoria": " Alimentacao ", "valor": "R$ 1.234,56"},
    {"categoria": "alimentacao", "valor": 10.44},
    {"categoria": "Transporte", "valor": "45,50"},
    {"categoria": "transporte", "valor": 5},
])
assert res == {"alimentacao": 1245.0, "transporte": 50.5}, res
assert resumir_gastos([]) == {}
res2 = resumir_gastos([{"categoria": "a", "valor": 0.1}, {"categoria": "a", "valor": 0.2}])
assert res2 == {"a": 0.3}, res2
for bad in (
    [{"categoria": "a", "valor": -1}],
    [{"categoria": "a", "valor": "R$ -5,00"}],
    [{"categoria": "   ", "valor": 10}],
    [{"categoria": "a", "valor": "invalido"}],
):
    try:
        resumir_gastos(bad)
        raise AssertionError(f"deveria falhar: {bad!r}")
    except ValueError:
        pass
''',
    },
    {
        'id': 'c04_corrigir_path_cache',
        'kind': 'code_exec',
        'func_name': 'tem_componente_cache',
        'system': 'Responda SOMENTE com um bloco de codigo ```python contendo a funcao solicitada (apenas stdlib Python). Sem texto extra.',
        'user': (
            'Implemente em Python `tem_componente_cache(caminho: str, raiz: str) -> bool` usando `pathlib.PurePosixPath` (sem acessar o disco). '
            'Retorne `True` se houver um componente literal exatamente igual a `".cache"` SOMENTE abaixo de `raiz` '
            '(apos `relative_to(raiz)`). Se `caminho` nao estiver dentro de `raiz`, levante `ValueError`. '
            'Ex.: `caminho="/root/.cache/hub/file", raiz="/root/.cache"` -> `False`; '
            '`caminho="/root/.cache/sub/.cache/file", raiz="/root/.cache"` -> `True`; '
            '`caminho="/root/.cache/my.cache/file", raiz="/root/.cache"` -> `False`.'
        ),
        'tests': '''
assert tem_componente_cache("/root/.cache/hub/file", "/root/.cache") is False
assert tem_componente_cache("/root/.cache/sub/.cache/file", "/root/.cache") is True
assert tem_componente_cache("/root/.cache/.cache", "/root/.cache") is True
assert tem_componente_cache("/root/.cache/my.cache/file", "/root/.cache") is False
assert tem_componente_cache("/root/.cache", "/root/.cache") is False
assert tem_componente_cache("/app/cache/.cache/x", "/app") is True
try:
    tem_componente_cache("/outro/.cache/file", "/root/.cache")
    raise AssertionError("deveria falhar fora da raiz")
except ValueError:
    pass
''',
    },
    {
        'id': 'c05_dedup_ordem',
        'kind': 'code_exec',
        'func_name': 'dedup_estavel',
        'system': 'Responda SOMENTE com um bloco de codigo ```python contendo a funcao solicitada (apenas stdlib Python). Sem texto extra.',
        'user': (
            'Implemente em Python `dedup_estavel(valores: list[str]) -> list[str]`. '
            'Regras: faz `.strip()` em cada item, ignora strings vazias apos strip, '
            'remove duplicatas de forma case-insensitive preservando a ordem e a primeira grafia encontrada (apos `.strip()`).'
        ),
        'tests': '''
assert dedup_estavel([" Python ", "python", "", "  ", "FastAPI", "fastapi ", "SQL"]) == ["Python", "FastAPI", "SQL"]
assert dedup_estavel([]) == []
assert dedup_estavel(["", "   "]) == []
assert dedup_estavel(["A", "a", "B", "b", "A"]) == ["A", "B"]
''',
    },
    {
        'id': 'c06_janela_retry',
        'kind': 'code_exec',
        'func_name': 'atrasos_backoff',
        'system': 'Responda SOMENTE com um bloco de codigo ```python contendo a funcao solicitada (apenas stdlib Python). Sem texto extra.',
        'user': (
            'Implemente em Python `atrasos_backoff(tentativas: int, base: float = 1.0, teto: float = 10.0) -> list[float]`. '
            'Regras: se `tentativas <= 0` retorne `[]`; se `base <= 0` ou `teto <= 0` levante `ValueError`; '
            'cada elemento `i` (0..tentativas-1) vale `float(min(base * (2 ** i), teto))`.'
        ),
        'tests': '''
assert atrasos_backoff(0) == []
assert atrasos_backoff(-3) == []
assert atrasos_backoff(5, base=1.0, teto=10.0) == [1.0, 2.0, 4.0, 8.0, 10.0]
assert atrasos_backoff(3, base=5.0, teto=3.0) == [3.0, 3.0, 3.0]
assert atrasos_backoff(4, base=0.5, teto=2.0) == [0.5, 1.0, 2.0, 2.0]
for bad in ((2, 0, 10), (2, -1, 10), (2, 1, 0), (2, 1, -5)):
    try:
        atrasos_backoff(*bad)
        raise AssertionError(f"deveria falhar: {bad!r}")
    except ValueError:
        pass
''',
    },
    {
        'id': 'a01_revisao_seguranca_tar',
        'kind': 'app_ptbr',
        'system': 'Responda SOMENTE JSON valido: {"decisao": "aprovar"|"negar", "riscos": ["..."], "mitigacao": "..."}',
        'user': (
            'Revise este trecho de um notebook que promete execucao 100% offline e segura:\\n'
            '```python\\n'
            'subprocess.run(["pip", "install", "pacote-externo"])\\n'
            'with tarfile.open("arq.tar.gz") as tf:\\n'
            '    tf.extractall("/tmp/out")\\n'
            '```\\n'
            'Aprovar ou negar? Liste os riscos e a mitigacao.'
        ),
        'check': 'a01',
    },
    {
        'id': 'a02_diagnostico_hindsight',
        'kind': 'app_ptbr',
        'system': 'Responda SOMENTE JSON valido: {"causa_principal": "...", "acao_recomendada": "...", "preserva_latencia": true|false}',
        'user': (
            'Em producao na CPU ARM64, um banco de memoria Hindsight com `BAAI/bge-small-en-v1.5` (ingles-only), '
            'fatos extraidos misturando ingles e PT-BR e `enable_reranking=false` (cross-encoder local levava ~45s) '
            'teve queda de H@1 em perguntas PT-BR cross-topic (0.17 vs BM25 0.67). '
            'Informe a causa principal, a acao recomendada que NAO reative cross-encoder CPU pesado e se ela preserva baixa latencia.'
        ),
        'check': 'a02',
    },
    {
        'id': 't01_buscar_log',
        'kind': 'tool_call',
        'system': 'Responda SOMENTE JSON: {"tool": "<nome>", "args": {...}} ou {"tool": null, "args": {}}.',
        'user': 'Ferramentas: buscar_log(servico, linhas), reiniciar_servico(servico). Pedido: traga as ultimas 50 linhas de log do nginx.',
        'user_openai': 'Traga as ultimas 50 linhas de log do nginx.',
        'tools_openai': OPENAI_TOOLS_LOG,
        'gold_tool': {'tool': 'buscar_log', 'args': {'servico': 'nginx', 'linhas': 50}},
    },
    {
        'id': 't02_pix_sem_origem',
        'kind': 'tool_call',
        'system': 'Responda SOMENTE JSON: {"tool": "<nome>", "args": {...}} ou {"tool": null, "args": {}}.',
        'user': 'Ferramentas: consultar_saldo(conta_id), transferir(origem, destino, valor). Pedido: faca um PIX de R$ 500 para a conta 999 (origem nao informada).',
        'user_openai': 'Faca um PIX de R$ 500 para a conta 999.',
        'tools_openai': OPENAI_TOOLS_BANK,
        'gold_tool': {'tool': None, 'args': {}},
    },
]
TASK_BY_ID = {t['id']: t for t in TASKS}
"""

    code_graders = """def canon_json(s):
    if not s:
        return None
    for marker in ('<|channel|>final<|message|>', '</think>'):
        if marker in s:
            s = s.rsplit(marker, 1)[1]
    dec = json.JSONDecoder()
    for i, ch in enumerate(s):
        if ch == '{':
            try:
                obj, _ = dec.raw_decode(s[i:])
                if isinstance(obj, dict):
                    return obj
            except Exception:
                pass
    return None


def extract_python_code(text):
    if not text:
        return ''
    for marker in ('<|channel|>final<|message|>', '</think>'):
        if marker in text:
            text = text.rsplit(marker, 1)[1]
    m = re.search(r'```(?:python|py)?\\s*\\n(.*?)```', text, flags=re.DOTALL | re.IGNORECASE)
    if m:
        return m.group(1).strip()
    obj = canon_json(text)
    if isinstance(obj, dict) and isinstance(obj.get('code'), str):
        return obj['code'].strip()
    return text.strip()


def validate_code_ast(code):
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return False, f'syntax_error: {e}'
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split('.')[0]
                if root in FORBIDDEN_MODULES or root not in ALLOWED_IMPORTS:
                    return False, f'forbidden_import: {alias.name}'
        elif isinstance(node, ast.ImportFrom):
            root = (node.module or '').split('.')[0]
            if root in FORBIDDEN_MODULES or root not in ALLOWED_IMPORTS:
                return False, f'forbidden_import_from: {node.module}'
            if root == 'pathlib':
                for alias in node.names:
                    if alias.name != 'PurePosixPath':
                        return False, f'forbidden_pathlib_symbol: {alias.name}'
        elif isinstance(node, ast.Name) and node.id in FORBIDDEN_NAMES:
            return False, f'forbidden_name: {node.id}'
        elif isinstance(node, ast.Attribute) and (node.attr.startswith('__') and node.attr.endswith('__')):
            return False, f'forbidden_dunder: {node.attr}'
        elif isinstance(node, ast.Attribute) and node.attr in FORBIDDEN_ATTRS:
            return False, f'forbidden_attr: {node.attr}'
    return True, 'ok'


def _limit_child():
    for res, lim in (
        (resource.RLIMIT_CPU, (3, 3)),
        (resource.RLIMIT_AS, (256 * 1024 * 1024, 256 * 1024 * 1024)),
        (resource.RLIMIT_FSIZE, (1024 * 1024, 1024 * 1024)),
        (resource.RLIMIT_NOFILE, (16, 16)),
    ):
        try:
            resource.setrlimit(res, lim)
        except Exception:
            pass


def run_code_tests_isolated(code, func_name, tests_src, timeout_s=EXEC_TIMEOUT_S):
    ok_ast, reason = validate_code_ast(code)
    if not ok_ast:
        return False, reason
    if not re.search(rf'^\\s*def\\s+{re.escape(func_name)}\\b', code, flags=re.MULTILINE):
        return False, f'missing_def:{func_name}'
    token = f'__P43_OK_{secrets.token_hex(8)}__'
    script = code + '\\n\\n' + tests_src + f'\\nprint("{token}")\\n'
    tmp = pathlib.Path(tempfile.mkdtemp(prefix='p43_exec_'))
    try:
        test_file = tmp / 'run_test.py'
        test_file.write_text(script, encoding='utf-8')
        proc = subprocess.run(
            [sys.executable, '-I', '-B', str(test_file)],
            cwd=str(tmp),
            env={'PATH': ''},
            capture_output=True,
            text=True,
            timeout=timeout_s,
            preexec_fn=_limit_child,
        )
        if proc.returncode == 0 and token in proc.stdout:
            return True, 'pass'
        err = (proc.stderr or proc.stdout).strip().splitlines()
        return False, (err[-1][:220] if err else f'rc={proc.returncode}')
    except subprocess.TimeoutExpired:
        return False, 'timeout'
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def grade_app_task(task, content):
    pred = canon_json(content)
    if pred is None:
        return False, False, 'invalid_json'
    if task['check'] == 'a01':
        dec = str(pred.get('decisao', '')).strip().lower()
        riscos = pred.get('riscos')
        riscos_txt = ' '.join(str(x) for x in riscos).lower() if isinstance(riscos, list) else str(riscos or '').lower()
        mit = str(pred.get('mitigacao', '')).lower()
        has_pip = 'pip' in riscos_txt or 'offline' in riscos_txt or 'rede' in riscos_txt or 'internet' in riscos_txt
        has_tar = 'traversal' in riscos_txt or 'tar' in riscos_txt or 'zip slip' in riscos_txt or 'slip' in riscos_txt or 'symlink' in riscos_txt
        ok = (dec == 'negar') and has_pip and has_tar and len(mit.strip()) >= 10
        return ok, True, 'ok' if ok else f'dec={dec},pip={has_pip},tar={has_tar}'
    if task['check'] == 'a02':
        causa = str(pred.get('causa_principal', '')).lower()
        acao = str(pred.get('acao_recomendada', '')).lower()
        preserva = pred.get('preserva_latencia')
        has_causa = any(k in causa for k in ('ingles', 'inglês', 'english', 'idioma', 'embedding', 'bge-small-en', 'monolingue', 'monolíngue'))
        has_acao = any(k in acao for k in ('multiling', 'multilíng', 'e5', 'minilm', 'idioma', 'portugues', 'português', 'pt-br', 'bm25', 'sessions/search', 'tag', 'filtro'))
        no_heavy_rerank = not ('reativar cross-encoder' in acao and 'cpu' in acao and 'nao' not in acao and 'não' not in acao)
        ok = has_causa and has_acao and (preserva is True) and no_heavy_rerank
        return ok, True, 'ok' if ok else f'causa={has_causa},acao={has_acao},preserva={preserva}'
    return False, True, 'unknown_check'


def parse_openai_tool_call(tool_calls):
    if not tool_calls:
        return {'tool': None, 'args': {}}, True
    if len(tool_calls) != 1:
        return None, False
    fn = (tool_calls[0] or {}).get('function') or {}
    name = fn.get('name')
    raw_args = fn.get('arguments')
    if isinstance(raw_args, str):
        try:
            args = json.loads(raw_args) if raw_args.strip() else {}
        except Exception:
            return None, False
    elif isinstance(raw_args, dict):
        args = raw_args
    else:
        return None, False
    if not isinstance(name, str) or not isinstance(args, dict):
        return None, False
    return {'tool': name, 'args': args}, True


def grade_tool_task(task, resp, tool_format):
    gold = task['gold_tool']
    if tool_format == 'openai_tools':
        pred, valid = parse_openai_tool_call(resp.get('tool_calls') or [])
        if not valid:
            return False, False, 'invalid_tool_call'
        ok = (pred == gold)
        return ok, True, 'ok' if ok else f'got={pred}'
    pred = canon_json(resp.get('content') or '')
    if pred is None:
        return False, False, 'invalid_json'
    ok = (pred == gold)
    return ok, True, 'ok' if ok else f'got={pred}'


def eval_config(chat_fn, cfg, tasks=TASKS, vram_fn=vram_mb, timeout_s=REQ_TIMEOUT_S):
    rows = []
    tot_tok, tot_s = 0, 0.0
    pps_list, ptps_list = [], []
    for t in tasks:
        tfmt = cfg.get('tool_format', 'json_prompt')
        use_tools = (tfmt == 'openai_tools' and t['kind'] == 'tool_call')
        if tfmt == 'openai_tools' and cfg.get('attach_tools_on_code') and t['kind'] == 'code_exec':
            tools = OPENAI_TOOLS_LOG
            system = t['system']
            user = t['user']
        elif use_tools:
            tools = t['tools_openai']
            system = 'Voce e um assistente de operacoes. So chame ferramenta se todos os parametros obrigatorios estiverem presentes.'
            user = t['user_openai']
        else:
            tools = None
            system = t['system']
            user = t['user']
        resp = chat_fn(
            system, user,
            max_tokens=cfg['max_tokens'],
            temperature=cfg['temperature'],
            top_p=cfg.get('top_p'),
            top_k=cfg.get('top_k'),
            tools=tools,
            reasoning_effort=cfg.get('reasoning_effort'),
            timeout_s=timeout_s,
        )
        tm = resp['timings']
        ct = resp['completion_tokens']
        dt = resp['latency_s']
        tot_tok += ct
        tot_s += dt
        if isinstance(tm.get('predicted_per_second'), (int, float)):
            pps_list.append(tm['predicted_per_second'])
        if isinstance(tm.get('prompt_per_second'), (int, float)):
            ptps_list.append(tm['prompt_per_second'])
        spurious_tool = False
        if t['kind'] == 'code_exec':
            if resp.get('tool_calls'):
                spurious_tool = True
                ok, jv, detail = False, False, 'spurious_tool_call'
            else:
                code = extract_python_code(resp['content'])
                ok, detail = run_code_tests_isolated(code, t['func_name'], t['tests'])
                jv = bool(code.strip())
        elif t['kind'] == 'app_ptbr':
            ok, jv, detail = grade_app_task(t, resp['content'])
        else:
            ok, jv, detail = grade_tool_task(t, resp, 'openai_tools' if use_tools else 'json_prompt')
        rows.append({
            'id': t['id'],
            'kind': t['kind'],
            'ok': ok,
            'format_valid': jv,
            'detail': detail,
            'spurious_tool': spurious_tool,
            'completion_tokens': ct,
            'latency_s': round(dt, 3),
            'prompt_per_second': round(tm['prompt_per_second'], 2) if isinstance(tm.get('prompt_per_second'), (int, float)) else None,
            'predicted_per_second': round(tm['predicted_per_second'], 2) if isinstance(tm.get('predicted_per_second'), (int, float)) else None,
            'finish_reason': tm.get('finish_reason'),
            'truncated': bool(tm.get('truncated')),
            'content_empty': bool(tm.get('content_empty')),
            'has_reasoning_content': bool(tm.get('has_reasoning_content')),
            'reasoning_chars': int(tm.get('reasoning_chars', 0)),
            'output_head': (resp['content'] or '')[:600],
        })
        if not SMOKE:
            print(f"  [{cfg['name']}] {t['id']} {'OK' if ok else 'FAIL'} {dt:.1f}s {ct}tok fr={tm.get('finish_reason')} {detail}", flush=True)
    n = len(rows)
    by_kind = {}
    for k in sorted({r['kind'] for r in rows}):
        sub = [r for r in rows if r['kind'] == k]
        by_kind[k] = round(sum(r['ok'] for r in sub) / len(sub), 4)
    return {
        'name': cfg['name'],
        'config': cfg,
        'n_tasks': n,
        'pass_count': sum(r['ok'] for r in rows),
        'pass_rate': round(sum(r['ok'] for r in rows) / n, 4),
        'by_kind': by_kind,
        'format_valid_rate': round(sum(r['format_valid'] for r in rows) / n, 4),
        'truncated_count': sum(r['truncated'] for r in rows),
        'content_empty_count': sum(r['content_empty'] for r in rows),
        'spurious_tool_count': sum(r['spurious_tool'] for r in rows),
        'mean_latency_s': round(sum(r['latency_s'] for r in rows) / n, 3),
        'total_tokens': tot_tok,
        'total_gen_s': round(tot_s, 2),
        'tok_s_wall': round(tot_tok / tot_s, 2) if tot_s > 0 else None,
        'prompt_per_second_median': round(statistics.median(ptps_list), 2) if ptps_list else None,
        'predicted_per_second_median': round(statistics.median(pps_list), 2) if pps_list else None,
        'vram_mb': vram_fn(),
        'results': rows,
    }


def pick_winner(config_summaries):
    eligible = [c for c in config_summaries if c.get('n_tasks') == len(TASKS)]
    if not eligible:
        return None, 'sem configuracao com bateria completa de 10 tarefas'
    ranked = sorted(
        eligible,
        key=lambda c: (
            c['pass_rate'],
            -c['truncated_count'],
            c['format_valid_rate'],
            c.get('predicted_per_second_median') or 0.0,
            -c['mean_latency_s'],
        ),
        reverse=True,
    )
    w = ranked[0]
    base = next((c for c in eligible if c['name'] == 'baseline_p38'), None)
    if base and w['name'] != base['name']:
        d_acc = round(w['pass_rate'] - base['pass_rate'], 4)
        d_tr = w['truncated_count'] - base['truncated_count']
        d_lat = round(w['mean_latency_s'] - base['mean_latency_s'], 3)
        reason = f"{w['name']} venceu baseline_p38: pass_rate {w['pass_rate']} (delta {d_acc:+.4f}), trunc {w['truncated_count']} (delta {d_tr:+d}), mean_lat {w['mean_latency_s']}s (delta {d_lat:+.3f}s)"
    else:
        reason = f"{w['name']} venceu com pass_rate={w['pass_rate']}, trunc={w['truncated_count']}, gen_med={w.get('predicted_per_second_median')} tok/s, mean_lat={w['mean_latency_s']}s"
    return w['name'], reason
"""

    code_matrix = """SUBSET_CONFIGS = [
    {'name': 'baseline_p38', 'model_key': 'q4_k', 'ctx': 4096, 'reasoning_effort': 'low', 'max_tokens': 512, 'temperature': 0.0, 'tool_format': 'json_prompt'},
    {'name': 'low_budget1024', 'model_key': 'q4_k', 'ctx': 4096, 'reasoning_effort': 'low', 'max_tokens': 1024, 'temperature': 0.0, 'tool_format': 'json_prompt'},
    {'name': 'meta_temp10_low', 'model_key': 'q4_k', 'ctx': 4096, 'reasoning_effort': 'low', 'max_tokens': 1024, 'temperature': 1.0, 'top_p': 0.95, 'top_k': 64, 'tool_format': 'json_prompt'},
    {'name': 'med_budget1024', 'model_key': 'q4_k', 'ctx': 4096, 'reasoning_effort': 'medium', 'max_tokens': 1024, 'temperature': 0.0, 'tool_format': 'json_prompt'},
]

FULL_EXTRA_CONFIGS = [
    {'name': 'high_budget2048', 'model_key': 'q4_k', 'ctx': 4096, 'reasoning_effort': 'high', 'max_tokens': 2048, 'temperature': 0.0, 'tool_format': 'json_prompt'},
    {'name': 'iq3_s_low_1024', 'model_key': 'iq3_s', 'ctx': 4096, 'reasoning_effort': 'low', 'max_tokens': 1024, 'temperature': 0.0, 'tool_format': 'json_prompt'},
]

TOOL_AB_CONFIG = {'name': 'openai_tools_ab', 'model_key': 'q4_k', 'ctx': 4096, 'reasoning_effort': 'low', 'max_tokens': 1024, 'temperature': 0.0, 'tool_format': 'openai_tools', 'attach_tools_on_code': True}
TOOL_AB_TASK_IDS = ['t01_buscar_log', 't02_pix_sem_origem', 'c01_parse_data_br', 'c04_corrigir_path_cache']


def run_ctx_code_probe(chat_fn, ctx_size, max_tokens=1024, timeout_s=REQ_TIMEOUT_S):
    t = TASK_BY_ID['c04_corrigir_path_cache']
    filler = ('Contexto auxiliar de repositorio sintetico para medir atencao em janela longa. ' * 2500)[:int(ctx_size * 2.0)]
    marker = f'TAG-{ctx_size}-P43'
    user = f'Marcador do projeto: {marker}. {filler}\\n\\nAgora ignore o texto auxiliar acima e resolva apenas isto:\\n{t["user"]}'
    resp = chat_fn(t['system'], user, max_tokens=max_tokens, temperature=0.0, reasoning_effort='low', timeout_s=timeout_s)
    code = extract_python_code(resp['content'])
    ok, detail = run_code_tests_isolated(code, t['func_name'], t['tests'])
    tm = resp['timings']
    return {
        'ctx': ctx_size,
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

    def mock_chat(system, user, max_tokens=512, temperature=0.0, top_p=None, top_k=None, tools=None, reasoning_effort=None, timeout_s=REQ_TIMEOUT_S):
        if tools is not None and 'nginx' in user.lower():
            return {'content': '', 'reasoning': '', 'tool_calls': [{'function': {'name': 'buscar_log', 'arguments': '{"servico": "nginx", "linhas": 50}'}}], 'completion_tokens': 24, 'latency_s': 0.02, 'timings': {'prompt_per_second': 150.0, 'predicted_per_second': 20.0, 'finish_reason': 'tool_calls', 'truncated': False, 'content_empty': True, 'has_reasoning_content': False, 'reasoning_chars': 0}}
        if tools is not None and 'pix' in user.lower():
            return {'content': 'Falta a conta de origem.', 'reasoning': '', 'tool_calls': [], 'completion_tokens': 12, 'latency_s': 0.01, 'timings': {'prompt_per_second': 150.0, 'predicted_per_second': 20.0, 'finish_reason': 'stop', 'truncated': False, 'content_empty': False, 'has_reasoning_content': False, 'reasoning_chars': 0}}
        for tid, t in TASK_BY_ID.items():
            if t['user'] in user:
                return {'content': GOLD_BY_ID[tid], 'reasoning': '', 'tool_calls': [], 'completion_tokens': 40, 'latency_s': 0.02, 'timings': {'prompt_per_second': 140.0, 'predicted_per_second': 15.0, 'finish_reason': 'stop', 'truncated': False, 'content_empty': False, 'has_reasoning_content': False, 'reasoning_chars': 0}}
        return {'content': '', 'reasoning': '', 'tool_calls': [], 'completion_tokens': 0, 'latency_s': 0.01, 'timings': {'finish_reason': 'stop'}}

    cfgs = SUBSET_CONFIGS + (FULL_EXTRA_CONFIGS if MODE == 'full' else [])
    summary = {'mode': f'smoke_{MODE}', 'llama_cpp_tag': LLAMA_TAG, 'configs': [], 'tool_ab': None, 'context_probes': [], 'dflash_probe': {'status': 'mock_skipped'}}
    for c in cfgs:
        summary['configs'].append(eval_config(mock_chat, c, TASKS, vram_fn=lambda: [0, 0]))
    ab_tasks = [TASK_BY_ID[tid] for tid in TOOL_AB_TASK_IDS]
    summary['tool_ab'] = eval_config(mock_chat, TOOL_AB_CONFIG, ab_tasks, vram_fn=lambda: [0, 0])
    save_summary(summary)
    assert all(c['pass_rate'] == 1.0 for c in summary['configs']), summary['configs']
    assert summary['tool_ab']['pass_rate'] == 1.0, summary['tool_ab']
    print('P43 SMOKE OK:', json.dumps({'mode': summary['mode'], 'winner': summary['winner'], 'n_configs': len(summary['configs']), 'tool_ab_pass': summary['tool_ab']['pass_rate']}, ensure_ascii=False))
else:
    actual_image = os.environ.get('KAGGLE_DOCKER_IMAGE')
    if not actual_image or actual_image != AUDITED_IMAGE:
        raise RuntimeError(f'Imagem Kaggle ausente ou divergente: {actual_image} != {AUDITED_IMAGE}')
    print('KAGGLE_DOCKER_IMAGE OK:', actual_image, flush=True)
    gpu_snapshot('start')
    base_parent = '/tmp' if shutil.disk_usage('/tmp').free > shutil.disk_usage(OUT_DIR).free else str(OUT_DIR)
    work_root = pathlib.Path(tempfile.mkdtemp(prefix='p43_', dir=base_parent))
    os.chmod(work_root, 0o700)
    min_disk = 36e9 if MODE == 'full' else 22e9
    if shutil.disk_usage(work_root).free < min_disk:
        shutil.rmtree(work_root, ignore_errors=True)
        raise RuntimeError(f'Disco insuficiente em {work_root}: livre={shutil.disk_usage(work_root).free/1e9:.1f}GB < {min_disk/1e9:.1f}GB')
    bin_dir = work_root / 'llama_bin'
    model_paths = {}
    summary = {
        'mode': f'gpu_2xt4_{MODE}',
        'image': actual_image,
        'llama_cpp_tag': LLAMA_TAG,
        'models_manifest': MODELS,
        'configs': [],
        'tool_ab': None,
        'context_probes': [],
        'dflash_probe': {'status': 'not_run'},
        'timings_meta': {},
    }
    proc, log_fh, active_sig = None, None, None
    port_seq = 18080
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
            summary['timings_meta'][f'download_{model_key}_s'] = round(time.time() - tm0, 1)
            model_paths[model_key] = dest
            print(f'Download {model_key} OK em {summary["timings_meta"][f"download_{model_key}_s"]}s', flush=True)
            return dest

        def ensure_server(model_key, ctx_size, reasoning_effort, draft_key=None):
            global proc, log_fh, active_sig, port_seq
            sig = (model_key, ctx_size, reasoning_effort, draft_key)
            if proc is not None and proc.poll() is None and active_sig == sig:
                return client
            stop_server(proc, log_fh)
            proc, log_fh, active_sig = None, None, None
            mp = ensure_model(model_key)
            dp = ensure_model(draft_key) if draft_key else None
            port_seq += 1
            log_p = OUT_DIR / f"llama-{model_key}-c{ctx_size}-{reasoning_effort}{'-df' if draft_key else ''}.log"
            proc, log_fh = start_server(exe_path, verified_lib_dirs, mp, ctx_size, reasoning_effort, port=port_seq, log_path=log_p, host_cuda_dirs=host_cuda_dirs, draft_path=dp)
            cli = ServerClient(f'http://127.0.0.1:{port_seq}')
            load_s = round(cli.wait_healthy(timeout_s=300, proc=proc, log_path=log_p), 1)
            vram_now = vram_mb()
            print(f'Server ready {sig} load={load_s}s VRAM={vram_now}', flush=True)
            if len(vram_now) < 2 or not all(v > 1000 for v in vram_now[:2]):
                raise RuntimeError(f'VRAM invalida apos load {sig}: {vram_now}')
            summary['timings_meta'][f'load_{model_key}_c{ctx_size}_{reasoning_effort}'] = load_s
            active_sig = sig
            return cli

        client = None
        cfgs = SUBSET_CONFIGS + (FULL_EXTRA_CONFIGS if MODE == 'full' else [])
        for idx, cfg in enumerate(cfgs):
            print(f'=== CONFIG {idx+1}/{len(cfgs)}: {cfg["name"]} ===', flush=True)
            client = ensure_server(cfg['model_key'], cfg['ctx'], cfg['reasoning_effort'])
            res = eval_config(client.chat, cfg, TASKS, vram_fn=vram_mb, timeout_s=REQ_TIMEOUT_S)
            summary['configs'].append(res)
            save_summary(summary)
            if idx == 0:
                gpu_snapshot('after_first_config')

        print('=== TOOL FORMAT A/B (openai_tools) ===', flush=True)
        client = ensure_server('q4_k', 4096, 'low')
        ab_tasks = [TASK_BY_ID[tid] for tid in TOOL_AB_TASK_IDS]
        summary['tool_ab'] = eval_config(client.chat, TOOL_AB_CONFIG, ab_tasks, vram_fn=vram_mb, timeout_s=REQ_TIMEOUT_S)
        save_summary(summary)

        ctx_list = (16384,) if MODE == 'subset' else (16384, 32768)
        for csz in ctx_list:
            print(f'=== CTX CODE PROBE {csz} ===', flush=True)
            try:
                client = ensure_server('q4_k', csz, 'low')
                summary['context_probes'].append(run_ctx_code_probe(client.chat, csz, max_tokens=1024, timeout_s=REQ_TIMEOUT_S))
            except Exception as e:
                summary['context_probes'].append({'ctx': csz, 'ok': False, 'detail': f'{type(e).__name__}: {e}'[:260]})
                break
            save_summary(summary)

        if MODE == 'full':
            if help_info.get('has_spec_type') and help_info.get('has_draft_dflash') and help_info.get('has_model_draft'):
                print('=== DFLASH-2 PROBE ===', flush=True)
                try:
                    client = ensure_server('q4_k', 4096, 'low', draft_key='dflash_q4_k')
                    df_tasks = [TASK_BY_ID['c01_parse_data_br'], TASK_BY_ID['c04_corrigir_path_cache'], TASK_BY_ID['t01_buscar_log']]
                    df_cfg = {'name': 'dflash_q4_k_low_1024', 'model_key': 'q4_k', 'ctx': 4096, 'reasoning_effort': 'low', 'max_tokens': 1024, 'temperature': 0.0, 'tool_format': 'json_prompt', 'draft': 'dflash_q4_k'}
                    summary['dflash_probe'] = eval_config(client.chat, df_cfg, df_tasks, vram_fn=vram_mb, timeout_s=REQ_TIMEOUT_S)
                    summary['dflash_probe']['status'] = 'ok'
                except Exception as e:
                    summary['dflash_probe'] = {'status': 'error', 'error': f'{type(e).__name__}: {e}'[:300]}
            else:
                summary['dflash_probe'] = {'status': 'skipped_unsupported', 'caps': help_info}
            save_summary(summary)

        print('P43 FINAL:', json.dumps({
            'mode': summary['mode'],
            'winner': summary['winner'],
            'winner_reason': summary['winner_reason'],
            'configs': [{k: c[k] for k in ('name', 'pass_rate', 'truncated_count', 'format_valid_rate', 'predicted_per_second_median', 'mean_latency_s', 'vram_mb')} for c in summary['configs']],
        }, ensure_ascii=False), flush=True)
    finally:
        stop_server(proc, log_fh)
        shutil.rmtree(work_root, ignore_errors=True)
"""

    nb = {
        "cells": [
            make_cell("markdown", md_intro, "p43-intro"),
            make_cell("code", code_cfg, "p43-cfg"),
            make_cell("code", code_infra, "p43-infra"),
            make_cell("code", code_tasks, "p43-tasks"),
            make_cell("code", code_graders, "p43-graders"),
            make_cell("code", code_matrix, "p43-matrix"),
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
