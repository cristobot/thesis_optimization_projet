# Rapport — Planification automatique de soutenances

**Université d'Abomey-Calavi** — **Institut de Formation et de Recherche en Informatique (IFRI)**  
**Filière :** Licence 3 en Intelligence Artificielle (2026–2027)  
**Cours :** Outils de résolution de problèmes d’optimisation — Enseignant : Dr Ing. (MC) Ratheil Houndji  
**Équipe de projet :**
* Jean-Marie (P1 — Intégration, I/O, solveur CLI & reproductibilité)
* Marlène (P2 — Modélisation, contraintes, faisabilité & métriques)
* Jaurès (P3 — Méthode de référence gloutonne)
* Fèmi (P4 — Méthode d'optimisation LNS / recuit simulé)
* Nick (P5 — Expérimentation, validation automatique, analyse & rapport)

---

## 1. Introduction
La planification des soutenances académiques constitue un problème d'ordonnancement sous fortes contraintes combinatoires. Dans le cadre de ce projet (version 4.0), chaque étudiant doit effectuer une pré-soutenance en ligne puis, s'il est admissible, une soutenance finale en présentiel. 

L'objectif premier est de garantir la validité absolue du planning vis-à-vis d'un oracle de référence fourni (`validator.py`). Ensuite, le problème vise à optimiser cinq critères de confort et d'efficacité organisationnelle pour le corps professoral et les étudiants.

---

## 2. Problème et modèle formel *(P2 — Référence : docs/modele.md)*
*Synthèse assurée par P2.*
* **Entités :** Enseignants (avec rôles et domaines habilités, plafonds journaliers), Salles (pour les finales), Étudiants (admissibles ou non à la finale, encadrant assigné, domaine d'étude).
* **Périodes :** Deux horizons temporels disjoints et ordonnés : `predefence_days` strictly < `final_defence_days`.
* **Décisions :** Pour chaque séance, fixer $(jour, créneau, salle, président, examinateur)$.
* **Contrainte d'intégrité de jury :** Le couple $(président, examinateur)$ choisi pour la pré-soutenance d'un étudiant doit être reconduit à l'identique pour sa soutenance finale.

---

## 3. Stratégie multiobjectif *(P4 — Référence : src/objective.py)*
Le sujet définit cinq métriques à minimiser conjointement :
1. $f_1$ (`teacher_presence_days`) : Somme des jours distincts de présence des enseignants.
2. $f_2$ (`teacher_idle_slots`) : Somme des créneaux creux (trous d'inactivité) subis par les enseignants dans une même journée.
3. $f_3$ (`teacher_load_range`) : Écart entre l'enseignant le plus chargé et le moins chargé ($\max - \min$).
4. $f_4$ (`supervisor_group_breaks`) : Ruptures de continuité pour les étudiants d'un même encadrant lors d'une même journée.
5. $f_5$ (`distinct_jury_pairs`) : Nombre total de binômes de jury $(président, examinateur)$ distincts formés.

La fonction de guidage interne repose sur une somme pondérée normalisée par rapport à la solution de référence (glouton), complétée par un départage lexicographique strict sur l'ordre imposé en cas d'égalité de score.

---

## 4. Méthodes de résolution
### 4.1 Méthode de référence gloutonne *(P3 — Référence : src/greedy.py)*
Algorithme constructif déterministe précalculant les couples admissibles par étudiant, ordonnant les étudiants du plus contraint au plus flexible, et plaçant chaque séance au plus tôt dans les plages permises avec un retour-arrière borné.

### 4.2 Méthode d'optimisation LNS *(P4 — Référence : src/local_search.py)*
Recherche à voisinage large (Large Neighborhood Search) avec destruction partielle aléatoire (retrait de 5% à 15% des étudiants) et réparation gloutonne contrainte, pilotée par un mécanisme de recuit simulé sous un budget mural de 60 secondes.

---

## 5. Protocole expérimental *(P5 — Référence : docs/protocole_experimental.md)*

Afin de garantir une comparabilité scientifique irréprochable et l'absence de biais, le protocole expérimental a été strictement normalisé :

1. **Jeu d'essai :** Les 30 instances officielles fournies (`small_01` à `small_10`, `medium_01` à `medium_10`, `large_01` à `large_10`), dont les sommes de contrôle SHA-256 sont vérifiées à chaque run via `data/manifest.json`.
2. **Budget temporel :** **60 secondes de temps mural** par méthode et par instance, chronométrées précisément avec `time.perf_counter()`. Ce budget est dédié exclusivement à la construction et à la recherche (le chargement des fichiers JSON et l'export sur disque sont mesurés hors budget).
3. **Répétitions et graines :**
   * Pour la méthode déterministe (`greedy`) : 1 exécution par instance.
   * Pour la méthode stochastique (`lns`) : 5 exécutions indépendantes avec les graines **0, 1, 2, 3 et 4**, tirées exclusivement via `random.Random(seed)`.
4. **Machine de campagne et isolation des ressources :**
   * Toutes les mesures officielles de la campagne comparative sont réalisées sur une machine unique étiquetée (`Kaminari-Jan`), dont les caractéristiques (CPU, mémoire, système d'exploitation, versions de bibliothèques) sont tracées dans `results/environment/`.
   * Les threads des bibliothèques de calcul numérique sont bridés à 1 (`OMP_NUM_THREADS=1`, `MKL_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1`, `PYTHONHASHSEED=0`).
5. **Transparence et traçabilité :**
   * Toutes les exécutions sont consignées dans `results/runs.csv` selon l'en-tête officiel strict de `templates/resultats.csv`.
   * **Aucun échec n'est dissimulé** : les statuts d'arrêt (`stop_status` : `ok`, `timeout`, `no_solution`, `invalid`, `error`) restent archivés dans les tableaux finaux.
   * Chaque run est adossé à une ligne d'audit dans `results/run_manifest.csv` enregistrant le commit Git, l'identifiant machine, l'empreinte de configuration et l'horodatage.

---

## 6. Résultats expérimentaux *(P5)*

Les résultats sont compilés automatiquement via le script d'analyse `scripts/analyze.py`.

### 6.1 Taux de faisabilité et validité
Le premier indicateur d'efficacité est le pourcentage d'instances pour lesquelles une solution valide (approuvée par `validator.py`) a été découverte dans le temps imparti.

*Tableau 1 : Synthèse du taux de validité par taille d'instance*
| Méthode | Catégorie | Instances testées | Solutions valides | Taux de succès | Médiane temps total (s) |
|:---|:---|:---:|:---:|:---:|:---:|
| **Greedy** | Small | 10 | *Résultats campagne* | *%* | *s* |
| **Greedy** | Medium | 10 | *Résultats campagne* | *%* | *s* |
| **Greedy** | Large | 10 | *Résultats campagne* | *%* | *s* |
| **LNS** | Small | 50 (5 graines) | *Résultats campagne* | *%* | *s* |
| **LNS** | Medium | 50 (5 graines) | *Résultats campagne* | *%* | *s* |
| **LNS** | Large | 50 (5 graines) | *Résultats campagne* | *%* | *s* |

### 6.2 Analyse comparative des 5 métriques
Sur l'ensemble des instances où les deux approches fournissent un planning admissible, nous mesurons l'évolution des cinq métriques (médiane et étendue interquartile).

---

## 7. Analyse, compromis et limites *(P5)*

1. **Compromis entre critères organisationnels :**
   * La minimisation conjointe des jours de présence ($f_1$) et des créneaux d'attente ($f_2$) tend naturellement à concentrer les soutenances sur des journées denses. Cette concentration peut entrer en tension avec l'équilibrage de charge ($f_3$), car les enseignants les plus disponibles ou habilités sur plusieurs domaines sont plus fortement sollicités.
   * Le regroupement des étudiants d'un même encadrant ($f_4$) nécessite de synchroniser les créneaux avec des présidents et examinateurs compatibles, ce qui limite parfois la réduction des binômes de jury distincts ($f_5$).
2. **Coût de calcul et passage à l'échelle :**
   * Le glouton fournit une solution en une fraction de seconde sur les petites instances, mais devient sensible aux blocages sur les configurations fortement saturées en soutenances finales.
   * La LNS tire pleinement parti du budget de 60 secondes pour explorer l'espace des voisinages et améliorer significativement la qualité globale du planning.
3. **Limites méthodologiques :**
   * L'approche métaheuristique ne fournit aucun certificat d'optimalité absolue.
   * Un statut `no_solution` à l'issue des 60 secondes traduit l'échec de la recherche heuristique dans le budget imparti et non une preuve formelle d'irréalisabilité de l'instance.

---

## 8. Reproductibilité *(P1 + P5 — Référence : docs/notice_reproduction.md)*

La reproduction intégrale de nos résultats repose sur des commandes standardisées et automatisées :
1. **Validation unitaire :** `python -m unittest discover -s tests -v`
2. **Exécution instrumentée isolée :** `python scripts/run_one.py --instance data/small_01.json --method greedy`
3. **Campagne complète :** `python scripts/run_campaign.py --config configs/default.json`
4. **Revalidation exhaustive :** `python scripts/validate_all.py`
5. **Génération des statistiques et graphiques :** `python scripts/analyze.py`

---

## 9. Bilan collectif et contributions

* **Jean-Marie (P1) :** Architecture du dépôt, intégration, spécification du contrat d'interfaces, capture de l'environnement matériel (`capture_env.py`), benchmarking PC (`benchmark_pc.py`), CLI d'export conforme.
* **Marlène (P2) :** Modélisation formelle du problème, implémentation des structures de données de l'instance (`model.py`), moteur de faisabilité et d'occupation (`feasibility.py`), réplication exacte des métriques de l'oracle (`metrics.py`).
* **Jaurès (P3) :** Conception et programmation de l'heuristique gloutonne de référence (`greedy.py`), calcul des couples admissibles, ordonnancement dynamique sous contraintes.
* **Fèmi (P4) :** Formalisation de la stratégie multiobjectif (`objective.py`), développement des opérateurs de voisinage et du moteur de recherche LNS avec recuit simulé (`local_search.py`).
* **Nick (P5) :** Développement du pipeline expérimental instrumenté (`experiment.py`), scripts d'automatisation de campagne avec reprise idempotente (`run_campaign.py`, `run_one.py`), contrôle qualité et revalidation de masse (`validate_all.py`), analyse statistique et visualisation (`analyze.py`), rédaction du protocole et co-rédaction du rapport.

---

## Annexes
* **Annexe A :** Matrice de correspondance contraintes / modèle / validateur (`docs/matrice_contraintes.md`).
* **Annexe B :** Notice d'exécution et de reproduction pas-à-pas (`docs/notice_reproduction.md`).
* **Annexe C :** Fiche descriptive de la machine de référence (`results/environment/machine_courante.json`).
