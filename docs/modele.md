# Modèle du problème (P2)

**Statut :** squelette v0 — à compléter par P2 (J1→J2), relu contre `validator.py`.

## 1. Données d'une instance v4.0

| Champs | Rôle | Type |
|---|---|---|
| `days`, `slots_per_day` | horizon : jours 0..days−1 ; créneaux 0..slots_per_day−1 | entiers ≥ 1 |
| `predefence_days`, `final_defence_days` | périodes communes, non vides, disjoints, ordonnées (max pré < min finale) | tableaux d'entiers |
| `domains` | domaines scientifiques | chaînes |
| `teachers[]` | id, `domains[]`, `eligible_roles[]` ⊆ {president, examiner}, `max_sessions_per_day`, `availability` | |
| `rooms[]` | id, `max_sessions_per_day`, `availability` (finale seulement) | |
| `students[]` | id, `domain`, `supervisor_id` (encadrant = rapporteur), `eligible_final`, `availability` | |

`availability` = liste de blocs `{day, slots[]}` ; jour/créneau absent = indisponible.

## 2. Décisions (variables)

Par étudiant `s` :

- le couple de jury ordonné `(president_id[s], examiner_id[s])` ;
- pour chaque séance (s, φ), φ ∈ {predefence, final si admissible} :
  `(day[s, φ]`, `slot[s, φ])` + `room_id[s, final]` (finale uniquement).

Le couple de jury est choisi UN SEUL FOIS et réutilisé aux deux phases
(continuité hard, cf. §3). L'encadrant est une donnée, pas une décision : il
assiste UNIQUEMENT à la finale (rapporteur), sans aucune habilitation
supplémentaire ni obligation de domaine.

## 3. Contraintes impératives (liste de complétude)

1. exactement une pré-soutenance par étudiant ; exactement une finale ssi
   `eligible_final=true`, aucune sinon (aucun doublon, aucun étudiant oublié) ;
2. rôle : president habilité "president", examiner habilité "examiner" ;
3. domaine : examiner ∈ domaines de l'étudiant ; président sans contrainte de domaine ;
4. distinctness : président ≠ examiner (les 2 phases) ; en finale, les 3
   enseignants sont distincts (encadrant inclus) ;
5. continuité : même couple président/examinateur dans les 2 phases ;
6. périodes : pré ∈ predefence_days ; finale ∈ final_defence_days ;
7. 1 créneau par séance, pour les deux phases, [slot, slot+1) ;
8. disponibilité du jour/créneau pour chaque participant (les 2 phases) +
   la salle en finale ; pas de disponibilité de salle en pré-soutenance ;
9. non-chevauchement par étudiant, par enseignant PRESENT (les 2 phases) et
   par salle (finale) ; deux séances consécutives ne se chevauchent pas ;
10. plafonds journaliers : enseignant (toutes phases), salle (finales seulement).

## 4. Stratégie multiobjectif (à justifier — P2 + équipe)

Les 5 critères (toujours dans cet ordre) : `teacher_presence_days`,
`teacher_idle_slots`, `teacher_load_range`, `supervisor_group_breaks`,
`distinct_jury_pairs`.

Approche : recherche guidée par une **somme pondérée normalisée** (poids
explicites dans `configs/default.json`, normalisation `critère /
max(1, valeur_glouton)`), **départage lexicographique** à score égal, et
présentation du **vecteur complet** dans tous les résultats. La pénalité
d'infaisabilité est interne à la recherche ; seules des solutions valides sont
exportées. Sensibilité : 2–3 jeux de poids (`configs/tuning.json`), comparés en
annexe si le temps le permet.

## 5. Taille et complexité

- petites : 23–38 séances ; moyennes : 77–107 ; grandes : 192–252 séances,
  55–63 enseignants, 7–8 salles — permettant de justifier le choix d'une
  métaheuristique avec structures incrémentales et un budget de 60 s.
- difficultés combinatoires : couplage jury/horloge (couple choisi une fois,
  posé deux fois), plusieurs disponibilités (~0.66 par densité) et plafonds
  journaliers rendent le placement au plus tôt insuffisant seul.

## 6. Lien avec le code

- Contraintes → `src/feasibility.py` (états + vérifications rapides).
- Métriques → `src/metrics.py` (égalité stricte avec le validateur).
- Décisions → `src/greedy.py` (référence) et `src/local_search.py` (optimisation).
