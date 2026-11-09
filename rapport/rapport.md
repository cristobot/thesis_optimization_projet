# Rapport — Planification automatique de soutenances

**Équipe L3 IA — IFRI** · Version squelette v0 (P5 rejoint) · CIBLE : 8–12 pages.

## 1. Introduction
- Contexte : composition des jurys + calendrier de soutenances (pré en ligne,
  finales en salle), admissibilité = donnée, continuité du couple de jury.
- Enjeux : validité d'abord, puis 5 critères d'organisation.

## 2. Problème et modèle   *(P2 — donneur : docs/modele.md)*
- Données, décisions, représentation.
- Traduction des contraintes impératives (renvoyer à docs/matrice_contraintes.md).
- Valeur calculée en interne vs valeur recalculée par le validateur.

## 3. Stratégie multiobjectif
- 5 critères dans leur ordre imposé → normalisation, poids explicites,
  départage lexicographique, vecteur complet ; sensibilité éventuelle.

## 4. Méthodes
### 4.1 Méthode de référence (glouton déterministe)
- ordre « plus contraint d'abord », placement au plus tôt, réparation limitée ;
- reproduction exacte, ce qui rend la comparaison légitime.
### 4.2 Méthode d'optimisation (LNS / recuit simulé)
- état, destroy/repair, voisinages, acceptation, paramètres, arrêt ;
- ce qui est propre à notre approche ; CP-SAT en option go/no-go.

## 5. Protocole   *(P5 — docs/protocole_experimental.md)*
- 60 s/méthode/instance, graines 0–4, machine + threads consignés, échecs visibles.

## 6. Résultats
- Tableaux : validité par méthode/taille ; médianes/étendues ; comparaisons
  appariées ; fichiers générés par scripts/analyze.py → rapport/figures/.

## 7. Analyse et limites
- Compromis entre critères, cas d'échec, coût de calcul, plannings commentés
  (2 vues, dont une amélioration observable).

## 8. Reproductibilité
- Commandes, versions, machine, graine ; notice docs/notice_reproduction.md.

## 9. Bilan collectif
- Répartition des contributions (P1–P5 → noms), outils et aides externes.

## Annexes
- A. Matrice des contraintes · B. Réglage des paramètres (tuning) ·
  C. Commandes de reproduction · D. Exemples de plannings commentés.
