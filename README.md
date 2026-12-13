# Planification automatique de soutenances — Groupe 7

Projet du cours *Outils de résolution de problèmes d'optimisation*, IFRI, Université d'Abomey-Calavi,
Licence 3 Intelligence Artificielle, 2026-2027 (Dr Ing. (MC) Houndji Vinasetan Ratheil).

Le programme compose les jurys et planifie les pré-soutenances (en ligne) et les soutenances finales
(en salle) des 30 instances du sujet v4.0. Deux méthodes sont comparées :

- **Glouton déterministe** (méthode de référence) : `src/greedy.py`.
- **LNS pilotée par recuit simulé** (méthode d'optimisation) : `src/local_search.py`, guidée par le
  score pondéré normalisé de `src/objective.py`.

Les livrables en PDF sont dans `livrables/` :

| Livrable | Fichier |
|---|---|
| 1. Code et notice | ce dépôt et ce `README.md` |
| 2. Rapport | `livrables/2_Rapport.pdf` |
| 3. Résultats reproductibles | `livrables/3_Resultats_reproductibles.pdf` (guide des fichiers de `results/`, synthèse, les 180 exécutions) |
| 4. Support de restitution | `livrables/4_Support_de_restitution.pdf` |
| 5. Bilan collectif | `livrables/5_Bilan_collectif.pdf` (source : `docs/bilan_collectif.md`) |

Les PDF 3 et 5 se régénèrent à partir des fichiers du dépôt avec `python scripts/build_livrables_pdf.py`
(Chrome ou Edge et PyMuPDF requis).

## Version de référence

| Élément | Valeur |
|---|---|
| Configuration gelée | `configs/final.json`, empreinte `585b19068cba` |
| Commit et tag de la campagne officielle | `17bdad9` (tag `campaign-v1`) |
| Résultats de la campagne | `results/runs.csv` (180 lignes) |

Le code de résolution (`src/`) est identique entre le tag `campaign-v1` et cette branche : les commits
postérieurs n'ont ajouté que des scripts d'exploration, des résultats et de la documentation.

## Environnement de la campagne

| | |
|---|---|
| Machine | Kaminari-Jan : Intel64 Family 6 Model 154, 10 cœurs physiques (12 logiques), 16 Go |
| Système | Windows 11 (build 26300) |
| Python | 3.11.8 |
| Threads | 1 (`OMP_NUM_THREADS`, `MKL_NUM_THREADS`, `OPENBLAS_NUM_THREADS` à 1, `PYTHONHASHSEED=0`) |

Le détail est dans `results/environment/`.

## Installation

Python 3.10 ou ultérieur est requis. Le validateur `validator.py` n'utilise que la bibliothèque standard.

```sh
python -m venv .venv
.venv\Scripts\activate            # Windows
# source .venv/bin/activate       # Linux / macOS
pip install -r requirements.txt
```

Versions figées : numpy 2.4.6, scipy 1.17.1, pandas 3.0.6, matplotlib 3.11.2, ortools 9.15.6755.
OR-Tools ne sert qu'aux explorations CP-SAT ; le glouton et la LNS n'en ont pas besoin. La campagne
officielle a été lancée sans OR-Tools installé.

## 1. Vérifier l'installation

```sh
python validator.py examples/demo_instance.json examples/demo_solution.json
python -m unittest discover -s tests -v
```

Résultat attendu pour la démonstration : solution valide, avec
`teacher_presence_days=6`, `teacher_idle_slots=6`, `teacher_load_range=5`,
`supervisor_group_breaks=2`, `distinct_jury_pairs=2`.

## 2. Reproduire un cas

Le glouton puis la LNS sur `small_01`, avec la configuration gelée :

```sh
python scripts/run_one.py --instance data/small_01.json --method greedy --seed 0 --config configs/final.json
python scripts/run_one.py --instance data/small_01.json --method lns --seed 4 --config configs/final.json
```

Chaque exécution écrit la solution dans `results/solutions/<méthode>/`, le rapport du validateur dans
`results/validations/` et ajoute une ligne à `results/runs.csv` et `results/run_manifest.csv`.

Le glouton est déterministe. La LNS l'est aussi à graine fixée (tous les tirages passent par
`random.Random(graine)`), mais elle s'arrête sur un budget de temps mural : le nombre d'itérations, donc
la solution finale, peut varier d'une machine à l'autre ou selon la charge.

## 3. Relancer la campagne complète

30 instances, glouton une fois par instance, LNS avec les graines 0 à 4, 60 s de temps mural par
exécution : 180 exécutions, environ 2 h 30.

```sh
python scripts/capture_env.py
python scripts/run_campaign.py --config configs/final.json --methods greedy,lns --seeds 0,1,2,3,4 --time-limit 60
```

La campagne reprend là où elle s'est arrêtée : les exécutions déjà présentes dans `results/runs.csv` ne
sont pas relancées. Pour repartir de zéro, déplacer d'abord `results/runs.csv` et `results/run_manifest.csv`.
Ne lancer aucun autre calcul lourd pendant la campagne, car les temps sont des temps muraux.

**Journal d'exécution.** `results/run_manifest.csv` sert de journal de la campagne : une ligne par exécution avec son identifiant, la machine, le commit, l'empreinte de la configuration, l'horodatage et la commande exacte. Les 180 lignes de la campagne officielle portent le commit `17bdad9` et l'empreinte `585b19068cba`.

