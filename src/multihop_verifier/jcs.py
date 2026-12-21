"""Pure-stdlib RFC 8785 JSON Canonicalization Scheme (JCS) and SHA-256 receipt verifier."""
from __future__ import annotations

import hashlib
import json
import math
from typing import Any, Mapping


def _format_jcs_number(value: float) -> str:
    if not math.isfinite(value):
        raise ValueError(f"RFC 8785 JCS prohibits non-finite numbers: {value!r}")
    if value == 0.0:
        return "0"
    if value.is_integer():
        return str(int(value))
    return json.dumps(value, allow_nan=False)


def jcs_canonicalize(value: Any) -> str:
    """Serialize a JSON-compatible value into canonical RFC 8785 JCS text."""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return _format_jcs_number(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False, allow_nan=False)
    if isinstance(value, (list, tuple)):
        return "[" + ",".join(jcs_canonicalize(item) for item in value) + "]"
    if isinstance(value, Mapping):
        ordered_keys = sorted(
            (str(k) for k in value.keys()),
            key=lambda key: key.encode("utf-16-be"),
        )
        pairs = [
            f"{json.dumps(k, ensure_ascii=False, allow_nan=False)}:{jcs_canonicalize(value[k])}"
            for k in ordered_keys
        ]
        return "{" + ",".join(pairs) + "}"
    raise TypeError(f"Unsupported type for RFC 8785 JCS canonicalization: {type(value).__name__}")


def jcs_sha256(value: Any, hex_length: int | None = None) -> str:
    """Compute SHA-256 hex digest of UTF-8 RFC 8785 JCS canonical JSON."""
    canonical = jcs_canonicalize(value)
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    if hex_length is None:
        return digest
    return digest[:hex_length]


def verify_jcs_receipt(
    receipt: Mapping[str, Any],
    digest_field: str = "receipt_sha256",
    hex_length: int | None = None,
) -> dict[str, Any]:
    """Verify an RFC 8785 JCS receipt payload against its embedded SHA-256 digest."""
    recorded = str(receipt.get(digest_field) or "")
    body = {k: v for k, v in receipt.items() if k != digest_field}
    expected_len = hex_length if hex_length is not None else (len(recorded) if recorded else None)
    computed = jcs_sha256(body, hex_length=expected_len)
    return {
        "valid": bool(recorded) and recorded == computed,
        "canonicalization": "RFC8785-JCS",
        "digest_field": digest_field,
        "recorded_sha256": recorded,
        "computed_sha256": computed,
    }
