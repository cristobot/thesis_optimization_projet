#!/usr/bin/env python3
"""Benchmark de calibration des PC candidats (P1).

But : comparer OBJECTIVEMENT plusieurs machines avant de choisir la
machine de campagne. Le score est descriptif — les résultats finaux restent
mesurés sur UNE SEULE machine.

Charge fixe proposée (identique sur toutes les machines) :
1. opérations NumPy de taille et graine fixes ;
2. exécutions du glouton de référence (dès qu'il existe) sur data/medium_01 ;
3. N répétitions + médiane.

Sortie : results/environment/benchmark_<hostname>.csv avec
machine_id, cpu, ram_gb, python, run_id, seconds, date.

À IMPLÉMENTER (P1) dès que src/greedy.py produit une solution ;
sans glouton, se limiter au volet NumPy (déjà mesurable).
"""
from __future__ import annotations


def main() -> int:
    raise NotImplementedError("P1 — à implémenter (médiane de 3 répétitions, charge fixe)")


if __name__ == "__main__":
    raise SystemExit(main())
