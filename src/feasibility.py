"""Faisabilité et contraintes impératives (P2).

PARTAGÉ par le glouton (P3) et la LNS / recuit (P4) : aucune règle métier
dupliquée ailleurs ; le validateur fourni reste l'oracle final
(tests/test_metrics.py + scripts/validate_all.py vérifient la concordance).

État incrémental sous forme d'ensembles de créneaux occupés :
  busy[kind][resource_id][day] = {slots occupés}
compteurs de plafond :
  day_count[kind][(resource_id, day)] = nb séances
(kinds utilisés : "teacher", "student", "room" — la salle ne sert qu'en finale).

Contraintes couvertes par can_place() (miroir de validator.validate_solution) :
1. phase ∈ {predefence, final}, jour/créneau dans l'horizon ;
2. room_id=None en pré-soutenance ; salle existante en finale ;
3. finale interdite si eligible_final=False ;
4. jour dans la période commune de la phase ;
5. participants distincts (président ≠ examinateur ; + encadrant ≠ en finale) ;
6. habilitations président/examinateur + examen couvre le domaine de l'étudiant ;
7. disponibilité (day, slot) de l'étudiant, du président, de l'examinateur,
   de l'encadrant (finale) et de la salle (finale) ;
8. aucun chevauchement (durée 1 création : conflit = même créneau occupé ;
   les créneaux consécutifs sont autorisés) ;
9. plafonds journaliers : enseignants (toutes phases), salles (finale).

Le décompte « exactement 1 pré + 1 finale ssi éligible » est assuré au niveau
du planificateur (greedy/LNS), pas par can_place sur une séance isolée.
"""
from __future__ import annotations

PHASES = ("predefence", "final")
SESSION_FIELDS = ("student_id", "phase", "day", "slot",
                  "room_id", "president_id", "examiner_id")


class State:
    """Occupations courantes d'un planning en construction/édition."""

    __slots__ = ("model", "busy", "day_count", "sessions")

    def __init__(self, model):
        self.model = model
        self.busy = {
            "teacher": {},
            "student": {},
            "room": {},
        }
        self.day_count = {
            "teacher": {},
            "room": {},
        }
        self.sessions: list[dict] = []

    # --- Manipulations internes ---
    def _busy_slot_set(self, kind: str, rid: str, day: int) -> set:
        per_resource = self.busy[kind].setdefault(rid, {})
        return per_resource.setdefault(day, set())

    def _count(self, kind: str, rid: str, day: int) -> int:
        return self.day_count[kind].get((rid, day), 0)

    # --- Vue lecture ---
    def session_count(self, student_id: str, phase: str) -> int:
        return sum(
            1 for s in self.sessions
            if s["student_id"] == student_id and s["phase"] == phase
        )

    def resource_day_count(self, kind: str, rid: str, day: int) -> int:
        """Séances déjà comptées ce jour pour la ressource (kind: teacher|room)."""
        return self.day_count[kind].get((rid, day), 0)

    def clone(self) -> "State":
        """Copie profonde coût O(séances) — deux fonctions ne partagent jamais un état."""
        copy = State(self.model)
        for kind, per_resource in self.busy.items():
            for rid, by_day in per_resource.items():
                copy.busy[kind][rid] = {day: set(slots) for day, slots in by_day.items()}
        for kind, by_key in self.day_count.items():
            copy.day_count[kind] = dict(by_key)
        copy.sessions = [dict(s) for s in self.sessions]
        return copy


def participants(model, session: dict) -> list[str]:
    """Participants d'une séance : jury (+ encadrant s'il s'agit d'une finale)."""
    result = [session["president_id"], session["examiner_id"]]
    if session["phase"] == "final":
        result.append(model.supervisor_of(session["student_id"]))
    return result


