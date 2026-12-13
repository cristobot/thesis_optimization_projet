# Analyse LNS + CP-SAT

Campagnes exploratoires séparées de `campaign-v1`.
La configuration `lns_cpsat` active un opérateur de réparation CP-SAT
dans la LNS/recuit ; l'acceptation et les métriques officielles restent inchangées.
Les références `lns` des phases screen et validate sont réutilisées de
`results/sensitivity/{screen,validate}/weights_baseline_runs.csv` (même configuration et même machine).
Le score officiel est une pénalité normalisée : plus il est bas, meilleur est le résultat.

## Phase gono

- `lns` : 3/3 valides
- `lns` : score officiel médian 0.543
- delta apparié du score officiel : 0.000
- `lns_cpsat` : 3/3 valides
- `lns_cpsat` : score officiel médian 0.747
- delta apparié du score officiel : 0.204

| Méthode | teacher_presence_days | teacher_idle_slots | teacher_load_range | supervisor_group_breaks | distinct_jury_pairs |
| --- | ---: | ---: | ---: | ---: | ---: |
| `lns` | 41.000 | 0.000 | 2.000 | 3.000 | 11.000 |
| `lns_cpsat` | 46.000 | 6.000 | 3.000 | 8.000 | 9.000 |

Deltas appariés médians par taille (variation relative entre parenthèses) :

| Taille | n | score | teacher_presence_days | teacher_idle_slots | teacher_load_range | supervisor_group_breaks | distinct_jury_pairs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| small | 3 | 0.204 | 6.000 (+14.6 %) | 6.000 (n/a) | 1.000 (+50.0 %) | 5.000 (+166.7 %) | -2.000 (-18.2 %) |

Statistiques CP-SAT :

- appels : 27
- sous-problèmes résolus : 21 (77.8 %)
- optimalité prouvée : 18 (66.7 %)

## Phase screen

- `lns` : 15/15 valides
- `lns` : score officiel médian 0.670
- delta apparié du score officiel : 0.000
- `lns_cpsat` : 15/15 valides
- `lns_cpsat` : score officiel médian 0.964
- delta apparié du score officiel : 0.206

| Méthode | teacher_presence_days | teacher_idle_slots | teacher_load_range | supervisor_group_breaks | distinct_jury_pairs |
| --- | ---: | ---: | ---: | ---: | ---: |
| `lns` | 89.000 | 16.000 | 5.000 | 18.000 | 27.000 |
| `lns_cpsat` | 99.000 | 61.000 | 6.000 | 35.000 | 22.000 |

Deltas appariés médians par taille (variation relative entre parenthèses) :

| Taille | n | score | teacher_presence_days | teacher_idle_slots | teacher_load_range | supervisor_group_breaks | distinct_jury_pairs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| small | 5 | 0.086 | 6.000 (+14.6 %) | 0.000 (+0.0 %) | 0.000 (+0.0 %) | 3.000 (+75.0 %) | 0.000 (+0.0 %) |
| medium | 5 | 0.278 | 10.000 (+11.2 %) | 45.000 (+281.2 %) | 1.000 (+20.0 %) | 17.000 (+94.4 %) | -4.000 (-14.8 %) |
| large | 5 | 0.206 | 0.000 (+0.0 %) | 130.000 (+156.6 %) | 1.000 (+14.3 %) | 14.000 (+15.2 %) | -4.000 (-4.7 %) |

Statistiques CP-SAT :

- appels : 147
- sous-problèmes résolus : 81 (55.1 %)
- optimalité prouvée : 61 (41.5 %)

## Phase validate

- `lns` : 15/15 valides
- `lns` : score officiel médian 0.645
- delta apparié du score officiel : 0.000
- `lns_cpsat` : 15/15 valides
- `lns_cpsat` : score officiel médian 0.955
- delta apparié du score officiel : 0.255

| Méthode | teacher_presence_days | teacher_idle_slots | teacher_load_range | supervisor_group_breaks | distinct_jury_pairs |
| --- | ---: | ---: | ---: | ---: | ---: |
| `lns` | 88.000 | 10.000 | 5.000 | 15.000 | 25.000 |
| `lns_cpsat` | 100.000 | 59.000 | 6.000 | 35.000 | 23.000 |

Deltas appariés médians par taille (variation relative entre parenthèses) :

| Taille | n | score | teacher_presence_days | teacher_idle_slots | teacher_load_range | supervisor_group_breaks | distinct_jury_pairs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| small | 5 | 0.092 | 3.000 (+7.5 %) | 0.000 (n/a) | 0.000 (+0.0 %) | 2.000 (+66.7 %) | -1.000 (-11.1 %) |
| medium | 5 | 0.303 | 11.000 (+12.5 %) | 49.000 (+490.0 %) | 1.000 (+20.0 %) | 18.000 (+120.0 %) | -2.000 (-8.0 %) |
| large | 5 | 0.255 | 24.000 (+10.4 %) | 158.000 (+322.4 %) | 0.000 (+0.0 %) | 33.000 (+43.4 %) | -10.000 (-11.1 %) |

Statistiques CP-SAT :

- appels : 451
- sous-problèmes résolus : 276 (61.2 %)
- optimalité prouvée : 252 (55.9 %)

## Limites

L'objectif CP-SAT minimise désormais la somme pondérée normalisée des cinq critères,
avec les poids officiels et la référence transmise par la LNS. Le recuit reste seul juge de l'amélioration.
Dans `_cpsat_repair`, la faisabilité locale est vérifiée par `place()` et `is_complete()` ;
`validator.validate_solution()` est appelé à la fin du run dans `src/experiment.py`.
L'oracle valide donc la solution finale enregistrée, pas chaque candidat du recuit.
