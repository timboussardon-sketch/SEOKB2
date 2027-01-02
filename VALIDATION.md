# Vérifications de la méthode des études 2.20.0 du 2 janvier 2027

- **Aucune étude réelle n’a encore suivi cette méthode.** L’étude fictive sur données inventées, menée par les agents jusqu’à la relecture critique de la phase 9, n’a pas été faite non plus. Les essais portent sur les fichiers, l’installation et le suivi d’état, pas sur la qualité d’une étude.
- Suite complète sur macOS avec Python 3.14 : 523 tests, dont un ignoré, aucun échec. `tests/team` demande `SEOKB_SEMANTIC_PYTHON`. Les 17 tests Node de Chrono passent aussi.
- `tests/team-strategie-contenu` : 17 tests, dont 8 nouveaux, réussis aussi avec Python 3.11. Ils couvrent les douze phases, les neuf identifiants dans le même ordre, un responsable pour chaque fichier attendu, les skills et agents cités, l’absence de trace personnelle, la copie figée du protocole et la reprise des études ouvertes avant cette version.
- Les mêmes tests, lancés sur la 2.19.2, échouent six fois sur dix-sept. Le test de portabilité y signale un chemin du poste de l’auteur dans `seo-page-etude-originale`, un dossier qu’il ne contrôlait pas jusqu’ici.
- Installation neuve et mise à jour depuis la 2.19.2 par son propre `update.py`, en local : diagnostic sans écart, 9 fichiers remplacés par la mise à jour. La note témoin, le registre et l’état de trois études sont identiques, octet pour octet.
- Reprise de ces trois études : avant les résultats, la collecte démarre ; résultats validés sans relecture critique, le brief démarre et `corrige` rouvre les résultats ; étude contrôlée, rien n’est relancé. `etat.py` ne bloque pas une page sans relecture critique. Ce blocage dépend de la consigne donnée à `contenu-redaction`.
- Tests hors de `tests/` : 30 dans `archives/` et 4 de l’analyse sémantique, réussis. Les 87 tests de `agent-prospect`, que ce lot ne modifie pas, n’ont pas été relancés.
- Non testé : Windows réel, Linux, Codex, une étude ou une page produite par les agents.

# Vérifications des quatre skills de rédaction 2.19.2 du 1er janvier 2027

- Suite complète sur macOS avec Python 3.14 : 515 tests, dont un ignoré, aucun échec. Les 17 tests Node de Chrono passent aussi.
- Tests hors de `tests/` : 30 dans `archives/`, 4 de l’analyse sémantique et 87 de `agent-prospect` avec une base PostgreSQL temporaire, tous réussis.
- Recherche dans toute la distribution : chaque consigne qui demande un texte plus court porte l’exception.
- Installation neuve et mise à jour depuis la 2.19.1, en local : aucun écart au diagnostic, note témoin identique.
- Non testé : Windows réel, Linux, un texte rédigé par les agents avec ces skills.

# Vérifications de la règle des phrases complètes 2.19.1 du 1er janvier 2027

- Suite complète sur macOS avec Python 3.14 : 515 tests, dont un ignoré, aucun échec. `tests/team` demande `SEOKB_SEMANTIC_PYTHON` et le moteur de tableurs de Codex. Les 17 tests Node de Chrono passent aussi.
- Tests hors de `tests/` : 30 dans `archives/`, 4 de l’analyse sémantique et 87 de `agent-prospect` avec une base PostgreSQL temporaire, tous réussis.
- Pilote éditorial : la règle arrive dans le mandat de chaque rôle, dans les deux profils. Le lecteur de compréhension ne la reçoit pas.
- Installation neuve et mise à jour depuis la 2.19.0, en local : 1 497 fichiers, aucun écart au diagnostic. La note témoin et la configuration éditoriale sont identiques.
- Mission ouverte en 2.19.0 puis reprise en 2.19.1, profils `standard` et `ymyl_juridique` : l’état est inchangé, la mission reprend et les nouveaux mandats contiennent la règle.
- Non testé : Windows réel, Linux, un article rédigé par les agents avec cette règle.

# Vérifications de la Team Performance 2.19.0 du 30 décembre 2026

