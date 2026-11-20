# Import sur la plateforme de visualisation

Dossier dédié au chargement des plannings sur le visualiseur en ligne du chargé
(ratheil.info/outils/soutenances), **en plus** des livrables officiels.

## Point de vigilance : deux schémas

La plateforme ne lit que le **schéma 3.0** ; notre pack produit du **4.0**.
La différence est purement d'emballage, aucune donnée n'est modifiée :

- `schema_version` : `"4.0"` → `"3.0"` ;
- chaque salle gagne `"capacity": 4` (obligatoire en 3.0 ; 4 = effectif minimal
  d'un jury final : président + examinateur + étudiant + encadrant).

Toute conversion passe par `scripts/convert_to_visualizer.py`, qui applique
aussi les mêmes contrôles structurels que le JavaScript de la plateforme et
refuse d'écrire un fichier que la plateforme rejetterait.

## Contenu

| Fichier | Rôle |
|---|---|
| `cpsat_import.py` | Convertit **toutes** les solutions CP-SAT de `results/cpsat/` en paires instance+solution schéma 3.0 dans `import/` |
| `import/` | Fichiers prêts à charger (sortie du script, régénérable à volonté) |

## Usage

```powershell
# Toutes les solutions CP-SAT de la campagne (après la fin de la campagne) :
python plateforme/cpsat_import.py

# Une seule instance :
python plateforme/cpsat_import.py --only small_01

# Avec en plus la meilleure LNS de campagne par instance,
# pour comparer les deux plannings côte à côte sur la plateforme :
python plateforme/cpsat_import.py --also-lns-best
```

## Chargement sur la plateforme

**Ordre obligatoire :** 1) le fichier `<id>.instance.viz.json`, puis
2) le fichier de solution `.solution.viz.json`.

## Statut des solutions CP-SAT

**EXPLORATOIRE — jamais officiel.** Les méthodes gelées du projet restent
greedy + LNS (campaign-v1). Les solutions CP-SAT sont archivées comme
« meilleures solutions connues » supplémentaires, validées par l'oracle
(`results/cpsat/*.cpsat.validation.json`), budget 60 s respecté.

## Solutions officielles (greedy / LNS de campagne)

Elles passent par le même convertisseur, à la main :

```powershell
python scripts/convert_to_visualizer.py --instance data/small_01.json `
    --solutions results/solutions/greedy/small_01.greedy.seed0.json `
                results/solutions/lns/small_01.lns.seed4.json
```

sortie dans `results/visualizer/`.
