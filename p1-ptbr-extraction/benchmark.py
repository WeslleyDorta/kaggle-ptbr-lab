# PT-BR Structured Extraction - Small Open Models Benchmark (v3)
# Measures structured-extraction quality and inference cost on a Kaggle T4.

import gc
import json
import re
import time
import unicodedata
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoModelForImageTextToText, AutoTokenizer

# 1. Environment report -------------------------------------------------------
print("=" * 60)
print("ENVIRONMENT")
print("=" * 60)
print(f"torch: {torch.__version__}")
print(f"cuda available: {torch.cuda.is_available()}")
if torch.cuda.is_available():
    print(f"gpu: {torch.cuda.get_device_name(0)}")
    print(f"gpu vram: {round(torch.cuda.get_device_properties(0).total_memory / 1e9, 1)} GB")

# 2. Benchmark data: synthetic PT-BR "memory facts" ---------------------------
SYSTEM_PROMPT = (
    "Voce extrai informacoes estruturadas de notas em portugues brasileiro. "
    "Responda SOMENTE com JSON valido, sem texto extra."
)

TEST_CASES = [
    {
        "note": "Ontem o Lucas disse que mora em Sorocaba e trabalha no seguinte horario: das 7h as 16h de segunda a sexta.",
        "expected": {"pessoa": "Lucas", "cidade": "Sorocaba", "trabalho_inicio": "07:00", "trabalho_fim": "16:00", "dias": ["seg", "ter", "qua", "qui", "sex"]},
    },
    {
        "note": "A Ana fechou compra de arroz 5kg por R$ 24,90 no Mercado Central na terca-feira passada e reclamou do preco.",
        "expected": {"pessoa": "Ana", "produto": "arroz 5kg", "preco": 24.90, "local": "Mercado Central"},
    },
    {
        "note": "Reuniao do projeto marcada para o dia 15 de dezembro as 14h30 na sala 3, duracao prevista de 1 hora.",
        "expected": {"evento": "reuniao", "data": "15/12", "hora": "14:30", "local": "sala 3", "duracao_min": 60},
    },
    {
        "note": "O servidor caiu as 03:12 e voltou as 03:47; a causa aparente foi disco cheio em /var/log.",
        "expected": {"evento": "queda de servidor", "inicio": "03:12", "fim": "03:47", "causa": "disco cheio em /var/log"},
    },
    {
        "note": "Marcos comentou que a filha dele, Laura, faz 8 anos no proximo dia 20 e a festa sera no sitio da familia.",
        "expected": {"pessoa": "Marcos", "filha": "Laura", "aniversario_dia": 20, "local_festa": "sitio da familia"},
    },
    {
        "note": "No sabado, Beatriz comprou 2 litros de leite por R$ 11,50 no Pao de Acucar.",
        "expected": {"pessoa": "Beatriz", "produto": "leite", "quantidade": "2 litros", "preco": 11.50, "local": "Pao de Acucar"},
    },
    {
        "note": "O telefone do eletricista Paulo e (11) 99876-5432; ele atende em Campinas.",
        "expected": {"pessoa": "Paulo", "telefone": "(11) 99876-5432", "cidade": "Campinas"},
    },
    {
        "note": "Consulta da Renata com a doutora Silvia ficou para 8 de janeiro as 9h, na clinica Vida.",
        "expected": {"pessoa": "Renata", "evento": "consulta", "data": "08/01", "hora": "09:00", "local": "clinica Vida"},
    },
    {
        "note": "O tecnico Andre trocou a bateria do roteador na sexta-feira e cobrou R$ 180 pelo servico.",
        "expected": {"tecnico": "Andre", "servico": "troca da bateria do roteador", "dia": "sexta-feira", "preco": 180},
    },
    {
        "note": "Minha irma Camila mora em Santos, tem dois filhos, Pedro e Bia, e faz aniversario em 3 de maio.",
        "expected": {"parentesco": "irma", "pessoa": "Camila", "cidade": "Santos", "filhos": "Pedro e Bia", "aniversario": "03/05"},
    },
]


