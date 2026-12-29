# Installation et migration vers SEOKB2

## Profil de rédaction

Pour initialiser un coffre avec un choix validé, ajouter `--editorial-profile standard` ou `--editorial-profile ymyl_juridique` à la commande d’installation. Sans choix, une installation technique reste possible. Le pilote bloque toute validation éditoriale si `config/editorial.yaml` est absent ou invalide. Ne jamais deviner le profil. La migration conserve le fichier existant, hors manifeste. Un choix contradictoire ou un lien symbolique est refusé.

Le diagnostic `python3 .seokb/runtime/doctor.py` affiche la rubrique `editorial` séparément de l’intégrité de l’installation. Le pilote de `.claude/skills/team-redaction/references/pilotage.md` exige le contrôle du profil à chaque commande. Garder `.editorial/` privé, hors publication, export et partage. La suppression d’un profil ne permet aucune validation automatique.

## Prérequis

Python 3.10+, Git et accès au dépôt GitHub SEOKB2. Sous Windows, utiliser `py -3` si la commande `python3` n'existe pas. L'accès au dépôt privé peut demander d'accepter son invitation, puis `gh auth login` et `gh auth setup-git`.

## Migration d'un coffre Organikk 1.5.5 ou 1.5.6

Fermer les autres sessions d'agent qui écrivent dans le coffre. Depuis un dossier distinct du coffre :

```bash
git clone https://github.com/timboussardon-sketch/SEOKB2.git seokb2-distribution
python3 seokb2-distribution/scripts/install.py --target "/chemin/vers/mon-coffre" --dry-run
python3 seokb2-distribution/scripts/install.py --target "/chemin/vers/mon-coffre"
```

Remplacer le chemin par le dossier qui contient le `raw/` et le `wiki/` de l'élève. Ne pas viser le dossier de distribution. Une installation neuve utilise les mêmes commandes avec un dossier vide ou inexistant.

L'installateur préserve les sources, les notes, les paramètres et les skills personnels. Il remplace les skills identifiés comme identiques à l'ancien pack installé, puis raccorde les hooks historiques connus. L'ancien pack reste présent pour historique, mais la commande de mise à jour utilise SEOKB2. Les blocs d'instructions SEOKB2 sont ajoutés aux instructions existantes.

En cas de conflit, rien n'est installé. Lire les chemins indiqués et comparer les modifications personnelles. `--replace-modified` permet, après choix explicite, de sauvegarder puis remplacer ces fichiers. Ne pas ajouter ce drapeau par défaut.

## Vérification

Depuis le coffre ciblé :

```bash
python3 .seokb/runtime/doctor.py
python3 -X utf8 .seokb/runtime/dashboard.py --ouvrir
```

Le diagnostic doit indiquer `2.18.1`, le dépôt `timboussardon-sketch/SEOKB2` et une liste vide `modified_or_missing`. Le dashboard ouvre la vue consultant du projet. Le lien « Notes du coffre » donne accès aux notes et à la base commune. Relancer l'agent pour charger les skills.

## Texte à donner à l'agent de l'élève

> Installe SEOKB2 depuis https://github.com/timboussardon-sketch/SEOKB2 dans mon coffre actuel. Lis INSTALLATION.md. Clone le dépôt dans un dossier distinct, identifie la racine de mon coffre et lance scripts/install.py avec --target, d'abord en --dry-run puis réellement si aucun conflit n'apparaît. Préserve mes notes et réglages. N'utilise pas l'ancien script de mise à jour Organikk pour cette migration. Vérifie la version et le dépôt avec doctor.py, lance le dashboard et donne-moi son lien local vérifié. Si un conflit apparaît, présente les fichiers concernés avant tout remplacement forcé.

## Retour arrière

Chaque installation affiche un dossier `_backups/seokb2/<date>/`, contenant les versions remplacées et `rollback.json`. Avant de restaurer, sauvegarder les modifications faites après cette installation : le retour arrière rétablit les fichiers de cette sauvegarde.

