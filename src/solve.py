"""CLI unique de résolution (P1).

Point d'entrée commun à toutes les exécutions pour garantir les mêmes
chronomètres, le même ordre des phases, le même format de sortie.

Exemples :
    python -m src.solve --instance data/small_01.json --method greedy \
        --out results/solutions/greedy/small_01.greedy.seed0.json
    python -m src.solve --instance data/small_01.json --method lns --seed 0 \
        --time-limit 60 --config configs/default.json --out results/solutions/lns/small_01.lns.seed0.json
"""
from __future__ import annotations

import argparse
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

from src.io import load_instance  # noqa: E402
from src.greedy import solve_greedy  # noqa: E402
from src.local_search import (  # noqa: E402
    solve_lns_cpsat_with_stats,
    solve_lns_with_stats,
)
from validator import load_json  # noqa: E402  (parseur strict, réutilisé pour configs)


def solve_with_stats(
    instance: dict, method: str, seed: int, time_limit_s: float, config: dict
) -> tuple[dict, dict]:
    """Dispatch de méthode — retourne (solution, statistiques).

    Les statistiques (dict) sont vides pour le glouton et détaillées pour la
    LNS (itérations, acceptations, temps de construction initiale, etc.).
    """
    if method == "greedy":
        return solve_greedy(instance, config), {}
    if method == "lns":
        return solve_lns_with_stats(instance, seed, time_limit_s, config)
    if method == "lns_cpsat":
        return solve_lns_cpsat_with_stats(instance, seed, time_limit_s, config)
    raise ValueError(f"Méthode inconnue : {method!r} (greedy | lns | lns_cpsat)")


def solve(instance: dict, method: str, seed: int, time_limit_s: float, config: dict) -> dict:
    """Dispatch de méthode — la porte d'entrée des solveurs."""
    return solve_with_stats(instance, method, seed, time_limit_s, config)[0]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Résolveur de plannings de soutenances v4.0")
    parser.add_argument("--instance", type=Path, required=True)
    parser.add_argument("--method", choices=("greedy", "lns", "lns_cpsat"), default="greedy")
    parser.add_argument("--seed", type=int, default=0, help="graine (0–4 pour les stochastiques)")
    parser.add_argument("--time-limit", type=float, default=None,
                        help="budget mural en secondes ; défaut : configs/<method>.time_limit_s")
    parser.add_argument("--config", type=Path, default=REPO_ROOT / "configs" / "default.json")
    parser.add_argument("--out", type=Path, required=True,
                        help="chemin du JSON de solution à écrire")
    args = parser.parse_args(argv)

    config = load_json(args.config)  # même parseur strict que le validateur
    instance = load_instance(args.instance)
    time_limit_s = args.time_limit if args.time_limit is not None else float(config.get("time_limit_s", 60))

    solution = solve(instance, args.method, args.seed, time_limit_s, config)

    from src.export import export_solution
    export_solution(solution, args.out, args.instance)
    print(f"[solve] instance={args.instance.name} method={args.method} seed={args.seed} -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
