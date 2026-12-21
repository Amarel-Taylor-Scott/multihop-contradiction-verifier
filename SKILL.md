---
name: multihop-contradiction-verifier
description: Pure-stdlib multi-silo supply-chain, specification, and filing contradiction graph verifier featuring syndicated quote-lineage collapse (n_eff), lead-time/capex/spec discrepancy checks, 0-100 analog confidence calibration (70.0 floor), and RFC 8785 JCS SHA-256 receipts.
---

# multihop-contradiction-verifier

Use this skill when auditing multi-silo claim packets and directed entity dependency graphs (engineering datasheets, supplier schedules, regulatory filings, invoices, contracts, or RAG retrieval bundles) for cross-source polarity conflicts, specification/lead-time/capex discrepancies, syndicated wire echo inflation (`n_eff`), and multi-hop contention propagation with continuous `0-100` analog confidence calibration (`70.0` default usable floor) and tamper-evident RFC 8785 JCS SHA-256 audit receipts.

## Scope and Guarantees

- Pure Python 3.10+ standard library only (`collections`, `hashlib`, `json`, `math`, `argparse`, `pathlib`): zero third-party runtime packages, zero local model daemons, and zero network calls.
- All relative numeric, specification, lead-time, and capex tolerance bounds, syndicated echo weights, multi-hop attenuation factors, `0-100` analog confidence parameters (`usable_confidence_floor_0_100 = 70.0`), and regimes (`default`, `strict_audit`, `fast_triage`) live in `config/default_verifier_grid.json` (`oss.multihop_contradiction_verifier.grid.v2`).
- Emits deterministic RFC 8785 JCS SHA-256 receipts (`receipt_sha256`, `conflict_jcs_sha256`, `group_jcs_sha256`, `entity_jcs_sha256`) verifiable offline via `verify_jcs_receipt` or `--verify-receipt`.

## CLI and Python Usage

```bash
PYTHONPATH=src python3 -m multihop_verifier.cli --grid config/default_verifier_grid.json
PYTHONPATH=src python3 -m multihop_verifier.cli --grid config/default_verifier_grid.json --graph
PYTHONPATH=src python3 -m multihop_verifier.cli --grid config/default_verifier_grid.json --graph --regime strict_audit --usable-floor 80
PYTHONPATH=src python3 -m multihop_verifier.cli --verify-receipt receipt.json
```

```python
import json
from pathlib import Path
from multihop_verifier import (
    resolve_grid_params,
    verify_jcs_receipt,
    verify_multihop_claim_graph,
)

grid = json.loads(Path("config/default_verifier_grid.json").read_text(encoding="utf-8"))
params = resolve_grid_params(grid, regime="default")
packet = grid["sample_multihop_graph"]
report = verify_multihop_claim_graph(packet["claims"], packet["edges"], params)
assert verify_jcs_receipt(report)["valid"] is True
```

## Conformance Verification

```bash
PYTHONPATH=src python3 -m pytest -q
```

## Related Ecosystem

- Free Zero-API Computer-Use Onboarding & Pre-Click 70% Confidence Co-Pilot: https://teleionlabs.com/computer-use
- Local documentation index: [README.md](README.md), [llms.txt](llms.txt), [ATTRIBUTION_AND_PRIOR_ART.md](ATTRIBUTION_AND_PRIOR_ART.md)
