"""Unit tests for P1 field_score diacritic normalization (TDD)."""

from __future__ import annotations

import ast
import json
import unicodedata
import unittest
from pathlib import Path

P1_DIR = Path(__file__).resolve().parent.parent


def _load_field_score(source: str):
    tree = ast.parse(source)
    func_node = next(
        node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "field_score"
    )
    ns = {"unicodedata": unicodedata}
    exec(compile(ast.Module(body=[func_node], type_ignores=[]), "<ast>", "exec"), ns)
    return ns["field_score"]


def _load_from_script():
    return _load_field_score((P1_DIR / "benchmark.py").read_text(encoding="utf-8"))


def _load_from_notebook():
    nb = json.loads((P1_DIR / "benchmark.ipynb").read_text(encoding="utf-8"))
    for cell in nb["cells"]:
        if cell["cell_type"] == "code":
            src = "".join(cell["source"])
            if "def field_score(" in src:
                return _load_field_score(src)
    raise AssertionError("field_score not found in benchmark.ipynb")


class TestFieldScore(unittest.TestCase):
    def _assert_diacritics_match(self, fn):
        self.assertEqual(fn({"parentesco": "irma"}, {"parentesco": "irmã"}), 1.0)
        self.assertEqual(fn({"parentesco": "irmã"}, {"parentesco": "irma"}), 1.0)
        self.assertEqual(fn({"local": "Pao de Acucar"}, {"local": "Pão de Açúcar"}), 1.0)

    def test_script_diacritics_normalized(self):
        self._assert_diacritics_match(_load_from_script())

    def test_notebook_diacritics_normalized(self):
        self._assert_diacritics_match(_load_from_notebook())

    def test_case_10_coref_with_diacritic_parentesco(self):
        expected = {
            "parentesco": "irma",
            "pessoa": "Camila",
            "cidade": "Santos",
            "filhos": "Pedro e Bia",
            "aniversario": "03/05",
        }
        got = {
            "parentesco": "irmã",
            "pessoa": "Pedro",
            "cidade": "Santos",
            "filhos": "Camila e Bia",
            "aniversario": "03/05",
        }
        for fn in (_load_from_script(), _load_from_notebook()):
            self.assertAlmostEqual(fn(expected, got), 0.6)

    def test_preserves_numeric_list_and_edge_rules(self):
        for fn in (_load_from_script(), _load_from_notebook()):
            self.assertEqual(fn({"preco": 24.90}, {"preco": "R$ 24,90"}), 1.0)
            self.assertEqual(fn({"preco": 24.90}, {"preco": "nao sei"}), 0.0)
            self.assertEqual(fn({"dias": ["seg", "ter"]}, {"dias": "Segunda e terça"}), 1.0)
            self.assertEqual(fn({"a": "x"}, None), 0.0)
            self.assertEqual(fn({}, {"a": "x"}), 0.0)


if __name__ == "__main__":
    unittest.main()
