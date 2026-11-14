"""Stratégie multiobjectif (P4).

Le sujet impose de minimiser 5 critères, TOUJOURS présentés dans cet ordre :
1. teacher_presence_days
2. teacher_idle_slots
3. teacher_load_range
4. supervisor_group_breaks
5. distinct_jury_pairs

Stratégie retenue (figée dans configs/*.json, justifiée dans docs/modele.md) :

- recherche  : somme pondérée de critères NORMALISÉS (échelle explicite) ;
               les deltas de candidats (glouton/LNS) utilisent la même
               somme pondérée sans normalisation ;
- égalité    : départage LEXICOGRAPHIQUE sur l'ordre ci-dessus (en usage interne) ;
- rapport    : le VECTEUR COMPLET des 5 métriques du validateur figure toujours
               dans les résultats ; le score pondéré ne les remplace jamais ;
- choix      : la pénalité d'infaisabilité est un mécanisme INTERNE de recherche,
               pas un 6ᵉ critère ; seules les solutions valides sont exportées.

Normalisation de référence : critère / max(floor, valeur_glouton) par instance
(floor = normalization_floor, cf. configs) — 1.0 signifie « aussi bon que la
référence ». Sensibilité aux poids : configs/tuning.json.
"""
from __future__ import annotations

from src.metrics import METRIC_NAMES as METRIC_ORDER

DEFAULT_WEIGHTS = {
    "teacher_presence_days": 0.30,
    "teacher_idle_slots": 0.30,
    "teacher_load_range": 0.20,
    "supervisor_group_breaks": 0.10,
    "distinct_jury_pairs": 0.10,
}


def _objective_config(config: dict) -> dict:
    """Accepte un config complet {objective: {...}} comme un bloc direct."""
    if not isinstance(config, dict):
        return {}
    return config.get("objective", config)


def weights_of(config: dict) -> dict:
    """Poids par critère (défaut = poids v0 du projet)."""
    cfg = _objective_config(config)
    weights = cfg.get("weights")
    return dict(weights) if weights else dict(DEFAULT_WEIGHTS)


def weighted_sum(values: dict, weights: dict) -> float:
    """Σ poids × valeur ; clés absentes comptent pour 0."""
    return sum(weights[c] * values.get(c, 0) for c in weights)


def score(metrics: dict, config: dict, reference: dict | None = None) -> float:
    """Score à MINIMISER : pondération, normalisée si une référence est fournie."""
    weights = weights_of(config)
    cfg = _objective_config(config)
    if reference:
        floor = int(cfg.get("normalization_floor", 1))
        normalized = {c: metrics.get(c, 0) / max(floor, reference.get(c, 0)) for c in weights}
        return weighted_sum(normalized, weights)
    return weighted_sum(metrics, weights)


def lex_vector(metrics: dict, config: dict) -> tuple:
    """Départage lexicographique : ordre figé par configs (défaut = METRIC_ORDER)."""
    cfg = _objective_config(config)
    order = cfg.get("tie_break_order", METRIC_ORDER)
    return tuple(metrics.get(name, 0) for name in order)


def is_better(metrics_a: dict, metrics_b: dict, config: dict) -> bool:
    """Vrai si A domine B au sens (score d'égalité ⇒ départage lexicographique)."""
    sa, sb = score(metrics_a, config), score(metrics_b, config)
    if sa != sb:
        return sa < sb
    va, vb = lex_vector(metrics_a, config), lex_vector(metrics_b, config)
    return va < vb
