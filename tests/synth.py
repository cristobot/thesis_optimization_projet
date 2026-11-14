"""Aides de test : instances synthetiques valides et solutions aleatoires valides."""
from __future__ import annotations

import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import validator  # noqa: E402  (validateur fourni, a la racine du depot)
from src import feasibility as F  # noqa: E402
from src.model import PRE, FIN, build_model  # noqa: E402


def blocks(days, slots, rng=None, hole=0.0):
    rows = []
    for d in range(days):
        sl = [s for s in range(slots) if not (rng and rng.random() < hole)]
        if sl:
            rows.append({"day": d, "slots": sl})
    return rows


def make_instance(seed=0, n_students=12, n_teachers=8, n_rooms=2, n_domains=3,
                  pre_days=(0, 1, 2), final_days=(3, 4, 5), slots=6, hole=0.1,
                  p_final=0.6):
    rng = random.Random(seed)
    days = max(final_days) + 1
    domains = [f"D{i}" for i in range(n_domains)]
    teachers = []
    for i in range(n_teachers):
        if i < 3:
            roles, doms = ["president", "examiner"], list(domains)
        else:
            roles = rng.choice([["president"], ["examiner"], ["president", "examiner"]])
            doms = rng.sample(domains, rng.randint(1, n_domains))
        teachers.append({"id": f"T{i:02d}", "domains": doms, "eligible_roles": roles,
                         "max_sessions_per_day": rng.randint(5, 8),
                         "availability": blocks(days, slots, rng, hole * 1.5)})
    rooms = [{"id": f"R{i}", "max_sessions_per_day": rng.randint(4, 8),
              "availability": blocks(days, slots, rng, hole)} for i in range(n_rooms)]
    students = [{"id": f"E{i:03d}", "domain": rng.choice(domains),
                 "supervisor_id": rng.choice(teachers)["id"],
                 "eligible_final": rng.random() < p_final,
                 "availability": blocks(days, slots, rng, hole)}
                for i in range(n_students)]
    inst = {"schema_version": "4.0", "instance_id": f"synth_{seed}", "size": "small",
            "seed": seed, "days": days, "slots_per_day": slots,
            "predefence_days": list(pre_days), "final_defence_days": list(final_days),
            "domains": domains, "teachers": teachers, "rooms": rooms, "students": students}
    assert validator.validate_instance(inst) == [], validator.validate_instance(inst)
    return inst


def random_valid_solution(model, rng, tries=60):
    """Construction aleatoire passant uniquement par can_place/place.
    Renvoie un dict de solution, ou None si aucune construction n'aboutit."""
    for _ in range(tries):
        state = F.State(model)
        order = list(model.student_ids)
        rng.shuffle(order)
        ok = True
        for sid in order:
            juries = list(model.jury_candidates(sid))
            rng.shuffle(juries)
            done = False
            for p, e in juries[:40]:
                pre = list(F.iter_placements(state, sid, PRE, p, e))
                if not pre:
                    continue
                s_pre = rng.choice(pre)
                F.place(state, s_pre)
                if model.students[sid].eligible_final:
                    fin = list(F.iter_placements(state, sid, FIN, p, e))
                    if not fin:
                        F.unplace(state, s_pre)
                        continue
                    F.place(state, rng.choice(fin))
                done = True
                break
            if not done:
                ok = False
                break
        if ok:
            return state.to_solution()
    return None
