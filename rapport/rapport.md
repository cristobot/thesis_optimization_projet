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

*Tableau 1 : Synthèse du taux de validité par taille d'instance — campagne officielle `campaign-v1` (180 runs, config gelée `configs/final.json`, machine de référence `Kaminari-Jan`)*
| Méthode | Catégorie | Instances testées | Solutions valides | Taux de succès | Médiane temps total (s) |
|:---|:---|:---:|:---:|:---:|:---:|
| **Greedy** | Small | 10 | 10 | **100 %** | 0,011 |
| **Greedy** | Medium | 10 | 10 | **100 %** | 0,070 |
| **Greedy** | Large | 10 | 10 | **100 %** | 0,387 |
| **LNS** | Small | 50 (5 graines) | 50 | **100 %** | 60,002 |
| **LNS** | Medium | 50 (5 graines) | 50 | **100 %** | 60,006 |
| **LNS** | Large | 50 (5 graines) | 50 | **100 %** | 60,017 |

![Taux de validité par méthode et taille d'instance](../results/figures/taux_validite.png)

**Lecture du tableau.** Les 180 runs de la campagne ont abouti avec le statut `ok` (aucun `timeout`, `error`, `invalid` ni `no_solution`) : le **taux de validité est de 100 % pour les deux méthodes, sur les trois tailles**. Le glouton déterministe répond en 11 à 387 ms selon la taille ; la LNS consomme le budget mural complet (~60 s) conformément au protocole, chaque seconde de recherche étant mise à profit pour améliorer le planning. Chaque solution exportée a été **validée par l'oracle `validator.py` avant archivage**, et une revalidation exhaustive indépendante (`scripts/validate_all.py`) a confirmé **211/211 solutions valides avec 0 divergence** entre les métriques de l'oracle et celles de `src/metrics.py` — la chaîne de preuve solution → oracle → CSV → analyse est donc complète.

### 6.2 Analyse comparative des 5 métriques
Sur l'ensemble des instances où les deux approches fournissent un planning admissible (les 30, ici), nous comparons les médianes des cinq métriques par taille (agrégation par run), puis la **comparaison appariée instance par instance** (pour chaque instance : médiane des 5 graines LNS contre l'exécution gloutonne), qui est l'agrégation privilégiée car elle neutralise les différences de difficulté entre instances.

*Tableau 2 : Médianes des 5 métriques par méthode et taille (ordre imposé du sujet, toutes à minimiser)*
| Méthode | Taille | $f_1$ Présence (j) | $f_2$ Attente (créneaux) | $f_3$ Écart charge | $f_4$ Ruptures | $f_5$ Binômes |
|:---|:---|:---:|:---:|:---:|:---:|:---:|
| Greedy | Small | 45,5 | 26,0 | 5,0 | 14,5 | 13,0 |
| **LNS** | Small | **40,0** | **0,0** | **4,0** | **5,0** | **10,0** |
| Greedy | Medium | 121,5 | 79,0 | 7,0 | 46,5 | 33,5 |
| **LNS** | Medium | **101,5** | **7,0** | **5,0** | **23,0** | 37,5 ⚠️ |
| Greedy | Large | 268,5 | 227,5 | 10,0 | 122,5 | 78,5 |
| **LNS** | Large | **253,0** | **38,0** | **8,5** | **80,5** | 99,5 ⚠️ |

*Tableau 3 : Comparaison appariée — réduction médiane (%) par rapport au glouton, calculée instance par instance (30 instances ; négatif = LNS améliore)*
| Critère | Small (10) | Medium (10) | Large (10) | Tous (30) |
|:---|:---:|:---:|:---:|:---:|
| $f_1$ Présence | −15,2 % | −10,7 % | −6,3 % | **−9,5 %** |
| $f_2$ Attente | −100,0 % | −91,5 % | −82,5 % | **−91,1 %** |
| $f_3$ Écart charge | −10,0 % | −15,5 % | −8,4 % | **−11,8 %** |
| $f_4$ Ruptures | −61,8 % | −48,6 % | −36,3 % | **−47,0 %** |
| $f_5$ Binômes | **−19,8 %** | +13,7 % | +28,0 % | **−11,9 %** |

