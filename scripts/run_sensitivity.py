#!/usr/bin/env python3
"""Lancer les campagnes de sensibilité aux poids sans écraser campaign-v1."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.experiment import run_campaign  # noqa: E402
from validator import load_json  # noqa: E402

DEFAULT_PROFILES = (
    "weights_baseline",
    "weights_f5_high",
    "weights_idle_high",
    "weights_equal",
    "weights_presence_high",
)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Campagnes exploratoires de sensibilité aux poids")
    parser.add_argument("--phase", choices=("screen", "validate"), default="screen")
    parser.add_argument("--profiles", type=str, default=",".join(DEFAULT_PROFILES))
    parser.add_argument("--instances", type=str, default="small_01,medium_01,large_01")
    parser.add_argument("--seeds", type=str, default="0,1,2,3,4")
    parser.add_argument("--time", type=float, default=None)
    args = parser.parse_args(argv)

    budget = args.time if args.time is not None else (20.0 if args.phase == "screen" else 60.0)
    profiles = [p.strip() for p in args.profiles.split(",") if p.strip()]
    instance_names = [n.strip() for n in args.instances.split(",") if n.strip()]
    seeds = [int(s.strip()) for s in args.seeds.split(",") if s.strip()]
    instance_paths = [REPO_ROOT / "data" / f"{name}.json" for name in instance_names]
    missing = [str(path) for path in instance_paths if not path.exists()]
    if missing:
        raise SystemExit(f"Instances introuvables : {missing}")

    out_dir = REPO_ROOT / "results" / "sensitivity" / args.phase
    out_dir.mkdir(parents=True, exist_ok=True)
    results_root = f"results/sensitivity/{args.phase}"

    for profile in profiles:
        config_path = REPO_ROOT / "configs" / "sensitivity" / f"{profile}.json"
        if not config_path.exists():
            raise SystemExit(f"Profil introuvable : {config_path}")
        config = load_json(config_path)
        print(f"=== {args.phase} / {profile} / {budget}s ===", flush=True)
        rows = run_campaign(
            config=config,
            methods=["lns"],
            seeds=seeds,
            time_limit_s=budget,
            runs_csv_path=out_dir / f"{profile}_runs.csv",
            manifest_csv_path=out_dir / f"{profile}_manifest.csv",
            run_tag=profile,
            results_root=results_root,
            instance_paths=instance_paths,
        )
        valid = sum(1 for row in rows if row["valid"] == "True")
        print(f"{profile}: {valid}/{len(rows)} valides", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
