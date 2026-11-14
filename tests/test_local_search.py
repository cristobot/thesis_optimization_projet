"""Tests de la LNS / recuit simulé (P4).

Cibles :
1. toute solution RENVOYÉE est valide (le validateur ne trouve aucune erreur) ;
2. la meilleure solution valide est conservée tout au long de la recherche ;
3. le budget mural est respecté et ``max_iterations`` borne les essais ;
4. le déterminisme par graine : même graine => même sortie à itérations fixées ;
5. chaque voisinage s'exécute sans jamais produire d'état invalide ;
6. aucun état de recherche invalide n'est exporté.
"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.io import load_instance  # noqa: E402
from src.local_search import (  # noqa: E402
    OPERATORS,
    solve_lns,
    solve_lns_with_stats,
)
from src.metrics import METRIC_NAMES, compute_metrics  # noqa: E402
from src.objective import score  # noqa: E402
from validator import validate_solution  # noqa: E402


def load_demo():
    instance = json.loads((ROOT / "examples" / "demo_instance.json").read_text(encoding="utf-8"))
    solution = json.loads((ROOT / "examples" / "demo_solution.json").read_text(encoding="utf-8"))
    return instance, solution


def load_config(max_iterations: int | None = 30) -> dict:
    config = json.loads((ROOT / "configs" / "default.json").read_text(encoding="utf-8"))
    config.setdefault("lns", {})
    if max_iterations is None:
        config["lns"].pop("max_iterations", None)
    else:
        config["lns"]["max_iterations"] = max_iterations
    return config


class LocalSearchTests(unittest.TestCase):
    def setUp(self):
        self.instance, self.demo_solution = load_demo()
        self.config = load_config(30)

    def test_returns_valid_solution_on_demo(self):
        solution = solve_lns(
            self.instance,
            seed=0,
            time_limit_s=10.0,
            config=self.config,
            initial_solution=self.demo_solution,
        )
        report = validate_solution(self.instance, solution)
        self.assertTrue(report["valid"], report["errors"])
        self.assertEqual(solution["instance_id"], self.instance["instance_id"])

    def test_best_solution_is_not_worse_than_initial(self):
        initial_metrics = compute_metrics(self.instance, self.demo_solution["sessions"])
        solution, stats = solve_lns_with_stats(
            self.instance,
            seed=0,
            time_limit_s=10.0,
            config=self.config,
            initial_solution=self.demo_solution,
        )
        final_metrics = compute_metrics(self.instance, solution["sessions"])
        initial_score = score(initial_metrics, self.config, reference=initial_metrics)
        final_score = score(final_metrics, self.config, reference=initial_metrics)
        self.assertLessEqual(final_score, initial_score + 1e-9)
        self.assertIn(stats["stop_reason"], {"iterations", "timeout"})
        for name in METRIC_NAMES:
            self.assertEqual(stats["best_metrics_internal"][name],
                             stats["best_metrics_oracle"][name])

    def test_deterministic_for_fixed_iteration_budget(self):
        first = solve_lns(self.instance, 7, 10.0, self.config, self.demo_solution)
        second = solve_lns(self.instance, 7, 10.0, self.config, self.demo_solution)
        self.assertEqual(first["sessions"], second["sessions"])
        self.assertEqual(
            compute_metrics(self.instance, first["sessions"]),
            compute_metrics(self.instance, second["sessions"]),
        )

    def test_different_seed_can_change_the_run(self):
        """Test de non-régression : le tirage est bien piloté par la graine."""
        first = solve_lns(self.instance, 0, 10.0, self.config, self.demo_solution)
        second = solve_lns(self.instance, 1, 10.0, self.config, self.demo_solution)
        # On ne garantit pas une différence (petite instance), mais les deux
        # sorties doivent rester valides et déterministes pour leur graine.
        self.assertTrue(validate_solution(self.instance, first)["valid"])
        self.assertTrue(validate_solution(self.instance, second)["valid"])

    def test_time_budget_stops_the_loop(self):
        config = load_config(100_000)
        _solution, stats = solve_lns_with_stats(
            self.instance,
            seed=0,
            time_limit_s=0.3,
            config=config,
            initial_solution=self.demo_solution,
        )
        self.assertLess(stats["elapsed_seconds"], 2.0)
        self.assertIn(stats["stop_reason"], {"timeout", "iterations"})
        self.assertGreater(stats["iterations"], 0)

    def test_zero_iterations_returns_the_initial_solution(self):
        config = load_config(0)
        solution, stats = solve_lns_with_stats(
            self.instance, seed=0, time_limit_s=10.0,
            config=config, initial_solution=self.demo_solution,
        )
        self.assertEqual(stats["iterations"], 0)
        self.assertEqual(stats["stop_reason"], "iterations")
        self.assertEqual(solution["sessions"],
                         solve_lns(self.instance, 0, 10.0, config, self.demo_solution)["sessions"])
        self.assertTrue(validate_solution(self.instance, solution)["valid"])

    def test_initial_solution_can_be_built_by_greedy(self):
        """Sur la démo, le glouton P3 construit une solution ; ce chemin doit marcher."""
        solution = solve_lns(
            self.instance,
            seed=0,
            time_limit_s=10.0,
            config=self.config,
            initial_solution=None,
        )
        self.assertTrue(validate_solution(self.instance, solution)["valid"])

    def test_greedy_initial_unblocks_former_small_failures(self):
        """small_06/small_09 échouaient avec l'ancien glouton ; la LNS doit passer."""
        for name in ("small_06", "small_09"):
            with self.subTest(instance=name):
                instance = load_instance(ROOT / "data" / f"{name}.json")
                solution = solve_lns(
                    instance,
                    seed=0,
                    time_limit_s=10.0,
                    config=self.config,
                    initial_solution=None,
                )
                self.assertTrue(validate_solution(instance, solution)["valid"])

    def test_every_returned_solution_is_valid_across_seeds(self):
        for seed in (0, 1, 2):
            with self.subTest(seed=seed):
                solution = solve_lns(
                    self.instance,
                    seed=seed,
                    time_limit_s=10.0,
                    config=self.config,
                    initial_solution=self.demo_solution,
                )
                self.assertTrue(validate_solution(self.instance, solution)["valid"])

    def test_each_neighborhood_keeps_the_solution_valid(self):
        for operator in OPERATORS:
            with self.subTest(operator=operator):
                config = load_config(20)
                config["lns"]["neighborhoods"] = {
                    name: (1.0 if name == operator else 0.0) for name in OPERATORS
                }
                solution, stats = solve_lns_with_stats(
                    self.instance,
                    seed=3,
                    time_limit_s=10.0,
                    config=config,
                    initial_solution=self.demo_solution,
                )
                report = validate_solution(self.instance, solution)
                self.assertTrue(report["valid"], report["errors"])
                self.assertEqual(stats["operator_attempts"][operator], 20)

    def test_stats_report_all_operators_and_reasons(self):
        _solution, stats = solve_lns_with_stats(
            self.instance, seed=0, time_limit_s=10.0,
            config=self.config, initial_solution=self.demo_solution,
        )
        for operator in OPERATORS:
            self.assertIn(operator, stats["operator_attempts"])
            self.assertIn(operator, stats["operator_successes"])
        self.assertIn("initial_metrics", stats)
        self.assertIn("best_metrics_oracle", stats)
        self.assertGreaterEqual(stats["temperature_final"], 0.0)
        
        
    def test_lns_improves_greedy_on_small_01(self):
        """Diagnostic : sur une vraie instance, la LNS doit battre le glouton."""
        instance = load_instance(ROOT / "data" / "small_01.json")
        config = load_config(None)
        config["lns"]["max_iterations"] = 1500
        _solution, stats = solve_lns_with_stats(
            instance, seed=0, time_limit_s=30.0, config=config
        )
        self.assertLess(stats["best_score"], stats["initial_score"])
        self.assertGreater(stats["improved"], 0)


if __name__ == "__main__":
    unittest.main()
