---
type: methode
title: Juge contenu
aliases: [juge-contenu, contrôle d’utilité éditoriale]
tags: [redaction, skills, verification]
created: 2026-12-04
updated: 2026-12-22
sources: 1
confidence: high
status: stable
name: juge-contenu
description: Évalue l’utilité et la densité d’un article sur 10 avec preuves et corrections localisées. La Team Rédaction confie le premier avis et les nouvelles évaluations après correction à l’agent indépendant du même nom.
---

# Juge contenu

Version intégrale du skill installé dans `.claude/skills/juge-contenu/SKILL.md`. Le contrôle intervient à la fin du [[workflows/workflow-redaction-production#Équipe rédaction|workflow de rédaction]]. Pour retrouver les méthodes de rédaction, ouvrir [[moc/moc-redaction#Équipe rédaction|Équipe rédaction]].

Lis la version à livrer, titre, corps, captures, légendes, liens, FAQ et éléments à copier compris. Pour un article déjà public, relève la version effectivement servie. Identifie le lecteur, sa question principale et le résultat qu’il cherche à obtenir. Compare plusieurs articles avec la même grille, chacun au regard de sa propre promesse.

## Sept critères, de 1 à 10

| Critère | Question à vérifier |
|---|---|
| Apport original | Qu’apprend le lecteur au-delà d’un résumé courant du sujet ? Cherche un choix expliqué, une méthode réutilisable, une observation ou une analyse. |
| Solidité des preuves | Les sources, captures, dates, chiffres et limites soutiennent-ils les affirmations, en particulier le titre et les causalités ? |
| Travail montré | Peut-on suivre ce qui a été fait, à partir de quelles données et avec quel résultat ? Une capture d’entrée et une sortie vérifiable remplissent des rôles différents. |
| Réponse à la question du titre | Le lecteur obtient-il la réponse promise, avec le périmètre et les décisions qui changent selon le cas ? |
| Clarté de la structure | La réponse, les étapes et leurs preuves se trouvent-elles facilement ? Repère les résumés qui répètent l’intro, les FAQ redondantes et les repères de brouillon. |
| Actualité des informations | Les informations susceptibles de changer ont-elles été vérifiées ? Pour un sujet stable, juge l’applicabilité des éléments, sans exiger de date décorative. |
| Passage à l’action | Le lecteur sait-il quoi faire, avec quelles entrées et comment reconnaître un résultat correct ? Pour un article d’analyse, juge la capacité à comprendre ou à trancher. |

Repères : **moins de 4** remplissage ou promesse vide, **de 4 à moins de 7** quelques éléments utiles avec des trous importants, **de 7 à moins de 9** utile et applicable avec des limites identifiables, **de 9 à 10** précis, solide et exploitable. Calcule la moyenne simple des sept notes, arrondie à un chiffre après la virgule. Ces notes décrivent la qualité éditoriale. Elles ne mesurent ni l’origine humaine ou IA du texte, ni ses chances de classement.

## Vérification

- Pour chaque critère, cite un extrait court ou une section, explique l’effet sur le lecteur et distingue ce qui a été vérifié de ce qui reste à confirmer. Ouvre les sources quand l’affirmation en dépend. Vérifie que chaque capture montre bien ce que la légende ou le texte lui fait dire.
- Fais passer les problèmes de fond avant les défauts de style. Une courbe d’impressions ne démontre ni une reprise des clics ni un lien de causalité. Un prompt avec une capture d’entrée peut être utile sans fournir la preuve d’un résultat. Un chiffre présenté comme règle de travail doit être qualifié comme tel quand sa portée est locale.
- Repère les sections qu’on pourrait retirer sans faire perdre une information, une preuve ou une décision. Localise les répétitions entre intro, encadré, corps et FAQ. Un texte fluide peut rester creux.
- Sépare les corrections critiques de la note. Une erreur factuelle qui change la décision, un titre qui attribue une cause sans preuve, un élément promis absent ou une instruction qui ne peut pas fonctionner doivent être signalés même si la moyenne est haute. Aucun seuil automatique de publication.

## Livrable et rôle dans l’équipe rédaction

Donne le verdict et la note en premier, puis les sept notes, les points forts, les défauts localisés et les corrections prioritaires. Dans une comparaison, tranche et explique l’écart. Ne fabrique ni source, ni donnée, ni test, ni expérience.

Pour le premier avis sur un article et chaque nouvelle évaluation après correction, le pilote lance l’agent indépendant `juge-contenu` avec Sonnet (`sonnet`) dans Claude Code ou GPT-6.1 Sol (`gpt-6.1-sol`) dans Codex. Dans Codex, utiliser `fork_turns="none"` et joindre le dossier de contrôle au mandat. Si l’agent ou son modèle est indisponible, le signaler à l’utilisateur et laisser le jugement en attente, sans utiliser le modèle du pilote. Cette règle concerne uniquement le Juge contenu.

Le premier verdict précède la réécriture française et le contrôle `slop.mjs`. Si le texte, ses preuves ou son rendu changent, le pilote relance le Juge sur la version corrigée. Il consigne l’empreinte de la version, les sept notes justifiées, la moyenne, le verdict et les limites ou corrections avant validation. Le vérificateur contrôle les faits et la fidélité aux sources. Le skill reste disponible seul pour évaluer un article existant.