```bash
python3 seokb2-distribution/scripts/install.py --target "/chemin/vers/mon-coffre" --rollback "/chemin/vers/mon-coffre/_backups/seokb2/DATE"
```

Restaurer les sauvegardes dans l'ordre inverse des installations. L'installateur de distribution doit rester disponible pour cette commande.

## Analyse sémantique SEO et GEO

La mise à jour installe le skill et ses scripts, sans installer de logiciel externe. Pour cette analyse, utiliser un environnement Python 3.11 ou plus récent et installer si autorisé `numpy scipy scikit-learn openpyxl` dans cet environnement. Pour le coordinateur, définir `SEOKB_SEMANTIC_PYTHON` avec le chemin absolu de son interpréteur si différent du Python courant. Pour reproduire une analyse, conserver la version exacte du modèle, ses appuis, l’ordre des textes et le snapshot.

Le générateur XLSX requiert Node et le moteur de tableurs Codex. Si la détection locale échoue, définir `CODEX_PRIMARY_RUNTIME_NODE` avec le chemin de Node et `CODEX_PRIMARY_RUNTIME_NODE_MODULES` avec le dossier node_modules qui contient @oai/artifact-tool. Vérifier les prérequis depuis le coffre avec le Python retenu.

```sh
python -X utf8 .claude/skills/analyse-semantique-seo-geo/scripts/environnement.py
```

Sans moteur, le calcul seul reste possible avec cosinus.py. Sans accès Google autorisé, garder les classeurs locaux vérifiés et indiquer que les documents Google ne sont pas livrés. Ne pas envoyer le corpus à un tiers sans accord. Voir le guide architecture.md du skill pour les options, le format de revue et les contrôles.

## Chrono, le minuteur de la journée

Chrono est une extension Chrome, appelée Temps Web jusqu'à la version 2.15.0. Elle affiche les tâches du jour, une heure chacune, et sonne au départ, quand il reste dix minutes, puis à la fin. Une tâche finie affiche sa durée. L'onglet Bilan montre en couleur les tâches tenues, en vert, et les dépassements, qui virent au rouge. Les tâches restent sur l'ordinateur.

1. Dire « mets à jour SEOKB2 » à l'agent, puis relancer la session.
2. Dire « installe Chrono ». L'agent crée le dossier `temps-web` dans le dossier personnel et donne son chemin.
3. Dans Chrome, ouvrir `chrome://extensions` et activer « Mode développeur », en haut à droite.
4. Cliquer sur « Charger l'extension non empaquetée » et choisir le dossier `temps-web`.
5. Cliquer sur l'icône Extensions (la pièce de puzzle), puis sur « Épingler » à côté de Chrono.
6. Ouvrir Chrono et tester les trois sons, en bas.

Sans passer par l'agent, l'étape 2 se fait depuis le coffre avec `python3 -X utf8 .claude/skills/temps-web/scripts/installer.py`.

Pour remplir la journée, ajouter les tâches dans l'extension ou les dicter à l'agent :

> Organise ma journée : article à 9 h, préparation du call à 10 h 30, posts à 14 h.

Chrome doit rester ouvert pour sonner. Le dossier `temps-web` doit rester à sa place. Si aucune notification n'apparaît, autoriser Google Chrome dans les réglages de notifications du Mac ou de Windows. Après une mise à jour de SEOKB2, redire « installe Chrono », puis ouvrir l'extension : le programme du jour est gardé. Si Temps Web est déjà dans Chrome, refaire seulement cette étape : le nom et le logo changent tout seuls. Si l'ancien nom reste affiché, fermer puis rouvrir Chrome.

## Suivi local

Au premier lancement, ajouter `--domaine exemple.test --nom "Mon projet"` si le domaine est connu. Sinon une identité locale est créée. Relancer la commande pour retrouver l’adresse. Le processus initial reste ouvert. Pour une autre copie, indiquer `--target CHEMIN_DU_COFFRE_DE_REFERENCE`. Le navigateur par défaut est configurable par BROWSER. Le port facultatif `--port` redirige vers le projet. Un port réservé occupé suspend la fiche concernée.

