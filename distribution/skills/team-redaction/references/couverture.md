# Contrôle de couverture


La rédaction n'écrit qu'à partir des données validées, et ce qui manque aux données est omis. Une condition oubliée à la recherche descend donc jusqu'au texte sans qu'aucun agent n'enfreigne une règle. Le vérificateur compare le texte à ses données : il ne peut pas voir ce que les données n'ont jamais contenu.

Trois contrôles ferment ce trou. Ils valent pour tous les coffres, avec ou sans Git, avec ou sans index de recherche. Ils ne créent aucun accord supplémentaire : ils s'exécutent dans les phases brief, données et contrôle final.

Scripts : `.claude/skills/team-redaction/scripts/couverture/` (`sources.py`, `couverture.py`, `recherche.py`). Python 3.10 ou plus, aucune dépendance, aucun accès réseau.

## 1. Versions : sur quoi travaille-t-on ?

Au début de la mission, quand une nouvelle source devient une preuve, et avant la validation finale.

Le périmètre est celui de la mission : les dossiers et fichiers que l'article va lire. Un écart sans rapport avec le sujet n'arrête pas l'équipe.

Coffre sous Git, après un `git fetch` :

```sh
python3 .claude/skills/team-redaction/scripts/couverture/sources.py <coffre> --reference origin/main --dossier wiki/<dossier-du-sujet>
```

Coffre sans Git, ou pour juger l'index de recherche, avec le manifeste écrit à la dernière indexation :

```sh
python3 .claude/skills/team-redaction/scripts/couverture/sources.py <coffre> --index <manifeste.json> --dossier wiki/<dossier-du-sujet>
```

Code 0 : aucune version publiée n'échappe à la copie de travail. Code 1 : écart à traiter. Code 2 : contrôle incomplet. Le champ `lecture` dit quoi faire.

Le script compare chaque fichier du périmètre à l'ancêtre commun de la copie de travail et de la référence. Trois listes en sortent :

- `a_lire_dans_la_reference` : la référence a changé ce fichier depuis l'ancêtre commun. La copie de travail ignore une version publiée. Lire sa version de référence (`git show <reference>:<chemin>`) ou travailler dans une copie isolée issue de la référence. Code 1.
- `retires_de_la_reference` : la référence a supprimé ce fichier, il existe encore ici. Ne pas s'y fier sans savoir pourquoi. Code 1.
- `versions_locales` : seul le travail local a changé ce fichier. La référence ne le contredit pas. Signalé, sans bloquer.

La référence est la version publiée ou approuvée, pas le dossier local. Une référence distante (`origin/...`) n'est tenue pour à jour que si le dernier `git fetch` date de moins de 24 heures. Sinon, lancer `git fetch` ou passer `--attendu <commit publié>` : le contrôle rend 2 tant que la fraîcheur n'est pas attestée.

Pour un worktree, le contrôle prend la date du `FETCH_HEAD` le plus récent entre le dossier Git commun et celui de la copie liée.

- Index plus ancien que les fichiers : lire les sources directement, ou reconstruire l'index avant de s'y fier. Un résultat vide de la recherche ne prouve jamais l'absence d'une condition.
- Aucune fusion, réinitialisation ni publication pour « réparer » un écart. Le dire à la personne responsable avec le résultat du script.
- Source décisive de version inconnue (document distant, export) : le passage concerné reste en attente ou sa portée est limitée par écrit.

Le pilote consigne dans le suivi la référence, le commit, la date et les écarts relevés.

L'indexeur d'un coffre écrit son manifeste juste après une indexation réussie :

```sh
python3 .claude/skills/team-redaction/scripts/couverture/sources.py <coffre> --dossier wiki --dossier raw --ecrire-manifeste <manifeste.json> --compilateur <version>
```

## 2. Conditions : que doit savoir le lecteur avant d'agir ?

### Les actions de la page

Avant le brief, le pilote relève ce que la page permet au lecteur de faire ou de décider : déposer un recours, souscrire une offre, connecter un outil, chiffrer un service. Chaque action reçoit un identifiant stable (`verbe-objet`). Un plan qui ajoute une démarche, même secondaire, complète la liste.

Une action est **expliquée** quand la page dit au lecteur comment la faire. Elle est **citée** quand la page la nomme et renvoie ailleurs. Seules les actions expliquées exigent leurs conditions. Une action citée garde son renvoi vérifié.

La présence d'un mot-clé ne suffit pas à déclarer une action, son absence ne suffit pas à l'écarter.

### Ce que le coffre sait déjà

```sh
python3 .claude/skills/team-redaction/scripts/couverture/couverture.py actions <coffre>
python3 .claude/skills/team-redaction/scripts/couverture/couverture.py conditions <coffre> --action <id> [--profil cle=valeur]
```

Les conditions marquées `APPLICABLE` entrent dans le brief telles quelles, avec leur preuve. Une condition `A_INSTRUIRE` (proposée, à revoir, preuve modifiée, profil inconnu) se vérifie avant usage.

Le registre vit dans `<coffre>/wiki/conditions/`, une fiche par condition (`modele-condition.md`). Il appartient au coffre : une règle d'un client n'est jamais copiée dans un autre coffre ni dans la bibliothèque commune.

### Ce que le coffre ne sait pas encore

Le registre liste ce qui est établi. Il ne remplace pas la recherche.

Pour chaque action expliquée, une recherche **indépendante du scénario de l'article** : la requête porte sur l'action seule, sans les détails du cas raconté. Garder les restrictions de client, de marché, de date et de version.

Chercher ce qui peut faire échouer le lecteur ou changer ce qu'il paie : délai, coût, pièce, forme, destinataire, éligibilité, version ou matériel requis, sanction, possibilité de régulariser, exceptions.

