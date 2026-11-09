# Notice de reproduction (P1 + P5)

**Statut :** v0 — à tenir à jour au fur et à mesure ; elle accompagne le code.

## 1. Environnement

- Python 3.10+ requis (le validateur fourni n'a AUCUNE dépendance externe).
- Créer et activer un venv :

```sh
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
```

- `requirements.lock.txt` contient les versions exactes (pip freeze) de
  l'environnement de campagne.

## 2. Vérifier la baseline fournie

```sh
python validator.py examples/demo_instance.json examples/demo_solution.json
python -m unittest discover -s tests -v
```

Résultat attendu pour la démo : `valid=true` et métriques exactes
`6, 6, 5, 2, 2` (+ `teacher_session_counts`).

## 3. Résoudre une instance

```sh
python -m src.solve --instance data/small_01.json --method greedy \
    --out results/solutions/greedy/small_01.greedy.seed0.json
python validator.py data/small_01.json results/solutions/greedy/small_01.greedy.seed0.json
```

Variante optimisée :

```sh
python -m src.solve --instance data/small_01.json --method lns --seed 0 \
    --time-limit 60 --config configs/default.json \
    --out results/solutions/lns/small_01.lns.seed0.json
```

## 4. Campagne complète

```sh
python scripts/capture_env.py                       # fiche machine
python scripts/run_campaign.py --config configs/final.json \
    --methods greedy,lns --seeds 0,1,2,3,4 --time-limit 60
python scripts/validate_all.py
python scripts/analyze.py --runs results/runs.csv --out results/figures/
```

## 5. Conventions

- L'en-tête de `results/runs.csv` est **exactement** celui de
  `templates/resultats.csv` ; le généré n'est jamais édité à la main.
- Traçabilité dans `results/run_manifest.csv` : machine, commit Git, hash de
  config, timestamp, commande.
- `configs/final.json` est figé avant la campagne et taggé `campaign-v1` ;
  les essais de réglage vivent dans `configs/tuning.json`.
- Une seule machine de campagne ; les autres PC = développement.
