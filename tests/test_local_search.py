"""Tests de la LNS / recuit simulé (P4).

Cibles :
1. toute solution RENVOYÉE est valide (le validateur ne trouve aucune erreur) ;
2. la meilleure solution valide est conservée tout au long de la recherche ;
3. le budget de 60 s est respecté (temps mur < budget + marge d'I/O) ;
4. le déterminisme par graine : même graine => même sortie ;
5. aucun état de recherche invalide n'est exporté.
Tant que src.local_search est un stub, tout est sauté.
"""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class LocalSearchTests(unittest.TestCase):
    def setUp(self):
        self.demo = json.loads((ROOT / "examples" / "demo_instance.json").read_text(encoding="utf-8"))
        self.config = json.loads((ROOT / "configs" / "default.json").read_text(encoding="utf-8"))

    def test_returns_valid_solution(self):
        from src.local_search import solve_lns
        self.skipTest("TODO P4 : solve_lns en cours d'implémentation")


if __name__ == "__main__":
    unittest.main()
