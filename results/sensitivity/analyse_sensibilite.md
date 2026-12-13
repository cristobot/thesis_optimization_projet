# Analyse de sensibilité aux poids

Campagnes exploratoires séparées de `campaign-v1`. Les paramètres LNS,
les graines, le budget et l'ordre de départage sont identiques entre profils ;
seuls `objective.weights` changent.

Deux scores sont reportés :

- `score_officiel` : poids de `configs/final.json`, référence gloutonne officielle ;
- `score_profil` : poids du profil testé, même référence gloutonne.

Le `score_officiel` est comparable entre profils ; le `score_profil` ne l'est pas,
mais il vérifie que chaque profil optimise bien sa propre cible.

## Phase screen

| Profil | Runs valides | Taux de validité |
| --- | ---: | ---: |
| `weights_baseline` | 15 | 100.0 % |
| `weights_equal` | 15 | 100.0 % |
| `weights_f5_high` | 15 | 100.0 % |
| `weights_idle_high` | 15 | 100.0 % |
| `weights_presence_high` | 15 | 100.0 % |

| Profil | Taille | score_officiel | Δ vs baseline | score_profil |
| --- | --- | ---: | ---: | ---: |
| `weights_baseline` | small | 0.543 | +0.0 % | 0.543 |
| `weights_baseline` | medium | 0.670 | +0.0 % | 0.670 |
| `weights_baseline` | large | 0.787 | +0.0 % | 0.787 |
| `weights_equal` | small | 0.548 | +1.0 % | 0.572 |
| `weights_equal` | medium | 0.664 | -0.9 % | 0.707 |
| `weights_equal` | large | 0.765 | -2.9 % | 0.810 |
| `weights_f5_high` | small | 0.551 | +1.4 % | 0.594 |
| `weights_f5_high` | medium | 0.694 | +3.6 % | 0.733 |
| `weights_f5_high` | large | 0.766 | -2.7 % | 0.804 |
| `weights_idle_high` | small | 0.539 | -0.8 % | 0.389 |
| `weights_idle_high` | medium | 0.671 | +0.1 % | 0.524 |
| `weights_idle_high` | large | 0.760 | -3.4 % | 0.627 |
| `weights_presence_high` | small | 0.541 | -0.3 % | 0.590 |
| `weights_presence_high` | medium | 0.657 | -2.0 % | 0.693 |
| `weights_presence_high` | large | 0.761 | -3.4 % | 0.795 |

| Profil | Taille | f1 présence | f2 attente | f3 charge | f4 ruptures | f5 binômes |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `weights_baseline` | small | 41.000 (+0.0 %) | 1.000 (+0.0 %) | 2.000 (+0.0 %) | 4.000 (+0.0 %) | 10.000 (+0.0 %) |
| `weights_baseline` | medium | 89.000 (+0.0 %) | 16.000 (+0.0 %) | 5.000 (+0.0 %) | 18.000 (+0.0 %) | 27.000 (+0.0 %) |
| `weights_baseline` | large | 250.000 (+0.0 %) | 83.000 (+0.0 %) | 7.000 (+0.0 %) | 92.000 (+0.0 %) | 85.000 (+0.0 %) |
| `weights_equal` | small | 43.000 (+4.9 %) | 0.000 (-100.0 %) | 2.000 (+0.0 %) | 3.000 (-25.0 %) | 9.000 (-10.0 %) |
| `weights_equal` | medium | 89.000 (+0.0 %) | 18.000 (+12.5 %) | 5.000 (+0.0 %) | 15.000 (-16.7 %) | 23.000 (-14.8 %) |
| `weights_equal` | large | 241.000 (-3.6 %) | 79.000 (-4.8 %) | 8.000 (+14.3 %) | 77.000 (-16.3 %) | 83.000 (-2.4 %) |
| `weights_f5_high` | small | 42.000 (+2.4 %) | 1.000 (+0.0 %) | 2.000 (+0.0 %) | 4.000 (+0.0 %) | 10.000 (+0.0 %) |
| `weights_f5_high` | medium | 95.000 (+6.7 %) | 12.000 (-25.0 %) | 5.000 (+0.0 %) | 20.000 (+11.1 %) | 23.000 (-14.8 %) |
| `weights_f5_high` | large | 233.000 (-6.8 %) | 71.000 (-14.5 %) | 8.000 (+14.3 %) | 88.000 (-4.3 %) | 82.000 (-3.5 %) |
| `weights_idle_high` | small | 42.000 (+2.4 %) | 0.000 (-100.0 %) | 2.000 (+0.0 %) | 3.000 (-25.0 %) | 10.000 (+0.0 %) |
| `weights_idle_high` | medium | 96.000 (+7.9 %) | 5.000 (-68.8 %) | 5.000 (+0.0 %) | 20.000 (+11.1 %) | 30.000 (+11.1 %) |
| `weights_idle_high` | large | 262.000 (+4.8 %) | 41.000 (-50.6 %) | 8.000 (+14.3 %) | 86.000 (-6.5 %) | 89.000 (+4.7 %) |
| `weights_presence_high` | small | 34.000 (-17.1 %) | 4.000 (+300.0 %) | 2.000 (+0.0 %) | 2.000 (-50.0 %) | 10.000 (+0.0 %) |
| `weights_presence_high` | medium | 81.000 (-9.0 %) | 15.000 (-6.2 %) | 5.000 (+0.0 %) | 16.000 (-11.1 %) | 30.000 (+11.1 %) |
| `weights_presence_high` | large | 215.000 (-14.0 %) | 98.000 (+18.1 %) | 7.000 (+0.0 %) | 80.000 (-13.0 %) | 88.000 (+3.5 %) |

