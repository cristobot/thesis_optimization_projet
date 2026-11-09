"""Les 5 métriques calculées pendant la recherche (P2).

Référence : validator.compute_metrics (ligne 182). Ces métriques sont
réimplémentées pour être incrémentales et rapides, mais un test d'égalité
obligatoire (tests/test_metrics.py) garantit la concordance avec le validateur.

1. teacher_presence_days  — jours avec ≥ 1 séance, par enseignant, sommé ;
2. teacher_idle_slots     — dernier−premier+1−nb séances, par (enseignant, jour) ;
3. teacher_load_range     — max−min des charges (enseignants inutilisés inclus) ;
4. supervisor_group_breaks — Σ enseignant/phase de max(0, groupes−1) ;
                             préférence : créneaux distincts par (encadrant, jour) ;
                             finale : contiguïté par (jour, salle, créneau) ;
5. distinct_jury_pairs    — couples ordonnés distincts (président, examinateur),
                             comptés à partir de la pré-soutenance.

Le résultat renvoyé par notre module doit être IDENTIQUE au dict du validateur,
`teacher_session_counts` y compris.
"""
from __future__ import annotations


def compute_metrics(instance: dict, sessions: list[dict]) -> dict:
    """Reproduire exactement validator.compute_metrics(instance, sessions)."""
    raise NotImplementedError("P2 — à implémenter, avec tests d'égalité vs validateur")
