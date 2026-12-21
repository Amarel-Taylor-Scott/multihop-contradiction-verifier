"""Unit and conformance tests for multihop-contradiction-verifier."""
from __future__ import annotations

import ast
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from multihop_verifier import (
    cli,
    detect_contradictions,
    jcs_canonicalize,
    jcs_sha256,
    resolve_grid_params,
    verify_jcs_receipt,
    verify_screen_action_claims,
)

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
        for item in res["contradictions"]:
            self.assertEqual(len(item["conflict_jcs_sha256"]), 64)

    def test_consistent_claims_return_zero_conflicts_and_meet_70_floor(self) -> None:
        clean = [
            {"doc_id": "d1", "entity": "Co", "attribute": "fee", "value": 100.0, "polarity": "affirm"},
            {"doc_id": "d2", "entity": "Co", "attribute": "fee", "value": 102.0, "polarity": "affirm"},
        ]
        res = detect_contradictions(clean, self.grid["parameters"])
        self.assertEqual(res["contradictions_found"], 0)
        cal = res["analog_calibration"]
        self.assertEqual(cal["usable_confidence_floor_0_100"], 70.0)
        self.assertGreaterEqual(cal["mean_confidence_0_100"], 70.0)
        self.assertEqual(cal["usable_group_count"], 1)
        self.assertEqual(cal["below_floor_retained_count"], 0)
        self.assertEqual(cal["calibration_posture"], "usable_confident")

    def test_contested_claims_drop_below_70_floor_and_regimes_apply(self) -> None:
        res = detect_contradictions(self.grid["sample_claims"], self.grid["parameters"])
        cal = res["analog_calibration"]
        self.assertEqual(cal["usable_confidence_floor_0_100"], 70.0)
        self.assertEqual(cal["usable_group_count"], 0)
        self.assertEqual(cal["below_floor_retained_count"], 2)
        self.assertEqual(cal["calibration_posture"], "elevated_contention_review")

        strict_params = resolve_grid_params(self.grid, regime="strict_audit")
        triage_params = resolve_grid_params(self.grid, regime="fast_triage")
        self.assertEqual(strict_params["usable_confidence_floor_0_100"], 80.0)
        self.assertEqual(triage_params["usable_confidence_floor_0_100"], 60.0)

    def test_rfc8785_jcs_canonicalization_and_receipt_tamper_detection(self) -> None:
        self.assertEqual(jcs_canonicalize({"b": 1, "a": -0.0, "c": 2.0}), '{"a":0,"b":1,"c":2}')
        with self.assertRaises(ValueError):
            jcs_canonicalize({"bad": float("nan")})

        res = detect_contradictions(self.grid["sample_claims"], self.grid["parameters"])
        self.assertEqual(res["canonicalization"], "RFC8785-JCS")
        self.assertEqual(len(res["receipt_sha256"]), 64)
        self.assertTrue(verify_jcs_receipt(res)["valid"])

        tampered = json.loads(json.dumps(res))
        tampered["contradictions_found"] = 0
        self.assertFalse(verify_jcs_receipt(tampered)["valid"])
        self.assertEqual(len(jcs_sha256({"x": 1}, hex_length=16)), 16)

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

    def test_cli_outputs_jcs_receipt_and_verifies_receipt(self) -> None:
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
        self.assertTrue(verify_jcs_receipt(payload)["valid"])

        with tempfile.TemporaryDirectory() as tmp:
            receipt_file = Path(tmp) / "receipt.json"
            receipt_file.write_text(json.dumps(payload), encoding="utf-8")
            verify_buf = io.StringIO()
            v_argv = [
                "multihop-verifier",
                "--grid",
                str(REPO_ROOT / "config" / "default_verifier_grid.json"),
                "--verify-receipt",
                str(receipt_file),
            ]
            with patch.object(sys, "argv", v_argv), redirect_stdout(verify_buf):
                v_rc = cli.main()
            self.assertEqual(v_rc, 0)
            self.assertTrue(json.loads(verify_buf.getvalue())["valid"])

            payload["contradictions_found"] = 99
            receipt_file.write_text(json.dumps(payload), encoding="utf-8")
            bad_buf = io.StringIO()
            with patch.object(sys, "argv", v_argv), redirect_stdout(bad_buf):
                bad_rc = cli.main()
            self.assertEqual(bad_rc, 1)
            self.assertFalse(json.loads(bad_buf.getvalue())["valid"])

    def test_src_zero_hardcoded_magic_literals_ast_gate(self) -> None:
        allowed = tuple(self.grid["allowed_numeric_literals"])
        violations: list[tuple[str, int, object]] = []
        for py_file in sorted((REPO_ROOT / "src").rglob("*.py")):
            tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
            handled: set[int] = set()
            for node in ast.walk(tree):
                if (
                    isinstance(node, ast.UnaryOp)
                    and isinstance(node.op, ast.USub)
                    and isinstance(node.operand, ast.Constant)
                    and isinstance(node.operand.value, (int, float))
                    and not isinstance(node.operand.value, bool)
                ):
                    handled.add(id(node.operand))
                    val = -node.operand.value
                    if not any(type(val) is type(a) and val == a for a in allowed):
                        violations.append((py_file.name, node.lineno, val))
            for node in ast.walk(tree):
                if (
                    isinstance(node, ast.Constant)
                    and id(node) not in handled
                    and isinstance(node.value, (int, float))
                    and not isinstance(node.value, bool)
                ):
                    val = node.value
                    if not any(type(val) is type(a) and val == a for a in allowed):
                        violations.append((py_file.name, node.lineno, val))
        self.assertEqual(violations, [], f"Disallowed magic literals found: {violations}")

    def test_discovery_artifacts_and_ascii_hygiene(self) -> None:
        required = ["README.md", "SKILL.md", "ATTRIBUTION_AND_PRIOR_ART.md", "llms.txt", "LICENSE"]
        for rel in required:
            path = REPO_ROOT / rel
            self.assertTrue(path.is_file(), f"Missing required artifact: {rel}")
            content = path.read_text(encoding="utf-8")
            self.assertNotIn(chr(8212), content, f"Em-dash found in {rel}")
            self.assertNotIn("teleionlabs.com/pricing", content, f"Deprecated pricing link in {rel}")

    def test_verify_screen_action_claims_and_cli_roundtrip(self) -> None:
        governing = [
            {"doc_id": "sop_rev4", "entity": "Dispatch", "attribute": "emergency_fee_usd", "value": 129.0, "polarity": "affirm"},
            {"doc_id": "terms_rev2", "entity": "Subscription", "attribute": "annual_refund_allowed", "value": "yes", "polarity": "negate"},
        ]
        aligned_prop = [
            {"entity": "Dispatch", "attribute": "emergency_fee_usd", "value": 129.0, "polarity": "affirm"}
        ]
        aligned_res = verify_screen_action_claims(aligned_prop, governing, self.grid["parameters"])
        self.assertTrue(aligned_res["meets_usable_confidence_floor"])
        self.assertGreaterEqual(aligned_res["screen_action_confidence_0_100"], 70.0)
        self.assertEqual(aligned_res["action_conflicts_found"], 0)
        self.assertTrue(verify_jcs_receipt(aligned_res)["valid"])

        clashing_prop = [
            {"entity": "Subscription", "attribute": "annual_refund_allowed", "value": "yes", "polarity": "affirm"}
        ]
        clash_res = verify_screen_action_claims(clashing_prop, governing, self.grid["parameters"])
        self.assertFalse(clash_res["meets_usable_confidence_floor"])
        self.assertEqual(clash_res["action_conflicts_found"], 1)
        self.assertTrue(verify_jcs_receipt(clash_res)["valid"])

        with tempfile.TemporaryDirectory() as tmp:
            gov_p = Path(tmp) / "gov.json"
            prop_p = Path(tmp) / "prop.json"
            gov_p.write_text(json.dumps(governing), encoding="utf-8")
            prop_p.write_text(json.dumps(aligned_prop), encoding="utf-8")
            out_buf = io.StringIO()
            argv = [
                "multihop-verifier",
                "--grid",
                str(REPO_ROOT / "config" / "default_verifier_grid.json"),
                "--claims",
                str(gov_p),
                "--proposed-claims",
                str(prop_p),
            ]
            with patch.object(sys, "argv", argv), redirect_stdout(out_buf):
                rc = cli.main()
            self.assertEqual(rc, 0)
            cli_out = json.loads(out_buf.getvalue())
            self.assertTrue(cli_out["meets_usable_confidence_floor"])


if __name__ == "__main__":
    unittest.main()
