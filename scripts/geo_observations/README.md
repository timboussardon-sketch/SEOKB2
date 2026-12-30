# Observations GEO

Lecteur commun des relevés de réponses IA. Il sépare sept signaux, garde les conditions de mesure de chaque réponse et range les réponses en séries. Lecture seule, aucun appel réseau : le relevé est fait avant, avec l’outil de l’utilisateur ou par une saisie.

Depuis la racine du coffre :

```
python -X utf8 .seokb/runtime/geo_obs.py --fichiers releve.jsonl dossier/ --nom "Marque" --domaine marque.fr
python -X utf8 .seokb/runtime/geo_obs.py --valider saisie.jsonl           # contrôle d’une saisie avant lecture
python -X utf8 .seokb/runtime/geo_obs.py --inventaire                     # dimensions connues par format
python -X utf8 .seokb/runtime/geo_obs.py --fichiers releve.jsonl --nom "Marque" --pages-tierces pages.jsonl --relectures relectures.jsonl
```

Le rapport va dans `wiki/geo-observations/`. `--observations` écrit aussi une ligne par réponse, avec ses preuves.

| Fichier | Rôle |
|---|---|
| `modele.py` | dimensions, états, clé de série, contrôle d’un import |
| `signaux.py` | les sept signaux d’une réponse |
| `lecteurs.py` | un lecteur par format, provenance de chaque dimension |
| `metriques.py` | séries, numérateurs, dénominateurs, couverture |
| `observation.schema.json` | schéma d’une saisie ; `exemples/interface.jsonl` en donne deux lignes fictives |

## Saisir un relevé

Une ligne JSON par réponse, au format `geo-observation/1`. Chaque dimension s’écrit : `null` veut dire « inaccessible ». Une dimension oubliée est refusée. Deux relevés dont une condition est inconnue ne sont pas déclarés comparables.

Les autres formats lus sont listés en tête de `lecteurs.py`. Un relevé qui n’enregistre pas ses conditions les garde inconnues.

## Fichiers de relecture

Une page tierce lue : `{"url": "https://…", "documente": true, "verifie_le": "2026-12-30"}`. Une recommandation relue : `{"id": "<identifiant de l’observation>", "etat": "oui", "extrait": "…", "par": "Prénom"}`.

L’identifiant d’une observation est son fichier et son rang dans ce fichier. Ajouter les nouvelles lignes à la fin, sans réordonner les anciennes.
