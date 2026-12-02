---
name: audit-complet-v2
description: >-
  Méthode de l'audit SEO complet d'un site : collecte, relevé business, rédaction des
  onglets, dashboard local et rapport de pré-décision, en mode entrant (prospect) ou
  engagé (client suivi). Exécutée par team-audit : « audit complet », « audit SEO de
  [site] », « audite ce site » lancent team-audit, qui lit ce fichier. Une dimension
  isolée ou un pré-audit garde son skill (indexation-check, audit-pre-call, geo-citations).
---

# Audit complet V2

L'audit s'exécute par la team audit (`.claude/skills/team-audit/SKILL.md`) : un pilote, quatre agents, deux accords de l'utilisateur. Ce fichier reste la méthode. Ne pas le lancer seul.

Routeur. La méthode est dans `.seokb/base/wiki/methodes/audit-complet-v2-methode.md` ; les règles de rédaction, les onglets et les contrôles sont dans `references/`. Ce fichier dit qui fait quoi, dans quel ordre, avec quelles commandes. Toutes les commandes se lancent depuis la racine du coffre. Sous Windows, `python -X utf8` remplace `python3`.

## Ce que l'audit doit donner au lecteur

Un audit sert à montrer les pages à créer ou à renforcer et les recherches à attaquer pour obtenir des demandes. La technique vient après, au service de ces pages. Tim l'a corrigé deux fois sur ses propres audits : le 28/09/2026 (« ce n'est pas assez business, il faut une roadmap complète des mots-clés qu'on va attaquer ») et le 11/11/2026 (« des pages à créer ou des mots-clés à attaquer, jamais d'analyse technique »).

## Deux modes

| | Audit entrant | Audit engagé |
|---|---|---|
| Déclencheur | prospect ou demande reçue : site, offre à développer, type de demande attendue | client en accompagnement, ou site de l'utilisateur |
| Sources | publiques : le site, Google, ce que le demandeur a déclaré | les mêmes, plus la Search Console et les retours du client quand ils existent |
| Résumé | quatre blocs business, score et confiance repliés (`references/livrables.md` § 4) | idem |
| Onglet Analyse (V[8]) | absent | présent, suivi hebdomadaire (`references/analyse-suivi.md`) |
| Onglet Stratégie GEO (V[9]) | `GEO_STATE = 'pending'` : en attente, plus le relevé de citations IA sur cinq questions quand l'utilisateur a donné le go sur son coût | `GEO_STATE = 'complete'` : treize parties du contrat, validations GEO faites |
| Roadmap | bloc « Ordre de production » du Résumé, sans date | onglet Analyse, skill `roadmap-audit` |

## À lire avant d'écrire

1. `references/redaction.md` : la règle fondamentale de Tim (29/09/2026) et tout ce qui en découle. Un audit qui ne la respecte pas ne se montre pas.
2. `references/livrables.md` : ce que porte chaque onglet, le Résumé en quatre blocs, le rapport de pré-décision.
3. `references/controles.md` : ce qui se vérifie avant de montrer le dashboard.
4. `.seokb/base/wiki/methodes/audit-complet-v2-methode.md` : modes, phases, score, ce qui a été tranché. Le fichier historique `.seokb/base/raw/bootcamp4/workflow-audit-bootcamp4.md` garde les phases 0 à 7 et le barème 7A (pondérations, pénalités, plafonds).
5. `.seokb/base/wiki/methodes/opportunites-business.md` et son contrat `opportunites-business/schema.json` : la méthode business commune à Stratégie GEO et à l'audit. Ne pas la paraphraser, l'appliquer.

## Les quatre agents

Un audit produit 26 Mo de relevés : un rapport Lighthouse pèse 800 à 950 Ko, PageSpeed 9,7 Mo, le graphe de maillage 12 Mo. `digest.py <dossier>` réduit tout ça à 5 Ko. **Aucun agent n'ouvre `lh/`, `psi/`, `maillage/` ni `crawl-initial.json` avec Read.** Un chiffre qui manque s'extrait en trois lignes de Python, jamais en lisant le JSON.

