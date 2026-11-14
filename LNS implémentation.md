# P4 — Optimisation (LNS / recuit simulé)

**Projet :** Planification automatique de soutenances (IFRI, L3 IA, 2026-2027)
**Rôle :** P4 — Optimisation (Fèmi)
**Date de mise à jour :** 2026-11-14
**Statut :** intégré dans `src/` ; paramètres réglés et validés ; en attente du gel de
`configs/final.json` (tag `campaign-v1`) et de la campagne finale (P5).

---

## 1. Contenu

| Fichier | Rôle |
|---|---|
| `src/objective.py` | Score scalaire normalisé (poids, plancher de normalisation, départage lexicographique). Il sert **uniquement à guider la recherche** : le rapport et les exports présentent toujours le vecteur complet des 5 métriques officielles. |
| `src/local_search.py` | LNS avec acceptation par recuit simulé : 5 voisinages, conservation de la meilleure solution valide, validation finale par `validator.py`. |
| `tests/test_objective.py` | 17 tests de l'objectif. |
| `tests/test_local_search.py` | 12 tests de la LNS (validité, déterminisme à itérations fixées, budget, chaque voisinage, amélioration sur `small_01`). |
| `configs/default.json`, `configs/final.json` | Paramètres de l'objectif et de la LNS (voir section 4). |
| `configs/tuning.json` | Profils de réglage `tuning-01` à `tuning-07`. |
| `scripts/probe_lns.py` | Exécution diagnostique : débit, acceptations, succès par opérateur. |
| `scripts/tune_lns.py` | Comparaison de profils (médiane, min, max par instance), écrit dans `results/tuning/`. |
| `results/tuning/*.csv` | Trace brute du réglage (une ligne par profil, instance et graine). |

Les modules de P1, P2 et P3 (`src/model.py`, `src/feasibility.py`, `src/metrics.py`,
`src/greedy.py`, `src/solve.py`) ne sont pas modifiés par P4, hors le déblocage du glouton
décrit en annexe A.

---

## 2. Prérequis et commandes

- Python 3.10 ou ultérieur (développé et testé avec Python 3.13, Windows).
- Aucune bibliothèque d'optimisation externe n'est utilisée par P4 : la LNS repose sur la
  bibliothèque standard. Voir `requirements.txt` et `requirements.lock.txt` pour les
  dépendances du dépôt.

Toutes les commandes se lancent depuis la racine du dépôt (`thesis_optimization_projet/`).

**Tests**

```sh
python -m unittest discover -s tests -v
python tests/test_local_search.py -v        # uniquement la LNS
```

**Une exécution (glouton, puis LNS)**

```sh
python -m src.solve --instance data/small_01.json --method greedy --out results/tmp/greedy.json
python -m src.solve --instance data/small_01.json --method lns --seed 0 --time-limit 60 --config configs/final.json --out results/tmp/lns.json
python validator.py data/small_01.json results/tmp/lns.json
```

Le validateur Python fait foi ; code de sortie 0 si la solution est valide.

**Diagnostic et réglage**

```sh
python scripts/probe_lns.py large_01 tuning-04
python scripts/probe_lns.py large_01 tuning-04 --fixed      # 1500 itérations, trajectoire reproductible
python scripts/tune_lns.py tuning-04 tuning-05 --time 60 --instances small_05,medium_05,large_05 --seeds 100,101,102,103,104
```

`--time` (secondes, 20 par défaut), `--instances` et `--seeds` surchargent les valeurs du
profil. Les résultats sont écrits dans `results/tuning/tuning_<temps>s_<profils>.csv`.

---

## 3. Algorithme

### Modèle de décision

Une solution est un ensemble de séances (étudiant, phase, jour, créneau, salle, président,
examinateur). La continuité entre les deux phases impose le même couple (président,
examinateur) pour les deux séances d'un étudiant ; la salle n'existe qu'en finale. L'état de
recherche (`State`, P2) maintient les occupations, les plafonds journaliers et les cinq
métriques de façon incrémentale (`MetricsTracker`) ; la faisabilité d'une séance est
décidée par une source unique (`session_violations`).

### Déroulement

1. **Solution initiale :** glouton de P3 (ou solution fournie). Sa durée est **comptée dans
   le budget de 60 s**.
2. **Boucle :** à chaque itération, un voisinage est tiré selon ses poids ; l'opérateur
   travaille sur une copie de l'état et ne produit que des plannings faisables.
