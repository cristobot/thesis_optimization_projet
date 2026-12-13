# Planification automatique de soutenances — Groupe 7

Projet du cours *Outils de résolution de problèmes d'optimisation*, IFRI, Université d'Abomey-Calavi,
Licence 3 Intelligence Artificielle, 2026-2027 (Dr Ing. (MC) Houndji Vinasetan Ratheil).

Le programme compose les jurys et planifie les pré-soutenances (en ligne) et les soutenances finales
(en salle) des 30 instances du sujet v4.0. Deux méthodes sont comparées :

- **Glouton déterministe** (méthode de référence) : `src/greedy.py`.
- **LNS pilotée par recuit simulé** (méthode d'optimisation) : `src/local_search.py`, guidée par le
  score pondéré normalisé de `src/objective.py`.

Le rapport est dans `rapport/Projet de planning de soutenances.pdf` et le support de restitution dans
`slides/soutenance.pdf`.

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

Versions figées (`requirements.lock.txt`) : numpy 2.4.6, scipy 1.17.1, pandas 3.0.6, matplotlib 3.11.2.
Les explorations CP-SAT demandent en plus `ortools==9.15.6755` ; le glouton et la LNS n'en ont pas besoin.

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

## 4. Revalider, analyser, tester

```sh
python scripts/validate_all.py
python scripts/analyze.py --runs results/runs.csv --out results/figures/
python scripts/stats_tests.py
```

- `validate_all.py` repasse chaque solution au validateur et compare ses métriques aux nôtres.
  Sortie attendue : `Anomalies / divergences détectées : 0`.
- `analyze.py` produit `results/figures/summary_table.md` et les figures.
- `stats_tests.py` fait le test des signes et le test de Wilcoxon exact, unilatéraux, apparié par
  instance, sur le score médian des cinq graines (section V du rapport).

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

| Étude | Où |
|---|---|
| Réglage de la LNS (profils 03 à 07) | `scripts/tune_lns.py`, `configs/tuning.json` |
| CP-SAT seul, 60 s sur 30 instances | `scripts/cpsat_bound.py`, `results/cpsat/` |
| CP-SAT seul, 600 s sur `small_01` | `python scripts/cpsat_bound.py --instance small_01 --time 600` |

## Organisation du dépôt

```
src/          lecture (io), modèle, faisabilité, métriques, objectif, glouton, LNS, export, solveur
scripts/      exécution, campagne, revalidation, analyse, conversion pour le visualiseur
configs/      final.json (gelée), default.json, tuning.json
tests/        tests unitaires, dont la comparaison avec l'oracle
results/      runs.csv, run_manifest.csv, solutions/, validations/, logs/, figures/, environment/
docs/         modèle, matrice des contraintes, protocole, visualisation, journal des décisions
rapport/      rapport PDF, plannings commentés, figures, bibliographie
slides/       support de restitution
data/         les 30 instances et manifest.json (fournis)
```

`validator.py`, `data/`, `examples/`, `templates/`, les schémas JSON et `schema_contract.md` sont fournis
par le sujet et n'ont pas été modifiés.
