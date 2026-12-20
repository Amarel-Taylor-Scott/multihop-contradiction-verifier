"""Unit tests for multihop-contradiction-verifier."""
from __future__ import annotations

import json
import unittest
from pathlib import Path
from multihop_verifier.verifier import detect_contradictions


class TestMultihopContradictionVerifier(unittest.TestCase):
    def test_detects_numeric_and_polarity_conflicts(self) -> None:
        grid = json.loads(Path("config/default_verifier_grid.json").read_text(encoding="utf-8"))
        res = detect_contradictions(grid["sample_claims"], grid["parameters"])
        self.assertEqual(res["contradictions_found"], 2)
        kinds = {c["conflict_type"] for c in res["contradictions"]}
        self.assertEqual(kinds, {"numeric_contradiction", "polarity_contradiction"})

    def test_consistent_claims_return_zero_conflicts(self) -> None:
        grid = json.loads(Path("config/default_verifier_grid.json").read_text(encoding="utf-8"))
        clean = [
            {"doc_id": "d1", "entity": "Co", "attribute": "fee", "value": 100.0, "polarity": "affirm"},
            {"doc_id": "d2", "entity": "Co", "attribute": "fee", "value": 102.0, "polarity": "affirm"},
        ]
        res = detect_contradictions(clean, grid["parameters"])
        self.assertEqual(res["contradictions_found"], 0)


if __name__ == "__main__":
    unittest.main()
