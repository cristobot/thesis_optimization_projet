"""Tests de la méthode de référence gloutonne (P3).

Cibles :
- démo ET small_01 produisent une solution VALIDE selon le validateur ;
- déterminisme : la même instance + la même config donnent la même sortie ;
- aucune solution invalide n'est renvoyée même si le backtracking échoue.
Tant que src.greedy est un stub, tout est sauté.
"""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class GreedyTests(unittest.TestCase):
    def setUp(self):
        self.demo = json.loads((ROOT / "examples" / "demo_instance.json").read_text(encoding="utf-8"))

    def test_demo_valid(self):
        from src.greedy import solve_greedy
        self.skipTest("TODO P3 : solve_greedy en cours d'implémentation")


if __name__ == "__main__":
    unittest.main()
