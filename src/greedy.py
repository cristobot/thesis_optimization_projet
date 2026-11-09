"""Méthode de référence : glouton déterministe et explicable (P3).

Principe (reproducible, aucune règle liée à un identifiant ou une instance) :
1. précalcul des couples de jury admissibles par étudiant :
   - president et examiner habilités pour leur rôle ;
   - examiner couvre le domaine de l'étudiant ;
   - rôle différent l'un de l'autre ;
   - en cas de finale admissible : les deux ≠ encadrant ;
2. ordre de traitement « plus contraint d'abord » (nombre de couples possibles,
   rareté du domaine, taille des disponibilités) — l'ordre est figé et documenté ;
3. placement au plus tôt compatible : pré-soutenance puis finale (ou finale
   d'abord pour la pression de salle — la variante choisie sera documentée) ;
4. réparation / backtracking LIMITÉ si blocage (décrit précisément dans docs/).

Sortie : dict conforme au schéma v4, sous la même forme qu'un résultat LNS :
instance_id + sessions (7 champs exacts).
"""
from __future__ import annotations


def solve_greedy(instance: dict, config: dict) -> dict:
    """Construire un planning valide par procédure gloutonne déterministe."""
    raise NotImplementedError("P3 — à implémenter (cible : ≥ 8/10 petites instances valides d'ici J2)")
