"""Tests d'égalité entre src.metrics et validator.compute_metrics (P2).

Vérifications prévues :
1. métriques de la démo fournies par le validateur (résultat exact attendu) :
   teacher_presence_days=6, teacher_idle_slots=6, teacher_load_range=5,
   supervisor_group_breaks=2, distinct_jury_pairs=2,
   teacher_session_counts={ENS-A:5, ENS-B:4, ENS-C:3, ENS-D:0} ;
2. mêmes valeurs recalculées par src.metrics ;
3. égalité sur des solutions générées (glouton/LNS) et des variantes invalides.
Tant que src.metrics est un stub, tout est sauté.
"""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEMO = json.loads((ROOT / "examples" / "demo_instance.json").read_text(encoding="utf-8"))
DEMO_SOLUTION = json.loads((ROOT / "examples" / "demo_solution.json").read_text(encoding="utf-8"))

EXPECTED = {
    "teacher_presence_days": 6,
    "teacher_idle_slots": 6,
    "teacher_load_range": 5,
    "supervisor_group_breaks": 2,
    "distinct_jury_pairs": 2,
    "teacher_session_counts": {"ENS-A": 5, "ENS-B": 4, "ENS-C": 3, "ENS-D": 0},
}


class MetricsEqualityTests(unittest.TestCase):
    def test_validator_reference_on_demo(self):
        from validator import validate_solution
        report = validate_solution(DEMO, DEMO_SOLUTION)
        self.assertTrue(report["valid"])
        self.assertEqual(report["metrics"], EXPECTED)

    def test_internal_metrics_equal_validator(self):
        from src.metrics import compute_metrics
        self.skipTest("TODO P2 : compute_metrics en cours d'implémentation")


if __name__ == "__main__":
    unittest.main()
