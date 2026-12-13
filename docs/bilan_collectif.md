# Bilan collectif — Groupe 7

Projet *Planification automatique de soutenances* (v4.0), cours *Outils de résolution de problèmes
d'optimisation*, IFRI, Université d'Abomey-Calavi, L3 Intelligence Artificielle, 2026-2027.

## 1. Organisation

Le travail a été découpé en cinq rôles. Chacun possédait ses fichiers et travaillait sur sa branche
Git. Les signatures entre modules étaient figées au démarrage, et les décisions sont datées dans
`docs/journal_decisions.md`. L'intégration se faisait sur `main`, et la configuration a été gelée
avant la campagne officielle (tag `campaign-v1`, commit `17bdad9`, 14/11/2026).

## 2. Répartition des contributions

| Rôle | Membre | Part | Contributions | Fichiers principaux |
|---|---|---|---|---|
| P1 — Intégration et reproductibilité | AHOUANDJINOU Jean-Marie | 20 % | Architecture du dépôt, contrat d'interfaces, intégration des branches, capture de l'environnement, export, gel de la configuration, exécution de la campagne officielle sur sa machine (Kaminari-Jan). Explorations : CP-SAT seul (60 s sur 30 instances et 600 s sur `small_01`), sondes de poids sur f5, front de Pareto, convertisseur vers le visualiseur, plannings commentés | `src/io.py`, `src/export.py`, `src/solve.py`, `scripts/capture_env.py`, `scripts/benchmark_pc.py`, `scripts/cpsat_bound.py`, `scripts/convert_to_visualizer.py`, `configs/final.json`, `docs/journal_decisions.md`, `rapport/plannings_commentes.md` |
| P2 — Modélisation, contraintes, métriques | KOUDERIN Marlène | 20 % | Modèle formel, moteur de faisabilité, matrice des contraintes, réplication des cinq métriques de l'oracle, tests unitaires et comparaison avec le validateur | `src/model.py`, `src/feasibility.py`, `src/metrics.py`, `docs/modele.md`, `docs/matrice_contraintes.md`, `tests/test_model.py`, `tests/test_feasibility.py`, `tests/test_metrics.py` |
| P3 — Méthode de référence | OKPEICHA Jaurès | 20 % | Glouton déterministe : couples de jury admissibles, ordre « plus contraint d'abord », placement au plus tôt, retour arrière borné et redémarrages | `src/greedy.py`, `tests/test_greedy.py` |
| P4 — Optimisation | SANYA Fèmi | 20 % | Stratégie multiobjectif (normalisation, poids, départage lexicographique), opérateurs et moteur LNS avec recuit simulé, réglage des paramètres, étude de sensibilité aux poids, hybridation LNS + CP-SAT. Préparation finale du dépôt de remise (branche `livrables`) | `src/objective.py`, `src/local_search.py`, `src/cpsat.py`, `configs/tuning.json`, `configs/sensitivity/`, `scripts/run_sensitivity.py`, `scripts/run_hybrid.py`, `scripts/stats_tests.py`, `tests/test_objective.py`, `tests/test_local_search.py` |
| P5 — Expérimentation et analyse | HOUAGA Primel | 20 % | Pipeline expérimental (exécution, `runs.csv`, manifeste de traçabilité), revalidation automatique, analyse et figures, protocole expérimental, co-rédaction | `src/experiment.py`, `scripts/run_one.py`, `scripts/run_campaign.py`, `scripts/validate_all.py`, `scripts/analyze.py`, `docs/protocole_experimental.md` |

Le groupe estime que chacun des cinq membres a contribué à part égale, soit 20 % du travail.

Rédaction :

- **Rapport** : premier brouillon et structure par HOUAGA Primel (12/11) ; résultats et analyse (sections 6 et 7) et plannings commentés par AHOUANDJINOU Jean-Marie (15 au 17/11) ; rédaction et mise en forme de la version finale (PDF) par SANYA Fèmi.
- **Support de restitution** : brouillon puis version finale (`livrables/4_Support_de_restitution.pdf`) par HOUAGA Primel.

Les commits de chaque membre sont visibles sur GitHub (`cristobot/thesis_optimization_projet`), sur
les branches `Jean-Marie`, `Marlène`, `Jaurès`, `Femi`, `Primel` et `main`. Le nombre de commits ne
reflète pas le volume de travail : P1 intégrait les contributions des autres sur `main`.

