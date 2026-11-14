import unittest

from tests_common import tiny_instance, model_of
from src.model import PRE, FIN


class TestModel(unittest.TestCase):
    def setUp(self):
        self.m = model_of(tiny_instance())

    def test_counts(self):
        # 4 etudiants + 3 eligibles (S1, S2, S4)
        self.assertEqual(self.m.n_sessions, 7)
        self.assertEqual(self.m.student_ids, ("S1", "S2", "S3", "S4"))

    def test_phases_of(self):
        self.assertEqual(self.m.phases_of("S1"), (PRE, FIN))
        self.assertEqual(self.m.phases_of("S3"), (PRE,))

    def test_jury_candidates_roles_and_domain(self):
        for p, e in self.m.jury_candidates("S1"):
            self.assertTrue(self.m.teachers[p].can_preside)
            self.assertTrue(self.m.teachers[e].can_examine)
            self.assertIn("A", self.m.teachers[e].domains)
            self.assertNotEqual(p, e)

    def test_eligible_student_excludes_supervisor(self):
        # S1 est eligible : son encadrant T1 ne peut etre ni president ni examinateur
        for pair in self.m.jury_candidates("S1"):
            self.assertNotIn("T1", pair)

    def test_non_eligible_student_may_have_supervisor_in_jury(self):
        # S3 (non eligible) a pour encadrant T4 : T4 peut etre president/examinateur
        self.assertTrue(any("T4" in pair for pair in self.m.jury_candidates("S3")))

    def test_president_only_cannot_examine(self):
        for _, e in self.m.jury_candidates("S1"):
            self.assertNotEqual(e, "T3")        # T3 : president uniquement

    def test_slots_in_period_and_available(self):
        pre = self.m.slots_for("S1", PRE)
        self.assertTrue(all(d in self.m.pre_days for d, _ in pre))
        fin = self.m.slots_for("S1", FIN)
        self.assertTrue(all(d in self.m.final_days for d, _ in fin))
        self.assertEqual(self.m.slots_for("S3", FIN), ())    # non eligible

    def test_student_unavailability_removes_slot(self):
        inst = tiny_instance()
        inst["students"][0]["availability"] = [{"day": 0, "slots": [1, 2]}] + \
            [{"day": d, "slots": [0, 1, 2, 3]} for d in (1, 2, 3)]
        m = model_of(inst)
        self.assertNotIn((0, 0), m.slots_for("S1", PRE))
        self.assertIn((0, 1), m.slots_for("S1", PRE))

    def test_immutable(self):
        with self.assertRaises(TypeError):
            self.m.teachers["X"] = None
        with self.assertRaises(Exception):
            self.m.days = 99


if __name__ == "__main__":
    unittest.main()
