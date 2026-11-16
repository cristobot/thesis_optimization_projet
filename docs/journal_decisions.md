# Journal des décisions et blocages

Format : date — AUTEUR — décision/blocage — raison — impact. Arrivée d'un
registre chronologique, sans suppression (on retire rien, on complète).

---

## 2026-11-09 — Équipe

- **DÉCISION** : méthode d'optimisation principale = LNS / recuit simulé avec
  réparation gloutonne. **Raison** : délai < 1 semaine, contrainte 60s, faisabilité
  mieux maîtrisée que par voisinages penalisés ; le glouton P3 est réutilisé tel
  quel. CP-SAT gardé en option « go/no-go » (prototype petit instance), pas en base.
- **DÉCISION** : stratégie multiobjectif = somme pondérée normalisée pour la
  recherche + départage lexicographique + vecteur complet affiché. **Poids v0** :
  0.30 / 0.30 / 0.20 / 0.10 / 0.10 (présence, attente, écart, groupes, couples),
  figés dans `configs/default.json`, sensibilité en `configs/tuning.json`.
- **DÉCISION** : arborescence et répartition P1–P5 comme définies dans `Plan.md` ;
  contrat d'interfaces figé dans `docs/interfaces.md`.
- **BLOQUEUR levé** : `docs/`, `.gitignore`, stubs de `src/scripts/configs`,
  `requirements` — générés aujourd'hui ; le baseline git à suivre (P1).
- **NOTE** : le pack étudiant NE contient pas `visualiseur.html` alors que le
  README fourni le mentionne — demander au chargé du cours ; sinon le noter
  comme limite et prévoir des plannings commentés.

## 2026-11-09 — J.-M. Ahouandjinou (P1) — point d'après-midi

- **COMMIT de baseline** : `4e3fb1d` (tag `baseline`) = pack fourni intact (SHA-256
  vérifiés) + arborescence complète + stubs `src/` `scripts/` `configs/` `tests/`
  + `docs/` + squelettes `rapport/` `slides/`. **Aucun push** : dépôt local,
  aucun remote configuré (à décider en équipe : où et quand pousser).
- **DÉCISION** : les implémentations faites par P1 **au-delà des stubs** (sans
  mandat, par erreur de cadrage) sont conservées **en l'état, non commitées**,
  comme « propositions du lead » à faire valider par leur propriétaire légitime
  avant tout merge :
  - P2 : `src/metrics.py` (conforme au validateur — 4/4 tests verts,
    y compris instance synthétique), `src/model.py` et `src/feasibility.py` (règles
    en miroir de `validator.validate_solution`) ;
  - P4 : `src/objective.py` (poids v0 + départage lexicographique) ;
  - P3 : `src/greedy.py` **version bloquante** (3–5/30 instances
    valides en tests, 6 heuristiques évaluées) — à reprendre ou réécrire par P3.
- **NOTE de diagnostics (pour P3 et P4)** : le glouton naïf (au plus tôt, couple
  « au plus rare » d'abord) échoue sur la plupart des instances ; l'hypothèse
  retenue est qu'il faut une construction **métrique-consciente** (choisir chaque
  placement en minimisant le delta du vecteur des 5 métriques). Preuves
  numériques : comparaisons sur les 30 instances (3/30 lex, 2/30 avail_asc,
  5/30 avail_desc, tmax < 0,01 s par instance). Aucune ligne de ce travail
  n'est commitée ;
  P3 tranche : adopter l'idée, une autre, ou retrouver son propre chemin.
- **BUG résolu (P1)** : `scripts/capture_env.py` — `GetPhysicallyInstalledSystemMemory`
  renvoie des **kilo-octets** (et non des octets) ⇒ `ram_gb: 0.0` faux. Fix + garde-fou
  0,5–4096 Go + retour du fallback `GlobalMemoryStatusEx`. `results/environment/machine_courante.json`
  régénérée : `ram_gb: 16.0`, `git_commit: 4e3fb1d…`.