def extract_json(text: str):
    """Parse the first JSON object found in the output."""
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        return None


def field_score(expected: dict, got: dict) -> float:
    """Fraction of expected keys present with matching string/number content (lenient)."""
    if not isinstance(got, dict) or not expected:
        return 0.0

    def _norm(val) -> str:
        return "".join(
            c for c in unicodedata.normalize("NFKD", str(val)) if not unicodedata.combining(c)
        ).lower()

    hits = 0
    for k, v in expected.items():
        if k not in got:
            continue
        g = got[k]
        if isinstance(v, list):
            gs = _norm(g)
            hits += float(any(_norm(item) in gs for item in v))
        elif isinstance(v, (int, float)):
            try:
                hits += float(abs(float(str(g).replace(",", ".").replace("R$", "")) - float(v)) < 0.01)
            except (ValueError, TypeError):
                hits += 0.0
        else:
            hits += float(_norm(v) in _norm(g))
    return hits / len(expected)


def resolve_model_path(path: str) -> str:
    """Use the model directory itself or its first nested Transformers directory."""
    root = Path(path)
    if (root / "config.json").is_file():
        return str(root)
    configs = sorted(root.rglob("config.json"), key=lambda p: len(p.parts))
    if not configs:
        raise FileNotFoundError(f"config.json nao encontrado em {path}")
    return str(configs[0].parent)


def encode_messages(tokenizer, system_prompt: str, user_prompt: str):
    """Apply chat template with fallbacks for models without system role or requiring typed content."""
    variants = [
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        [
            {"role": "user", "content": f"{system_prompt}\n\n{user_prompt}"},
        ],
        [
            {"role": "system", "content": [{"type": "text", "text": system_prompt}]},
            {"role": "user", "content": [{"type": "text", "text": user_prompt}]},
        ],
        [
            {"role": "user", "content": [{"type": "text", "text": f"{system_prompt}\n\n{user_prompt}"}]},
        ],
    ]
    last_exc = None
    for msgs in variants:
        try:
            return tokenizer.apply_chat_template(
                msgs, add_generation_prompt=True, return_tensors="pt", return_dict=True
            )
        except Exception as exc:
            last_exc = exc
    raise last_exc


def run_model(model_id, load_kwargs, cases):
    """Load one model, run every case, and return aggregate and per-case metrics."""
    kwargs = dict(load_kwargs)
    params = kwargs.pop("params")
    model_path = kwargs.pop("model_path", model_id)
    local_files_only = model_path != model_id
    kwargs.setdefault("torch_dtype", torch.bfloat16 if torch.cuda.is_available() else torch.float32)
    kwargs.setdefault("device_map", "auto")
    tokenizer = model = None
    enc = input_ids = out = None
    device = torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu"
    case_results = []
    if torch.cuda.is_available():
        torch.cuda.reset_peak_memory_stats()

    try:
        tokenizer = AutoTokenizer.from_pretrained(model_path, local_files_only=local_files_only)
        try:
            model = AutoModelForCausalLM.from_pretrained(model_path, **kwargs)
        except ValueError:
            # Multimodal checkpoints (e.g. gemma-3-4b-it) need the image-text class.
            model = AutoModelForImageTextToText.from_pretrained(model_path, **kwargs)
        for i, case in enumerate(cases, 1):
            user_prompt = (
                f"Nota: {case['note']}\n\n"
                f"Use exatamente este schema JSON:\n"
                f"{json.dumps(case['expected'], ensure_ascii=False)}\n\n"
                "Responda somente o JSON preenchido:"
            )
            enc = encode_messages(tokenizer, SYSTEM_PROMPT, user_prompt).to(model.device)
            input_ids = enc.input_ids
            t0 = time.time()
            with torch.no_grad():
                out = model.generate(input_ids, max_new_tokens=200, do_sample=False)
            dt = time.time() - t0
            text = tokenizer.decode(out[0][input_ids.shape[1]:], skip_special_tokens=True)
            parsed = extract_json(text)
            score = field_score(case["expected"], parsed)
            exact_keys = isinstance(parsed, dict) and set(parsed) == set(case["expected"])
            case_results.append({
                "case": i,
                "json_valid": parsed is not None,
                "field_score": round(score, 2),
                "exact_key_match": exact_keys,
                "latency_s": round(dt, 2),
                "output": text[:200],
            })
            print(f"case {i}: json_valid={parsed is not None} field_score={score:.2f} exact_key={exact_keys} latency={dt:.2f}s")

        status = "OK"
    except (torch.cuda.OutOfMemoryError, RuntimeError) as exc:
        if not isinstance(exc, torch.cuda.OutOfMemoryError) and "out of memory" not in str(exc).lower():
            raise
        print(f"OOM: {model_id}: {exc}")
        status = "OOM"
    finally:
        enc = input_ids = out = None
        if model is not None:
            del model
        if tokenizer is not None:
            del tokenizer
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        gc.collect()

    latencies = [case["latency_s"] for case in case_results]
    return {
        "model": model_id,
        "params": params,
        "device": device,
        "json_valid_rate": round(sum(case["json_valid"] for case in case_results) / len(cases), 2),
        "avg_field_score": round(sum(case["field_score"] for case in case_results) / len(cases), 2),
        "exact_key_match": round(sum(case["exact_key_match"] for case in case_results) / len(cases), 2),
        "avg_latency_s": round(sum(latencies) / len(latencies), 2) if latencies else None,
        "peak_vram_gb": round(torch.cuda.max_memory_allocated() / 1e9, 2) if torch.cuda.is_available() else 0.0,
        "status": status,
        "cases": case_results,
    }


