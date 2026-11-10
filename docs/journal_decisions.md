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

## (prochaine entrée à dater)

-
