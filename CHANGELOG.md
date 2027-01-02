# Versions

## 2.20.0

Les études originales suivent maintenant une méthode de recherche en douze phases, de l’exploration du sujet jusqu’aux livrables reproductibles. `seo-page-etude-originale` la contient en entier. Les agents de la Team Stratégie Contenu l’appliquent dans les neuf phases d’état déjà connues, avec un accord de l’utilisateur à chaque phase.

- Avant la collecte : les études existantes, une matrice de faisabilité et un protocole daté, dont une copie figée est soumise à l’accord.
- Avant la rédaction : des calculs par scripts, des tests de robustesse et une relecture critique. Un problème critique ou majeur non corrigé bloque la page.
- Avec la page : un registre qui relie chaque affirmation à sa preuve, les données diffusables, les limites et les pistes des prochaines études.
- `geo-research` garde le choix des études, la citation par les IA, la diffusion et le suivi.
- Un guide appuyé par une mesure reprend les règles de calcul, de données et d’anonymisation, sans ouvrir les douze phases.

Les études ouvertes gardent leur état, leur protocole et leurs accords. Si les résultats sont validés et la page pas encore rédigée, l’agent ajoute d’abord les tests de robustesse et la relecture critique. Une étude déjà contrôlée n’est pas reprise.

Aucune étude réelle n’a encore suivi cette méthode. Certaines analyses demandent `pandas`, `scipy`, `statsmodels` ou `matplotlib`, que SEOKB2 n’installe pas.

## 2.19.2

Les skills `copywriting`, `emails`, `redaction-guide` et `copy-editing` gardent eux aussi les explications, les détails sourcés et les liens entre les faits. La passe destructive y retire toujours les répétitions et les généralités. La 2.19.1 avait appliqué cette règle à la Team Rédaction, à `redaction-anti-ia`, à `redaction-naturelle` et à l’agent `contenu-redaction`, et elle avait oublié ces quatre skills.

## 2.19.1

La Team Rédaction explique maintenant avec des phrases construites et complètes, et ne laisse rien à deviner au lecteur. La règle est dans `team-redaction/references/phrases-completes.md`. Le pilote la joint au mandat de chaque agent, sauf à celui du lecteur de compréhension. Le vérificateur et le Juge contenu rendent au rédacteur tout passage que le lecteur devrait deviner.

La passe destructive retire toujours les répétitions, les généralités et les conclusions de section. Elle garde les explications, les détails sourcés et les liens entre les faits, même si le texte n’est pas plus court. `redaction-anti-ia`, `redaction-naturelle` et l’agent `contenu-redaction` suivent cette règle.

Les missions ouvertes reprennent sans changement.

## 2.19.0

Nouvelle Team Performance (`/team-performance`), la revue mensuelle des pages d’un client. Elle rapproche les réponses des IA, les sessions, les demandes et les ventes. Chaque demande reçoit une seule origine : directement attribuable, assistée, déclarative ou non attribuable. Une citation ou une coïncidence de dates n’attribue jamais une vente.

Chaque mois, elle relit les engagements du mois précédent, juge les hypothèses des actions mises en ligne, garde les résultats indécidables et propose les priorités à revoir. Un enseignement reste propre au client, sauf accord pour le généraliser sans élément identifiant.

- La revue se lance à la main. Aucune tâche planifiée n’est installée.
- Les données restent dans `.seokb/performance/`, exclues de Git et ajoutées à la sauvegarde du coffre.
- La page Résultats business du dashboard affiche cet historique. Le client le voit seulement après « Partager avec le client ».
- Le reporting client exécute les blocs dans l’ordre 1, 3, 4, puis 2 : la stratégie se révise après le relevé de citations du mois. L’ordre du document remis ne change pas.
- `geo_obs.py` lit et compare des relevés de réponses IA déjà faits, sans appel réseau.
- Sous Windows, le calendrier de la revue demande `python -m pip install tzdata`.

