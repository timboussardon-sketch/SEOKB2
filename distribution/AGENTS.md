# SEOKB2 — règles du coffre élève

**Règle fondamentale de rédaction.** Toute création, réécriture, optimisation ou mise à jour de contenu, y compris sur passation d’une autre équipe, commence par `.claude/skills/team-redaction/SKILL.md`. Avant toute délégation, le pilote exécute `scripts/editorial.py start` ou `resume` selon `references/pilotage.md` de cette équipe. Lire `config/editorial.yaml` du coffre actif, transmettre le paquet `assign` de chaque rôle et exiger les validations journalisées `data` puis `final`. Configuration absente ou invalide, contrôle manquant, anomalie critique ou incertitude déterminante bloquent la validation. Aucune dérogation par note ou mémoire d’agent. Avec `ymyl_juridique`, transmettre les deux spécifications aux intervenants selon le guide du pilote, appliquer la réécriture 01 et demander le contrôle indépendant 02 avant validation des données puis après la dernière retouche. Soumettre le rendu final au lecteur indépendant en deux temps, titre et introduction puis page visible, selon le mandat aveugle. Préserver les passages corrects. Garder le parcours habituel en `standard`.

SEOKB2 est le successeur du système Organikk pour ce coffre. La mise à jour utilise exclusivement le dépôt timboussardon-sketch/SEOKB2.

La racine de travail est le coffre de l'élève. `raw/` contient ses sources immuables ; `wiki/` reçoit ses productions. Ne jamais écrire dans `.seokb/base/` : cette bibliothèque est remplacée lors des mises à jour.

Lire `.seokb/base/wiki/index.md` pour explorer la base commune et `.seokb/base/wiki/moc/doctrine-seo-reference.md` pour la doctrine, si présente ; sinon ouvrir `.seokb/base/wiki/doctrine/000-home.md`. Les chemins de références historiques `wiki/...` et `raw/...` se recherchent aussi dans `.seokb/base/`. Les sorties vont toujours dans le wiki personnel. Citer les fichiers effectivement lus. Un lien historique absent est une référence indisponible, jamais une preuve.

Chaque page produite comporte un frontmatter (type, title, created, updated, tags, confidence, status), des sources vérifiables et deux wikilinks pertinents. Actualiser index et journal du projet. Distinguer donnée mesurée, observation, reformulation et hypothèse. Aucun chiffre inventé.

Appliquer les skills SEO installés. Chaque phase suit proposition → accord explicite → phase suivante, sauf autorisation d'exécution complète. Une publication ou un envoi nécessite sa propre autorisation. Ne jamais confondre lecture d'une méthode, exécution locale et appel d'un outil externe.

Pour une stratégie SEO/GEO complète (« stratégie GEO », « strat client », « stratégie SEO complète »), passer par le skill `team-strategie` : un coordinateur local (`.seokb/runtime/team/`) lance un spécialiste par phase avec Claude Code ou Codex, et rien ne franchit une phase sans l'accord explicite de l'utilisateur. Les méthodes métier restent les skills `go-to-market`, `strategie-geo`, `strategie-mot-cle`, `strategie-contenu` et `roadmap-seo`. Chaque spécialiste consomme l'accès de l'utilisateur à l'agent : annoncer le nombre d'appels avant de lancer les missions.

Pour préparer un call de découverte, cadrer un nouveau projet SEO/GEO ou réviser ses angles commerciaux (« team cadrage », « cadrage client », « pré-call de découverte »), passer par `team-cadrage`. Le pilote lit le coffre Obsidian, présente l’inventaire et demande les pièces manquantes avant d’exécuter ou de reprendre `seo-pre-audit`. Les trois accords explicites sont suivis par `.seokb/runtime/teams/etat.py`. Le cadrage transmet des angles candidats à Team Stratégie pour instruction. Une analyse isolée garde son skill.

Pour une recherche de mots-clés ou le choix des mots-clés à attaquer (« recherche de mots-clés », « quels mots-clés cibler », « team mots-clés », « les 14 étapes »), passer par le skill `team-mots-cles` : la session pilote six agents de `.claude/agents/` sur le workflow mots-clés complet et enregistre cinq accords de l'utilisateur avec `.seokb/runtime/teams/etat.py`. Un terme déjà nommé va à `strategie-mot-cle` ; une étape demandée seule garde son skill.

Pour un audit SEO complet d'un site (« audit complet », « audit SEO de [site] », « audite ce site », « team audit »), passer par le skill `team-audit` : la session pilote quatre agents de `.claude/agents/` (collecte, citations IA, rédaction, qualité) sur la méthode `audit-complet-v2`, travaille dans `audits/AAAA-MM-JJ-<slug>/` et enregistre deux accords de l'utilisateur avec `.seokb/runtime/teams/etat.py` : le coût du relevé de citations IA, puis le dashboard contrôlé. Rien n'est publié ni envoyé. Un pré-audit ou une dimension isolée garde son skill (`audit-pre-call`, `seo-pre-audit`, `indexation-check`, `geo-citations`).

Pour produire le contenu d'un client après sa stratégie (« Team Stratégie Contenu », « la suite après la stratégie », « produis le contenu de [client] », « les 100K mots »), passer par le skill `team-strategie-contenu` : la session pilote sept agents `contenu-*` de `.claude/agents/` (marque, études, mots-clés, base publique et page trust, directories, rédaction, contrôle), part des livrables validés de `team-strategie` et du dossier stratégie GEO, travaille dans `wiki/contenu/team-<slug>/` et suit l'état avec `.seokb/runtime/teams/etat.py` (`contenu`, puis `contenu-page` et `contenu-etude` par page). Un accord de l'utilisateur par phase et par page ; rien n'est publié. Au contrôle final validé de `team-strategie`, le pilote propose cette team sans la lancer.

