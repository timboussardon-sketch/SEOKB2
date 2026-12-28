# SEOKB2

Le système SEO et la base de connaissances commune de Tim, installables dans le coffre de chaque élève. SEOKB2 prend la suite du système `organikk-seo-system`. La version de distribution figure dans [VERSION](VERSION).

**[Mon TOP 21 skills SEO & GEO — catalogue public](skills-a-partager/TOP-21.md)** : sélection des 21 skills avec liens vers leurs versions maintenues et instructions d’installation.

**Pour installer ou migrer : lire [INSTALLATION.md](INSTALLATION.md).** Donner le lien de ce dépôt à un agent ne suffit pas : il doit exécuter l'installateur en ciblant le coffre de l'élève.

L'installateur ajoute la bibliothèque commune dans `.seokb/base/`, les skills dans `.claude/skills/` et les commandes de diagnostic, dashboard et mise à jour dans `.seokb/runtime/`. Les données personnelles `raw/` et les productions `wiki/` restent dans le coffre. Les remplacements sont sauvegardés ; un conflit local interrompt l'installation avant toute écriture.

Les skills distribués reprennent le pack élèves Organikk 1.5.6 avec des chemins adaptés, une collecte GEO indépendante des outils privés, et les entrées SEOKB2. Les méthodes et sources du coffre filtré complètent cette distribution. Les automatisations personnelles du Mac de Tim sont conservées dans `archives/` pour référence ; elles ne sont pas installées.

La Team Cadrage Projet (`team-cadrage`) part du coffre Obsidian. Le pilote présente l’inventaire, demande les pièces manquantes et exécute ou reprend `seo-pre-audit`. Les quatre sous-agents couvrent la connaissance commerciale, les entretiens, Search Console et les angles candidats. Le suivi commun `.seokb/runtime/teams/etat.py` enregistre les accords explicites sur le contexte, l'état initial et le dossier.

La team stratégie (skill `team-strategie`, code dans `.seokb/runtime/team/`) pilote une stratégie SEO/GEO complète phase par phase : cadrage commercial, stratégie, sélection de 5 à 10 mots-clés business, un agent par mot-clé, roadmap. Elle lance chaque spécialiste avec Claude Code ou Codex déjà installé sur le poste de l'élève et exige l'accord explicite de l'élève entre les phases. Mode d'emploi : `.seokb/base/wiki/agents/team-strategie-mode-emploi.md`. Au contrôle final validé, elle propose la Team Stratégie Contenu (skill `team-strategie-contenu`, sept agents dans `.claude/agents/`) : marque, études originales, base publique, page trust, page référence, directories, guides vers 100 000 mots, big FAQ et help doc, chaque page en six phases validées.

Python 3.10 ou supérieur et Git sont nécessaires. Aucune bibliothèque Python supplémentaire pour l'installation, le diagnostic et le dashboard. Certains workflows métier requièrent des outils, accès API, dépendances Python/Node ou données externes : leur disponibilité doit être vérifiée au lancement de la mission. Voir [CAPACITES.md](CAPACITES.md).

Le corpus reste une copie filtrée : des liens historiques peuvent viser des notes exclues pour confidentialité. L'index `wiki/index.md` liste les notes présentes. Une référence absente n'est pas une preuve consultée.

## Après installation

Depuis le coffre de l'élève :

```bash
python3 .seokb/runtime/doctor.py
python3 -X utf8 .seokb/runtime/dashboard.py --ouvrir
```

Ouvrir l'adresse localhost imprimée par le serveur. Les sections donnent accès au catalogue, au journal, aux sources, à la recherche, à la production et à la base commune. Relancer la session de l'agent après l'installation pour charger les skills.

La Team Rédaction (`/team-redaction`) produit un article à la fois. Elle fait valider le brief, la structure Hn, les données sous les Hn, la FAQ et la rédaction, puis vérifie la version finale.

Chrono, une extension Chrome (ancien nom : Temps Web), découpe la journée en tâches d'une heure avec un signal au départ, à dix minutes de la fin et à la fin, puis montre les durées tenues et dépassées. Dire « installe Chrono » à l'agent, puis suivre les étapes de [INSTALLATION.md](INSTALLATION.md).

## Prochaines mises à jour

```bash
python3 .seokb/runtime/update.py
```

Cette commande télécharge SEOKB2 et applique le même installateur avec sauvegarde et contrôle des conflits. Les anciens hooks connus sont raccordés à SEOKB2 ; aucun cron personnel n'est créé.

## Comment les notes du projet servent au brief

Indiquez le dossier du projet et les documents que l’assistant est autorisé à consulter. Il recherche les notes utiles, suit leurs liens et revient aux originaux. Pour une méthode, il distingue les étapes prévues de celles réellement observées. Pour une offre, il vérifie par exemple la date, les conditions et les exceptions.

Le dossier de travail du brief garde un relevé des pièces consultées, des faits établis et des limites. L’équipe s’en sert pour proposer les titres. Si deux tarifs se contredisent et que l’article doit donner le prix actuel, elle demande la grille en vigueur avant de préparer le plan. À la reprise d’un ancien brief, elle complète le relevé si nécessaire. La mise à jour du logiciel laisse vos notes et vos briefs en place.

## Suivi local

Au premier lancement, ajouter `--domaine exemple.test --nom "Mon projet"` si le domaine est connu. Sinon une identité locale est créée. Relancer la commande pour retrouver l’adresse. Le processus initial reste ouvert. Pour une autre copie, indiquer `--target CHEMIN_DU_COFFRE_DE_REFERENCE`. Le navigateur par défaut est configurable par BROWSER. Le port facultatif `--port` redirige vers le projet. Un port réservé occupé suspend la fiche concernée.

Le menu Site actif ajoute un site. Seul le projet principal ouvre les notes du coffre. Chaque vue client est un aperçu local, accessible aux utilisateurs du poste. Ne pas exposer le service au réseau. Garder `.seokb/suivi/` privé et hors des dépôts partagés. Pour déplacer le registre, fournir le même `--stockage CHEMIN` à la commande de lancement et au journal.

Dans Sources et contrôles, télécharger le modèle et renseigner le fichier indiqué, puis redémarrer le service. Conserver mission, domaine et date du relevé. Une ligne de contenus porte id, titre, genre et etapes (type, date, source). Utiliser redaction, validation, remise ou publication avec une URL du domaine pour la publication. Une étape annulée porte `annule: true`. Un point porte id, rubrique, titre, statut, date, détail dans `detail` et source. Les rubriques sont business, geo, indexation, interventions, plan, engagements, journal et livrables. Google attend une source et une liste jours (date, clics, impressions, position). Pour partager une ligne, autoriser explicitement `"public": true` sur celle-ci et ses étapes ou journées. Vérifier aussi les sources citées. Les actions privées suivent la procédure de `.seokb/AGENTS.md`. Leur affichage se rafraîchit toutes les 30 secondes.
