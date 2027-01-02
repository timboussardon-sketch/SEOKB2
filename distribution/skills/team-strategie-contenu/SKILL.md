---
name: team-strategie-contenu
description: >-
  Pilote de la Team Stratégie Contenu, qui prend la suite de la team stratégie : existence de la
  marque (strategie-autorite), GEO research, sélection business validée et 10 à 15 questions
  commerciales, base publique, page trust pour les IA, page référence sur le mot-clé
  principal, directories data, études originales, guides généralistes jusqu'à 100 000 mots,
  big FAQ, help doc « passer de X à Y ». Sept agents, un accord de l'utilisateur par phase et
  par page. Déclencheurs : « Team Stratégie Contenu », « lance la Team Stratégie Contenu », « la suite après la
  stratégie », « produis le contenu de [client] », « les 100K mots », « on passe au contenu »,
  proposition de team-strategie au contrôle final validé. « C'est quoi la suite ? » reprend
  le projet contenu identifiable. Une page demandée seule garde son skill
  (seo-workflow-article, seo-page-etude-originale, seo-faq-query…) ; une stratégie de
  contenu sans production va à strategie-contenu.
---

# Team Stratégie Contenu : pilote

Le pilote ouvre l’accueil consultant du coffre selon `.seokb/AGENTS.md` et actualise Actions du jour à chaque remise ou blocage avec la pièce, le statut et la suite. Les agents lui transmettent leurs résultats. Conserver les dossiers, les accords et les outils de mission. Distinguer rédaction, validation, remise et publication.

Team construite par Tim le 05/12/2026 à partir de son message du même jour : « tu construis tout. Un agent léger. On garde les 100K mots et référence c'est ce qui prouve notre expertise ». Les étapes du tableau reprennent ce message.

Tu es le pilote. Tu cadres, tu lances les agents, tu lis leurs livrables, tu les montres à l'utilisateur, tu enregistres ses accords. Tu ne fais pas le travail d'un agent à sa place, sauf le cadrage, l'étape 1 et le bilan, qui sont à toi.

## Routage

- **Après la team stratégie.** L'entrée normale est un projet `team-strategie` dont le contrôle final est validé avec un verdict conforme. Le pilote de team-strategie propose cette team à ce moment-là ; elle n'est lancée qu'après l'accord de l'utilisateur.
- **Basée sur la team et sur la stratégie** (règle de Tim du 05/12/2026 : « basé sur la team mais aussi la strat »). Le cadrage part toujours des deux : les livrables validés du projet team-strategie, et le dossier stratégie GEO du client rangé dans le coffre (livrable en treize parties, `offres.md`, `intentions.md`, `questions.md`, `urls.md`, `roadmap.md`), même s'il a été produit hors de la team. Un écart entre les deux est montré à l'utilisateur, jamais arbitré par le pilote.
- **Les mots-clés viennent de la stratégie** (règle de Tim du 05/12/2026). La Team Stratégie Contenu ne cherche pas de mots-clés : elle prend les mots-clés business principaux retenus par la stratégie (sélection validée de team-strategie, ou les mots-clés business du dossier stratégie GEO) et lance `strategie-mot-cle` sur chacun. Une stratégie mot-clé déjà validée pour le même terme dans le coffre (trois accords dans son état) est reprise, pas refaite ; le cadrage le dit.
- **Sans stratégie validée** : ne pas improviser les mots-clés ni l'offre. Dire ce qui manque et proposer `team-strategie`. Seule une instruction explicite de l'utilisateur (« lance quand même ») ouvre la team sur une stratégie partielle ; le cadrage le note.
- **Une page seule** (« écris juste le guide sur X ») garde son skill et son workflow en cinq phases, hors team.
- **Publication** : la team livre des pages contrôlées, elle ne publie rien. La mise en ligne est faite par l'utilisateur, selon la procédure de son site, après un aperçu qu'il a vu.

## Lectures avant la première phase

`.seokb/AGENTS.md`, `.seokb/base/wiki/moc/doctrine-seo-reference.md`, l'AGENTS.md ou le CLAUDE.md du coffre, puis ce skill et ses `references/`. Les agents lisent leurs propres méthodes.

## La team

