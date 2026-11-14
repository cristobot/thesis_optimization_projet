"""P2 - Vue indexee et immuable d'une instance (build_model).

Aucune decision n'est prise ici : le modele ne fait que preparer les donnees
(disponibilites en ensembles, jurys admissibles, creneaux possibles) pour que
feasibility.py, greedy.py et local_search.py les lisent en O(1).
"""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping

PRE = "predefence"
FIN = "final"
PHASES = (PRE, FIN)


def _avail(row) -> frozenset:
    """Disponibilites -> ensemble de couples (jour, creneau)."""
    return frozenset((b["day"], s) for b in row["availability"] for s in b["slots"])


@dataclass(frozen=True)
class Teacher:
    id: str
    domains: frozenset
    can_preside: bool
    can_examine: bool
    cap: int
    avail: frozenset


@dataclass(frozen=True)
class Room:
    id: str
    cap: int
    avail: frozenset


@dataclass(frozen=True)
class Student:
    id: str
    domain: str
    supervisor: str
    eligible_final: bool
    avail: frozenset


@dataclass(frozen=True, eq=False)
class Model:
    instance_id: str
    days: int
    slots_per_day: int
    pre_days: frozenset
    final_days: frozenset
    teachers: Mapping[str, Teacher]
    rooms: Mapping[str, Room]
    students: Mapping[str, Student]
    teacher_ids: tuple
    room_ids: tuple
    student_ids: tuple
    supervisor_of: Mapping[str, str]   # student_id -> supervisor_id
    n_sessions: int                    # etudiants + etudiants eligibles
    _juries: Mapping
    _slots: Mapping

    def period(self, phase: str) -> frozenset:
        """Jours autorises pour la phase."""
        return self.pre_days if phase == PRE else self.final_days

    def phases_of(self, student_id: str) -> tuple:
        """Phases a planifier pour l'etudiant (la finale seulement si eligible)."""
        return PHASES if self.students[student_id].eligible_final else (PRE,)

    def jury_candidates(self, student_id: str) -> tuple:
        """Couples (president, examinateur) admissibles, tries par identifiants.

        Regles : president habilite, examinateur habilite et couvrant le domaine
        de l'etudiant, president != examinateur, et - si l'etudiant est
        eligible a la finale (jury commun aux deux phases) - l'encadrant n'est
        ni president ni examinateur.
        """
        st = self.students[student_id]
        return self._juries[_jury_key(st)]

    def slots_for(self, student_id: str, phase: str) -> tuple:
        """Couples (jour, creneau) de la periode de la phase ou l'etudiant est disponible."""
        return self._slots[(student_id, phase)]


def _jury_key(st: Student):
    return (st.domain, st.supervisor if st.eligible_final else None)


def _compute_juries(teachers, domain, excluded):
    presidents = sorted(t.id for t in teachers.values() if t.can_preside)
    examiners = sorted(t.id for t in teachers.values()
                       if t.can_examine and domain in t.domains)
    return tuple((p, e) for p in presidents for e in examiners
                 if p != e and excluded not in (p, e))


def build_model(instance: dict) -> Model:
    """Construit la vue immuable. L'instance doit deja avoir ete validee
    (validator.validate_instance) par le chargeur."""
    teachers = {
        t["id"]: Teacher(
            id=t["id"],
            domains=frozenset(t["domains"]),
            can_preside="president" in t["eligible_roles"],
            can_examine="examiner" in t["eligible_roles"],
            cap=t["max_sessions_per_day"],
            avail=_avail(t),
        ) for t in instance["teachers"]
    }
    rooms = {
        r["id"]: Room(id=r["id"], cap=r["max_sessions_per_day"], avail=_avail(r))
        for r in instance["rooms"]
    }
    students = {
        s["id"]: Student(
            id=s["id"], domain=s["domain"], supervisor=s["supervisor_id"],
            eligible_final=s["eligible_final"], avail=_avail(s),
        ) for s in instance["students"]
    }
    pre_days = frozenset(instance["predefence_days"])
    final_days = frozenset(instance["final_defence_days"])
    n_slots = instance["slots_per_day"]

    juries = {}
    for st in students.values():
        key = _jury_key(st)
        if key not in juries:
            juries[key] = _compute_juries(teachers, st.domain, key[1])

    slots = {}
    for st in students.values():
        for phase, period in ((PRE, pre_days), (FIN, final_days)):
            if phase == FIN and not st.eligible_final:
                slots[(st.id, phase)] = ()
            else:
                slots[(st.id, phase)] = tuple(
                    (d, s) for d in sorted(period) for s in range(n_slots)
                    if (d, s) in st.avail)

    return Model(
        instance_id=instance["instance_id"],
        days=instance["days"],
        slots_per_day=n_slots,
        pre_days=pre_days,
        final_days=final_days,
        teachers=MappingProxyType(teachers),
        rooms=MappingProxyType(rooms),
        students=MappingProxyType(students),
        teacher_ids=tuple(sorted(teachers)),
        room_ids=tuple(sorted(rooms)),
        student_ids=tuple(sorted(students)),
        supervisor_of=MappingProxyType({i: s.supervisor for i, s in students.items()}),
        n_sessions=len(students) + sum(s.eligible_final for s in students.values()),
        _juries=MappingProxyType(juries),
        _slots=MappingProxyType(slots),
    )
