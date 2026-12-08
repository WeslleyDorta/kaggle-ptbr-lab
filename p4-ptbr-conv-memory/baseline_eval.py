"""Baseline local reproduzível (léxico cross-dialogue + validade temporal) para o P4."""

from __future__ import annotations

import csv
import json
import math
import time
from pathlib import Path

from build_and_validate import build_dataset
from metrics import (
    full_coverage_at_k,
    gold_grounding_score,
    is_fact_valid_at,
    mrr,
    normalize_tokens,
    recall_at_k,
    retrieval_sanity_check,
    temporal_validity_ok,
    token_f1,
)

BASE_DIR = Path(__file__).parent
DATA_PATH = BASE_DIR / "data" / "conv_memory_ptbr.jsonl"
OUT_DIR = BASE_DIR / "outputs"


class LexicalRecencyBackend:
    """Recuperador léxico leve (BM25 simplificado) com filtro de validade temporal."""

    def __init__(self, use_temporal_filter: bool = True) -> None:
        self.use_temporal_filter = use_temporal_filter
        self.facts: list[dict] = []
        self.doc_tokens: list[list[str]] = []
        self.idf: dict[str, float] = {}

    def ingest_corpus(self, dialogues: list[dict]) -> None:
        self.facts = []
        self.doc_tokens = []
        for dialogue in dialogues:
            for turn in dialogue["turns"]:
                for fact in turn["facts"]:
                    enriched = {
                        **fact,
                        "dialogue_id": dialogue["dialogue_id"],
                        "turn_id": turn["turn_id"],
                        "turn_text": turn["text_ptbr"],
                    }
                    self.facts.append(enriched)
                    text = f"{fact['entity']} {fact['attribute']} {fact['value']} {turn['text_ptbr']}"
                    self.doc_tokens.append(normalize_tokens(text))

        n_docs = max(len(self.doc_tokens), 1)
        df: dict[str, int] = {}
        for toks in self.doc_tokens:
            for tok in set(toks):
                df[tok] = df.get(tok, 0) + 1
        self.idf = {tok: math.log((n_docs + 1) / (freq + 0.5)) for tok, freq in df.items()}

    def ingest(self, dialogue: dict) -> None:
        self.ingest_corpus([dialogue])

    def query(self, question: str, reference_time: str, top_k: int = 3) -> tuple[list[dict], str]:
        q_toks = set(normalize_tokens(question))
        scored: list[tuple[float, int, dict]] = []
        for idx, (fact, toks) in enumerate(zip(self.facts, self.doc_tokens)):
            if self.use_temporal_filter and not is_fact_valid_at(fact, reference_time):
                continue
            tf_score = sum(self.idf.get(t, 0.5) for t in toks if t in q_toks)
            recency_bonus = 0.05 * (idx + 1) / max(len(self.facts), 1)
            scored.append((tf_score + recency_bonus, idx, fact))

        scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
        top_facts = [item[2] for item in scored[:top_k]]
        if not top_facts:
            return [], ""
        if len(scored) > 1 and scored[0][0] > 0 and scored[1][0] >= 0.75 * scored[0][0]:
            answer = f"{top_facts[0]['value']} | {top_facts[1]['value']}"
        else:
            answer = top_facts[0]["value"]
        return top_facts, answer


class OptionalHindsightAdapter:
    """Adaptador opcional fora do caminho crítico para conectar o P4 a uma instância Hindsight."""

    def __init__(self, base_url: str = "http://localhost:9077", bank: str = "default") -> None:
        self.base_url = base_url.rstrip("/")
        self.bank = bank

    def is_available(self) -> bool:
        import urllib.request

        try:
            with urllib.request.urlopen(f"{self.base_url}/health", timeout=1.5) as resp:
                return resp.status == 200
        except Exception:
            return False