3. **Acceptation :** recuit simulé sur le score normalisé (section 3.2).
4. **Meilleure solution :** conservée dès qu'un candidat est strictement meilleur.
5. **Arrêt :** budget temps mural (60 s) ou nombre maximal d'itérations (utilisé par les
   tests).
6. **Sortie :** la meilleure solution est **revalidée par `validator.py`** avant retour ;
   en cas d'échec, la solution initiale est renvoyée. Aucune solution invalide n'est exportée.

### Voisinages

| Opérateur | Action | Poids (profil retenu) |
|---|---|---|
| `destroy_repair` | Retire 5 à 10 % des étudiants (aléatoires ou ciblés avec probabilité 0,25) puis les replace avec le glouton de P3, en essayant d'abord leur jury d'origine. | 0,50 |
| `relocate` | Déplace une séance vers un autre jour, créneau ou salle faisable. | 0,20 |
| `jury` | Change le couple (président, examinateur) d'un étudiant en conservant la continuité entre les phases. | 0,15 |
| `room` | Change la salle d'une finale. | 0,10 |
| `swap` | Échange les créneaux de deux séances. | 0,05 |

### 3.2 Objectif multiobjectif

Les cinq métriques sont combinées en un score à **minimiser** :

```
score = Σ  poids_k × métrique_k / max(plancher, métrique_k de la solution initiale)
```

- Poids par défaut : présence 0,30 ; attente 0,30 ; écart de charge 0,20 ;
  ruptures de groupes 0,10 ; couples de jury 0,10 (normalisés pour sommer à 1).
- Le score vaut 1,0 pour la solution initiale ; toute valeur inférieure est une amélioration.
- `is_better` et `score` partagent la même formule ; le départage lexicographique
  (ordre figé dans la configuration) n'intervient qu'à score égal, à ε près.
- Les métriques non finies ou négatives et les poids invalides sont refusés explicitement.
- La valeur calculée par le modèle (tracker incrémental) est comparée au recalcul de l'oracle
  (`validator.py`) : les deux dictionnaires de métriques doivent être identiques
  (`best_metrics_internal` et `best_metrics_oracle`, vérifié par les tests).

### Température

La température décroît **géométriquement selon la progression du budget** :

```
T(p) = T_initiale × (T_finale / T_initiale)^p ,   p = temps écoulé / budget
```

(`p` est le maximum entre cette fraction et `itérations / max_iterations` lorsque
`max_iterations` est fixé.) Un refroidissement piloté par le temps rend le profil de
température comparable entre petites et grandes instances. Les paramètres `cooling_rate` et
`reheat_factor` subsistent dans les fichiers de configuration pour la compatibilité mais ne
sont plus utilisés.

---

## 4. Paramètres figés

Profil `tuning-04`, appliqué à `configs/default.json` et `configs/final.json` :

| Paramètre | Valeur |
|---|---|
| `time_limit_s` | 60 |
| `seeds` | 0, 1, 2, 3, 4 |
| `destroy_fraction` | 0,05 ; 0,10 |
| `targeted_destroy_probability` | 0,25 |
| `initial_temperature` | 0,003 |
| `final_temperature` | 0,0001 |
| `max_iterations` | `null` (arrêt sur le temps) |
| `neighborhoods` | destroy_repair 0,50 ; relocate 0,20 ; room 0,10 ; jury 0,15 ; swap 0,05 |
| Poids de l'objectif | 0,30 ; 0,30 ; 0,20 ; 0,10 ; 0,10 |
| Variables d'environnement | `OMP_NUM_THREADS=MKL_NUM_THREADS=OPENBLAS_NUM_THREADS=1`, `PYTHONHASHSEED=0` |

`PYTHONHASHSEED` doit être défini **avant** le lancement de Python (par exemple
`$env:PYTHONHASHSEED="0"` sous PowerShell) : l'écrire dans un fichier JSON ne suffit pas.

---

## 5. Réglage des paramètres

### Protocole

- **Séparation réglage / campagne :** le réglage utilise les graines 100 à 104, distinctes
  des graines 0 à 4 de la campagne finale. Les résultats de réglage ne sont **pas** des
  résultats finaux.
- **Criblage :** 20 s, 3 graines (100 à 102), instances `small_01`, `medium_01`, `large_01`.
- **Validation :** 60 s (budget réel), 5 graines (100 à 104), instances **non utilisées pour
  le criblage** : `small_05`, `medium_05`, `large_05`.
