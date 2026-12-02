---
type: methode
title: "Audit complet V2 : la méthode en vigueur"
aliases: [audit-complet-v2-methode, methode-audit-v2]
tags: [audit, methode, business, seo]
created: 2026-11-11
updated: 2026-12-02
sources: 8
confidence: high
status: draft
---

# Audit complet V2 : la méthode en vigueur

Depuis SEOKB2 2.7.0, le livrable est un rapport Word et chaque analyse sort de son skill appliqué en entier par l'agent `audit-analyse`. Ce que cette page dit des onglets du dashboard décrit la version 2.6.0 ; les références à jour sont dans `.claude/skills/audit-complet-v2/references/` (`specification.md`, `livrables.md`, `controles.md`).

Méthode arrêtée par Tim le 2026-11-11, après l'audit de son propre skill. Cette page porte la méthode de l'audit telle qu'elle s'applique. Le skill `.claude/skills/audit-complet-v2/` l'exécute, piloté par `team-audit` ; il ne la définit pas. Voir aussi [[methodes/opportunites-business]] et [[methodes/rapport-audit-seo-format]].

## Où vit quoi

| Quoi | Où | Statut |
|---|---|---|
| Phases 0 à 7 et barème 7A (pondérations par dimension, pénalités par gravité, plafonds) | [[raw/bootcamp4/workflow-audit-bootcamp4]] | source historique, immuable |
| Ce qui s'y ajoute ou le remplace depuis le 28/09/2026 | cette page | méthode en vigueur |
| Contrat business (demande observée → opportunité → valeur → moyens → mesure) | [[methodes/opportunites-business]], [[methodes/opportunites-business-integration]] | validé le 05/11/2026 |
| Format du rapport de pré-décision | [[methodes/rapport-audit-seo-format]] | brief du 23/09/2026 |
| Règles de rédaction, onglets, contrôles, suivi hebdomadaire | `references/` du skill (`redaction.md`, `livrables.md`, `controles.md`, `analyse-suivi.md`) | corrections de Tim datées |

## Deux modes

| | Audit entrant | Audit engagé |
|---|---|---|
| Déclencheur | prospect ou demande reçue : site, offre à développer, type de demande attendue (`demande.json`) | client en accompagnement, ou site de l'utilisateur |
| Résumé | quatre blocs : ce que le site vend et à qui ; deux ou trois angles business (segment, offre, preuve sur le site, manque, page à créer ou à renforcer, mot-clé mesuré ou en hypothèse, SERP France) ; ce qui bloque ces pages ; ordre de production. Score et confiance repliés | idem |
| Onglet Analyse | absent | suivi hebdomadaire (règle du 21/10) |
| Onglet Stratégie GEO | en attente, plus un relevé de citations IA sur cinq questions quand l'utilisateur a donné le go sur son coût | treize parties du contrat, validations faites |
| Roadmap | ordre de production, sans date (capacité inconnue) | `roadmap-audit`, semaine par semaine |
| Texte d'accompagnement (`_data/email.json`) | deux angles et la première action, repris par l'utilisateur dans son message | n'a pas lieu |

## Les phases

| Phase | Ce qu'elle produit | Skill ou outil | Où ça s'affiche |
|---|---|---|---|
| 0 · Positionnement | relevé business : offres lues sur le site (promesse mot pour mot, URL), marchés, déclaration du demandeur, recherches Keyword Planner, SERP Google France, angles | `business_public.py`, lectures de SERP consignées dans `serp-fr/serp.txt`, `seo-top20-mots-cles-business` | Résumé blocs 1, 2, 4 ; onglet 7 |
| 1 · Indexation | état HTTP, robots, sitemap, rendu, inspection Google avec Search Console | `indexation-check` | onglet 2 |
| 1bis · Vitesse | terrain au 75e percentile, Lighthouse en diagnostic | `seo-core-web-vitals` | onglet 5 |
| 2 · Quick wins | avec Search Console seulement | `seo-quick-win` | onglet 7 |
| 3 · Contenu et pertinence | pages business lues sur la SERP réelle, sous-contrôle Hn | `seo-contenu-pertinence`, `seo-structure-hn` | onglet 4 |
| 4 · Cannibalisations | trois états, aucun seuil de taille | `seo-cannibalisation` | onglet 7 |
| 5 · Maillage | structure, puis data avec Search Console | `maillage-systeme`, `maillage-interne-gsc` | onglet 3 |
| 6 · Synthèse | les quatre blocs | rédacteur | Résumé |
| 6bis · Analyse (engagé) | contradictions, boutons testés, roadmap, journal | `regard-collecte.cjs`, `roadmap-audit` | onglet 8 |
| 7 · Rapport et score | barème 7A, confiance | rédacteur | Résumé replié, `wiki/audit/` |
| 7bis · GEO | en attente et citations IA, ou stratégie complète | `geo-citations`, `strategie-geo` | onglet 9 |