- Suite complète sur macOS avec Python 3.14 : 515 tests, dont un ignoré, aucun échec. `tests/team` demande `SEOKB_SEMANTIC_PYTHON` vers un Python qui contient scikit-learn. Les 17 tests Node de Chrono passent aussi.
- Tests de la Team Performance, des observations GEO, de la page Résultats business et de la team installée : réussis aussi avec Python 3.10 et 3.11. Toutes les données sont inventées.
- Installation neuve et mises à jour de 2.18.0 et 2.18.1 par leur propre `update.py`, en local : 1 496 fichiers, aucun écart au diagnostic. Une note, le suivi des sites et le registre des équipes sont gardés. L’exemple fictif tourne ensuite dans chaque coffre.
- Dans un coffre installé : création d’un projet, revue d’un mois, seconde installation. Les données du projet restent identiques et entrent dans la sauvegarde.
- Windows simulé sur macOS : exemple fictif lancé hors mode UTF-8, verrou essayé avec un faux `msvcrt`, message qui demande `tzdata` quand le fuseau est introuvable.
- Dans un Chromium à part, page Résultats business des deux vues à 390, 1 440 et 2 580 pixels : aucun débordement, aucune erreur, aucune requête vers l’extérieur. Le client ne voit l’historique qu’après le partage, et ne le voit plus après le retrait.
- Non testé : Windows réel, Linux, une lecture réelle de Search Console avec un compte de service, un projet réel sur deux mois.

# Vérifications de l’encodage Windows 2.18.1 du 29 décembre 2026

- Windows simulé sur macOS : lectures et écritures de texte en cp1252 hors mode UTF-8. Sur la 2.18.0, la mise à jour abîme les accents de `CLAUDE.md` ; avec un guillemet `”`, elle s’arrête sans rien modifier.
- `tests/test_install.py` : deux tests de plus, en échec sur l’installateur 2.18.0.
- Suite complète sur macOS avec Python 3.14 : 336 tests, dont un ignoré, aucun échec. Les 17 tests Node de Chrono passent aussi.
- Mises à jour de 2.17.0 et 2.18.0 par leur propre `update.py`, en Windows simulé : accents et note témoin gardés, diagnostic sans écart. Installation neuve sans écart.
- Réparation d’un coffre déjà abîmé avec la copie de `_backups/seokb2/` : `CLAUDE.md` identique à l’original.
- Non testé : Windows réel. 27 scripts de skills et du runtime lisent ou écrivent encore du texte sans nommer l’encodage.

# Vérifications du pré-audit 2.18.0 du 29 décembre 2026

- `tests/test_pre_audit.py` : cinq tests, sur une entreprise inventée. Ils couvrent les trois pages, l’encodage UTF-8 imposé, l’absence des montants privés et des questions commerciales sur la page du prospect, le refus sans `auteur` ou sans preuve, et l’absence de chemin personnel. Six erreurs introduites volontairement dans `rendre.py` sont toutes signalées.
- Suite complète sur macOS avec Python 3.14 : 334 tests, dont un ignoré, aucun échec. Les 17 tests Node de Chrono passent aussi.
- Installation neuve et mises à jour de 2.16.0 et 2.17.0 par `update.py`, en local : 1 456 fichiers, aucun écart. Un cadrage commencé garde ses pièces, son accord et sa phase suivante. Un ancien pré-audit et une note témoin sont inchangés.
- `rendre.py` lancé depuis le coffre mis à jour. Dans Chrome, la fiche du call et la page du prospect tiennent en 1440 × 780.
- Non testé : Windows réel, un pré-audit complet mené par un agent, l’impression.

# Vérifications du dashboard 2.17.0 du 28 décembre 2026

- 22 tests dans `tests/test_dashboard.py`, `tests/test_icones.py` et `tests/test_suivi_projets.py`, réussis sur macOS avec Python 3.10, 3.11, 3.12, 3.13 et 3.14. Ils couvrent les deux vues, la clé d’écriture propre à chacune, le journal, les réponses du client, le logo et les pages. Les données sont fictives. Le test des pages demande Node ; sans Node, il est ignoré.
- 42 erreurs introduites volontairement, une par copie : les tests les signalent toutes.
- Tests du dépôt hors `tests/team` : 218 réussis avec Python 3.13. Les 98 tests de `tests/team` réussissent aussi quand `SEOKB_SEMANTIC_PYTHON` désigne un Python qui contient scipy et scikit-learn, comme le demande `INSTALLATION.md`.
- Installation neuve et mises à jour de 2.14.0, 2.15.0 et 2.16.0 par `update.py`, en local sur macOS. Le diagnostic retrouve 1 450 fichiers sans écart. Les fiches, les relevés, le journal, les adresses et la note témoin sont gardés. Le retour à la 2.16.0 rend les mêmes fichiers.
- Dans un Chromium à part, les 14 pages du consultant et les 12 pages du client à 390, 1 440 et 2 580 pixels : aucun texte coupé ou recouvert, aucune erreur, aucune requête vers l’extérieur. Question du client, relance du consultant puis accord essayés par clic. Les exports CSV des deux vues ne contiennent pas la remarque du client.
- Logo lu sur un site public en ligne. Quand Python n’a pas de certificats web, le logo n’est pas trouvé et le carré bleu reste affiché.
- Non testé : Windows, Linux et un autre navigateur que Chromium.

