#!/usr/bin/env python3
"""Campagne complète sur les instances sélectionnées (P5).

    python scripts/run_campaign.py --config configs/default.json \
        --methods greedy,lns --seeds 0,1,2,3,4 --time-limit 60

Règles :
- 60 s de temps mural par méthode et par instance ;
- graines 0–4 pour toute méthode stochastique, 1 exécution pour une méthode
  déterministe ;
- reprise idempotente (les exécutions déjà complètes ne sont pas refaites) ;
- échecs, timeouts et solutions invalides restent dans results/runs.csv.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.experiment import run_campaign  # noqa: E402
from validator import load_json  # noqa: E402


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Campagne d'expérimentation automatique (P5)")
    parser.add_argument("--config", type=Path, default=REPO_ROOT / "configs" / "default.json",
                        help="Fichier de configuration JSON")
    parser.add_argument("--methods", type=str, default="greedy,lns",
                        help="Méthodes séparées par des virgules (ex: greedy,lns)")
    parser.add_argument("--seeds", type=str, default="0,1,2,3,4",
                        help="Graines séparées par des virgules (ex: 0,1,2,3,4)")
    parser.add_argument("--time-limit", type=float, default=None,
                        help="Budget mural en secondes par run")
    parser.add_argument("--run-tag", type=str, default=None,
                        help="Étiquette isolant les fichiers de cette campagne")
    parser.add_argument("--results-root", type=str, default=None,
                        help="Racine relative des solutions/validations (défaut: results)")
    parser.add_argument("--runs-csv", type=Path, default=None,
                        help="CSV de résultats dédié (défaut: results/runs.csv)")
    parser.add_argument("--manifest-csv", type=Path, default=None,
                        help="Manifeste dédié (défaut: results/run_manifest.csv)")
    args = parser.parse_args(argv)

    config = load_json(args.config)
    methods = [m.strip() for m in args.methods.split(",") if m.strip()]
    seeds = [int(s.strip()) for s in args.seeds.split(",") if s.strip()]

    print(f"=== Lancement de la campagne ===")
    print(f"Méthodes : {methods}")
    print(f"Graines : {seeds}")
    print(f"Configuration : {args.config}")

    results = run_campaign(
        config=config,
        methods=methods,
        seeds=seeds,
        time_limit_s=args.time_limit,
        runs_csv_path=args.runs_csv,
        manifest_csv_path=args.manifest_csv,
        run_tag=args.run_tag,
        results_root=args.results_root,
    )

    valid_count = sum(1 for r in results if r["valid"] == "True")
    print(f"\n=== Fin de campagne ===")
    print(f"Total de runs exécutés dans cette session : {len(results)}")
    print(f"Runs valides : {valid_count} / {len(results)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
