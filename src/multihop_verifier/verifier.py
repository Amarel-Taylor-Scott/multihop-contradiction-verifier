"""Multi-silo claim graph builder, syndicated lineage collapse (n_eff), 0-100 analog calibration, and RFC 8785 JCS receipts."""
from __future__ import annotations

from collections import defaultdict, deque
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


def classify_attribute_regime(
    attribute_key: str,
    params: Mapping[str, Any],
) -> tuple[str, float, int]:
    """Resolve conflict type, relative numeric tolerance, and severity from declarative attribute classes."""
    attr_lower = attribute_key.strip().lower()
    keyword_map = params.get("attribute_class_keywords") or {}

    spec_tokens = keyword_map.get("specification") or []
    if any(str(tok).lower() in attr_lower for tok in spec_tokens):
        return (
            "specification_contradiction",
            float(params.get("specification_tolerance_ratio", params["numeric_tolerance_ratio"])),
            int(params.get("severity_specification_conflict", params["severity_numeric_conflict"])),
        )

    lead_tokens = keyword_map.get("lead_time") or []
    if any(str(tok).lower() in attr_lower for tok in lead_tokens):
        return (
            "lead_time_contradiction",
            float(params.get("lead_time_tolerance_ratio", params["numeric_tolerance_ratio"])),
            int(params.get("severity_lead_time_conflict", params["severity_numeric_conflict"])),
        )

    capex_tokens = keyword_map.get("capex") or []
    if any(str(tok).lower() in attr_lower for tok in capex_tokens):
        return (
            "capex_contradiction",
            float(params.get("capex_tolerance_ratio", params["numeric_tolerance_ratio"])),
            int(params.get("severity_capex_conflict", params["severity_numeric_conflict"])),
        )

    return (
        "numeric_contradiction",
        float(params["numeric_tolerance_ratio"]),
        int(params["severity_numeric_conflict"]),
    )


def compute_effective_source_count(
    group: list[dict[str, Any]],
    params: Mapping[str, Any],
) -> dict[str, Any]:
    """Collapse syndicated quote/wire lineages into effective independent source count (n_eff)."""
    digits = int(params["round_digits"])
    echo_weight = max(0.0, min(1.0, float(params.get("syndicated_echo_weight", 0.0))))
    hex_len = int(params["hash_hex_length"])

    docs_seen: dict[str, str] = {}
    silos_seen: set[str] = set()
    for idx, item in enumerate(group):
        doc_id = str(item.get("doc_id") or f"anon_doc_{idx + 1}").strip()
        silo_id = str(item.get("silo_id") or "").strip().lower()
        if silo_id:
            silos_seen.add(silo_id)
        if doc_id in docs_seen:
            continue

        explicit_lineage = str(item.get("lineage_id") or item.get("quote_origin_id") or "").strip().lower()
        raw_quote = str(item.get("verbatim_quote") or "").strip().lower()
        if explicit_lineage:
            lineage_key = f"lineage:{explicit_lineage}"
        elif raw_quote:
            normalized_quote = " ".join(raw_quote.split())
            lineage_key = f"quote:{jcs_sha256(normalized_quote, hex_length=hex_len)}"
        else:
            lineage_key = f"doc:{doc_id.lower()}"
        docs_seen[doc_id] = lineage_key

    by_lineage: dict[str, int] = defaultdict(int)
    for lineage_key in docs_seen.values():
        by_lineage[lineage_key] += 1

    n_eff = 0.0
    syndicated_dups = 0
    for count in by_lineage.values():
        extra = max(0, count - 1)
        syndicated_dups += extra
        n_eff += 1.0 + (float(extra) * echo_weight)

    return {
        "distinct_doc_count": len(docs_seen),
        "distinct_lineage_count": len(by_lineage),
        "distinct_silo_count": len(silos_seen) if silos_seen else (1 if docs_seen else 0),
        "syndicated_duplicate_doc_count": syndicated_dups,
        "effective_independent_sources_n_eff": round(n_eff, digits),
    }


