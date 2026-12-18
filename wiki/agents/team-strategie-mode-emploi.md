---
type: methode
title: Utiliser la team stratégie SEO GEO
aliases: [mode-emploi-team-strategie]
tags: [seo, geo, agents, workflow]
created: 2026-11-12
updated: 2026-11-12
sources: 1
confidence: high
status: stable
---

# Utiliser la team stratégie SEO GEO

Dashboard : `python -X utf8 .seokb/runtime/team/server.py --port 0`, puis ouvrir l'adresse localhost imprimée. Il affiche les projets et les livrables. Les ordres passent par la conversation avec l'agent. Présentation et parcours : [[agents/team-strategie]].

## Prérequis

Claude Code (commande `claude`) ou Codex (commande `codex`, connexion ChatGPT) dans le PATH. Sans réglage, Claude Code est choisi. Variables d'environnement facultatives :

| Variable | Effet |
|---|---|
| `SEOKB_TEAM_AGENT` | `claude` ou `codex` impose l'agent |
| `SEOKB_TEAM_MODEL` | Modèle passé à Claude Code (`sonnet`, `opus`…) |
| `SEOKB_TEAM_MAX_BUDGET_USD` | Plafond de dépense par mission, Claude Code |
| `SEOKB_TEAM_MAX_TURNS` | Nombre maximal de tours par mission, 40 par défaut |
| `SEOKB_TEAM_TIMEOUT` | Délai maximal par mission en secondes, 900 par défaut |

Chaque mission consomme un appel sur le compte choisi. Annoncer ses conditions avant tout lancement.

Un dossier d'opportunités chiffré passe par un validateur qui requiert `python -m pip install jsonschema`. Sans estimation chiffrée, rien à installer.

## Entrée du projet

Donner le client, le site, les offres, les objectifs, le coffre et les sources disponibles. Les mots-clés sont facultatifs ; s'ils sont fournis, ils servent de pistes d'exploration.

Exemple : « Lance la stratégie SEO GEO complète pour [client], à partir de [site et coffre]. »

Pour reprendre : « C'est quoi la suite pour [client] ? ». L'agent retrouve les validations, les blocages et la prochaine tâche. Une ambiguïté entre projets conduit à demander lequel.

## Commandes du pilote

Depuis la racine du coffre (`python` désigne `python3`, `python` ou `py -3` selon le poste) :

```sh
python -X utf8 .seokb/runtime/team/team.py status
python -X utf8 .seokb/runtime/team/team.py start wiki/projets/team-strategie/data/briefs/client.json
python -X utf8 .seokb/runtime/team/team.py next ID_PROJET
python -X utf8 .seokb/runtime/team/team.py prepare ID_PROJET
python -X utf8 .seokb/runtime/team/team.py run-ready ID_PROJET
python -X utf8 .seokb/runtime/team/team.py approve ID_MISSION SHA --message "Accord exact" --user-approved
python -X utf8 .seokb/runtime/team/team.py revise ID_MISSION --message "Correction exacte"
python -X utf8 .seokb/runtime/team/team.py retry ID_MISSION
python -X utf8 .seokb/runtime/team/team.py recover ID_MISSION
```

Le brief est un objet JSON : `name`, `site`, `objective`, `request`, `mode: seo|seo-geo`, `vault` absolu (le coffre actuel par défaut), `keywords` facultatif, `sources`, contexte et contraintes. Le coffre doit exister avec un fichier AGENTS.md. `web: true` autorise la recherche publique utile au mandat, pas une dépense API.

`prepare` crée les missions dont les prérequis sont validés. `run-ready` lance une mission disponible. Relire la remise avant la suite. Utiliser `revise` pour une correction et `retry` pour un échec technique.

## Fichiers

`wiki/projets/team-strategie/data/` contient la base `team.sqlite3`, les briefs, les workspaces (prompt, événements et réponse de chaque appel) et les livrables en Markdown. Le dashboard écoute uniquement localhost et ne déclenche aucune mission. Les sources originales du coffre client restent référencées, jamais copiées ni modifiées.

[[agents/team-strategie]] · [[methodes/strategie-mot-cle-par-etapes]]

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

## Utiliser le coordinateur

Les nouveaux briefs du workflow 4 enregistrent `semantic_after=priorisation`. Dans `semantic_options`, les chemins source, context et review sont relatifs au coffre client. Le pilote peut préciser anchor, sheet, dim, notes, refit et large. Lire `.claude/skills/analyse-semantique-seo-geo/architecture.md`. Sans fichier, le calcul part des termes sélectionnés et questions rattachées. Compléter le corpus avec les pièces pertinentes du dossier.

La première partition reste provisoire sans arbitrage métier. Le pilote examine le snapshot, produit revue.json et relance architecture.py sur les coordonnées conservées. Ne fournir `external_review_authorized: true` que si le partage de ces données avec le fournisseur choisi est explicitement autorisé. Sinon, conserver la remise locale, utiliser `revise` après blocage puis `submit`. Référencer les trois chemins absolus sous files[].source_file dans l’ordre similarites.xlsx, proximite.xlsx et clusters.xlsx, dans le coffre. Citer exploration, transmission GTM et sélection avec leurs empreintes. Vérifier les documents natifs, reporter leurs liens et les limites dans le dossier final. Une collecte absente reste à vérifier.

Pour les nouveaux dossiers, appliquer le [contrat du workflow 5](team-strategie-contrat.md). Ce guide conserve les commandes historiques.