*Tableau 4 : Score pondéré normalisé (poids 0,30/0,30/0,20/0,10/0,10, référence = glouton de l'instance ; score glouton = 1,000 par construction)*
| Taille | LNS — médiane des 5 graines | Gain | LNS — meilleure graine | Gain |
|:---|:---:|:---:|:---:|:---:|
| Small | 0,535 | **−46,5 %** | 0,510 | −49,0 % |
| Medium | 0,610 | **−39,0 %** | 0,586 | −41,4 % |
| Large | 0,696 | **−30,4 %** | 0,682 | −31,8 % |
| **Tous** | **0,616** | **−38,4 %** | **0,590** | **−41,0 %** |

**Lecture des tableaux.** La LNS **gagne sur les 30 instances (30/30)** au score pondéré, sans égalité ni défaite, pour un gain médian de **−38,4 %** (toutes graines) à **−41,0 %** (meilleure graine). Deux critères sont quasi éradiqués : l'**attente des enseignants ($f_2$), divisée par 5 à annulée** (le glouton disperse les séances, la LNS les regroupe), et les **ruptures de groupes ($f_4$), divisées par ~2**. Le seul recul, sur medium et large, concerne les **binômes de jury ($f_5$)** : la LNS y sacrifie volontairement ce critère de poids faible (0,10) pour acheter les gains massifs sur les critères de poids 0,30 — ce compromis est analysé en §7.

---

## 7. Analyse, compromis et limites *(P5)*

1. **Compromis entre critères organisationnels :**
   * La minimisation conjointe des jours de présence ($f_1$) et des créneaux d'attente ($f_2$) tend naturellement à concentrer les soutenances sur des journées denses. Cette concentration peut entrer en tension avec l'équilibrage de charge ($f_3$), car les enseignants les plus disponibles ou habilités sur plusieurs domaines sont plus fortement sollicités.
   * Le regroupement des étudiants d'un même encadrant ($f_4$) nécessite de synchroniser les créneaux avec des présidents et examinateurs compatibles, ce qui limite parfois la réduction des binômes de jury distincts ($f_5$).
   * **Observée sur nos données** : le recul des binômes sur medium (+13,7 %) et large (+28,0 %) est la contrepartie directe des gains sur l'attente (−91,5 % / −82,5 %) et les ruptures (−48,6 % / −36,3 %). Avec sa pondération de 0,10 (contre 0,30 pour $f_2$ et $f_4$), le critère $f_5$ agit de fait comme **variable d'ajustement** de la somme pondérée : à normalisation égale, une réduction relative de l'attente pèse trois fois plus qu'une dégradation identique des binômes. C'est un arbitrage **choisi** (pas un défaut) : une hausse du poids de $f_5$ améliorerait ce critère, mais au prix des gains sur $f_2$/$f_4$. Noter que le bilan global de $f_5$ reste favorable (−11,9 %), porté par le −19,8 % des petites instances.
2. **Coût de calcul et passage à l'échelle :**
   * Le glouton fournit une solution en une fraction de seconde (0,011 à 0,387 s selon la taille — **3 à 4 ordres de grandeur moins cher**), mais son ordre de placement figé laisse sur la table des améliorations structurelles : sur nos 30 instances, il laisse une attente médiane de 26 à 227 créneaux.
   * La LNS tire pleinement parti du budget de 60 secondes pour explorer l'espace des voisinages : le gain au score pondéré **décroît avec la taille** (−46,5 % sur small, −39,0 % sur medium, −30,4 % sur large), ce qui est cohérent — l'espace de recherche croît avec le nombre de décisions, et 60 s fixes y achèvent relativement moins d'itérations. Inversement, la marge absolue restante (38 créneaux d'attente résiduels sur large) y est la plus grande : un budget croissant avec la taille est une piste naturelle.
   * Le rapport médiane/meilleure graine (−38,4 % vs −41,0 %) montre une **variance inter-graines modérée** : la LNS est robuste au tirage aléatoire, l'écart entre les 5 graines étant de quelques points de score. En contexte réel, retenir la meilleure de quelques exécutions (best-of-5) est un mode d'emploi légitime et immédiat.
