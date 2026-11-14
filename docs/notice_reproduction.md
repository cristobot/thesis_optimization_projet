# Notice de reproduction (P1 + P5)

**Version :** 1.1 — Pipeline expérimental opérationnel  
**Auteurs :** Jean-Marie (P1) & Nick (P5)  
**Projet :** Planification automatique de soutenances (v4.0) — IFRI, L3 Intelligence Artificielle

Ce document fournit l'ensemble des commandes pour reproduire pas à pas l'environnement, les tests, un run unitaire instrumenté, la campagne complète et l'analyse statistique.

---

## 1. Préparation de l'environnement

Python 3.10 ou supérieur est requis (le validateur officiel ne requiert aucune bibliothèque externe).

```sh
# Création et activation de l'environnement virtuel
python -m venv .venv
.venv\Scripts\activate          # Windows PowerShell / CMD
# source .venv/bin/activate     # Linux / macOS

# Installation des dépendances (numpy, scipy, pandas, matplotlib)
pip install -r requirements.txt
```

---

## 2. Vérification de la suite de tests et de l'oracle

Lancer l'oracle sur l'exemple pédagogique et exécuter la suite de tests unitaire :

```sh
# 1. Vérification par le validateur de référence
python validator.py examples/demo_instance.json examples/demo_solution.json

# 2. Exécution de tous les tests unitaires
python -m unittest discover -s tests -v

# 3. Exécution spécifique des tests du pipeline expérimental (P5)
python -m unittest tests/test_experiment.py -v
```

*Résultat attendu pour la démo :* `valid=true` et métriques :  
`teacher_presence_days: 6`, `teacher_idle_slots: 2`, `teacher_load_range: 5`, `supervisor_group_breaks: 1`, `distinct_jury_pairs: 2`.

---

## 3. Exécuter un run unitaire instrumenté (`scripts/run_one.py`)

Pour exécuter une méthode sur une instance avec chronométrage, validation et traçabilité automatique dans `results/runs.csv` et `results/run_manifest.csv` :

```sh
# Exemple avec le glouton sur la démo
python scripts/run_one.py --instance examples/demo_instance.json --method greedy --seed 0

# Exemple sur une instance du benchmark (budget par défaut : 60s)
python scripts/run_one.py --instance data/small_01.json --method greedy --seed 0
```

Sorties générées :
* `results/solutions/<method>/<instance>.<method>.seed<seed>.json` (si valide)
* `results/validations/<instance>.<method>.seed<seed>.validation.json`
* Ligne ajoutée dans `results/runs.csv` et dans `results/run_manifest.csv`

---

## 4. Lancer la campagne complète (`scripts/run_campaign.py`)

La campagne exécute automatiquement les 30 instances pour chaque méthode et graine spécifiée :

```sh
# 1. Fiche d'environnement machine (P1)
python scripts/capture_env.py

# 2. Campagne complète (avec reprise idempotente)
python scripts/run_campaign.py --config configs/default.json --methods greedy,lns --seeds 0,1,2,3,4 --time-limit 60
```

> **Reprise idempotente :** Si la campagne est interrompue, la relancer reprendra uniquement les exécutions non encore enregistrées dans `results/runs.csv`.

---

## 5. Revalidation de toutes les solutions (`scripts/validate_all.py`)

Pour contrôler de manière exhaustive toutes les solutions générées dans `results/solutions/` face à l'oracle et vérifier la stricte égalité avec les métriques internes :

```sh
python scripts/validate_all.py
```

*Sortie attendue :* `Anomalies / divergences détectées : 0`. En cas d'écart, le détail est écrit dans `results/validations/divergences.csv`.

---

## 6. Analyse statistique et génération des figures (`scripts/analyze.py`)

Pour traiter `results/runs.csv`, synthétiser les médianes et générer les tableaux et figures pour le rapport :

```sh
python scripts/analyze.py --runs results/runs.csv --out results/figures/
```

*Sorties générées :*
* `results/figures/summary_table.md` : Tableau récapitulatif par taille et par méthode.
* `results/figures/taux_validite.png` : Graphique des taux de validité.
