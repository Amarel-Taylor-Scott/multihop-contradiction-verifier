"""Pure-stdlib multi-silo claim graph auditor with syndicated n_eff collapse, 0-100 analog calibration, and RFC 8785 JCS receipts."""
from __future__ import annotations

from multihop_verifier.jcs import jcs_canonicalize, jcs_sha256, verify_jcs_receipt
from multihop_verifier.verifier import (
    classify_attribute_regime,
    compute_effective_source_count,
    detect_contradictions,
    resolve_grid_params,
    verify_multihop_claim_graph,
    verify_screen_action_claims,
)

__version__ = "0.4.0"

__all__ = [
    "__version__",
    "classify_attribute_regime",
    "compute_effective_source_count",
    "detect_contradictions",
    "jcs_canonicalize",
    "jcs_sha256",
    "resolve_grid_params",
    "verify_jcs_receipt",
    "verify_multihop_claim_graph",
    "verify_screen_action_claims",
]
