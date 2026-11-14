import random
import unittest

from tests_common import tiny_instance, model_of, sess, validator
from src import feasibility as F
from src import metrics as M
from src.model import PRE, FIN, build_model
import synth

NAMES = M.METRIC_NAMES


def same_as_validator(test, inst, sessions):
    mine = M.compute_metrics(inst, sessions)
    ref = validator.compute_metrics(inst, sessions)
    test.assertEqual(mine, ref)
    return mine


class TestHandChecked(unittest.TestCase):
    """Exemples du sujet, verifies a la main et contre le validateur."""

    def test_idle_slots_example(self):
        # T3 president a 0 et a 3 le meme jour : creneaux 1 et 2 d'attente (T2 aussi)
        inst = tiny_instance()
        sessions = [sess("S1", PRE, 0, 0, "T3", "T2"), sess("S2", PRE, 0, 3, "T3", "T2")]
        m = same_as_validator(self, inst, sessions)
        self.assertEqual(m["teacher_idle_slots"], 4)

    def test_single_session_day_has_no_idle(self):
        inst = tiny_instance()
        m = same_as_validator(self, inst, [sess("S1", PRE, 0, 0, "T3", "T2")])
        self.assertEqual(m["teacher_idle_slots"], 0)

    def test_presence_counts_each_teacher_each_day_once(self):
        inst = tiny_instance()
        sessions = [sess("S1", PRE, 0, 0, "T3", "T2"), sess("S2", PRE, 0, 1, "T3", "T2"),
                    sess("S4", PRE, 1, 0, "T3", "T2")]
        m = same_as_validator(self, inst, sessions)
        self.assertEqual(m["teacher_presence_days"], 4)    # T3 et T2 x jours 0 et 1

    def test_final_counts_supervisor_as_present(self):
        inst = tiny_instance()
        m = same_as_validator(self, inst, [sess("S1", FIN, 2, 0, "T3", "T2", "R1")])
        self.assertEqual(m["teacher_session_counts"]["T1"], 1)     # encadrant-rapporteur
        self.assertEqual(m["teacher_presence_days"], 3)

    def test_load_range_includes_unused_teachers(self):
        inst = tiny_instance()
        m = same_as_validator(self, inst, [sess("S1", PRE, 0, 0, "T3", "T2"),
                                           sess("S2", PRE, 0, 1, "T3", "T2")])
        self.assertEqual(m["teacher_load_range"], 2)               # max 2, min 0 (T1, T4, T5)

    def test_group_breaks_online_example(self):
        # creneaux 1, 1, 2, 4 d'un meme encadrant -> groupes {1,2} et {4} -> 1 rupture
        inst = tiny_instance()
        inst["slots_per_day"] = 5
        for s in inst["students"]:
            s["supervisor_id"] = "T1"
        sessions = [sess("S1", PRE, 0, 1, "T3", "T2"), sess("S2", PRE, 0, 1, "T4", "T5"),
                    sess("S3", PRE, 0, 2, "T3", "T2"), sess("S4", PRE, 0, 4, "T3", "T2")]
        m = same_as_validator(self, inst, sessions)
        self.assertEqual(m["supervisor_group_breaks"], 1)

    def test_group_breaks_final_contiguity(self):
        inst = tiny_instance()
        for s in inst["students"]:
            s["supervisor_id"] = "T1"
        base = [("S1", 0), ("S2", 1)]
        contiguous = [sess(i, FIN, 2, k, "T3", "T2", "R1") for i, k in base]
        gap = [sess("S1", FIN, 2, 0, "T3", "T2", "R1"), sess("S2", FIN, 2, 2, "T3", "T2", "R1")]
        other_room = [sess("S1", FIN, 2, 0, "T3", "T2", "R1"), sess("S2", FIN, 2, 1, "T3", "T2", "R2")]
        self.assertEqual(same_as_validator(self, inst, contiguous)["supervisor_group_breaks"], 0)
        self.assertEqual(same_as_validator(self, inst, gap)["supervisor_group_breaks"], 1)
        self.assertEqual(same_as_validator(self, inst, other_room)["supervisor_group_breaks"], 1)

    def test_distinct_pairs_ordered_and_predefence_only(self):
        inst = tiny_instance()
        sessions = [sess("S1", PRE, 0, 0, "T1", "T2"), sess("S2", PRE, 0, 1, "T1", "T2"),
                    sess("S4", PRE, 1, 0, "T5", "T1"), sess("S3", PRE, 1, 1, "T1", "T5"),
                    sess("S1", FIN, 2, 0, "T4", "T2", "R1")]      # la finale ne compte pas
        m = same_as_validator(self, inst, sessions)
        self.assertEqual(m["distinct_jury_pairs"], 3)              # (T1,T2) (T5,T1) (T1,T5)

    def test_vector_order(self):
        inst = tiny_instance()
        m = M.compute_metrics(inst, [sess("S1", PRE, 0, 0, "T3", "T2")])
        self.assertEqual(M.metrics_vector(m), tuple(m[k] for k in NAMES))


