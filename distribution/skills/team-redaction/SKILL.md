---
name: team-redaction
description: "Team Rédaction : brief, structure Hn, données dans les Hn, FAQ, rédaction et contrôle final. « team rédaction », « équipe rédaction », « rédige un article »."
---

# Team Rédaction — Rédaction SEO complète en 5 phases

Le pilote ouvre l’accueil consultant du coffre selon `.seokb/AGENTS.md` et actualise Actions du jour à chaque remise ou blocage avec la pièce, le statut et la suite. Les agents lui transmettent leurs résultats. Conserver les dossiers, les accords et les outils de mission. Distinguer rédaction, validation, remise et publication.

## Règle fondamentale du pilote avant toute délégation

Pour **chaque création, réécriture, optimisation ou mise à jour**, même en reprise ou sur un brief fourni, ouvrir `references/pilotage.md` de ce skill. Exécuter `scripts/editorial.py start` (ou `resume`) avec le coffre actif et la mission, avant le brief et avant toute délégation. Le pilote lit `config/editorial.yaml`. Si le profil, les règles ou une preuve sont absents, invalides ou périmés, signaler le motif et bloquer la validation automatique. Aucun profil par défaut. À chaque délégation, exécuter `assign` et joindre la sortie complète au mandat de l’agent. Le lecteur de compréhension suit la transmission isolée décrite ci-dessous. Associer les spécialistes du brief, des Hn, des données et de la FAQ au rôle `recherche`, les auteurs au rôle `redacteur`.

Le profil `standard` garde toutes les étapes habituelles. Pour `ymyl_juridique`, charger les spécifications vérifiées et le catalogue Recours à chaque mission. Le rédacteur applique la 01 et consigne `rewrite` avec le rendu et la trace de la passe. La précision juridique prime sur la fluidité. Garder les termes exacts et expliquer leur effet lorsque le contexte ne suffit pas. Un vérificateur indépendant applique la 02 avant l’accord sur les données et après la toute dernière modification du texte, y compris après le juge et les passes de français. Enregistrer chaque avis avec `review`. Toute anomalie réelle ou incertitude déterminante rouvre la phase concernée. Exiger un nouveau contrôle sur les versions corrigées. Si le texte suffit, conserver le texte et rendre uniquement `CONFORME` pour l’avis juridique.

Pour les deux profils, exiger le succès de `validate --stage data` avant validation des données et de `validate --stage final` sur le livrable exact avant clôture. Conserver le journal de mission et les autres contrôles du parcours. Aucun autre verdict, accord ou score ne remplace ces commandes.

Pour le profil juridique, suivre aussi `references/couverture.md` avant le brief, avant l’accord sur les données et sur le texte final. Les scripts portables sont dans `scripts/couverture/`. Désigner un vérificateur indépendant pour chaque contrôle juridique et joindre les preuves datées. Contrôler aussi la compréhension du rendu avec un lecteur indépendant.

## Aucun sous-entendu, des phrases construites et complètes

Le rédacteur explique toujours avec des phrases construites et complètes, et ne laisse rien à deviner au lecteur. Lire `references/phrases-completes.md` avant d’écrire. Le script `assign` joint cette règle au mandat de chaque agent, sauf à celui du lecteur de compréhension. La passe destructive ne retire ni une explication, ni un détail sourcé, ni le lien entre deux faits. Le vérificateur et le Juge contenu rendent au rédacteur tout passage que le lecteur devrait deviner.

## Workflow obligatoire pour toute rédaction et correction (règle du 2026-11-06)

Toujours appliquer **brief → structure Hn → data dans les Hn → FAQ → rédaction**, avec validation explicite de chaque phase avant la suivante. Cela s'applique aussi à une réécriture, à une correction de wording et à une passe anti-IA sur un article ou une page de contenu. La longueur, l'urgence et le caractère mineur de la correction ne permettent pas de sortir du workflow.

Avant toute intervention sur le texte, lire `.claude/skills/seo-workflow-article/SKILL.md` et vérifier les cinq livrables, leurs versions et leurs validations. En reprise, conserver les validations dont le livrable et le périmètre sont inchangés ; rouvrir la phase touchée et faire valider la correction. Un changement de H1/H2/H3 rouvre la structure, une nouvelle donnée rouvre la data, une nouvelle réponse rouvre la FAQ. Une phase absente ou non validée doit être traitée avant les phases qui en dépendent.

