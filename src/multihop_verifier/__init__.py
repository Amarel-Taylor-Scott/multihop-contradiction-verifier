"""Pure-stdlib multi-document claim graph auditor with 0-100 analog calibration and RFC 8785 JCS receipts."""
from __future__ import annotations

from multihop_verifier.jcs import jcs_canonicalize, jcs_sha256, verify_jcs_receipt
from multihop_verifier.verifier import (
    detect_contradictions,
    resolve_grid_params,
    verify_screen_action_claims,
)

__version__ = "0.3.0"

__all__ = [
    "__version__",
    "detect_contradictions",
    "jcs_canonicalize",
    "jcs_sha256",
    "resolve_grid_params",
    "verify_jcs_receipt",
    "verify_screen_action_claims",
]
