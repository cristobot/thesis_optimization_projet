#!/usr/bin/env python3
"""Revalider tous les JSON de results/solutions/ (P5 + P2).

    python scripts/validate_all.py

Pour chaque solution :
1. exécuter validator.validate_solution(instance, solution) — oracle ;
2. comparer aux 5 métriques de src.metrics (doivent être IDENTIQUES) ;
3. rapporter toute divergence dans results/validations/divergences.csv.
À IMPLÉMENTER (P5, contrôle final par P2).
"""
from __future__ import annotations


def main() -> int:
    raise NotImplementedError("P5 — à implémenter")


if __name__ == "__main__":
    raise SystemExit(main())