| Étape | Agent (`.claude/agents/`) | Modèle | Pourquoi |
|---|---|---|---|
| Collecte, mesures, Keyword Planner, SERP France, relevé des offres et des marchés | `audit-collecte` | Sonnet | Lance des scripts et attend. Aucun jugement, les trois quarts du temps. |
| Cinq questions de prospect, coût, relevé de citations IA | `audit-citations-ia` | Sonnet | Deux missions courtes, la seconde seulement après le go sur le coût. |
| Angles business, onglets, texte d'accompagnement, rapport, note Keyword Planner | `audit-redaction` | Opus | C'est là que se joue le ton, et c'est court en jetons. |
| Contrôles du dashboard assemblé | `audit-qualite` | Sonnet | Lecture et commandes de contrôle, sans rien corriger. |
| Demande, assemblage, arbitrage, archivage | le pilote | modèle de la session | Un `vues.py` fait 40 à 70 Ko, il faut tenir l'audit entier en tête. |

## Le déroulé

1. **La demande.** Le pilote écrit `<dossier>/demande.json` avec ce que l'utilisateur ou le demandeur a dit : `{"site": "…", "offre": "…", "type_de_demande": "…", "demande_le": "AAAA-MM-JJ", "mode": "entrant"}` (ou `"engage"`). Une valeur inconnue reste vide. Aucune adresse email dans le dossier. Le dossier est `audits/AAAA-MM-JJ-<slug>/` à la racine du coffre.
2. **La collecte** : `audit-collecte`. Il écrit aussi le relevé business sans les angles, et `serp-fr/serp.txt` quand l'utilisateur a fourni ses lectures de SERP.
3. **Le relevé citations IA** : cinq questions formulées comme un prospect les pose à une IA ; skill `geo-citations`, coût annoncé avant (questions × moteurs × passages), lancé après le go de l'utilisateur et seulement si un outil de collecte est disponible dans la session. Sans go ou sans outil, l'onglet dit « Citations IA non relevées pour cet audit. »
4. **La rédaction** : `audit-redaction`. Angles dans `releve-business.json`, contrat généré et validé, `vues.py`, `_data/email.json`, rapport, note Keyword Planner.
5. **L'assemblage** : commande ci-dessous, et lire le retour.
6. **Les contrôles** : `references/controles.md`, par `audit-qualite`. Puis le dashboard est servi en local et montré à l'utilisateur.
7. **L'archivage** : rapport dans `wiki/audit/`, note dans `wiki/keywords/`, entrée dans `wiki/log.md`, index à jour, commit sans push.

SEOKB2 ne publie rien et n'envoie rien : l'utilisateur transmet lui-même le dashboard et reprend le texte de `_data/email.json` dans son message.

## Le relevé business et le contrat

Un audit entrant n'a ni offre confirmée, ni conversion, ni capacité. Le contrat business (`data/opportunites-business.json`, schéma 0.1.0) se remplit quand même, en mode « données publiques » : tout ce qui y entre vient du site, de Google ou de la demande, avec son URL et sa date. Les offres lues sur le site sont des hypothèses (statut `hypothesis`, source = page citée) ; l'offre déclarée dans la demande est une déclaration client. Les recherches Keyword Planner sont des estimations fournisseur. Les opportunités sortent en porte `investigate` ; `retain` seulement si les trois portes sont démontrées par des sources (`portes` dans le relevé). Aucun scénario économique, aucun panel : les sections sans paramètre affichent « non estimable » dans le bloc replié ou sont omises.

`releve-business.json` (format et exemple fictif : `releve-business.exemple.json`, docstring de `business_public.py`) :

- `audit-collecte` remplit `site`, `date_collecte`, `projet`, `declare_par_le_client` (depuis `demande.json`), `offres` (chaque page qui vend : nom, URL, promesse citée mot pour mot, prix affiché ou `null`, conversion proposée par la page), `marches` (pays, langues, segments nommés sur le site, URL et extrait), `recherches` (Keyword Planner), `serp` (depuis `serp-fr/`), `sources`. Une inconnue reste `null`.
- le rédacteur corrige ces lectures s'il le faut et écrit `angles` : deux ou trois, chacun avec segment, offre, preuve (URL et extrait), manque, action (page nouvelle, page existante ou preuve à ajouter), recherches mesurées ou mots-clés en hypothèse, rang et raison du rang. Un angle sans preuve sur le site n'est pas écrit.