## 3. Aides utilisées

### Assistants IA

Tous les membres du groupe ont utilisé **opencode** et **Claude** (Claude Code et Claude.ai,
Anthropic) comme assistants de programmation et de rédaction : génération et relecture de code,
écriture de tests, aide à la rédaction et à la mise en forme des documents.

Garde-fous appliqués :

- toute solution annoncée valide a été recontrôlée par l'oracle `validator.py` fourni, et les
  métriques rapportées sont celles du validateur ;
- le moteur de faisabilité et les métriques internes sont testés contre l'oracle (179 tests,
  dont un test par fuzzing sur 480 mutations) ;
- les chiffres du rapport ont été recalculés à partir des fichiers de résultats par des scripts
  conservés dans le dépôt (`scripts/analyze.py`, `scripts/stats_tests.py`, `scripts/compare_hybrid.py`).

Les choix de modélisation, de méthode et d'interprétation, ainsi que la responsabilité des résultats,
restent ceux du groupe.

### Ressources fournies par le cours

- Sujet, instances synthétiques, schémas JSON, oracle `validator.py` et visualiseur v4.0 fournis par
  le chargé de cours (Dr Ing. (MC) Houndji Vinasetan Ratheil).
- Visualiseur en ligne `https://ratheil.info/outils/soutenances/`, utilisé pour les plannings
  commentés.
- Travail de Jean Eudes sur la composition et la planification des jurys, qui pose la
  problématique du projet.

## 4. Outils et bibliothèques

| Outil | Version | Usage |
|---|---|---|
| Python | 3.11.8 | Langage de tout le projet |
| NumPy | 2.4.6 | Structures numériques |
| pandas | 3.0.6 | Analyse des résultats |
| Matplotlib | 3.11.2 | Figures |
| SciPy | 1.17.1 | Tests des signes et de Wilcoxon |
| Google OR-Tools (CP-SAT) | 9.15.6755 | Explorations CP-SAT et hybride uniquement |
| Git et GitHub | — | Gestion de versions et intégration |
| PyMuPDF | 1.26.4 | Production des PDF des livrables 3 et 5, numérotation des slides |

Le validateur fourni n'utilise que la bibliothèque standard. Le glouton et la LNS n'utilisent aucun
solveur externe : ce sont nos implémentations.

## 5. Références

1. V. R. Houndji. *Planification automatique de soutenances — outils v4.0* (validator.py, instances
   synthétiques). Support de projet, IFRI, Université d'Abomey-Calavi, 2026.
2. S. Kirkpatrick, C. D. Gelatt, M. P. Vecchi. Optimization by simulated annealing. *Science*,
   220(4598) : 671–680, 1983.
3. N. Metropolis, A. W. Rosenbluth, M. N. Rosenbluth, A. H. Teller, E. Teller. Equation of state
   calculations by fast computing machines. *The Journal of Chemical Physics*, 21(6) : 1087–1092, 1953.
4. P. Shaw. Using constraint programming and local search methods to solve vehicle routing problems.
   *Principles and Practice of Constraint Programming – CP98*, LNCS 1520, p. 417–431. Springer, 1998.
5. S. Ropke, D. Pisinger. An adaptive large neighborhood search heuristic for the pickup and delivery
   problem with time windows. *Transportation Science*, 40(4) : 455–472, 2006.
6. D. Pisinger, S. Ropke. Large neighborhood search. In M. Gendreau, J.-Y. Potvin (éd.), *Handbook of
   Metaheuristics*, 2e éd., p. 399–419. Springer, 2010.
7. F. Wilcoxon. Individual comparisons by ranking methods. *Biometrics Bulletin*, 1(6) : 80–83, 1945.
8. L. Perron, F. Didier. CP-SAT. Google OR-Tools, version 9.15,
   `https://developers.google.com/optimization/`.
9. C. R. Harris et al. Array programming with NumPy. *Nature*, 585 : 357–362, 2020.
10. P. Virtanen et al. SciPy 1.0: fundamental algorithms for scientific computing in Python.
    *Nature Methods*, 17 : 261–272, 2020.
11. W. McKinney. Data structures for statistical computing in Python. *Proceedings of the 9th Python
    in Science Conference*, p. 56–61, 2010.
12. J. D. Hunter. Matplotlib: a 2D graphics environment. *Computing in Science & Engineering*,
    9(3) : 90–95, 2007.
