#!/usr/bin/env python3
"""Campagnes exploratoires CP-SAT hybride sans écraser campaign-v1."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.experiment import run_campaign  # noqa: E402
from validator import load_json  # noqa: E402

METHOD_CONFIGS = {
    "lns": REPO_ROOT / "configs" / "final.json",
    "lns_cpsat": REPO_ROOT / "configs" / "hybrid.json",
}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Comparaison LNS et LNS+CP-SAT")
    parser.add_argument("--phase", choices=("gono", "screen", "validate"), default="gono")
    parser.add_argument("--methods", type=str, default="lns,lns_cpsat")
    parser.add_argument("--instances", type=str, default=None)
    parser.add_argument("--seeds", type=str, default=None)
    parser.add_argument("--time", type=float, default=None)
    args = parser.parse_args(argv)

    defaults = {
        "gono": ("small_01", "0,1,2", 10.0),
        "screen": ("small_01,medium_01,large_01", "0,1,2,3,4", 20.0),
        "validate": ("small_01,medium_01,large_01", "0,1,2,3,4", 60.0),
    }
    instance_text, seed_text, default_budget = defaults[args.phase]
    instance_names = [
        item.strip() for item in (args.instances or instance_text).split(",") if item.strip()
    ]
    seeds = [int(item.strip()) for item in (args.seeds or seed_text).split(",") if item.strip()]
    budget = args.time if args.time is not None else default_budget
    methods = [item.strip() for item in args.methods.split(",") if item.strip()]
    instance_paths = [REPO_ROOT / "data" / f"{name}.json" for name in instance_names]
    missing = [str(path) for path in instance_paths if not path.exists()]
    if missing:
        raise SystemExit(f"Instances introuvables : {missing}")

    out_dir = REPO_ROOT / "results" / "hybrid" / args.phase
    out_dir.mkdir(parents=True, exist_ok=True)
    results_root = f"results/hybrid/{args.phase}"

    for method in methods:
        config_path = METHOD_CONFIGS.get(method)
        if config_path is None:
            raise SystemExit(f"Méthode inconnue : {method}")
        config = load_json(config_path)
        print(f"=== {args.phase} / {method} / {budget}s ===", flush=True)
        rows = run_campaign(
            config=config,
            methods=[method],
            seeds=seeds,
            time_limit_s=budget,
            runs_csv_path=out_dir / f"{method}_runs.csv",
            manifest_csv_path=out_dir / f"{method}_manifest.csv",
            run_tag=method,
            results_root=results_root,
            instance_paths=instance_paths,
        )
        valid = sum(1 for row in rows if row["valid"] == "True")
        print(f"{method}: {valid}/{len(rows)} valides", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
