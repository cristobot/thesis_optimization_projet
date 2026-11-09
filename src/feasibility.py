"""Faisabilité et contraintes impératives (P2).

PARTAGÉ par le glouton (P3) et la LNS / recuit simulé (P4) : aucune règle
métier dupliquée ailleurs. Le validateur fourni reste l'oracle final.

Contraintes impératives à couvrir (cf. docs/matrice_contraintes.md) :
1. exactement 1 pré-soutenance par étudiant ; 1 finale ssi eligible_final ;
2. president : eligible "president" ; examiner : "examiner" + domaine de l'étudiant ;
3. jurys distincts (préf : 2 personnes ; finale : 3, encadrant inclus) ;
4. continuité du couple président/examinateur entre les deux phases ;
5. séance dans sa période commune (predefence_days / final_defence_days) ;
6. disponibilité le jour/créneau pour chaque participant, et la salle en finale ;
7. aucun chevauchement pour un étudiant, un enseignant présent ou une salle ;
8. plafonds journaliers : enseignants (2 phases), salles (finale uniquement) ;
9. 1 créneau par séance, [slot, slot+1) — le dernier créneau du jour reste
   une position de départ valide.

Structure d'état attendue : occupations incrémentales par (resource, day)
pour les vérifications en O(1) — indispensable pour le budget de 60 s.
"""
from __future__ import annotations


class State:
    """Occupations courant d'un planning en cours de construction/édition."""

    def __init__(self, model):
        self.model = model
        # TODO(P2) :
        # self.teacher_busy: {(teacher_id, day): [slots]}
        # self.student_busy: {(student_id, day): [slots]}
        # self.room_busy: {(room_id, day): [slots]}
        # self.teacher_day_count / room_day_count : Compteurs de plafonds


def can_place(state: State, session: dict) -> bool:
    """Vérifier la faisabilité d'une séance sans la poser."""
    raise NotImplementedError("P2 — à implémenter")


def place(state: State, session: dict) -> None:
    """Poser une séance (mettre à jour les occupations)."""
    raise NotImplementedError("P2 — à implémenter")


def unplace(state: State, session: dict) -> None:
    """Retirer une séance (édition / défaire)."""
    raise NotImplementedError("P2 — à implémenter")
