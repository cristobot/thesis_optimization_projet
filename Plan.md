# Plan.md — Organisation du travail de planification des soutenances

**Version :** 1.0
**Date :** 2026-11-09
**Projet :** Planification automatique de soutenances (v4.0) — IFRI, L3 Intelligence Artificielle
**Racine du dépôt :** ce dossier (celui qui contient `validator.py`).

---

## 1. Contexte et contraintes

- **Livrables attendus** : une méthode de référence (glouton simple et explicable), au moins une méthode d'optimisation, une comparaison reproductible sur les **30 instances**, un rapport de 8 à 12 pages, une notice de reproduction, un support de restitution et un bilan des contributions.
- **Budget expérimental** : **60 secondes** de temps mural par méthode et par instance (après le chargement des données). Exécutions stochastiques avec les graines **0, 1, 2, 3, 4** ; exécution simple pour une méthode déterministe.
- **Timing de l'équipe** : 5 personnes, échéance en moins d'une semaine, **point d'étape dans 2 jours (J2)**.
- **Règle d'or** : le `validator.py` fourni est **l'oracle de référence**. Aucun planning ne peut être présenté comme une amélioration s'il n'est pas **valide** selon ce validateur.

---

## 2. Où vit quoi (racine du projet)

| Élément                                                                                                                                                                        | Statut                            | Consigne                                                      |
| -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------- | ------------------------------------------------------------- |
| `validator.py`, `instance.schema.json`, `solution.schema.json`, `schema_contract.md`, `data/`, `examples/`, `templates/resultats.csv`, `tests/test_validator.py` | **Fourni par l'enseignant** | **NE PAS MODIFIER.** Aucune exception.                  |
| `src/`, `scripts/`, `configs/`, `docs/`, `rapport/`, `slides/`, `results/`                                                                                         | **Notre travail**           | Créés par l'équipe.                                        |
| Dossier parent `Projet_jurys_etudiants` extérieur et `__MACOSX/`                                                                                                            | Résidus du ZIP                   | À **ignorer** ; ajouter au `.gitignore` si présent. |

Le validateur est lancé depuis cette racine, comme dans le sujet :

```sh
python validator.py data/small_01.json submission.json
python -m unittest discover -s tests -v
```

---

## 3. Répartition des tâches (5 rôles)

> Remplacer **P1…P5** par les prénoms de l'équipe. Une personne = un nom de branche, un périmètre de fichiers.

| Rôle                                                              | Propriétaire | Responsabilités                                                                                                                                    | Fichiers principaux                                                                                                                                                                                                                                                       | Back-up |
| ------------------------------------------------------------------ | ------------- | --------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------- |
| **P1 — Chef de groupe / intégration / reproductibilité** | Jean-Marie    | Dépôt Git, branches, merges, tests de fumée, capture d'environnement, benchmark P packaging final                                               | `README.md`, `requirements.txt`, `.gitignore`, `src/io.py`, `src/export.py`, `src/solve.py`, `scripts/capture_env.py`, `scripts/benchmark_pc.py`, `configs/default.json`, `configs/final.json`, `docs/interfaces.md`, `docs/journal_decisions.md` | P2      |
| **P2 — Modélisation / contraintes / tests**                | Marlène      | Modèle formel, matrice des contraintes, structures de données, faisabilité, métriques internes, tests unitaires                                 | `src/model.py`, `src/feasibility.py`, `src/metrics.py`, `docs/modele.md`, `docs/matrice_contraintes.md`, `tests/test_model.py`, `tests/test_feasibility.py`, `tests/test_metrics.py`                                                                      | P4      |
| **P3 — Méthode de référence**                            | Jaurès       | Glouton déterministe et explicable : couples de jury admissibles, ordre « plus contraint d'abord », placement au plus tôt, réparation limitée | `src/greedy.py`, `tests/test_greedy.py`                                                                                                                                                                                                                               | P4      |
| **P4 — Optimisation**                                       | Fèmi         | Objectif (normalisation + poids), départage lexicographique, LNS / recuit simulé, voisinages, réparation, budget 60 s                            | `src/objective.py`, `src/local_search.py`, `configs/tuning.json`, `tests/test_objective.py`, `tests/test_local_search.py`                                                                                                                                       | P3      |
| **P5 — Expérimentation / analyse / rapport**               | Nick          | Runner de campagne, `runs.csv`, manifeste de traçabilité, validation automatique, figures, visualiseur, rapport, slides                         | `src/experiment.py`, `scripts/run_one.py`, `scripts/run_campaign.py`, `scripts/validate_all.py`, `scripts/analyze.py`, `results/`, `docs/protocole_experimental.md`, `rapport/`, `slides/`, `docs/notice_reproduction.md`                             | P1      |