Pour essayer sans données : `python3 -X utf8 .claude/skills/team-performance/scripts/performance.py demo`. Après la mise à jour, arrêter le dashboard ouvert puis le relancer.

## 2.18.1

Windows : les accents ne sont plus abîmés à la mise à jour. S’ils le sont déjà, les copies d’avant sont dans `_backups/seokb2/`.

L’installateur lisait `CLAUDE.md`, `AGENTS.md` et `.claude/settings.json` avec l’encodage par défaut de Windows, puis les réécrivait en UTF-8 : « Méthode » devenait « MÃ©thode », un peu plus à chaque passage. Avec certains caractères, dont le guillemet `”`, la mise à jour s’arrêtait sur une erreur `charmap` sans rien modifier. Un fichier qui n’est pas en UTF-8 est maintenant refusé avec son chemin : l’enregistrer en UTF-8 puis relancer.

Pour réparer des accents déjà abîmés, recopier à la main `CLAUDE.md`, `AGENTS.md` et `.claude/settings.json` depuis `_backups/seokb2/`, en prenant pour chaque fichier la copie la plus récente aux accents intacts, puis refaire les modifications apportées depuis. Ne pas utiliser `--rollback`, qui annulerait aussi la mise à jour.

## 2.18.0

Le pré-audit sort maintenant trois pages en tableaux de couleur : le document complet du call, une fiche d’un écran et un tableau à montrer au prospect. Elles remplacent l’ancien document à sections. Copier `modele/exemple.json`, remplacer son contenu, mettre le nom de sa société dans `auteur`, puis lancer `modele/rendre.py`. La collecte et les règles de preuve ne changent pas. La Team Cadrage reprend le relevé des preuves. Les pré-audits déjà écrits restent en place.

## 2.17.0

Le dashboard affiche le logo du site suivi et range le travail en trois colonnes : À traiter en rouge, En cours en gris, Acquis en vert. La période se choisit en un clic et vaut pour toutes les pages. Le client peut répondre depuis sa vue à un point qui lui est confié, et sa réponse reste enregistrée sur l’ordinateur. Une action garde sa clé jusqu’à sa clôture. Pour trouver le logo, le dashboard lit la page d’accueil du site suivi. Après la mise à jour, arrêter le dashboard ouvert puis le relancer.

La sauvegarde du coffre contient maintenant les sites suivis, leurs relevés, le journal, les réponses des clients, le registre des équipes et le choix éditorial. L’archive n’est pas chiffrée : la garder dans un dossier à accès restreint. Les commandes de restauration du skill `sauvegarde-coffre` sont corrigées. Le bandeau de la page Notes du coffre passe en blanc et gris.

## 2.16.0

Temps Web s’appelle maintenant Chrono et affiche la durée réelle de chaque tâche : dire « installe Chrono » après la mise à jour, puis ouvrir l’extension. Un onglet Bilan montre une case par tâche, verte si la durée prévue est tenue, de plus en plus rouge si elle est dépassée. Le logo change. Le dossier reste `temps-web` et les tâches du jour sont gardées.

## 2.15.0

Temps Web découpe la journée en tâches d’une heure dans Chrome, avec un signal au départ, un ding à dix minutes de la fin et un signal à la fin : dire « installe Temps Web » après la mise à jour. Les étapes sont dans INSTALLATION.md. Le skill `temps-web` remplit aussi le programme du jour à partir de « organise ma journée ».

## 2.14.0

Le dashboard ouvre le suivi consultant du projet avec les actions du jour en colonnes et une vue client séparée. La production distingue les contenus non publiés. Les notes et la recherche restent accessibles au consultant.

## 2.13.2

Avant de proposer un plan, le brief reconstitue la méthode ou les faits du projet à partir des notes Obsidian et des documents d’origine. À la reprise, l’équipe vérifie les sources déjà réunies et signale les informations décisives qui manquent.