Ordre : les fiches du coffre qui décrivent la démarche, puis les originaux (`raw/`), puis les sources externes autorisées. Lire les passages en contexte. S'arrêter quand les points déterminants sont établis ou que la limite convenue est atteinte.

`recherche.py` compare deux requêtes sur les mêmes documents. Il sert à vérifier qu'une requête de scénario ne masque pas ce qu'une requête par action retrouve.

### Dans les données

Chaque condition applicable est rangée sous le titre qui l'utilise, avec sa source. Le dossier de l'article reçoit un fichier `couverture.json` :

```json
{
  "coffre": "<nom-du-coffre>",
  "registre": "<chemin relatif vers le coffre>",
  "actions": ["<id-action-expliquee>"],
  "renvois": {"<id-action-citee>": "où le texte renvoie"},
  "profil": {"<cle>": "<valeur>"},
  "data": "03-data.md",
  "texte": "05-page.md",
  "preuves": {
    "<id-condition>": {"data": "extrait exact des données", "texte": "extrait exact du texte"},
    "<id-condition-2>": {"ecartee": "raison", "accord": "qui a tranché, quand"}
  }
}
```

Ajouter aux `preuves` chaque condition trouvée pendant la recherche, même si sa fiche reste à créer dans le registre. Une condition applicable est traitée ou écartée avec sa raison. Le champ `accord` est écrit par le pilote après le verdict du vérificateur ou de la personne responsable.

Une condition décisive que les sources ne permettent pas d'établir n'est pas omise en silence : la promesse de la page est réduite, ou l'incertitude est dite au lecteur. Aucune fabrication. Un complément de culture générale ne déclenche ni section ni alerte.

## 3. Contrôle inverse : conditions, données, texte

Le contrôle habituel part du texte et remonte aux sources. Celui-ci part des conditions applicables et descend jusqu'au texte.

```sh
python3 .claude/skills/team-redaction/scripts/couverture/couverture.py controle <dossier-article> --phase data    # avant de valider les données
python3 .claude/skills/team-redaction/scripts/couverture/couverture.py controle <dossier-article> --phase texte   # sur la version finale
```

| Statut | Lecture | Suite |
|---|---|---|
| `TRACE_PRESENTE` | Les extraits déclarés sont dans les données et le texte. | Le vérificateur contrôle le sens. |
| `TRACE_MANQUANTE` | Un extrait manque pour une condition applicable ou dont l’applicabilité doit encore être instruite. Ce contrôle couvre aussi les conditions propres à l’article. | Rouvrir la phase données, puis celles qui en dépendent. |
| `A_INSTRUIRE` | Action sans condition enregistrée ou condition à vérifier. La sortie précise si la trace est présente. | Recherche ou validation. |
| `ECARTEE` | La rédaction a écarté la condition, sans accord enregistré. | Le vérificateur ou la personne responsable tranche. |
| `ECARTEE_VALIDEE` | Écartée avec accord. | Rien. |
| `HORS_PERIMETRE` | Le profil du lecteur exclut la condition. | Rien. |

Code 0 : traces présentes. Code 1 : trace manquante. Code 2 : point à instruire. Le pilote joint la sortie au suivi de l'article.

Le script vérifie des identifiants, des dates, des empreintes et la présence d'extraits. Le vérificateur fait le reste, sur la version finale :

1. Il relève lui-même les actions que le texte explique, sans lire d'abord le brief ni `couverture.json`.
2. Il compare sa liste à celle de `couverture.json`. Une action expliquée et non déclarée est un écart.
3. Il lit les fiches du registre de ces actions et relit les passages du texte : conditions, exceptions, négations, dates, montants, unités.
4. Il dit si chaque condition est correctement restituée, déjà couverte par une formulation équivalente, ou absente.

Une trace manquante signifie « à examiner ». Le vérificateur confirme l'omission ou constate que le texte la couvre autrement, et le dit.

Une omission critique confirmée bloque la validation, quelle que soit la note de Juge contenu. Elle ressort à part de la moyenne.

Il est normal de ne rien trouver. Le contrôle ne cherche pas un nombre de remarques et n'ajoute rien par souci d'exhaustivité : une information manquante ne compte que si son absence change ce que le lecteur décide, paie ou réussit.

## 4. Après la validation : le coffre apprend

Une condition établie pendant la mission et absente du registre devient une fiche au statut `propose`, avec sa preuve primaire.

Elle passe à `valide` quand la personne responsable, ou le vérificateur s'il a reçu la délégation, a contrôlé la preuve et le périmètre. La fiche porte alors `depuis`, `revoir_le` et `valide_par`.

Une publication antérieure est une piste de recherche, pas une preuve : avant d'en tirer une règle, retrouver la source primaire.

Une condition qui change invalide ses anciennes traces : la fiche passe à `a-revoir` ou `remplace`, et les contenus listés dans « Contenus qui en dépendent » sont à reprendre.

```sh
python3 .claude/skills/team-redaction/scripts/couverture/couverture.py registre <coffre>     # preuves intactes, dates de révision, fiches en attente
python3 .claude/skills/team-redaction/scripts/couverture/couverture.py empreinte <coffre> <fichier-source>
```

Une source primaire qui n'existe pas encore en fichier texte dans le coffre (décision en base, document distant) y est d'abord déposée par le workflow d'ingestion du coffre, sans retouche, avec son origine et sa date.

## 5. Ce que les scripts ne font pas

- Ils ne retrouvent pas une action que le pilote et le vérificateur ont tous deux oubliée.
- Ils ne jugent pas le sens : un extrait présent peut dire le contraire de la condition.
- Ils ne contactent aucun serveur et ne modifient ni dépôt ni index.
- Ils ne mesurent pas un taux d'omission. Les essais du 14 décembre 2026 portent sur un cas connu.