### Règles de répartition

1. **Un propriétaire par fichier.** Toute modification par un autre passe par une branche + revue.
2. **Squelettes d'abord.** Chaque module publie son interface (signatures + `NotImplementedError` et/ou version factice) avant d'implémenter en profondeur. Personne n'attend les autres.
3. **Le validateur est l'oracle.** Les métriques internes sont un raccourci de calcul ; elles doivent être égales à celles du validateur, vérifiées par test.
4. **Aucun résultat officiel hors machine de campagne.** Les autres PC servent au développement ; les exécutions répérées `exploratoires` ne font jamais foi pour la comparaison.

---

## 4. Architecture finale du dépôt

```text
RACINE DU DÉPÔT
├─ README.md                        # P1 — mode d'emploi du projet
├─ Plan.md                          # ce document
├─ requirements.txt                 # P1 — dépendances directes
├─ requirements.lock.txt            # P1 — pip freeze (fichier de verrou)
├─ .gitignore                       # P1
│
├─ validator.py                     # FOURNI — oracle, NE PAS MODIFIER
├─ instance.schema.json             # FOURNI
├─ solution.schema.json             # FOURNI
├─ schema_contract.md               # FOURNI — contrat technique détaillé
├─ data/                            # FOURNI — 30 instances + manifeste
├─ examples/                        # FOURNI — démo pédagogique
├─ templates/resultats.csv          # FOURNI — en-tête officiel des résultats
│
├─ src/
│  ├─ __init__.py                   # P1
│  ├─ io.py                         # P1  — lecture/écriture JSON
│  ├─ export.py                     # P1  — export d'une solution conforme
│  ├─ model.py                      # P2  — structures de données
│  ├─ feasibility.py                # P2  — contraintes et faisabilité
│  ├─ metrics.py                    # P2  — les 5 métriques internes
│  ├─ greedy.py                     # P3  — méthode de référence
│  ├─ objective.py                  # P4  — normalisation + poids + score
│  ├─ local_search.py               # P4  — LNS / recuit simulé
│  ├─ solve.py                      # P1  — CLI de résolution
│  └─ experiment.py                 # P5  — exécution d'un run / campagne
│
├─ scripts/
│  ├─ capture_env.py                # P1  — fiche machine + packages
│  ├─ benchmark_pc.py               # P1  — calibration des PC
│  ├─ run_one.py                    # P5  — un run complet
│  ├─ run_campaign.py               # P5  — campagne complète
│  ├─ validate_all.py               # P5/P2 — validation de tous les JSON
│  └─ analyze.py                    # P5  — statistiques et figures
│
├─ configs/
│  ├─ default.json                  # P1  — paramètres par défaut
│  ├─ final.json                    # P1+P4 — paramètres FIGÉS de la campagne finale
│  └─ tuning.json                   # P4  — essais de réglage (non définitifs)
│
├─ tests/
│  ├─ test_validator.py             # FOURNI
│  ├─ test_model.py                 # P2
│  ├─ test_feasibility.py           # P2
│  ├─ test_metrics.py               # P2
│  ├─ test_greedy.py                # P3
│  ├─ test_objective.py             # P4
│  ├─ test_local_search.py          # P4
│  └─ test_experiment.py            # P5
│
├─ results/
│  ├─ runs.csv                      # P5 — généré, JAMAIS édité à la main
│  ├─ run_manifest.csv              # P5 — machine, commit, config, timestamps
│  ├─ environment/                  # P1 — fiches machines
│  ├─ solutions/
│  │  ├─ greedy/                    # solutions de la méthode de référence
│  │  └─ lns/                       # solutions de la méthode d'optimisation
│  ├─ validations/                  # rapports du validateur (un JSON par run)
│  ├─ logs/                         # journaux d'exécution
│  └─ figures/                      # graphiques de l'analyse
│
├─ docs/
│  ├─ interfaces.md                 # P1  — contrat entre modules
│  ├─ modele.md                     # P2  — formalisation du modèle
│  ├─ matrice_contraintes.md        # P2  — contrainte → modèle → test → validateur
│  ├─ protocole_experimental.md     # P5  — protocole de comparaison
│  ├─ notice_reproduction.md        # P1+P5 — commandes exactes pour reproduire
│  └─ journal_decisions.md          # P1  — décisions, blocages, arbitrages
│
├─ rapport/
│  ├─ rapport.md                    # P5 + tous — rapport 8–12 pages
│  ├─ figures/                      # figures du rapport
│  └─ references.bib                # références utilisées
│
└─ slides/
   └─ soutenance.md                 # support de restitution
```

