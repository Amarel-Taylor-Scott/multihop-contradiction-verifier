"""Unit tests for multihop-contradiction-verifier."""
from __future__ import annotations

import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from multihop_verifier import cli
from multihop_verifier.verifier import detect_contradictions

REPO_ROOT = Path(__file__).resolve().parents[1]


class TestMultihopContradictionVerifier(unittest.TestCase):
    def setUp(self) -> None:
        self.grid = json.loads((REPO_ROOT / "config" / "default_verifier_grid.json").read_text(encoding="utf-8"))

    def test_detects_numeric_and_polarity_conflicts(self) -> None:
        res = detect_contradictions(self.grid["sample_claims"], self.grid["parameters"])
        self.assertEqual(res["contradictions_found"], 2)
        kinds = {c["conflict_type"] for c in res["contradictions"]}
        self.assertEqual(kinds, {"numeric_contradiction", "polarity_contradiction"})
        severities = [c["severity"] for c in res["contradictions"]]
        self.assertEqual(severities, sorted(severities, reverse=True))

    def test_consistent_claims_return_zero_conflicts(self) -> None:
        clean = [
            {"doc_id": "d1", "entity": "Co", "attribute": "fee", "value": 100.0, "polarity": "affirm"},
            {"doc_id": "d2", "entity": "Co", "attribute": "fee", "value": 102.0, "polarity": "affirm"},
        ]
        res = detect_contradictions(clean, self.grid["parameters"])
        self.assertEqual(res["contradictions_found"], 0)

    def test_ignores_same_doc_and_normalizes_entity_attribute_keys(self) -> None:
        claims = [
            {"doc_id": "same_doc", "entity": " Org Alpha ", "attribute": "STATUS", "value": "live", "polarity": "affirm"},
            {"doc_id": "same_doc", "entity": "org alpha", "attribute": "status", "value": "live", "polarity": "negate"},
            {"doc_id": "other_doc", "entity": "org alpha", "attribute": " status ", "value": "live", "polarity": "negate"},
        ]
        res = detect_contradictions(claims, self.grid["parameters"])
        self.assertEqual(res["entity_attribute_groups"], 1)
        self.assertEqual(res["contradictions_found"], 1)
        self.assertEqual(res["contradictions"][0]["conflict_type"], "polarity_contradiction")

    def test_cli_outputs_json_report(self) -> None:
        buf = io.StringIO()
        argv = [
            "multihop-verifier",
            "--grid",
            str(REPO_ROOT / "config" / "default_verifier_grid.json"),
        ]
        with patch.object(sys, "argv", argv), redirect_stdout(buf):
            rc = cli.main()
        self.assertEqual(rc, 0)
        payload = json.loads(buf.getvalue())
        self.assertEqual(payload["contradictions_found"], 2)

    def test_discovery_artifacts_and_ascii_hygiene(self) -> None:
        required = ["README.md", "SKILL.md", "ATTRIBUTION_AND_PRIOR_ART.md", "llms.txt", "LICENSE"]
        for rel in required:
            path = REPO_ROOT / rel
            self.assertTrue(path.is_file(), f"Missing required artifact: {rel}")
            content = path.read_text(encoding="utf-8")
            self.assertNotIn(chr(8212), content, f"Em-dash found in {rel}")


if __name__ == "__main__":
    unittest.main()