def evaluate(use_temporal_filter: bool = True, dialogues: list[dict] | None = None) -> dict:
    if dialogues is None:
        if DATA_PATH.exists():
            dialogues = [
                json.loads(line)
                for line in DATA_PATH.read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
        else:
            dialogues = build_dataset()

    backend = LexicalRecencyBackend(use_temporal_filter=use_temporal_filter)
    backend.ingest_corpus(dialogues)
    fact_map = {f["fact_id"]: f for f in backend.facts}
    rows: list[dict] = []

    for dlg in dialogues:
        for q in dlg["queries"]:
            t0 = time.perf_counter()
            retrieved, pred_answer = backend.query(q["question_ptbr"], q["reference_time"], top_k=3)
            latency_ms = (time.perf_counter() - t0) * 1000.0

            ret_ids = [f["fact_id"] for f in retrieved]
            ret_texts = [f["value"] + " " + f["turn_text"] for f in retrieved]
            gold_texts = [
                fact_map[fid]["value"] + " " + fact_map[fid]["turn_text"]
                for fid in q["evidence_fact_ids"]
                if fid in fact_map
            ]
            rows.append(
                {
                    "query_id": q["query_id"],
                    "dialogue_id": dlg["dialogue_id"],
                    "category": q["category"],
                    "recall_at_1": recall_at_k(ret_ids, q["evidence_fact_ids"], 1),
                    "recall_at_3": recall_at_k(ret_ids, q["evidence_fact_ids"], 3),
                    "full_coverage_at_3": full_coverage_at_k(ret_ids, q["evidence_fact_ids"], 3),
                    "mrr": mrr(ret_ids, q["evidence_fact_ids"]),
                    "token_f1": token_f1(pred_answer, q["expected_answer"]),
                    "gold_grounding": gold_grounding_score(pred_answer, gold_texts),
                    "sanity_check_retrieved": retrieval_sanity_check(pred_answer, ret_texts),
                    "temporal_ok": temporal_validity_ok(retrieved, q["reference_time"]),
                    "latency_ms": round(latency_ms, 4),
                    "retrieved_ids": json.dumps(ret_ids, ensure_ascii=False),
                    "predicted_answer": pred_answer,
                    "expected_answer": q["expected_answer"],
                }
            )

    n = len(rows)
    by_cat: dict[str, dict] = {}
    for cat in sorted({r["category"] for r in rows}):
        cat_rows = [r for r in rows if r["category"] == cat]
        by_cat[cat] = {
            "count": len(cat_rows),
            "recall_at_1": round(sum(r["recall_at_1"] for r in cat_rows) / len(cat_rows), 4),
            "recall_at_3": round(sum(r["recall_at_3"] for r in cat_rows) / len(cat_rows), 4),
            "full_coverage_at_3": round(sum(r["full_coverage_at_3"] for r in cat_rows) / len(cat_rows), 4),
            "mrr": round(sum(r["mrr"] for r in cat_rows) / len(cat_rows), 4),
            "token_f1": round(sum(r["token_f1"] for r in cat_rows) / len(cat_rows), 4),
            "gold_grounding": round(sum(r["gold_grounding"] for r in cat_rows) / len(cat_rows), 4),
            "temporal_ok": round(sum(r["temporal_ok"] for r in cat_rows) / len(cat_rows), 4),
        }

    summary = {
        "backend": f"LexicalRecencyBackend(temporal_filter={use_temporal_filter})",
        "queries": n,
        "corpus_facts": len(backend.facts),
        "recall_at_1": round(sum(r["recall_at_1"] for r in rows) / n, 4),
        "recall_at_3": round(sum(r["recall_at_3"] for r in rows) / n, 4),
        "full_coverage_at_3": round(sum(r["full_coverage_at_3"] for r in rows) / n, 4),
        "mrr": round(sum(r["mrr"] for r in rows) / n, 4),
        "token_f1": round(sum(r["token_f1"] for r in rows) / n, 4),
        "gold_grounding": round(sum(r["gold_grounding"] for r in rows) / n, 4),
        "temporal_ok": round(sum(r["temporal_ok"] for r in rows) / n, 4),
        "avg_latency_ms": round(sum(r["latency_ms"] for r in rows) / n, 4),
        "by_category": by_cat,
    }
    return {"summary": summary, "rows": rows}


if __name__ == "__main__":
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    res_filtered = evaluate(use_temporal_filter=True)
    res_unfiltered = evaluate(use_temporal_filter=False)

    payload = {
        "with_temporal_filter": res_filtered["summary"],
        "without_temporal_filter": res_unfiltered["summary"],
    }
    (OUT_DIR / "local_baseline_summary.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    with (OUT_DIR / "local_baseline_results.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(res_filtered["rows"][0].keys()))
        writer.writeheader()
        writer.writerows(res_filtered["rows"])

    print("Baseline com filtro temporal:", json.dumps(res_filtered["summary"], ensure_ascii=False))
    print("Baseline sem filtro temporal:", json.dumps(res_unfiltered["summary"], ensure_ascii=False))