---

## 5. Rôle de chaque fichier

### 5.1 Fichiers fournis — à ne jamais modifier

| Fichier                                             | Rôle                                                                                                                                                                          |
| --------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `validator.py`                                    | **Oracle de référence.** Valide une instance, valide une solution, renvoie les 5 métriques. C'est sur lui que se fonde toute annonce de validité ou d'amélioration. |
| `instance.schema.json` / `solution.schema.json` | Schémas JSON des données et du format de sortie. Le validateur reste plus strict (bornes dynamiques, doublons, entiers stricts).                                             |
| `schema_contract.md`                              | Contrat technique détaillé (en anglais) : contraintes, métriques, interface CLI. À lire attentivement une fois.                                                            |
| `data/`                                           | Les 30 instances du benchmark + `manifest.json` / `manifest.csv` (statistiques, graines, SHA-256).                                                                         |
| `examples/`                                       | `demo_instance.json` + `demo_solution.json` (démo à reproduire), `empty_solution.json` (gabarit incomplet — **ce n'est pas une solution valide**).              |
| `templates/resultats.csv`                         | **En-tête officiel** à reproduire dans `results/runs.csv`.                                                                                                           |
| `tests/test_validator.py`                         | Tests du validateur ; serviront aussi de tests non-régression.                                                                                                                |

### 5.2 Modules de calcul (`src/`)

| Fichier                 | Propriétaire | Rôle précis                                                                                                                                                                                                                                                                                                               |
| ----------------------- | ------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `src/io.py`           | P1            | Charger une instance (`validator.load_json` pour garantir le rejet des doublons et des nombres non finis), charger/sauver des solutions, extraire des structures utiles (index par identifiant, ensembles de disponibilités).                                                                                            |
| `src/export.py`       | P1            | Écrire un JSON de solution **conforme** au schéma v4 : entiers stricts (pas de `1.0` ni `3e0`), pas de champ supplémentaire, `room_id = null` en pré-soutenance, non-null et valide en finale. Contrôle final avant d'ajouter un fichier à `results/solutions/`.                                        |
| `src/model.py`        | P2            | Structures de lecture seule de l'instance : index des enseignants/salles/étudiants, domaines, périodes `predefence_days` / `final_defence_days`, plafonds, admissibilité. Ne prend **aucune décision**.                                                                                                       |
| `src/feasibility.py`  | P2            | Structures d'occupation et de disponibilité (enseignant/étudiant/salle par jour et créneau), vérifications rapides : chevauchement, disponibilité, plafonds journaliers, appartenance aux périodes, distinctness des jurys, continuité. Sert au glouton ET à l'optimisation.                                        |
| `src/metrics.py`      | P2            | Reproduit **exactement** les 5 métriques de `validator.compute_metrics` (présence, attente, écart de charge, ruptures de groupe, couples distincts), avec structures incrémentales pour la recherche. Test d'égalité obligatoire contre le validateur.                                                        |
| `src/greedy.py`       | P3            | **Méthode de référence.** Déterministe : (1) précalcul des couples `(president, examiner)` admissibles par étudiant ; (2) ordre « plus contraint d'abord » ; (3) placement au plus tôt compatible ; (4) réparation / backtracking limité. Aucune règle liée à un identifiant ou une instance.         |
| `src/objective.py`    | P4            | Stratégie multiobjectif : normalisation des 5 critères, poids (fichier de config), score de recherche, départage lexicographique. Distinction claire : le **score interne** guide la recherche ; les **5 métriques officielles** font foi dans le rapport.                                                  |
| `src/local_search.py` | P4            | **Méthode d'optimisation.** LNS / recuit simulé avec réparation gloutonne : voisinages (créneau, salle, couple de jury, réinsertion de sous-ensembles), pénalités internes pour les violations, conservation de la meilleure solution **valide**, arrêt au budget 60 s.                                 |
| `src/solve.py`        | P1            | CLI unique de résolution : `python -m src.solve --instance data/small_01.json --method greedy                                                                                                                                                                                                                              |
| `src/experiment.py`   | P5            | Exécution instrumentée d'un run : chronométrage des phases (construction / recherche / total / première solution valide), appel du solveur, export, **rapport de validation**, écriture dans `runs.csv` + `run_manifest.csv`. Paramètre `stop_status` : `ok / timeout / error / invalid / no_solution`. |

### 5.3 Scripts d'exécution et d'analyse (`scripts/`)

| Fichier                     | Propriétaire | Rôle précis                                                                                                                                                                                                                                                           |
| --------------------------- | ------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `scripts/capture_env.py`  | P1            | Génère `results/environment/<machine>.json` : OS, CPU, cœurs, RAM, stockage, version Python, versions des packages, réglages de threads (`OMP_NUM_THREADS`, `MKL_NUM_THREADS`, `OPENBLAS_NUM_THREADS`, `PYTHONHASHSEED`), workers du solveur, commit Git. |
| `scripts/benchmark_pc.py` | P1            | Charge fixe (ex. glouton sur `medium_01` + opération NumPy), 3 répétitions, médiane, pour comparer objectivement les PC candidats. Le score est descriptif ; la campagne finale reste sur une seule machine.                                                      |
| `scripts/run_one.py`      | P5            | Un run complet piloté en ligne de commande (instance + méthode + graine). Utile pour déboguer et pour tester la reproduction d'un cas isolé.                                                                                                                        |
| `scripts/run_campaign.py` | P5            | Boucle de campagne : instances sélectionnées × méthodes × graines × budget. Reprends les exécutions manquantes (reprise), ne saute **jamais** un échec.                                                                                                   |
| `scripts/validate_all.py` | P5/P2         | Revalide tous les JSON de `results/solutions/` via le validateur fourni et compare avec les métriques de `src/metrics.py`. Détecte toute divergence.                                                                                                              |
| `scripts/analyze.py`      | P5            | Produit les tableaux et figures : taux de validité par méthode/taille, médianes et étendues des temps et métriques, comparaisons appariées, compromis.                                                                                                            |

### 5.4 Configurations (`configs/`)

| Fichier                  | Rôle                                                                                                                              |
| ------------------------ | ---------------------------------------------------------------------------------------------------------------------------------- |
| `configs/default.json` | Paramètres par défaut (utilisables à tout moment) : budget, graines, poids de l'objectif, ordre de départage, nom de méthode. |
| `configs/final.json`   | **Paramètres figés** de la campagne finale. Aucune modification après tague `campaign-v1`.                              |
| `configs/tuning.json`  | Essais de réglage. Distinction obligatoire, exigée par le sujet, entre le réglage et les résultats finaux.                     |

### 5.5 Tests (`tests/`)

| Fichier                        | Propriétaire | Rôle précis                                                                                                                                                                                                                       |
| ------------------------------ | ------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `tests/test_model.py`        | P2            | Les données de l'instance sont correctement lues (index, domaines, périodes, plafonds, admissibilité).                                                                                                                           |
| `tests/test_feasibility.py`  | P2            | Chaque règle impérative est testée : rôle incompatible, mauvais domaine, chevauchement, indisponibilité, plafond journalier, jour hors période, salle en pré-soutenance, rupture de continuité, mêmes jurys non distincts. |
| `tests/test_metrics.py`      | P2            | Égalité stricte des 5 métriques avec le validateur sur la démo et sur des solutions générées.                                                                                                                                |
| `tests/test_greedy.py`       | P3            | Le glouton produit des solutions valides sur des cas connus ; le déterminisme est vérifié (même graine, même sortie).                                                                                                          |
| `tests/test_objective.py`    | P4            | Normalisation, poids, départage lexicographique, gestion des poids nuls.                                                                                                                                                           |
| `tests/test_local_search.py` | P4            | Voisinages sains (jamais de solution invalide exportée), conservation de la meilleure solution valide, respect du budget.                                                                                                          |
| `tests/test_experiment.py`   | P5            | Le CSV de sortie a l'en-tête officiel ; le manifeste est rempli ; les échecs sont tracés, pas masqués.                                                                                                                          |

### 5.6 Résultats (`results/`)

| Fichier / dossier                                           | Rôle                                                                                                                                                                                                                                                                                                                                                                                                                     |
| ----------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `results/runs.csv`                                        | **Une ligne par exécution**, avec l'en-tête exact de `templates/resultats.csv` : `instance_id,method,seed,build_seconds,search_seconds,total_seconds,first_feasible_seconds,stop_status,valid,teacher_presence_days,teacher_idle_slots,teacher_load_range,supervisor_group_breaks,distinct_jury_pairs,solution_file,validation_file`. **Généré par `run_campaign.py`**, jamais édité à la main. |
| `results/run_manifest.csv`                                | Traçabilité complémentaire : `run_id`, machine, commit Git, hash de config, chemin du journal, timestamp, commande exacte.                                                                                                                                                                                                                                                                                           |
| `results/environment/`                                    | Fiches machine (une par PC utilisé).                                                                                                                                                                                                                                                                                                                                                                                     |
| `results/solutions/greedy/` et `results/solutions/lns/` | Les plannings exportés, nommés de façon unique et explicable, ex. `small_01.greedy.seed0.json`.                                                                                                                                                                                                                                                                                                                      |
| `results/validations/`                                    | Rapports du validateur, un JSON par run : `valid`, `errors`, `metrics`.                                                                                                                                                                                                                                                                                                                                             |
| `results/logs/`                                           | Journaux stdout/stderr.                                                                                                                                                                                                                                                                                                                                                                                                   |
| `results/figures/`                                        | Graphiques produits par `analyze.py`.                                                                                                                                                                                                                                                                                                                                                                                   |

### 5.7 Documentation (`docs/`) et livrables texte (`rapport/`, `slides/`)

| Fichier                            | Rôle                                                                                                                                        |
| ---------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| `docs/interfaces.md`             | Contrat entre modules (signatures, formats). Ensemble figé dès J2 ; toute modif passe par P1.                                              |
| `docs/modele.md`                 | Décisions (variables), contraintes (formalisation), lien entre les deux phases, stratégie multiobjectif, taille / complexité.             |
| `docs/matrice_contraintes.md`    | Table de correspondance : règle du sujet → ligne du validateur → test. Référence directe du barème « modélisation ».                |
| `docs/protocole_experimental.md` | Protocole de comparaison : budget, graines, machine, threads, métriques à consigner, gestion des échecs.                                  |
| `docs/notice_reproduction.md`    | Commandes exactes pour reproduire un run, une taille et la campagne complète ; versions et machine utilisées.                              |
| `docs/journal_decisions.md`      | Décisions datées (méthode d'optimisation, poids, ordre du glouton, machine de campagne…) et blocages. Utile pour le rapport et le bilan. |
| `rapport/rapport.md`             | Rapport de 8 à 12 pages : problème, modèle, méthodes, protocole, résultats, analyse des échecs, limites, contributions de chacun.      |
| `rapport/references.bib`         | Références bibliographiques et outils utilisés (distinguer contributions internes / outils externes).                                     |
| `slides/soutenance.md`           | Support de restitution avec 2 vues de plannings commentées (dont une amélioration observable).                                             |

---

## 6. Justification de cette architecture

### 6.1 Séparation stricte entre « fourni » et « ma travail »

Le pack fourni (`validator.py`, `data/`, schémas) est intouchable : il définit les règles, le format de sortie et l'oracle de validité. L'architecture place tout notre code dans `src/`, `scripts/`, `configs/` — ils n'entrent jamais en conflit avec les fichiers fournis, et l'évaluation peut se faire en comparant la sortie de nos outils à celle du validateur fourni.

### 6.2 Séparation des responsabilités (raison des 5 personnes)

Chaque rôle a un périmètre de fichiers réduit et clair. Avec 5 développeurs en parallèle et moins d'une semaine, c'est ce qui permet :

- de **travailler simultanément** sans conflits de merge ;
- de **localiser** un bug immédiatement (module responsable) ;
- de **tester** chaque partie isolément ;
- de **remplacer ou retenter** une méthode sans toucher au reste.

### 6.3 Le motif « oracle + métriques internes »

`validator.py` est fiable mais lent et global : il est appelé une fois **par run finalisé**, pas à chaque itération de recherche. `src/metrics.py` réimplémente les mêmes métriques avec des structures incrémentales pour la vitesse, mais un **test d'égalité** obligatoire impose la cohérence. On bénéficie des deux : rapidité pendant la recherche, confiance au rendu final.

### 6.4 « results/ » généré, jamais édité

Tout ce qui est dans `results/` est produit par script. Éditer `runs.csv` à la main est impossible : risque de ligne non conforme, de métrique non recalculée par le validateur, d'échec « perdu ». Le couple `runs.csv` + `run_manifest.csv` donne exactement ce que le sujet demande : une ligne par exécution, configurations, graines, journaux, et les fichiers du validateur.

### 6.5 Trois fichiers de configuration

Le sujet exige de **figer** les paramètres avant la campagne finale et de **distinguer** les essais de réglage des résultats finaux. L'architecture les matérialise :

- `tuning.json` → essais exploratoires ;
- `default.json` → travail quotidien ;
- `final.json` → campagne finale, figée et taggée.

### 6.6 Un modèle unique, plusieurs méthodes

`model.py` + `feasibility.py` représentent le problème **une seule fois**. Le glouton (P3) et la LNS (P4) l'utilisent tous les deux. Avantages :

- comparaison légitime : les deux méthodes lisent les mêmes données et respectent le même format ;
- la réparation gloutonne de la LNS **réutilise** directement le code du glouton ;
- pas de duplication des règles métier.

### 6.7 La CLI unique (`src/solve.py`)

Un point d'entrée unique de résolution garantit que toutes les exécutions passent par le même chemin : mêmes chronomètres, même ordre des phases, même format de sortie, même gestion du budget. C'est ce qui rend `scripts/run_campaign.py` simple et les comparaisons honnêtes.

### 6.8 Ce que cette architecture *ne fait pas* volontairement

- Pas de base de données, pas de Docker, pas de framework web : avec une semaine, chaque articulation superflue est un risque de blocage.
- Pas de solveur exact fournis au départ (CP-SAT) : maintenu en option « go/no-go », pas une base obligatoire ; LNS / recuit simulé reste la méthode d'optimisation sûre.
- Pas d'optimisation prématurée à part `metrics.py` incrémentale : elle est critique car le budget de 60 s est court sur les grandes instances.

---

## 7. Contrat d'interface entre modules

À figer dans `docs/interfaces.md`, à ne plus déplacer sans accord de P1.

```python
# io.py (P1)
load_instance(path) -> dict           # peut appeler validator.load_json
load_solution(path) -> dict
save_json(obj, path) -> None

# export.py (P1)
export_solution(solution, path) -> None   # contrôle schema v4 strict

# model.py / feasibility.py / metrics.py (P2)
build_model(instance) -> Model
can_place(state, session) -> bool
place(state, session) -> None
unplace(state, session) -> None
compute_metrics(instance, sessions) -> dict   # idem validator

# greedy.py (P3)
solve_greedy(instance, config) -> solution

# objective.py (P4)
score(metrics, config) -> float

# local_search.py (P4)
solve_lns(instance, seed, time_limit_s, config, initial_solution=None) -> solution

# solve.py (P1)
solve(instance, method, seed, time_limit_s, config) -> solution

# experiment.py (P5)
run_one(instance_path, method, seed, config) -> manifest_row
run_campaign(config) -> None
```

---

## 8. Règles de travail Git et communication

- **Dépôt distant privé** (GitHub ou GitLab) ; `main` toujours exécutable.
- **Branche par rôle** : `feat/p1-infra`, `feat/p2-model`, `feat/p3-greedy`, `feat/p4-opt`, `feat/p5-experiment`.
- **Merge vers `main` après tests** ; P1 merge, P2 vérifie la conformité du modèle et des métriques.
- **Commit messages** : `feat(greedy): ...`, `fix(feasibility): ...`, `docs(model): ...`.
- **Fenêtres de merge** : 12 h et 18 h.
- **Stand-up 10 min** à 9 h et 18 h : fait / futur / blocage. Debug > 30 min = signaler à P1.
- **Tags** : `checkpoint-j2` (point d'étape), puis `campaign-v1` (début de la campagne finale).
- `docs/journal_decisions.md` contient toute décision datée avec les raisons.

---

## 9. Jalons de travail

### J1 — Socle et référence

| ID  | Tâche                                                      | Propriétaire | Échéance | Critère de fin                                              |
| --- | ----------------------------------------------------------- | ------------- | ---------- | ------------------------------------------------------------ |
| T01 | Créer le dépôt, copier le pack, `.gitignore`, baseline | P1            | J1 11 h    | `main` contient le pack ; démo et tests fournis acceptés |
| T02 | Rédiger `docs/interfaces.md`                             | P1            | J1 12 h    | Signatures validées par P2, P3, P4                          |
| T03 | Modèle formel + matrice des contraintes v0                 | P2            | J1 18 h    | Chaque contrainte est reliée au validateur et à un test    |
| T04 | Structures `model.py` + squelette `feasibility.py`      | P2            | J1 18 h    | Modules importables ; tests squelettes créés               |
| T05 | Glouton v0 (couples de jury + placement)                    | P3            | J1 18 h    | Démo + `small_01` produisent une solution valide          |
| T06 | `objective.py` + représentation d'état                  | P4            | J1 18 h    | Score calculé sur une solution factice                      |
| T07 | `capture_env.py` + `benchmark_pc.py`                    | P1            | J1 18 h    | Fiche machine + benchmark générés                         |
| T08 | `run_one.py` + `runs.csv` + manifeste                   | P5            | J1 18 h    | Un run produit une ligne CSV, un JSON et un rapport          |
| T09 | Analyse du jeu de données + test visualiseur               | P5            | J1 18 h    | Statistiques de base ; démo chargée dans le visualiseur    |
| T10 | Intégration du soir                                        | P1            | J1 20 h    | Démo + `small_01` validés de bout en bout                |

### J2 — Optimisation prototype + mini-campagne

| ID  | Tâche                                      | Propriétaire | Échéance | Critère de fin                                                       |
| --- | ------------------------------------------- | ------------- | ---------- | --------------------------------------------------------------------- |
| T11 | Glouton sur les 10 petites instances        | P3            | J2 12 h    | ≥ 8/10 valides ; échecs documentés                                 |
| T12 | Métriques internes vs validateur           | P2            | J2 12 h    | Égalité exacte sur la démo                                         |
| T13 | Tests des contraintes critiques             | P2            | J2 12 h    | Suite verte                                                           |
| T14 | Prototype LNS / recuit simulé              | P4            | J2 15 h    | Tourne sur 3 petites instances ; meilleure solution valide conservée |
| T15 | Mini-campagne (petites instances)           | P5            | J2 17 h    | `runs.csv` rempli ; rapports de validation présents                |
| T16 | Analyse + 2 figures                         | P5            | J2 18 h    | Tableau comparatif + figures                                          |
| T17 | Note de point + slides                      | P1/P5         | J2 19 h    | 1 page + 5 slides                                                     |
| T18 | Intégration finale + tag `checkpoint-j2` | P1            | J2 20 h    | `main` stable et taggé                                             |

### Après J2 (indicatif)

- **J3–J4** : montée en charge medium/large, robustesse, figage des paramètres.
- **J5** : campagne complète (30 × méthodes × graines) + analyse + plannings commentés.
- **J6** : rapport (8–12 pages), slides, notice de reproduction, vérification finale, bilan des contributions.

---

## 10. Definition de « terminé » au point de J2

- [ ] `main` est stable et clonable.
- [ ] La démo passe le validateur avec les métriques attendues.
- [ ] ≥ 8/10 petites instances ont une solution valide avec le glouton.
- [ ] Le prototype LNS tourne sur ≥ 3 petites instances.
- [ ] `runs.csv` contient les lignes de la mini-campagne (en-tête officiel).
- [ ] `run_manifest.csv` contient machine / commit / config.
- [ ] `results/environment/` contient la fiche du PC de campagne.
- [ ] `python -m unittest discover -s tests -v` est vert.
- [ ] `docs/modele.md` et `docs/matrice_contraintes.md` sont complets.
- [ ] Note de point et slides prêtes.

---

## 11. Pièges à éviter (pour ne pas « se tromper » après)

1. **Ne jamais modifier** `validator.py`, `data/`, `examples/`, `templates/`, les schémas, ni `tests/test_validator.py`.
2. **Ne jamais présenter une solution invalide.** Le validateur fait foi ; un planning invalide n'a pas de métriques comparables.
3. **Ne pas mettre de statistiques ou commentaires dans le JSON de solution** : le validateur refuse les champs inconnus. Tout va dans le CSV / le manifeste.
4. **Écrire les entiers strictement** : `1`, jamais `1.0` ni `1e0`.
5. **`room_id`** : `null` en pré-soutenance, identifiant de salle existant en finale. Jamais de salle pour une présoutenance.
6. **Continuité des jurys** : même président et même examinateur entre pré-soutenance et finale d'un même étudiant.
7. **Jurys distincts** : président ≠ examinateur ; en finale, président ≠ examinateur ≠ encadrant.
8. **Ne pas éditer `results/runs.csv` à la main** : tout passe par `run_campaign.py`.
9. **Une seule machine de campagne finale**, mêmes threads, même environnement ; les autres PC = développement seulement.
10. **Ne pas lancer la campagne finale avant d'avoir figé** `configs/final.json` et taggé `campaign-v1`.
11. **Ne jamais retirer un échec du bilan** : timeouts et erreurs restent visibles dans le CSV.
12. **Ne pas confondre score interne et métriques officielles** : le score pondéré guide la recherche ; le rapport présente toujours le **vecteur complet des 5 métriques**.
13. **Le rapport ne cite que des résultats issus des fichiers du validateur** : `runs.csv` et le rapport sont générés à partir de données validées, jamais réinventées.

---

## 12. Stratégie méthodologique retenue (résumé)

- **Méthode de référence** : glouton déterministe « plus contraint d'abord », réparation limitée.
- **Méthode d'optimisation** : LNS / recuit simulé, réutilisant le glouton comme réparation ; CP-SAT maintenu en option « go/no-go » (prototype sur `small_01`), pas une base obligatoire.
- **Stratégie multiobjective** : somme pondérée de critères normalisés **pendant la recherche**, départage **lexicographique** à score égal, présentation du **vecteur complet des 5 métriques** dans tous les résultats ; mini-analyse de sensibilité si le temps le permet.
- **Protocole** : 60 s par méthode et par instance, graines 0–4 pour les stochastiques, une machine de campagne, versions et threads consignés, échecs et timeouts visibles.