## Phase validate

| Profil | Runs valides | Taux de validité |
| --- | ---: | ---: |
| `weights_baseline` | 15 | 100.0 % |
| `weights_idle_high` | 15 | 100.0 % |
| `weights_presence_high` | 15 | 100.0 % |

| Profil | Taille | score_officiel | Δ vs baseline | score_profil |
| --- | --- | ---: | ---: | ---: |
| `weights_baseline` | small | 0.525 | +0.0 % | 0.525 |
| `weights_baseline` | medium | 0.645 | +0.0 % | 0.645 |
| `weights_baseline` | large | 0.723 | +0.0 % | 0.723 |
| `weights_idle_high` | small | 0.521 | -0.7 % | 0.392 |
| `weights_idle_high` | medium | 0.666 | +3.3 % | 0.523 |
| `weights_idle_high` | large | 0.729 | +0.7 % | 0.594 |
| `weights_presence_high` | small | 0.545 | +3.8 % | 0.596 |
| `weights_presence_high` | medium | 0.635 | -1.5 % | 0.669 |
| `weights_presence_high` | large | 0.733 | +1.3 % | 0.768 |

| Profil | Taille | f1 présence | f2 attente | f3 charge | f4 ruptures | f5 binômes |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `weights_baseline` | small | 40.000 (+0.0 %) | 0.000 (n/a) | 2.000 (+0.0 %) | 3.000 (+0.0 %) | 9.000 (+0.0 %) |
| `weights_baseline` | medium | 88.000 (+0.0 %) | 10.000 (+0.0 %) | 5.000 (+0.0 %) | 15.000 (+0.0 %) | 25.000 (+0.0 %) |
| `weights_baseline` | large | 231.000 (+0.0 %) | 49.000 (+0.0 %) | 8.000 (+0.0 %) | 76.000 (+0.0 %) | 90.000 (+0.0 %) |
| `weights_idle_high` | small | 40.000 (+0.0 %) | 0.000 (n/a) | 2.000 (+0.0 %) | 2.000 (-33.3 %) | 10.000 (+11.1 %) |
| `weights_idle_high` | medium | 95.000 (+8.0 %) | 6.000 (-40.0 %) | 5.000 (+0.0 %) | 18.000 (+20.0 %) | 30.000 (+20.0 %) |
| `weights_idle_high` | large | 250.000 (+8.2 %) | 30.000 (-38.8 %) | 8.000 (+0.0 %) | 75.000 (-1.3 %) | 92.000 (+2.2 %) |
| `weights_presence_high` | small | 35.000 (-12.5 %) | 4.000 (n/a) | 2.000 (+0.0 %) | 2.000 (-33.3 %) | 10.000 (+11.1 %) |
| `weights_presence_high` | medium | 77.000 (-12.5 %) | 11.000 (+10.0 %) | 5.000 (+0.0 %) | 16.000 (+6.7 %) | 30.000 (+20.0 %) |
| `weights_presence_high` | large | 212.000 (-8.2 %) | 76.000 (+55.1 %) | 8.000 (+0.0 %) | 74.000 (-2.6 %) | 90.000 (+0.0 %) |

## Lecture

Les pourcentages entre parenthèses sont des deltas appariés par instance et graine,
par rapport au profil `weights_baseline`. Une valeur négative est une amélioration.
Les scores officiels étant calculés avec les poids figés de `campaign-v1`,
ils restent comparables entre profils.

Le protocole ne couvre qu'une instance par taille et cinq graines. Sur `campaign-v1`,
l'écart de score entre graines d'une même instance a une médiane de 0,0436. Les écarts
de score de 0,7 à 3,8 % observés à 60 s sont donc du bruit : ils soutiennent la conclusion
« aucun profil ne domine », mais pas un classement fin entre profils.

Le brouillon avançait qu'une hausse de $w_5$ améliorerait $f_5$ au prix de $f_2$ et $f_4$.
Les données ne l'établissent pas : `weights_f5_high`, mesuré seulement à 20 s, réduit $f_5$
de 14,8 % sur medium et 3,5 % sur large, mais $f_2$ baisse aussi de 25,0 % et 14,5 %.
Quand $w_5$ passe à 0,05 dans `idle_high` et `presence_high`, $f_5$ se dégrade de 11 à 20 %
sur small et medium alors que les autres poids changent aussi. Ces observations sont un
indice compatible avec le rôle d'ajustement de $f_5$, pas un mécanisme causal démontré.