def detect_contradictions(
    claims: list[dict[str, Any]],
    params: dict[str, Any],
    usable_floor_override: float | None = None,
) -> dict[str, Any]:
    """Detect cross-document contradictions with syndicated n_eff collapse, 0-100 analog calibration, and RFC 8785 JCS receipts."""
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
    silo_bonus = float(params.get("cross_silo_corroboration_bonus_0_100", 0.0))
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
        conflict_kind, attr_tol, attr_sev = classify_attribute_regime(attr, params)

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
                    if a.get("silo_id") or b.get("silo_id"):
                        conflict_body["silo_a"] = str(a.get("silo_id") or "")
                        conflict_body["silo_b"] = str(b.get("silo_id") or "")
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
                    if diff_ratio > attr_tol:
                        conflict_body = {
                            "entity": a["entity"],
                            "attribute": a["attribute"],
                            "conflict_type": conflict_kind,
                            "severity": attr_sev,
                            "doc_a": a["doc_id"],
                            "doc_b": b["doc_id"],
                            "delta_ratio": round(diff_ratio, digits),
                            "tolerance_ratio": round(attr_tol, digits),
                            "evidence": f"{val_a} vs {val_b}",
                        }
                        if a.get("silo_id") or b.get("silo_id"):
                            conflict_body["silo_a"] = str(a.get("silo_id") or "")
                            conflict_body["silo_b"] = str(b.get("silo_id") or "")
                        conflict_entry = {
                            **conflict_body,
                            "conflict_jcs_sha256": jcs_sha256(conflict_body, hex_length=hex_len),
                        }
                        group_conflicts.append(conflict_entry)

        contradictions.extend(group_conflicts)

        lineage_stats = compute_effective_source_count(group, params)
        doc_count = int(lineage_stats["distinct_doc_count"])
        silo_count = int(lineage_stats["distinct_silo_count"])
        n_eff = float(lineage_stats["effective_independent_sources_n_eff"])

        if n_eff <= 0.0:
            raw_signal = 0.0
        elif n_eff <= 1.0:
            raw_signal = single_src_conf * n_eff
        else:
            extra_eff = n_eff - 1.0
            extra_silos = float(max(0, silo_count - 1))
            raw_signal = _clamp_analog(
                base_corr_conf + (extra_eff * doc_bonus) + (extra_silos * silo_bonus),
                scale_max,
            )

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
            "distinct_lineage_count": int(lineage_stats["distinct_lineage_count"]),
            "distinct_silo_count": silo_count,
            "syndicated_duplicate_doc_count": int(lineage_stats["syndicated_duplicate_doc_count"]),
            "effective_independent_sources_n_eff": n_eff,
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
        "receipt_schema_id": "universal.multihop_contention_jcs_receipt.v2",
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


