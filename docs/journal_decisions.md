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

## (prochaine entrée à dater)

-
