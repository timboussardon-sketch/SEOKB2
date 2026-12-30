---
name: tableau-de-bord-projet
description: Ouvrir le dashboard consultant du projet, tenir son relevé et ses actions du jour, puis montrer la vue client sur demande.
---
# Tableau de bord SEOKB2
Depuis le coffre installé, lancer `python -X utf8 .seokb/runtime/dashboard.py --ouvrir`. Au premier lancement, ajouter `--domaine` et `--nom` s'ils sont connus.
La commande imprime l'adresse localhost de la vue consultant. Vérifier dans `/dossier.json` que le rôle est `consultant` et que le domaine est le bon, puis donner le lien. Ouvrir la vue client uniquement sur demande.

Le dashboard affiche ce qui est enregistré dans `.seokb/suivi/` :

- le relevé `suivi.json` du site : contenus, points et mesures Google. Le menu Sources et contrôles donne son modèle et son emplacement. Redémarrer le dashboard après l'avoir modifié ;
- les actions du jour, inscrites avec `journal_actions.py` selon `.seokb/AGENTS.md` ;
- les réponses du client, saisies dans sa vue.

Une note du coffre n'alimente pas ces pages. Pour qu'un contenu ou un point y figure, l'inscrire dans le relevé avec sa date et sa source. Le partager avec le client seulement par `"public": true`.

La page Résultats business affiche l’historique déposé par `team-performance` : demandes, clients et chiffre d’affaires par origine. Le client ne le voit qu’après le clic « Partager avec le client ».

Le lien « Notes du coffre », réservé au projet principal, donne accès à `wiki/`, `raw/` et `.seokb/base/wiki/`. Garder `wiki/pilotage/recap.md` à jour avec la mission, les preuves, les blocages et la prochaine action : c'est une note de reprise, le dashboard n'en tire pas le suivi.

Le dashboard reste ouvert pendant son usage ; il faut le relancer après son arrêt. Aucun démarrage automatique n'est installé.
