"""Tests d'égalité entre src.metrics et validator.compute_metrics (P2).

Vérifications :
1. métriques de la démo fournies par le validateur (résultat exact attendu) ;
2. mêmes valeurs recalculées par src.metrics (égalité stricte) ;
3. permutation de l'ordre des séances : métriques inchangées ;
4. égalité sur une instance synthétique avec encadrant présent en finale.
"""
import json
import random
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

        self.assertEqual(compute_metrics(DEMO, DEMO_SOLUTION["sessions"]), EXPECTED)

    def test_order_of_sessions_does_not_matter(self):
        from src.metrics import compute_metrics

        sessions = list(DEMO_SOLUTION["sessions"])
        rng = random.Random(7)
        shuffled = sessions[:]
        rng.shuffle(shuffled)
        self.assertEqual(compute_metrics(DEMO, shuffled), compute_metrics(DEMO, sessions))

    def test_synthetic_instance_matches_validator(self):
        """Instance minimale : l'encadrant doit compter dans les charges finale."""
        from validator import compute_metrics as oracle
        from src.metrics import compute_metrics as ours

        instance = {
            "instance_id": "synth", "schema_version": "4.0",
            "days": 2, "slots_per_day": 2,
            "predefence_days": [0], "final_defence_days": [1],
            "domains": ["algo"],
            "teachers": [
                {"id": "T1", "domains": ["algo"], "eligible_roles": ["president"],
                 "max_sessions_per_day": 2, "availability": [{"day": 0, "slots": [0, 1]}, {"day": 1, "slots": [0, 1]}]},
                {"id": "T2", "domains": ["algo"], "eligible_roles": ["examiner"],
                 "max_sessions_per_day": 2, "availability": [{"day": 0, "slots": [0, 1]}, {"day": 1, "slots": [0, 1]}]},
                {"id": "T3", "domains": [], "eligible_roles": [],
                 "max_sessions_per_day": 2, "availability": [{"day": 1, "slots": [0]}]},
            ],
            "rooms": [{"id": "R1", "max_sessions_per_day": 2,
                       "availability": [{"day": 1, "slots": [0, 1]}]}],
            "students": [
                {"id": "S1", "domain": "algo", "supervisor_id": "T3",
                 "eligible_final": True, "availability": [{"day": 0, "slots": [0, 1]}, {"day": 1, "slots": [0, 1]}]},
                {"id": "S2", "domain": "algo", "supervisor_id": "T3",
                 "eligible_final": True, "availability": [{"day": 0, "slots": [0, 1]}, {"day": 1, "slots": [1]}]},
            ],
        }
        sessions = [
            {"student_id": "S1", "phase": "predefence", "day": 0, "slot": 0,
             "room_id": None, "president_id": "T1", "examiner_id": "T2"},
            {"student_id": "S2", "phase": "predefence", "day": 0, "slot": 1,
             "room_id": None, "president_id": "T1", "examiner_id": "T2"},
            {"student_id": "S1", "phase": "final", "day": 1, "slot": 0,
             "room_id": "R1", "president_id": "T1", "examiner_id": "T2"},
            {"student_id": "S2", "phase": "final", "day": 1, "slot": 1,
             "room_id": "R1", "president_id": "T1", "examiner_id": "T2"},
        ]
        self.assertEqual(ours(instance, sessions), oracle(instance, sessions))


if __name__ == "__main__":
    unittest.main()
