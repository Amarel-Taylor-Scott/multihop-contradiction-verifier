# multihop-contradiction-verifier

Lightweight, zero-dependency Python verification harness for cross-document claim grouping, numeric discrepancy detection, polarity contradiction auditing, continuous `0-100%` analog confidence calibration (`70%` default usable confidence floor), and tamper-evident **RFC 8785 JSON Canonicalization Scheme (JCS)** contention receipts.

## Why

Real organizations rarely operate on static, conflict-free documents: contracts, receipts, filings, and handoffs routinely disagree across departments and timestamps. `multihop-contradiction-verifier` groups structured claims by normalized `(entity, attribute)` pairs across distinct `doc_id` sources, calibrates continuous `0-100%` confidence and contention levels around the `70%` default usable floor, and seals every conflict and full report with deterministic RFC 8785 JCS SHA-256 receipts governed by declarative JSON parameters (`config/default_verifier_grid.json`).

## Key Capabilities

- **Cross-document `(entity, attribute)` grouping:** Normalizes entity and attribute keys while ignoring intra-document pairs so cross-source discrepancies surface cleanly.
- **Polarity contradiction detection:** Flags `affirm` vs `negate` assertions over matching claim values across distinct source documents (`polarity_contradiction`).
- **Scale-safe relative numeric auditing:** Computes `|a - b| / max(|a|, |b|, 1.0)` against declarative `numeric_tolerance_ratio` bounds (`numeric_contradiction`).
- **Continuous `0-100%` analog confidence calibration (`70%` default floor):** Emits per-group `confidence_0_100`, `signal_strength_0_100`, `contention_0_100`, `usable_confidence_floor_0_100` (`70.0` default; `80.0` in `strict_audit`; `60.0` in `fast_triage`), and `confidence_margin_vs_floor`.
- **RFC 8785 JCS contention receipts:** Canonicalizes payloads by UTF-16 code unit key ordering with `-0.0` normalization and non-finite number rejection, sealing every conflict (`conflict_jcs_sha256`), group assessment (`group_jcs_sha256`), and full audit (`receipt_sha256`) with CLI tamper verification (`--verify-receipt`).
- **Zero hardcoded magic literals:** Enforced mechanically via AST testing across `src/multihop_verifier/`.

## Quickstart

```bash
PYTHONPATH=src python3 -m multihop_verifier.cli --grid config/default_verifier_grid.json
PYTHONPATH=src python3 -m multihop_verifier.cli --grid config/default_verifier_grid.json --regime strict_audit
PYTHONPATH=src python3 -m multihop_verifier.cli --verify-receipt receipt.json
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## Architecture & Repository Artifacts

```text
Multi-Source Claims -> (Entity, Attribute) Grouping -> Polarity & Numeric Delta Checks -> 0-100 Analog Calibration (70% Floor) -> RFC 8785 JCS SHA-256 Receipt
```

- [SKILL.md](SKILL.md): Agent skill specification, claim schema, `0-100%` analog calibration, and RFC 8785 JCS workflow.
- [ATTRIBUTION_AND_PRIOR_ART.md](ATTRIBUTION_AND_PRIOR_ART.md): Clean-room originality notice and foundational prior-art citations.
- [llms.txt](llms.txt): Machine-readable discovery index for agents and crawlers.
- [config/default_verifier_grid.json](config/default_verifier_grid.json): Declarative tolerance ratios, regimes, `0-100%` analog calibration parameters, and sample claims.

## Companion Free Analog Org Brain Ecosystem

- **Open-Core Org Brain Generator:** [org-brain-generator](https://github.com/Amarel-Taylor-Scott/org-brain-generator) - pure-stdlib MIT workspace generator (`v0.10.0`) across `7` composable presets, `44` CLI subcommands, `15` MCP tools, and `0-100%` analog confidence calibration (`70%` default floor).
- **Org Brain Readiness & Contention Grader:** [teleionlabs.com/grader](https://teleionlabs.com/grader) - free continuous `0-100` epistemic confidence and contention evaluator.
- **Public Benchmarks & Portfolio:** [benchmarks.teleionlabs.com/portfolio](https://benchmarks.teleionlabs.com/portfolio/) - reproducible multi-hop verification evaluations and open releases.

## License

MIT License. See [LICENSE](LICENSE).