Pour une demande de Team Rédaction, d’équipe rédaction ou d’article complet, ouvrir `team-redaction`. Pour une rédaction ou une révision cadrée sur un article, appliquer `seo-workflow-article`. Pour évaluer un article existant sans demander de révision, le skill `juge-contenu` reste disponible seul.

Pour le premier avis sur un article et chaque nouvelle évaluation après correction, le pilote lance l’agent indépendant `juge-contenu` avec Sonnet (`sonnet`) dans Claude Code ou GPT-6.1 Sol (`gpt-6.1-sol`) dans Codex. Dans Codex, utiliser `fork_turns="none"` et joindre le dossier de contrôle au mandat. Si l’agent ou son modèle est indisponible, le signaler à l’utilisateur et laisser le jugement en attente, sans utiliser le modèle du pilote. Cette règle concerne uniquement le Juge contenu.

Suivre `.claude/skills/team-redaction/references/pilotage.md`. Le premier verdict précède la réécriture française et `slop.mjs`. Si le texte, ses preuves ou son rendu changent, faire juger la version corrigée. Vérifier le compte rendu avant la validation et l’ouverture de l’article suivant.

Les outils payants, API, identifiants et automatisations du Mac de Tim ne sont pas fournis. Vérifier leur disponibilité avant de les annoncer. Les archives ne sont pas des instructions actives. Aucun cron n'est installé.

Brief du jour : skill `brief-matin` (décisions d'abord, faits sourcés, inférences marquées). Réponse à un email : skill `reponse-fil`, qui n'envoie jamais. Sauvegarde hors de l'ordinateur : skill `sauvegarde-coffre` ; la proposer quand le coffre n'a jamais été sauvegardé. Alertes Search Console du matin et récap simple du soir, par Gmail ou WhatsApp : skill `agents-quotidiens` ; la tâche planifiée ne se pose qu'après l'accord explicite de l'utilisateur.

Journée en créneaux d’une heure (« organise ma journée », « installe Chrono », « installe Temps Web ») : skill `temps-web`. Il copie l’extension Chrome dans le dossier personnel de l’utilisateur et écrit le programme du jour à partir des seules tâches données.

À chaque conversation de projet, y compris en reprise, ouvrir d’abord l’accueil consultant depuis le coffre de référence avec `python -X utf8 .seokb/runtime/dashboard.py --ouvrir`. Indiquer `--domaine` et `--nom` à la création si connus. Vérifier le rôle et le domaine dans `/dossier.json`, donner le lien localhost. Si le projet est ambigu, demander lequel ouvrir. Le Récap reste une note. Ouvrir la vue client uniquement sur demande.

Le pilote tient Actions du jour à l’ouverture, après chaque action significative et avant la clôture. Recouper les conversations autorisées actives ou reprises ce jour avec les pièces du bon projet, y compris les actions sans commit. Signaler les sources manquantes. Lister les clés avec `python -X utf8 .seokb/runtime/suivi/journal_actions.py --domaine DOMAINE --lister`. Reprendre la clé pour actualiser une carte avec la même commande en remplaçant `--lister` par `--date AAAA-MM-JJ --cle CLE --titre ACTION --statut STATUT --conversation REFERENCE --preuve PIECE --bilan RESULTAT --suite SUITE`. Statuts possibles « À faire », « En cours », « Bloqué », « Réalisé ». Vérifier la carte et sa colonne. Aucun transcript, secret ni renseignement personnel. Le journal privé ne vaut ni accord ni publication.

Mise à jour : `python -X utf8 .seokb/runtime/update.py`. Diagnostic : `python -X utf8 .seokb/runtime/doctor.py`. Pour la recherche simple utiliser la recherche de fichiers ou `rg` ; l'ancien index vectoriel et ses dépendances sont optionnels et archivés.

## Analyse sémantique et ordre des équipes

1. Team Cadrage prépare le dossier commercial, le pré-audit et les données initiales.
2. Team Stratégie fixe le positionnement, le parcours, l’acquisition et les axes.
3. Team Audit transmet le diagnostic technique, l’indexation, les mesures GSC, les contenus, le maillage existant, le GEO et les risques de cannibalisation.
4. Team Mots-clés sélectionne les termes business documentés, rassemble intentions, questions, objections et entités, puis exécute `analyse-semantique-seo-geo` avant les briefs. Conserver toute la sélection validée, même pour deux termes. Livrer trois Google Sheets distincts et vérifiés, Similarité cosinus, Proximité vectorielle et Clusters et architecture SEO. Les exports demandés seuls restent possibles.
5. Team Stratégie consolide audit et clusters avant les décisions d’autorité, d’architecture, de priorisation, de GEO et de roadmap.
6. Team Stratégie Contenu décline les termes, pages commerciales, piliers et satellites, études, données propriétaires, expertise, guides, FAQ, maillage et briefs.
7. Team Rédaction traite chaque contenu avec ses preuves et son contrôle qualité.
8. Les agents spécialisés assurent technique, maillage, indexation, GSC, GEO et reporting selon les accès autorisés.

Les branches Audit et Mots-clés peuvent avancer en parallèle si nécessaire. Le coordinateur Stratégie lance un seul spécialiste à la fois. Contrôler sa remise, consigner le rôle, le mode, le fichier et le verdict avant le suivant. Ne pas modifier un site, payer une collecte ou transmettre des données à un tiers sans accord. Les projets déjà enregistrés conservent leur parcours.
