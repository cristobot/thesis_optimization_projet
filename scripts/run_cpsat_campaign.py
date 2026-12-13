#!/usr/bin/env python3
"""Campagne complète LNS+CP-SAT, isolée de campaign-v1.

Usage :
    python scripts/run_cpsat_campaign.py

Reprise idempotente : relancer la même commande ignoring les runs déjà consignés.
Sorties : results/cpsat_full/{runs.csv,run_manifest.csv,environment/}
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

for key, value in (
    ("OMP_NUM_THREADS", "1"),
    ("MKL_NUM_THREADS", "1"),
    ("OPENBLAS_NUM_THREADS", "1"),
    ("NUMEXPR_NUM_THREADS", "1"),
    ("PYTHONHASHSEED", "0"),
):
    os.environ.setdefault(key, value)

REPO_ROOT = Path(__file__).resolve().parents[1]
for path in (REPO_ROOT, REPO_ROOT / "scripts"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from src.experiment import run_campaign  # noqa: E402
from validator import load_json  # noqa: E402
from capture_env import capture  # noqa: E402

DEFAULT_CONFIG = REPO_ROOT / "configs" / "cpsat_campaign.json"
OUT_DIR = REPO_ROOT / "results" / "cpsat_full"
RESULTS_ROOT = "results/cpsat_full"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Campagne complète LNS+CP-SAT")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG,
                        help="Configuration JSON (défaut : configs/cpsat_campaign.json)")
    parser.add_argument("--time-limit", type=float, default=None,
                        help="Budget mural par run (défaut : 60 s)")
    parser.add_argument("--seeds", type=str, default="0,1,2,3,4",
                        help="Graines séparées par des virgues")
    parser.add_argument("--instances", type=str, default=None,
                        help="Noms d'instances séparés par des virgules (défaut : toutes)")
    args = parser.parse_args(argv)

    config = load_json(args.config)
    if not config.get("cpsat", {}).get("enabled"):
        raise SystemExit("La configuration doit activer cpsat.enabled")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    env_path = OUT_DIR / "environment" / "cpsat_full.json"
    env_path.parent.mkdir(parents=True, exist_ok=True)
    env = capture()
    env["campaign"] = "cpsat_full"
    env["config"] = str(args.config)
    with open(env_path, "w", encoding="utf-8") as stream:
        json.dump(env, stream, ensure_ascii=False, indent=2)
        stream.write("\n")

    seeds = [int(part.strip()) for part in args.seeds.split(",") if part.strip()]
    instance_paths = None
    if args.instances:
        names = [part.strip() for part in args.instances.split(",") if part.strip()]
        instance_paths = [REPO_ROOT / "data" / f"{name}.json" for name in names]
        missing = [str(path) for path in instance_paths if not path.exists()]
        if missing:
            raise SystemExit(f"Instances introuvables : {missing}")

    print(f"=== Campagne cpsat_full / {args.config.name} ===", flush=True)
    print(f"Environnement : {env_path.relative_to(REPO_ROOT)}", flush=True)
    rows = run_campaign(
        config=config,
        methods=["lns_cpsat"],
        seeds=seeds,
        time_limit_s=args.time_limit,
        runs_csv_path=OUT_DIR / "runs.csv",
        manifest_csv_path=OUT_DIR / "run_manifest.csv",
        run_tag="cpsat_full",
        results_root=RESULTS_ROOT,
        instance_paths=instance_paths,
    )
    valid = sum(1 for row in rows if row["valid"] == "True")
    print(f"Fin de campagne : {valid}/{len(rows)} valides", flush=True)
    print(f"Résultats : {(OUT_DIR / 'runs.csv').relative_to(REPO_ROOT)}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