class TestAgainstValidatorOnRandomSolutions(unittest.TestCase):
    def test_full_equality_on_valid_solutions(self):
        rng = random.Random(11)
        sizes = [(8, 6), (12, 8), (20, 10), (40, 14)]
        for seed in range(16):
            n_students, n_teachers = sizes[seed % len(sizes)]
            inst = synth.make_instance(seed, n_students=n_students, n_teachers=n_teachers,
                                       n_rooms=2 + seed % 2, slots=6 + seed % 3)
            model = build_model(inst)
            sol = synth.random_valid_solution(model, rng)
            self.assertIsNotNone(sol)
            ref = validator.validate_solution(inst, sol)
            self.assertTrue(ref["valid"])
            self.assertEqual(M.compute_metrics(inst, sol["sessions"]), ref["metrics"])
            # la version incrementale (etat reconstruit) donne la meme chose
            self.assertEqual(F.State.from_solution(model, sol).metrics(), ref["metrics"])


class TestIncrementalTracker(unittest.TestCase):
    def test_tracker_follows_random_add_remove_sequence(self):
        rng = random.Random(3)
        for seed in range(8):
            inst = synth.make_instance(seed, n_students=18, n_teachers=9)
            model = build_model(inst)
            sol = synth.random_valid_solution(model, rng)
            self.assertIsNotNone(sol)
            sessions = list(sol["sessions"])
            rng.shuffle(sessions)
            tr = M.MetricsTracker(model.teacher_ids, model.supervisor_of)
            current = []
            for s in sessions:                      # ajouts
                tr.add(s)
                current.append(s)
                self.assertEqual(tr.metrics(), M.compute_metrics(inst, current))
            for _ in range(len(sessions)):          # retraits puis rajouts melanges
                s = current.pop(rng.randrange(len(current)))
                tr.remove(s)
                self.assertEqual(tr.metrics(), M.compute_metrics(inst, current))
                if rng.random() < 0.4:
                    tr.add(s)
                    current.append(s)
                    self.assertEqual(tr.metrics(), M.compute_metrics(inst, current))

    def test_empty_tracker_matches_empty_computation(self):
        inst = tiny_instance()
        model = model_of(inst)
        tr = M.MetricsTracker(model.teacher_ids, model.supervisor_of)
        self.assertEqual(tr.metrics(), M.compute_metrics(inst, []))
        self.assertEqual(tr.vector(), (0, 0, 0, 0, 0))

    def test_tracker_copy_is_independent(self):
        inst = tiny_instance()
        model = model_of(inst)
        a = M.MetricsTracker(model.teacher_ids, model.supervisor_of)
        a.add(sess("S1", PRE, 0, 0, "T3", "T2"))
        b = a.copy()
        b.add(sess("S2", PRE, 0, 3, "T3", "T2"))
        self.assertEqual(a.metrics(), M.compute_metrics(inst, [sess("S1", PRE, 0, 0, "T3", "T2")]))
        self.assertEqual(b.metrics()["teacher_idle_slots"], 4)


if __name__ == "__main__":
    unittest.main()
