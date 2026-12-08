"""Testes unitários e de regressão para o benchmark P4 (TDD)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

P4_DIR = Path(__file__).resolve().parent.parent
if str(P4_DIR) not in sys.path:
    sys.path.insert(0, str(P4_DIR))

from metrics import (  # noqa: E402
    full_coverage_at_k,
    gold_grounding_score,
    is_fact_valid_at,
    mrr,
    normalize_tokens,
    parse_iso_aware,
    recall_at_k,
    temporal_validity_ok,
    token_f1,
)


class TestTemporalValidity(unittest.TestCase):
    def test_valid_from_boundary_inclusive(self) -> None:
        fact = {
            "valid_from": "2026-03-02T14:00:00-03:00",
            "valid_to": None,
        }
        self.assertTrue(is_fact_valid_at(fact, "2026-03-02T14:00:00-03:00"))

    def test_valid_to_boundary_exclusive(self) -> None:
        fact = {
            "valid_from": "2026-03-01T09:00:00-03:00",
            "valid_to": "2026-03-02T14:00:00-03:00",
        }
        self.assertFalse(is_fact_valid_at(fact, "2026-03-02T14:00:00-03:00"))
        self.assertTrue(is_fact_valid_at(fact, "2026-03-02T13:59:59-03:00"))

    def test_future_fact_is_invalid_before_valid_from(self) -> None:
        fact = {
            "valid_from": "2026-03-02T14:00:00-03:00",
            "valid_to": None,
        }
        self.assertFalse(is_fact_valid_at(fact, "2026-03-02T13:59:59-03:00"))

    def test_cross_timezone_comparison(self) -> None:
        # 14:00-03:00 == 17:00Z
        fact = {
            "valid_from": "2026-03-01T09:00:00-03:00",
            "valid_to": "2026-03-02T14:00:00-03:00",
        }
        self.assertFalse(is_fact_valid_at(fact, "2026-03-02T17:00:00Z"))
        self.assertTrue(is_fact_valid_at(fact, "2026-03-02T16:59:59Z"))

    def test_naive_datetime_rejected(self) -> None:
        with self.assertRaises(ValueError):
            parse_iso_aware("2026-03-02T14:00:00")

    def test_temporal_validity_ok_rejects_future_and_expired(self) -> None:
        future_fact = {"valid_from": "2026-03-10T00:00:00-03:00", "valid_to": None}
        self.assertEqual(temporal_validity_ok([future_fact], "2026-03-05T08:00:00-03:00"), 0.0)


class TestMetricsAndRegression(unittest.TestCase):
    def test_mrr_first_relevant_vs_recall_and_full_coverage(self) -> None:
        # 2 evidências-ouro; rank 1 acerta uma delas -> MRR=1.0, Recall@1=0.5, FullCoverage@1=0.0
        ret = ["f_infra_2", "f_distractor", "f_infra_3"]
        gold = ["f_infra_2", "f_infra_3"]
        self.assertEqual(mrr(ret, gold), 1.0)
        self.assertEqual(recall_at_k(ret, gold, 1), 0.5)
        self.assertEqual(full_coverage_at_k(ret, gold, 1), 0.0)
        self.assertEqual(recall_at_k(ret, gold, 3), 1.0)
        self.assertEqual(full_coverage_at_k(ret, gold, 3), 1.0)

    def test_recall_edge_cases(self) -> None:
        self.assertEqual(recall_at_k(["a", "b"], ["a"], 0), 0.0)
        self.assertEqual(full_coverage_at_k(["a", "b"], ["a"], 0), 0.0)
        self.assertEqual(recall_at_k(["a", "a"], ["a", "b"], 2), 0.5)
        self.assertEqual(recall_at_k([], [], 1), 1.0)

    def test_normalize_tokens_preserves_underscore_and_strips_accents(self) -> None:
        toks = normalize_tokens("Usuário leitor_grafana no Estúdio_5G!")
        self.assertEqual(toks, ["usuario", "leitor_grafana", "estudio_5g"])

    def test_gold_grounding_is_non_tautological(self) -> None:
        # Resposta alucinada/distratora não é apoiada pelo gabarito independente
        self.assertEqual(gold_grounding_score("porta 9105", ["porta 9105 no servidor Polaris"]), 1.0)
        self.assertEqual(gold_grounding_score("porta 9100", ["porta 9105 no servidor Polaris"]), 0.5)
        self.assertEqual(gold_grounding_score("valor inventado", ["porta 9105"]), 0.0)

    def test_token_f1_regression(self) -> None:
        self.assertEqual(token_f1("porta 9105", "porta 9105"), 1.0)
        self.assertEqual(token_f1("", "porta 9105"), 0.0)
        self.assertEqual(token_f1("abc", "xyz"), 0.0)


class TestDatasetQuality(unittest.TestCase):
    def test_dataset_scale_balance_and_temporal_coherence(self) -> None:
        from build_and_validate import CATEGORIES, HISTORICAL_MARKERS, build_dataset, validate_dataset

        dialogues = build_dataset()
        stats = validate_dataset(dialogues)
        self.assertGreaterEqual(stats["queries"], 100)
        self.assertGreaterEqual(stats["dialogues"], 20)
        self.assertGreaterEqual(stats["facts"], 140)

        by_cat = stats["by_category"]
        self.assertEqual(set(by_cat.keys()), set(CATEGORIES))
        for cat in CATEGORIES:
            self.assertGreaterEqual(by_cat[cat], 20, f"Categoria {cat} abaixo de 20 queries")

        # Verifica coerência temporal de TODAS as gold evidences e marcadores históricos
        fact_map = {
            f["fact_id"]: f
            for d in dialogues
            for t in d["turns"]
            for f in t["facts"]
        }
        for d in dialogues:
            for q in d["queries"]:
                for fid in q["evidence_fact_ids"]:
                    self.assertTrue(
                        is_fact_valid_at(fact_map[fid], q["reference_time"]),
                        f"{q['query_id']} aponta para fato inválido/expirado {fid} em {q['reference_time']}",
                    )
                if q["category"] == "temporal_historical":
                    q_low = q["question_ptbr"].lower()
                    self.assertTrue(
                        any(m in q_low for m in HISTORICAL_MARKERS),
                        f"Query histórica sem marcador temporal explícito: {q['query_id']}",
                    )


class TestBaselineEval(unittest.TestCase):
    def test_cross_dialogue_corpus_and_no_blind_top2_concat(self) -> None:
        from baseline_eval import LexicalRecencyBackend, evaluate

        backend = LexicalRecencyBackend(use_temporal_filter=True)
        dialogues = [
            {
                "dialogue_id": "d1",
                "turns": [
                    {
                        "turn_id": "t1",
                        "timestamp": "2026-03-01T09:00:00-03:00",
                        "text_ptbr": "Servidor Alpha usa porta 9105.",
                        "facts": [
                            {
                                "fact_id": "f1",
                                "entity": "srv_alpha",
                                "attribute": "porta",
                                "value": "porta 9105",
                                "valid_from": "2026-03-01T09:00:00-03:00",
                                "valid_to": None,
                            }
                        ],
                    }
                ],
                "queries": [],
            },
            {
                "dialogue_id": "d2",
                "turns": [
                    {
                        "turn_id": "t1",
                        "timestamp": "2026-03-01T10:00:00-03:00",
                        "text_ptbr": "Cafeteira da copa usa filtro de papel.",
                        "facts": [
                            {
                                "fact_id": "f2",
                                "entity": "cafeteira",
                                "attribute": "filtro",
                                "value": "filtro de papel",
                                "valid_from": "2026-03-01T10:00:00-03:00",
                                "valid_to": None,
                            }
                        ],
                    }
                ],
                "queries": [],
            },
        ]
        backend.ingest_corpus(dialogues)
        self.assertEqual(len(backend.facts), 2)
        top_facts, answer = backend.query("Qual porta usa o Servidor Alpha?", "2026-03-02T09:00:00-03:00", top_k=3)
        self.assertEqual(top_facts[0]["fact_id"], "f1")
        self.assertEqual(answer, "porta 9105")

        res = evaluate(use_temporal_filter=True)
        summary = res["summary"]
        self.assertGreaterEqual(summary["queries"], 100)
        self.assertIn("full_coverage_at_3", summary)
        self.assertIn("gold_grounding", summary)
        self.assertNotIn("faithfulness", summary)
        self.assertEqual(summary["temporal_ok"], 1.0)


if __name__ == "__main__":
    unittest.main()
