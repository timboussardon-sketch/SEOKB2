---
name: seo-workflow-article
description: "Article SEO en 5 phases validées (brief, Hn, data, FAQ, rédaction) et 8 étapes. « workflow article », « écris un article »."
---

# Skill — Workflow Création Article Complet (8 étapes)

**Règle fondamentale de rédaction.** Toute création, réécriture, optimisation ou mise à jour de contenu, y compris sur passation d’une autre équipe, commence par `.claude/skills/team-redaction/SKILL.md`. Avant toute délégation, le pilote exécute `scripts/editorial.py start` ou `resume` selon `references/pilotage.md` de cette équipe. Lire `config/editorial.yaml` du coffre actif, transmettre le paquet `assign` de chaque rôle et exiger les validations journalisées `data` puis `final`. Configuration absente ou invalide, contrôle manquant, anomalie critique ou incertitude déterminante bloquent la validation. Aucune dérogation par note ou mémoire d’agent. Avec `ymyl_juridique`, transmettre les deux spécifications à chaque intervenant, appliquer la réécriture 01 et demander le contrôle indépendant 02 avant validation des données puis après la dernière retouche. Préserver les passages corrects. Garder le parcours habituel en `standard`.

## Workflow obligatoire pour toute rédaction et correction (règle du 2026-11-06)

Toujours appliquer **brief → structure Hn → data dans les Hn → FAQ → rédaction**, avec validation explicite de chaque phase avant la suivante. Cela s'applique aussi à une réécriture, à une correction de wording et à une passe anti-IA sur un article ou une page de contenu. La longueur, l'urgence et le caractère mineur de la correction ne permettent pas de sortir du workflow.

Avant toute intervention sur le texte, lire `.claude/skills/seo-workflow-article/SKILL.md` et vérifier les cinq livrables, leurs versions et leurs validations. En reprise, conserver les validations dont le livrable et le périmètre sont inchangés ; rouvrir la phase touchée et faire valider la correction. Un changement de H1/H2/H3 rouvre la structure, une nouvelle donnée rouvre la data, une nouvelle réponse rouvre la FAQ. Une phase absente ou non validée doit être traitée avant les phases qui en dépendent.

`redaction-naturelle` et `redaction-anti-ia` interviennent dans la phase rédaction. Leurs scripts et leurs passes de correction ne remplacent jamais le workflow. Tracer dans le suivi les fichiers, accords explicites, changements et phase courante. Une correction ou un rappel du processus ne vaut pas validation d'un livrable.

## Quand utiliser ce skill

Pipeline de rédaction d'article SEO en 8 étapes séquentielles. Chaque étape alimente la suivante : Surprise Gap → Ancrage local → Données chiffrées → Inversions expertes → Architecture narrative → Rédaction principale → FAQ micro-intentions → Compilation finale. Produit un article 2000-2500 mots en prose continue, avec passage ancré (150-200 mots) et bloc authorship (~50 mots extractible Position 0).

TOUJOURS utiliser ce skill quand l'utilisateur dit : "créer un article", "rédiger un contenu", "workflow article", "pipeline éditorial", "article de A à Z", "aide-moi à écrire un article sur [sujet]", "lance les 8 étapes", "applique le workflow rédaction".

Ce skill est invoqué seul pour rédiger un article à partir d'un brief simple. Pour un pipeline complet incluant le décodage sémantique RRF en amont et la checklist fact-check en aval, utiliser plutôt `team-redaction` qui appelle ce skill comme phase 4.

Frameworks intégrés : Surprise Score (Titans/MIRAS), Grounding Score (Triade SERP), Anti-AI Writing, E-E-A-T local. Temps estimé : 1h30 à 2h30 selon complexité.

## Quand déclencher

Pipeline complet A→Z pour produire un article SEO différenciant et prêt à publier. Chaque étape alimente la suivante — impossible de sauter une étape sans dégrader le résultat.

**Triggers** : "créer un article", "rédiger un contenu", "workflow article", "pipeline éditorial", "article de A à Z", "aide-moi à écrire un article sur [sujet]".

**Temps estimé** : 1h30 à 2h30 selon complexité.

## Input requis (avant de commencer)

```
MOT-CLÉ      : [mot-clé principal]
STRUCTURE HN : [hiérarchie H1/H2/H3]
IDÉES        : [angles, données, points à ne pas oublier]
LOCALISATION : [zone géographique]
SECTEUR      : [secteur d'activité]
AUDIENCE     : [qui va lire]
```

Si ces variables ne sont pas fournies par l'utilisateur, les demander AVANT de commencer. Ne pas deviner.

## Du brief au plan

