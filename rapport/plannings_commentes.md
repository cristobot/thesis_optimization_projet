# Plannings commentés

**Livrable associé au sujet (§117).** Ce document présente, pour trois instances représentatives (une par taille), le planning produit par la méthode de référence gloutonne et par la méthode d'optimisation LNS, avec une lecture guidée : ce que l'on voit, pourquoi, ce que cela vaut et à quel prix.

> 📄 **Procédure complète pour visualiser les solutions chez soi** (conversion, chargement, dépannage) : voir `docs/notice_visualisation.md`.

## Méthode et mode d'emploi

Les plannings sont visualisés avec l'**outil du chargé** (https://ratheil.info/outils/soutenances/), qui traite les fichiers **100 % localement** dans le navigateur (aucun téléversement). Nos fichiers officiels étant au schéma 4.0, ils ont été convertis au schéma 3.0 attendu par l'outil via `scripts/convert_to_visualizer.py` (deux retouches d'emballage : `schema_version` et le champ `capacity: 4` sur chaque salle, absent du modèle v4 et sans contrainte équivalente ; les données passent à l'identique). Sur la plateforme : charger **1) l'instance**, puis **2) la solution** ; régler le filtre **« Journée » sur « Toutes les journées »** pour voir le planning entier.

**Lecture de la frise** : lignes = ressources (enseignants, salles…), colonnes = créneaux ; blocs **verts** = présoutenances (en ligne, sans salle), **violets** = finales (en salle) ; **jaune hachuré** = temps creux d'un enseignant (trou entre sa première et sa dernière séance du jour) ; **gris hachuré** = créneau non disponible ; **rouge** = conflit (aucun sur nos solutions — l'outil affiche « Aucune violation détectée en JavaScript »).

**Règle de priorité** : les chiffres cités proviennent de `results/runs.csv` et ont été validés par l'oracle `validator.py` — **l'oracle fait foi**, pas la lecture à l'œil. De plus, la définition d'agrégation de $f_4$ (« Fragmentation encadreurs ») de l'outil diffère de la nôtre (cumul multi-journées vs par journée) : de légers écarts sur ce critère sont attendus et normaux.

---

## 1. small_01 — petite instance

**Contexte** : 12 étudiants (11 admissibles à la finale), 17 enseignants, 3 salles, horizon 9 jours × 9 créneaux. Présoutenances autorisées les jours 0–3, finales les jours 5–8.

**Tableau 1 — Métriques de l'oracle** *(glouton vs LNS, meilleure graine 4)*

| Métrique (↓ mieux) | Glouton | LNS (s4) | Écart |
|:---|:---:|:---:|:---:|
| $f_1$ Présence enseignants (jours) | 44 | **39** | −11,4 % |
| $f_2$ Attente (créneaux creux) | 28 | **0** | **−100 %** |
| $f_3$ Écart de charge (séances) | 3 | **2** | −33,3 % |
| $f_4$ Ruptures encadrants | 10 | **1** | −90,0 % |
| $f_5$ Binômes distincts | 11 | **9** | −18,2 % |
| Temps de calcul | 0,006 s | 60,0 s (budget) | ×10⁴ |

*Score pondéré normalisé (réf. glouton) : **0,491** — gain **−50,9 %**, la meilleure amélioration relative de la campagne sur cette instance.*

**[INSÉRER CAPTURE 1 — les 5 cartes de métriques, glouton]**
**[INSÉRER CAPTURE 2 — les 5 cartes de métriques, LNS]**
**[INSÉRER CAPTURE 3 — frise « Enseignants », toutes les journées, glouton]**
**[INSÉRER CAPTURE 4 — frise « Enseignants », toutes les journées, LNS]**

**Commentaire.**
- *Ce que l'on voit.* Chez le **glouton** (capture 3), les présoutenances sont étalées sur les jours 0 à 2 et les finales couvrent **les quatre jours** autorisés (7 finales le jour 5, puis 2, 1 et 1) : de nombreuses lignes d'enseignants sont actives sur des journées éparses, et des bandes **jaunes** (temps creux) apparaissent dès qu'un enseignant a deux séances séparées le même jour. Chez la **LNS** (capture 4), la concentration est spectaculaire : **toutes les présoutenances tiennent sur le jour 0**, et les finales tiennent sur **trois jours seulement** (5, 6, 7 — le jour 8 reste vide).
- *Pourquoi.* Le glouton place chaque séance « au plus tôt » dans l'ordre des étudiants les plus contraints, sans vision globale de la densité ; la LNS déplace des groupes entiers de séances (opérateur de relocation, destruction/réparation) tant que le score diminue — regrouper les étudiants d'un même encadrant sur des créneaux contigus réduit à la fois l'attente ($f_2$) et les ruptures ($f_4$).
- *Ce que cela vaut, et à quel prix.* L'attente disparaît totalement (28 → 0) et les ruptures tombent à 1 (10 → 1) : les encadrants viennent sur moins de jours et y passent des journées continues. La contrepartie est le **temps** (60 s contre 6 ms) ; ici même les binômes s'améliorent (11 → 9), car sur une petite instance le regroupement n'exige pas de former de nouveaux jurys.

---

## 2. medium_01 — instance moyenne

**Contexte** : 40 étudiants (37 admissibles), 32 enseignants, 5 salles, horizon 9 jours × 9 créneaux (mêmes périodes).

**Tableau 2 — Métriques de l'oracle** *(glouton vs LNS, graine 0)*

