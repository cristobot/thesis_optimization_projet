"""Stratégie multiobjectif (P4).

Le sujet impose de minimiser 5 critères, présentés TOUJOURS dans l'ordre :
1. teacher_presence_days
2. teacher_idle_slots
3. teacher_load_range
4. supervisor_group_breaks
5. distinct_jury_pairs

Stratégie retenue (figée dans configs/*.json, justifiée dans docs/modele.md) :

- recherche  : somme pondérée de critères NORMALISÉS (échelle explicite) ;
               le score interne guide la LNS / le recuit simulé ;
- égalité    : départage LEXICOGRAPHIQUE sur l'ordre ci-dessus ;
- rapport    : toujours le VECTEUR COMPLET des 5 métriques du validateur, jamais
               seulement le score pondéré ;
- choix      : la pénalité d'infaisabilité est un mécanisme INTERNE de recherche,
               pas un 6e critère ; seules les solutions valides sont exportées.

Normalisation de référence (proposée) : critère / max(1, valeur_glouton),
par instance — 1. signifie « aussi bon que la référence ».
Sensibilité : relancer la campagne avec 2–3 jeux de poids (configs/tuning.json).
"""
from __future__ import annotations


def score(metrics: dict, config: dict) -> float:
    """Somme pondérée normalisée des 5 critères, à minimiser."""
    raise NotImplementedError("P4 — à implémenter (weights dans configs/*/objective)")
