# Carte des explorations — une page pour tout comprendre

Le projet a **une partie officielle, gelée et rendue**, et des **explorations** qui ont servi à prendre
des décisions *chiffrées*. Rien de ce qui suit ne modifie l'officiel ; tout est archivé comme preuve.

---

## 1. L'officiel (gelé, tag `campaign-v1`)

| Méthode | Description | Résultat |
|---|---|---|
| **Greedy** | heuristique constructive à 2 niveaux | référence = score 1,0 ; 0,01–0,39 s ; attente médiane résiduelle 26–227 créneaux |
| **Greedy + LNS** | destruction/réparation + recuit simulé, 5 voisinages, 60 s, 5 graines | **−38,4 % en médiane, −41,0 % en best** vs greedy (small −46,5 %, medium −39,0 %, large −30,4 %) ; 180/180 validés oracle |

Fichiers : `results/runs.csv`, `configs/final.json` (poids 0,30/0,30/0,20/0,10/0,10).

## 2. Les sondes « doit-on changer quelque chose ? » — toutes : NON, preuves à l'appui

Toutes exécutées via `scripts/tune_lns.py`, archivées dans `results/tuning/`,
décrites dans `configs/tuning.json` (`result_summary` de chaque profil).

| Profil(s) | Question testée | Résultat | Décision |
|---|---|---|---|
| `tuning-03`…`tuning-07` | d'autres hyperparamètres (température, destruction) font-ils mieux ? | aucun ne domine l'officiel ; seules des dégradations nettes (T₀ chaude +6 % medium, froide +4 % small) | config officielle confirmée (= `tuning-04`) |
| `probe-w15`, `probe-w20` | augmenter le poids des binômes (f5 : 0,10 → 0,15/0,20) corrige-t-il le recul de f5 ? | f5 s'améliore peu (large 93 → 88/85) et se paie sur f1/f2 ; score officiel +0,6 % à +7,5 % pire | **NO-GO campaign-v2** ; vraie tension découverte : f1/f2 ↔ f5 |
| `probe-pareto-a/b/c` | le balayage de poids (front de Pareto approché, axe f2/f5) atteint-il de meilleurs compromis ? | aucun point non-dominé ; la LNS reste dans un couloir étroit (attente 0-4, présence 35-39) ; front de toutes les solutions small_01 = **1 seul point** | poids officiels confirmés ; réponse au jury « pourquoi pas Pareto ? » |
| LNS à 600 s (Phase 0) | la LNS est-elle limitée par le budget ou la méthode ? | 0,5105 à 600 s vs 0,4952 à 60 s : **pas mieux** | **la limite est la méthode** → opérateur supplémentaire abandonné avant codage |

(`tuning-01`/`tuning-02` : profils préparatoires de la grille, non évalués en campagne.)

## 3. La 3ᵉ méthode : CP-SAT (solveur exact, exploratoire — jamais officiel)

Modèle : `scripts/cpsat_bound.py` (réplique exacte de l'oracle, warm-start glouton, 8 threads).
Artefacts : `results/cpsat/` (solution + validation oracle + résumé par instance) ; import visualiseur : `plateforme/`.

| Run | Budget | Résultat | Lecture |
|---|---|---|---|
| `small_01` | 600 s | **0,4152** (32, 0, 2, 0, 7) — domine toutes les solutions LNS | marge de progression ≥ 18 % sur small, inaccessible à la LNS même à 600 s |
| `small_01` | 60 s (sonde) | 0,4456 — mais le run de campagne a donné 0,4924 au même budget | recherche 8-workers **stochastique** d'un run à l'autre |
| **Campagne 30 instances** | 60 s | **0 victoire sur 30** vs meilleure LNS ; écart moyen −6 % (small), −29 % (medium), −31 % (large) ; sur large ≈ niveau greedy (0,95–1,00) ; 0 optimalité prouvée | à budget imposé, **la méta-heuristique gagne partout** : justification a contrario du choix officiel ; le solveur = outil de diagnostic |

## 4. Ce qui n'a PAS été testé (documenté comme pistes §7)

- **NSGA-II** (Pareto a posteriori complet) : rend une famille de plannings, le livrable exige UN planning ; no-go à J-1.
- **ε-contrainte** (front exact via CP-SAT) : coût ~1 h de code, priorité aux livrables.

---

**En une phrase** : chaque essai est soit un gain intégré (la LNS elle-même), soit un no-go prouvé
(tuning, pondération, budget, opérateur, solveur exact à budget imposé) — le journal complet des
décisions est dans `docs/journal_decisions.md`.
