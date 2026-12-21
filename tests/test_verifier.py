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
    compute_effective_source_count,
    detect_contradictions,
    jcs_canonicalize,
    jcs_sha256,
    resolve_grid_params,
    verify_jcs_receipt,
    verify_multihop_claim_graph,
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

    def test_syndicated_quote_lineage_collapse_prevents_echo_chamber_above_70_floor(self) -> None:
        syndicated = [
            {
                "doc_id": "wire_1",
                "silo_id": "news_silo",
                "lineage_id": "pr_wire_origin_99",
                "entity": "Module_X",
                "attribute": "capex_budget_musd",
                "value": 250.0,
                "polarity": "affirm",
            },
            {
                "doc_id": "wire_2",
                "silo_id": "news_silo",
                "lineage_id": "pr_wire_origin_99",
                "entity": "Module_X",
                "attribute": "capex_budget_musd",
                "value": 250.0,
                "polarity": "affirm",
            },
            {
                "doc_id": "wire_3",
                "silo_id": "news_silo",
                "verbatim_quote": "  Module X allocation stands at   250M USD. ",
                "entity": "Module_X",
                "attribute": "capex_budget_musd",
                "value": 250.0,
                "polarity": "affirm",
            },
            {
                "doc_id": "wire_4",
                "silo_id": "news_silo",
                "verbatim_quote": "Module X allocation stands at 250M USD.",
                "entity": "Module_X",
                "attribute": "capex_budget_musd",
                "value": 250.0,
                "polarity": "affirm",
            },
        ]
        stats = compute_effective_source_count(syndicated[:2], self.grid["parameters"])
        self.assertEqual(stats["distinct_doc_count"], 2)
        self.assertEqual(stats["distinct_lineage_count"], 1)
        self.assertEqual(stats["effective_independent_sources_n_eff"], 1.0)

        res = detect_contradictions(syndicated[:2], self.grid["parameters"])
        grp = res["group_assessments"][0]
        self.assertEqual(grp["effective_independent_sources_n_eff"], 1.0)
        self.assertLess(grp["confidence_0_100"], 70.0)
        self.assertFalse(grp["meets_usable_confidence_floor"])

        quote_stats = compute_effective_source_count(syndicated[2:], self.grid["parameters"])
        self.assertEqual(quote_stats["distinct_lineage_count"], 1)
        self.assertEqual(quote_stats["effective_independent_sources_n_eff"], 1.0)

    def test_multihop_supply_chain_spec_and_filing_graph_propagates_contention(self) -> None:
        packet = self.grid["sample_multihop_graph"]
        report = verify_multihop_claim_graph(packet["claims"], packet["edges"], self.grid["parameters"])
        self.assertEqual(report["contradictions_found"], 1)
        self.assertEqual(report["contradictions"][0]["conflict_type"], "lead_time_contradiction")
        self.assertTrue(verify_jcs_receipt(report)["valid"])

        by_ent = {e["entity_key"]: e for e in report["entity_assessments"]}
        tier2 = by_ent["tier2_thermal_baseplate"]
        tier1 = by_ent["tier1_hvdc_rack_bus"]
        cluster = by_ent["compute_cluster_deployment"]

        self.assertEqual(tier2["direct_conflict_count"], 1)
        self.assertEqual(tier2["epistemic_band"], "direct_contradiction_retained")
        self.assertFalse(tier2["meets_usable_confidence_floor"])

        self.assertGreater(tier1["propagated_contention_0_100"], 0.0)
        self.assertEqual(tier1["min_effective_sources_n_eff"], 1.0)
        self.assertFalse(tier1["meets_usable_confidence_floor"])

        self.assertGreater(cluster["propagated_contention_0_100"], 0.0)
        self.assertIn("tier2_thermal_baseplate", cluster["upstream_contested_entities"])
        self.assertLess(cluster["effective_confidence_0_100"], cluster["direct_confidence_0_100"])
        for ent_item in report["entity_assessments"]:
            self.assertEqual(len(ent_item["entity_jcs_sha256"]), 64)

    def test_spec_and_capex_contradiction_classification(self) -> None:
        claims = [
            {
                "doc_id": "spec_sheet",
                "silo_id": "specification_silo",
                "entity": "Bus_Bar",
                "attribute": "rated_voltage_v",
                "value": 800.0,
                "polarity": "affirm",
            },
            {
                "doc_id": "install_manual",
                "silo_id": "field_silo",
                "entity": "Bus_Bar",
                "attribute": "rated_voltage_v",
                "value": 780.0,
                "polarity": "affirm",
            },
            {
                "doc_id": "filing_10k",
                "silo_id": "filing_silo",
                "entity": "Fab_Expansion",
                "attribute": "capex_allocation_musd",
                "value": 500.0,
                "polarity": "affirm",
            },
            {
                "doc_id": "investor_deck",
                "silo_id": "ir_silo",
                "entity": "Fab_Expansion",
                "attribute": "capex_allocation_musd",
                "value": 620.0,
                "polarity": "affirm",
            },
        ]
        res = detect_contradictions(claims, self.grid["parameters"])
        kinds = {c["conflict_type"] for c in res["contradictions"]}
        self.assertEqual(kinds, {"specification_contradiction", "capex_contradiction"})
        self.assertTrue(verify_jcs_receipt(res)["valid"])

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

    def test_cli_outputs_jcs_receipt_graph_mode_and_verifies_receipt(self) -> None:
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

        graph_buf = io.StringIO()
        g_argv = [
            "multihop-verifier",
            "--grid",
            str(REPO_ROOT / "config" / "default_verifier_grid.json"),
            "--graph",
        ]
        with patch.object(sys, "argv", g_argv), redirect_stdout(graph_buf):
            g_rc = cli.main()
        self.assertEqual(g_rc, 0)
        g_payload = json.loads(graph_buf.getvalue())
        self.assertEqual(g_payload["entities_evaluated"], 3)
        self.assertTrue(verify_jcs_receipt(g_payload)["valid"])

        with tempfile.TemporaryDirectory() as tmp:
            receipt_file = Path(tmp) / "receipt.json"
            receipt_file.write_text(json.dumps(g_payload), encoding="utf-8")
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

            g_payload["contradictions_found"] = 99
            receipt_file.write_text(json.dumps(g_payload), encoding="utf-8")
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
        banned_home = "/" + "home" + "/"
        banned_ollama = "127.0.0.1:" + "11434"
        for rel in required:
            path = REPO_ROOT / rel
            self.assertTrue(path.is_file(), f"Missing required artifact: {rel}")
            content = path.read_text(encoding="utf-8")
            self.assertNotIn(chr(8212), content, f"Em-dash found in {rel}")
            self.assertNotIn(chr(8211), content, f"En-dash found in {rel}")
            self.assertNotIn("teleionlabs.com/pricing", content, f"Deprecated pricing link in {rel}")
            self.assertNotIn(banned_home, content, f"Home path in {rel}")
            self.assertNotIn(banned_ollama, content, f"Local daemon ref in {rel}")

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
