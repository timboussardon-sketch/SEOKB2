---
type: moc
title: MOC — Rédaction et ton de voix
aliases: [moc-redaction, moc-ecriture, moc-ton]
tags: [moc, redaction, anti-ai-writing, ton-de-voix]
created: 2026-05-16
updated: 2026-12-22
sources: 0
confidence: high
status: living-doc
---

# MOC — Rédaction et ton de voix

> La mécanique d'écriture. Règle §11 d'AGENTS.md : on relit [[concepts/anti-ai-writing]] avant toute rédaction et on s'auto-vérifie après. Non négociable.

## Ordre de lecture

1. [[concepts/anti-ai-writing]] — anti-patterns IA + 35 patterns positifs Tim, le document central
2. [[concepts/workflow-redaction-8-etapes]] — le pipeline 8 prompts séquentiels (règle §12)
3. [[concepts/test-substitution-llm]] — le filtre binaire pré-production
4. [[concepts/surprise-gap]] — ce qui rend un contenu mémorable, côté écriture
5. [[sources/2026-04-25-tim-ton-de-voix-extraction-terrain]] — 35 patterns + 5 intros + 5 closings + 10 règles
6. [[sources/2026-03-31-tim-workflow-redaction]] — l'Article Engine 8 étapes
7. [[concepts/answer-first-pattern]] — réponse directe 2-3 phrases, validé A/B

## Équipe rédaction

Suivre le [[workflows/workflow-redaction-production|workflow en cinq phases validées]]. Le pilote confie le premier avis à l’agent indépendant [[methodes/juge-contenu|Juge contenu]] avec Sonnet dans Claude Code ou GPT-6.1 Sol dans Codex. Après la réécriture française et `slop.mjs`, il le relance si le texte, ses preuves ou son rendu ont changé. Il vérifie les sept notes justifiées, la moyenne sur 10, le verdict et la version évaluée avant validation. Le skill peut aussi évaluer seul un article existant.

## Articulation des règles

§10 règle 5 (doctrine, niveau stratégique) + §11 (anti-AI, niveau mécanique) + §12 (workflow article, niveau process) + §13 (attribution `raw/auteurs/`). Les quatre se cumulent. Un article long = §12 + §11 à chaque étape.

## Ce qui n'est pas tranché ici

- [[hypotheses#H-002]] Surprise Gap → citation LLM (`ouvert`)
- [[hypotheses#H-008]] answer-first en français (`ouvert`)
- Worksheet ton de voix bootcamp non ingéré : [[ingest-backlog#priorité-3-à-traiter-selon-valeur|backlog P3]]

Pages liées : [[000-home]] · [[moc/moc-aeo-geo]] · [[moc/moc-vente-objections]] · [[hypotheses]]
