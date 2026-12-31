#!/usr/bin/env python3
"""Gera notebook.ipynb (nbformat 4.5) para servidor API privado Muse Glimmer 1.5 no Kaggle (2xT4)."""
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

    md_intro = """# Glimmer 1.5 30B Q4_K — API privada OpenAI-compatible (2x Tesla T4)

Serve `meta-models/Muse-Glimmer-1.5-30B-GGUF` (`Q4_K`) com receita P43 (`ctx=16384`, `reasoning_effort=low`, `temp=1.0`, `top_p=0.95`, `top_k=64`, `--jinja`) via `llama-server` (`127.0.0.1:8080`, `--api-key` obrigatoria) e tunel de saida `cloudflared` quick tunnel (`trycloudflare.com`).

- Todos os downloads verificam HTTPS, tamanho exato e SHA-256 em runtime (zero `pip install`).
- API key aleatoria forte gerada em sessao (`secrets.token_urlsafe(32)`) e passada via `--api-key-file` (modo `0600`, fora da linha de comando e de `/kaggle/working`).
- Endpoint exposto so apos smoke local confirmar `401` sem chave e `200` com chave.
- Sessao sob demanda: loop limitado por `MAX_SERVE_MINUTES` (padrao `120`, configuravel via env).
"""

    code_cfg = f"""import datetime, gc, hashlib, json, os, pathlib, re, secrets, shutil, signal, subprocess, sys, tarfile, tempfile, time, urllib.error, urllib.request

MANIFEST = json.loads({manifest_json!r})
AUDITED_IMAGE = MANIFEST['audited_image']
MODEL = MANIFEST['model']
RECIPE = MANIFEST['recipe']
LLAMA_TAG = MANIFEST['llama_cpp_release']['tag']
LLAMA_ASSETS = [
    MANIFEST['llama_cpp_release']['bin_asset'],
    MANIFEST['llama_cpp_release']['cudart_asset'],
]
CF_ASSET = MANIFEST['cloudflared_release']['bin_asset']
OUT_DIR = pathlib.Path(os.environ.get('GLIMMER_API_OUT_DIR', '/kaggle/working'))
OUT_DIR.mkdir(parents=True, exist_ok=True)
MIN_DISK_BYTES = int(os.environ.get('GLIMMER_API_MIN_DISK_BYTES', '22000000000'))
MAX_SERVE_MINUTES = int(os.environ.get('GLIMMER_API_MAX_SERVE_MINUTES', '120'))
HEALTH_TIMEOUT_S = int(os.environ.get('GLIMMER_API_HEALTH_TIMEOUT_S', '300'))
TUNNEL_TIMEOUT_S = int(os.environ.get('GLIMMER_API_TUNNEL_TIMEOUT_S', '90'))
STARTED_UTC = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')
print(f'GLIMMER_API start={{STARTED_UTC}} model={{MODEL["alias"]}} llama={{LLAMA_TAG}} cf={{MANIFEST["cloudflared_release"]["tag"]}} ctx={{RECIPE["ctx_size"]}} max_min={{MAX_SERVE_MINUTES}}', flush=True)
"""

    code_helpers = """def verify_file_sha256(path, expected_size, expected_sha256, label):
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
        tf.extractall(dest, members=members, filter='data')


class HttpsOnlyRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.startswith('https://'):
            raise RuntimeError(f'Redirect nao HTTPS bloqueado: {newurl}')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def download_verified(url, dest_path, expected_size, expected_sha256, label, timeout_s=300):
    if not url.startswith('https://'):
        raise RuntimeError(f'URL nao HTTPS bloqueada ({label}): {url}')
    dest = pathlib.Path(dest_path)
    tmp = dest.with_suffix(dest.suffix + '.part')
    for p in (dest, tmp):
        if p.exists():
            p.unlink()
    opener = urllib.request.build_opener(HttpsOnlyRedirectHandler())
    req = urllib.request.Request(url, headers={'User-Agent': 'glimmer-api-kaggle/1.0'})
    written = 0
    h = hashlib.sha256()
    try:
        with opener.open(req, timeout=timeout_s) as resp, tmp.open('wb') as out:
            if not resp.geturl().startswith('https://'):
                raise RuntimeError(f'Destino final nao HTTPS bloqueado ({label}): {resp.geturl()}')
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
        for p in (tmp, dest):
            if p.exists():
                p.unlink()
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
                candidates.append(str(pathlib.Path(line.split('=>', 1)[1].strip()).parent))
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


def build_server_cmd(exe_path, model_path, key_file_path):
    return [
        str(pathlib.Path(exe_path).resolve()),
        '-m', str(pathlib.Path(model_path).resolve()),
        '--alias', MODEL['alias'],
        '--host', str(RECIPE['host']),
        '--port', str(RECIPE['port']),
        '--api-key-file', str(pathlib.Path(key_file_path).resolve()),
        '-c', str(RECIPE['ctx_size']),
        '-np', str(RECIPE['parallel']),
        '-ngl', '999',
        '--split-mode', 'layer',
        '--tensor-split', '1,1',
        '-fa', 'on',
        '--jinja',
        '--no-reasoning-preserve',
        '--reasoning-effort', str(RECIPE['reasoning_effort']),
        '--temp', str(RECIPE['temperature']),
        '--top-p', str(RECIPE['top_p']),
        '--top-k', str(RECIPE['top_k']),
        '--no-webui',
        '-lv', '2',
    ]


def tail_text(path, n=30):
    try:
        lines = pathlib.Path(path).read_text(encoding='utf-8', errors='replace').splitlines()
        return '\\n'.join(lines[-n:])
    except Exception:
        return ''


def stop_proc(proc, log_fh=None):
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


def http_status(url, headers=None, timeout_s=10):
    req = urllib.request.Request(url, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as r:
            return r.status, r.read().decode('utf-8', errors='replace')
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8', errors='replace')


def wait_server_ready(base_url, api_key, timeout_s=300, proc=None, log_path=None):
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        if proc is not None and proc.poll() is not None:
            raise RuntimeError(f'llama-server saiu com rc={proc.returncode}\\n{tail_text(log_path)}')
        try:
            st_no_auth, _ = http_status(base_url + '/v1/models', timeout_s=5)
            st_auth, body_auth = http_status(
                base_url + '/v1/models',
                headers={'Authorization': f'Bearer {api_key}'},
                timeout_s=5,
            )
            if st_auth == 200:
                if st_no_auth not in (401, 403):
                    raise RuntimeError(f'FALHA SEGURANCA: /v1/models respondeu {st_no_auth} sem api-key')
                return time.time() - t0, st_no_auth, body_auth
        except RuntimeError:
            raise
        except Exception:
            pass
        time.sleep(2)
    raise RuntimeError(f'llama-server nao ficou pronto em {timeout_s}s\\n{tail_text(log_path)}')


def parse_trycloudflare_url(text):
    m = re.search(r'https://[a-z0-9-]+\\.trycloudflare\\.com', text)
    return m.group(0) if m else None


def extract_api_key_notice(url, api_key):
    print('=== GLIMMER_API_READY ===', flush=True)
    print(f'MODEL={MODEL["alias"]}', flush=True)
    print(f'PUBLIC_URL={url}', flush=True)
    print(f'OPENAI_BASE_URL={url}/v1', flush=True)
    print(f'API_KEY={api_key}', flush=True)
    print(f'STARTED_UTC={STARTED_UTC}', flush=True)
    print(f'MAX_SERVE_MINUTES={MAX_SERVE_MINUTES}', flush=True)
    print('=== END_GLIMMER_API_READY ===', flush=True)
"""

    code_run = """if os.environ.get('GLIMMER_API_DRY_RUN') == '1':
    print('GLIMMER_API_DRY_RUN=1 (smoke mode; skipping Kaggle runtime)', flush=True)
else:
    img = os.environ.get('KAGGLE_DOCKER_IMAGE', '').strip()
    if img != AUDITED_IMAGE:
        raise RuntimeError(f'KAGGLE_DOCKER_IMAGE divergente: {img!r} != {AUDITED_IMAGE!r}')
    print(f'KAGGLE_DOCKER_IMAGE OK: {img}', flush=True)

    work_dir = pathlib.Path(tempfile.mkdtemp(prefix='glimmer_api_'))
    os.chmod(work_dir, 0o700)
    key_file = work_dir / 'api_key.txt'
    server_proc = None
    server_fh = None
    cf_proc = None
    cf_fh = None
    try:
        free_bytes = shutil.disk_usage(work_dir).free
        if free_bytes < MIN_DISK_BYTES:
            raise RuntimeError(f'Disco insuficiente em {work_dir}: {free_bytes} < {MIN_DISK_BYTES}')
        print(f'DISK OK: {free_bytes / 1e9:.2f} GB livres em {work_dir}', flush=True)

        r_gpu = subprocess.run(
            ['nvidia-smi', '--query-gpu=index,name,memory.used,memory.total', '--format=csv'],
            capture_output=True, text=True, timeout=15,
        )
        print(f'[nvidia-smi start]\\n{r_gpu.stdout.strip()}', flush=True)

        llama_dir = work_dir / 'llama'
        llama_dir.mkdir(parents=True, exist_ok=True)
        for asset in LLAMA_ASSETS:
            tgz = work_dir / asset['name']
            download_verified(asset['url'], tgz, asset['size'], asset['sha256'], asset['name'], timeout_s=240)
            safe_extract_tar(tgz, llama_dir)
            tgz.unlink()
        stubs = strip_extracted_libcuda_stubs(llama_dir)
        if stubs:
            print(f'Removed libcuda stubs: {stubs}', flush=True)

        server_candidates = [p for p in llama_dir.rglob('llama-server') if p.is_file()]
        if not server_candidates:
            raise RuntimeError('llama-server nao encontrado apos extracao')
        server_exe = server_candidates[0]
        os.chmod(server_exe, 0o700)
        lib_dirs = sorted({str(p.parent.resolve()) for p in llama_dir.rglob('*.so*') if p.is_file()})
        host_cuda_dirs = discover_host_cuda_driver_dirs()
        llama_env = build_minimal_env(server_exe, lib_dirs, host_cuda_dirs)

        dev_out = subprocess.run([str(server_exe), '--list-devices'], env=llama_env, capture_output=True, text=True, timeout=30)
        print(f'[--list-devices rc={dev_out.returncode}]\\n{(dev_out.stdout + dev_out.stderr).strip()}', flush=True)
        if dev_out.returncode != 0:
            raise RuntimeError('llama-server --list-devices falhou')

        cf_path = work_dir / CF_ASSET['name']
        download_verified(CF_ASSET['url'], cf_path, CF_ASSET['size'], CF_ASSET['sha256'], CF_ASSET['name'], timeout_s=120)
        os.chmod(cf_path, 0o700)
        cf_ver = subprocess.run([str(cf_path), '--version'], capture_output=True, text=True, timeout=15)
        print(f'[cloudflared --version rc={cf_ver.returncode}] {(cf_ver.stdout + cf_ver.stderr).strip()}', flush=True)

        model_url = f'https://huggingface.co/{MODEL["repo_id"]}/resolve/{MODEL["revision"]}/{MODEL["filename"]}'
        model_path = work_dir / MODEL['filename']
        t_dl = time.time()
        download_verified(model_url, model_path, MODEL['size'], MODEL['sha256'], MODEL['alias'], timeout_s=900)
        print(f'Download modelo OK em {time.time() - t_dl:.1f}s ({MODEL["size"] / 1e9:.2f} GB)', flush=True)

        api_key = secrets.token_urlsafe(32)
        fd = os.open(str(key_file), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'w', encoding='utf-8') as kf:
            kf.write(api_key + '\\n')

        llama_log = work_dir / 'llama-server.log'
        cf_log = work_dir / 'cloudflared.log'
        cmd_srv = build_server_cmd(server_exe, model_path, key_file)
        server_fh = open(llama_log, 'w', encoding='utf-8')
        server_proc = subprocess.Popen(cmd_srv, stdout=server_fh, stderr=subprocess.STDOUT, env=llama_env, start_new_session=True)
        local_base = f'http://{RECIPE["host"]}:{RECIPE["port"]}'
        load_s, st_no_auth, models_body = wait_server_ready(local_base, api_key, timeout_s=HEALTH_TIMEOUT_S, proc=server_proc, log_path=llama_log)
        print(f'llama-server READY em {load_s:.1f}s (unauth={st_no_auth}, models={models_body[:240]})', flush=True)

        cmd_cf = [
            str(cf_path), 'tunnel',
            '--no-autoupdate',
            '--url', local_base,
            '--protocol', 'http2',
        ]
        cf_env = {'PATH': '/usr/bin:/bin', 'HOME': str(work_dir)}
        cf_fh = open(cf_log, 'w', encoding='utf-8')
        cf_proc = subprocess.Popen(cmd_cf, stdout=cf_fh, stderr=subprocess.STDOUT, env=cf_env, start_new_session=True)

        public_url = None
        t_cf = time.time()
        while time.time() - t_cf < TUNNEL_TIMEOUT_S:
            if cf_proc.poll() is not None:
                raise RuntimeError(f'cloudflared saiu com rc={cf_proc.returncode}\\n{tail_text(cf_log, 40)}')
            if cf_log.exists():
                public_url = parse_trycloudflare_url(cf_log.read_text(encoding='utf-8', errors='replace'))
                if public_url:
                    break
            time.sleep(1)
        if not public_url:
            raise RuntimeError(f'cloudflared nao retornou URL trycloudflare em {TUNNEL_TIMEOUT_S}s\\n{tail_text(cf_log, 40)}')

        time.sleep(5)
        extract_api_key_notice(public_url, api_key)

        r_gpu2 = subprocess.run(
            ['nvidia-smi', '--query-gpu=index,name,memory.used,memory.total', '--format=csv'],
            capture_output=True, text=True, timeout=15,
        )
        print(f'[nvidia-smi serving]\\n{r_gpu2.stdout.strip()}', flush=True)

        deadline = time.time() + (MAX_SERVE_MINUTES * 60)
        tick = 0
        while time.time() < deadline:
            if server_proc.poll() is not None:
                raise RuntimeError(f'llama-server encerrou durante serve loop rc={server_proc.returncode}\\n{tail_text(llama_log)}')
            if cf_proc.poll() is not None:
                raise RuntimeError(f'cloudflared encerrou durante serve loop rc={cf_proc.returncode}\\n{tail_text(cf_log)}')
            tick += 1
            if tick % 12 == 0:
                rem_min = max(0.0, (deadline - time.time()) / 60.0)
                st_local, _ = http_status(local_base + '/v1/models', headers={'Authorization': f'Bearer {api_key}'}, timeout_s=10)
                print(f'[heartbeat] utc={datetime.datetime.now(datetime.timezone.utc).strftime("%H:%M:%S")} local_models={st_local} remaining_min={rem_min:.1f}', flush=True)
            time.sleep(10)
        print('MAX_SERVE_MINUTES atingido; encerrando graciosamente.', flush=True)
    finally:
        stop_proc(cf_proc, cf_fh)
        stop_proc(server_proc, server_fh)
        if key_file.exists():
            key_file.unlink()
        shutil.rmtree(work_dir, ignore_errors=True)
"""

    nb = {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            },
            "language_info": {
                "name": "python",
                "version": "3.13",
            },
        },
        "cells": [
            make_cell("markdown", md_intro, "cell-intro"),
            make_cell("code", code_cfg, "cell-cfg"),
            make_cell("code", code_helpers, "cell-helpers"),
            make_cell("code", code_run, "cell-run"),
        ],
    }
    return nb


def main() -> None:
    nb = build_notebook()
    OUT_NB.write_text(json.dumps(nb, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    digest = hashlib.sha256(OUT_NB.read_bytes()).hexdigest()[:16]
    print(f"Wrote {OUT_NB} ({OUT_NB.stat().st_size} bytes, {len(nb['cells'])} cells, sha256[:16]={digest})")


if __name__ == "__main__":
    main()