| Métrique (↓ mieux) | Glouton | LNS (s0) | Écart |
|:---|:---:|:---:|:---:|
| $f_1$ Présence enseignants (jours) | 99 | **80** | −19,2 % |
| $f_2$ Attente (créneaux creux) | 69 | **8** | −88,4 % |
| $f_3$ Écart de charge (séances) | 6 | **5** | −16,7 % |
| $f_4$ Ruptures encadrants | 36 | **10** | −72,2 % |
| $f_5$ Binômes distincts | 22 | 24 | +9,1 % |
| Temps de calcul | 0,057 s | 60,0 s (budget) | ×10³ |

*Score pondéré normalisé : **0,581** — gain **−41,9 %**.*

**[INSÉRER CAPTURE 5 — les 5 cartes de métriques, LNS]**
**[INSÉRER CAPTURE 6 — frise « Enseignants », toutes les journées, LNS]**

**Commentaire.**
- *Ce que l'on voit.* Le glouton disperse 37 finales sur les quatre jours de finale (25, 8, 2, 2) avec 69 créneaux creux ; la LNS les tient sur **trois jours** (23, 13, 1 — le jour 7 reste inutilisé) et ramène l'attente à 8 créneaux.
- *Pourquoi.* Avec 37 finales pour 5 salles × 9 créneaux, la pression sur les salles est forte : la LNS arbitre entre densifier chaque journée (moins de présence, moins de creux) et respecter les plafonds quotidiens des enseignants. Elle accepte d'abandonner le jour 7 pour concentrer la charge sur les jours 5 et 6.
- *Ce que cela vaut, et à quel prix.* Première apparition visible du compromis de pondération : les binômes distincts **augmentent** de 22 à 24 (+9,1 %). Pour resserrer les journées, la LNS forme deux jurys supplémentaires (critère $f_5$, poids 0,10) afin d'acheter les gains massifs sur l'attente (−88 %) et les ruptures (−72 %) — un arbitrage volontaire, cohérent avec la somme pondérée retenue (§3 du rapport).

---

## 3. large_01 — grande instance

**Contexte** : 100 étudiants (92 admissibles), 59 enseignants, 8 salles, horizon 10 jours × 9 créneaux. Présoutenances jours 0–3, finales jours 5–9.

**Tableau 3 — Métriques de l'oracle** *(glouton vs LNS, graine 0)*

| Métrique (↓ mieux) | Glouton | LNS (s0) | Écart |
|:---|:---:|:---:|:---:|
| $f_1$ Présence enseignants (jours) | 246 | **221** | −10,2 % |
| $f_2$ Attente (créneaux creux) | 224 | **38** | −83,0 % |
| $f_3$ Écart de charge (séances) | 8 | **7** | −12,5 % |
| $f_4$ Ruptures encadrants | 108 | **68** | −37,0 % |
| $f_5$ Binômes distincts | 81 | 92 | +13,6 % |
| Temps de calcul | 0,256 s | 60,0 s (budget) | ×10² |

*Score pondéré normalisé : **0,672** — gain **−32,8 %**.*

**[INSÉRER CAPTURE 7 — les 5 cartes de métriques, LNS]**
**[INSÉRER CAPTURE 8 — frise « Enseignants », toutes les journées, LNS]**

**Commentaire.**
- *Ce que l'on voit.* Avec 92 finales et 100 présoutenances, la LNS ne peut plus tout regrouper : elle utilise **les cinq jours de finale** (40, 34, 10, 5, 3) comme le glouton. La différence se lit ailleurs : les bandes **jaunes** (temps creux) s'effondrent (224 → 38 créneaux) et les journées d'enseignants deviennent denses et continues.
- *Pourquoi.* Sur les grandes instances, l'espace de recherche croît avec le nombre de décisions et le budget fixe de 60 s n'achève relativement moins d'itérations — le gain au score décroît avec la taille (−50,9 % → −32,8 % sur ces trois instances, tendance cohérente avec la campagne complète, §6.2 du rapport). La LNS concentre donc ses déplacements là où le signal pondéré est le plus fort : l'attente ($f_2$, poids 0,30) et les ruptures ($f_4$, poids 0,10) plutôt que la présence pure.
- *Ce que cela vaut, et à quel prix.* Compromis le plus net de la série : binômes +13,6 % (81 → 92). C'est la variable d'ajustement assumée du modèle ; une ré-pondération (ex. $f_5$ à 0,15) réduiretrait ce recul, au prix d'une partie des gains sur $f_2$/$f_4$ (pistes §7 du rapport). Une marge d'amélioration subsiste aussi (38 créneaux creux résiduels) : un budget croissant avec la taille est une piste naturelle.

---

## Synthèse

| Instance | Attente $f_2$ | Ruptures $f_4$ | Présence $f_1$ | Binômes $f_5$ | Score (réf. glouton) |
|:---|:---:|:---:|:---:|:---:|:---:|
| small_01 | −100 % | −90 % | −11,4 % | **−18,2 %** | −50,9 % |
| medium_01 | −88 % | −72 % | −19,2 % | +9,1 % | −41,9 % |
| large_01 | −83 % | −37 % | −10,2 % | +13,6 % | −32,8 % |

La comparaison visuelle confirme et rend tangible le résultat statistique du §6.2 : la LNS **transforme des journées éclatées en journées denses** (temps creux quasi éradiqués), ce qui se traduit pour le personnel par moins de jours de déplacement et des demi-journées complètes au lieu de créneaux isolés. Le prix — des jurys plus variés sur les instances moyennes et grandes, et un budget de calcul de 60 s — est un arbitrage de pondération et de coût explicite, assumé et documenté au §7 du rapport.