Le menu Site actif ajoute un site. Seul le projet principal ouvre les notes du coffre. Chaque vue client est un aperçu local, accessible aux utilisateurs du poste. Ne pas exposer le service au réseau. Garder `.seokb/suivi/` privé et hors des dépôts partagés. Pour déplacer le registre, fournir le même `--stockage CHEMIN` à la commande de lancement et au journal.

Dans Sources et contrôles, télécharger le modèle et renseigner le fichier indiqué, puis redémarrer le service. Conserver mission, domaine et date du relevé. Une ligne de contenus porte id, titre, genre et etapes (type, date, source). Utiliser redaction, validation, remise ou publication avec une URL du domaine pour la publication. Une étape `attente` signale une validation attendue et place le contenu dans À traiter, jusqu’à ce que `finAttente` porte la date de la réponse. Une étape annulée porte `annule: true`. Un point porte id, rubrique, titre, statut, date, détail dans `detail` et source. Ajouter `responsable` s’il est connu : « Client » ou le nom du projet confie le point au client. Les rubriques sont business, geo, indexation, interventions, plan, engagements, journal et livrables. Google attend une source et une liste jours (date, clics, impressions, position). Pour partager une ligne, autoriser explicitement `"public": true` sur celle-ci et ses étapes ou journées. Vérifier aussi les sources citées. Les actions privées suivent la procédure de `.seokb/AGENTS.md`. Leur affichage se rafraîchit toutes les 30 secondes.

La Vue d’ensemble range le travail et les résultats en trois colonnes : À traiter en rouge, En cours en gris, Acquis en vert. Un clic sur une carte ouvre son détail. Le statut d’un point est libre et décide de sa colonne. « Publié », « Validé » ou « Réalisé » va dans Acquis. « Bloqué », « En retard » ou « À valider » va dans À traiter. « À publier », « Proposé » ou « Mise en ligne prévue » va dans En cours. Un point annulé n’y figure pas. Chez le client, le rouge signale seulement sa réponse attendue, une validation attendue ou un chiffre en baisse. « Bloqué », « À relancer » et « Relance à faire » s’y lisent « En cours ». Tout autre statut d’un point public y est lu tel quel. La période choisie en haut de page vaut pour toutes les pages : 7 jours, 28 jours, 91 jours ou Tout, 28 jours au départ. Un point ouvert reste affiché quelle que soit la période.

Le client peut répondre depuis sa vue à un point public qui lui est confié : « Je valide », « C’est fait », « Il me faut un autre délai » ou « J’ai une question ». Sa réponse s’affiche avec sa date dans les deux vues, et il peut la changer ou la retirer. Une fois la demande traitée, le consultant clique sur « Redemander une réponse ». Si le titre ou le détail du point change, une nouvelle réponse est attendue. Deux limites : le client répond sur cet ordinateur, par exemple pendant un rendez-vous, et la réponse n’indique pas qui l’a saisie. Les réponses sont gardées dans `.seokb/suivi/reponses.sqlite`. Un export CSV reprend l’état du point, sans la remarque du client.

Le dashboard affiche le logo du site suivi. À l’ajout d’un site ou au démarrage, il lit depuis cet ordinateur le `robots.txt` puis la page d’accueil du site, et garde l’image dans `.seokb/suivi/icones/`. Il s’arrête si le site refuse. Un logo introuvable est recherché de nouveau après sept jours. Un site sans logo reçoit un carré bleu, qui sert aussi d’icône d’onglet à tous les projets. Dans Fiche de mission, le consultant peut choisir « Logo du site », « Carré bleu » ou « Choisir une image », de 512 Ko au plus.

La sauvegarde du coffre, skill `sauvegarde-coffre`, contient `.seokb/suivi/` : relevés, journal, réponses des clients et logos. Elle contient aussi le registre des équipes et le choix éditorial. L’archive n’est pas chiffrée : la garder dans un dossier à accès restreint. Un suivi déplacé avec `--stockage` n’y est pas et se copie à part.