`redaction-naturelle` et `redaction-anti-ia` interviennent dans la phase rédaction. Leurs scripts et leurs passes de correction ne remplacent jamais le workflow. Tracer dans le suivi les fichiers, accords explicites, changements et phase courante. Une correction ou un rappel du processus ne vaut pas validation d'un livrable.

## Quand utiliser ce skill

Pipeline complet de rédaction d'article SEO en 5 phases automatisées. L'utilisateur fournit un brief structuré par Hn (avec mots-clés, idées, data par section), et le skill enchaîne : décodage sémantique RRF de la requête → génération FAQ stratégique FM → workflow rédaction 8 étapes (Surprise Gap, Ancrage, Données, Inversions, Architecture, Rédaction, FAQ, Compilation) → checklist de fact-check pour vérification manuelle.

TOUJOURS utiliser ce skill quand l'utilisateur mentionne : "team rédaction", "équipe rédaction", "rédige un article", "lance le pipeline de rédaction", "article engine", "article complet", "j'ai un brief prêt", "voilà mes Hn", "lance la rédaction à partir de mon brief", "rédaction SEO complète", "pipeline article", "workflow rédaction complet", "article de A à Z", ou quand il fournit une structure Hn avec des idées/data et veut un article complet. Utiliser aussi quand l'utilisateur dit "améliore cet article avec le workflow" ou "passe cet article dans le pipeline".

## Du brief au plan

Avant les titres, appliquer « Avant le plan » dans `seo-brief-contenu` au dossier Obsidian du projet actif. Le pilote vérifie le relevé des faits ou de la méthode et le transmet avec le brief validé à la personne qui prépare le plan. En reprise, réutiliser le relevé après vérification des sources. S’il manque ou si une contradiction change la réponse, reprendre la recherche avant les titres. Conserver les accords sur les étapes inchangées.

## Process en 5 phases validées (règle du 2026-10-21) — prime sur tout le reste

Consigne de Tim : « TOUJOURS RESPECTER, TOUJOURS : brief, structure Hn, ensuite ajoute data dans le Hn, puis rédaction. Chaque phase doit être validée par le consultant. »

*Mise à jour du 2026-10-28 : la FAQ Query est une phase à part entière, entre la data et la rédaction.*

| Phase | Livrable montré au consultant | Étapes du skill mobilisées |
|---|---|---|
| 1. Brief | Brief (skill `seo-brief-contenu`) : requête, intention, angle, cible, Surprise Gap | Phase 1 (brief) + phase 2 (décodage RRF) qui l'alimente |
| 2. Structure Hn | H1/H2/H3 seuls, sans prose (skill `seo-structure-hn-v2`) | Étape 5 de `seo-workflow-article`, réduite aux Hn |
| 3. Data dans les Hn | La même structure Hn, avec sous chaque H2/H3 les chiffres, sources, verbatims, cas et inversions qui le nourrissent ; trou = `[MATIÈRE MANQUANTE]` | Étapes 2, 3, 4 de `seo-workflow-article` rangées sous chaque Hn |
| 4. FAQ Query | FAQ de la page (skill `seo-faq-query`) : 5 à 7 questions, une par vecteur sémantique, réponses citables isolément, chaque réponse reliée à la data validée en phase 3 ; trou = `[MATIÈRE MANQUANTE]` | Phase 3 du pipeline (FAQ stratégique FM) = skill `seo-faq-query` |
| 5. Rédaction | Article rédigé à partir des données et de la FAQ validées | Étapes 6, 7, 8, fact-check et contrôle final avec `juge-contenu` |

Règles :
- **Une phase par tour.** Livrer la phase, puis s'arrêter et demander la validation. Jamais deux phases dans la même réponse, même si la suite paraît évidente.
- **Validation = accord explicite du consultant** sur cette phase. Le silence, un « ok continue » donné sur une autre phase, ou un brief fourni par l'utilisateur sans mot de validation ne valent pas validation.
- **Une correction relance la même phase** : on la corrige, on la remontre, on attend l'accord. On ne passe pas à la suivante avec les corrections « intégrées en route ».
- **Matière fournie par l'utilisateur** (brief ou Hn déjà prêts) : la présenter comme livrable de la phase correspondante et demander la validation avant de passer à la suivante.
- **Aucune phase sautée**, y compris pour un article court ou urgent. La rédaction n'utilise que la data posée et validée en phase 3 et la FAQ validée en phase 4 : une info absente de ces phases n'entre pas dans le texte.
- Sauvegarder chaque phase validée dans le fichier de travail, avec la date de validation.