- **BLOQUEUR / décision en attente (équipe)** : le **PC de référence** pour la
  campagne n'est pas encore choisi. Procédure convenue : chaque membre lance
  `python scripts/capture_env.py --tag son_pc`, l'équipe compare les fiches puis
  le futur `scripts/benchmark_pc.py` (stub pour l'instant) pour départager.
- **RÈGLE rappelée par l'équipe (corrigée ici par P1)** : P1 ne code plus dans les
  modules des autres rôles sans mandat explicite ; avancement étape par étape,
  chaque étape validée avant la suivante.

## 2026-11-10 — P1 (J.-M. Ahouandjinou)

- **DÉCISION (équipe)** : le **PC de référence pour la campagne = Kaminari-Jan**,
  le poste de P1 (Intel i7 12ᵉ gén. Model 154, 10 cœurs physiques / 12
  logiques, 16,0 Go RAM, Windows 10.0.26300, Python 3.11.8). Preuves :
  `results/environment/machine_courante.json` et
  `results/environment/benchmark_Kaminari-Jan.csv`. **Conséquences** : tous les
  runs FINAUX se font sur cette machine uniquement ; les autres PC deviennent
  des postes de développement (runs étiquetés « exploratoire », exclus des
  comparaisons), conformément au protocole §3 ; push GitHub effectué sur
  `origin/main` (cristobot/thesis_optimization_projet).
- **LIVRAISON (P1, mandat explicite)** : `scripts/benchmark_pc.py` implémenté
  et validé — charge fixe identique partout (NumPy graine 42 + charge solveur
  sur `data/small_01.json`), threads BLAS à 1 avant import, 3 répétitions →
  médiane, sortie CSV dans `results/environment/`. Un échec du solveur reste
  **visible** : `seconds` vide, motif en `note` (aucune mesure mensongère).
- **Rappel d'état (pour le J2 de demain)** : glouton P3 toujours bloquant
  (3–5/30 valides en tests) — reprise P3 en attente ; propositions P2/P4 en
  révision ; la charge NumPy actuelle (≈ 0,02 s) peut être durcie (option
  `--repeats`, taille matricelle) si les PC seraient trop proches pour départager.
- **À TRANCHER (prochaine petite décision, P1 propose)** : remplir
  `"campaign_host": "Kaminari-Jan"` dans `configs/final.json` au moment du
  gel de config (tag `campaign-v1`), pas avant.

## 2026-11-14 — P1 (J.-M. Ahouandjinou)

- **PHASE 1 VALIDÉE (livraison P2 fusionnée)** : pack intact (30/30 SHA-256
  vs manifeste, `validator.py` jamais touché depuis `baseline`), oracle démo
  OK (6/6/5/2/2), suite 139 tests verte après 1 fix d'intégration
  (`src/objective.py` : `METRIC_ORDER` → `METRIC_NAMES` suite au remaniement
  de P2, commit `7942590`).
- **PHASE 2 VALIDÉE (livraison P3 fusionnée)** : branche `Jaurès` (`0f2cc61`)
  verte isolément (97 tests, 30/30 instances valides à l'oracle, max 0,71 s)
  **mais incompatible avec l'API refondue par P2** (22 erreurs, 0/30 au
  merge brut). **Leçon consignée : branche verte ≠ merge vert** — toute
  livraison est re-testée après fusion. Adaptation P1 (`greedy.py` + tests
  portés sur la nouvelle API `Model`/`State`, algorithme inchangé), verdict
  final : 148 tests, 30/30 valides. Repris par P3 pour relecture.
- **BASELINE EXPORTÉE** : 30 solutions glouton + 30 rapports d'oracle dans
  `results/solutions|validations/greedy/` + CSV de mesures étiqueté
  `exploratoire` dans `results/logs/` (en-tête exact du gabarit §4) ; mesuré
  sur Kaminari-Jan (PC de référence). Total 6,2 s pour les 30 (référence
  quasi gratuite ; la nuit de calcul ira à la LNS).
- **VISUALISEUR** : l'outil en ligne du chargé (ratheil.info/outils/
  soutenances) existe mais est resté au **schéma 3.0** (il refuse les
  fichiers 4.0 : `schema_version` attendu « 3.0 », champ salle `capacity`
  obligatoire, absent du pack v4). Question à envoyer au chargé ; plan B
  maintenu : plannings commentés en tableaux. L'outil reste utile
  (observation 100 % locale, mêmes 5 métriques, sa mini-démo = notre
  référence 6/6/5/2/2).
