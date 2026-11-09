#!/usr/bin/env python3
"""Campagne complète sur les instances sélectionnées (P5).

    python scripts/run_campaign.py --config configs/final.json \
        --methods greedy,lns --seeds 0,1,2,3,4 --time-limit 60

Règles :
- 60 s de temps mural par méthode et par instance ;
- graines 0–4 pour toute méthode stochastique, 1 exécution pour une méthode
  déterministe ;
- reprise idempotente (les exécutions déjà complètes ne sont pas refaites) ;
- échecs, timeouts et solutions invalides restent dans results/runs.csv.
À IMPLÉMENTER (P5).
"""
from __future__ import annotations


def main() -> int:
    raise NotImplementedError("P5 — à implémenter (reprise idempotente)")


if __name__ == "__main__":
    raise SystemExit(main())
