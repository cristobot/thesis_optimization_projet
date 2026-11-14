"""Objectif multiobjectif durci (P4).

Rôle : fournir un score scalaire *uniquement* pour guider la recherche.
Le rapport et les exports présentent TOUJOURS le vecteur complet des 5
métriques officielles ; le score ne les remplace jamais.

Décisions :
- les poids sont validés (réels finis, >= 0), complétés par 0 pour les critères
  absents, puis normalisés pour sommer à 1 (échelle stable entre configs) ;
- la normalisation de référence est ``critère / max(normalization_floor, ref)``
  (``reference`` = métriques de la solution initiale, voir ``local_search``) ;
- ``score`` et ``is_better`` partagent exactement la même formule : si une
  référence est fournie, les deux comparent des scores normalisés ;
- le départage lexicographique n'intervient qu'à score égal (à epsilon près) ;
- les métriques non finies ou négatives sont refusées explicitement.

Sensibilité aux poids et réglages : ``configs/tuning.json``.
"""
from __future__ import annotations

import math

from src.metrics import METRIC_NAMES as METRIC_ORDER

EPSILON = 1e-12

DEFAULT_WEIGHTS = {
    "teacher_presence_days": 0.30,
    "teacher_idle_slots": 0.30,
    "teacher_load_range": 0.20,
    "supervisor_group_breaks": 0.10,
    "distinct_jury_pairs": 0.10,
}


# ---------------------------------------------------------------------------
# Lecture / validation de la configuration
# ---------------------------------------------------------------------------

def _objective_config(config: dict) -> dict:
    """Accepte un config complet ``{objective: {...}}`` ou un bloc direct."""
    if not isinstance(config, dict):
        return {}
    block = config.get("objective")
    return block if isinstance(block, dict) else config


def _as_finite_number(value, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{label}: nombre attendu, obtenu {value!r}")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{label}: nombre non fini {value!r}")
    return number


def _metric_value(metrics: dict, name: str) -> float:
    value = _as_finite_number(metrics.get(name, 0), f"metric[{name}]")
    if value < 0:
        raise ValueError(f"metric[{name}]: valeur négative {value!r}")
    return value


def weights_of(config: dict) -> dict:
    """Poids normalisés par critère (somme = 1), validés et complétés par 0."""
    cfg = _objective_config(config)
    raw = cfg.get("weights") or DEFAULT_WEIGHTS
    if not isinstance(raw, dict):
        raise ValueError("objective.weights doit être un objet {critère: poids}")

    unknown = set(raw) - set(METRIC_ORDER)
    if unknown:
        raise ValueError(f"poids inconnus : {sorted(unknown)}")

    weights: dict[str, float] = {}
    for name in METRIC_ORDER:
        weight = _as_finite_number(raw.get(name, 0.0), f"weight[{name}]")
        if weight < 0:
            raise ValueError(f"weight[{name}]: poids négatif {weight!r}")
        weights[name] = weight

    total = sum(weights.values())
    if total <= 0:
        raise ValueError("au moins un poids doit être strictement positif")
    return {name: weight / total for name, weight in weights.items()}


def _tie_break_order(config: dict) -> tuple[str, ...]:
    cfg = _objective_config(config)
    order = cfg.get("tie_break_order", METRIC_ORDER)
    if not isinstance(order, (list, tuple)):
        raise ValueError("objective.tie_break_order doit être une liste")
    unknown = set(order) - set(METRIC_ORDER)
    if unknown:
        raise ValueError(f"ordre de départage inconnu : {sorted(unknown)}")
    # Compléter avec les critères absents pour garantir un vecteur complet.
    return tuple(order) + tuple(name for name in METRIC_ORDER if name not in order)


# ---------------------------------------------------------------------------
# Calcul du score
# ---------------------------------------------------------------------------

def weighted_sum(values: dict, weights: dict) -> float:
    """Σ poids × valeur ; les clés absentes comptent pour 0."""
    return sum(weights[name] * _metric_value(values, name) for name in weights)


def normalized_values(metrics: dict, reference: dict, config: dict) -> dict:
    """Vecteur des critères divisé par ``max(floor, référence)``."""
    cfg = _objective_config(config)
    floor = _as_finite_number(cfg.get("normalization_floor", 1), "normalization_floor")
    if floor < 1:
        raise ValueError("objective.normalization_floor doit être >= 1")

    normalized = {}
    for name in METRIC_ORDER:
        ref = _as_finite_number(reference.get(name, 0), f"reference[{name}]")
        if ref < 0:
            raise ValueError(f"reference[{name}]: valeur négative {ref!r}")
        normalized[name] = _metric_value(metrics, name) / max(floor, ref)
    return normalized


def score(metrics: dict, config: dict, reference: dict | None = None) -> float:
    """Score à MINIMISER.

    - avec ``reference`` : somme pondérée des critères NORMALISÉS ;
    - sans ``reference`` : somme pondérée brute (utile pour un delta local).
    """
    weights = weights_of(config)
    if reference is not None:
        return weighted_sum(normalized_values(metrics, reference, config), weights)
    return weighted_sum(metrics, weights)


def lex_vector(metrics: dict, config: dict) -> tuple[float, ...]:
    """Vecteur lexicographique dans l'ordre figé par la configuration."""
    order = _tie_break_order(config)
    return tuple(_metric_value(metrics, name) for name in order)


def is_better(
    metrics_a: dict,
    metrics_b: dict,
    config: dict,
    reference: dict | None = None,
    epsilon: float = EPSILON,
) -> bool:
    """Vrai si A est strictement meilleur que B.

    Le score (normalisé si ``reference`` est fournie) tranche d'abord ;
    le départage lexicographique ne sert qu'en cas d'égalité à ``epsilon``.
    """
    score_a = score(metrics_a, config, reference=reference)
    score_b = score(metrics_b, config, reference=reference)
    if score_a < score_b - epsilon:
        return True
    if score_a > score_b + epsilon:
        return False
    return lex_vector(metrics_a, config) < lex_vector(metrics_b, config)


def score_delta(
    metrics_candidate: dict,
    metrics_current: dict,
    config: dict,
    reference: dict | None = None,
) -> float:
    """Delta de score (candidat − courant) ; négatif = amélioration."""
    return (
        score(metrics_candidate, config, reference=reference)
        - score(metrics_current, config, reference=reference)
    )