Avant les titres, appliquer « Avant le plan » dans `seo-brief-contenu` au dossier Obsidian du projet actif. Le pilote vérifie le relevé des faits ou de la méthode et le transmet avec le brief validé à la personne qui prépare le plan. En reprise, réutiliser le relevé après vérification des sources. S’il manque ou si une contradiction change la réponse, reprendre la recherche avant les titres. Conserver les accords sur les étapes inchangées.

## Process en 5 phases validées (règle du 2026-10-21) — prime sur tout le reste

Consigne de l'utilisateur : « TOUJOURS RESPECTER, TOUJOURS : brief, structure Hn, ensuite ajoute data dans le Hn, puis rédaction. Chaque phase doit être validée par le consultant. »

*Mise à jour du 2026-10-28 : la FAQ Query est une phase à part entière, entre la data et la rédaction.*

| Phase | Livrable montré au consultant | Étapes du skill mobilisées |
|---|---|---|
| 1. Brief | Brief (skill `seo-brief-contenu`) : requête, intention, angle, cible, Surprise Gap | Input requis + étape 1 (Surprise Gap) |
| 2. Structure Hn | H1/H2/H3 seuls, sans prose (skill `seo-structure-hn-v2`) | Étape 5 (architecture narrative), réduite aux Hn |
| 3. Data dans les Hn | La même structure Hn, avec sous chaque H2/H3 les chiffres, sources, verbatims, cas et inversions qui le nourrissent ; trou = `[MATIÈRE MANQUANTE]` | Étapes 2 (ancrage), 3 (données chiffrées), 4 (inversions) rangées sous chaque Hn |
| 4. FAQ Query | FAQ de la page (skill `seo-faq-query`) : 5 à 7 questions, une par vecteur sémantique, réponses citables isolément, chaque réponse reliée à la data validée en phase 3 ; trou = `[MATIÈRE MANQUANTE]` | Skill `seo-faq-query` |
| 5. Rédaction | Article rédigé à partir des données et de la FAQ validées | Étapes 6, 7, 8 et contrôle final d’utilité éditoriale |

Règles :
- **Une phase par tour.** Livrer la phase, puis s'arrêter et demander la validation. Jamais deux phases dans la même réponse, même si la suite paraît évidente.
- **Validation = accord explicite du consultant** sur cette phase. Le silence, un « ok continue » donné sur une autre phase, ou un brief fourni par l'utilisateur sans mot de validation ne valent pas validation.
- **Une correction relance la même phase** : on la corrige, on la remontre, on attend l'accord. On ne passe pas à la suivante avec les corrections « intégrées en route ».
- **Matière fournie par l'utilisateur** (brief ou Hn déjà prêts) : la présenter comme livrable de la phase correspondante et demander la validation avant de passer à la suivante.
- **Aucune phase sautée**, y compris pour un article court ou urgent. La rédaction n'utilise que la data posée et validée en phase 3 et la FAQ validée en phase 4 : une info absente de ces phases n'entre pas dans le texte.
- Sauvegarder chaque phase validée dans le fichier de travail, avec la date de validation.

## Structure V2 (skill `seo-structure-hn-v2`)

En phase 2 (structure Hn, étape 5), charger `seo-structure-hn-v2` avant de poser le plan : H2 = question utile pour décider, chaque section = réponse directe, preuve, détails utiles, limite ; article de méthode = pattern 3 (mini-formation, un cas qui avance, un résultat par section). Section sans matière : supprimée, pas remplie.

## Pipeline (8 étapes)

| Étape | Nom | Output |
|-------|-----|--------|
| 1 | **Surprise Gap** | 5 angles saturés + 5 infos sous-exploitées classées par gradient d'information |
| 2 | **Ancrage local** | Signaux E-E-A-T géographiques précis (autorité locale, OPCO, tissu éco) |
| 3 | **Données chiffrées** | 8-12 stats sourcées (chiffre + source + argument + contexte) |
| 4 | **Inversions expertes** | 5 croyances fausses + réalité + pourquoi l'erreur persiste + formulation |
| 5 | **Architecture narrative** | Plan section par section (rappel + contenu + surprise) |
| 6 | **Rédaction principale** | Prose 2000-2500 mots, pattern Tension → Résolution → Preuve |
| 7 | **FAQ micro-intentions** | 6-8 questions bas de funnel (non traitées dans le corps) |
| 8 | **Compilation finale** | Article complet + checklist qualité |

L'agent ne saute AUCUNE étape. L'ordre d'exécution suit les 5 phases validées : 1 (brief) → 5 (Hn) → 2, 3, 4 (data rangée dans les Hn) → FAQ Query (`seo-faq-query`) → 6, 7, 8 (rédaction). Arrêt et validation du consultant après chaque phase.

