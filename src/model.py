"""Structures de données de l'instance (P2).

Vue indexée, en lecture seule, de l'instance v4. Aucune décision de
planification ici : uniquement l'indexation (enseignants, salles, étudiants,
périodes, plafonds, disponibilités) telle que `validator.validate_instance`
l'admet. Tous les ensembles dérivés sont triés pour la reproductibilité.
"""
from __future__ import annotations


class Model:
    """Vue indexée, immuable en usage normal, de l'instance v4.0."""

    version = "4.0"

    def __init__(self, instance: dict):
        self.instance = instance
        self.instance_id = instance["instance_id"]
        self.schema_version = instance["schema_version"]
        self.days = instance["days"]
        self.slots_per_day = instance["slots_per_day"]
        self.predefence_days = list(instance["predefence_days"])
        self.final_defence_days = list(instance["final_defence_days"])
        self.phase_days = {
            "predefence": self.predefence_days,
            "final": self.final_defence_days,
        }
        self.domains = tuple(sorted(instance["domains"]))

        # --- Index des entités ---
        self.teachers = {t["id"]: t for t in instance["teachers"]}
        self.teacher_ids = sorted(self.teachers)
        self.rooms = {r["id"]: r for r in instance["rooms"]}
        self.room_ids = sorted(self.rooms)
        self.students = {s["id"]: s for s in instance["students"]}
        self.student_ids = sorted(self.students)

        # --- Rôles et domaines ---
        self.teacher_role = {
            tid: set(t["eligible_roles"]) for tid, t in self.teachers.items()
        }
        self.teacher_domains = {
            tid: set(t["domains"]) for tid, t in self.teachers.items()
        }
        self.eligible_presidents = [
            tid for tid in self.teacher_ids if "president" in self.teacher_role[tid]
        ]
        self.eligible_examiners = [
            tid for tid in self.teacher_ids if "examiner" in self.teacher_role[tid]
        ]
        # Domaine -> examinateurs potentiels (couverture + habilitation examiner)
        self.examiners_of_domain = {
            domain: sorted(
                tid for tid in self.eligible_examiners
                if domain in self.teacher_domains[tid]
            )
            for domain in self.domains
        }

        # --- Dérivés étudiants ---
        self.student_domain = {
            sid: s["domain"] for sid, s in self.students.items()
        }
        self.student_supervisor = {
            sid: s["supervisor_id"] for sid, s in self.students.items()
        }
        self.final_students = sorted(
            sid for sid, s in self.students.items() if s["eligible_final"]
        )
        self.predefence_students = self.student_ids  # 1 pré-soutenance par étudiant

        # --- Plafonds journaliers ---
        self.teacher_cap = {
            tid: t["max_sessions_per_day"] for tid, t in self.teachers.items()
        }
        self.room_cap = {
            rid: r["max_sessions_per_day"] for rid, r in self.rooms.items()
        }

        # --- Disponibilités : ensembles {(day, slot)} ---
        self.teacher_available = {
            tid: {(b["day"], s) for b in t["availability"] for s in b["slots"]}
            for tid, t in self.teachers.items()
        }
        self.room_available = {
            rid: {(b["day"], s) for b in r["availability"] for s in b["slots"]}
            for rid, r in self.rooms.items()
        }
        self.student_available = {
            sid: {(b["day"], s) for b in st["availability"] for s in b["slots"]}
            for sid, st in self.students.items()
        }

    # --- Accesseurs commodes (par étudiant) ---
    def supervisor_of(self, student_id: str) -> str:
        return self.students[student_id]["supervisor_id"]

    def domain_of(self, student_id: str) -> str:
        return self.students[student_id]["domain"]


def build_model(instance: dict) -> Model:
    """Construire la vue indexée de l'instance."""
    return Model(instance)
