# Soutenance — Planification automatique de soutenances (v4.0)

**Institut de Formation et de Recherche en Informatique (IFRI) — Université d'Abomey-Calavi**  
**Cours :** Outils de résolution de problèmes d’optimisation (2026–2027) — Dr Ing. (MC) Ratheil Houndji  
**Équipe L3 Intelligence Artificielle :**
* Jean-Marie (P1 — Chef de projet, intégration & reproductibilité)
* Marlène (P2 — Modélisation, contraintes & faisabilité)
* Jaurès (P3 — Méthode de référence gloutonne)
* Fèmi (P4 — Optimisation LNS & recuit simulé)
* Nick (P5 — Expérimentation, analyse & rapport)

---

## Slide 1 : Titre et Organisation du projet

* **Problème :** Ordonnancement automatique de jurys de soutenances académiques en deux phases (pré-soutenances en ligne et soutenances finales en salle).
* **Défi :** Respecter l'ensemble des contraintes dures métier (disponibilités, habilitations, plafonds journaliers, continuités) et minimiser conjointement 5 critères de qualité organisationnelle.
* **Notre méthodologie de travail :**
  * Approche modulaire stricte : un responsable par domaine (P1 à P5).
  * L'oracle officiel `validator.py` comme arbitre unique et absolu de validité.
  * Pipeline expérimental automatisé, reproductible et idempotent.

---

## Slide 2 : Le problème en synthèse

* **Deux phases séquentielles obligatoires :**
  1. *Pré-soutenance :* 100% en ligne (`room_id = null`), 1 séance par étudiant, jury = président + examinateur.
  2. *Soutenance finale :* En présentiel (salle requise), réservée aux étudiants admissibles (`eligible_final`), jury = président + examinateur + encadrant (tous distincts).
* **Contrainte de continuité forte :** Le binôme (président, examinateur) assigné à un étudiant doit rester strictement identique entre la pré-soutenance et la finale.
* **Les 5 critères officiels à minimiser (ordre hiérarchique) :**
  1. `teacher_presence_days` : Nombre total de jours de mobilisation des enseignants.
  2. `teacher_idle_slots` : Nombre de créneaux d'attente (trous) dans la journée d'un enseignant.
  3. `teacher_load_range` : Écart de charge ($\max - \min$) entre enseignants.
  4. `supervisor_group_breaks` : Ruptures de continuité pour les étudiants d'un même encadrant.
  5. `distinct_jury_pairs` : Nombre total de binômes de jury distincts formés.

---

## Slide 3 : Modélisation et Faisabilité (P2)

* **Structures indexées immuables (`src/model.py`) :**
  * Domaines, plages de dates disjointes (`predefence_days` < `final_defence_days`), capacités et disponibilités.
* **Moteur d'occupation incrémental (`src/feasibility.py`) :**
  * État maintenu par ensembles d'intervalles occupés : `busy[kind][id][day] = {slots}`.
  * Détection rapide sans instanciation de conflits de créneaux, dépassements de plafonds journaliers ou incompatibilités de domaine.
* **Concordance métrique :** Vérification par test unitaire de l'égalité stricte des 5 métriques internes avec l'oracle.

---

## Slide 4 : Méthode de référence gloutonne (P3)

* **Principe déterministe et explicable :**
  1. *Précalcul des couples admissibles :* Tous les binômes valides par étudiant sont précalculés (garantie de continuité).
  2. *Ordonnancement « plus contraint d'abord » :* Tri des étudiants selon la rareté des couples admissibles et leurs disponibilités.
  3. *Placement au plus tôt :* Exploration chronologique des jours et créneaux faisables.
  4. *Repli borné (backtracking limité) :* Nombre d'essais plafonné par étudiant pour garantir une terminaison rapide.
* **Rôle :** Sert de ligne de base (*baseline*) comparative pour l'optimisation.

---

## Slide 5 : Méthode d'optimisation LNS / Recuit simulé (P4)

* **Approche : Large Neighborhood Search (LNS)**
  * Exploite la structure combinatoire du problème : destruction partielle et réparation constructive.
  * *Opérateur Destroy :* Retrait aléatoire d'un sous-ensemble d'étudiants (5% à 15%).
  * *Opérateur Repair :* Réinsertion via la logique gloutonne contrainte.
* **Fonction objectif :** Somme pondérée normalisée par rapport à la solution de référence :
  $$\text{Score} = \sum_{k=1}^5 w_k \cdot \frac{\text{valeur}_k}{\text{référence}_k}$$
* **Départage lexicographique :** En cas d'égalité de score, départage strict dans l'ordre officiel des 5 critères.
* **Garantie :** Seule la meilleure solution valide trouvée est conservée et exportée. Arrêt strict au budget de 60 secondes.

---

## Slide 6 : Protocole expérimental et Automatisation (P5)

* **Cadre d'expérimentation standardisé :**
  * 30 instances officielles du benchmark (`small_01..10`, `medium_01..10`, `large_01..10`).
  * Budget strict de **60 secondes murales** par méthode et par instance.
  * Déterministe pour le glouton (1 run), 5 graines stochastiques pour la LNS (0, 1, 2, 3, 4).
* **Traçabilité totale :**
  * `results/runs.csv` : En-tête conforme, aucun échec n'est masqué (`stop_status`).
  * `results/run_manifest.csv` : Machine, commit Git, hachage de la configuration et horodatage ISO.
  * `scripts/run_campaign.py` : Reprise idempotente automatique en cas d'interruption.

---

## Slide 7 : Analyse des résultats et Performances (P5)

* **Taux de validité par taille d'instance :**
  * Comparaison du pourcentage d'instances résolues avec succès selon la taille (Small, Medium, Large).
* **Gain relatif sur les 5 critères :**
  * Analyse des compromis (ex : réduction des jours de présence et des créneaux creux au détriment potentiel de l'écart de charge).
* **Temps de résolution :**
  * Distribution des temps de calcul pour atteindre la première solution faisable vs solution finale.

---

## Slide 8 : Deux plannings commentés

* **Cas d'étude comparatif :**
  * Confrontation sur une même instance entre la solution de référence (Glouton) et la solution optimisée (LNS).
* **Ce qui change concrètement sur le terrain :**
  * Regroupement visible des soutenances d'un même encadrant (diminution des `supervisor_group_breaks`).
  * Élimination des heures creuses isolées pour les enseignants (diminution des `teacher_idle_slots`).
  * Compactage du calendrier (réduction des `teacher_presence_days`).

---

## Slide 9 : Limites, Bilan et Reproductibilité

* **Limites identifiées :**
  * Absence de garantie d'optimalité absolue (métaheuristique vs solveur exact).
  * Sensibilité de la phase de destruction sur les très grandes instances très contraintes.
* **Bilan des contributions :**
  * Respect rigoureux du contrat d'interfaces entre membres.
  * Zéro divergence observée avec le validateur officiel.
* **Reproduction en 1 ligne :**
  ```sh
  python scripts/run_campaign.py && python scripts/validate_all.py && python scripts/analyze.py
  ```
