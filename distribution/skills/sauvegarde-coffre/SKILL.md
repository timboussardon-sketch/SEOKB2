---
name: sauvegarde-coffre
description: "Sauvegarde le coffre hors de l'ordinateur (archive ZIP dans un dossier synchronisé) et teste la restauration. « sauvegarde le coffre »."
---

# Sauvegarde du coffre

## Quand utiliser ce skill

« /sauvegarde-coffre », « sauvegarde le coffre », « backup », « restaure la sauvegarde ».

Une sauvegarde ne compte que si elle quitte l'ordinateur. Un dépôt git non poussé ou un dossier `_backups/` sur le même disque ne survivent pas à sa perte.

## Sauvegarder

Demander le dossier de destination : un dossier synchronisé (iCloud Drive, Google Drive, OneDrive, Dropbox) ou un disque externe. Ne jamais choisir à la place de l'utilisateur.

```
python -X utf8 .seokb/runtime/sauvegarde.py --destination "<dossier>"
```

Le script contrôle l'archive en la relisant, puis garde les 7 dernières (`--garder N` pour changer). Le dashboard peut rester ouvert pendant la sauvegarde.

L'archive contient :

- `raw/`, `wiki/`, `.claude/`, `CLAUDE.md`, `AGENTS.md` et l'historique git s'il existe ;
- `.seokb/suivi/` : sites suivis, relevés, journal des actions, réponses des clients et logos ;
- `.seokb/teams/` : registre et suivi des missions d'équipe ;
- `config/editorial.yaml` : le choix éditorial ;
- `.seokb/manifest.json` : la liste des fichiers installés, utile à la restauration.

Elle ne contient pas `.seokb/base/` et `.seokb/runtime/`, que l'installation remet, ni `_backups/`, `node_modules/` et les fichiers `.env*`. Elle ne contient pas non plus `.seokb/agents-quotidiens/`, `.editorial/`, `audits/`, ni un suivi déplacé avec `--stockage` : les copier à part s'ils existent.

L'archive n'est pas chiffrée. Toute personne qui l'ouvre peut lire les notes, les relevés, le journal et les réponses des clients. Choisir une destination dont l'accès est restreint, ou chiffrer l'archive avec l'outil du système.

Si le message final cite `bases_illisibles_copiees_telles_quelles`, le dire à l'utilisateur avec le nom des fichiers : ils sont dans l'archive, mais le script n'a pas pu les lire.

## Restaurer

Les commandes partent d'une copie neuve du dépôt SEOKB2, à placer hors du coffre. Elles marchent aussi sur un nouvel ordinateur.

```
git clone https://github.com/timboussardon-sketch/SEOKB2.git seokb2-distribution
python -X utf8 seokb2-distribution/scripts/sauvegarde.py --restaurer "<archive.zip>" --vers "<dossier vide>"
python -X utf8 seokb2-distribution/scripts/install.py --target "<dossier>"
python -X utf8 "<dossier>/.seokb/runtime/doctor.py"
```

La deuxième commande remet les données et réserve `.seokb/suivi/` et `.seokb/teams/` à l'utilisateur du poste. La troisième remet la bibliothèque commune et les commandes. Le diagnostic doit afficher une liste `modified_or_missing` vide.

Choisir de préférence l'emplacement d'origine du coffre. Les missions d'équipe enregistrent le chemin complet de leur dossier : ailleurs, `etat.py liste` les cherche à l'ancien endroit et une phase livrée est à relivrer avant son accord.

Une archive faite avant la version 2.17.0 se restaure avec les mêmes commandes. Elle ne contient ni le suivi, ni le registre des équipes, ni le choix éditorial. La troisième commande peut alors annoncer des conflits sur des skills plus anciens. Montrer la liste à l'utilisateur. Avec son accord, relancer la commande avec `--replace-modified` : les fichiers remplacés sont gardés dans `_backups/seokb2/`.

## Contrôle

Après la première sauvegarde, restaurer une fois dans un dossier vide, ouvrir une note et lancer le dashboard du dossier restauré, celui du coffre étant arrêté : c'est la seule preuve que la sauvegarde sert. Planifier ensuite la commande avec l'outil du système (cron, Planificateur de tâches Windows) si tu veux une sauvegarde quotidienne : rien n'est planifié par SEOKB2.
