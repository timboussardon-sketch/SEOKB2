# Le livrable : le rapport Word

Le fichier Word est le livrable client de référence (spécification de Tim du 2 décembre 2026, section 8). Il porte le domaine, le marché, le mode, la période et sa date. Il contient le diagnostic et les preuves nécessaires pour lire et discuter les actions, même quand une collecte manque. Les annexes sont dans le même fichier. Son destinataire s'en sert sans accès au dossier de travail.

Exemple complet sur un site inventé : `.claude/skills/audit-complet-v2/exemple/` (`rapport.json` et le fichier qu'il produit).

## 1. Le fichier

- Nom : `audit-seo-geo-<domaine>-<date>.docx`, puis `-v2`, `-v3` pour les versions suivantes.
- Le rédacteur écrit `<dossier>/rapport.json`. Le pilote génère : `rapport_word.py generer <dossier>/rapport.json`. Le script écrit aussi `<fichier>.manifeste.json` (empreinte SHA-256, version, parties, nombre de tableaux) et `rapport-texte.md` (le texte du rapport, pour les contrôles).
- Mise en forme : `gabarit-rapport.docx`. A4, Arial, titres outremer, tableaux bordés à en-tête teinté, pied de page numéroté. Elle ne se règle pas dans `rapport.json`.
- Page de titre et sommaire sont générés : site, marché, mode, période, version, date, puis la liste des parties avec leurs liens.
- `--remplace` régénère le fichier de travail. Une version remise (`rapport_word.py remettre`) ne s'écrase jamais : augmenter `version`.

## 2. Format de `rapport.json`

```json
{
  "site": "exemple.fr",
  "mode": "entrant",
  "marche": "France",
  "periode": "relevés du 2 décembre 2026",
  "date": "2026-12-02",
  "version": 1,
  "parties": [
    {"id": "synthese", "titre": "Synthèse", "blocs": [
      {"type": "p", "attaque": "Constat principal.", "texte": "…"},
      {"type": "titre", "niveau": 2, "texte": "Ce que le site vend et à qui"},
      {"type": "tableau", "colonnes": ["…", "…"], "lignes": [["…", "…"]], "largeurs": [30, 70], "source": "Source : …"},
      {"type": "liste", "ordonnee": true, "items": ["…"]},
      {"type": "source", "texte": "…"}
    ]}
  ]
}
```

Parties obligatoires, dans cet ordre : `synthese`, `offre-acquisition`, `diagnostic-seo`, `diagnostic-geo`, `plan-action`, `annexes`. En `engage`, `suivi` se place avant `annexes`. `"demonstration": true` marque un document d'exemple sur la page de titre.

## 3. Les tableaux

Tim, 23/09/2026 : les tableaux sont fournis en données (colonnes et lignes), jamais écrits en Markdown par le modèle.

- Cinq colonnes au plus dans le corps, sept en annexe. Le script refuse au-delà.
- `largeurs` en pourcentages, total 100. La colonne qui porte le texte le plus long reçoit le plus de place. Le générateur élargit de lui-même une colonne trop étroite pour son mot le plus long.
- Les espaces insécables du français (avant « ? », « : », « % », dans les guillemets) sont posés par le générateur : ne pas les écrire dans `rapport.json`.
- Une cellule porte un fait. Elle n'explique pas le contrôle et ne répète pas l'en-tête.
- Une cellule sans matière reste vide. Ni tiret, ni « n/a », ni `[MATIÈRE MANQUANTE]` dans le fichier remis.
- Les en-têtes sont dans les mots du client : « Ce qu'un acheteur cherche et ne trouve pas », pas « Écart ».
- `source` sous le tableau : outil, date, périmètre. Un volume Keyword Planner s'y dit « estimé ».
- Un taux s'écrit `k/n` avec le pourcentage : `4/30 (13 %)`.

## 4. Les parties

| Partie | Ce que le lecteur y trouve |
|---|---|
| Page de titre et sommaire | Site, périmètre, période, version, sommaire navigable. Générés. |
| Synthèse | Le constat principal, quatre chiffres au plus, les quatre blocs, une ligne de fiabilité. |
| Offre et acquisition | Le cadre de l'audit, les offres lues, les recherches retenues, les intentions et leurs pages, ce qui manque à l'acheteur. |
| Diagnostic SEO | Inventaire et couverture, indexation, clics hors marque, pertes, opportunités, contenu, maillage, vitesse, données structurées. Les mesures sont rattachées aux URL. |
| Diagnostic GEO | Accès par page, questions et surfaces, échantillons, mentions, recommandations, citations, erreurs, données des plateformes. |
| Plan d'action et mesure | Actions priorisées, responsable, effort, dépendances, contrôle d'exécution, résultat à surveiller. |
| Suivi (mode engagé) | `analyse-suivi.md`. |
| Annexes et sources | Limites, méthode, périmètre, URL contrôlées, panel, extraits et tableaux utiles pour vérifier. |

### Les skills à appliquer, partie par partie

Chaque analyse sort d'un skill de Tim appliqué en entier par `audit-analyse`, qui écrit `<dossier>/analyses/<skill>.md` : toutes les étapes du skill et sa sortie obligatoire complète. Le rédacteur construit la partie depuis ce fichier, en mots de client, sans reprendre les noms de phase ni changer une conclusion. Les tableaux d'une analyse qui soutiennent un constat de tête vont en annexe. Ce fichier assemble, il ne duplique pas ces skills.

| Partie du rapport | Skill | Ce qu'on en prend |
|---|---|---|
| Diagnostic SEO, indexation | `indexation-check` | La section « La preuve, la conclusion et la priorité doivent correspondre ». Cas dissociés page par page. Le verdict peut être « aucun défaut confirmé ». |
| Diagnostic SEO, liens internes | `maillage-systeme`, puis `maillage-interne-gsc` avec la Search Console | Piliers, hubs, orphelines, impasses, ancres ; comptage par sources distinctes et liens du corps. Hiérarchie mère et fille, pages fortes sous-liées. |
| Diagnostic SEO, contenu | `seo-contenu-pertinence`, puis `seo-structure-hn` | Intention et format lus sur la SERP, question importante sans réponse, crédibilité des affirmations, title et meta. Huit observations Hn, gravité jamais automatique. |
| Diagnostic SEO, vitesse | `seo-core-web-vitals` | Le gabarit « Output obligatoire » : le terrain d'abord, le test pour le diagnostic. |
| Diagnostic SEO, opportunités (Search Console) | `seo-quick-win` | Des apparitions sans clic s'écrivent « ciblage à vérifier », pas « gain rapide ». |
| Diagnostic SEO, pages proches | `seo-cannibalisation` | Un recouvrement s'écrit « offre proche, rôle à clarifier », pas « conflit » sans requêtes communes. |
| Diagnostic GEO, relevé | `geo-citations` | Lancé par `audit-citations-ia` après l'Accord 1. |
| Suivi (mode engagé) | `roadmap-audit` | `reco.json`, `roadmap.py`, `suivi.json`. |
| Tout le texte | `redaction-anti-ia` | `slop.mjs` et la passe destructive. |

La stratégie GEO complète d'un client engagé reste un livrable à part, porté par `strategie-geo`. Un skill absent du poste se signale au pilote : la partie garde alors les contrôles de la spécification (section 4), et le rapport ne prétend pas l'avoir appliqué.

### Synthèse

Elle se lit en une minute et tient debout sans le reste.

1. **Constat principal** : une phrase ou deux, la cause qui pèse le plus, pas une liste d'erreurs.
2. **Quelques chiffres**, quatre au plus, dans un tableau à deux colonnes : le chiffre, ce qu'il mesure.
3. **Ce que le site vend et à qui** (titre de niveau 2). Offre prioritaire, acheteur, demande attendue. Ce que le site affiche et ce que le client a déclaré restent séparés.
4. **Les angles business** (niveau 2). Deux ou trois quand les preuves les soutiennent, un seul sinon. Un tableau : angle, recherche, besoin de l'acheteur, page, preuve.
5. **Ce qui bloque ces pages** (niveau 2). Trois problèmes au plus : problème, portée, conséquence plausible, partie du rapport où lire les mesures.
6. **L'ordre de production** (niveau 2). Trois actions au plus : action, page, signal à suivre.
7. **Fiabilité** : une ligne sur ce qui n'a pas été consulté.

Le script exige ces quatre titres de niveau 2. Aucun jargon dans la synthèse, aucun score.

### Offre et acquisition

- **Le cadre de l'audit** : offre à développer, demande attendue, marché, moyen de contact, définition de la demande qualifiée. Trois colonnes : information, contenu, origine (demande, site, à préciser).
- **Ce que vend le site** : offre, promesse citée mot pour mot, prix affiché, demande possible depuis la page.
- **Les recherches** : recherche au mot près, volume estimé, position et sa date, page du site, décision.
- **Intentions et pages**, quand elles ne se lisent pas déjà dans le tableau des recherches : une ligne par intention, les variantes regroupées, la décision (garder, améliorer, créer, consolider à valider, écarter, examiner), la preuve à publier.
- **En `entrant`, « Ce qu'un acheteur cherche et ne trouve pas »** : les quatre écarts du pilote, dans les mots du client. Colonnes : ce qui manque, ce qu'on a lu, où, à faire. Un écart non vérifiable garde sa ligne avec sa limite.

### Diagnostic SEO

- **Inventaire et couverture** : adresses candidates, tentées, lues, rendues, exclues, non abouties, avec leur origine.
- **Les pages qui portent l'offre** : une ligne par page, un seul tableau qui croise lisibilité par Google, liens reçus dans le texte, affichage, balisage.
- **Indexabilité**, ou **Indexation** quand la Search Console est là. Sans elle, le rapport mesure ce qui peut empêcher l'indexation et l'écrit ainsi.
- **Clics hors marque, pertes et opportunités** (Search Console). Périodes comparables, marque isolée, mouvement daté. Sans accès : « Non mesurés », en une phrase. Avec accès, le tableau :

  | Page ou famille | Clics A → B | Impressions A → B | Depuis quand | Recherches concernées |
  |---|---:|---:|---|---|

- **Contenu** : page, ce que l'acheteur vient vérifier, ce que la page montre.
- **Liens internes** : chaque lien proposé a sa page source et son paragraphe, son ancre, sa destination, sa raison et son contrôle. Un premier lot de 10 à 20 liens.
- **Vitesse** : le terrain d'abord (LCP, INP, CLS au 75e percentile, 28 jours), le test ensuite, nommé comme un test. Une mesure absente reste « non mesurée ».
- **Données structurées** : le balisage servi, sa validité, sa correspondance avec le texte visible.
- **Branches conditionnelles**, seulement si le site les déclenche : local, e-commerce, international, migration ou perte brutale (spécification, section 4.2).
- **« Vérifié, rien à corriger »** : contrôle, résultat, preuve. Ce tableau évite les faux problèmes.

Seules remontent en synthèse les observations qui aident à choisir l'ordre de production.

### Diagnostic GEO

- **Accès des moteurs aux pages** : par page, code HTTP, robots de recherche des IA, extrait autorisé, texte présent sans JavaScript.
- **Le relevé** : questions, surfaces (produit et mode de collecte), passages, couverture, date.
- **Résultats par question** : question exacte, recherche liée, un `k/n` par surface, page du site citée.
- **Indicateurs** : nommé, proposé comme solution, page du site affichée en source, chacun avec sa base. Exactitude : affirmations vérifiées, contredites, indéterminées.
- **Ce que les moteurs citent à la place**, par type de source, sans nommer un concurrent du client.
- **Données des plateformes** : rapport IA de la Search Console, Bing Webmaster Tools, quand ils ont été consultés.
- **Limites du relevé**. Sous 30 passages valides par couple, le mot « exploratoire ».

Sans relevé : « Citations IA non relevées pour cet audit. », puis les contrôles d'accès et de contenu réellement faits.

### Plan d'action et mesure

- **Les actions** : rang (P1, P2, P3), action à l'infinitif, page, responsable, effort (Faible, Moyen, Élevé). Trois P1 au plus, six lignes dans le corps, le reste en annexe.
- **Contrôle et suivi** : action, dépendance, comment on vérifie, ce qu'on relit ensuite, ce qui montrerait que ça n'a pas suffi. Aucun gain chiffré promis.
- Une ligne « Peut attendre : … » pour le secondaire.
- **Fiche de la première action** : les sept champs de la spécification (section 6.2), en tableau à deux colonnes.
- En `entrant`, aucune date : la capacité du client est inconnue, et le rapport le dit. En `engage`, les repères à 30, 60 et 90 jours quand le contrat les prévoit.
- Une action irréversible porte « À valider avant déploiement ».

### Annexes et sources

- **Ce que cet audit ne permet pas de conclure** : sujet, pourquoi, ce qu'il faudrait. Toujours une ligne sur les liens venant d'autres sites quand ils n'ont pas été relevés.
- **Méthode et sources** : relevé, outil, date, périmètre, limite.
- **Panel des questions** : numéro, question, origine, recherche liée.
- **Pages contrôlées**, **exemples de réponses**, **actions P2 et P3 en surplus**, selon ce qui soutient les constats de tête.

Une preuve privée ou volumineuse entre sous forme de mesure ou d'extrait partageable, avec sa période, son périmètre et sa référence. La preuve entière reste dans le dossier.

## 5. Ce que le rapport ne contient pas

Un score global ou une note. Un gain promis. Un tableau de vingt mots-clés. Le nom d'un concurrent du client. Un terme de procédure (portes, phases, `investigate`). Une étiquette de statut. Une donnée d'un autre client.

## 6. Arachnide, second crawl

Outil local facultatif, MIT, dépôt public `https://github.com/Jacckisback/arachnide-seo-spider` (Node 18+). Il n'est pas fourni avec SEOKB2 : clone-le où tu veux, lance `npm install`, puis donne son dossier dans la variable `ARACHNIDE_DIR`. Sans lui, l'étape est passée et le rapport se passe de ses mesures. Il ne remplace pas `collecte.py` : il le double.

```
cd "$ARACHNIDE_DIR"
node src/cli.mjs --list <dossier>/liste-pages.txt --images --lang fr --concurrency 3 --out <dossier>/arachnide   # les pages relevées une à une
node src/cli.mjs https://<site>/ --max 300 --lang fr --concurrency 3 --out <dossier>/arachnide                  # crawl libre depuis l'accueil
```

Renommer les JSON produits en `arachnide/liste-<date>.json` et `arachnide/crawl-<date>.json`, puis `python3 .claude/skills/audit-complet-v2/arachnide.py digest <dossier>` écrit `synthese-arachnide.txt`, seul fichier lu par les agents.

Ce qu'on n'en reprend jamais : son score de santé et sa note, « cannibalisation de mots-clés », « ratio texte / HTML faible », « title identique au H1 », ses quasi-doublons, ses corrections automatiques. Un constat Arachnide qui entre dans le rapport se revérifie une fois à la main.

## 7. Dans le coffre

À l'archivage : le rapport dans `wiki/audit/AAAA-MM-JJ-<site>.md` (frontmatter, les trois premières actions, le chemin et l'empreinte du fichier Word remis, puis le texte de `rapport-texte.md`), la note Keyword Planner dans `wiki/keywords/`, une entrée dans `wiki/log.md`, l'index à jour. Les relevés bruts du dossier `audits/` restent hors du commit (`.gitignore` posé par `collecte.py`).

