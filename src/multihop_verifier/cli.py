"""CLI entrypoint for multihop-contradiction-verifier."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from multihop_verifier.jcs import verify_jcs_receipt
from multihop_verifier.verifier import (
    detect_contradictions,
    resolve_grid_params,
    verify_screen_action_claims,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Audit multi-document structured claims for contradictions with 0-100 analog calibration and RFC 8785 JCS receipts."
    )
    parser.add_argument("--grid", default="config/default_verifier_grid.json")
    parser.add_argument("--claims", help="Optional JSON file containing a list of claims or {claims: [...]}.")
    parser.add_argument(
        "--proposed-claims",
        dest="proposed_claims",
        help="Optional JSON file containing proposed Computer-Use screen action claims to verify against --claims.",
    )
    parser.add_argument("--regime", default="default", help="Grid regime name (default, strict_audit, fast_triage).")
    parser.add_argument("--usable-floor", dest="usable_floor", type=float, help="Override usable confidence floor (0-100).")
    parser.add_argument("--verify-receipt", dest="verify_receipt", help="Verify an existing RFC 8785 JCS receipt JSON file.")
    args = parser.parse_args()

    grid = json.loads(Path(args.grid).read_text(encoding="utf-8"))
    params = resolve_grid_params(grid, regime=args.regime, usable_floor_override=args.usable_floor)
    indent = int(params["json_indent"])
    hex_len = int(params["hash_hex_length"])

    if args.verify_receipt:
        receipt_data = json.loads(Path(args.verify_receipt).read_text(encoding="utf-8"))
        check = verify_jcs_receipt(receipt_data, hex_length=hex_len)
        print(json.dumps(check, indent=indent))
        return 0 if bool(check["valid"]) else 1

    if args.claims:
        raw_claims = json.loads(Path(args.claims).read_text(encoding="utf-8"))
        claims = raw_claims["claims"] if isinstance(raw_claims, dict) else raw_claims
    else:
        claims = grid["sample_claims"]

    if args.proposed_claims:
        raw_prop = json.loads(Path(args.proposed_claims).read_text(encoding="utf-8"))
        prop_list = raw_prop["claims"] if isinstance(raw_prop, dict) else raw_prop
        screen_res = verify_screen_action_claims(prop_list, claims, params)
        print(json.dumps(screen_res, indent=indent))
        return 0

    res = detect_contradictions(claims, params)
    print(json.dumps(res, indent=indent))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
