"""Tests de la méthode de référence gloutonne (P3).

Cibles :
- la démo et small_01 produisent une solution VALIDE selon le validateur ;
- les 10 petites instances sont valides ;
- un smoke test medium/large vérifie le passage à l'échelle ;
- le déterminisme est garanti (même instance + même config => même sortie) ;
- les couples précalculés respectent les règles d'admissibilité ;
- un cas sans aucun couple admissible échoue explicitement, sans sortie invalide.
"""
import copy
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


class GreedyTests(unittest.TestCase):
    def setUp(self):
        self.demo = _load(ROOT / "examples" / "demo_instance.json")
        self.config = _load(ROOT / "configs" / "default.json")

    def _assert_valid_solution(self, instance, config=None):
        from src.greedy import solve_greedy
        from validator import validate_solution

        solution = solve_greedy(instance, config or self.config)
        report = validate_solution(instance, solution)
        self.assertTrue(report["valid"], report["errors"][:5])
        self.assertEqual(solution["instance_id"], instance["instance_id"])
        self.assertEqual(solution["schema_version"], "4.0")
        return solution, report

    def _solve(self, name, config=None):
        from src.greedy import solve_greedy
        from src.io import load_instance
        from validator import validate_solution

        instance = load_instance(ROOT / "data" / f"{name}.json")
        solution = solve_greedy(instance, config or self.config)
        report = validate_solution(instance, solution)
        self.assertTrue(report["valid"], report["errors"])
        return solution, report

    def test_demo_valid(self):
        solution, report = self._assert_valid_solution(self.demo)
        self.assertEqual(len(solution["sessions"]), 5)
        self.assertIsNotNone(report["metrics"])

    def test_small_01_valid(self):
        instance = _load(ROOT / "data" / "small_01.json")
        self._assert_valid_solution(instance)

    def test_all_small_instances_valid(self):
        for path in sorted((ROOT / "data").glob("small_*.json")):
            with self.subTest(instance=path.stem):
                self._assert_valid_solution(_load(path))

    def test_medium_and_large_smoke(self):
        for name in ("medium_01", "large_01"):
            with self.subTest(instance=name):
                self._assert_valid_solution(_load(ROOT / "data" / f"{name}.json"))

    def test_deterministic(self):
        from src.greedy import solve_greedy

        instance = _load(ROOT / "data" / "small_01.json")
        first = solve_greedy(instance, self.config)
        second = solve_greedy(instance, self.config)
        self.assertEqual(first, second)

    def test_phase_first_both_orders_valid(self):
        instance = _load(ROOT / "data" / "small_01.json")
        for phase in ("predefence", "final"):
            with self.subTest(phase_first=phase):
                config = copy.deepcopy(self.config)
                config["greedy"]["schedule_phase_first"] = phase
                self._assert_valid_solution(instance, config)

    def test_repair_floor_survives_low_config(self):
        instance = _load(ROOT / "data" / "small_08.json")
        config = copy.deepcopy(self.config)
        config["greedy"]["max_backtracks_per_student"] = 0
        self._assert_valid_solution(instance, config)

    def test_session_shape_and_order(self):
        solution, _ = self._assert_valid_solution(self.demo)
        self.assertEqual(set(solution), {"schema_version", "instance_id", "sessions"})
        expected = {"student_id", "phase", "day", "slot", "room_id",
                    "president_id", "examiner_id"}
        for session in solution["sessions"]:
            self.assertEqual(set(session), expected)
            self.assertIs(type(session["day"]), int)
            self.assertIs(type(session["slot"]), int)
            if session["phase"] == "predefence":
                self.assertIsNone(session["room_id"])
            else:
                self.assertIsInstance(session["room_id"], str)
        self.assertEqual(
            solution["sessions"],
            sorted(solution["sessions"], key=lambda s: (s["day"], s["slot"], s["student_id"])),
        )

    def test_precomputed_jury_options_are_admissible(self):
        from src.greedy import precompute_jury_options
        from src.model import build_model

        model = build_model(self.demo)
        options = precompute_jury_options(model)
        for sid in model.student_ids:
            pairs = options[sid]
            st = model.students[sid]
            self.assertEqual(len(pairs), len(set(pairs)))
            for pres, exam in pairs:
                self.assertTrue(model.teachers[pres].can_preside)
                self.assertTrue(model.teachers[exam].can_examine)
                self.assertIn(st.domain, model.teachers[exam].domains)
                self.assertNotEqual(pres, exam)
                if st.eligible_final:
                    self.assertNotIn(st.supervisor, (pres, exam))

    def test_no_admissible_pair_raises_without_output(self):
        from src.greedy import solve_greedy

        impossible = copy.deepcopy(self.demo)
        for teacher in impossible["teachers"]:
            teacher["eligible_roles"] = ["president"]
        with self.assertRaises(RuntimeError):
            solve_greedy(impossible, self.config)


if __name__ == "__main__":
    unittest.main()
