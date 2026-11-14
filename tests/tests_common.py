"""Fixtures communes : petite instance ecrite a la main (4 etudiants, 5 enseignants)."""
import copy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (str(ROOT), str(ROOT / "tests")):
    if p not in sys.path:
        sys.path.insert(0, p)

import validator  # noqa: E402
from src.model import build_model  # noqa: E402

DAYS, SLOTS = 4, 4


def full(days=DAYS, slots=SLOTS):
    return [{"day": d, "slots": list(range(slots))} for d in range(days)]


def tiny_instance():
    """Pre-soutenances jours 0-1, finales jours 2-3, 4 creneaux par jour.

    T1 president+examinateur (A,B) | T2 examinateur (A) | T3 president seul (A)
    T4 president+examinateur (B)   | T5 president+examinateur (A), plafond 1
    S1(A, enc T1, finale) S2(A, enc T2, finale) S3(B, enc T4, pas de finale)
    S4(A, enc T3, finale).  Salles : R1 plafond 2, R2 plafond 5.
    """
    def teacher(i, roles, doms, cap=3):
        return {"id": i, "domains": doms, "eligible_roles": roles,
                "max_sessions_per_day": cap, "availability": full()}

    def student(i, dom, sup, elig):
        return {"id": i, "domain": dom, "supervisor_id": sup,
                "eligible_final": elig, "availability": full()}

    inst = {
        "schema_version": "4.0", "instance_id": "tiny", "size": "small", "seed": 0,
        "days": DAYS, "slots_per_day": SLOTS,
        "predefence_days": [0, 1], "final_defence_days": [2, 3],
        "domains": ["A", "B"],
        "teachers": [
            teacher("T1", ["president", "examiner"], ["A", "B"]),
            teacher("T2", ["examiner"], ["A"]),
            teacher("T3", ["president"], ["A"]),
            teacher("T4", ["president", "examiner"], ["B"]),
            teacher("T5", ["president", "examiner"], ["A"], cap=1),
        ],
        "rooms": [
            {"id": "R1", "max_sessions_per_day": 2, "availability": full()},
            {"id": "R2", "max_sessions_per_day": 5, "availability": full()},
        ],
        "students": [
            student("S1", "A", "T1", True),
            student("S2", "A", "T2", True),
            student("S3", "B", "T4", False),
            student("S4", "A", "T3", True),
        ],
    }
    assert validator.validate_instance(inst) == []
    return inst


def model_of(inst):
    return build_model(copy.deepcopy(inst))


def sess(student, phase, day, slot, president, examiner, room=None):
    return {"student_id": student, "phase": phase, "day": day, "slot": slot,
            "room_id": room, "president_id": president, "examiner_id": examiner}