Appliquer la section « Couverture des connaissances indispensables » de `.claude/skills/seo-workflow-article/SKILL.md` avant la validation des données sous les Hn, puis dès le brouillon complet. Après une omission démontrée, le rédacteur corrige et le pilote relance l’auditeur sur la version corrigée avant de la soumettre à validation.

## Vue d'ensemble

L'ordre des livrables est brief → structure Hn → data → FAQ → rédaction. Le décodage sémantique alimente le brief et les données ; la FAQ Query est validée avant rédaction ; le contrôle des faits fait partie de la phase rédaction. Les numéros des sections techniques ci-dessous sont des repères d'outils, pas un second cycle de validation.

## Comment l'utilisateur fournit son brief

L'utilisateur arrive avec un document structuré qui ressemble à ça :

```
H1: [Titre avec mot-clé principal]

H2: [Sous-titre avec mot-clé]
- Idée 1
- Data point X
- Angle à explorer

H2: [Sous-titre avec mot-clé]
- Point clé
- Statistique Y
- Mon avis sur Z

H2: [Sous-titre avec mot-clé]
...
```

Les mots-clés sont déjà dans les Hn. Les idées/data sont en vrac sous chaque Hn. C'est le matériau brut que le pipeline va transformer.

L'agent doit collecter ces variables si elles ne sont pas explicites dans le brief :

```
REQUÊTE CIBLE     : [extraite du H1 ou demandée]
PAYS/LANGUE       : [FR/FR par défaut]
PERSPECTIVE       : [B2B ou B2C + rôle + contexte]
OBJECTIF          : [Lead Gen / Conversion / Expertise FM]
SECTEUR           : [secteur d'activité]
AUDIENCE          : [qui va lire]
LOCALISATION      : [zone géographique si pertinent, sinon "N/A"]
```

Si ces infos manquent, les demander à l'utilisateur AVANT de lancer le pipeline. Ne pas deviner.

---

## Phase 2 — Décodage sémantique RRF

Objectif : avant de rédiger quoi que ce soit, comprendre en profondeur ce que Google et les moteurs IA attendent pour cette requête. Sans ce décodage, on écrit à l'aveugle.

Lire et exécuter le prompt complet dans `references/query-requete.md`.

Le prompt se déploie en 3 phases :
1. **Décodage lexical** — entités, relations, intentions (primaire + latentes), signaux RRF
2. **Reverse engineering des vecteurs sémantiques** — top concepts pondérés, cluster sémantique avec micro-intentions, priorisation P1/P2/P3
3. **Vecteurs multimodaux & Effort** — formats non textuels requis pour FM, piliers E-E-A-T, spécifications de page FM

Variables à injecter dans le prompt :
- `{{requete}}` → la requête cible extraite du H1
- `{{FR/FR}}` → pays/langue
- `{{persona/contexte}}` → perspective utilisateur
- `{{transactionnel/lead gen/informationnel}}` → contrainte business

Livrable : un document structuré avec le décodage complet. Ce document sert d'input pour les phases suivantes — le Surprise Gap et l'architecture narrative s'appuient dessus.

---

## Phase 3 — FAQ stratégique FM

Objectif : générer 5 à 7 questions FAQ qui renforcent le score RRF et éliminent la nécessité de requête secondaire.

Lire et exécuter le prompt complet dans `references/faq-query.md`.

Ce prompt est strict :
- Chaque question active un vecteur sémantique unique
- Zéro chevauchement entre questions
- Exclure toute question pédagogique ou générique
- Chaque réponse est courte, actionnable, citable isolément (AI Overview ready)
- Verrouillage B2B/B2C selon la perspective définie en phase 1

