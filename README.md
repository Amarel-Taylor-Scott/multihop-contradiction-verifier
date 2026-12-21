# multihop-contradiction-verifier

Lightweight, zero-dependency Python verification harness for cross-document claim grouping, numeric discrepancy detection, polarity contradiction auditing, and continuous `0-100` contention severity scoring across multi-source document packets.

## Why

Real organizations rarely operate on static, conflict-free documents: contracts, receipts, filings, and handoffs routinely disagree across departments and timestamps. `multihop-contradiction-verifier` groups structured claims by normalized `(entity, attribute)` pairs across distinct `doc_id` sources and emits deterministic `0-100` contention severity signals governed by declarative JSON parameters (`config/default_verifier_grid.json`).

## Key Capabilities

- **Cross-document `(entity, attribute)` grouping:** Normalizes entity and attribute keys while ignoring intra-document pairs so cross-source discrepancies surface cleanly.
- **Polarity contradiction detection:** Flags `affirm` vs `negate` assertions over matching claim values across distinct source documents (`polarity_contradiction`).
- **Scale-safe relative numeric auditing:** Computes `|a - b| / max(|a|, |b|, 1.0)` against declarative `numeric_tolerance_ratio` bounds (`numeric_contradiction`).
- **Continuous `0-100` contention severity:** Ranks detected conflicts on a `0-100` analog contention axis (`severity_numeric_conflict`, `severity_polarity_conflict`) ready for High-Contention Escalation workflows inside an Analog Org Brain.

## Quickstart

```bash
PYTHONPATH=src python3 -m multihop_verifier.cli --grid config/default_verifier_grid.json
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## Architecture & Repository Artifacts

```text
Multi-Source Claims -> (Entity, Attribute) Grouping -> Cross-Doc Polarity & Relative-Delta Checks -> 0-100 Contention Severity Ranking
```

- [SKILL.md](SKILL.md): Agent skill specification, claim schema, and grid parameters.
- [ATTRIBUTION_AND_PRIOR_ART.md](ATTRIBUTION_AND_PRIOR_ART.md): Clean-room originality notice and foundational prior-art citations.
- [llms.txt](llms.txt): Machine-readable discovery index for agents and crawlers.
- [config/default_verifier_grid.json](config/default_verifier_grid.json): Declarative tolerance ratios, `0-100` contention severities, and sample claims.

## Companion Analog Org Brain Ecosystem

- **Teleion Labs Analog Org Brain Platform:** [teleionlabs.com](https://teleionlabs.com/) - managed edge context vaults, `0-100` Confidence & Contention scoring, and multi-agent MCP memory.
- **Org Brain Readiness & Contention Grader:** [app.teleionlabs.com/grader](https://app.teleionlabs.com/grader) - benchmark cross-source organizational contention and epistemic readiness.
- **Plans & Value-Metric Packaging:** [app.teleionlabs.com/pricing](https://app.teleionlabs.com/pricing) - Free Sandbox, Pro, Team, and Multi-Client Agency vaults indexed by Weighted Context Signals.
- **Open-Core Org Brain Generator:** [github.com/Amarel-Taylor-Scott/org-brain-generator](https://github.com/Amarel-Taylor-Scott/org-brain-generator) - pure-stdlib workspace generator across 7 composable presets and `0-100` analog contention calibration.
- **Public Benchmarks & Portfolio:** [benchmarks.teleionlabs.com/portfolio](https://benchmarks.teleionlabs.com/portfolio/) - reproducible multi-hop verification evaluations and open releases.

## License

MIT License. See [LICENSE](LICENSE).
