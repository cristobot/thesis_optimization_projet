# Modèle, structures de données et hypothèses (P2)

## 1. Représentation des décisions

Une **séance** est un dictionnaire aux champs exacts du schéma de solution :
`student_id, phase, day, slot, room_id, president_id, examiner_id`
(`room_id = null` en pré-soutenance). Une solution est l'ensemble de ces séances.

Lien avec la formulation mathématique du groupe :

| Formulation | Dans le code |
|---|---|
| `x^pres_{i,j}`, `x^exam_{i,j}` (jury unique par étudiant) | `president_id`, `examiner_id` identiques dans les deux séances d'un étudiant (continuité) |
| `d_i^pre, s_i^pre` | `day`, `slot` de la séance `phase = predefence` |
| `d_i^fin, s_i^fin, r_i` | `day`, `slot`, `room_id` de la séance `phase = final` |
| `partic^pre_{i,j}`, `partic^fin_{i,j}` | `metrics.participants(session, supervisor_of)` : président, examinateur, et encadrant en finale |

Les deux phases sont liées par la continuité (même couple président/examinateur) ; l'ordre des
périodes est garanti par les données (`predefence_days` précède `final_defence_days`).

## 2. Structures

* **`model.Model`** (immuable) : enseignants, salles, étudiants, périodes ; disponibilités en
  ensembles `(jour, créneau)` ; `jury_candidates(étudiant)` (couples admissibles, calculés une
  fois par clé `(domaine, encadrant si éligible)`) ; `slots_for(étudiant, phase)` ; `n_sessions`.
* **`feasibility.State`** (planning partiel, copiable) : séances posées + tables d'occupation
  `(enseignant, jour, créneau)`, `(salle, jour, créneau)`, compteurs journaliers
  `(enseignant, jour)` et `(salle, jour)`, et un `MetricsTracker`.
* **`metrics.MetricsTracker`** : les 5 critères maintenus de façon incrémentale.

## 3. Complexité

* `can_place` : O(taille du jury) = O(1) (≈ 1,4 µs mesurés sur une instance de 130 étudiants).
* `place` / `unplace` : O(1) pour les occupations ; O(k) pour les critères, où k est le nombre de
  créneaux de la clé touchée (créneaux par jour, ou file de finales d'une salle/jour).
* `jury_candidates` : au plus |présidents| × |examinateurs| couples par clé, calculés à la
  construction (≈ 10 ms pour 130 étudiants et 30 enseignants).

## 4. Hypothèses (elles ne modifient pas les règles du sujet)

1. L'instance est validée (`validator.validate_instance`) par le chargeur avant `build_model`.
2. Les identifiants sont des chaînes opaques ; leur tri n'est utilisé que pour rendre les
   résultats déterministes, jamais pour décider (aucune règle propre à un identifiant).
3. Une séance occupe un seul créneau ; deux séances peuvent se suivre.
4. Un étudiant ne peut pas être en conflit avec lui-même entre les phases (périodes disjointes) :
   aucune table d'occupation n'est tenue pour les étudiants, seul le doublon `(étudiant, phase)` est refusé.
5. L'état `State` stocke des copies des séances ; elles ne sont jamais modifiées. Pour explorer
   deux variantes, utiliser `State.copy()`.
6. La vérification complète `check_solution` n'appelle pas le validateur ; son verdict lui est
   comparé par fuzzing dans `tests/test_feasibility.py` (le validateur fait foi).

## 5. Valeur calculée par le modèle / valeur recalculée par le validateur

`metrics.compute_metrics` (recalcul complet) et `State.metrics()` (incrémental) doivent être
**strictement égaux** à `validator.compute_metrics` sur toute solution valide ; c'est testé dans
`tests/test_metrics.py`. Pour les résultats finaux, seules les métriques du validateur sont
reportées ; les valeurs du modèle servent à guider la recherche.