## 4. Revalider, analyser, tester

```sh
python scripts/validate_all.py
python scripts/analyze.py --runs results/runs.csv --out results/figures/
python scripts/stats_tests.py
```

- `validate_all.py` repasse chaque solution au validateur et compare ses métriques aux nôtres.
  Sortie attendue : `Anomalies / divergences détectées : 0`.
- `analyze.py` produit `results/figures/summary_table.md` et les figures.
- `stats_tests.py` fait le test des signes et le test de Wilcoxon exact, unilatéraux, appariés par
  instance, sur le score de la médiane des cinq graines (sections V et VI du rapport). Il donne aussi,
  critère par critère, le nombre d'instances améliorées, égales ou dégradées. Sortie :
  `results/figures/stats_tests.txt` (p ≈ 9,3 × 10⁻¹⁰ sur les 30 instances, ≈ 0,001 par taille).

## 5. Visualiser un planning

Voir `docs/notice_visualisation.md`. En résumé :

```sh
python scripts/convert_to_visualizer.py --instance data/small_01.json --solutions results/solutions/greedy/small_01.greedy.seed0.json results/solutions/lns/small_01.lns.seed4.json
```

Les fichiers `*.viz.json` sont écrits dans `results/visualizer/` ; charger l'instance puis la solution
dans le visualiseur. Les plannings commentés sont dans `rapport/plannings_commentes.md`.
En cas de divergence avec le visualiseur, `validator.py` fait foi.

## Explorations (hors campagne officielle)

Ces études ont servi à décider ; elles ne remplacent pas `campaign-v1` (section VII.3 du rapport,
index dans `docs/carte_explorations.md`, décisions datées dans `docs/journal_decisions.md`).

Les campagnes de sensibilité et d'hybride ont tourné sur la même machine que la campagne officielle
(Kaminari-Jan, colonne `machine` de leurs manifestes).

| Étude (rapport) | Commandes | Configs et résultats |
|---|---|---|
| Réglage de la LNS, profils 03 à 07 (VII.2) | `python scripts/tune_lns.py tuning-03 tuning-04 tuning-05 tuning-06 tuning-07 --time 60 --instances small_01,medium_01,large_01 --seeds 100,101,102` | `configs/tuning.json` (paramètres et résumés), `results/tuning/` (essais bruts, graines 100 à 102) |
| Poids w5 = 0,15 et 0,20, front de Pareto f2–f5 (VII.3) | `python scripts/tune_lns.py probe-w15 probe-w20 --time 60` (de même pour `probe-pareto-a`, `-b`, `-c`) | `configs/tuning.json` (paramètres et résumés) |
| Sensibilité aux poids w1, w2 (VII.3) | `python scripts/run_sensitivity.py --phase screen` (20 s) puis `--phase validate` (60 s) ; `python scripts/analyze_sensitivity.py` | `configs/sensitivity/`, `results/sensitivity/` (synthèse : `analyse_sensibilite.md`) |
| CP-SAT seul, 60 s sur 30 instances (VII.3) | `lancer_campagne.ps1` (appelle `scripts/cpsat_bound.py --time 60`) | `results/cpsat/` |
| CP-SAT seul, 600 s sur `small_01` (VII.3) | `python scripts/cpsat_bound.py --instance small_01 --time 600` | non conservé : la sortie a été écrasée par la campagne à 60 s ; la solution (32, 0, 2, 0, 7) est consignée dans `docs/journal_decisions.md` |
| Hybride LNS + CP-SAT, phases préliminaires | `python scripts/run_hybrid.py --phase gono` (puis `screen`, `validate`) ; `python scripts/analyze_hybrid.py` | `configs/hybrid.json`, `results/hybrid/` |
| Hybride LNS + CP-SAT, campagne complète, tableau 6 (VII.3) | `python scripts/run_cpsat_campaign.py` ; `python scripts/compare_hybrid.py` | `configs/cpsat_campaign.json`, `results/cpsat_full/` |

L'opérateur `cpsat_repair` (`src/cpsat.py`, `src/local_search.py`) a un poids nul dans `configs/final.json` :
il ne s'active que dans les configurations hybrides. Avec la configuration gelée, la LNS produit
exactement les mêmes solutions qu'au tag `campaign-v1` (vérifié à graine et nombre d'itérations fixés).

## Organisation du dépôt

```
src/          lecture (io), modèle, faisabilité, métriques, objectif, glouton, LNS, export, solveur
scripts/      exécution, campagne, revalidation, analyse, conversion pour le visualiseur
configs/      final.json (gelée), default.json, tuning.json
tests/        tests unitaires, dont la comparaison avec l'oracle
results/      runs.csv, run_manifest.csv, solutions/, validations/, logs/, figures/, environment/
docs/         modèle, matrice des contraintes, protocole, visualisation, journal des décisions, bilan collectif
livrables/    les PDF des livrables 2 à 5
rapport/      plannings commentés, figures, bibliographie
data/         les 30 instances et manifest.json (fournis)
```

`validator.py`, `data/`, `examples/`, `templates/`, les schémas JSON et `schema_contract.md` sont fournis
par le sujet et n'ont pas été modifiés.