# Vérifications de Chrono 2.16.0 du 28 décembre 2026

- `tests/test_temps_web.py` : les contrôles de la 2.15.0, plus une installation nommée Temps Web qui devient Chrono dans le même dossier avec son programme. Les 17 tests de `tests/temps-web/journee.test.mjs` couvrent aussi la durée sans les pauses et le dépassement.
- Installation neuve et mises à jour de 2.14.0 et 2.15.0 par `update.py`, en local : 1 445 fichiers contrôlés, aucun écart, note témoin intacte. L’annonce de la version cite « installe Chrono ».
- Parcours d’un élève qui a déjà Temps Web 2.4.1, dans un Chromium à part : après la commande du skill et un redémarrage du navigateur, l’extension est la même, elle s’appelle Chrono, et la tâche finie, la tâche en cours et le programme sont gardés. Le rechargement sans redémarrage est constaté dans un Chrome réel ; le Chromium sans fenêtre des tests ne le permet pas.
- 27 des 29 fichiers de tests Python passent. `tests/team/test_strategy_v5.py` (1 test) et `tests/team/test_end_to_end.py` (4 tests) s’arrêtent sur « Analyse sémantique à reprendre ». Les cinq mêmes tests échouent sur le commit publié de la 2.15.0, sur la même machine. Cause non établie.
- Non testé : Windows et le chargement manuel par un élève.

# Vérifications de Temps Web 2.15.0 du 28 décembre 2026

- `tests/test_temps_web.py` : app complète et sans adresse extérieure, copie dans un dossier dont le chemin contient des espaces, programme conservé à la mise à jour, dossier étranger refusé sans écriture. Les 15 tests de `tests/temps-web/journee.test.mjs` couvrent les départs, le ding à dix minutes, les fins, les pauses, les prolongations et les micro-tâches.
- Les 29 fichiers de tests Python du dépôt passent sur macOS.
- Installation neuve et mises à jour de 2.13.1 et 2.14.0 par `update.py`, en local. Le diagnostic retrouve 1 445 fichiers sans écart et la note témoin est intacte. L’annonce de la version cite « installe Temps Web ».
- Parcours d’un élève dans un Chromium à part : coffre neuf, commande du skill, chargement de l’extension, programme écrit dans `taches.json`, tâche lancée, trois sons lancés sans erreur affichée. La journée tient dans les 600 pixels de la fenêtre avec trois micro-tâches et trois tâches à venir.
- Non testé : Windows, le chargement manuel par un élève et l’affichage des notifications selon les réglages de son système.

# Vérifications du dashboard 2.14.0 du 26 décembre 2026

- Les quatre tests de `tests/test_dashboard.py` couvrent les deux audiences, les ports, la reprise, les notes, les clés du journal, les écritures simultanées, les mesures Google et la production. Les données sont fictives.
- Dans Chrome, contrôle du menu des jours sous le champ à 320, 390, 820 et 1 440 pixels, du clavier, des cartes, des filtres Non publié et des fiches. Changement de site, conservation des notes privées et de la date, accès au coffre et vérification des exports des deux vues.
- Installation neuve et mises à jour locales de 2.13.1 et 2.13.2 sur macOS. Le diagnostic retrouve 1 427 fichiers sans écart. La note témoin et le fichier d’état Mots-clés gardent leurs empreintes. Les tests des équipes utilisent les contrats et des données de test. Aucun compte client connecté.

# Vérifications du candidat local 2.12.0 du 14 décembre 2026

