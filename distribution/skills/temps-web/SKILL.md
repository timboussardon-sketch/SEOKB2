---
name: temps-web
description: "Chrono (ancien nom : Temps Web), le minuteur de la journée dans Chrome : une heure par tâche, un signal au départ, un ding à dix minutes de la fin, un signal à la fin, puis la durée réelle et un bilan des dépassements. « installe Chrono », « installe Temps Web », « mets à jour Chrono », « organise ma journée », « ajoute une tâche à ma journée »."
---

# Chrono

Extension Chrome, appelée Temps Web jusqu'à SEOKB2 2.15.0. Le skill et le dossier gardent le nom `temps-web` : Chrome reconnaît l'extension à l'emplacement de son dossier. Ne pas le renommer ni le déplacer.

Elle affiche les tâches du jour, une heure chacune, avec dix minutes de pause entre deux. Une tâche finie affiche sa durée, pauses déduites. L'onglet Bilan montre une case par tâche commencée dans la journée : verte si la durée prévue est tenue, puis de plus en plus rouge jusqu'à 30 minutes de dépassement. Les tâches restent sur l'ordinateur : l'extension ne contacte aucun service.

## Installer ou mettre à jour

Depuis la racine du coffre :

```bash
python3 -X utf8 .claude/skills/temps-web/scripts/installer.py
```

Sous Windows, utiliser `py -3` si `python3` n'existe pas. Le script copie l'app dans le dossier `temps-web` du dossier personnel et affiche son chemin. Il garde le programme déjà écrit. Si le dossier contient autre chose, il s'arrête : demander à l'utilisateur quel emplacement prendre, puis utiliser `--dossier CHEMIN`.

Le chargement dans Chrome se fait à la main, une seule fois. Donner ces étapes avec le chemin affiché :

1. Ouvrir `chrome://extensions` et activer « Mode développeur », en haut à droite.
2. Cliquer sur « Charger l'extension non empaquetée » et choisir le dossier `temps-web`.
3. Cliquer sur l'icône Extensions (la pièce de puzzle), puis sur « Épingler » à côté de Chrono.
4. Ouvrir Chrono et tester les trois sons, en bas.

Le dossier doit rester à sa place : Chrome lit l'app dedans. Après une mise à jour de SEOKB2, relancer la commande, puis ouvrir l'extension : elle prend la nouvelle version. Les tâches du jour sont gardées. Si l'ancienne version reste affichée, fermer puis rouvrir Chrome.

## Organiser la journée

1. Lister les tâches citées par l'utilisateur. S'il n'en donne aucune, les lui demander. Ne pas en inventer.
2. Placer une tâche par créneau de 60 minutes, avec 10 minutes entre deux. Garder les heures imposées par l'utilisateur. Le premier départ se place après l'heure actuelle.
3. Écrire `taches.json` dans le dossier de l'app, à la date locale du jour :

```json
{
  "jour": "2026-01-05",
  "version": 1,
  "taches": [
    { "id": "article", "titre": "Article de la semaine", "note": "facultatif", "debut": "09:00", "minutes": 60, "etapes": ["micro-tâche facultative"] }
  ]
}
```

4. Vérifier le fichier avec `python3 -m json.tool`. Un fichier illisible est ignoré par l'extension, sans message.
5. Donner la liste des créneaux. L'extension relit le fichier chaque minute.

Pour changer le programme en cours de journée, augmenter `version` et garder les `id`. Une tâche commencée et une tâche ajoutée à la main dans l'extension sont conservées. `titre` fait 80 caractères au plus, `debut` s'écrit `HH:MM`.

## Si un signal manque

- Chrome doit être ouvert et l'ordinateur en marche. Après une mise en veille, le signal part au réveil.
- Pas de son : le tester en bas de l'extension, puis vérifier le volume.
- Pas de notification : autoriser Google Chrome dans les réglages de notifications du Mac ou de Windows.
