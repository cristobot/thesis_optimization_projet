# Matrice des contraintes (P2)

Chaque contrainte impérative du sujet est reliée à son code de violation
(`feasibility.session_violations` / `check_solution`) et au test qui la vérifie.
Fichiers de tests : `TF` = `tests/test_feasibility.py`, `TM` = `tests/test_model.py`.

| # | Contrainte du sujet | Code de violation | Où | Test |
|---|---|---|---|---|
| 1 | Une pré-soutenance par étudiant ; une finale seulement si éligible ; aucun doublon | `coverage`, `duplicate_session`, `not_eligible_final` | `check_solution`, `session_violations` | `test_duplicate_session`, `test_final_not_eligible`, `test_missing_session_is_coverage_error`, `test_extra_final_is_coverage_error`, `test_empty_solution_covers_everything` |
| 2 | Président habilité à présider | `role_president` | `session_violations` ; filtré à la source dans `Model.jury_candidates` | `test_role_incompatible`, `TM.test_jury_candidates_roles_and_domain` |
| 3 | Examinateur habilité à examiner | `role_examiner` | idem | `test_role_incompatible`, `TM.test_president_only_cannot_examine` |
| 4 | Examinateur couvre le domaine de l'étudiant (le président non) | `domain` | idem | `test_domain_incorrect` |
| 5 | Pré-soutenance : président ≠ examinateur | `jury_not_distinct` | `session_violations` | `test_same_president_and_examiner_forbidden` |
| 6 | Finale : président, examinateur, encadrant (rapporteur) tous distincts | `jury_not_distinct` | `session_violations` (participants) | `test_supervisor_cannot_be_in_final_jury`, `TM.test_eligible_student_excludes_supervisor` |
| 7 | Étudiant non éligible : l'encadrant peut être président/examinateur en pré-soutenance | (aucune violation) | `Model.jury_candidates` | `test_supervisor_may_be_in_predefence_jury_if_not_eligible`, `TM.test_non_eligible_student_may_have_supervisor_in_jury` |
| 8 | Une séance = un créneau, dans l'horizon (jour et créneau entiers) | `range`, `structure`, `unknown_id`, `phase` | `_structure_errors` | `test_structure_errors` |
| 9 | Disponibilité de l'étudiant | `unavailable_student` | `session_violations` | `test_student_unavailable`, `TM.test_student_unavailability_removes_slot` |
| 10 | Disponibilité de chaque enseignant présent, dans les deux phases (encadrant compris en finale) | `unavailable_teacher` | idem | `test_teacher_unavailable`, `test_supervisor_availability_required_in_final` |
| 11 | Disponibilité de la salle (finale) | `unavailable_room` | idem | `test_room_unavailable` |
| 12 | Pas de chevauchement d'un enseignant présent (séances consécutives permises) | `overlap_teacher` | idem + `State.teacher_occ` | `test_overlap_teacher`, `test_consecutive_sessions_allowed` |
| 13 | Pas de chevauchement de salle (finales) | `overlap_room` | idem + `State.room_occ` | `test_overlap_room` |
| 14 | Pas de chevauchement d'étudiant | automatique (périodes disjointes) + `duplicate_session` | — | `test_duplicate_session` |
| 15 | Plafond journalier d'un enseignant, toutes phases confondues | `cap_teacher` | idem + `State.teacher_day` | `test_teacher_daily_cap` |
| 16 | Plafond journalier d'une salle (finales uniquement) | `cap_room` | idem + `State.room_day` | `test_room_daily_cap` |
| 17 | Pré-soutenance sans salle ; finale avec salle existante | `room_on_predefence`, `room_missing` | `_structure_errors` | `test_room_on_predefence_forbidden`, `test_final_requires_room` |
| 18 | Jour dans la période de la phase | `day_outside_period` | `session_violations` | `test_day_outside_period` |
| 19 | Continuité : même président et même examinateur dans les deux phases (rôles non interchangeables) | `continuity` | `session_violations` (dans les deux sens) | `test_continuity_break`, `test_continuity_checked_in_both_directions` |
| 20 | Version du schéma et identifiant d'instance | `schema_version`, `instance_id` | `check_solution` | `test_wrong_instance_id_and_version` |

## Verdict identique à celui du validateur

`TestFuzzAgainstValidator` part de solutions valides construites sur 12 instances synthétiques,
leur applique 480 mutations aléatoires (jour, créneau, salle, président, examinateur, phase,
étudiant, suppression, doublon) et exige que `check_solution` et `validator.validate_solution`
rendent le même verdict valide / invalide.

## Critères (5) : vérification

| Critère | Tests |
|---|---|
| `teacher_presence_days` | `test_presence_counts_each_teacher_each_day_once`, `test_final_counts_supervisor_as_present` |
| `teacher_idle_slots` | `test_idle_slots_example`, `test_single_session_day_has_no_idle` |
| `teacher_load_range` (enseignants inutilisés inclus) | `test_load_range_includes_unused_teachers` |
| `supervisor_group_breaks` | `test_group_breaks_online_example`, `test_group_breaks_final_contiguity` |
| `distinct_jury_pairs` | `test_distinct_pairs_ordered_and_predefence_only` |
| Égalité avec le validateur (recalcul complet et incrémental) | `test_full_equality_on_valid_solutions`, `test_tracker_follows_random_add_remove_sequence` |