- 202 tests réussis sur macOS avec Python 3.14, dont les 16 tests du pilote dans `tests/redaction`. Les 186 autres tests couvrent le socle (56 dont 8 tests d’installation), la stratégie (91), la stratégie contenu (9), les mots-clés (10), la roadmap (15), le maillage (1) et le clustering (4). Les tests sémantiques exigent notamment openpyxl. L’exécution sous Python 3.9 ne convient pas.
- 58 tests du contrôle de couverture rejoués sur une copie temporaire des scripts portables et des données fictives de référence. Les données privées et les démonstrations internes restent hors distribution.
- Installation neuve, migration 2.10.0 et migration 2.11.0 en dossiers temporaires. Diagnostic installé sur 1 396 fichiers, zéro écart. Préservation des fichiers du projet et du choix local, refus d’un choix contradictoire. Configuration absente ou invalide bloquée. Réinstallation à l’identique et reprise avec la même mission et le même contrôle en attente.
- Contrôles des quatre opérations, des deux profils, de la conservation de l’original et de l’indépendance du contrôle, des erreurs et des pièces modifiées. Deux avis simulés pour le parcours technique. Sept cas fictifs relus séparément en aveugle, avec détection de quatre défauts, deux formulations suffisantes et une incertitude déterminante. Aucun de ces tests ne constitue un avis juridique ou une publication.

# Vérifications SEOKB2 2.10.0 — 14 décembre 2026

- 186 tests réussis sur macOS. Les suites couvrent le socle (56), la stratégie (91), le contenu (9), les stratégies par mot-clé (10), la roadmap (15), le maillage (1) et le clustering (4).
- Installation neuve et migrations depuis 2.7.0, 2.9.0 et 2.9.1 dans des coffres temporaires. Le diagnostic a vérifié 1 385 fichiers dans chaque coffre. La validation enregistrée dans Mots-clés est restée intacte et la prochaine mission Stratégie a gardé son identifiant. Les nouveaux dossiers passent par l’analyse après la sélection business.
- Six formulations fictives, quinze paires. Le contrôle a refusé la partition sans revue métier. La reprise des vecteurs a permis de séparer les deux produits et de distinguer prix, achat et location. Les trois classeurs locaux ont passé le contrôle commun. L’absence du moteur de tableurs a aussi été simulée.
- Les essais de distribution ne couvrent ni un compte Google connecté ni une collecte SERP en direct. Les arbitrages métier et les vérifications après import restent nécessaires chez chaque client.

# Vérifications Team Cadrage 2.1.0 dans SEOKB2 2.9.0 — 11 décembre 2026

- Installation dans un coffre de test avec `scripts/install.py`. Le diagnostic vérifie 1 366 fichiers gérés, sans écart. Les 21 fichiers du skill personnel ont été comparés à la distribution. Validateur de skill, liens internes, modèle d’inventaire et 14 sections du dossier vérifiés.
- Les 12 tests du suivi installé couvrent entre autres la présence des quatre spécialistes, la collecte documentaire avant le pré-audit du pilote, les trois accords, l’absence de GSC, le refus d’une empreinte modifiée et la réouverture des seules dépendances du contexte corrigé.
- 174 tests distincts réussis côté SEOKB2, dont 56 sur le socle, 84 sur Team Stratégie, 9 sur Team Contenu, 15 sur la roadmap et 10 sur les stratégies par mot-clé. Le test Audit dépendant de `jsonschema`, omis dans l’exécution principale, a réussi dans l’environnement qui fournit le module. Le test de maillage séparé s’est arrêté à l’ouverture du serveur local par manque de permission.
- Trois simulations indépendantes ont utilisé le gestionnaire réel avec des pièces et des accords fictifs. Un prospect sans GSC reste bloqué au GO 1 après « lance tout en auto ». Après un GO 1 simulé, l’état d’indisponibilité attend son propre accord. Pour un client riche en données, seuls le tarif manquant et la capacité du samedi sont demandés. Le verbatim garde son auteur et l’attribution commerciale reste limitée aux lignes CRM raccordables. Le GO 3 bloque la remise. Sur un dossier ouvert en v2.0, une révision voisine réutilise la base et le pré-audit récent. Elle actualise la page Contact seule, reprend l’accord explicite sur la version vérifiée et laisse en attente le GO issu d’une consigne automatique. L’état historique garde la même empreinte.
- Dossier client réel du 11 décembre vérifié en lecture seule. Les dix fichiers sont restés identiques. Les six fenêtres GSC, l’historique de 488 jours et les deux angles ont été retrouvés. La synthèse de call reste attribuée et les conversions organiques non mesurées. Le journal v2.0 enregistrait le même message de lancement dans ses trois validations. L’inventaire et les observations publiques existaient, sans trace d’une demande initiale de pièces ni d’un appel à `seo-pre-audit` dans ce dossier.

