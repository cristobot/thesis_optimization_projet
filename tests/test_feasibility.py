import copy
import random
import unittest

from tests_common import tiny_instance, model_of, sess, validator, full
from src import feasibility as F
from src.model import PRE, FIN, build_model
import synth


def codes(state, s):
    return {c for c, _ in F.session_violations(state, s)}


class Base(unittest.TestCase):
    def setUp(self):
        self.inst = tiny_instance()
        self.m = model_of(self.inst)
        self.st = F.State(self.m)


class TestConstraints(Base):
    """Un test par cas limite cite dans le sujet."""

    def test_baseline_is_placeable(self):
        self.assertTrue(F.can_place(self.st, sess("S1", PRE, 0, 0, "T3", "T2")))

    def test_role_incompatible(self):
        self.assertEqual(codes(self.st, sess("S1", PRE, 0, 0, "T2", "T3")),
                         {"role_president", "role_examiner"})

    def test_domain_incorrect(self):
        # S3 est en domaine B ; T2 n'examine que A
        self.assertEqual(codes(self.st, sess("S3", PRE, 0, 0, "T1", "T2")), {"domain"})

    def test_overlap_teacher(self):
        F.place(self.st, sess("S1", PRE, 0, 0, "T3", "T2"))
        self.assertEqual(codes(self.st, sess("S2", PRE, 0, 0, "T3", "T1")), {"overlap_teacher"})

    def test_consecutive_sessions_allowed(self):
        F.place(self.st, sess("S1", PRE, 0, 0, "T3", "T2"))
        self.assertTrue(F.can_place(self.st, sess("S2", PRE, 0, 1, "T3", "T1")))

    def test_overlap_room(self):
        F.place(self.st, sess("S1", FIN, 2, 0, "T3", "T2", "R1"))
        # meme salle, meme jour, meme creneau (les conflits d'enseignants s'y ajoutent ici)
        self.assertIn("overlap_room", codes(self.st, sess("S2", FIN, 2, 0, "T4", "T1", "R1")))
        # autre salle : plus de conflit de salle
        self.assertNotIn("overlap_room", codes(self.st, sess("S2", FIN, 2, 0, "T4", "T1", "R2")))

    def test_student_unavailable(self):
        self.inst["students"][0]["availability"] = [{"day": 0, "slots": [1, 2, 3]}]
        st = F.State(model_of(self.inst))
        self.assertEqual(codes(st, sess("S1", PRE, 0, 0, "T3", "T2")), {"unavailable_student"})

    def test_teacher_unavailable(self):
        self.inst["teachers"][2]["availability"] = [{"day": 1, "slots": [0]}]   # T3
        st = F.State(model_of(self.inst))
        self.assertEqual(codes(st, sess("S1", PRE, 0, 0, "T3", "T2")), {"unavailable_teacher"})

    def test_supervisor_availability_required_in_final(self):
        self.inst["teachers"][0]["availability"] = [{"day": 3, "slots": [0]}]   # T1 = encadrant de S1
        st = F.State(model_of(self.inst))
        self.assertEqual(codes(st, sess("S1", FIN, 2, 0, "T3", "T2", "R1")), {"unavailable_teacher"})
        # en pre-soutenance, l'encadrant n'intervient pas : aucune exigence sur T1
        self.assertTrue(F.can_place(st, sess("S1", PRE, 0, 0, "T3", "T2")))

    def test_room_unavailable(self):
        self.inst["rooms"][0]["availability"] = [{"day": 3, "slots": [0]}]
        st = F.State(model_of(self.inst))
        self.assertEqual(codes(st, sess("S1", FIN, 2, 0, "T3", "T2", "R1")), {"unavailable_room"})

    def test_teacher_daily_cap(self):
        # T5 a un plafond de 1 seance par jour
        F.place(self.st, sess("S1", PRE, 0, 0, "T5", "T2"))
        self.assertEqual(codes(self.st, sess("S2", PRE, 0, 1, "T5", "T1")), {"cap_teacher"})
        self.assertTrue(F.can_place(self.st, sess("S2", PRE, 1, 1, "T5", "T1")))   # autre jour

    def test_room_daily_cap(self):
        F.place(self.st, sess("S1", FIN, 2, 0, "T3", "T2", "R1"))
        F.place(self.st, sess("S2", FIN, 2, 1, "T3", "T5", "R1"))
        self.assertEqual(codes(self.st, sess("S4", FIN, 2, 2, "T1", "T2", "R1")), {"cap_room"})
        self.assertTrue(F.can_place(self.st, sess("S4", FIN, 2, 2, "T1", "T2", "R2")))

    def test_day_outside_period(self):
        self.assertEqual(codes(self.st, sess("S1", PRE, 2, 0, "T3", "T2")), {"day_outside_period"})
        self.assertEqual(codes(self.st, sess("S1", FIN, 0, 0, "T3", "T2", "R1")), {"day_outside_period"})

    def test_room_on_predefence_forbidden(self):
        self.assertEqual(codes(self.st, sess("S1", PRE, 0, 0, "T3", "T2", "R1")), {"room_on_predefence"})

    def test_final_requires_room(self):
        self.assertEqual(codes(self.st, sess("S1", FIN, 2, 0, "T3", "T2", None)), {"room_missing"})

    def test_continuity_break(self):
        F.place(self.st, sess("S1", PRE, 0, 0, "T3", "T2"))
        self.assertEqual(codes(self.st, sess("S1", FIN, 2, 0, "T5", "T2", "R1")), {"continuity"})
        # roles inverses = autre couple => rupture aussi
        self.assertEqual(codes(self.st, sess("S1", FIN, 2, 0, "T2", "T3", "R1")) & {"continuity"}, {"continuity"})
        self.assertTrue(F.can_place(self.st, sess("S1", FIN, 2, 0, "T3", "T2", "R1")))

    def test_continuity_checked_in_both_directions(self):
        F.place(self.st, sess("S1", FIN, 2, 0, "T3", "T2", "R1"))
        self.assertIn("continuity", codes(self.st, sess("S1", PRE, 0, 0, "T5", "T2")))

    def test_final_not_eligible(self):
        self.assertEqual(codes(self.st, sess("S3", FIN, 2, 0, "T1", "T4", "R1")) & {"not_eligible_final"},
                         {"not_eligible_final"})

    def test_supervisor_cannot_be_in_final_jury(self):
        self.assertEqual(codes(self.st, sess("S1", FIN, 2, 0, "T1", "T2", "R1")), {"jury_not_distinct"})

    def test_supervisor_may_be_in_predefence_jury_if_not_eligible(self):
        # S3 (non eligible, encadrant T4) : T4 president autorise en pre-soutenance
        self.assertTrue(F.can_place(self.st, sess("S3", PRE, 0, 0, "T4", "T1")))

    def test_same_president_and_examiner_forbidden(self):
        self.assertIn("jury_not_distinct", codes(self.st, sess("S1", PRE, 0, 0, "T1", "T1")))

    def test_duplicate_session(self):
        F.place(self.st, sess("S1", PRE, 0, 0, "T3", "T2"))
        self.assertEqual(codes(self.st, sess("S1", PRE, 0, 1, "T3", "T2")), {"duplicate_session"})

    def test_structure_errors(self):
        self.assertEqual(codes(self.st, {"student_id": "S1"}), {"structure"})
        self.assertEqual(codes(self.st, sess("ZZ", PRE, 0, 0, "T3", "T2")), {"unknown_id"})
        self.assertEqual(codes(self.st, sess("S1", PRE, 0, 9, "T3", "T2")), {"range"})
        self.assertEqual(codes(self.st, sess("S1", PRE, 0, 0.0, "T3", "T2")), {"range"})   # 0.0 n'est pas un entier JSON
        self.assertEqual(codes(self.st, sess("S1", "oral", 0, 0, "T3", "T2")), {"phase"})


