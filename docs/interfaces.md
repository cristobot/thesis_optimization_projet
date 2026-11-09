# Contrat d'interface entre les modules

**Version :** 1.0 — figée au démarrage (toute modification passe par P1).
Ce document est LA source de vérité des signatures. Les stubs de `src/`
sont écrits pour respecter ce contrat à la lettre.

## Noyau données

| Signature | Propriétaire | Sémantique |
|---|---|---|
| `io.load_instance(path) -> dict` | P1 | Charge une instance via `validator.load_json` (rejet des doublons/non finis). |
| `io.load_solution(path) -> dict` | P1 | Charge un JSON de solution. |
| `io.save_json(data, path)` / `io.as_int_list(...)` | P1 | Écriture UTF-8 stricte ; vérification entiers JSON. |
| `export.export_solution(solution, path, instance_path)` | P1 | N'écrit QUE si `validator.validate_solution` renvoie `valid=True` ; sinon `ValueError`. |
| `model.build_model(instance) -> Model` | P2 | Vue indexée immuable (teachers/rooms/students, periods, caps, disponibilités). |
| `feasibility.can_place(state, session) -> bool` | P2 | Faisabilité d'une séance sans la poser. |
| `feasibility.place(state, session)` / `unplace(...)` | P2 | Mise à jour incrémentale des occupations. |
| `metrics.compute_metrics(instance, sessions) -> dict` | P2 | Égalité stricte avec `validator.compute_metrics` (test obligatoire). |

## Méthodes

| Signature | Propriétaire | Sémantique |
|---|---|---|
| `greedy.solve_greedy(instance, config) -> solution` | P3 | Glouton déterministe (méthode de référence) — NE se fient À AUCUN identifiant métier. |
| `objective.score(metrics, config) -> float` | P4 | Somme pondérée normalisée, à minimiser. |
| `local_search.solve_lns(instance, seed, time_limit_s, config, initial_solution=None) -> solution` | P4 | LNS/recuit ; retourne une solution VALIDE ou lève. |
| `solve.solve(instance, method, seed, time_limit_s, config) -> solution` | P1 | Dispatch `greedy` / `lns`. |

## Expérience

| Signature | Propriétaire | Sémantique |
|---|---|---|
| `experiment.run_one(instance_path, method, seed, config) -> manifest_row` | P5 | Un run instrumenté : timing, export, validation, CSV + manifeste. |
| `experiment.run_campaign(config)` | P5 | Campagne complète (reprise idempotente, échecs visibles). |

## Règles inter-modules

1. `metrics.py` n'appelle jamais le validateur pendant la recherche : il est
   testé à l'égalité avec lui dans `tests/test_metrics.py`, et la recherche
   utilise uniquement la version incrémentale.
2. `greedy.py` et `local_search.py` ne dupliquent JAMAIS une règle de
   faisabilité : tout passe par `feasibility.py`.
3. Les poids, graines, budget et ordre de départage viennent de `configs/`,
   jamais de constantes codées en dur dans un module de méthode.
4. Un `State` partagé entre deux opérations en cours d'écriture est interdit :
   chaque fonction copie explicitement l'état qu'elle modifie.