Une phase nourrit la suivante : ne pas paralléliser ce qui dépend d'une phase amont.

## Les huit points portés du skill vers la méthode

Définis dans le skill le 28/09/2026, tranchés par Tim le 11/11/2026.

1. **Contenu et pertinence.** La Phase 3 du fichier historique dit « architecture Hn ». L'audit évalue la pertinence des pages business sur la SERP réelle : format attendu, question sans réponse, promesses sans preuve, doublon, title et description ; le contrôle Hn devient un sous-contrôle.
2. **« Ce qui progresse, régresse et compte pour l'activité ».** Avec Search Console : périodes comparables, segments seulement s'ils changent le diagnostic, positions lues comme des moyennes, potentiel et résultat en deux colonnes. Depuis le 11/11 dans l'onglet 7.
3. **Contrôle du rendu.** Code initial contre page rendue par Chrome sur chaque page du périmètre ; « le contenu principal et les liens dépendent du JavaScript » se dit page par page.
4. **Données terrain, mobile par défaut.** La Phase 1bis historique dit « TBT suffisant pour 80 % des cas ». L'audit évalue sur LCP, INP et CLS au 75e percentile et diagnostique avec Lighthouse ; mobile par défaut, ordinateur si l'usage le justifie ; sans terrain, « Expérience réelle non évaluée ».
5. **Objectifs business avant l'audit.** La demande précise l'offre à développer et le type de demande attendue. Sans réponse, les offres lues sur le site sont des hypothèses, écrites comme telles.
6. **Données structurées.** Validité, correspondance au visible, fonctionnalité Google visée. FAQ : résultats enrichis retirés par Google le 7 mai 2026.
7. **Analyses conditionnelles.** Facettes, langues, local, logs, autorité externe, ouvertes sur déclencheur ; le Résumé dit lesquelles.
8. **Autorité externe.** Sans données de liens, « Autorité externe non évaluée » ; une recommandation de contenu à la place est une erreur.

## Le score et la confiance

Barème 7A conservé (Tim, 28/09 : source de vérité unique). Le score s'appelle « Santé technique et on-page du périmètre audité » ; « Score SEO » est interdit (29/09). La confiance s'affiche et s'explique en texte visible (29/09). Depuis le 11/11 le tout est replié sous les quatre blocs du Résumé. « État par zone » sort de la synthèse ([[methodes/rapport-audit-seo-format]] § 8 des corrections V2) : chaque onglet ouvre sur son diagnostic. Deux règles en appliquant le barème : l'observation seule ne retire aucun point ; une dimension non évaluée sort du total ; un 100 par défaut est une erreur.

## Pourquoi le Résumé parle d'abord d'activité

Dans les calls de vente de Tim, les motifs de signature relevés sont le temps, la structure, la trésorerie et le trop d'outils : aucun ne cite un défaut technique. D'où le Résumé en quatre blocs et le texte d'accompagnement en deux angles.

## Ce qui reste à la main de l'utilisateur

- Le go sur le coût du relevé de citations IA, à chaque audit : le skill `geo-citations` l'exige, et aucun outil de collecte n'est fourni avec SEOKB2.
- La lecture des SERP Google France : SEOKB2 ne fournit pas d'outil. Les lectures faites par l'utilisateur vont dans `serp-fr/serp.txt` ; sans elles, la SERP est « non lue ».
- La transmission du dashboard : rien n'est publié ni envoyé depuis la session d'audit.