class TestState(Base):
    def snapshot(self, st):
        return (dict(st.sessions), dict(st.teacher_occ), dict(st.room_occ),
                dict(st.teacher_day), dict(st.room_day), st.metrics())

    def test_place_unplace_restores_state(self):
        F.place(self.st, sess("S1", PRE, 0, 0, "T3", "T2"))
        before = self.snapshot(self.st)
        s = sess("S1", FIN, 2, 1, "T3", "T2", "R1")
        F.place(self.st, s)
        self.assertNotEqual(self.snapshot(self.st), before)
        F.unplace(self.st, s)
        self.assertEqual(self.snapshot(self.st), before)

    def test_unplace_by_key(self):
        F.place(self.st, sess("S1", PRE, 0, 0, "T3", "T2"))
        removed = F.unplace(self.st, ("S1", PRE))
        self.assertEqual(removed["student_id"], "S1")
        self.assertEqual(self.snapshot(self.st), self.snapshot(F.State(self.m)))
        with self.assertRaises(KeyError):
            F.unplace(self.st, ("S1", PRE))

    def test_place_rejects_infeasible_session(self):
        with self.assertRaises(ValueError):
            F.place(self.st, sess("S1", PRE, 0, 0, "T2", "T3"))

    def test_copy_is_independent(self):
        F.place(self.st, sess("S1", PRE, 0, 0, "T3", "T2"))
        other = self.st.copy()
        F.place(other, sess("S2", PRE, 0, 1, "T3", "T1"))
        F.unplace(other, ("S1", PRE))
        self.assertEqual(list(self.st.sessions), [("S1", PRE)])
        self.assertEqual(self.st.metrics()["teacher_session_counts"]["T3"], 1)

    def test_stored_session_not_aliased(self):
        s = sess("S1", PRE, 0, 0, "T3", "T2")
        F.place(self.st, s)
        s["day"] = 1
        self.assertEqual(self.st.sessions[("S1", PRE)]["day"], 0)

    def test_iter_placements_yields_only_feasible(self):
        F.place(self.st, sess("S1", PRE, 0, 0, "T3", "T2"))
        found = list(F.iter_placements(self.st, "S2", PRE, "T3", "T1"))
        self.assertTrue(found)
        self.assertNotIn((0, 0), {(s["day"], s["slot"]) for s in found})
        self.assertTrue(all(F.can_place(self.st, s) for s in found))


