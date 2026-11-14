"""Tests de l'objectif multiobjectif durci (P4).

Cibles :
- poids validés / complétés / normalisés ;
- normalisation de référence et epsilon ;
- départage lexicographique à score égal ;
- gestion des poids nuls, des métriques non finies ou négatives.
"""
from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.objective import (  # noqa: E402
    DEFAULT_WEIGHTS,
    METRIC_ORDER,
    is_better,
    lex_vector,
    normalized_values,
    score,
    score_delta,
    weights_of,
)


def metrics(**overrides) -> dict:
    base = {name: 0 for name in METRIC_ORDER}
    base.update(overrides)
    return base


def config(weights=None, floor=1, order=None) -> dict:
    objective = {"normalization_floor": floor}
    if weights is not None:
        objective["weights"] = weights
    if order is not None:
        objective["tie_break_order"] = order
    return {"objective": objective}


class ObjectiveTests(unittest.TestCase):
    # --- Poids -------------------------------------------------------------

    def test_default_weights_are_complete_and_normalized(self):
        weights = weights_of({})
        self.assertEqual(set(weights), set(METRIC_ORDER))
        self.assertAlmostEqual(sum(weights.values()), 1.0)
        for name in METRIC_ORDER:
            self.assertAlmostEqual(weights[name], DEFAULT_WEIGHTS[name])

    def test_partial_weights_are_completed_and_normalized(self):
        weights = weights_of(config({"teacher_presence_days": 2, "teacher_idle_slots": 2}))
        self.assertAlmostEqual(weights["teacher_presence_days"], 0.5)
        self.assertAlmostEqual(weights["teacher_idle_slots"], 0.5)
        self.assertEqual(weights["teacher_load_range"], 0.0)

    def test_negative_weight_is_rejected(self):
        with self.assertRaises(ValueError):
            weights_of(config({"teacher_presence_days": -1}))

    def test_all_zero_weights_are_rejected(self):
        with self.assertRaises(ValueError):
            weights_of(config({name: 0 for name in METRIC_ORDER}))

    def test_unknown_weight_is_rejected(self):
        with self.assertRaises(ValueError):
            weights_of(config({"unknown_metric": 1}))

    # --- Score -------------------------------------------------------------

    def test_score_with_reference_equal_to_metrics_is_one(self):
        values = metrics(teacher_presence_days=7, teacher_idle_slots=3,
                         teacher_load_range=2, supervisor_group_breaks=1,
                         distinct_jury_pairs=4)
        self.assertAlmostEqual(score(values, {}, reference=values), 1.0)

    def test_score_without_reference_is_weighted_sum(self):
        cfg = config({"teacher_presence_days": 1})
        self.assertAlmostEqual(score(metrics(teacher_presence_days=7), cfg), 7.0)

    def test_normalization_floor_protects_zero_reference(self):
        values = metrics(teacher_presence_days=5)
        reference = metrics(teacher_presence_days=0)
        normalized = normalized_values(values, reference, config(floor=1))
        self.assertAlmostEqual(normalized["teacher_presence_days"], 5.0)

    def test_improvement_lowers_score(self):
        reference = metrics(**{name: 10 for name in METRIC_ORDER})
        better = metrics(teacher_presence_days=5, teacher_idle_slots=5,
                         teacher_load_range=5, supervisor_group_breaks=5,
                         distinct_jury_pairs=5)
        worse = metrics(teacher_presence_days=6, teacher_idle_slots=5,
                        teacher_load_range=5, supervisor_group_breaks=5,
                        distinct_jury_pairs=5)
        self.assertLess(score(better, {}, reference=reference),
                        score(worse, {}, reference=reference))

    def test_zero_weight_ignores_the_metric(self):
        cfg = config({"teacher_presence_days": 1})
        a = metrics(teacher_presence_days=5, teacher_idle_slots=100)
        b = metrics(teacher_presence_days=5, teacher_idle_slots=0)
        self.assertAlmostEqual(score(a, cfg), score(b, cfg))

    def test_non_finite_metric_is_rejected(self):
        with self.assertRaises(ValueError):
            score(metrics(teacher_presence_days=math.nan), {})

    def test_negative_metric_is_rejected(self):
        with self.assertRaises(ValueError):
            score(metrics(teacher_presence_days=-1), {})

    def test_score_delta_sign(self):
        reference = metrics(**{name: 10 for name in METRIC_ORDER})
        better = metrics(teacher_idle_slots=5)
        worse = metrics(teacher_idle_slots=6)
        self.assertLess(score_delta(better, worse, {}, reference=reference), 0)

    # --- Départage lexicographique ----------------------------------------

    def test_lex_tie_break_follows_configured_order(self):
        cfg = config({"teacher_presence_days": 1})
        a = metrics(teacher_presence_days=5, teacher_idle_slots=10)
        b = metrics(teacher_presence_days=5, teacher_idle_slots=9)
        self.assertAlmostEqual(score(a, cfg), score(b, cfg))
        self.assertTrue(is_better(b, a, cfg))
        self.assertFalse(is_better(a, b, cfg))

    def test_lex_vector_is_complete_with_partial_order(self):
        cfg = config(order=["teacher_idle_slots"])
        values = metrics(teacher_presence_days=1, teacher_idle_slots=2)
        vector = lex_vector(values, cfg)
        self.assertEqual(len(vector), len(METRIC_ORDER))
        self.assertEqual(vector[0], 2)  # ordre demandé d'abord
        self.assertEqual(set(vector), set(values[name] for name in METRIC_ORDER))

    def test_is_better_uses_same_reference_as_score(self):
        """Régression : l'ancien is_better comparait un score non normalisé.

        Avec la référence, B doit gagner ; sans elle, A gagnerait. Le test
        vérifie que le chemin normalisé est bien celui utilisé quand une
        référence est fournie.
        """
        cfg = config({"teacher_presence_days": 0.9, "teacher_idle_slots": 0.1})
        reference = metrics(teacher_presence_days=100, teacher_idle_slots=1)
        a = metrics(teacher_presence_days=10, teacher_idle_slots=10)
        b = metrics(teacher_presence_days=50, teacher_idle_slots=1)

        self.assertTrue(is_better(b, a, cfg, reference=reference))
        self.assertFalse(is_better(a, b, cfg, reference=reference))

        # Sans normalisation, le classement s'inverse : c'est précisément le
        # piège que la version durcie supprime lorsqu'une référence est donnée.
        self.assertTrue(is_better(a, b, cfg))

    def test_epsilon_avoids_float_noise(self):
        cfg = config({"teacher_presence_days": 1})
        a = metrics(teacher_presence_days=5.0, teacher_idle_slots=9)
        b = metrics(teacher_presence_days=5.0 + 1e-13, teacher_idle_slots=10)
        # Scores quasi égaux : le départage lexicographique tranche sur presence.
        self.assertTrue(is_better(a, b, cfg, epsilon=1e-12))


if __name__ == "__main__":
    unittest.main()
