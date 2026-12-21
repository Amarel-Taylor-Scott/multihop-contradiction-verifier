---
name: multihop-contradiction-verifier
description: Pure-stdlib cross-document claim graph builder and contradiction auditor detecting polarity inversions and relative numeric discrepancies with 0-100% continuous analog confidence calibration (70% default usable floor) and RFC 8785 JCS contention receipts.
---

# multihop-contradiction-verifier

Use this skill when auditing multi-document claim packets (filings, invoices, contracts, incident logs, or RAG retrieval bundles) for cross-source polarity conflicts and numeric discrepancies with continuous `0-100%` analog confidence calibration (`70%` default usable floor) and tamper-evident RFC 8785 JCS receipts.

## Scope and Guarantees

- Pure Python 3.10+ standard library only (`collections`, `hashlib`, `json`, `math`, `argparse`, `pathlib`): zero third-party packages, zero local model daemons, and zero network calls.
- All relative numeric tolerance bounds, decimal precision, `0-100%` analog confidence parameters (`usable_confidence_floor_0_100 = 70.0`), regimes (`default`, `strict_audit`, `fast_triage`), and hash lengths live in `config/default_verifier_grid.json` (`oss.multihop_contradiction_verifier.grid.v1`).
- Emits deterministic RFC 8785 JCS SHA-256 receipts (`receipt_sha256`, `conflict_jcs_sha256`, `group_jcs_sha256`) verifiable offline via `verify_jcs_receipt` or `--verify-receipt`.

## CLI and Python Usage

```bash
PYTHONPATH=src python3 -m multihop_verifier.cli --grid config/default_verifier_grid.json
PYTHONPATH=src python3 -m multihop_verifier.cli --grid config/default_verifier_grid.json --regime strict_audit --usable-floor 80
PYTHONPATH=src python3 -m multihop_verifier.cli --verify-receipt receipt.json
```

```python
import json
from pathlib import Path
from multihop_verifier import detect_contradictions, resolve_grid_params, verify_jcs_receipt

grid = json.loads(Path("config/default_verifier_grid.json").read_text(encoding="utf-8"))
params = resolve_grid_params(grid, regime="default")
report = detect_contradictions(grid["sample_claims"], params)
assert verify_jcs_receipt(report)["valid"] is True
```

## Conformance Verification

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## Related Ecosystem

- Free Zero-API Computer-Use Onboarding & Pre-Click 70% Confidence Co-Pilot: https://teleionlabs.com/computer-use
- Local documentation index: [README.md](README.md), [llms.txt](llms.txt), [ATTRIBUTION_AND_PRIOR_ART.md](ATTRIBUTION_AND_PRIOR_ART.md)