## 2.13.1

Le Juge contenu utilise Sonnet sur Claude Code et GPT-6.1 Sol sur Codex pour le premier avis et chaque nouvelle évaluation après correction. Si le modèle prévu est indisponible, le pilote le signale et laisse le jugement en attente. Les autres agents conservent leur modèle.

## 2.13.0

La Team Stratégie reprend les preuves approuvées du coffre, révise les phases touchées et remet les transmissions locales par action. Les résultats GEO distinguent réponses valides, erreurs et mesures absentes. Les workflows 1 à 4 et leurs dossiers conservent leur moteur et leurs accords. Le catalogue TOP-21 du publié reste disponible.

## 2.12.4

Le profil rédactionnel juridique joint cinq références Recours et conserve le vocabulaire métier dans tout le guide. Les lecteurs étayent séparément la compréhension de l’introduction et celle de la page par des questions, réponses et citations vérifiables.

## 2.12.3 — candidat local

En profil juridique, la réécriture conserve les termes exacts et explique leur effet lorsque le contexte l’exige. La validation du rendu final exige un troisième avis indépendant sur la compréhension. Le lecteur découvre le titre et l’introduction seuls, puis la page entière. Les trois avis et la trace de réécriture portent sur le même rendu.

Les missions juridiques dont les règles ont changé conservent leurs preuves. Le pilote reprend le travail sous un nouvel identifiant et obtient les avis sur les règles à jour.

## 2.12.2 — candidat local

Les nouvelles missions juridiques requièrent un audit d’omissions indépendant avant l’accord sur les données et après la dernière retouche du texte. Le contrôle de couverture détecte un passage manquant même lorsque la condition reste à instruire. Dans un worktree, la vérification de la fraîcheur prend en compte les mises à jour du dépôt Git commun.

## 2.12.1 — candidat local

En profil juridique, la validation finale exige deux avis indépendants sur le même texte, les mêmes sources et le même rendu. Le journal conserve la preuve du contrôle des omissions et les changements de version rouvrent les contrôles.

## 2.12.0 — candidat local

La Team Rédaction charge le profil du coffre avant toute délégation. Le profil standard conserve le parcours habituel. Le profil juridique ajoute les deux spécifications, la vérification des versions, deux avis indépendants et la reprise des contrôles sur preuve. L’installation préserve le choix local.

## 2.11.0 — 2026-12-14

L’auditeur d’omissions contrôle la couverture des connaissances indispensables avant la validation des données et avant le jugement éditorial final.

## 2.10.0 — 2026-12-14

La Team Mots-clés livre trois analyses après la sélection business et avant les briefs, puis la Team Stratégie rapproche les clusters de l’audit.

Similarité cosinus, proximité vectorielle et architecture SEO partagent un corpus. Le nouveau parcours conserve les termes validés sans quota arbitraire. Les dossiers précédents gardent leurs dépendances. Voir INSTALLATION.md pour les outils optionnels.

## 2.9.1 — 2026-12-11

La Team Rédaction se lance avec `/team-redaction` et la Team Stratégie Contenu avec `/team-strategie-contenu`.

`/team-redaction` remplace `article-engine-pipeline` pour les cinq phases validées, du brief à la rédaction, avec contrôle final. `/team-strategie-contenu` reprend la stratégie validée et les dossiers de contenu déjà engagés.

## 2.9.0 — 2026-12-11

Team Cadrage Projet prépare un accompagnement SEO/GEO à partir du coffre Obsidian, des appels, du pré-audit public, de la base commerciale et de Search Console. Le pilote présente l’inventaire et demande les documents avant d’exécuter ou de reprendre le pré-audit. Il coordonne quatre sous-agents. Le suivi commun enregistre les trois accords explicites sur le contexte, l'état initial et le dossier transmis à Team Stratégie.

