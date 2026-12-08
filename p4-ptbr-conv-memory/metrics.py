"""Métricas de recuperação, cobertura, ancoragem em gabarito e validade temporal para o P4."""

from __future__ import annotations

from datetime import datetime
import re
import unicodedata

STOPWORDS_PT = {
    "a", "as", "o", "os", "um", "uma", "de", "da", "do", "das", "dos",
    "em", "na", "no", "nas", "nos", "e", "ou", "para", "por", "com", "que",
    "qual", "quais", "onde", "quando", "esta", "este", "essa", "esse",
}


def parse_iso_aware(ts: str) -> datetime:
    """Converte timestamp ISO-8601 exigindo fuso horário explícito (timezone-aware)."""
    dt = datetime.fromisoformat(ts)
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError(f"Timestamp sem timezone explícito: {ts}")
    return dt


def is_fact_valid_at(fact: dict, reference_time: str) -> bool:
    """Verifica valid_from <= reference_time < valid_to usando datetime timezone-aware."""
    ref_dt = parse_iso_aware(reference_time)
    valid_from = parse_iso_aware(fact["valid_from"])
    if valid_from > ref_dt:
        return False
    valid_to = fact.get("valid_to")
    if valid_to is not None and ref_dt >= parse_iso_aware(valid_to):
        return False
    return True


def normalize_tokens(text: str) -> list[str]:
    """Normaliza texto PT-BR preservando tokens com underscore (ex: leitor_grafana)."""
    nfkd = unicodedata.normalize("NFKD", text.lower())
    clean = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    tokens = re.findall(r"[a-z0-9_]+", clean)
    return [t for t in tokens if t not in STOPWORDS_PT]


def recall_at_k(retrieved_ids: list[str], gold_ids: list[str], k: int) -> float:
    """Proporção das gold_ids encontradas entre os k primeiros itens recuperados."""
    if not gold_ids:
        return 1.0
    if k <= 0:
        return 0.0
    top_k = set(retrieved_ids[:k])
    unique_gold = set(gold_ids)
    hits = sum(1 for gid in unique_gold if gid in top_k)
    return hits / len(unique_gold)


def full_coverage_at_k(retrieved_ids: list[str], gold_ids: list[str], k: int) -> float:
    """Retorna 1.0 somente se TODAS as gold_ids estiverem entre os k primeiros itens."""
    if not gold_ids:
        return 1.0
    if k <= 0:
        return 0.0
    top_k = set(retrieved_ids[:k])
    return 1.0 if set(gold_ids).issubset(top_k) else 0.0


def mrr(retrieved_ids: list[str], gold_ids: list[str]) -> float:
    """Mean Reciprocal Rank do PRIMEIRO item relevante recuperado (pode ser 1.0 mesmo com Recall@1 < 1.0)."""
    gold_set = set(gold_ids)
    for idx, rid in enumerate(retrieved_ids, start=1):
        if rid in gold_set:
            return 1.0 / idx
    return 0.0


def token_f1(prediction: str, gold: str) -> float:
    """F1 sobre tokens normalizados entre resposta prevista e gabarito."""
    pred_toks = normalize_tokens(prediction)
    gold_toks = normalize_tokens(gold)
    if not pred_toks or not gold_toks:
        return 0.0
    pred_counts: dict[str, int] = {}
    for t in pred_toks:
        pred_counts[t] = pred_counts.get(t, 0) + 1
    overlap = 0
    for t in gold_toks:
        if pred_counts.get(t, 0) > 0:
            overlap += 1
            pred_counts[t] -= 1
    if overlap == 0:
        return 0.0
    prec = overlap / len(pred_toks)
    rec = overlap / len(gold_toks)
    return 2 * prec * rec / (prec + rec)


def gold_grounding_score(prediction: str, gold_evidence_texts: list[str]) -> float:
    """Métrica não tautológica: fração dos tokens da resposta apoiados pelas evidências-ouro independentes."""
    pred_toks = normalize_tokens(prediction)
    if not pred_toks:
        return 0.0
    gold_ev_toks = set()
    for txt in gold_evidence_texts:
        gold_ev_toks.update(normalize_tokens(txt))
    if not gold_ev_toks:
        return 0.0
    supported = sum(1 for t in pred_toks if t in gold_ev_toks)
    return supported / len(pred_toks)


def retrieval_sanity_check(prediction: str, retrieved_evidence_texts: list[str]) -> float:
    """Sanity check (tautológico para baselines extrativos): fração dos tokens presentes no que foi recuperado."""
    pred_toks = normalize_tokens(prediction)
    if not pred_toks:
        return 0.0
    ev_toks = set()
    for txt in retrieved_evidence_texts:
        ev_toks.update(normalize_tokens(txt))
    supported = sum(1 for t in pred_toks if t in ev_toks)
    return supported / len(pred_toks)


def temporal_validity_ok(retrieved_facts: list[dict], reference_time: str) -> float:
    """Retorna 1.0 se todos os fatos recuperados satisfazem valid_from <= reference_time < valid_to."""
    for fact in retrieved_facts:
        if not is_fact_valid_at(fact, reference_time):
            return 0.0
    return 1.0
