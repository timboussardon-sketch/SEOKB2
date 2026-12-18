---
type: methode
title: Team stratégie SEO et GEO
aliases: [team-strategie, workflow-team-strategie]
tags: [seo, geo, agents, mots-cles, workflow]
created: 2026-11-12
updated: 2026-11-12
sources: 2
confidence: high
status: stable
---

# Team stratégie SEO et GEO

La team se déclenche pour « stratégie SEO GEO », « strat SEO GEO », « strat client », « stratégie SEO complète » ou « stratégie GEO ». « C'est quoi la suite ? » reprend l'équipe si un projet stratégie est identifiable. Elle retrouve les validations et indique le travail disponible ; la question ne vaut pas approbation.

Le skill est `.claude/skills/team-strategie/SKILL.md`. Les commandes sont dans [[agents/team-strategie-mode-emploi]]. La méthode métier de la stratégie complète reste [[methodes/ai-search-growth-system]] ; chaque mot-clé suit [[methodes/strategie-mot-cle-par-etapes]]. La doctrine est dans [[moc/doctrine-seo-reference]].

## Ordre du parcours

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

Le premier input est le client, son site, ses offres, ses objectifs et ses sources. Les mots-clés ne sont pas un prérequis : les termes fournis au départ sont des pistes d'exploration, pas des priorités validées. Les priorités sortent de la stratégie complète.

## Fonctionnement installé

Le code est dans `.seokb/runtime/team/`. Les données (base SQLite, briefs, workspaces, livrables) sont dans `wiki/projets/team-strategie/data/` du coffre.

| Élément | Fonction |
|---|---|
| team.py | Projets et missions SQLite, phases, accords sur empreinte, corrections et invalidation des dépendances |
| orchestration.py | Enchaînement complet, préparation idempotente, reprise et exécution séquentielle avec validations |
| gtm_contracts.py | Diagnostic, segments/offre, parcours/canaux et transmission GTM versionnée |
| contracts.py | Livrables structurés par phase, provenance et contrôles des transmissions |
| providers.py | Appel réel de Claude Code (`claude -p`) ou de Codex ; résultat JSON, méthodes chargées et événements conservés |
| keyword_adapter.py | Chargement des méthodes et validation des données avec le contrôleur canonique de strategie-mot-cle |
| server.py | Dashboard local en lecture seule ; ne lance aucun agent |

Les rôles sont pilote, go-to-market, business, recherche, stratégie par mot-clé, diagnostic SEO, visibilité IA, architecture-roadmap et qualité. Le coordinateur crée les missions de chaque phase selon leurs dépendances et les validations enregistrées. La consolidation finale reçoit toutes les stratégies mot-clé approuvées et refuse un portefeuille incomplet ou un livrable modifié depuis sa validation.

Le mode `seo` traite demande, technique, contenu, maillage, conversion et mesure. Le mode `seo-geo` ajoute les observations IA, la distribution et la mesure commerciale. Un spécialiste lancé par Claude Code lit le coffre sans l'écrire : pas de Bash, pas d'écriture, pas de sous-agent ; la recherche web exige `web: true` dans le brief. Les appels payants exigent un protocole et un budget validés.

## Première partie : stratégie SEO/GEO complète

| Étape | Agent | Sortie soumise à validation |
|---|---|---|
| Cadrage | Pilote | Offres, acheteurs, problème, conversion, sources et inconnues |
| Diagnostic GTM | Go-to-market | Sources, besoins, contradictions et lacunes |
| Segments et offre | Go-to-market | Clients prioritaires proposés, alternatives, positionnement, prix et capacité |
| Parcours et canaux | Go-to-market | Parcours d'achat, goulot, moyens et économie |
| Tests et transmission | Go-to-market | Expériences proposées, mesure et cadrage SEO/GEO versionné par ID GTM |
| Diagnostic et exploration | SEO et recherche | Contrôles du site, candidats business, intentions et questions sourcées |
| Sélection business | Team Mots-clés | Termes et questions justifiés |
| Analyse sémantique | Team Mots-clés | Trois vues vérifiées |
| Panel IA | Visibilité IA | Questions d'exploration et protocole : moteurs, modes, pays, langue, répétitions et coûts |
| Observations IA | Visibilité IA | Réponses originales, citations, erreurs et limites |
| Opportunités | Business | Besoins, opportunités, conditions et exclusions |
| Architecture | Architecture-roadmap | Destinations existantes ou candidates, preuves, chevauchements et préconisations |
| Roadmap globale | Architecture-roadmap | Actions, moyens, dépendances, distribution et mesure |
| Stratégie complète | Pilote | Synthèse globale, treize parties GEO, choix, candidats admissibles ou exclus et limites |

Le diagnostic et l'exploration SEO ne deviennent disponibles qu'après la transmission GTM approuvée. Les candidats explorés référencent les IDs GTM ; les missions reçoivent les versions approuvées et leurs empreintes. Une correction d'offre ou de cible invalide les travaux dépendants. Les sections de la synthèse référencent les phases correspondantes : un texte générique qui cite seulement le cadrage est refusé.

Une collecte GEO sans aucune réponse réelle reste bloquée : le coordinateur ne collecte pas les réponses des moteurs IA, elles arrivent d'un outil de collecte ou d'un import avec leur reçu d'origine. Un contrôle technique non réalisé reste déclaré comme tel.

## Transmission

Conserver la sélection, les exclusions, les arbitrages et les trois liens vérifiés avec le diagnostic.

## Troisième partie : approfondissement par mot-clé

Un agent logique distinct traite chaque terme sélectionné, à tour de rôle. Il garde son contexte pendant ses trois phases :

1. Qualification précise et micro-intentions.
2. Questions des acheteurs : terrain, recherches, expertise, puis hypothèses identifiées.
3. Preuves propriétaires pertinentes, qualité et collectes manquantes.

Chaque phase est soumise à validation. Les agents reçoivent la stratégie globale et la sélection approuvées ; ils approfondissent le sujet sans reconstruire une stratégie globale indépendante.

## Quatrième partie : consolidation et qualité

Quand toutes les stratégies mot-clé sont validées, le rôle Architecture-roadmap affine la roadmap commune : actions dédoublonnées, preuves à collecter, pages à traiter, responsables, capacité et dépendances. Le contrôle qualité confronte ensuite cette consolidation à la stratégie globale, à la sélection et aux travaux des agents. Le dossier ne passe à terminé qu'après un contrôle conforme et la validité de toutes ses dépendances. Une correction sur un mot-clé conserve les phases globales inchangées ; une correction de la stratégie globale invalide les phases qui en dépendent.

## Go-to-market

L'agent applique le skill [[agents/go-to-market]]. Ses phases sont diagnostic commercial, segments/offre, parcours/canaux et tests/transmission. Les lectures et les propositions précèdent chaque accord humain. Le rôle Business continue de traiter les opportunités de recherche et les priorités par mot-clé.

Le workflow 5 traite les nouveaux projets avec le registre de preuves. Le workflow 4 reste disponible pour les anciens dossiers. Changer les mots-clés sélectionnés après la création des agents exige une nouvelle version explicite de projet ; les missions existantes ne sont pas effacées.