class TestCheckSolution(Base):
    def full_solution(self):
        return {"schema_version": "4.0", "instance_id": "tiny", "sessions": [
            sess("S1", PRE, 0, 0, "T3", "T2"), sess("S1", FIN, 2, 0, "T3", "T2", "R1"),
            sess("S2", PRE, 0, 1, "T3", "T1"), sess("S2", FIN, 2, 1, "T3", "T1", "R1"),
            sess("S3", PRE, 0, 2, "T4", "T1"),
            sess("S4", PRE, 1, 0, "T1", "T2"), sess("S4", FIN, 3, 0, "T1", "T2", "R2"),
        ]}

    def test_complete_solution_is_valid_for_both(self):
        sol = self.full_solution()
        self.assertEqual(F.check_solution(self.m, sol), [])
        self.assertTrue(validator.validate_solution(self.inst, sol)["valid"])

    def test_missing_session_is_coverage_error(self):
        sol = self.full_solution()
        sol["sessions"].pop()
        self.assertIn("coverage", {c for c, _ in F.check_solution(self.m, sol)})

    def test_extra_final_is_coverage_error(self):
        sol = self.full_solution()
        sol["sessions"].append(sess("S3", FIN, 3, 3, "T1", "T4", "R2"))
        got = {c for c, _ in F.check_solution(self.m, sol)}
        self.assertTrue({"coverage", "not_eligible_final"} <= got)

    def test_wrong_instance_id_and_version(self):
        sol = self.full_solution()
        sol["instance_id"], sol["schema_version"] = "autre", "3.0"
        self.assertEqual({c for c, _ in F.check_solution(self.m, sol)}, {"instance_id", "schema_version"})

    def test_empty_solution_covers_everything(self):
        sol = {"schema_version": "4.0", "instance_id": "tiny", "sessions": []}
        self.assertEqual(len(F.check_solution(self.m, sol)), 7)


class TestFuzzAgainstValidator(unittest.TestCase):
    """Le verdict (valide / invalide) doit etre celui du validateur fourni."""

    def mutate(self, sol, inst, rng):
        sol = copy.deepcopy(sol)
        sessions = sol["sessions"]
        kind = rng.choice(["day", "slot", "room", "president", "examiner", "phase",
                           "delete", "duplicate", "student"])
        i = rng.randrange(len(sessions))
        s = sessions[i]
        teachers = [t["id"] for t in inst["teachers"]]
        rooms = [r["id"] for r in inst["rooms"]]
        if kind == "day":
            s["day"] = rng.randint(-1, inst["days"])
        elif kind == "slot":
            s["slot"] = rng.randint(-1, inst["slots_per_day"])
        elif kind == "room":
            s["room_id"] = rng.choice(rooms + [None])
        elif kind == "president":
            s["president_id"] = rng.choice(teachers)
        elif kind == "examiner":
            s["examiner_id"] = rng.choice(teachers)
        elif kind == "phase":
            s["phase"] = PRE if s["phase"] == FIN else FIN
        elif kind == "delete":
            sessions.pop(i)
        elif kind == "duplicate":
            sessions.append(copy.deepcopy(s))
        else:
            s["student_id"] = rng.choice(inst["students"])["id"]
        return sol

    def test_verdict_matches_validator(self):
        rng = random.Random(7)
        n_valid = n_invalid = 0
        for seed in range(12):
            inst = synth.make_instance(seed, n_students=10 + seed)
            model = build_model(inst)
            sol = synth.random_valid_solution(model, rng)
            self.assertIsNotNone(sol, f"aucune solution aleatoire pour la graine {seed}")
            self.assertTrue(validator.validate_solution(inst, sol)["valid"])
            self.assertEqual(F.check_solution(model, sol), [])
            for _ in range(40):
                bad = self.mutate(sol, inst, rng)
                ref = validator.validate_solution(inst, bad)["valid"]
                mine = F.check_solution(model, bad) == []
                self.assertEqual(mine, ref, (seed, bad))
                n_valid += ref
                n_invalid += not ref
        self.assertGreater(n_invalid, 100)       # le fuzz exerce bien des cas invalides


if __name__ == "__main__":
    unittest.main()
