"""Structures de données de l'instance (P2).

Objectif : indexer l'instance une seule fois, en lecture seule, sans prendre
aucune décision de planification :

- index des enseignants, salles, étudiants par identifiant ;
- domaines par enseignant, domaine par étudiant, encadrant/rapporteur ;
- rhabilitations de rôle (president / examiner) ;
- plafonds journaliers (enseignants + salles) ;
- périodes communes predefence_days / final_defence_days ;
- disponibilités sous forme d'ensembles {(day, slot)} ;
- liste des étudiants admissibles à la finale, des non-admissibles.

À IMPLÉMENTER : Model + build_model(instance) ; aucun defaultdict mutable
non maîtrisé, trier les listes dérivées pour la reproductibilité.
"""
from __future__ import annotations


class Model:
    """Vue indexée, immuable en usage normal, de l'instance v4."""

    version = "4.0"

    def __init__(self, instance: dict):
        self.instance = instance
        # TODO(P2) : à compléter — index et ensembles représentatifs de l'instance.


def build_model(instance: dict) -> Model:
    """Construire la vue indexée de l'instance."""
    return Model(instance)
