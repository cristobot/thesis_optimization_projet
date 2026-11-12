#!/usr/bin/env python3
"""Exécuter UNE exécution complète (P5).

Équivalent en ligne de commande de src.experiment.run_one :
instance + méthode + graine -> ligne runs.csv + manifeste + solution + rapport
de validation.

    python scripts/run_one.py --instance data/small_01.json --method greedy --seed 0
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.experiment import run_one  # noqa: E402
from validator import load_json  # noqa: E402


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Exécution instrumentée d'une instance (P5)")
    parser.add_argument("--instance", type=Path, required=True, help="Chemin du JSON de l'instance")
    parser.add_argument("--method", choices=("greedy", "lns"), default="greedy", help="Méthode de résolution")
    parser.add_argument("--seed", type=int, default=0, help="Graine aléatoire")
    parser.add_argument("--time-limit", type=float, default=None, help="Budget mural en secondes")
    parser.add_argument("--config", type=Path, default=REPO_ROOT / "configs" / "default.json",
                        help="Fichier de configuration JSON")
    args = parser.parse_args(argv)

    config = load_json(args.config)
    row = run_one(
        instance_path=args.instance,
        method=args.method,
        seed=args.seed,
        config=config,
        time_limit_s=args.time_limit,
    )

    print(
        f"[run_one] instance={row['instance_id']} method={row['method']} "
        f"seed={row['seed']} status={row['stop_status']} valid={row['valid']} "
        f"total={row['total_seconds']}s"
    )
    return 0 if row["valid"] == "True" else 1


if __name__ == "__main__":
    raise SystemExit(main())