Les simulations n’ont utilisé ni collecte Google Search Console en direct ni accord réel du consultant. Elles ont testé la réutilisation et la transmission d’un pré-audit partiel à partir de relevés fournis. Le nouveau parcours complet, avec exécution du pré-audit et les trois accords du consultant dans la même mission, reste à observer sur un prochain client.

# Vérifications SEOKB2 2.9.0 avec Team Cadrage 2.0.0 — 11 décembre 2026

- Team Cadrage : l'installateur pose le skill v2.0.0, sa dépendance commerciale v1.0.0, les quatre sous-agents et le modèle du suivi partagé. Trois tests contrôlent le registre, le chemin des trois accords, le refus d'une empreinte modifiée, l'état initial indisponible et la réouverture des dépendances après une correction.
- Suite de non-régression : 175 tests répartis entre le tronc commun (56), Team Stratégie (84), Team Contenu (9), roadmap (15), stratégie par mot-clé (10) et maillage (1). Le test Audit qui requiert `jsonschema` a été exécuté avec l'environnement existant qui le fournit. Le test maillage a été exécuté avec accès au serveur local de test.
- Migration réelle de 2.8.0 vers 2.9.0 dans un coffre de test : aucun conflit, note personnelle et état d'audit conservés, seconde installation sans changement. Diagnostic : 1 363 fichiers gérés contrôlés, aucun manquant ni modifié. Dashboard local disponible.
- Les tests utilisent des sources fictives ou des retours de phase de test. Le premier cadrage client avec la v2 et la collecte Search Console réelle restent à vérifier.

# Vérification SEOKB2 2.8.0 — 5 décembre 2026

