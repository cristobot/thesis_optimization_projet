"""Méthode d'optimisation : LNS / recuit simulé avec réparation gloutonne (P4).

Pourquoi cette famille : les 30 instances sont réputées faisables ; la LNS
(Large Neighborhood Search) détruit une petite part d'un planning valide puis le
répare via le GLOUTON de référence — faisabilité mieux maîtrisée que par des
pénalités seules, réutilisation directe de P3, bonnes performances sur les
grandes instances dans un budget de 60 s.

Composants à implémenter :
- état  : couple de jury par étudiant + planning complet (continuité garantie) ;
- destroy : retirer 5–15 % des étudiants (aléa piloté par la graine) ;
- repair  : réinsertion via src.greedy (réutiliser le code, pas copier) ;
- voisinages simples : déplacer un créneau, changer de salle (finale),
  permuter deux créneaux, changer le couple de jury d'un étudiant ;
- acceptation : recuit simulé (température décroissante) ou seuil ;
- invariant  : la MEILLEURE solution valide trouvée est conservée toute la durée ;
- budget     : 60 s MURALES (construction + solution initiale + recherche), graines 0–4 ;
- export     : uniquement des solutions valides (validateur), jamais un état
               de recherche intermédiaire.

Tout tirage aléatoire est créé explicitement via random.Random(seed). CP-SAT est
une option « go/no-go » séparée, pas cette méthode.
"""
from __future__ import annotations


def solve_lns(
    instance: dict,
    seed: int,
    time_limit_s: float,
    config: dict,
    initial_solution: dict | None = None,
) -> dict:
    """Améliorer une solution initiale par LNS / recuit, dans un budget mural.

    initial_solution : planning du glouton (optionnel — il fait partie du budget).
    Retour : une solution VALIDE conforme au schéma v4 (raise sinon).
    """
    raise NotImplementedError("P4 — à implémenter (meilleure solution VALIDE conservée)")