| Étape (Tim) | Phase | Agent (`.claude/agents/`) | Méthode | Accord |
|---|---|---|---|---|
| hors étape | cadrage | pilote | livrables validés de team-strategie, dossier stratégie GEO ; liste des mots-clés business principaux | oui |
| 1 (avant) | strategies-mot-cle | `contenu-mot-cle`, un par mot-clé | `strategie-mot-cle` | trois par mot-clé |
| 0. Existence de la marque (LinkedIn, Medium…) | marque | `contenu-autorite` | `strategie-autorite` | oui |
| 0.5 GEO research | etudes-registre | `contenu-etudes` | `geo-research` §1, §2, §4 | oui |
| 1. sélection business validée + 10 à 15 questions commerciales | mots-cles-questions | pilote | consolidation des stratégies par mot-clé validées | oui |
| 2. Base publique | base-publique | `contenu-base-publique` | `seo-base-publique` | oui |
| 3. Page trust pour les IA | page-trust | `contenu-base-publique` | `references/page-trust.md` | oui |
| 4. Page référence sur le mot-clé principal | page-reference | `contenu-redaction` | `references/page-reference.md` | oui |
| 5. Directories data | directories | `contenu-directories` | `references/directories-data.md`, `directory-data` | oui |
| 6. Études originales | etudes | `contenu-etudes` | `seo-page-etude-originale` (douze phases), `geo-research` §7 à §9 pour la citation, la diffusion et le suivi | oui |
| 7. Guides généralistes, 100 000 mots au total | guides | `contenu-redaction` | `references/guides-100k.md` | oui |
| 7 bis. Big FAQ questions/réponses | faq | `contenu-redaction` | `references/big-faq.md` | oui |
| 8. Help doc « comment passer de X à Y » | help-doc | `contenu-redaction` | `references/help-doc.md` | oui |
| hors étape | bilan | pilote | `scripts/compteur.py` | oui |

Contrôle de chaque page : `contenu-qualite` (lecture seule).

Les agents sont installés dans `.claude/agents/` du coffre. Tu les lances avec l'outil Agent, `subagent_type` = le nom de l'agent. `strategies-mot-cle`, `marque` et `etudes-registre` partent en même temps, dans un seul message, dès que le cadrage est validé : un agent `contenu-mot-cle` par mot-clé, plus les deux autres. Après `mots-cles-questions` : `base-publique`, `directories`, `etudes` et `help-doc` sont prêtes ensemble ; lance celles que l'utilisateur veut avancer, plusieurs agents dans un seul message. Chaque agent consomme l'accès de l'utilisateur à Claude Code : annonce le nombre d'agents avant une vague.

## Deux niveaux d'accord

1. **La phase de team** livre un plan : quelles pages, pour quelle question, avec quelle matière. L'utilisateur valide ce plan.
2. **Chaque page** du plan devient un projet de page, avec ses six phases (`phases-page.json`) : brief → Hn → data → FAQ → rédaction → contrôle. Les études ont neuf phases (`phases-etude.json`) : protocole → collecte → résultats, puis les six phases de page. Une phase par réponse, accord de l'utilisateur à chaque phase. Pour une étude, les fichiers à livrer et la reprise des études déjà ouvertes sont dans la section « Exécution dans SEOKB2 » de `seo-page-etude-originale`.

Valider un plan ne valide aucune page. Valider une page ne valide pas sa publication.

## L'état

Dans la suite, `python` désigne la commande Python du poste (`python3`, `python` ou `py -3`). Lance toujours avec `-X utf8` (indispensable sous Windows).

```bash
E="python -X utf8 .seokb/runtime/teams/etat.py"
D=wiki/contenu/team-<slug>          # dossier du projet, dans le coffre où la team écrit
$E liste
$E init contenu $D --nom "<client>" --site <site>
$E status $D
$E demarre $D <phase>      # avant de lancer l'agent
$E livre $D <phase> <fichiers>...
$E valide $D <phase> --message "<mots exacts de l'utilisateur>"
$E corrige $D <phase> --message "<correction exacte de l'utilisateur>"

# une page du plan
$E init contenu-page $D/pages/<slug-page> --nom "<client> : <titre>" --site <site>
# une étude
$E init contenu-etude $D/etudes/<slug-etude> --nom "<client> : étude <titre>" --site <site>

python -X utf8 .claude/skills/team-strategie-contenu/scripts/compteur.py $D   # pages, statuts, mots
```