def verify_multihop_claim_graph(
    claims: list[dict[str, Any]],
    edges: list[dict[str, Any]],
    params: dict[str, Any],
    usable_floor_override: float | None = None,
) -> dict[str, Any]:
    """Verify multi-silo claims across a directed multi-hop entity dependency graph with RFC 8785 JCS receipts."""
    scale_max = float(params["scale_max"])
    digits = int(params["round_digits"])
    hex_len = int(params["hash_hex_length"])
    base_floor = float(params["usable_confidence_floor_0_100"])
    usable_floor = (
        base_floor
        if usable_floor_override is None
        else _clamp_analog(float(usable_floor_override), scale_max)
    )
    max_hops = int(params.get("max_propagation_hops", 1))
    attenuation = max(0.0, min(1.0, float(params.get("hop_attenuation_factor", 0.0))))
    prop_pen_w = float(params.get("propagated_contention_penalty_weight", 0.0))

    base_report = detect_contradictions(claims, params, usable_floor_override=usable_floor)

    entity_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for grp in base_report["group_assessments"]:
        entity_groups[str(grp["entity_key"])].append(grp)

    adjacency: dict[str, list[tuple[str, str, float]]] = defaultdict(list)
    all_entities: set[str] = set(entity_groups.keys())
    normalized_edges: list[dict[str, Any]] = []
    for edge in edges:
        src = str(edge["source_entity"]).strip().lower()
        dst = str(edge["target_entity"]).strip().lower()
        rel = str(edge.get("relation") or "depends_on").strip()
        weight = max(0.0, min(1.0, float(edge.get("weight", 1.0))))
        all_entities.add(src)
        all_entities.add(dst)
        adjacency[src].append((dst, rel, weight))
        normalized_edges.append(
            {
                "source_entity": src,
                "target_entity": dst,
                "relation": rel,
                "weight": round(weight, digits),
            }
        )

    direct_contention_by_ent: dict[str, float] = {}
    direct_conf_by_ent: dict[str, float] = {}
    direct_conflicts_by_ent: dict[str, int] = {}
    min_neff_by_ent: dict[str, float] = {}

    for ent in sorted(all_entities):
        grps = entity_groups.get(ent, [])
        if grps:
            direct_contention_by_ent[ent] = max(float(g["contention_0_100"]) for g in grps)
            direct_conf_by_ent[ent] = min(float(g["confidence_0_100"]) for g in grps)
            direct_conflicts_by_ent[ent] = sum(int(g["conflict_count"]) for g in grps)
            min_neff_by_ent[ent] = min(float(g["effective_independent_sources_n_eff"]) for g in grps)
        else:
            direct_contention_by_ent[ent] = 0.0
            direct_conf_by_ent[ent] = 0.0
            direct_conflicts_by_ent[ent] = 0
            min_neff_by_ent[ent] = 0.0

    propagated_by_ent: dict[str, float] = {ent: 0.0 for ent in all_entities}
    upstream_sources_by_ent: dict[str, set[str]] = {ent: set() for ent in all_entities}
    propagation_paths: list[dict[str, Any]] = []

    for origin in sorted(all_entities):
        origin_cont = direct_contention_by_ent[origin]
        if origin_cont <= 0.0 or max_hops <= 0:
            continue
        queue: deque[tuple[str, int, float, list[str]]] = deque([(origin, 0, origin_cont, [origin])])
        best_seen: dict[str, float] = {origin: origin_cont}
        while queue:
            curr, hop_count, curr_signal, path = queue.popleft()
            if hop_count >= max_hops:
                continue
            for nxt, rel, edge_w in adjacency.get(curr, []):
                if nxt in path:
                    continue
                next_hop = hop_count + 1
                attenuated = _clamp_analog(curr_signal * attenuation * edge_w, scale_max)
                if attenuated <= 0.0:
                    continue
                if attenuated > propagated_by_ent[nxt]:
                    propagated_by_ent[nxt] = attenuated
                upstream_sources_by_ent[nxt].add(origin)
                next_path = path + [nxt]
                propagation_paths.append(
                    {
                        "origin_entity": origin,
                        "target_entity": nxt,
                        "hop_distance": next_hop,
                        "last_relation": rel,
                        "path": next_path,
                        "propagated_contention_0_100": round(attenuated, digits),
                    }
                )
                if attenuated > best_seen.get(nxt, 0.0):
                    best_seen[nxt] = attenuated
                    queue.append((nxt, next_hop, attenuated, next_path))

    propagation_paths.sort(
        key=lambda p: (
            -float(p["propagated_contention_0_100"]),
            int(p["hop_distance"]),
            str(p["origin_entity"]),
            str(p["target_entity"]),
        )
    )

    entity_assessments: list[dict[str, Any]] = []
    for ent in sorted(all_entities):
        d_cont = direct_contention_by_ent[ent]
        p_cont = propagated_by_ent[ent]
        eff_cont = _clamp_analog(max(d_cont, p_cont), scale_max)
        d_conf = direct_conf_by_ent[ent]
        eff_conf = _clamp_analog(d_conf - (p_cont * prop_pen_w), scale_max)
        margin = round(eff_conf - usable_floor, digits)
        has_claims = bool(entity_groups.get(ent))
        d_conflicts = direct_conflicts_by_ent[ent]
        meets = bool(has_claims and d_conflicts == 0 and eff_conf >= usable_floor)

        if d_conflicts > 0:
            band = "direct_contradiction_retained"
        elif p_cont > 0.0 and not meets:
            band = "upstream_contention_below_floor"
        elif meets:
            band = "usable_above_floor"
        else:
            band = "below_usable_floor_retained"

        ent_body: dict[str, Any] = {
            "entity_key": ent,
            "attribute_group_count": len(entity_groups.get(ent, [])),
            "min_effective_sources_n_eff": round(min_neff_by_ent[ent], digits),
            "direct_conflict_count": d_conflicts,
            "direct_contention_0_100": round(d_cont, digits),
            "propagated_contention_0_100": round(p_cont, digits),
            "effective_contention_0_100": round(eff_cont, digits),
            "direct_confidence_0_100": round(d_conf, digits),
            "effective_confidence_0_100": round(eff_conf, digits),
            "usable_confidence_floor_0_100": round(usable_floor, digits),
            "confidence_margin_vs_floor": margin,
            "meets_usable_confidence_floor": meets,
            "upstream_contested_entities": sorted(upstream_sources_by_ent[ent]),
            "epistemic_band": band,
        }
        entity_assessments.append(
            {
                **ent_body,
                "entity_jcs_sha256": jcs_sha256(ent_body, hex_length=hex_len),
            }
        )

    if entity_assessments:
        e_confs = [float(e["effective_confidence_0_100"]) for e in entity_assessments]
        e_conts = [float(e["effective_contention_0_100"]) for e in entity_assessments]
        usable_ents = sum(1 for e in entity_assessments if bool(e["meets_usable_confidence_floor"]))
        mean_e_conf = round(sum(e_confs) / float(len(e_confs)), digits)
        mean_e_cont = round(sum(e_conts) / float(len(e_conts)), digits)
        max_e_cont = round(max(e_conts), digits)
    else:
        usable_ents = 0
        mean_e_conf = 0.0
        mean_e_cont = 0.0
        max_e_cont = 0.0

    below_ents = len(entity_assessments) - usable_ents
    graph_posture = (
        "usable_confident"
        if entity_assessments and below_ents == 0 and base_report["contradictions_found"] == 0
        else "elevated_contention_review"
    )

    graph_payload: dict[str, Any] = {
        "receipt_schema_id": "universal.multihop_graph_contention_jcs_receipt.v2",
        "canonicalization": "RFC8785-JCS",
        "claims_evaluated": len(claims),
        "edges_evaluated": len(normalized_edges),
        "entities_evaluated": len(entity_assessments),
        "contradictions_found": base_report["contradictions_found"],
        "contradictions": base_report["contradictions"],
        "propagation_paths_count": len(propagation_paths),
        "propagation_paths": propagation_paths,
        "graph_analog_calibration": {
            "scale_max": scale_max,
            "usable_confidence_floor_0_100": round(usable_floor, digits),
            "mean_entity_confidence_0_100": mean_e_conf,
            "mean_entity_contention_0_100": mean_e_cont,
            "max_entity_contention_0_100": max_e_cont,
            "usable_entity_count": usable_ents,
            "below_floor_entity_count": below_ents,
            "calibration_posture": graph_posture,
        },
        "entity_assessments": entity_assessments,
        "group_assessments": base_report["group_assessments"],
    }
    graph_payload["receipt_sha256"] = jcs_sha256(graph_payload, hex_length=hex_len)
    return graph_payload


