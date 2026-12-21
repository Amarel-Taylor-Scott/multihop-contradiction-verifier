"""Multi-document claim graph builder, 0-100 analog calibration, and RFC 8785 JCS contention verifier."""
from __future__ import annotations

from collections import defaultdict
from typing import Any, Mapping

from multihop_verifier.jcs import jcs_sha256


def _clamp_analog(value: float, scale_max: float) -> float:
    if value < 0.0:
        return 0.0
    if value > scale_max:
        return scale_max
    return value


def resolve_grid_params(
    grid: Mapping[str, Any],
    regime: str = "default",
    usable_floor_override: float | None = None,
) -> dict[str, Any]:
    """Merge declarative verifier grid parameters with an optional regime and usable-floor override."""
    params = dict(grid["parameters"])
    regimes = grid.get("regimes", {})
    if regime not in regimes and regime != "default":
        raise KeyError(f"Unknown regime '{regime}'. Available: {sorted(regimes)}")
    for key, val in dict(regimes.get(regime, {})).items():
        params[key] = val
    if usable_floor_override is not None:
        scale_max = float(params["scale_max"])
        params["usable_confidence_floor_0_100"] = _clamp_analog(float(usable_floor_override), scale_max)
    return params


def detect_contradictions(
    claims: list[dict[str, Any]],
    params: dict[str, Any],
    usable_floor_override: float | None = None,
) -> dict[str, Any]:
    """Detect cross-document contradictions with continuous 0-100 analog confidence and RFC 8785 JCS receipts."""
    tol = float(params["numeric_tolerance_ratio"])
    sev_num = int(params["severity_numeric_conflict"])
    sev_pol = int(params["severity_polarity_conflict"])
    digits = int(params["round_digits"])

    scale_max = float(params["scale_max"])
    base_floor = float(params["usable_confidence_floor_0_100"])
    usable_floor = (
        base_floor
        if usable_floor_override is None
        else _clamp_analog(float(usable_floor_override), scale_max)
    )
    base_corr_conf = float(params["base_corroboration_confidence_0_100"])
    single_src_conf = float(params["single_source_confidence_0_100"])
    doc_bonus = float(params["corroboration_doc_bonus_0_100"])
    conflict_penalty_w = float(params["conflict_penalty_weight"])
    hex_len = int(params["hash_hex_length"])

    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for claim in claims:
        key = (str(claim["entity"]).strip().lower(), str(claim["attribute"]).strip().lower())
        grouped[key].append(claim)

    contradictions: list[dict[str, Any]] = []
    group_assessments: list[dict[str, Any]] = []

    for (ent, attr), group in sorted(grouped.items()):
        group_conflicts: list[dict[str, Any]] = []
        distinct_docs = sorted({str(item.get("doc_id") or "") for item in group if str(item.get("doc_id") or "")})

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
                    conflict_body: dict[str, Any] = {
                        "entity": a["entity"],
                        "attribute": a["attribute"],
                        "conflict_type": "polarity_contradiction",
                        "severity": sev_pol,
                        "doc_a": a["doc_id"],
                        "doc_b": b["doc_id"],
                        "evidence": f"{pol_a}({val_a}) vs {pol_b}({val_b})",
                    }
                    conflict_entry = {
                        **conflict_body,
                        "conflict_jcs_sha256": jcs_sha256(conflict_body, hex_length=hex_len),
                    }
                    group_conflicts.append(conflict_entry)
                elif (
                    isinstance(val_a, (int, float))
                    and not isinstance(val_a, bool)
                    and isinstance(val_b, (int, float))
                    and not isinstance(val_b, bool)
                ):
                    denom = max(abs(float(val_a)), abs(float(val_b)), 1.0)
                    diff_ratio = abs(float(val_a) - float(val_b)) / denom
                    if diff_ratio > tol:
                        conflict_body = {
                            "entity": a["entity"],
                            "attribute": a["attribute"],
                            "conflict_type": "numeric_contradiction",
                            "severity": sev_num,
                            "doc_a": a["doc_id"],
                            "doc_b": b["doc_id"],
                            "delta_ratio": round(diff_ratio, digits),
                            "evidence": f"{val_a} vs {val_b}",
                        }
                        conflict_entry = {
                            **conflict_body,
                            "conflict_jcs_sha256": jcs_sha256(conflict_body, hex_length=hex_len),
                        }
                        group_conflicts.append(conflict_entry)

        contradictions.extend(group_conflicts)

        doc_count = len(distinct_docs)
        if doc_count <= 0:
            raw_signal = 0.0
        elif doc_count == 1:
            raw_signal = single_src_conf
        else:
            extra_docs = float(doc_count - 1)
            raw_signal = _clamp_analog(base_corr_conf + (extra_docs * doc_bonus), scale_max)

        group_contention = (
            0.0
            if not group_conflicts
            else _clamp_analog(float(max(int(c["severity"]) for c in group_conflicts)), scale_max)
        )
        group_conf = _clamp_analog(raw_signal - (group_contention * conflict_penalty_w), scale_max)
        margin = round(group_conf - usable_floor, digits)
        meets_floor = bool(group_conf >= usable_floor and len(group_conflicts) == 0)

        assessment_body: dict[str, Any] = {
            "entity_key": ent,
            "attribute_key": attr,
            "claim_count": len(group),
            "distinct_doc_count": doc_count,
            "conflict_count": len(group_conflicts),
            "signal_strength_0_100": round(raw_signal, digits),
            "contention_0_100": round(group_contention, digits),
            "confidence_0_100": round(group_conf, digits),
            "usable_confidence_floor_0_100": round(usable_floor, digits),
            "confidence_margin_vs_floor": margin,
            "meets_usable_confidence_floor": meets_floor,
        }
        group_assessments.append(
            {
                **assessment_body,
                "group_jcs_sha256": jcs_sha256(assessment_body, hex_length=hex_len),
            }
        )

    contradictions.sort(
        key=lambda item: (-int(item["severity"]), str(item["entity"]), str(item["attribute"]), str(item["doc_a"]))
    )

    if group_assessments:
        conf_vals = [float(item["confidence_0_100"]) for item in group_assessments]
        cont_vals = [float(item["contention_0_100"]) for item in group_assessments]
        usable_groups = sum(1 for item in group_assessments if bool(item["meets_usable_confidence_floor"]))
        mean_conf = round(sum(conf_vals) / float(len(conf_vals)), digits)
        mean_cont = round(sum(cont_vals) / float(len(cont_vals)), digits)
        max_cont = round(max(cont_vals), digits)
    else:
        usable_groups = 0
        mean_conf = 0.0
        mean_cont = 0.0
        max_cont = 0.0

    below_groups = len(group_assessments) - usable_groups
    posture = (
        "usable_confident"
        if group_assessments and below_groups == 0 and len(contradictions) == 0
        else "elevated_contention_review"
    )

    payload: dict[str, Any] = {
        "receipt_schema_id": "universal.multihop_contention_jcs_receipt.v1",
        "canonicalization": "RFC8785-JCS",
        "claims_evaluated": len(claims),
        "entity_attribute_groups": len(grouped),
        "contradictions_found": len(contradictions),
        "contradictions": contradictions,
        "analog_calibration": {
            "scale_max": scale_max,
            "usable_confidence_floor_0_100": round(usable_floor, digits),
            "mean_confidence_0_100": mean_conf,
            "mean_contention_0_100": mean_cont,
            "max_contention_0_100": max_cont,
            "usable_group_count": usable_groups,
            "below_floor_retained_count": below_groups,
            "calibration_posture": posture,
        },
        "group_assessments": group_assessments,
    }
    payload["receipt_sha256"] = jcs_sha256(payload, hex_length=hex_len)
    return payload
