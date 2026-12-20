"""CLI entrypoint for multihop-contradiction-verifier."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from multihop_verifier.verifier import detect_contradictions


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit multi-document structured claims for cross-document contradictions.")
    parser.add_argument("--grid", default="config/default_verifier_grid.json")
    args = parser.parse_args()

    grid = json.loads(Path(args.grid).read_text(encoding="utf-8"))
    res = detect_contradictions(grid["sample_claims"], grid["parameters"])
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
