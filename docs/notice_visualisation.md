# Visualiser nos plannings — 2 minutes, zéro commande

**Outil** : https://ratheil.info/outils/soutenances/ (tout se passe dans votre navigateur, rien n'est téléversé).

## 1. Les paires de fichiers à charger

Les fichiers convertis sont dans le dossier **`results/visualizer/`** du dépôt — prêts à charger, rien à faire dessus. Sur la page, chargez d'abord l'**instance** dans la zone « 1 · Instance du problème », puis la **solution** dans la zone « 2 · Solution à examiner ». Voici les paires toutes prêtes :

| Instance | Fichier 1 — Instance | Fichier 2 — Solution LNS (la plus belle) | Fichier 2 bis — Solution glouton (pour comparer) |
|---|---|---|---|
| petite | `small_01.instance.viz.json` | `small_01.lns.seed4.solution.viz.json` | `small_01.greedy.seed0.solution.viz.json` |
| moyenne | `medium_01.instance.viz.json` | `medium_01.lns.seed0.solution.viz.json` | `medium_01.greedy.seed0.solution.viz.json` |
| grande | `large_01.instance.viz.json` | `large_01.lns.seed0.solution.viz.json` | `large_01.greedy.seed0.solution.viz.json` |

**Le plus spectaculaire** : `small_01` + la solution LNS (attente ramenée à 0). Puis, sur la même instance, remplacez la solution par le glouton — le contraste saute aux yeux.

## 2. Procédure (5 gestes)

1. Ouvrir https://ratheil.info/outils/soutenances/ ;
2. Glisser le fichier **instance** dans la zone « 1 » ;
3. Glisser le fichier **solution** dans la zone « 2 » ;
4. Mettre le filtre **« Journée » sur « Toutes les journées »** (sinon seul le jour 0 s'affiche) ;
5. Pour comparer : re-glisser l'autre solution dans la zone « 2 ». Si vous changez **d'instance**, recharger les **deux** fichiers.

## Ce que vous verrez

- **5 cartes de métriques** recalculées par l'outil ;
- la **frise** : lignes = enseignants/salles, colonnes = créneaux ; **violet** = finales en salle, **vert** = présoutenances en ligne, **jaune hachuré** = temps creux, **rouge** = conflit (aucun chez nous) ;
- en bas, « **Contrôles de cohérence** » : attendu « **Aucune violation détectée en JavaScript** ».

Deux précisions honnêtes : les chiffres officiels du rapport viennent de l'oracle `validator.py` (l'outil est un aperçu) ; la carte « Fragmentation encadreurs » est agrégée différemment de notre $f_4$ — un écart sur ce seul critère est normal.

## Bonus — visualiser une autre instance ou une autre graine (optionnel)

Les 30 instances × glouton + 5 graines LNS existent dans le dépôt mais ne sont pas toutes converties. Pour n'importe laquelle, une seule commande (Python requis) :

```powershell
python scripts/convert_to_visualizer.py --instance data/small_02.json --solutions results/solutions/greedy/small_02.greedy.seed0.json results/solutions/lns/small_02.lns.seed0.json
```

Les fichiers convertis apparaissent dans `results/visualizer/` et se chargent comme ci-dessus.

## Dépannage express

| Symptôme | Remède |
|---|---|
| La zone « Solution » est grisée | charger d'abord l'instance |
| erreur « schema_version attendu 3.0 » | vous avez pris un fichier 4.0 d'origine (`data/` ou `results/solutions/`) — prendre un fichier `.viz.json` de `results/visualizer/` |
| frise presque vide | « Journée » → « Toutes les journées » |
| la solution a disparu | vous avez changé d'instance — recharger instance puis solution |
