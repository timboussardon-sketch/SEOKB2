# Étape 7 bis. Big FAQ questions/réponses

Demande de Tim du 05/12/2026 : « BIG FAQ « questions/réponses » ».

## Forme

`seo-faq-query` limite la FAQ d'une page à 5 à 7 questions et reste obligatoire pour toute FAQ publique. La big FAQ est donc un ensemble :

- une page hub qui liste toutes les questions par thème, chaque question liée à sa page de réponse (jamais un lien `#` vers une ancre) ;
- des pages FAQ thématiques de 5 à 7 questions chacune, chaque groupe passé par `seo-faq-query` ;
- les questions qui ont déjà leur réponse dans la page référence, un guide ou la base publique renvoient vers cette page au lieu d'être dupliquées.

## Matière

1. Les 10 à 15 questions commerciales par mot-clé (`01-mots-cles-questions.md`).
2. Le niveau 2 de `seo-base-publique` (50 à 100 questions de confiance).
3. Les questions réelles du coffre : tickets, verbatims, transcripts, emails clients.

Une question entre si elle a une source (une personne l'a posée, ou elle figure dans un livrable validé) et une réponse sourcée. Pas de question inventée pour remplir un thème.

## Plan à livrer (phase de team)

`$D/07b-faq.md` : questions retenues avec source, thème, page qui porte la réponse (existante, prévue ou FAQ thématique), questions écartées et pourquoi. Chaque page FAQ thématique et la page hub passent par `phases-page.json`.