def verify_screen_action_claims(
    proposed_claims: list[dict[str, Any]],
    governing_claims: list[dict[str, Any]],
    params: dict[str, Any],
    usable_floor_override: float | None = None,
) -> dict[str, Any]:
    """Verify Computer-Use on-screen proposed action claims against governing multi-doc claims."""
    scale_max = float(params["scale_max"])
    digits = int(params["round_digits"])
    hex_len = int(params["hash_hex_length"])
    uncorr_conf = float(params["uncorroborated_action_confidence_0_100"])
    base_floor = float(params["usable_confidence_floor_0_100"])
    usable_floor = (
        base_floor
        if usable_floor_override is None
        else _clamp_analog(float(usable_floor_override), scale_max)
    )

    tagged_proposed: list[dict[str, Any]] = []
    proposed_doc_ids: set[str] = set()
    proposed_keys: set[tuple[str, str]] = set()
    for idx, item in enumerate(proposed_claims):
        doc_id = str(item.get("doc_id") or f"screen_proposed_action_{idx + 1}")
        proposed_doc_ids.add(doc_id)
        key = (str(item["entity"]).strip().lower(), str(item["attribute"]).strip().lower())
        proposed_keys.add(key)
        tagged_proposed.append({**item, "doc_id": doc_id})

    gov_keys = {
        (str(g["entity"]).strip().lower(), str(g["attribute"]).strip().lower())
        for g in governing_claims
    }
    combined_report = detect_contradictions(
        list(governing_claims) + tagged_proposed,
        params,
        usable_floor_override=usable_floor,
    )

    action_conflicts = [
        c
        for c in combined_report["contradictions"]
        if str(c.get("doc_a")) in proposed_doc_ids or str(c.get("doc_b")) in proposed_doc_ids
    ]
    by_key = {
        (str(a["entity_key"]), str(a["attribute_key"])): a
        for a in combined_report["group_assessments"]
    }

    per_key_scores: list[float] = []
    corroborated_count = 0
    uncorroborated_count = 0
    for key in sorted(proposed_keys):
        if key in gov_keys and key in by_key:
            corroborated_count += 1
            per_key_scores.append(float(by_key[key]["confidence_0_100"]))
        else:
            uncorroborated_count += 1
            per_key_scores.append(_clamp_analog(uncorr_conf, scale_max))

    action_conf = (
        round(sum(per_key_scores) / float(len(per_key_scores)), digits)
        if per_key_scores
        else 0.0
    )
    margin = round(action_conf - usable_floor, digits)
    meets_floor = bool(
        per_key_scores and action_conf >= usable_floor and len(action_conflicts) == 0
    )

    receipt: dict[str, Any] = {
        "receipt_schema_id": "universal.multihop_screen_action_jcs_receipt.v1",
        "canonicalization": "RFC8785-JCS",
        "proposed_claims_count": len(tagged_proposed),
        "governing_claims_count": len(governing_claims),
        "corroborated_group_count": corroborated_count,
        "uncorroborated_group_count": uncorroborated_count,
        "action_conflicts_found": len(action_conflicts),
        "action_conflicts": action_conflicts,
        "screen_action_confidence_0_100": action_conf,
        "usable_confidence_floor_0_100": round(usable_floor, digits),
        "confidence_margin_vs_floor": margin,
        "meets_usable_confidence_floor": meets_floor,
        "calibration_band": (
            "usable_above_floor" if meets_floor else "below_usable_floor_escalate"
        ),
    }
    receipt["receipt_sha256"] = jcs_sha256(receipt, hex_length=hex_len)
    return receipt
