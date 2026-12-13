import unittest
from pathlib import Path

from src.cpsat import available
from src.metrics import METRIC_NAMES
from src.local_search import OPERATORS, solve_lns_cpsat_with_stats
from src.solve import solve_with_stats
from validator import load_json, validate_solution

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(available(), "ortools non installé")
class HybridCpsatTests(unittest.TestCase):
    def setUp(self):
        self.instance = load_json(ROOT / "examples" / "demo_instance.json")
        self.config = load_json(ROOT / "configs" / "hybrid.json")

    def test_objective_covers_all_five_metrics(self):
        weights = self.config["cpsat"]["objective"]
        self.assertEqual(set(weights), set(METRIC_NAMES))
        self.assertTrue(all(weights[name] > 0 for name in METRIC_NAMES))

    def test_hybrid_solution_is_valid_and_reports_cpsat_stats(self):
        config = load_json(ROOT / "configs" / "hybrid.json")
        config["lns"]["max_iterations"] = 12
        config["lns"]["neighborhoods"] = {
            name: (1.0 if name == "cpsat_repair" else 0.0) for name in OPERATORS
        }
        config["cpsat"]["sub_time_limit_s"] = 0.5
        solution, stats = solve_lns_cpsat_with_stats(
            self.instance, seed=0, time_limit_s=10.0, config=config
        )
        report = validate_solution(self.instance, solution)
        self.assertTrue(report["valid"], report["errors"])
        self.assertEqual(stats["operator_attempts"]["cpsat_repair"], 12)
        self.assertGreater(stats["cpsat_calls"], 0)
        self.assertGreater(stats["cpsat_successes"], 0)

    def test_solve_dispatch_accepts_lns_cpsat(self):
        solution, stats = solve_with_stats(
            self.instance, "lns_cpsat", 0, 2.0, self.config
        )
        self.assertTrue(validate_solution(self.instance, solution)["valid"])
        self.assertIn("cpsat_calls", stats)


if __name__ == "__main__":
    unittest.main()
