# Matrice des contraintes : sujet → validateur → test → modèle

**Propriétaire :** P2 — complémenter chaque ligne à l'implémentation ; c'est la
preuve de complétude attendue au barème « modélisation et contraintes (5 pts) ».

| # | Contrainte du sujet | Point de contrôle dans `validator.py` | Test à créer (`tests/`) | Lieu dans le modèle |
|---|---|---|---|---|
| 1 | Exactement 1 pré-soutenance par étudiant ; 1 finale ssi `eligible_final` | lignes 272–273 (`final forbidden`) et 296–301 (`expected N sessions`) | `test_feasibility.py` — `test_missing_final`, `test_ineligible_final_forbidden` | coverage de `Model.students` |
| 2 | `room_id = null` en pré-soutenance ; salle valide en finale | ligne 253–257 | `test_feasibility.py` — `test_room_assignment_rejected` | présence/absence de salle par phase |
| 3 | Rôles habilités (president / examiner) | lignes 280–282 (`not eligible as`) | `test_feasibility.py` — `test_role_eligibility` | éligibilité du couple |
| 4 | L'examinateur couvre le domaine de l'étudiant (président exempté) | lignes 283–284 (`does not cover`) | `test_feasibility.py` — `test_examiner_domain` | domaine de l'examinateur |
| 5 | Jurys distincts : président ≠ examiner (pré) ; 3 distincts en finale (encadrant inclus) | lignes 277–279 (`distinct`) | `test_feasibility.py` — `test_jury_distinct` | unicité des participants |
| 6 | Continuité du couple (président, examinateur) entre les 2 phases | lignes 302–305 (`continuity violated`) | `test_feasibility.py` — `test_continuity` | jury par étudiant |
| 7 | Séance dans sa période commune | lignes 274–276 (`outside its common phase period`) | `test_feasibility.py` — `test_common_period` | périodes de `Model` |
| 8 | Disponibilité du jour/créneau de chaque participant ; salle en finale | lignes 285–294 (`unavailable for whole session`) | `test_feasibility.py` — `test_availability` | ensembles `{(day, slot)}` |
| 9 | Chevauchement interdit (étudiant, enseignant présent, salle en finale) ; consécutif OK | lignes 288–294 (`overlap`) | `test_feasibility.py` — `test_overlap` | occupations incrémentales |
| 10 | Plafond journalier enseignant (toutes phases) ; salle (finales seulement) | lignes 306–310 (`daily cap exceeded`) | `test_feasibility.py` — `test_daily_caps` | compteurs journaliers |
| 11 | 1 créneau par séance, [slot, slot+1) ; dernier créneau du jour permise | lignes 258–259 (bornes du jour/créneau) | `test_feasibility.py` — `test_last_slot` | représentation métrique |
| 12 | Périodes communes non vides, uniques, disjointes, ordonnées | lignes 115–129 | `test_model.py` — `test_periods` | lecture de `Model` |
| 13 | Structuration stricte : pas de champ inconnu / manquant ; bool ≠ entier ; `1.0`/`1e0` refusés | lignes 35–97 (Checks) + CLI | fourni + `test_experiment.py` (en-tête CSV) | export v4 |
| 14 | Encadrant = rapporteur, assiste UNICEMENT à la finale, sans habilitation requise | inclut par les lignes 277–279 + absence d'exam | `test_feasibility.py` — `test_supervisor_attendance` | participants de phase |

**Comment utiliser cette matrice :** chaque ligne doit finir par un test qui
passe ET par un point du modèle qui l'applique. Une ligne sans test ni modèle =
trou de conception.

**Comment lire les numéros de ligne :** valables pour la version fournie du
`validator.py` ; si le pack sera rétéléchargé, re-vérifier avant de citer.