- **Mesure :** score normalisé par le glouton de chaque instance (1,0 = glouton, plus bas =
  mieux), médiane sur les graines. Fichiers bruts : `results/tuning/`.

### Premier constat : un recuit trop chaud ne converge pas

Avec `initial_temperature = 1,0` (valeur initiale), l'acceptation était d'environ 70 % tout
au long de la recherche : une marche aléatoire. Sur `medium_01` (20 s) : 2 améliorations
seulement, score ≈ 0,996. Les écarts de score typiques entre deux plannings voisins sont de
l'ordre de 0,003 à 0,03, ce qui exige une température de départ de cet ordre.

### Criblage à 20 s (médiane du score)

| Instance | tuning-03 | tuning-04 | tuning-05 |
|---|---|---|---|
| small_01 | 0,544 | 0,541 | 0,523 |
| medium_01 | 0,695 | 0,673 | 0,623 |
| large_01 | 0,788 | 0,726 | 0,733 |

Trois exécutions du **même** profil `tuning-05` donnent, sur `medium_01`, des médianes de
0,623, 0,677 et 0,649 : la variabilité d'une exécution à l'autre (0,054) dépasse la plupart
des différences entre profils.

### Ablation (20 s, une seule variable par rapport à `tuning-05`)

| Profil | Variable modifiée | small_01 | medium_01 | large_01 |
|---|---|---|---|---|
| tuning-05 | référence | 0,520 | 0,677 | 0,750 |
| tuning-06 | température plus froide (0,001 → 0,00005) | 0,555 | 0,670 | 0,734 |
| tuning-07 | plafond de destruction à 10 étudiants | 0,534 | 0,666 | 0,758 |

Aucun effet détectable au-dessus du bruit entre graines.

### Validation à 60 s sur instances neuves (médiane de 5 graines)

| Instance | tuning-04 (retenu) | tuning-05 |
|---|---|---|
| small_05 | 0,556 | 0,595 |
| medium_05 | 0,638 | 0,635 |
| large_05 | 0,724 | 0,725 |

