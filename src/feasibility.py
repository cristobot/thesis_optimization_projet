"""P2 - Faisabilite : une seule source de verite pour toutes les contraintes.

  * session_violations(state, session) : generateur paresseux de (code, message) ;
  * can_place = "aucune violation" (sortie des la premiere) ;
  * place / unplace : mise a jour incrementale (occupations, plafonds, criteres) ;
  * check_solution(model, solution) : controle complet d'une solution ;
  * State : planning partiel, copiable.

Une seance est un dict aux champs du schema de solution :
student_id, phase, day, slot, room_id, president_id, examiner_id.
"""
from __future__ import annotations

from collections import Counter

try:
    from .model import PRE, FIN, PHASES, Model
    from .metrics import MetricsTracker, participants
except ImportError:  # usage "plat"
    from model import PRE, FIN, PHASES, Model
    from metrics import MetricsTracker, participants

SCHEMA_VERSION = "4.0"
SESSION_FIELDS = frozenset(
    {"student_id", "phase", "day", "slot", "room_id", "president_id", "examiner_id"})


class State:
    """Planning partiel et ses occupations. Les seances stockees ne sont jamais
    modifiees ; copy() est obligatoire avant toute modification en parallele."""

    __slots__ = ("model", "sessions", "teacher_occ", "room_occ",
                 "teacher_day", "room_day", "tracker")

    def __init__(self, model: Model):
        self.model = model
        self.sessions = {}      # (student_id, phase) -> seance
        self.teacher_occ = {}   # (enseignant, jour, creneau) -> etudiant
        self.room_occ = {}      # (salle, jour, creneau) -> etudiant
        self.teacher_day = {}   # (enseignant, jour) -> nb de seances
        self.room_day = {}      # (salle, jour) -> nb de seances
        self.tracker = MetricsTracker(model.teacher_ids, model.supervisor_of)

    def copy(self) -> "State":
        new = State.__new__(State)
        new.model = self.model
        new.sessions = dict(self.sessions)
        new.teacher_occ = dict(self.teacher_occ)
        new.room_occ = dict(self.room_occ)
        new.teacher_day = dict(self.teacher_day)
        new.room_day = dict(self.room_day)
        new.tracker = self.tracker.copy()
        return new

    @classmethod
    def from_solution(cls, model: Model, solution: dict, check: bool = True) -> "State":
        """Etat a partir d'un dict de solution (ex. solution initiale de la LNS)."""
        state = cls(model)
        for s in solution["sessions"]:
            place(state, s, check=check)
        return state

    def is_complete(self) -> bool:
        return len(self.sessions) == self.model.n_sessions

    def metrics(self) -> dict:
        return self.tracker.metrics()

    def to_solution(self) -> dict:
        """Dict de solution (ordre deterministe : etudiant, puis phase)."""
        ordered = sorted(self.sessions.values(),
                         key=lambda s: (s["student_id"], s["phase"] != PRE))
        return {"schema_version": SCHEMA_VERSION,
                "instance_id": self.model.instance_id,
                "sessions": [dict(s) for s in ordered]}


# --------------------------------------------------------------------------
# Regles de faisabilite d'une seance (source unique)
# --------------------------------------------------------------------------
def _structure_errors(m: Model, s):
    if type(s) is not dict:
        return [("structure", "la seance doit etre un objet")]
    if set(s) != SESSION_FIELDS:
        return [("structure", f"champs attendus {sorted(SESSION_FIELDS)}, recus {sorted(map(str, s))}")]
    bad = []
    if type(s["student_id"]) is not str or s["student_id"] not in m.students:
        bad.append(("unknown_id", "student_id inconnu"))
    for f in ("president_id", "examiner_id"):
        if type(s[f]) is not str or s[f] not in m.teachers:
            bad.append(("unknown_id", f"{f} inconnu"))
    phase = s["phase"]
    if type(phase) is not str or phase not in PHASES:
        bad.append(("phase", "phase inconnue"))
    elif phase == PRE:
        if s["room_id"] is not None:
            bad.append(("room_on_predefence", "room_id doit etre null en pre-soutenance"))
    elif type(s["room_id"]) is not str:
        bad.append(("room_missing", "une finale exige une salle"))
    elif s["room_id"] not in m.rooms:
        bad.append(("unknown_id", "room_id inconnu"))
    if type(s["day"]) is not int or not 0 <= s["day"] < m.days:
        bad.append(("range", "jour hors de l'horizon"))
    if type(s["slot"]) is not int or not 0 <= s["slot"] < m.slots_per_day:
        bad.append(("range", "creneau hors de l'horizon"))
    return bad