```bash
python3 -B .claude/skills/audit-complet-v2/business_public.py <dossier>/releve-business.json --output <dossier>/data/opportunites-business.json
python3 -B .seokb/base/wiki/methodes/opportunites-business/valider.py <dossier>/data/opportunites-business.json
```

Le générateur et le validateur demandent `jsonschema` (`python3 -m pip install jsonschema`). Le générateur refuse d'écraser une sortie et d'écrire dans `raw/`. Le dossier reste à l'état `proposed` : l'agent ne valide jamais. Le manifeste `.business.json` écrit à l'assemblage atteste les fichiers chargés et les calculs locaux, pas la collecte.

## Déclarations dans `vues.py`

```python
BUSINESS_CONTRACT = 'business-v1'
BUSINESS_INPUT = 'data/opportunites-business.json'  # relatif à vues.py
GEO_CONTRACT = 'geo-business-v1'
GEO_STATE = 'pending'   # 'complete' seulement après toutes les validations GEO
```

L'assembleur fait un seul calcul et place le rendu du contrat là où il ne gêne pas la lecture en 60 secondes : contexte et périmètre en fin de Fiche (V[0]), synthèse des opportunités repliée en fin de Résumé (V[1]) et à la place de `<!-- business-opportunities -->` dans Mots-clés business (V[7]), moyens et suivi en tête de l'onglet Analyse quand il existe (V[8]), stratégie GEO validée selon `GEO_STATE` (V[9]). Le Résumé lui-même est écrit par le rédacteur. Ne pas recréer une formule économique dans `vues.py`. `top20.build_business(chemin)` reste un adaptateur autonome pour un export séparé, sans note /10 ; le nombre de lignes découle des preuves, aucun quota rempli artificiellement.