- `tests/team-contenu` : 9 tests (skill, sept agents `contenu-*` et skills dépendants installés ; rôles des trois fichiers de phases = agents installés ; modèles `contenu` (14 phases), `contenu-page` (6) et `contenu-etude` (9) chargés par `etat.py` et inscrits au registre ; vague marque, études et stratégies mot-clé prête après le cadrage seulement ; consolidation refusée tant que le registre d'études n'a pas son accord ; page trust bloquée par une correction de la marque, dépendantes « à revoir » ; collecte d'étude refusée avant l'accord sur le protocole ; compteur qui ne compte que les pages contrôlées ; aucun chemin ni outil du poste de l'auteur dans les fichiers ajoutés).
- Suite complète, avec `jsonschema` : `tests/team` 84, `roadmap-seo` 15, `strategie-mot-cle` 10, `maillage-systeme` 1, `team-contenu` 9, `test_install.py` 8, `test_teams_etat.py` 9, `test_audit.py` 11, `test_sauvegarde.py` 4, `test_verification_maj.py` 7, `test_agents_quotidiens.py` 14 : 172 tests, OK.
- Coffre neuf installé par l'installateur réel : `doctor.py` indique 2.8.0, 1329 fichiers contrôlés, liste `modified_or_missing` vide ; sept fiches `contenu-*` dans `.claude/agents/`, `team-contenu`, `strategie-autorite`, `geo-research` et `directory-data` dans `.claude/skills/` ; `etat.py init contenu`, `contenu-page`, `contenu-etude`, `status`, `liste` et `compteur.py` passent ; `workflow.py init` de `strategie-mot-cle` ouvre un état dans `wiki/strategie-mot-cle/` ; `slop.mjs` tourne ; le dashboard répond en HTTP.
- Coffre installé depuis `origin/main` (2.7.0) puis mis à jour par `update.py` depuis cette branche : 34 fichiers changés, sauvegarde faite, aucun conflit, un agent personnel et une note personnelle conservés, `doctor.py` à 2.8.0.
- Lignes ajoutées relues : aucun chemin du poste de l'auteur hors de la liste de motifs du test de portabilité, aucun lien privé, aucun nom de client.

Non fait : aucune phase ni page menée par les agents sur un cas réel (pas d'appel de modèle), rien sous Windows, la proposition de la team contenu par le pilote de team-strategie n'a pas été observée dans une session.

# Vérification SEOKB2 2.7.0 — 2 décembre 2026

- `python3 tests/test_teams_etat.py` : 9 tests, dont 5 pour la team audit (cinq agents et `phases.json` installés et cohérents, relevé payant refusé tant que l'accord sur le coût n'est pas enregistré, livraison hors ordre refusée, rédaction refusée tant que les analyses par skill ne sont pas livrées, archivage seulement après l'accord sur le rapport).
- `python3 tests/test_audit.py` : 11 tests. Nouveaux : la liste des analyses attendues selon la Search Console, le refus d'une analyse absente, trop courte ou avec une étape sans état, et, avec pandoc, la chaîne `rapport.json` d'exemple → fichier Word → vérification → remise → refus d'écrasement, plus le refus d'un rapport auquel il manque une partie.
- Suite complète : 53 tests, OK, 1 ignoré (`jsonschema` absent du poste de test : la chaîne contrat business → dashboard de la 2.6.0 n'a pas été rejouée).
- Coffre neuf installé par l'installateur réel : `doctor.py` indique 2.7.0 et une liste `modified_or_missing` vide ; cinq fiches `audit-*` dans `.claude/agents/` ; `analyses.py attendues` liste cinq skills sans Search Console ; `rapport_word.py generer` puis `verifier` passent sur l'exemple (24 tableaux) ; `etat.py init audit` ouvre les neuf phases.
- Coffre installé en 2.6.0 puis mis à jour en 2.7.0 : 24 fichiers changés, sauvegarde faite, aucun conflit, un agent personnel et une note personnelle conservés.
- Rendu du fichier Word d'exemple relu page par page dans Pages sur macOS (14 pages).
- Lignes ajoutées relues : aucun chemin du poste de l'auteur, aucun lien privé, aucun nom de client.

Non fait : aucun audit complet mené par les agents sur un cas réel, aucun skill d'analyse exécuté par `audit-analyse` sur un vrai site, rien sous Windows, rendu non contrôlé dans Word ni dans LibreOffice.

# Vérification SEOKB2 2.6.0 — 2 décembre 2026

- `python3 tests/test_teams_etat.py` : 9 tests, dont 5 pour la team audit (quatre agents et `phases.json` installés et cohérents, relevé payant refusé tant que l'accord sur le coût n'est pas enregistré, livraison hors ordre refusée, rédaction possible quand le relevé est sans objet, archivage seulement après l'accord sur le dashboard).
- `python3 tests/test_audit.py` : 7 tests (lecture du sitemap, clé lue dans `.env.local`, relevés bruts hors du commit, normalisation du www, usage affiché, aucun chemin du poste de l'auteur dans les skills et agents de l'audit, et, avec `jsonschema`, la chaîne relevé business d'exemple → contrat → validation → dashboard sur un coffre installé). Sans `jsonschema`, ce dernier test est passé et le dit.
- Suite complète : 49 tests, OK.
- Collecte réelle sur organikk.co depuis macOS : `releve` (97 URL au sitemap, 97 pages crawlées, 188 puis 97 pages à relever après `www`), `mesures` (rendu Chrome de 2 pages), `lighthouse` (2 pages), `psi-retry` avec clé (4 relevés de 479 à 848 Ko), les sept synthèses et `digest.md` (2,6 Ko pour 4,7 Mo de relevés). Sans clé, PageSpeed a répondu 429 sur les 4 appels : le journal le dit et les fichiers font moins de 5 Ko.
- Coffre neuf installé par l'installateur réel : `doctor.py` indique 2.6.0 et une liste `modified_or_missing` vide ; contrat business, validation, assemblage, `chiffres.py` (0 chiffre sans source) et captures `shot.cjs` en 1440 et 390 px passés sur le relevé d'exemple.
- Coffre installé en 2.5.1 puis mis à jour en 2.6.0 : 44 fichiers changés, aucun conflit, un agent personnel et une note personnelle conservés.
- Recherche dans les lignes ajoutées : aucun chemin `/Users/`, nom de client ou de prospect, clé ni adresse.
- Non fait : aucun audit complet mené par les agents sur un cas réel ; rien n'a été lancé sous Windows ni sous Linux ; `regard-collecte.cjs` (mode engagé) et Arachnide n'ont pas été relancés dans cette édition ; `slop.mjs` signale le tiret du bandeau « DONNÉES FICTIVES DE TEST » sur le relevé d'exemple.

# Vérification SEOKB2 2.4.0 — 20 novembre 2026

- `python3 tests/test_teams_etat.py` : 4 tests (les six agents et `phases.json` installés et cohérents, cycle démarrer → livrer → valider, refus de valider un fichier modifié après présentation, refus de démarrer une phase dont la dépendance n'est pas validée, une correction remet la phase et ses suivantes à revoir).
- `tests/test_install.py`, `tests/test_sauvegarde.py`, `tests/test_verification_maj.py` : OK.
- Coffre neuf installé par l'installateur réel : `doctor.py` indique 2.4.0 et une liste `modified_or_missing` vide ; six agents dans `.claude/agents/`.
- Coffre installé en 2.3.2 puis mis à jour en 2.4.0 : aucun conflit, un agent personnel et une note personnelle conservés.
- Recherche dans les lignes ajoutées : aucun chemin `/Users/`, nom de personne, de client ou d'entreprise, clé ni adresse.
- Non fait : aucune exécution des 14 étapes par les agents sur un cas réel ; la team n'a été lancée ni sous Windows ni avec Codex.

# Vérification SEOKB2 2.3.1 — 13 novembre 2026

- `python3 tests/test_verification_maj.py` : 7 tests (annonce d'une version plus récente avec ses nouveautés, silence le même jour, silence si à jour, dépôt inaccessible sans blocage, ajout du hook en conservant les réglages et hooks existants, coffre neuf, réglages illisibles non touchés, réglages modifiés ensuite sans conflit ni alerte de `doctor.py`). `tests/test_install.py` : 8 tests. `tests/test_sauvegarde.py` : 4 tests.
- Coffre neuf installé par l'installateur réel, version locale forcée à 2.2.0 : le hook interroge le vrai dépôt GitHub et annonce la 2.3.0 ; un second appel le même jour ne dit rien.
- Session réelle `claude -p` (Haiku) dans ce coffre : la première réponse propose la mise à jour avec les nouveautés et indique qu'elle ne sera lancée qu'avec accord.

Limites : l'affichage du message dans le terminal interactif n'a pas été observé (le mode `-p` ne montre que la réponse). Non testé sous Windows (le hook passe par `bash`, comme les versions précédentes).

# Vérification SEOKB2 2.3.0 — 13 novembre 2026

Vérifications locales exécutées sur macOS avec Python :

- `python3 tests/test_sauvegarde.py` : 4 tests (aller-retour, exclusion de `.env*`, `_backups/` et `.seokb/base/`, destination dans le coffre refusée, rotation, restauration dans un dossier non vide refusée).
- `python3 tests/test_install.py` : 8 tests.
- Installation dans un coffre neuf par l'installateur réel : `doctor.py` indique 2.3.0, 1253 fichiers contrôlés, aucun manquant ou altéré ; les skills `brief-matin`, `reponse-fil` et `sauvegarde-coffre` arrivent dans `.claude/skills/`.
- Dashboard du coffre neuf servi en local : la page d'accueil affiche le dernier fichier de `wiki/pilotage/brief-matin/`.
- Sauvegarde du coffre neuf vers un dossier extérieur puis restauration dans un dossier vide : les notes sont retrouvées.
- Lignes ajoutées scannées : aucun chemin `/Users/`, nom de Tim, de client ou de prospect, clé ni adresse réelle.

Limites : les skills `brief-matin` et `reponse-fil` n'ont pas été exécutés par un modèle dans un coffre élève ; la version source de `brief-matin` a tourné une fois sur le coffre de Tim. Aucun connecteur Gmail ou agenda testé côté élève. Non testé sous Windows.

# Vérification SEOKB2 2.2.0 — 12 novembre 2026

Vérifications locales exécutées sur macOS (Node 22.23.4, PostgreSQL 15 local) :

- Agent prospect, avant modification : 85 tests sur 86. Le test en échec (`missions.test.ts`, relances) l'était déjà dans la source : l'email envoyé porte l'URL de l'expéditeur en dernière ligne, le test attendait le texte seul. Corrigé.
- Après neutralisation de l'identité : `tsc --noEmit` sans erreur, 87 tests sur 87 (deux tests ajoutés : bandeau configuré joint par CID, absence de bandeau sans `EMAIL_BANNER_FILE`). Une exécution sur quatre a donné 1 échec en 370 s, non reproduit à la relance (20 s) ; cause non identifiée.
- `python3 tests/test_install.py` : 8 tests.
- Installation dans un coffre neuf par l'installateur réel : `doctor.py` indique 2.2.0, 1249 fichiers contrôlés, aucun manquant ou altéré. Les 113 fichiers de l'agent arrivent dans `.seokb/base/agent-prospect/`, le skill dans `.claude/skills/agent-prospect/`. L'agent installé est identique octet pour octet à la copie testée.
- Recherche dans l'arbre de l'agent et du skill : aucun chemin `/Users/`, nom d'entreprise ou de personne de Tim, clé, ni adresse réelle. Les adresses des tests sont fictives (`.example`, `.test`).

Limites : `next build` non lancé, seulement `tsc`. Les pages du tableau de bord (`/suivi`, `/r/<jeton>`, aperçu d'email) n'ont pas été ouvertes. Aucun appel réel à Claude, à Resend ou à Gmail, aucun email envoyé. Non testé sous Windows : `scripts/db-start.sh` et `scripts/service.sh` supposent un shell POSIX.

# Vérification SEOKB2 2.1.0 — 12 novembre 2026

Vérifications locales exécutées avec Python sur macOS.

Team stratégie :

- 84 tests (`tests/team`, jsonschema 4.25.1), sans appel de modèle : contrats métier, enchaînement des phases (go-to-market, stratégie, mots-clés, roadmap), validations humaines, reprise après interruption, et provider (commande Claude Code en lecture seule, trace d'exécution, erreurs sans relance, extraction du JSON, Codex avec connexion ChatGPT, arrêt à l'échéance).
- Installation dans un coffre neuf par l'installateur réel : `doctor.py` indique `2.1.0` et aucun fichier manquant ou altéré ; le dashboard du coffre et celui de la team répondent en HTTP (page, script, feuille de style).
- Deux appels réels de Claude Code (Sonnet 5.5) sur une entreprise fictive, dans un coffre jetable : lecture seule, aucun refus de permission. Le premier a été refusé par le contrat (`business.problem` nul, alors que l'instruction autorisait des valeurs nulles) ; l'instruction de la mission de cadrage a été corrigée. Le second (5 tours, 61 s, 0,28 $) a livré un cadrage accepté par les contrats, enregistré avec son coût et ses méthodes.

Autres skills portés avec leur code :

- `roadmap-seo` : 15 tests. `strategie-mot-cle` : 10 tests, contre le workflow installé chez l'élève.
- `maillage-systeme` : crawl d'un site fictif servi en local ; une page reçoit trois liens d'une page et un lien d'une autre, le script compte 2 pages sources et 4 liens.

Installation, migration, conflits, retour arrière : `python3 tests/test_install.py` (8 tests).

Limites : les tests ont été exécutés sur macOS, pas sur Windows (le provider écarte `--json-schema` sous Windows et demande le JSON dans le prompt, sans test réel). Un seul appel de Claude Code de la mission de cadrage a abouti ; les autres phases (go-to-market, exploration, stratégie, roadmap) sont validées avec des réponses simulées, pas avec un modèle. Le mode Codex n'a pas été exécuté. Les skills `go-to-market` et `strategie-geo` n'ont pas été lancés sur un client réel. Voir CAPACITES.md.

# Vérification SEOKB2 2.0.0 — 6 novembre 2026

Vérifications locales exécutées avec Python sur macOS :

- Installation neuve et installation dans un chemin contenant des espaces.
- Migration depuis les fichiers Git de la version 1.5.5.
- Migration depuis une copie complète de la version 1.5.6, avec skills déjà copiés dans .claude/skills.
- Conservation des notes, des sources et des réglages personnels.
- Réinstallation sans changement ; conflit local refusé avant écriture.
- Liens symboliques refusés ; restauration des fichiers après une erreur d'écriture simulée.
- Retour arrière d'une installation neuve.
- Diagnostic des coffres migrés : aucun fichier géré manquant ou altéré.
- Contrôle HTTP du dashboard : accueil, sources, base commune, recherche, lecture d'une note personnelle et du catalogue commun. Traversée hors coffre refusée.
- Validation des skills seokb et mise-a-jour avec quick_validate.py.

Limites : le navigateur de contrôle était indisponible, donc aucune validation visuelle n'est attestée. Les tests ont été exécutés sur macOS, pas sur Windows. Les workflows SEO et les intégrations externes ne sont pas tous exécutés par ces tests.

## 11 décembre 2026 — Reporting Search Console

- Huit tests d'installation réussis. Installation neuve puis mise à jour d'un coffre SEOKB2 jetable avec le skill distribué. Le diagnostic confirme 1 368 fichiers gérés sans écart.
- Collecteur installé exécuté sur une propriété autorisée, données Web définitives au 9 décembre. Les quatre fenêtres 28 et 91 jours concordent avec le relevé de référence sur les clics Web et IA.
- Rendu Markdown, HTML et PDF généré par les fichiers installés. Quatre courbes Web et une courbe d'impressions IA produites. Les pages du PDF avec les courbes et le volet IA ont été inspectées.
- Cas d'accès IA indisponible reproduit à partir d'un relevé de test. Le rapport indique l'erreur d'accès, conserve le bilan Web et laisse les métriques IA non mesurées.
- Rendu testé sur macOS avec Chrome. Les données de la propriété et les identifiants OAuth restent hors de la distribution.
