"""Outils du projet « Planification automatique de soutenances » (v4.0).

Modules :
- io            : lecture/écriture JSON (instances, solutions)
- export        : export d'une solution conforme au schéma v4
- model         : structures de lecture seule de l'instance
- feasibility   : disponibilités, occupations, contraintes impératives
- metrics       : les 5 métriques (mémo-technique : cf. validator.py)
- greedy        : méthode de référence (glouton déterministe)
- objective     : stratégie multiobjectif (normalisation + poids + départage)
- local_search  : méthode d'optimisation (LNS / recuit simulé)
- solve         : CLI unique de résolution
- experiment    : exécution instrumentée d'un run / d'une campagne

Le validateur `validator.py` fourni reste l'ORACLE de référence :
aucune solution n'est présentée comme valide sans son approbation.

Répartition des modules : cf. Plan.md (sections 3 et 5).
"""