Un dossier sans `BUSINESS_CONTRACT` ni `GEO_STATE` (audit d'avant la 2.6.0) : l'assembleur garde le contrôle historique des quatorze titres GEO. Aucun réassemblage d'un dossier déjà livré sans demande.

## Commandes

```bash
A=.claude/skills/audit-complet-v2

# collecte (audit-collecte) : relevé du site, puis mesures sur les 5 pages de pages5.txt
python3 $A/collecte/collecte.py releve <hôte canonique> <dossier>
python3 $A/collecte/collecte.py www <dossier>
python3 $A/collecte/collecte.py mesures <dossier>
python3 $A/collecte/collecte.py lighthouse <dossier>
python3 $A/collecte/collecte.py psi-retry <dossier>

# Keyword Planner : exports CSV de l'utilisateur vers planner.json
python3 $A/planner_csv.py <dossier> --idees idees1.csv [idees2.csv] [--exacts metriques.csv]

# synthèses (les seuls fichiers que le rédacteur lit), sortie redirigée dans <dossier>/synthese-<nom>.txt
python3 $A/collecte/lire_pages.py <dossier> > <dossier>/synthese-lire-pages.txt      # écrit aussi html/, avant compare_dom
python3 $A/collecte/synthese.py <dossier> > <dossier>/synthese-analyse.txt
python3 $A/collecte/maillage_detail.py <dossier> > <dossier>/synthese-maillage.txt
python3 $A/collecte/compare_dom.py <dossier> > <dossier>/synthese-compare-dom.txt
python3 $A/collecte/lh_detail.py <dossier> > <dossier>/synthese-lh.txt
python3 $A/collecte/lire_mesures.py <dossier> > <dossier>/synthese-psi.txt
python3 $A/collecte/lcp_table.py <dossier> > <dossier>/synthese-lcp.txt
python3 $A/digest.py <dossier>                                                       # écrit digest.md

# assembler (lire le retour : si le module casse, rien n'est écrit) ; avec le contrat business,
# une sortie existante est refusée : --remplace pour réassembler le dashboard de travail, jamais un livrable transmis
python3 -B $A/assemble.py <site> <dossier>/vues.py <dossier>/dashboard.html [--remplace]

# rapport Markdown avec les blocs business
python3 -B .seokb/base/wiki/methodes/opportunites-business/rapport.py <dossier>/data/opportunites-business.json --body <rapport-source.md> --audience audit --output <nouveau-rapport.md>

# captures de contrôle (Playwright)
node $A/collecte/shot.cjs <dossier>/dashboard.html <dossier-captures> --vues 1,2,5,9 --largeurs 1440,390
```

Arachnide (second crawl, facultatif) : `references/livrables.md` § 17. `regard-collecte.cjs` et `roadmap-audit` (mode engagé) : `references/analyse-suivi.md`.

## Ce que SEOKB2 ne fournit pas

| Besoin | Ce qui se passe sans lui |
|---|---|
| Lecture des SERP Google France | L'utilisateur relève les résultats lui-même et les consigne dans `serp-fr/serp.txt` (`references/livrables.md` § 19). Sans ce fichier, la SERP est « non lue » et ne se cite pas. Une recherche web faite par l'agent ne remplace jamais la lecture France. |
| Outil de relevé de citations IA | Le skill `geo-citations` prépare les questions et le protocole. Sans outil dans la session, le relevé n'est pas lancé et l'onglet le dit. |
| Volumes Keyword Planner | L'utilisateur exporte les CSV depuis son compte Google Ads ; `planner_csv.py` les convertit. Sans export, les mots-clés restent en hypothèse, sans volume. |
| Clé PageSpeed Insights | `PAGESPEED_API_KEY` dans `.env.local`. Sans clé, l'API refuse le plus souvent l'appel (erreur 429, quota partagé entre tous les appels sans clé) ; un relevé de moins de 5 Ko est un échec, pas une mesure. |
| Chrome, Lighthouse, Playwright | Installés par l'utilisateur. Un outil absent laisse la mesure « non disponible », dite comme telle. |
| Arachnide SEO Spider | Facultatif, dépôt public à cloner, dossier donné dans `ARACHNIDE_DIR`. |
| Publication et envoi | Hors périmètre : rien ne part depuis la session d'audit. |

## Règles qui ne bougent pas

- `raw/` est immuable. Les sorties nouvelles refusent d'écraser un livrable.
- Les relevés bruts (`lh/`, `psi/`, `maillage/`, `dom/`, `html/`, `arachnide/`, `crawl-initial.json`) ne se committent pas : `collecte.py` pose un `.gitignore` dans le dossier de l'audit.
- La coque `reference-dashboard-organikk-co.html` ne se redessine pas : chaque audit en garde le CSS, la barre latérale, les cartes et le JS, et ne remplace que le contenu. Le pied de la barre latérale est celui de la coque ; `assemble.py` le vérifie.
- Le mot « laboratoire », le motif « X, mais Y », les étiquettes de statut, « point de mesure », « Score SEO », la note /10 : interdits, contrôlés au grep (`references/controles.md`).
- Les SERP se lisent depuis la France. Une SERP non lue ne se cite pas.
- Aucun chiffre estimé ou inventé. « Non indexée » et « non testable » restent deux états distincts. Une inconnue du contrat reste `null`.
- Les validations humaines restent celles du contrat et de Stratégie GEO ; une validation de plan ne vaut pas accord sur le dashboard.

## D'où viennent les règles

Corrections de Tim sur ses propres audits, du 26/09 au 11/11/2026, datées dans `references/redaction.md` et `references/livrables.md`. Décisions du 11/11/2026 : Résumé en quatre blocs, contrat en mode données publiques, SERP France, GEO en deux niveaux, Analyse réservée aux clients engagés, skill découpé en routeur plus références. Les fichiers `workflow-audit.md`, `rapport-audit-seo-format.md` et `demande-observee.md` de ce dossier restent pour les skills qui les citent ; `workflow-audit.md` décrit l'ancien déroulé en neuf phases et ne pilote plus l'audit.