- **LIVRAISON P4 (Fèmi) fusionnée sur `main` (`7141609`)** : `local_search.py`
  (LNS destroy/repair + recuit, 5 voisinages, budget 60 s mural, graines
  0–4, meilleure solution valide conservée), retouches au glouton (replis
  randomisés — **inertes sur les 30 instances** : métriques vérifiées
  identiques 30/30 à la baseline exportée), retouches `objective.py`,
  `configs/final.json` créé en placeholder, doc d'implémentation 325 lignes.
  Tests 175 verts. Pré-campagne 10 s/graine : gains massifs (small_01 :
  attente 28→0, ruptures 10→3). **Point de vigilance pour l'analyse** :
  sur large_01, `teacher_presence_days` a augmenté (246→252) malgré son
  poids fort — à examiner dans les résultats de campagne (normalisation
  reference_greedy : gains relatifs dominants).
- **LIVRAISON P5 (Nick) évaluée puis fusionnée (`e1dedcb`)** :
  `src/experiment.py` (runs instrumentés : budget après chargement, graines,
  stop_status ok/timeout/error/invalid/no_solution, échecs jamais retirés,
  reprise idempotente, `runs.csv` à l'en-tête exact du gabarit),
  `scripts/run_one|run_campaign|validate_all|analyze.py`,
  `validate_all` croise oracle ↔ `src.metrics` (convergence P2/validateur),
  notice + brouillons rapport/slides. Conflit `.gitignore` résolu (les deux
  ajouts conservés). 176 tests verts. Ses tests utilisent des dossiers
  temporaires : `results/runs.csv` officiel reste vierge.
- **MANDAT D'INTÉGRATION P1 (documenté, retouches minimales aux modules
  P4/P5, commit `1a12f10`)** : `src/solve.py` (P1) : `solve_with_stats()`
  sans casser l'interface ; `local_search.py` (Fèmi) : stat
  `initial_seconds` (temps jusqu'à la 1ʳᵉ solution valide) ;
  `experiment.py` (Nick) : `first_feasible_seconds` = construction initiale
  pour la LNS (plus le total), décomposition réelle build/search,
  machine = `campaign_host` de la config sinon `gethostname()`, clé
  `file` du manifeste v4 gérée (plus de dépendance à
  instance_id == nom de fichier).
- **STRATÉGIE MULTI-OBJECTIF CONFIRMÉE avant gel** : somme pondérée
  normalisée (0.30/0.30/0.20/0.10/0.10, normalisation reference_greedy)
  + **départage lexicographique uniquement** (présence → attente → écart →
  ruptures → binômes). Il ne s'agit PAS d'une optimisation lexicographique
  pure : justification au rapport (§83 du sujet) = gradient continu pour la
  recherche locale, plateaux impossibles, arbitrage des égalités explicite.
- **GEL DE LA CONFIGURATION (`configs/final.json`)** : copie conforme de
  `default.json` (vérifiée clé par clé), parsée par `validator.load_json`
  (strict) : `campaign_host: "Kaminari-Jan"`, `frozen: true`,
  `frozen_at: 2026-11-14T22:44:24+01:00`, `frozen_by: P1`. Budget 60 s,
  graines 0–4, méthodes greedy+lns. Tag `campaign-v1` posé sur ce commit ;
  la campagne officielle est lancée manuellement par P1 juste après
  (reprise idempotente en cas d'interruption).

## 2026-11-15 — P1 (J.-M. Ahouandjinou)

- **CAMPAGNE OFFICIELLE `campaign-v1` EXÉCUTÉE AVEC SUCCÈS** (lancée
  manuellement par P1 sur `Kaminari-Jan`, conformément au gel) :
  **180/180 runs, tous `ok`, tous valides** (30 × glouton déterministe +
  30 × LNS × graines 0–4). Budget mural 60 s respecté (60,002–60,017 s) ;
  reprise idempotente non déclenchée (aucune interruption). Vérification
  express à la 5ᵉ minute : en-tête CSV conforme, décomposition
  build/search correcte, `campaign_host: Kaminari-Jan` + commit gelé
  `17bdad9` au manifeste, reproductibilité glouton (44/28/3/10/11 sur
  small_01, identique à la baseline exploratoire), stochastique sain
  (résultats distincts par graine). Résultats commités + pushés par P1
  (365 fichiers sous `results/`).
- **REVALIDATION EXHAUSTIVE (`validate_all.py`)** : **211/211 solutions
  valides, 0 divergence** entre l'oracle et `src/metrics.py` — convergence
  totale des deux implémentations, chaîne de preuve
  solution → oracle → CSV → analyse complète.
- **ANALYSE (`analyze.py`)** : `results/figures/summary_table.md` +
  `taux_validite.png`. Validité 100 % partout ; médianes temps
  glouton 0,011/0,070/0,387 s vs LNS ≈ 60 s. Comparaison appariée
  (30 instances, médiane des 5 graines LNS) : **LNS gagne 30/30** au score
  pondéré (0.30/0.30/0.20/0.10/0.10, ref glouton) — gain médian
  **−38,4 %** (meilleure graine −41,0 %) ; par taille −46,5/−39,0/−30,4 % ;
  par critère : attente −91,1 %, ruptures −47,0 %, présence −9,5 %,
  écart −11,8 %, binômes −11,9 % (recul medium +13,7 %, large +28,0 % =
  compromis de pondération assumé, $f_5$ = variable d'ajustement poids 0.10).
- **RAPPORT** : §6.1 (tableau validité + figure + paragraphe oracle),
  §6.2 (4 tableaux : médianes par taille, appariée, score pondéré, lecture),
  §7 enrichi (compromis chiffré, coût calcul/décroissance du gain avec la
  taille, médiane vs meilleure graine, limites + pistes non exploitées),
  §8 corrigé (commande campagne → `configs/final.json`).

- **VISUALISEUR (plan A relancé — convertisseur 4.0 → 3.0)** : code de
  l'outil en ligne analysé (JS strict, 100 % local, aucun téléversement) :
  il n'accepte que le schéma 3.0 et nos fichiers 4.0 n'en diffèrent que par
  **deux points d'emballage** — `schema_version` et le champ `capacity`
  (obligatoire en 3.0, absent du modèle v4, sans contrainte équivalente ;
  effectif d'une finale = 4 constant, donc `capacity: 4` sur chaque salle
  sans déformation). **`scripts/convert_to_visualizer.py` (P1) créé** :
  convertit instance + solutions en `results/visualizer/*.viz.json` en
  répliquant les mêmes contrôles structurels que la plateforme (clés
  exacts, entiers stricts, unicité, périodes, références) et refuse
  d'écrire un fichier qu'elle rejetterait ; le pack `data/` reste
  inchangé. 9 fichiers générés (small_01, medium_01, large_01 ×
  glouton + meilleure graine LNS : small s4 score 0,491, medium s0 0,581,
  large s0 0,672). Point d'honnêteté noté : l'agrégation de $f_4$
  (« Fragmentation encadreurs ») de l'outil diffère de la nôtre
  (cumul multi-journées vs par journée) — l'oracle `validator.py` reste
  la référence, à mentionner si capture d'écran au rapport.

- **PLANNINGS COMMENTÉS (livrable §117)** : `rapport/plannings_commentes.md`
  rédigé — méthode (outil du chargé + convertisseur, légende de frise,
  oracle fait foi, nuance $f_4$), puis small_01 / medium_01 / large_01 :
  contexte, tableau de métriques de l'oracle glouton vs meilleure graine
  LNS, emplacements de captures `[INSÉRER CAPTURE n]` (8 slots, à prendre
  sur la plateforme), commentaires en 3 temps (observation → mécanisme →
  métrique/compromis) et synthèse. Faits saillants : small_01 LNS
  regroupe TOUTES les présoutenances sur le jour 0 et les finales sur
  3 jours (attente 28→0, ruptures 10→1, binômes 11→9, score 0,491) ;
  medium_01 abandonne le jour 7 (attente 69→8, ruptures 36→10, binômes
  22→24) ; large_01 tient les 5 jours de finale mais éradique l'essentiel
  des temps creux (224→38, ruptures 108→68, binômes 81→92). Renvoi
  « Annexe D » ajouté au rapport.

- **TUNING LNS EXPLORATOIRE (exécuté par P1, `scripts/tune_lns.py --time 60`,
  profils 03–07, `results/tuning/` — aucune écriture hors
  `results/tuning/`)** : **découverte clé — les paramètres LNS de
  `default.json`/`final.json` sont identiques au profil `tuning-04`** de la
  grille. Verdict : **aucun profil ne domine la configuration officielle** ;
  seuls écarts nets = dégradations (tuning-03 trop chaud : medium +6 %,
  large +4 % ; tuning-06 trop froid : small +4 %). Écarts favorables ≤ 2 %
  = même ordre que le bruit inter-graines (tuning-04, paramètres
  identiques à la campagne, graines 100-102 vs 0-4 : médianes différant
  de ±0,01). Observation : température optimale apparente dépend de la
  taille (profils froids marginalement meilleurs sur large, dans le
  bruit). **DÉCISION : PAS de campaign-v2** — `campaign-v1` reste la
  campagne officielle ; le tuning est documenté au §7 du rapport
  (exploration étiquetée exploratoire) et les `result_summary` de
  `configs/tuning.json` (03–07) sont remplis.

- **NOTICE DE VISUALISATION (`docs/notice_visualisation.md`, P1)** : guide
  pas à pas pour l'équipe (et le rapport, Annexe E) — récupération des
  fichiers, conversion 4.0 → 3.0 (cas A : 9 fichiers `.viz.json` déjà
  commités pour small_01/medium_01/large_01 ; cas B : conversion de
  n'importe quelle instance + glouton + 5 graines LNS via le
  convertisseur), chargement sur la plateforme (ordre instance →
  solution, filtre « Toutes les journées »), lecture de la frise, points
  d'honnêteté (oracle fait foi, agrégation $f_4$ différente) et
  dépannage express. Renvois ajoutés aux plannings commentés et aux
  annexes du rapport.

## (16/11/2026 — soirée, P1)

- **SONDE DE PONDÉRATION f5 (exécutée par P1, `scripts/tune_lns.py --time 60 probe-w15 probe-w20`, écrit dans `results/tuning/` uniquement)** : deux profils déplacent le poids des binômes (f5 0,10 → 0,15 puis 0,20, repris sur f3) ; contrôle = tuning-04 (configuration officielle, mêmes instances/graines/budget, graines 100-102). *Incident* : premier lancement erroné — `tune_lns.py` filtrait les profils sur le préfixe `tuning-` (fallback tuning-03/04/05, crash sur tuning-04 dépourvu de clé `instances`) ; correctif minimal d'une ligne (préfixe `probe-` accepté, comportement par défaut inchangé) ; **aucun fichier pollué** (le CSV ne s'écrit qu'en fin de script). *Résultats* : scores recalculés avec les poids OFFICIELS — probe-w15 : small 0,4983 / medium 0,6245 / large 0,7006 ; probe-w20 : 0,4922 / 0,5954 / 0,7146 (contrôle : 0,4952 / 0,5807 / 0,6843). f5 ne s'améliore que modestement (large 93 → 88/85, seuil 80 non atteint) et l'arbitrage se paie sur f1/f2 (attente medium 4 → 8/9, large 34 → 46 ; présence large 213 → 234) et **non sur f3** (stable) ; score officiel +0,6 % à +7,5 %. **DÉCISION : NO-GO campaign-v2** — la pondération officielle (tuning-04) est confirmée comme meilleur point de compromis ; sonde documentée au §7 du rapport (enseignement : la tension structurelle est f1/f2 ↔ f5, pas f3 ↔ f5 ; trois points de courbe de compromis) ; `result_summary` des deux sondes remplis dans `configs/tuning.json`.

- **CP-SAT — borne d'optimalité (PRÉPARATION uniquement)** : `scripts/cpsat_bound.py` écrit (~490 lignes, syntaxe vérifiée) — modèle répliquant exactement l'oracle v4 (continuité du jury par variable z unique par étudiant, chevauchements/plafonds enseignant et salle, 5 critères exacts y compris f4 poolisé pré runs / finales contiguës par flux), filet de sécurité triple (validation oracle → re-calcul src.metrics → garde-fou vs runs.csv), warm-start par le planning glouton, écriture dans `results/cpsat/` uniquement, `pip install ortools` requis. **Statut : en attente d'exécution** (après la fin de la sonde, pour ne pas fausser les temps muraux). Ordre prévu : small_01 (10 min) → medium_01 seulement si optimum prouvé → jamais large ce soir. Étiqueté exploratoire, jamais officiel : les méthodes gelées restent greedy + LNS.

- **QUESTION « FRONT DE PARETO » (réponse apportée)** : la somme pondérée est une scalarisation *a priori* — à poids strictement positifs, tout planning rendu est un point (supporté) du front de Pareto ; la sonde f5 esquisse déjà trois points de cette courbe de compromis. Implémentation d'une vraie recherche multiobjectif (NSGA-II / ε-contrainte) : no-go à J-1 (nouvelle méta-heuristique à fiabiliser, coût de calcul explosif, le livrable reste UN planning par instance) ; ajoutée aux pistes du §7.

- **CP-SAT — RUN EXÉCUTÉ (small_01, 600 s, 8 threads, P1)** : après mise au point (4 correctifs : ordre des arguments `new_int_var`, hints dupliqués car `z` est partagée pré/finale — déduplications obligatoire, contrainte de salle manquante sur les créneaux sans salle disponible, propriétés vs méthodes de l'API ortools), le pipeline complet fonctionne : modèle valide → solve → extraction → **validation oracle** → re-calcul `src.metrics` → score officiel. Résultat sur `small_01` : statut FEASIBLE (pas de preuve d'optimalité), solution (32, 0, 2, 0, 7) au score officiel **0,4152 — 18,3 % meilleure que la meilleure LNS de campagne** (0,4911, graine 4 : (39, 0, 2, 1, 9)) et **dominante critère par critère**. La borne CP-SAT (0,072) reste trop faible pour situer l'optimum : l'écart LNS → optimum est d'au moins 18 %, sans borne supérieure précise. **Décision appliquée : pas de `medium_01` ce soir** (règle « medium seulement si optimum prouvé » non satisfaite). Lecture documentée au §7 : comparaison asymétrique (budget ×10, 8 threads vs 1, instance 12 étudiants) ; méthodes officielles inchangées (greedy + LNS) ; solveur exact = outil d'analyse ; artefacts dans `results/cpsat/` (solution validée, validation oracle, résumé). Bonus conceptuel : la meilleure LNS est Pareto-dominée par la solution exacte — illustration empirique de l'intérêt d'une analyse multiobjectif explicite.

- **JOURNÉE DU 16/11 (après-midi/soir) — PHASE 0, FRONT DE PARETO, CAMPAGNE CP-SAT** :
  * **Phase 0 — diagnostic budget vs méthode (LNS 600 s sur small_01, graine 100, tuning-04)** : score **0,5105** — *pas mieux* que la LNS 60 s (0,4952 médiane t04, 0,4716 meilleur t04). **La limite est la MÉTHODE, pas le budget** : ×10 de budget ne rapproche pas du point exact (0,4152). Décision : **Phase 1 (opérateur LNS supplémentaire) ABANDONNÉE** — no-go fondé sur les chiffres, le voisinage LNS ne suffit pas à atteindre la région du point exact même à 600 s. Détail : trajectoires LNS divergentes entre runs (`PYTHONHASHSEED` non figé dans `tune_lns.py`, variance inter-processus) — expliquer 0,5105 (600 s) vs 0,4716 (60 s) à graine égale.
  * **Front de Pareto approché (balayage probe-pareto-a/b/c, f1/f3/f4 fixes 0,3/0,2/0.1, f2+f5=0,4 balayé, small_01, graines 100-102, 60 s)** : analyse de non-domination sur **toutes** les solutions small_01 jamais produites (~30 points : campagne s0-s4, contrôles, sondes, balayage, CP-SAT, glouton) → **front à un seul point : { CP-SAT 600 s (32, 0, 2, 0, 7) }**. Le balayage de poids glisse le long d'un couloir étroit (attente 0-4, présence 35-39) ; le point exact est **hors couloir** (extrême simultané sur attente, binômes ET présence) — les poids ne peuvent pas faire sortir la recherche d'une région que son voisinage n'atteint pas. `result_summary` à remplir dans `configs/tuning.json`.
  * **CP-SAT 60 s sur small_01 (budget imposé)** : 0,4456 (35, 0, 2, 1, 7) — dominance de la meilleure LNS campagne sur ce run unique ; **MAIS le run de campagne du lendemain au même budget donne 0,4924** : la recherche 8-worker de CP-SAT est **stochastique d'un run à l'autre** (0,4456 → 0,4924 à budget/scenario égaux). Les artefacts `results/cpsat/small_01.*` = run de campagne ; chiffres 600 s/60 s des sondes documentés ici et au §7.
  * **CAMPAGNE CP-SAT 60 s sur les 30 instances (décision utilisateur : « si on trouve mieux, on la garde aussi » — solutions supplémentaires archivées, jamais officielles)** : ~32 min, 1 worker-set de 8, budget 60 s/instance. **RÉSULTAT : l'exacte ne bat jamais la meilleure LNS — 0/30** (6/30 contre la médiane, toutes sur small) ; écart moyen croissant avec la taille : **small −6,0 % / medium −29,2 % / large −30,6 %** ; sur large, CP-SAT retombe au niveau du glouton (0,95–1,00). Aucune optimalité prouvée (bornes faibles). **Décision appliquée : méthodes officielles inchangées (greedy + LNS)** — la campagne à budget imposé est la justification *a contrario* la plus forte de la LNS ; le solveur exact = outil de diagnostic (marge ~18 % sur small_01 à 600 s). Agrégation : tableau par instance + totaux par taille (script temp, chiffres au §7).
  * **Dossier `plateforme/` (demande utilisateur : tout le CP-SAT importable sur la plateforme)** : `plateforme/cpsat_import.py` convertit automatiquement toutes les solutions `results/cpsat/*.cpsat.solution.json` (4.0 → 3.0 via le convertisseur officiel, mêmes contrôles que le JavaScript du visualiseur, n'écrit que des fichiers acceptés) dans `plateforme/import/` ; option `--also-lns-best` ajoute la meilleure LNS de campagne par instance pour comparaison visuelle côte à côte ; `plateforme/README.md` documente l'ordre de chargement et le statut exploratoire. Testé sur les 30 instances : 90 fichiers générés (30 paires + 30 comparaisons), aucun rejet.
  * **Livrable additionnel** : `lancer_campagne.ps1` (lancement de campagne en un `.\lancer_campagne.ps1`, créé à la demande utilisateur).