## Frameworks intégrés

| Framework | Étapes mobilisées | Fonction |
|-----------|-------------------|----------|
| Surprise Score (Titans/MIRAS) | 1, 4, 5, 6 | Élément High Surprise au début et à la fin de chaque section |
| Grounding Score (Triade SERP) | 5, 6, 8 | Passage ancré 150-200 mots + bloc authorship ~50 mots extractible Position 0 |
| Anti-AI Writing | 6, 8 | Élimination des patterns IA détectables |
| E-E-A-T local | 2 | Signaux géographiques précis, acteurs nommés |

## Règles de rédaction absolues

**Obligatoire** :
- Prose continue — aucun bullet point dans le corps de l'article
- Pattern Tension → Résolution → Preuve sur chaque idée
- Zéro phrase creuse
- Longueur : 2000-2500 mots minimum
- Passage ancré 150-200 mots dans les 300 premiers mots
- Bloc d'authorship ~50 mots extractible en Position 0
- Chaque chiffre cité a sa source explicite

**Anti-patterns IA à bannir** :
- "il est important de noter", "dans un monde en pleine évolution"
- "crucial", "groundbreaking", "comprehensive", "landscape", "pivotal"
- La règle de 3 systématique
- Bold excessif sur les premiers mots de chaque paragraphe
- Listes à puces dans le corps du texte
- Conclusion-résumé qui répète ce qui vient d'être dit
- Méta-introduction ("Dans cet article, nous allons voir...")
- Émojis (sauf si l'utilisateur demande explicitement)

## Détail des 8 étapes

### Étape 1 — Surprise Gap

Identifier ce que 80 % des articles existants disent (angles saturés) vs ce qui manque (infos sous-exploitées). Classer les 5 infos sous-exploitées par gradient d'information décroissant.

Output : tableau à 2 colonnes (saturé / sous-exploité) avec 5 entrées chacune, scoré.

Puis appliquer `.seokb/base/wiki/methodes/questions-par-perspective.md` : les infos sous-exploitées se cherchent aussi dans les désaccords et les trous entre perspectives sourcées. Si le brief source contient déjà un tableau « Perspectives », le reprendre au lieu de le refaire.

### Étape 2 — Ancrage local

Identifier les signaux E-E-A-T géographiques précis pour le secteur et la localisation. Citer des acteurs réels (OPCO, fédérations professionnelles, écosystèmes locaux), des chiffres locaux, des références régionales.

Output : 5-10 signaux d'ancrage local prêts à intégrer.

### Étape 3 — Données chiffrées

Collecter 8-12 statistiques sourcées via WebSearch ou KB. Chaque chiffre = source + argument + contexte. Ne JAMAIS inventer un chiffre. Marquer `[DONNÉE À SOURCER]` si une stat est utile mais non vérifiée.

Output : tableau structuré chiffre / source / argument / contexte.

### Étape 4 — Inversions expertes

Identifier 5 croyances fausses largement répandues sur le sujet, et formuler la réalité + pourquoi l'erreur persiste + formulation prête à intégrer dans l'article.

Output : tableau à 4 colonnes (croyance / réalité / cause persistance / formulation).

### Étape 5 — Architecture narrative

Construire le plan section par section. Pour chaque section : rappel de la précédente (Low Surprise contextuelle) + contenu nouveau (High Surprise informationnelle).

Pas de transition artificielle entre sections : deux sections peuvent s'enchaîner sans phrase de liaison (règle mère, ton-de-voix § 0).

Intégrer le passage ancré (150-200 mots) dans les 300 premiers mots, et le bloc authorship (~50 mots) extractible.

Output : plan structuré complet avec longueurs cibles par section.

### Étape 6 — Rédaction principale

Rédiger la prose complète selon le plan. Pattern Tension → Résolution → Preuve sur chaque idée. Vérifier en continu l'absence d'anti-patterns IA (cf. règles ci-dessus).

Output : prose 2000-2500 mots.

### Étape 7 — FAQ micro-intentions

Générer 6-8 questions bas de funnel non traitées dans le corps de l'article. Chaque question = 1 micro-intention distincte. Réponse courte, actionnable, citable isolément (AI Overview ready).

Output : section FAQ avec 6-8 questions/réponses.

### Étape 8 — Compilation finale

Assembler les 7 outputs précédents en un article complet. Vérifier fluidité, supprimer répétitions, contrôler une dernière fois les anti-patterns IA. Produire la checklist qualité.

Output : article complet + checklist qualité.

### Couverture des connaissances indispensables

Avant de soumettre les données sous les Hn à validation, le pilote lance l’agent `auditeur-omissions` en mode production. Il lui transmet le projet, la version du dossier, le lecteur, les sources accessibles et les restrictions. L’agent recherche les connaissances indépendamment du brief. Le pilote consigne le verdict dans le wiki du projet et traite les omissions démontrées avant la validation des données. Il présente à l’arbitrage les points indéterminés qui empêchent de valider la couverture.

En profil juridique, le pilote utilise `assign` et `review` à l’étape `omissions-donnees` avant la validation des données lorsque `portes` annonce cet avis. Après la dernière retouche du texte, il utilise l’étape `omissions` sur la version à livrer. Les deux appels s’exécutent selon `team-redaction/references/pilotage.md`.

Dès que le brouillon est complet, avant de le soumettre à validation et avant le premier jugement éditorial, le pilote confie sa version exacte à `auditeur-omissions`. L’auditeur compare le brouillon au référentiel du projet et vérifie les connaissances applicables dans les sources originales autorisées. Toute omission importante démontrée est remise au rédacteur avec le passage concerné, le passage source précis, la conséquence pour le lecteur et la correction minimale.

Le rédacteur corrige le brouillon. Si la correction introduit une donnée, change la structure ou modifie la FAQ, le pilote rouvre la phase concernée selon les validations existantes. Il relance ensuite l’auditeur sur la version corrigée et consigne le verdict et la version dans le suivi. Répéter la boucle tant qu’une omission importante démontrée reste ouverte. Un verdict indéterminé est présenté au valideur avec les preuves manquantes. Si la réécriture ou un autre contrôle change la couverture, l’auditeur contrôle à nouveau la version à soumettre. En pilote lecture seule, travailler sur une copie explicitement destinée au test.

### Contrôle final d’utilité éditoriale

Quand `seo-workflow-article` est utilisé seul, effectuer cette vérification à la fin de l’étape 8. Dans `team-redaction`, le pilote déclenche le même contrôle après le fact-check et ses éventuelles corrections.

Pour le premier avis sur un article et chaque nouvelle évaluation après correction, le pilote lance l’agent indépendant `juge-contenu` avec Sonnet (`sonnet`) dans Claude Code ou GPT-6.1 Sol (`gpt-6.1-sol`) dans Codex. Dans Codex, utiliser `fork_turns="none"` et joindre le dossier de contrôle au mandat. Si l’agent ou son modèle est indisponible, le signaler à l’utilisateur et laisser le jugement en attente, sans utiliser le modèle du pilote. Cette règle concerne uniquement le Juge contenu.

Suivre la section « Lancement du Juge contenu » de `.claude/skills/team-redaction/references/pilotage.md`. Transmettre le paquet `assign`, le brief, les sources, le texte et son rendu. Attendre le premier verdict avant la passe de réécriture.

Pour un article rédigé ou révisé en français, appliquer `reecriture-francais` directement à l’article et conserver les faits, les citations et leurs limites. Exécuter ensuite `node .claude/skills/redaction-anti-ia/slop.mjs <fichier-final>` sur la version à livrer. Consigner le passage de la réécriture applicable et le résultat du contrôle dans le suivi.

Si le texte, les preuves ou le rendu changent, le pilote relance `juge-contenu` sur la version corrigée. Le vérificateur confirme la fidélité aux sources. Le pilote consigne l’empreinte de la version jugée, les sept notes justifiées, la moyenne sur 10, le verdict et les limites ou corrections prioritaires. Présenter ces résultats avant la validation finale. Reprendre la phase concernée par tout problème de fond puis renouveler les contrôles sur la version corrigée. Clore l’article avant d’ouvrir le suivant.

## Critère de qualité

L'article est bon si toutes ces conditions sont réunies :
- Surprise Gap identifié et exploité (au moins 3 des 5 infos sous-exploitées intégrées)
- Ancrage local réel (acteurs nommés, pas génériques)
- 8-12 données sourcées intégrées dans le corps
- 3+ inversions expertes citées
- Passage ancré 150-200 mots présent dans les 300 premiers mots
- Bloc authorship ~50 mots extractible
- Zéro pattern IA détectable
- FAQ 6-8 questions intégrée
- 2000+ mots en prose continue (zéro bullet décoratif)

## Sauvegarde

Le livrable final est un fichier markdown unique sauvegardé avec le format :
`article-[slug-du-titre]-YYYY-MM-DD.md`

## Ce que ce skill ne fait PAS

- Pas de décodage sémantique RRF en amont (utiliser `team-redaction` pour ça)
- Pas de FAQ stratégique FM en parallèle (utiliser `team-redaction` phase 3)
- Pas de checklist fact-check en aval (utiliser `team-redaction` phase 5)
- Pas d'invention de chiffres — toujours sourcer ou marquer `[DONNÉE À SOURCER]`
