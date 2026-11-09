"""Exécution instrumentée d'un run / d'une campagne (P5).

Responsabilités :
- chronométrer CONSTRUIRE / RECHERCHER / TOTAL / première solution valide
  (le budget 60 s commence APRÈS le chargement des données) ;
- appeler src.solve, exporter, puis VALIDER avec validator.validate_solution ;
- écrire results/runs.csv (en-tête exact de templates/resultats.csv) :
      instance_id,method,seed,build_seconds,search_seconds,total_seconds,
      first_feasible_seconds,stop_status,valid,teacher_presence_days,
      teacher_idle_slots,teacher_load_range,supervisor_group_breaks,
      distinct_jury_pairs,solution_file,validation_file
- écrire results/run_manifest.csv : run_id, machine, git_commit, config_hash,
  timestamp, commande ;
- stop_status : ok / timeout / error / invalid / no_solution ;
- NE JAMAIS supprimer un échec du CSV ; reprise possible (idempotence).
"""
from __future__ import annotations


def run_one(instance_path: str, method: str, seed: int, config: dict) -> dict:
    """Exécuter un run complet et produire sa ligne de manifeste."""
    raise NotImplementedError("P5 — à implémenter")


def run_campaign(config: dict) -> None:
    """Boucler instances × méthodes × graines ; reprendre les absents ; aucun échec masqué."""
    raise NotImplementedError("P5 — à implémenter (reprise = idempotent)")