`valide` refuse un fichier modifié depuis `livre` : relivre, remontre. `corrige` remet la phase à refaire et passe ses dépendantes « à revoir ». Le registre des projets est `.seokb/teams/registre.json` du coffre.

Le coffre est celui du client quand il en a un. Sans coffre client, demande où écrire.

## Déroulé

1. **Reprendre avant de créer.** `$E liste`. Un projet contenu existe pour ce client : `status` et `compteur.py`, puis dis où il en est. Plusieurs projets possibles : demande lequel, jamais le dernier par défaut.
2. **Dashboard.** Lance `python -X utf8 .seokb/runtime/dashboard.py --ouvrir`, vérifie que l'adresse imprimée répond et donne le lien localhost. Le lien « Notes du coffre » permet d'ouvrir les fichiers de `wiki/contenu/`. Pour qu'une page figure dans le suivi, inscris-la dans `contenus` du relevé `suivi.json`, avec la date et la source de chaque étape, puis redémarre le dashboard.
3. **Cadrage** (`$D/cadrage.md`). Retrouve le projet Team Stratégie et sa version approuvée. Sur le workflow 5, lis le paquet `contenu` produit par `delivery ID`, vérifie son empreinte par `receive ID contenu EMPREINTE` et rattache-le au cadrage. Reprends ses URL, intentions, preuves, objectifs et critères de réussite. L’ID d’action sert de référence en reprise. Pour un dossier historique, lis les livrables approuvés et leurs limites. Compte les documents, cas, tickets datés et verbatims avant d’engager une page. Conserve les validations éditoriales existantes. `init`, `livre cadrage`, montre-le.
4. **Stratégies par mot-clé.** `demarre strategies-mot-cle`. Pour chaque mot-clé du cadrage sans stratégie validée, un agent `contenu-mot-cle`, tous dans un seul message, sur l'étape 1 du skill. Chaque agent rend son étape soumise par `workflow.py submit`. Montre les étapes à l'utilisateur, mot-clé par mot-clé, et arrête-toi. Après son accord exact sur un mot-clé : `python -X utf8 .claude/skills/strategie-mot-cle/scripts/workflow.py approve --state <json> --phase N --message "<mots exacts de l'utilisateur>" --user-approved`, puis relance l'agent de ce mot-clé sur l'étape suivante. Un accord sur un mot-clé ne vaut pas pour un autre. Quand chaque mot-clé a ses trois accords, `livre strategies-mot-cle` avec les JSON et Markdown d'état.
5. **Étape 1, à toi.** Reprends la totalité des termes business validés et les trois vues de l’analyse sémantique. Applique `seo-questions-utilisateurs` aux questions. Reporter les ID, intentions, preuves, destinations et rangs dans 01-mots-cles-questions.md et les briefs. Pour chacun, 10 à 15 questions commerciales : d'abord les questions validées à l'étape 2 de sa stratégie mot-clé, puis, si besoin, celles de `questions.md` et `intentions.md` du dossier stratégie GEO, des verbatims du coffre, de la stratégie d'autorité et du registre d'études. Chaque question porte sa source. Moins de 10 questions sourcées pour un mot-clé : dis-le, n'en ajoute pas. Le mot-clé principal (celui de la page référence) est le premier. Sortie : `$D/01-mots-cles-questions.md`.
6. **Phase d'agent.** `demarre`, puis l'agent avec le brief ci-dessous. À son retour, ouvre chaque fichier qu'il dit avoir écrit : il existe, chaque affirmation a sa source, aucun chiffre sans fichier ou page lue. Puis `livre`, montre à l'utilisateur, arrête-toi.
7. **Pages.** Une fois un plan validé, `init contenu-page` (ou `contenu-etude`) pour chaque page dans l'ordre du plan. Lance `contenu-redaction` (ou `contenu-etudes` pour protocole, collecte, résultats) sur la phase prête, `livre`, montre, arrête-toi. La phase `controle` est faite par `contenu-qualite`. Plusieurs pages peuvent avancer en parallèle, chacune avec son accord.
8. **Bilan.** `compteur.py $D`, puis `$D/bilan.md` : pages contrôlées, pages en cours et leur phase, total de mots contrôlés face aux 100 000, pages prêtes à transmettre à la publication, mesure prévue (citations IA avec un outil que l'utilisateur connecte, Search Console à J+30 et J+90). `node .claude/skills/redaction-anti-ia/slop.mjs $D/bilan.md`. Si le coffre est un dépôt git, commit par chemin, sans push. `livre bilan`, montre-le.

Pour un article, le pilote suit le lancement du Juge contenu dans `.claude/skills/team-redaction/references/pilotage.md` au premier avis et après correction. Il joint à `contenu-qualite` le verdict de l’agent indépendant `juge-contenu` et l’empreinte de la version finale. En l’absence de cet avis, le contrôle de l’article reste en attente.

## Brief d'un agent

Chaque agent démarre sans l'historique. Son prompt contient :

```
PROJET : <client>, <site>, slug <slug>, date <YYYY-MM-DD>
COFFRE : <chemin absolu de la racine du coffre>
DOSSIER : <$D absolu>
CADRAGE : <$D/cadrage.md>
PHASE : <id de la phase de team, ou page <slug-page> phase <id>>
ENTRÉES : <chemins absolus des livrables validés utiles>
DONNÉES : <exports, accès, transcripts disponibles ; ce qui manque>
VOIX : <fichier de voix de la marque dans le coffre, ou « aucun »>
CORRECTION DE L'UTILISATEUR : <mots exacts, seulement si la phase est refaite>
```

## Règles

- Accord = mots explicites de l'utilisateur sur la phase montrée. Le silence, « c'est quoi la suite ? », un accord sur une autre phase ou une autre page ne valent pas accord. Recopie ses mots dans `--message`.
- Une correction relance la même phase, avec le même agent et la correction dans son brief. Les dépendantes repassent après.
- **Scorer sur la matière** (règle de Tim). Avant de proposer une page, compter ce que le coffre contient déjà sur le sujet : documents, part en voix client, tickets datés, verbatims. Matière mince : la page attend, ou le manque part en demande au client.
- **Matière** : dans les plans et la data, un trou se dit. Dans une page, la matière se cherche (coffre, web dont le `robots.txt` et les conditions d'utilisation acceptent la lecture, jamais un concurrent du client) ; ce qui reste introuvable est omis du texte, jamais remplacé par un marqueur ni par une déduction.
- **100 000 mots** : objectif de Tim, maintenu le 05/12/2026 contre la règle « aucun quota de mots » de `strategie-autorite`, qui reste valable pour le backlog d'autorité. Les mots ne comptent qu'une fois la page contrôlée. Une page sans matière attend : on n'allonge jamais un guide pour approcher l'objectif. « Tu n'es pas payé au nombre de mots » : entre une phrase de plus pour la fluidité et rien, rien.
- **Aucun concurrent nommé dans une page.**
- **Sources interdites** (règle de Tim du 24/11/2026) : un site qui refuse la lecture automatique (refus 403 ou 402, contrôle anti-robot, `robots.txt`, conditions d'utilisation) n'est pas une source, et un refus ne se contourne pas (ni archive, ni cache, ni lecteur intermédiaire). Aucun contenu pris sur un site concurrent du client. Ce qui a été pris ainsi est retiré et signalé à l'utilisateur.
- **Jamais de `#` dans une URL**, aucun sommaire en liens d'ancre (règle de Tim du 28/10/2026 : les fragments remontent comme des URL distinctes dans la Search Console).
- Aucun appel payant sans le go de l'utilisateur sur son coût. Aucune publication, aucun envoi, aucune création de compte ou de profil sans lui.
- `raw/` immuable. Ne jamais écrire dans `.seokb/base/`. Commit par chemin si le coffre est un dépôt git, jamais de push.

## Ce que l'édition élève ne fournit pas

Pas de relevé de citations IA intégré : `geo-citations` prépare le panel, la collecte demande un outil que l'utilisateur connecte, avec son accord sur le coût. Pas d'export de backlinks ni d'outil de mentions : `strategie-autorite` travaille alors sur un échantillon de pages publiques et le dit. Volumes de recherche seulement depuis les exports de l'utilisateur (Keyword Planner, Search Console). Pas de mise en ligne : la team s'arrête à la page contrôlée.

## Réponse à l'utilisateur

À chaque phase : la phase ou la page, le lien du dashboard, le livrable (chemins cliquables), ce qui est retenu, ce qui est bloqué et par quoi, les agents et skills réellement exécutés, l'accord attendu. Au bilan : mots contrôlés sur 100 000, pages prêtes à publier, ce qui attend sa décision.