Les nouveaux skills `team-cadrage` v2.1.0 et `base-commerciale-client` v1.0.0 s'installent ensemble. Le directeur utilise le skill `seo-pre-audit` existant. Pour une préparation ciblée, utiliser `/team-cadrage pre-call NOM_CLIENT`. Pour un nouveau dossier, utiliser `/team-cadrage nouveau NOM_CLIENT`.

Le reporting client adopte les « Points à retenir », les comparaisons Search Console sur 28 jours et 91 jours, et les courbes quotidiennes. Le volet IA Google couvre les Aperçus IA et le Mode IA sur les mêmes dates. Le collecteur et le générateur de rendu Markdown, HTML local et PDF en option sont installés avec `reporting-client`.

## 2.8.0 — 2026-12-05

Team contenu : la suite de la team stratégie. Dire « team contenu », « la suite après la stratégie », « produis le contenu de [client] » ou « les 100K mots » lance un pilote qui part des livrables validés de `team-strategie` et du dossier stratégie GEO du client, puis conduit les étapes de Tim : existence de la marque (stratégie d'autorité, profils LinkedIn, Medium et plateformes où cherchent les acheteurs), registre de 10 études originales, une stratégie mot-clé par mot-clé business principal de la stratégie, 1 à 5 mots-clés et 10 à 15 questions commerciales sourcées, base publique, page trust pour les IA, page référence sur le mot-clé principal (« ce qui prouve notre expertise »), directories data, études originales, guides généralistes vers 100 000 mots, big FAQ et help doc « passer de X à Y ». Chaque phase livre un plan que tu valides ; chaque page du plan devient un projet en six phases (brief, Hn, data, FAQ, rédaction, contrôle), chaque étude en neuf (protocole, collecte, résultats, puis les six). Les mots ne comptent qu'une fois la page contrôlée : `compteur.py` fait le total face aux 100 000.

Nouveaux skills `team-contenu`, `strategie-autorite`, `geo-research` et `directory-data` (édition élève du skill de directories de Tim : mode LISTE et préparation des données, sans le gabarit de son site). Sept agents `contenu-*` dans `.claude/agents/`. `etat.py` connaît trois nouveaux modèles : `contenu`, `contenu-page`, `contenu-etude`. Au contrôle final validé, `team-strategie` propose désormais la team contenu, sans la lancer.

Ce qui change pour toi : la team ne cherche pas de mots-clés, elle reprend ceux de ta stratégie validée ; sans stratégie, elle te propose `team-strategie` d'abord. Il te faut Node.js pour `slop.mjs`. Un relevé de citations IA ou une collecte d'étude payante attend ton accord sur le coût et un outil que tu connectes. Rien n'est publié : tu mets toi-même en ligne les pages contrôlées.

Inclut la 2.7.1 (`juge-contenu`), non publiée seule : l'agent `contenu-qualite` l'applique à chaque page.

Non vérifié : aucune page ni étude produite par les agents sur un cas réel, rien sous Windows.

## 2.7.1 — 2026-12-04

`juge-contenu` évalue un article sur sept critères et donne une note sur 10, un verdict argumenté et des corrections localisées. Utilise-le seul sur un article existant ou dans les deux workflows de rédaction. L’équipe l’applique à la version finale après la réécriture française quand elle s’applique et `slop.mjs`. Le vérificateur consigne son évaluation et le pilote vérifie le suivi avant la clôture. La grille complète est accessible dans la base Obsidian depuis la section Équipe rédaction.

## 2.7.0 — 2026-12-02

Team audit : **le livrable devient un rapport Word**, `audit-seo-geo-<domaine>-<date>.docx`. Le dashboard sort du parcours. Le rapport tient en six parties (synthèse, offre et acquisition, diagnostic SEO, diagnostic GEO, plan d'action et mesure, annexes et sources), plus le suivi pour un client engagé. Le rédacteur écrit le texte et les tableaux en données (`rapport.json`), `rapport_word.py` génère le fichier, calcule son empreinte et refuse d'écraser une version remise. Un exemple complet sur un site inventé est dans `.claude/skills/audit-complet-v2/exemple/`.

**Chaque analyse sort de son skill appliqué en entier.** Un nouvel agent, `audit-analyse`, est lancé une fois par skill après la collecte : `indexation-check`, `maillage-systeme`, `seo-contenu-pertinence`, `seo-structure-hn`, `seo-core-web-vitals`, et avec la Search Console `maillage-interne-gsc`, `seo-quick-win`, `seo-cannibalisation`. Il exécute toutes les étapes du skill et écrit sa sortie obligatoire complète dans `analyses/<skill>.md`. `analyses.py verifier` refuse une analyse absente, incomplète ou faite avec une ancienne version du skill, et la rédaction attend que les analyses soient livrées. Le rédacteur met les analyses en mots de client, sans changer une conclusion.

La spécification complète de l'audit est fournie dans `references/specification.md` : contrat d'entrée, sources et valeur de preuve, contrôles SEO et GEO, priorités P1 à P3, fiche d'action en sept champs, cas de recette. Le pilote s'arrête sur deux accords : le coût du relevé de citations IA, puis le rapport vérifié.

Ce qui change pour toi : il te faut **pandoc** pour générer le fichier Word (`rapport_word.py` te le dit s'il manque), et Word, LibreOffice ou Pages pour le relire. Renseigne `search_console` (vrai ou faux) dans `demande.json` : sans Search Console, les trois skills qui en dépendent ne tournent pas et le rapport écrit « non mesuré ». Un audit lance au moins cinq agents d'analyse de plus qu'en 2.6.0 : il est plus long. Un audit ouvert en 2.6.0 garde ses phases et son dashboard ; pour le sortir en Word, ouvre un nouveau cycle. Les fichiers du dashboard restent dans le dossier du skill pour relire les anciens audits. Rien n'est publié ni envoyé : tu transmets toi-même le rapport.

Non vérifié : aucun audit complet n'a été mené par les agents sur un cas réel avec cette version, rien n'est testé sous Windows, et le rendu du fichier Word n'a été contrôlé que dans Pages.

## 2.6.0 — 2026-12-02

Team audit : dire « audit complet », « audit SEO de [site] » ou « team audit » lance un pilote qui conduit l'audit avec quatre agents (collecte, citations IA, rédaction, qualité) et s'arrête sur deux accords : le coût du relevé de citations IA, puis le dashboard contrôlé, servi en local. Deux modes : `entrant` pour un prospect (sources publiques, Résumé en quatre blocs, quatre écarts vérifiés : demande sans page, question IA sans le client, preuve non montrée, intention non portée) et `engage` pour un client suivi ou ton propre site (onglet Analyse, roadmap par semaine). **La méthode `audit-complet-v2` est remplacée par celle que Tim utilise** : l'audit montre d'abord les pages à créer ou à renforcer et les recherches à travailler, la technique vient après ; règles de rédaction, livrables et contrôles dans `references/`. La collecte passe par un seul script, `collecte/collecte.py` (macOS, Windows, Linux) : robots, sitemap, crawl des liens, relevé technique, rendu Chrome, PageSpeed, Lighthouse, puis des synthèses de quelques kilo-octets. Chaque chiffre du dashboard est recherché dans la collecte (`chiffres.py`) et les captures de contrôle se font en 1440 et 390 px (`collecte/shot.cjs`). Nouveaux skills `team-audit` et `roadmap-audit`, quatre agents `audit-*` dans `.claude/agents/`, fiche `methodes/audit-complet-v2-methode`. Le suivi d'état gagne la commande `pret` et refuse de livrer une phase avant celles dont elle dépend. Le module `opportunites-business` affiche ses unités en français et ne sort plus « None ».

Ce qui n'est pas fourni et reste à ta main : la lecture des SERP Google France (tu les relèves et les consignes dans `serp-fr/serp.txt`, sinon la SERP est « non lue »), un outil de relevé de citations IA, les exports Keyword Planner, la clé PageSpeed, Chrome, Lighthouse et Playwright. Une mesure sans son outil sort « non disponible », jamais inventée. Le contrat business demande `python -m pip install jsonschema`. Rien n'est publié ni envoyé : tu transmets toi-même le dashboard. L'ancien déroulé en neuf phases (`workflow-audit.md`) reste dans le dossier pour les skills qui le citent, il ne pilote plus l'audit.

## 2.5.1 — 2026-11-26

Récap du soir : chaque ligne nomme le chantier ou le dossier concerné, comme dans le récap de seo-kb (la 2.5.0 ne le demandait pas au modèle). Rien d'autre ne change dans les alertes ni dans la planification.

## 2.5.0 — 2026-11-26

Deux agents quotidiens, envoyés par Gmail ou WhatsApp (skill `agents-quotidiens`) : des alertes Search Console chaque matin quand le trafic ou les positions baissent, et un récap très simple de la journée chaque soir. **Alertes** : chaque matin à partir de 9 h, les 7 derniers jours de la Search Console sont comparés aux 7 d'avant, sur toutes les propriétés visibles ou sur une liste choisie. Cinq cas déclenchent une alerte : baisse de trafic du site, page qui perd ses clics, page qui sort du top 10, requête du top 20 qui perd plus de 3 positions, données arrêtées. Sous des seuils minimaux, aucune conclusion. Les règles sont fixes, sans IA, et une même alerte n'est pas renvoyée pendant 6 jours. Sans alerte, aucun message. **Récap** : chaque soir à partir de 20 h, 5 à 10 lignes d'actions tirées des commits du coffre, des notes modifiées et des demandes des sessions Claude Code. Le récap est condensé par haiku si `claude` est disponible, sinon il part en liste brute. Envoi par le Gmail de l'élève (mot de passe d'application) ou par WhatsApp via CallMeBot (service tiers gratuit, usage personnel), ou les deux ; les rapports sont aussi écrits dans `wiki/pilotage/`. Réglages et secrets dans `.env.local`, que la vérification ajoute au `.gitignore`. La tâche horaire (LaunchAgent, Planificateur de tâches Windows ou cron) n'est posée que sur l'accord de l'élève (`agents_quotidiens.py planifier`, `retirer` pour l'enlever) ; l'installation n'en pose aucune.

## 2.4.0 — 2026-11-20

Team mots-clés : dire « recherche de mots-clés » ou « team mots-clés » lance un pilote qui déroule les 14 étapes du workflow mots-clés complet avec six agents (collecte, recherche, business, architecture, audience, briefs). Le pilote s'arrête sur cinq accords : cadrage, données collectées, mots-clés business, clusters, rapport. Un fichier modifié après sa présentation doit être remontré avant d'être validé ; une correction relance la phase et remet ses suivantes à revoir. La méthode ne change pas : elle reste `workflow-mots-cles-complet`. Nouveau skill `team-mots-cles`, six agents installés dans `.claude/agents/`, suivi d'état `.seokb/runtime/teams/etat.py`. L'installateur distribue désormais les agents. Aucune donnée n'est collectée par l'installation : sans export Keyword Planner ni accès Search Console, les étapes concernées sortent en BLOQUÉ.

## 2.3.2 — 2026-11-17

`slop.mjs` (skill `redaction-anti-ia`) détecte deux gabarits de plus : une grappe de trois familles de tells dans un même paragraphe, et des phrases de longueur trop uniforme sur l'ensemble du texte. Un tell isolé reste toléré, c'est la densité qui alerte. Correction : « évidemment », « bien sûr » et « naturellement » n'étaient jamais détectés (la limite de mot `\b` ignore les lettres accentuées). Les deux nouveautés sont des alertes (WARN), jamais bloquantes sans `--strict`.

## 2.3.1 — 2026-11-13

Les mises à jour s'annoncent d'elles-mêmes : à l'ouverture de Claude Code, une fois par jour, le coffre vérifie le dépôt SEOKB2 et, si une version plus récente existe, affiche « SEOKB2 X disponible » dans le terminal et Claude la propose dans sa première réponse avec les nouveautés, sans la lancer sans accord. L'installateur déclare cette vérification dans `.claude/settings.json` en conservant les autres réglages ; un fichier de réglages illisible n'est pas touché. Rien ne s'affiche quand le coffre est à jour. Un dépôt inaccessible donne une ligne d'avertissement, sans bloquer la session. Les coffres installés en 2.0.0 à 2.3.0 sans l'ancien pack doivent lancer une fois « mets à jour SEOKB2 » pour recevoir la vérification.

## 2.3.0 — 2026-11-13

Trois briques de pilotage. Skill `brief-matin` : un brief de moins de 400 mots qui met en tête les décisions à prendre, puis les faits sourcés, les inférences marquées, le travail fait et les questions ; le dashboard affiche le dernier brief sur sa page d'accueil. Skill `reponse-fil` : prépare la réponse à un fil d'emails (demande, engagements déjà pris avec leur source, manques, choix à trancher hors du brouillon, brouillon dans ta voix) et n'envoie jamais. Skill `sauvegarde-coffre` et script `sauvegarde.py` : archive ZIP du coffre vers un dossier synchronisé ou un disque externe, contrôlée par relecture, 7 archives gardées, restauration dans un dossier vide ; `.env*`, `_backups/` et la bibliothèque réinstallable sont exclus. Aucune tâche planifiée n'est installée.

## 2.2.0 — 2026-11-12

Agent prospect livré aux élèves : l'application (découverte, qualification, mesure de présence IA, emails relus, suivi) est dans `.seokb/base/agent-prospect/`, avec le skill `agent-prospect`. Le dossier `agent-prospect/` de la racine, copie du 2 octobre que l'installateur ne distribuait pas, est remplacé. L'identité de l'expéditeur (nom, entreprise, URL, bandeau) vient de `.env.local` au lieu d'être écrite dans le code ; le User-Agent du crawler est `ProspectAgent`. Retirés : la roadmap personnelle, la bannière, les adresses de tiers des tests, un fichier de résultats de tests qui portait des chemins locaux. `go-to-market` était déjà distribué depuis la 2.1.0 : inchangé.

## 2.1.0 — 2026-11-12

Team stratégie SEO/GEO : coordinateur local, un spécialiste par phase lancé avec Claude Code ou Codex, accord explicite entre les phases, dashboard local. Nouveaux skills `team-strategie`, `go-to-market`, `roadmap-seo`, `strategie-contenu` et `reecriture-francais`. `strategie-geo` passe au pilote en dix étapes et treize parties ; `strategie-mot-cle` s'exécute dans un portefeuille de mots-clés. Le workflow article passe à cinq phases validées (brief, structure Hn, data, FAQ, rédaction) dans `seo-workflow-article`, `article-engine-pipeline` et les deux skills de rédaction. `maillage-systeme` compte les pages sources distinctes ; `maillage-interne-gsc` sépare ce que prouvent le crawl et la Search Console. Notes de base `team-strategie`, `team-strategie-mode-emploi` et `go-to-market`.

## 2.0.0 — 2026-11-06

Première distribution installable SEOKB2. Migration depuis Organikk avec sauvegarde, contrôle des conflits, instructions d'agent, base commune séparée, skills portables issus du pack élèves, dashboard local et mise à jour vers le dépôt SEOKB2. Archivage des automatismes personnels, catalogue des notes présentes et documentation des dépendances externes.
