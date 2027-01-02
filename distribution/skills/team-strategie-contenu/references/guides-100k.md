# Étape 7. Guides généralistes, 100 000 mots au total

Demande de Tim du 05/12/2026 : « rédiger 100K mots au total, et rédiger des guides généralistes, les plus complets possibles », maintenue le même jour : « on garde les 100K mots ».

## Règle de comptage

- 100 000 mots sur l'ensemble des pages rédigées par la team pour le client : guides, page référence, page trust, big FAQ, help doc, pages d'études, textes des directories.
- Un mot compte quand sa page a passé `controle`. `scripts/compteur.py` fait le total.
- L'objectif ne justifie jamais une phrase : « tu n'es pas payé au nombre de mots ». Si la matière ne permet pas 100 000 mots, le bilan dit combien elle permet et ce qu'il faut aller chercher.

## Guide généraliste

Un guide couvre un sujet entier du marché du client : la trame d'un guide complet (quoi, comment, quoi faire), et sous chaque partie une donnée propre au client qui l'appuie. Ce n'est ni un article informationnel, ni une étude pure : c'est un guide appuyé par des données. La recherche web sert de contexte et de contre-analyse, jamais de corps. Pour les parties adossées à une mesure, appliquer les règles de calcul, de données et d'anonymisation de `seo-page-etude-originale`, sans ouvrir ses douze phases. Une mesure qui demande un protocole devient une étude du registre. Le guide renvoie vers la page référence, les études et les pages d'offre.

## Plan à livrer (phase de team)

`$D/07-guides.md` : tableau `guide | sujet | questions couvertes (sources) | donnée propre par partie | matière comptée (documents, verbatims, cas, études) | mots visés | pages reliées`. Une partie sans donnée propre est signalée : elle se nourrit d'une étude du registre ou part en demande au client. Les mots visés découlent de la matière comptée, jamais de la division de 100 000 par le nombre de guides. Total des guides + autres pages prévues face à 100 000.

Ordre : les guides à matière la plus riche d'abord. Un guide à matière mince attend, ou sa matière part en demande au client.

Chaque guide passe ensuite par les six phases de `phases-page.json` (`seo-workflow-article` ; `redaction-guide` si l'utilisateur demande la ligne claire).