def can_place(state: State, session: dict) -> bool:
    """Vérifier la faisabilité d'une séance sans la poser (aucune mutation)."""
    model = state.model
    phase = session["phase"]
    if phase not in PHASES:
        return False
    day, slot = session["day"], session["slot"]
    if not (0 <= day < model.days and 0 <= slot < model.slots_per_day):
        return False
    sid, pres, exam = session["student_id"], session["president_id"], session["examiner_id"]
    if sid not in model.students or pres not in model.teachers or exam not in model.teachers:
        return False

    if phase == "predefence":
        if session["room_id"] is not None:
            return False  # pré-soutenance en ligne : aucune salle
    else:
        if session["room_id"] not in model.rooms:
            return False
        if not model.students[sid]["eligible_final"]:
            return False  # « final forbidden: student is not eligible »

    if day not in model.phase_days[phase]:
        return False  # séance hors de sa période commune

    jury = participants(model, session)
    if len(set(jury)) != len(jury):
        return False  # participants doivent être distincts
    if "president" not in model.teacher_role[pres]:
        return False
    if "examiner" not in model.teacher_role[exam]:
        return False
    if model.domain_of(sid) not in model.teacher_domains[exam]:
        return False  # examinateur doit couvrir le domaine

    # Disponibilité de chaque ressource (durée 1 création) :
    needs = [("teacher", pres), ("teacher", exam), ("student", sid)]
    if phase == "final":
        needs.append(("teacher", model.supervisor_of(sid)))
        needs.append(("room", session["room_id"]))
    for kind, rid in needs:
        available = (model.teacher_available if kind == "teacher"
                     else model.student_available if kind == "student"
                     else model.room_available)[rid]
        if (day, slot) not in available:
            return False

    # Chevauchement (durée 1) : créneau déjà occupé par la ressource ?
    for kind, rid in needs:
        if slot in state._busy_slot_set(kind, rid, day):
            return False
        if kind == "student":
            continue
        cap = model.teacher_cap[rid] if kind == "teacher" else model.room_cap[rid]
        if state._count(kind, rid, day) + 1 > cap:
            return False  # plafond journalier dépassé
    return True


def place(state: State, session: dict) -> None:
    """Poser une séance (met à jour les occupations). can_place doit être vrai."""
    sid, phase = session["student_id"], session["phase"]
    day, slot = session["day"], session["slot"]
    resources = [("teacher", session["president_id"]),
                 ("teacher", session["examiner_id"]),
                 ("student", sid)]
    if phase == "final":
        resources.append(("teacher", state.model.supervisor_of(sid)))
        resources.append(("room", session["room_id"]))
    seen: set[str] = set()
    for kind, rid in resources:
        if kind == "teacher":  # un enseignant compte UNE fois par séance
            key = rid
            if key in seen:
                continue
            seen.add(key)
            state.day_count["teacher"][(rid, day)] = state._count("teacher", rid, day) + 1
        state._busy_slot_set(kind, rid, day).add(slot)
    if phase == "final":
        rid = session["room_id"]
        state.day_count["room"][(rid, day)] = state._count("room", rid, day) + 1
    state.sessions.append(session)


def unplace(state: State, session: dict) -> None:
    """Retirer une séance (édition LNS) — inverse exact de place()."""
    sid, phase = session["student_id"], session["phase"]
    day, slot = session["day"], session["slot"]
    resources = [("teacher", session["president_id"]),
                 ("teacher", session["examiner_id"]),
                 ("student", sid)]
    if phase == "final":
        resources.append(("teacher", state.model.supervisor_of(sid)))
        resources.append(("room", session["room_id"]))
    seen: set[str] = set()
    for kind, rid in resources:
        if kind == "teacher":
            if rid in seen:
                continue
            seen.add(rid)
            state.day_count["teacher"][(rid, day)] = state._count("teacher", rid, day) - 1
        state._busy_slot_set(kind, rid, day).discard(slot)
    if phase == "final":
        rid = session["room_id"]
        state.day_count["room"][(rid, day)] = state._count("room", rid, day) - 1
    state.sessions.remove(session)


def build_state_from_sessions(model, sessions: list[dict]) -> State:
    """Reconstruire un State complet depuis une liste de séances (LNS).

    Lève ValueError si une séance enfreint une contrainte — on refuse
    silencieusement d'éditer une base invalide.
    """
    state = State(model)
    for session in sessions:
        if not can_place(state, session):
            raise ValueError(f"séance infaisable dans l'état courant : {session}")
        place(state, session)
    return state