def session_violations(state: State, s):
    """Genere les violations (code, message) de la seance par rapport a l'etat.
    Paresseux : can_place s'arrete a la premiere."""
    m = state.model
    bad = _structure_errors(m, s)
    if bad:
        yield from bad
        return
    sid, phase, day, slot = s["student_id"], s["phase"], s["day"], s["slot"]
    p, e, rid = s["president_id"], s["examiner_id"], s["room_id"]
    st = m.students[sid]

    if (sid, phase) in state.sessions:
        yield ("duplicate_session", f"{sid} a deja une seance {phase}")
    if phase == FIN and not st.eligible_final:
        yield ("not_eligible_final", f"{sid} n'est pas eligible a la finale")
    if day not in m.period(phase):
        yield ("day_outside_period", f"jour {day} hors de la periode {phase}")

    jury = participants(s, m.supervisor_of)
    if len(set(jury)) != len(jury):
        yield ("jury_not_distinct", "membres du jury non distincts (encadrant inclus en finale)")
    if not m.teachers[p].can_preside:
        yield ("role_president", f"{p} n'est pas habilite president")
    if not m.teachers[e].can_examine:
        yield ("role_examiner", f"{e} n'est pas habilite examinateur")
    if st.domain not in m.teachers[e].domains:
        yield ("domain", f"{e} ne couvre pas le domaine {st.domain}")

    other = state.sessions.get((sid, FIN if phase == PRE else PRE))
    if other is not None and (other["president_id"], other["examiner_id"]) != (p, e):
        yield ("continuity", "meme president et meme examinateur exiges entre les deux phases")

    key = (day, slot)
    if key not in st.avail:
        yield ("unavailable_student", f"{sid} indisponible")
    members = set(jury)
    for t in members:
        if key not in m.teachers[t].avail:
            yield ("unavailable_teacher", f"{t} indisponible")
        if (t, day, slot) in state.teacher_occ:
            yield ("overlap_teacher", f"{t} deja occupe au jour {day} creneau {slot}")
        if state.teacher_day.get((t, day), 0) + 1 > m.teachers[t].cap:
            yield ("cap_teacher", f"plafond journalier de {t} depasse")
    if phase == FIN:
        if key not in m.rooms[rid].avail:
            yield ("unavailable_room", f"salle {rid} indisponible")
        if (rid, day, slot) in state.room_occ:
            yield ("overlap_room", f"salle {rid} deja occupee")
        if state.room_day.get((rid, day), 0) + 1 > m.rooms[rid].cap:
            yield ("cap_room", f"plafond journalier de la salle {rid} depasse")


def can_place(state: State, session: dict) -> bool:
    """Faisabilite d'une seance sans la poser."""
    for _ in session_violations(state, session):
        return False
    return True


def place(state: State, session: dict, check: bool = True) -> None:
    """Pose la seance. check=False : l'appelant a deja appele can_place."""
    if check:
        for code, msg in session_violations(state, session):
            raise ValueError(f"[{code}] {msg}")
    s = dict(session)
    m = state.model
    sid, phase, day, slot = s["student_id"], s["phase"], s["day"], s["slot"]
    state.sessions[(sid, phase)] = s
    for t in set(participants(s, m.supervisor_of)):
        state.teacher_occ[(t, day, slot)] = sid
        state.teacher_day[(t, day)] = state.teacher_day.get((t, day), 0) + 1
    if phase == FIN:
        rid = s["room_id"]
        state.room_occ[(rid, day, slot)] = sid
        state.room_day[(rid, day)] = state.room_day.get((rid, day), 0) + 1
    state.tracker.add(s)


def unplace(state: State, ref) -> dict:
    """Retire une seance, designee par la seance ou par (student_id, phase).
    Renvoie la seance retiree ; KeyError si elle n'est pas posee."""
    key = ref if isinstance(ref, tuple) else (ref["student_id"], ref["phase"])
    s = state.sessions.pop(key)
    m = state.model
    day, slot = s["day"], s["slot"]
    for t in set(participants(s, m.supervisor_of)):
        del state.teacher_occ[(t, day, slot)]
        n = state.teacher_day[(t, day)] - 1
        if n:
            state.teacher_day[(t, day)] = n
        else:
            del state.teacher_day[(t, day)]
    if s["phase"] == FIN:
        rid = s["room_id"]
        del state.room_occ[(rid, day, slot)]
        n = state.room_day[(rid, day)] - 1
        if n:
            state.room_day[(rid, day)] = n
        else:
            del state.room_day[(rid, day)]
    state.tracker.remove(s)
    return s


def iter_placements(state: State, student_id: str, phase: str, president: str, examiner: str):
    """Seances faisables (jour, creneau, salle) pour un jury donne, dans l'ordre
    jour -> creneau -> salle. Passe uniquement par can_place."""
    m = state.model
    rooms = (None,) if phase == PRE else m.room_ids
    for day, slot in m.slots_for(student_id, phase):
        for rid in rooms:
            s = {"student_id": student_id, "phase": phase, "day": day, "slot": slot,
                 "room_id": rid, "president_id": president, "examiner_id": examiner}
            if can_place(state, s):
                yield s


# --------------------------------------------------------------------------
# Controle complet d'une solution
# --------------------------------------------------------------------------
def check_solution(model: Model, solution) -> list:
    """Liste de violations (code, message) ; liste vide <=> solution recevable.
    Meme verdict que validator.validate_solution (verifie par fuzzing en test)."""
    if type(solution) is not dict or set(solution) != {"schema_version", "instance_id", "sessions"}:
        return [("structure", "champs attendus : schema_version, instance_id, sessions")]
    errors = []
    if solution["schema_version"] != SCHEMA_VERSION:
        errors.append(("schema_version", "doit valoir 4.0"))
    if solution["instance_id"] != model.instance_id:
        errors.append(("instance_id", "ne correspond pas a l'instance"))
    sessions = solution["sessions"]
    if type(sessions) is not list:
        return errors + [("structure", "sessions doit etre une liste")]
    state = State(model)
    counts = Counter()
    for i, s in enumerate(sessions):
        found = list(session_violations(state, s))
        if found:
            errors.extend((c, f"sessions[{i}]: {msg}") for c, msg in found)
        else:
            place(state, s, check=False)
        if (type(s) is dict and type(s.get("student_id")) is str
                and type(s.get("phase")) is str):
            counts[(s["student_id"], s["phase"])] += 1
    for sid in model.student_ids:
        expected = {PRE: 1, FIN: int(model.students[sid].eligible_final)}
        for phase, n in expected.items():
            if counts[(sid, phase)] != n:
                errors.append(("coverage",
                               f"{sid}: {n} seance(s) {phase} attendue(s), {counts[(sid, phase)]} trouvee(s)"))
    return errors


def is_feasible(model: Model, solution) -> bool:
    return not check_solution(model, solution)