Variables à injecter :
- `{{requete}}` → la requête cible
- `{{B2B ou B2C + rôle + contexte}}` → perspective utilisateur (OBLIGATOIRE)
- `{{Lead Gen / Conversion / Expertise FM}}` → objectif stratégique

Livrable : 5-7 questions avec réponses et vecteur sémantique couvert pour chacune. Ces questions seront intégrées à l'étape 7 du workflow rédaction.

---

## Phase 4 — Workflow rédaction 8 étapes

C'est le coeur du pipeline. Lire et exécuter le skill `seo-workflow-article` dans son intégralité.

Les opérations ci-dessous sont réparties dans les cinq phases validées définies au début du skill :

1. **Surprise Gap** — identifier ce que 80% des articles disent vs ce qui manque. Utiliser le décodage RRF de la phase 2 pour alimenter le diagnostic.
2. **Ancrage local/sectoriel** — signaux E-E-A-T géographiques et sectoriels précis
3. **Données chiffrées** — 8-12 statistiques sourcées, argumentatives pas décoratives. Utiliser WebSearch pour chercher des données récentes. Chaque chiffre = source + argument + contexte.
4. **Inversions expertes** — 5 croyances fausses corrigées avec preuves
5. **Architecture narrative** — plan Low→High Surprise section par section. Intégrer le passage ancré (150-200 mots) et le bloc authorship (~50 mots).
6. **Rédaction principale** — prose 2000-2500 mots, pattern Tension→Résolution→Preuve. Anti-patterns IA vérifiés.
7. **FAQ intégrée** — reprendre les questions de la phase 3 et les intégrer en fin d'article. Conserver les réponses validées ; toute modification rouvre la phase FAQ.
8. **Compilation finale** — tout assembler, vérifier fluidité, supprimer répétitions, contrôler anti-patterns IA.

L'input du brief utilisateur (ses idées, points, data par Hn) doit être intégré dans chaque étape pertinente. Ce n'est pas du contenu à ignorer — c'est la matière première de l'article.

### Style de rédaction

Avant de rédiger, lire le fichier `references/style-timothee.md` pour le ton et le style.

Points non négociables pour le profil standard. En profil juridique, respecter la neutralité, le niveau de langue et les consignes de la spécification 01.
- Ton conversationnel direct, phrases courtes
- Vouvoiement pour le groupe, tutoiement pour les apartés personnels
- Opinions tranchées, jamais neutre
- Apartés entre parenthèses avec ton décontracté
- Zéro superlatif, zéro formule creuse, zéro pattern IA
- Formulations signatures : "Le vrai sujet c'est...", "J'en parle depuis un moment", "C'est tant mieux", "c'est OK"

---

## Phase 5 — Checklist fact-check

Objectif : permettre à l'utilisateur de vérifier chaque affirmation chiffrée sur Grok ou un autre outil.

Générer un tableau/liste structurée avec pour chaque chiffre cité dans l'article :

```
CHIFFRE : [la stat exacte telle qu'écrite dans l'article]
SOURCE CITÉE : [nom de la source]
URL SOURCE : [si disponible, sinon "à chercher"]
CE QU'IL FAUT VÉRIFIER : [question précise à poser à Grok]
CONFIANCE : [haute / moyenne / basse — selon la qualité de la source]
```

Classer par niveau de confiance (basse en premier — ce sont les priorités de vérification).

Ajouter en fin de checklist :
- Nombre total de chiffres à vérifier
- Nombre de sources uniques
- Nombre de chiffres "confiance basse" (prioritaires)

Après le contrôle des faits et des omissions, le pilote applique la section « Contrôle final d’utilité éditoriale » de `.claude/skills/seo-workflow-article/SKILL.md` et la procédure de lancement de `references/pilotage.md`.

Pour le premier avis sur un article et chaque nouvelle évaluation après correction, le pilote lance l’agent indépendant `juge-contenu` avec Sonnet (`sonnet`) dans Claude Code ou GPT-6.1 Sol (`gpt-6.1-sol`) dans Codex. Dans Codex, utiliser `fork_turns="none"` et joindre le dossier de contrôle au mandat. Si l’agent ou son modèle est indisponible, le signaler à l’utilisateur et laisser le jugement en attente, sans utiliser le modèle du pilote. Cette règle concerne uniquement le Juge contenu.

