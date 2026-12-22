---
type: concept
title: Workflow rédaction 8 étapes (Article Engine)
aliases: [workflow-redaction-8-etapes, article-engine, pipeline-redaction]
tags: [doctrine-tim, workflow, redaction, surprise-gap, grounding-score, operationnel]
created: 2026-04-12
updated: 2026-12-22
sources: 2
confidence: high
status: stable
---

# Workflow rédaction 8 étapes (Article Engine)

**L'artefact opérationnel central** de la doctrine Tim. Pipeline séquentiel où chaque étape alimente la suivante. Détail complet dans [[sources/2026-03-31-tim-workflow-redaction]].

## Équipe rédaction

En production, les huit opérations alimentent cinq phases. Le consultant valide successivement le brief, la structure Hn, les données dans les Hn, la FAQ et l’article rédigé. Les deux entrées sont `team-redaction` et `seo-workflow-article`.

Le pilote confie le premier avis à l’agent indépendant [[methodes/juge-contenu|Juge contenu]] avec Sonnet dans Claude Code ou GPT-6.1 Sol dans Codex. Après la réécriture française et `slop.mjs`, il le relance si le texte, ses preuves ou son rendu ont changé. Il vérifie les sept notes justifiées, la moyenne sur 10, le verdict et la version évaluée avant validation. L’équipe termine un article avant d’entamer le suivant.

## Les 8 étapes

1. **Surprise Gap** — identifier ce que 80% des articles disent vs ce qui manque ([[concepts/surprise-gap]])
2. **Ancrage local** — signaux E-E-A-T géographiques/sectoriels précis
3. **Données chiffrées** — statistiques sourcées, argumentatives pas décoratives ([[concepts/data-proprietaire]], [[concepts/information-gain]])
4. **Inversions expertes** — corriger les croyances fausses (arme fatale du [[concepts/surprise-metric]] : rien ne génère plus de gradient que "ce que vous croyez est faux")
5. **Architecture narrative** — plan Low→High Surprise, passage ancré marqué ([[concepts/grounding-score]])
6. **Rédaction principale** — prose 2000-2500 mots, TENSION→RÉSOLUTION→PREUVE, anti-patterns IA vérifiés ([[concepts/anti-ai-writing]])
7. **FAQ micro-intentions** — questions longue traîne stade "presque convaincu"
8. **Article final** — compilation, checklist anti-patterns, passage ancré, bloc authorship

## Pourquoi c'est important

Ce workflow est l'**instanciation opérationnelle** de tous les concepts SEO/GEO de cette KB :
- Le [[concepts/surprise-gap]] est l'étape 1 (diagnostic) ET l'étape 4 (inversions)
- Le [[concepts/grounding-score]] est l'étape 5 (passage ancré) ET l'étape 8 (bloc authorship)
- L'[[concepts/information-gain]] est l'étape 3 (données chiffrées sourcées)
- La [[concepts/surprise-metric]] structure l'étape 5 (architecture Low→High)
- Le [[concepts/anti-ai-writing]] est le garde-fou des étapes 6 et 8

C'est **le workflow qui produit du contenu GEO-optimisé** tel que défini par la synthèse [[syntheses/doctrine-seo-post-sge]].

## Relation au framework parent

Ce workflow est la **couche exécution** de [[concepts/ingenierie-semantique-inversee]]. Le framework donne la direction stratégique (vecteurs de surprise, neural memory entry, associative memory chain), le workflow traduit en prompts exécutables.

## Pages liées

[[sources/2026-03-31-tim-workflow-redaction]] · [[sources/2026-03-31-tim-profil-et-regles]] · [[concepts/ingenierie-semantique-inversee]] · [[concepts/surprise-gap]] · [[concepts/surprise-metric]] · [[concepts/grounding-score]] · [[concepts/information-gain]] · [[concepts/data-proprietaire]] · [[concepts/anti-ai-writing]] · [[syntheses/doctrine-seo-post-sge]]