3. **Limites méthodologiques :**
   * L'approche métaheuristique ne fournit aucun certificat d'optimalité absolue : nos −38 à −41 % mesurent la distance au glouton, pas à l'optimum. **Sonde exacte + campagne comparative (réalisées, étiquetées exploratoires)** : un modèle CP-SAT répliquant exactement l'oracle (`scripts/cpsat_bound.py`, warm-start glouton, 8 threads) a été utilisé de deux façons. (a) **Budget long sur `small_01` (600 s)** : il trouve une solution **valide (oracle + métriques) et dominante** — (32, 0, 2, 0, 7), score officiel **0,4152**, soit 18,3 % de mieux que la meilleure LNS à 60 s (0,4911), sans être dominée par aucune de nos ~30 solutions LNS toutes configurations confondues : la LNS à budget officiel n'est donc **pas optimale** sur les petites instances, l'écart valant au moins 18 % (la borne CP-SAT, trop faible même après 600 s, ne permet pas de situer l'optimum plus précisément — **aucune optimalité prouvée** sur tout le projet). Dans le vocabulaire multiobjectif : la meilleure solution LNS de campagne est **dominée** par ce point exact — un argument pour l'analyse par front de Pareto listée en piste. (b) **Campagne à budget imposé (60 s) sur les 30 instances** : l'exacte ne bat **jamais** la meilleure LNS (0/30 ; 6/30 contre la médiane, toutes sur small), l'écart moyen au score croissant avec la taille : −6,0 % (small), −29,2 % (medium), −30,6 % (large) — sur large, CP-SAT retombe au niveau du glouton (scores 0,95 à 1,00 en 60 s, là où la LNS fait −30 %). De plus, la recherche à 8 workers est **stochastique d'un run à l'autre** : sur `small_01` à budget égal, un run a produit 0,4456, le run de campagne 0,4924. Bilan : à la limite imposée par le sujet, la méta-heuristique est le bon outil sur toutes les tailles ; le solveur exact est un **outil de diagnostic** (il révèle la marge de progression accessible sur les petites instances) et non une méthode de production. Les méthodes officielles restent greedy + LNS ; artefacts dans `results/cpsat/` (solution + validation oracle + résumé par instance), import visualiseur dans `plateforme/`.
   * Un statut `no_solution` à l'issue des 60 secondes traduirait l'échec de la recherche heuristique dans le budget imparti et non une preuve formelle d'irréalisabilité de l'instance. (Sur la campagne officielle, ce cas ne s'est jamais produit : 180 × `ok`.)
   * La comparaison repose sur une machine unique (`Kaminari-Jan`) et un jeu de 30 instances : les pourcentages sont valables pour ce couple jeu d'essai/matériel ; les temps muraux de la LNS dépendent sensiblement du CPU.
   * **Exploration de réglage (réalisée, étiquetée exploratoire)** : une grille de 5 profils hyperparamètres (température initiale de 0,001 à 0,01, fractions de destruction élargies ou plafonnées, mix de voisinages) a été évaluée à 60 s sur `small_01`, `medium_01`, `large_01` (3 graines chacun, `scripts/tune_lns.py`, résultats dans `results/tuning/`). Conclusion : **aucun profil ne domine significativement la configuration officielle**, dont les paramètres correspondent d'ailleurs exactement au meilleur profil de la grille (`tuning-04`). Les écarts médians favorables (≤ 2 %) sont du même ordre que la **variance inter-graines** mesurée à configuration identique (graines 0–4 en campagne vs 100–102 en tuning : médianes différant de ±0,01 de score). Les seuls écarts nets sont des **dégradations** : température trop chaude (T₀ = 0,01 : +6 % sur medium, +4 % sur large) et température trop froide (T₀ = 0,001 : +4 % sur small). Observation pour travaux futurs : la température et le plafond de destruction optimaux semblent **dépendre de la taille** de l'instance (les profils « froids » à destruction plafonnée sont marginalement meilleurs sur large — dans le bruit — mais dégradent nettement les petites).
   * **Sonde de pondération (réalisée, étiquetée exploratoire)** : pour tester directement le compromis décrit au point 1, deux profils déplacent le poids de $f_5$ (0,10 → 0,15 puis 0,20, repris sur $f_3$) et sont évalués à 60 s sur `small_01`, `medium_01`, `large_01` (3 graines ; contrôle = configuration officielle, mêmes instances/graines/budget). Les scores des profils sondés étant calculés avec d'autres poids, la comparaison porte sur le **vecteur des 5 métriques**, puis sur le **score de chaque solution recalculé avec les poids officiels**. Résultat : $f_5$ ne s'améliore que modestement (large : 93 → 88/85, loin des 80 visés) et l'arbitrage se paie non pas sur $f_3$ (stable) mais sur $f_1$ et surtout $f_2$ : l'attente double sur medium (4 → 8/9) et progresse de 35 % sur large (34 → 46), la présence recule de ~10 % sur large. Au score officiel : +0,6 % (small) à +7,5 % (medium). **Décision : pas de re-campagne** — la pondération officielle est confirmée comme meilleur point de compromis. Enseignement principal : la tension structurelle n'est pas $f_3 \leftrightarrow f_5$ mais **continuité de présence ($f_1$/$f_2$) ↔ diversité des jurys ($f_5$)** — concentrer les séances sur peu d'enseignants réduit l'attente mais réutilise les mêmes binômes ; les trois configurations (officielle, +0,15, +0,20) esquissent trois points de cette courbe de compromis.
   * **Pistes non exploitées** (identifiées, hors budget du projet) : opérateur de voisinage dédié à la réutilisation de binômes ; hyperparamètres adaptatifs (dépendant de la taille de l'instance) ; budgets longs et ε-contrainte sur le modèle exact pour obtenir des preuves d'optimalité et un front de Pareto exact ; analyse multiobjectif explicite (NSGA-II) pour exposer l'ensemble des compromis plutôt qu'un seul point choisi a priori par la somme pondérée.

---

## 8. Reproductibilité *(P1 + P5 — Référence : docs/notice_reproduction.md)*

La reproduction intégrale de nos résultats repose sur des commandes standardisées et automatisées :
1. **Validation unitaire :** `python -m unittest discover -s tests -v`
2. **Exécution instrumentée isolée :** `python scripts/run_one.py --instance data/small_01.json --method greedy`
3. **Campagne complète :** `python scripts/run_campaign.py --config configs/final.json` (config gelée, tag `campaign-v1`)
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
* **Annexe D :** Plannings commentés (glouton vs LNS sur `small_01`, `medium_01`, `large_01`, visualisés avec l'outil du chargé) — `rapport/plannings_commentes.md`.
* **Annexe E :** Notice de visualisation pour l'équipe (convertir et charger nos solutions dans l'outil en ligne, pas à pas) — `docs/notice_visualisation.md`.