`tuning-04` et `tuning-05` sont équivalents sur medium et large (écarts de 0,003 et 0,001,
très inférieurs à la dispersion entre graines d'environ 0,05). Sur small, `tuning-04` est
meilleur de 0,04, mais les plages min-max se chevauchent.

### Choix

`tuning-04`, pour sa simplicité (il n'utilise pas le plafond `max_destroy_students`) et
parce qu'il est au moins aussi bon partout. Ce choix n'est **pas** présenté comme une
supériorité démontrée.

### Opérateurs

Taux de succès observés (candidats acceptés par l'opérateur sur tentatives) :
`destroy_repair` et `jury` 100 % ; `relocate` 95 à 100 % ; `room` environ 60 % ;
`swap` au plus 2 % (68/3159 sur `small_01`, 19/1447 sur `medium_01`, 3/326 sur `large_01`).
`swap` est quasi inopérant (les deux étudiants ont presque toujours des jurys différents) :
son poids est ramené à 0,05.

### Débit et goulot

Sur `large_01`, 166 itérations/s au départ, environ 320 avec une destruction plafonnée
(profil `tuning-05`). Le profil d'exécution (20 s, 1439 itérations) place 65 % du temps dans
la réparation par le glouton, dont 43 % dans `can_place` (≈ 800 000 appels) ; la copie
d'état (`State.copy`) ne pèse que 12 %. Ces fonctions relèvent de P2 et P3, hors du périmètre
de P4.

---

## 6. Exemples de résultats (exécutions individuelles, non statistiques)

Vecteur complet des cinq critères, glouton → LNS, tel que renvoyé par le validateur :

| Instance | Config | Présence | Attente | Écart charge | Ruptures | Couples | Score |
|---|---|---|---|---|---|---|---|
| `medium_01` (graine 0, 60 s) | `final.json` | 99 → 90 | 69 → 14 | 6 → 5 | 36 → 18 | 22 → 26 | ≈ 0,67 |
| `large_01` (graine 0, 20 s) | `tuning-05` | 246 → 229 | 224 → 54 | 8 → 8 | 108 → 72 | 81 → 83 | ≈ 0,72 |

Le seul critère qui régresse nettement est `distinct_jury_pairs` : la LNS réutilise moins
les couples de jury que le glouton. C'est le compromis à commenter dans le rapport.
Les résultats statistiques de la campagne finale (30 instances × 5 graines) seront ajoutés
ici après exécution par P5.

---

## 7. Limites connues

- **Non-reproductibilité résiduelle.** La graine fixe les tirages aléatoires mais **pas la
  trajectoire** : le budget est en temps mural, donc la température et le nombre
  d'itérations dépendent de la charge de la machine. Deux exécutions identiques peuvent
  différer (jusqu'à 0,05 de score observé sur `medium_01`). Pour une trajectoire
  reproductible, fixer `max_iterations` (utilisé par les tests et par
  `probe_lns.py --fixed`).
- **Compromis entre critères.** Le score pondéré peut sacrifier un critère pour en
  améliorer un autre. Exemple : étaler les séances sur plus de jours annule l'attente des
  enseignants mais augmente leurs jours de présence. À analyser critère par critère, pas
  seulement sur le score.
- **Réglage limité.** 3 à 5 graines et des budgets de 20 s puis 60 s : les différences
  entre profils proches sont sous le bruit. Les instances `small_01`, `medium_01` et
  `large_01` utilisées pour le criblage font partie des 30 instances de la campagne.
- **Optimalité.** Une solution améliorée n'est pas nécessairement optimale ; la LNS ne fournit
  aucune borne. Un dépassement de budget sans amélioration ne prouve rien sur l'instance.
- **Coût de réparation** dans le glouton et `can_place` (hors périmètre P4, voir section 5).

---

## 8. Reproduire

1. Se placer à la racine du dépôt, avec Python 3.10 ou supérieur.
2. Définir `PYTHONHASHSEED=0` et limiter les threads à 1 (voir section 4).
3. Lancer les tests : `python -m unittest discover -s tests -v` (175 tests, 3 ignorés dont un
   en attente de P5).
4. Reproduire un cas : commandes de la section 2, avec `--config configs/final.json`.
5. Reproduire le réglage : `scripts/tune_lns.py` avec les profils de `configs/tuning.json`.
6. Campagne complète : voir `src/experiment.py` et `docs/notice_reproduction.md` (P5).

---

## Annexe A — Historique du Sprint 0

Le code du Sprint 0 a été livré isolé dans `p4_sprint0/` puis fusionné dans `src/` et
`tests/`.

**Benchmark de `compute_metrics`** (recalcul complet) : environ 5 à 6 µs par séance
(0,125 ms pour 25 séances). Un tracker incrémental (`MetricsTracker`) est néanmoins utilisé
pendant la recherche.

**Déblocage du glouton P3** (demandé par l'équipe, hors périmètre P4). Le diagnostic initial
donnait 2 instances valides sur 10 petites ; l'échec venait de l'ordre d'essai des couples
et d'un plafond de repli trop bas, pas d'une infaisabilité. Correctifs dans `src/greedy.py` :

- couples essayés du plus disponible au moins disponible (`pair_order = most_available_first`) ;
- `max_backtracks_per_student` porté de 3 à 32 ;
- repli déterministe : 8 passes de secours (graines 0 à 7) mélangeant l'ordre des
  étudiants et des couples ; la première solution validée par l'oracle est retournée.

Résultat : 10/10 petites instances et 30/30 toutes tailles, de 0,01 à 4,4 s (pire cas
`large_07`).

**Premières exécutions de la LNS sur la démo** : amélioration observable et validée par
l'oracle (`teacher_idle_slots` 6 → 2, `supervisor_group_breaks` 2 → 1), déterminisme à budget
d'itérations fixé.

---

## Annexe B — Contribution de P4

- Conception de l'objectif multiobjectif et de sa normalisation (`src/objective.py`).
- Conception et implémentation de la LNS avec recuit (`src/local_search.py`) et de ses tests.
- Protocole et scripts de réglage, journalisation des essais (`configs/tuning.json`,
  `scripts/`, `results/tuning/`).
- Diagnostic du glouton de P3 et correctifs demandés par l'équipe (annexe A).
- Profilage de la recherche et identification du goulot de performance (section 5).

Outils et ressources externes : aucun solveur ni bibliothèque d'optimisation ; assistance
d'un modèle de langage pour la relecture du code, l'analyse des mesures et la rédaction de
cette documentation (à déclarer dans le bilan collectif).