## 8. Données et pré-requis

- **Ce que le demandeur a déclaré** (offre à développer, type de demande attendue), dans `demande.json`. Sans déclaration, les offres lues sur le site sont des hypothèses, écrites comme telles.
- **Données de conversion** (analytics, CRM, formulaire) quand elles existent et sont fiables. Sinon, le rapport dit que la contribution aux demandes n'est pas mesurée.
- **Search Console** par l'accès ou les exports que l'utilisateur fournit. `search_console` vaut alors vrai dans `demande.json`, et les trois skills qui en dépendent se lancent.
- **Lighthouse** en local ; clé PageSpeed Insights pour les données de terrain. Un outil absent laisse la mesure « non disponible ».
- **SERP** : Google France, lu depuis la France. SEOKB2 ne fournit pas d'outil de lecture : l'utilisateur relève lui-même les résultats (navigation privée, depuis la France) et les consigne dans `serp-fr/serp.txt` avec la requête au mot près, la date, le lieu de lecture, les positions relevées et la présence d'un Aperçu IA. Le rapport ne cite jamais plus de résultats que ce fichier n'en contient. Sans ce fichier, la SERP est « non lue ».
- **pandoc** pour générer le fichier Word.
- Aucun chiffre estimé ou inventé. « Non indexée » et « non vérifiée » restent deux états distincts.
