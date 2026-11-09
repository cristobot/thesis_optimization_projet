# Protocole expérimental (P5)

**Statut :** v0 — figé avant la campagne finale ; les paramètres définitifs vont
dans `configs/final.json` puis tag `campaign-v1`.

## 1. Instances et répétitions

- 30 instances fournies : `small_01..10`, `medium_01..10`, `large_01..10`
  (`data/manifest.json`, SHA-256 vérifiés à chaque campagne).
- Méthodes : `greedy` (déterministe → 1 exécution par instance) et `lns`
  (stochastique → graines **0, 1, 2, 3, 4**).
- Tout tirage interne (LNS) provient de `random.Random(seed)` ; la graine fait
  partie du rapport de run.

## 2. Budget et chronométrage

- **60 secondes de temps mural par méthode et par instance**, mesurées avec
  `time.perf_counter()` (construction + solution initiale + recherche).
- **Hors budget** : chargement des fichiers, export, validation, visualisation —
  mesurés séparément.
Temps consignés par exécution : `build_seconds`, `search_seconds`,
`total_seconds`, `first_feasible_seconds` (si disponible).

## 3. Machine de campagne et reproductibilité

- UNE machine de référence pour tous les runs finaux ; `scripts/capture_env.py`
  produit `results/environment/<host>.json` (CPU, RAM, OS, Python, packages,
  threads, commit Git).
- Threads FIXÉS pour toute la campagne : `OMP_NUM_THREADS=1`,
  `MKL_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1`, `PYTHONHASHSEED=0` (et
  `num_search_workers=1` si CP-SAT un jour).
- Aucun autre lourd sur la machine pendant la campagne ; laptops branchés,
  plan « Performances élevées ».
- Les exécutions sur d'autres PC sont étiquetées `exploratoire` et **ne
  participent pas** aux comparaisons.

## 4. Données consignées

`results/runs.csv` — en-tête exact de `templates/resultats.csv` :
`instance_id,method,seed,build_seconds,search_seconds,total_seconds,
first_feasible_seconds,stop_status,valid,teacher_presence_days,
teacher_idle_slots,teacher_load_range,supervisor_group_breaks,
distinct_jury_pairs,solution_file,validation_file`

`stop_status` : `ok | timeout | error | invalid | no_solution`.
`results/run_manifest.csv` complète : `run_id`, machine, `git_commit`,
`config_hash`, timestamp, commande exacte. Un échec, un timeout ou une absence
de solution **restent dans le CSV** — ils ne sont jamais retirés du bilan.

## 5. Analyses prévues

- taux d'exécutions valides et nombre d'instances avec ≥ 1 solution valide,
  par méthode et par taille ;
- pour chaque méthode d'optimisation : comparaison des 5 métriques à la
  référence, uniquement sur les instances où les DEUX ont une solution valide ;
- pour les stochastiques : médiane et étendue des temps et des 5 métriques,
  nombre de répétitions valides ;
- compromis, régressions, différences par taille (tableaux + figures).

## 6. Conclusions honnêtes

- « aucun planning trouvé dans le budget » ≠ instance irréalisable ;
- une solution améliorée n'est pas nécessairement optimale ;
- toute affirmation d'optimalité ou d'irréalisabilité exige une preuve ou un
  certificat du modèle utilisé.
