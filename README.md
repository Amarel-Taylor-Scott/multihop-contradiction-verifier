# multihop-contradiction-verifier

Lightweight, zero-dependency Python verification harness for **Multi-Silo Supply-Chain, Specification & Filing Contradiction Graph Verification**, syndicated quote-lineage collapse (`n_eff`), polarity and numeric discrepancy auditing, continuous `0-100` analog epistemic confidence and contention calibration (`70.0` default usable confidence floor), and tamper-evident **RFC 8785 JSON Canonicalization Scheme (JCS)** SHA-256 audit receipts.

## Why

Real organizations rarely operate on static, conflict-free documents: engineering datasheets, supplier delivery schedules, quarterly regulatory filings, and syndicated press releases routinely disagree across silos and timestamps. Worse, syndicated wire reposts often echo one unverified upstream quote across multiple documents, artificially inflating document counts while upstream tier bottlenecks quietly invalidate downstream deployment timelines.

`multihop-contradiction-verifier` (`v0.4.0`, advancing the `v0.2.0` analog calibration core) groups structured claims by normalized `(entity, attribute)` pairs across distinct `doc_id` and `silo_id` sources, collapses syndicated quote lineages into an effective independent source count (`n_eff`), propagates unresolved contention across directed multi-hop entity dependency graphs, calibrates continuous `0-100` confidence and contention around the `70.0` default usable floor (with zero binary pass/fail erasure), and seals every conflict, node assessment, and full audit with deterministic RFC 8785 JCS SHA-256 receipts (`config/default_verifier_grid.json`).

## Key Capabilities

- **Multi-silo `(entity, attribute)` grouping & syndicated quote-lineage collapse (`n_eff`):** Deduplicates shared `lineage_id`, `quote_origin_id`, or normalized `verbatim_quote` digests so syndicated wire copies cannot masquerade as independent multi-source corroboration above the `70.0` floor.
- **Specification, lead-time, capex & polarity contradiction detection:** Resolves declarative attribute-regime tolerances (`specification_tolerance_ratio`, `lead_time_tolerance_ratio`, `capex_tolerance_ratio`, `numeric_tolerance_ratio`) alongside `affirm` vs `negate` polarity checks across distinct documents.
- **Multi-hop entity dependency contention propagation (`verify_multihop_claim_graph`):** Propagates upstream tier contention along directed entity dependency edges (`source_entity -> target_entity`) with grid-governed hop caps and multiplicative attenuation, lowering downstream `effective_confidence_0_100` when upstream dependencies are contested.
- **Continuous `0-100` analog confidence & contention calibration (`70.0` default floor):** Emits continuous `confidence_0_100`, `effective_confidence_0_100`, `contention_0_100`, `propagated_contention_0_100`, `usable_confidence_floor_0_100` (`70.0` default; `80.0` in `strict_audit`; `60.0` in `fast_triage`), and `confidence_margin_vs_floor`.
- **Computer-Use screen-action pre-click verification (`verify_screen_action_claims`):** Evaluates proposed UI action claims against governing policies and specifications before execution.
- **RFC 8785 JCS SHA-256 audit receipts:** Canonicalizes payloads by UTF-16 code unit key ordering with `-0.0` normalization and non-finite number rejection, sealing every conflict (`conflict_jcs_sha256`), group (`group_jcs_sha256`), entity (`entity_jcs_sha256`), and full receipt (`receipt_sha256`) with offline tamper verification (`--verify-receipt`).
- **Zero hardcoded magic literals:** Enforced mechanically via AST testing across `src/multihop_verifier/`.

## Quickstart

```bash
PYTHONPATH=src python3 -m multihop_verifier.cli --grid config/default_verifier_grid.json
PYTHONPATH=src python3 -m multihop_verifier.cli --grid config/default_verifier_grid.json --graph
PYTHONPATH=src python3 -m multihop_verifier.cli --grid config/default_verifier_grid.json --graph --regime strict_audit
PYTHONPATH=src python3 -m multihop_verifier.cli --verify-receipt receipt.json
PYTHONPATH=src python3 -m pytest -q
```

## Architecture & Repository Artifacts

```text
Multi-Silo Claims + Entity Edges -> Syndicated Lineage Collapse (n_eff) -> Spec / Lead-Time / Capex / Polarity Checks -> Multi-Hop Contention Propagation -> 0-100 Analog Calibration (70.0 Floor) -> RFC 8785 JCS SHA-256 Receipt
```

- [SKILL.md](SKILL.md): Agent skill specification, multi-silo graph workflow, `n_eff` lineage collapse, `0-100` analog calibration, and RFC 8785 JCS verification.
- [ATTRIBUTION_AND_PRIOR_ART.md](ATTRIBUTION_AND_PRIOR_ART.md): Clean-room originality notice and foundational prior-art citations.
- [llms.txt](llms.txt): Machine-readable discovery index for agents and crawlers.
- [config/default_verifier_grid.json](config/default_verifier_grid.json): Declarative tolerance ratios, attribute classes, multi-hop propagation parameters, regimes, and synthetic multi-silo fixtures.

## Companion Free Analog Org Brain Ecosystem

- **Open-Core Org Brain Generator:** [org-brain-generator](https://github.com/Amarel-Taylor-Scott/org-brain-generator) - pure-stdlib MIT workspace generator across composable presets, CLI subcommands, MCP tools, and `0-100` analog confidence calibration (`70.0` default floor).
- **Org Brain Readiness & Contention Grader:** [teleionlabs.com/grader](https://teleionlabs.com/grader) - free continuous `0-100` epistemic confidence and contention evaluator.
- **Public Benchmarks & Portfolio:** [benchmarks.teleionlabs.com/portfolio](https://benchmarks.teleionlabs.com/portfolio/) - reproducible multi-hop verification evaluations and open releases.

## License

MIT License. See [LICENSE](LICENSE).
