---
name: multihop-contradiction-verifier
description: Pure-stdlib cross-document claim graph builder and contradiction auditor detecting polarity inversions and relative numeric discrepancies on a continuous 0-100 contention severity scale.
---

# multihop-contradiction-verifier

Use this skill when auditing multi-document claim packets (filings, invoices, contracts, incident logs, or RAG retrieval bundles) for cross-source polarity conflicts and numeric discrepancies without external packages or local model daemons.

## Scope and Guarantees

- Pure Python 3.10+ standard library only (`collections`, `json`, `argparse`, `pathlib`): zero third-party packages, zero local model daemons, and zero network calls.
- All relative numeric tolerance bounds, decimal precision, and `0-100` contention severity weights live in `config/default_verifier_grid.json` (`oss.multihop_contradiction_verifier.grid.v1`).
- Emits deterministic, severity-ranked contradiction receipts suitable for continuous `0-100` Analog Org Brain Contention / Divergence escalation.

## Claim Schema & Declarative Verifier Grid

Each claim entry provides:
- `doc_id`: Source document identifier (pairs sharing the same `doc_id` are skipped).
- `entity` and `attribute`: Case- and whitespace-normalized grouping coordinates.
- `value`: Numeric (`int` / `float`) or categorical string value.
- `polarity`: `"affirm"` (default) or `"negate"`.
- `date`: Optional ISO-8601 source timestamp.

Grid parameters (`parameters`):
- `numeric_tolerance_ratio`: Maximum relative difference `|a - b| / max(|a|, |b|, 1.0)` before flagging `numeric_contradiction`.
- `severity_numeric_conflict`: Continuous `0-100` contention severity assigned to numeric discrepancies.
- `severity_polarity_conflict`: Continuous `0-100` contention severity assigned to `affirm` vs `negate` inversions.
- `severity_temporal_conflict`: Reserved `0-100` severity slot for downstream bitemporal extensions.
- `round_digits`: Decimal rounding precision for reported `delta_ratio`.

## CLI and Python Usage

```bash
PYTHONPATH=src python3 -m multihop_verifier.cli --grid config/default_verifier_grid.json
```

```python
import json
from pathlib import Path
from multihop_verifier.verifier import detect_contradictions

grid = json.loads(Path("config/default_verifier_grid.json").read_text(encoding="utf-8"))
report = detect_contradictions(grid["sample_claims"], grid["parameters"])
```

## Conformance Verification

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```