Après ce premier avis, le rédacteur applique `reecriture-francais` en français et exécute `slop.mjs`. Toute modification du texte, des preuves ou du rendu impose un nouvel avis sur la version finale. Présenter les notes et le verdict avant de demander la validation. Clore l’article avant de lancer le suivant.

---

## Orchestration du pipeline

L'agent ne saute AUCUNE phase. L'ordre est strict : 2 → 3 → 4 → 5.

Entre chaque phase du process en 5 phases validées (brief → structure Hn → data dans les Hn → FAQ → rédaction), l'agent produit le livrable de la phase, s'arrête et attend la validation explicite du consultant. Il ne passe jamais à la phase suivante sans cet accord (règle du 2026-10-21, remplace l'ancien enchaînement sans validation).

Le livrable final est un fichier markdown unique contenant l'article complet, sauvegardé dans le dossier outputs avec le format :
`article-[slug-du-titre]-YYYY-MM-DD.md`

La checklist fact-check est sauvegardée séparément :
`factcheck-[slug-du-titre]-YYYY-MM-DD.md`

---

## Ce que l'agent NE FAIT PAS

- Ne pas inventer de données chiffrées — tout doit être sourcé ou marqué `[DONNÉE À SOURCER]`
- Ne pas sauter le Surprise Gap — c'est ce qui empêche d'écrire un article de plus
- Ne pas ignorer le brief utilisateur — ses idées/data par Hn SONT le matériau de l'article
- Ne pas copier la structure des concurrents
- En profil standard, rédiger le corps de l’article en prose. En profil juridique, la spécification 01 autorise une liste dans une rubrique lorsque cela facilite la compréhension.
- Ne pas ajouter d'intro méta ("Dans cet article, nous allons voir...")
- Ne pas ajouter de conclusion-résumé qui répète ce qui vient d'être dit

## Transmission

En parcours coordonné, reprendre les briefs validés de la Team Stratégie Contenu avec les identifiants des questions et les preuves. L’analyse seule ne lance ni rédaction ni publication.

## Auditeur indépendant du profil juridique

Avant de valider les données d’une mission juridique qui exige ce contrôle, confier le dossier à l’auditeur avec `assign --role auditeur-omissions --stage omissions-donnees`. Enregistrer son verdict et sa trace avec `review --stage omissions-donnees`. Le vérificateur et l’auditeur examinent indépendamment le même dossier de données et les mêmes sources. Le champ `portes` de `start` ou `resume` indique si cet avis est requis. Voir `references/pilotage.md` pour la reprise des missions existantes.

Avant la validation finale, missionner un auditeur distinct du vérificateur et du rédacteur avec `assign --role auditeur-omissions --stage omissions`. Lui transmettre le paquet complet, le texte, les originaux et le rendu soumis au vérificateur. Enregistrer son verdict et sa trace par `review --stage omissions`. Toute correction rouvre les contrôles sur la nouvelle version. Un écart ou une incertitude reste soumis à l’arbitrage humain et bloque la clôture automatique.

## Lecteur indépendant du profil juridique

Après la dernière retouche et la passe de français, utiliser `assign --role lecteur-comprehension --stage comprehension` avec le rendu final examiné par le vérificateur et l’auditeur. Ouvrir une session indépendante. Transmettre d’abord la consigne d’introduction et le titre avec l’introduction seuls. Consigner la réponse avant de transmettre la consigne de lecture intégrale et la page visible, FAQ comprise. Le lecteur reçoit ces seuls éléments.

Le lecteur restitue les conditions avec les faits, les pièces et les effets qu’il a compris. Une difficulté déterminante du titre ou de l’introduction reste à corriger. Pour chaque lecture, enregistrer les quatre réponses étayées et leurs citations selon la structure JSON de references/pilotage.md. Enregistrer l’avis par `review --stage comprehension`. La validation finale exige les trois avis conformes sur le même rendu et la trace de la réécriture 01. Après une correction, soumettre le nouveau rendu aux trois contrôles. Voir `references/pilotage.md`.

## Transmission de la Team Stratégie

Un paquet `redaction` de Team Stratégie est une entrée du périmètre éditorial. Rattacher l’ID d’action, l’URL, les intentions, les preuves et la réussite attendue. Conserver les phases et validations du pilote éditorial.
