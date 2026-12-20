"""Multi-document claim graph builder and contradiction audit verifier."""
from __future__ import annotations

from collections import defaultdict
from typing import Any


def detect_contradictions(claims: list[dict[str, Any]], params: dict[str, Any]) -> dict[str, Any]:
    tol = float(params["numeric_tolerance_ratio"])
    sev_num = int(params["severity_numeric_conflict"])
    sev_pol = int(params["severity_polarity_conflict"])
    digits = int(params["round_digits"])

    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for c in claims:
        key = (str(c["entity"]).strip().lower(), str(c["attribute"]).strip().lower())
        grouped[key].append(c)

    contradictions: list[dict[str, Any]] = []
    for (ent, attr), group in sorted(grouped.items()):
        for i in range(len(group)):
            for j in range(i + 1, len(group)):
                a = group[i]
                b = group[j]
                if a.get("doc_id") == b.get("doc_id"):
                    continue
                pol_a = str(a.get("polarity", "affirm")).lower()
                pol_b = str(b.get("polarity", "affirm")).lower()
                val_a = a.get("value")
                val_b = b.get("value")
                if pol_a != pol_b and str(val_a).lower() == str(val_b).lower():
                    contradictions.append(
                        {
                            "entity": a["entity"],
                            "attribute": a["attribute"],
                            "conflict_type": "polarity_contradiction",
                            "severity": sev_pol,
                            "doc_a": a["doc_id"],
                            "doc_b": b["doc_id"],
                            "evidence": f"{pol_a}({val_a}) vs {pol_b}({val_b})",
                        }
                    )
                elif isinstance(val_a, (int, float)) and isinstance(val_b, (int, float)):
                    denom = max(abs(float(val_a)), abs(float(val_b)), 1.0)
                    diff_ratio = abs(float(val_a) - float(val_b)) / denom
                    if diff_ratio > tol:
                        contradictions.append(
                            {
                                "entity": a["entity"],
                                "attribute": a["attribute"],
                                "conflict_type": "numeric_contradiction",
                                "severity": sev_num,
                                "doc_a": a["doc_id"],
                                "doc_b": b["doc_id"],
                                "delta_ratio": round(diff_ratio, digits),
                                "evidence": f"{val_a} vs {val_b}",
                            }
                        )

    contradictions.sort(key=lambda x: x["severity"], reverse=True)
    return {
        "claims_evaluated": len(claims),
        "entity_attribute_groups": len(grouped),
        "contradictions_found": len(contradictions),
        "contradictions": contradictions,
    }