MODELS = [
    {
        "model": "Qwen/Qwen2.5-1.5B-Instruct",
        "params": "1.5B",
        "load_kwargs": {"params": "1.5B"},
    },
    {
        "model": "google/gemma-2-2b-it",
        "params": "2B",
        "kagglehub_id": "google/gemma-2/transformers/gemma-2-2b-it",
    },
    {
        "model": "google/gemma-3-4b-it",
        "params": "4B",
        "kagglehub_id": "google/gemma-3/transformers/gemma-3-4b-it",
    },
]

print("=" * 60)
print("RUNNING BENCHMARK v3")
print("=" * 60)
results = []
for i, spec in enumerate(MODELS, 1):
    print(f"[{i}/3] Loading {spec['model']}...")
    load_kwargs = dict(spec.get("load_kwargs", {"params": spec["params"]}))
    try:
        if "kagglehub_id" in spec:
            import kagglehub

            load_kwargs["model_path"] = resolve_model_path(kagglehub.model_download(spec["kagglehub_id"]))
            load_kwargs["params"] = spec["params"]
        results.append(run_model(spec["model"], load_kwargs, TEST_CASES))
    except Exception as exc:  # keep partial results alive in the saved summary
        print(f"FAILED: {spec['model']}: {exc}")
        results.append({
            "model": spec["model"],
            "params": spec["params"],
            "device": "N/A",
            "status": f"ERROR: {str(exc)[:200]}",
        })
    # persist incrementally so an abort still leaves data on disk
    with open("/kaggle/working/summary_v3.json", "w") as f:
        json.dump({"results": results, "comparison_table_markdown": ""}, f, indent=2, ensure_ascii=False)

table_header = "| model | params | json_valid_rate | field_score | exact_key | avg_latency_s | peak_vram_gb | status |"
table_separator = "|---|---:|---:|---:|---:|---:|---:|---|"
table_fields = ("model", "params", "json_valid_rate", "avg_field_score", "exact_key_match", "avg_latency_s", "peak_vram_gb", "status")
table_rows = [
    "| {} |".format(" | ".join(str(result.get(key, "N/A") or "N/A") for key in table_fields))
    for result in results
]
comparison_table_markdown = "\n".join([table_header, table_separator, *table_rows])
print(comparison_table_markdown)

with open("/kaggle/working/summary_v3.json", "w") as f:
    json.dump({"results": results, "comparison_table_markdown": comparison_table_markdown}, f, indent=2, ensure_ascii=False)
print("saved /kaggle/working/summary_v3.json")
