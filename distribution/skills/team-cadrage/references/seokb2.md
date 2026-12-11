# Exécution dans SEOKB2

Le pilote est la session. Dans un coffre SEOKB2 installé, l'installateur fournit `phases.json`, le gestionnaire `.seokb/runtime/teams/etat.py` partagé avec Audit, Mots-clés et Contenu, ainsi que les quatre sous-agents `cadrage-*` dans `.claude/agents/`. Le pilote garde CAD-00. Les fiches métier dans `agents/` sont l'instruction des sous-agents.

| Phase suivie | Responsable | Pièce de travail |
|---|---|---|
| `inventaire` | Pilote | Périmètre, mode, coffre, inventaire des sources Obsidian et accès, exclus et inconnus |
| `commercial` | `cadrage-commercial` | Base commerciale et faits candidats |
| `entretiens` | `cadrage-entretiens` | Verbatims et questions résiduelles, ou constat des sources manquantes |
| `contexte` | Pilote | « Ce que j'ai compris » et références, GO 1 |
| `baseline` | `cadrage-search-console` | État initial ou indisponibilité documentée, GO 2 |
| `angles` | `cadrage-angles-business` | Angles candidats avec leurs A-ID et sources |
| `dossier` | Pilote | Contrôle final, dossier et proposition de handoff, GO 3 |
| `transmission` | Pilote | Références approuvées remises, droits et suite proposée |

## Lancement et reprise

Résoudre d'abord le client, le site, le marché et le coffre. Vérifier son Récap et consulter `etat.py liste`. Reprendre le dossier identifiable. Si plusieurs dossiers correspondent, demander lequel. `statut` utilise `liste`, `status` et `suivante` en lecture seule. En `pre-call`, livrer la fiche dans la conversation. Le workflow complet est ouvert pour `nouveau` ou `prospect` quand l'utilisateur demande de conduire le cadrage, ou repris pour `reviser`.

Choisir un dossier de travail privé dans le coffre, par exemple `.seokb/teams/cadrage/<slug-client-marche>`. Il contient les pièces de travail et leurs versions. Le dossier canonique dans `wiki/` et la base commerciale ont leurs propres autorisations d'écriture. Les agents rendent leurs propositions au pilote, qui prépare les fichiers de travail et utilise les commandes suivantes depuis le coffre.

```text
python -X utf8 .seokb/runtime/teams/etat.py liste
python -X utf8 .seokb/runtime/teams/etat.py init cadrage <dossier> --nom <client> --site <site>
python -X utf8 .seokb/runtime/teams/etat.py status <dossier>
python -X utf8 .seokb/runtime/teams/etat.py pret <dossier> <phase>
python -X utf8 .seokb/runtime/teams/etat.py demarre <dossier> <phase>
python -X utf8 .seokb/runtime/teams/etat.py livre <dossier> <phase> <fichiers…>
python -X utf8 .seokb/runtime/teams/etat.py valide <dossier> <phase> --message "<mots exacts de l’utilisateur>"
python -X utf8 .seokb/runtime/teams/etat.py corrige <dossier> <phase> --message "<correction>"
```

Utiliser `python3` ou `py -3` si c'est la commande Python du poste. Lire les pièces avant `livre`. Garder des fichiers distincts par version approuvée. En cas de modification d'une source ou d'un livrable qui affecte un accord, utiliser `corrige` pour la phase touchée et vérifier les dépendances remises à revoir. La baseline sans données garde sa phase et son GO. L'accord consigné sur le contexte ne déclenche aucune écriture dans le registre commercial. Rattacher séparément les autorisations d'écriture au lot et à la version concernés.

## Missions

Avant chaque lancement, contrôler `pret`, puis enregistrer `demarre`. Dans Claude Code, lancer l'outil Agent avec le `subagent_type` du tableau. Dans Codex, remettre au sous-agent la fiche de rôle dans `agents/` et le même brief. Fournir le coffre, le périmètre, la phase, les droits d'accès, les chemins des entrées versionnées et le retour attendu. Pour la GSC et les angles, inclure les références et les mots exacts des accords amont. Les missions commerciale et entretiens peuvent avancer en parallèle sur le même inventaire. Rapprocher les retours avant le GO 1. Le pilote est seul à enregistrer les changements d'état et les accords.

Lors d'une remise, consigner en `transmission` le destinataire logique, la version du dossier, la date, les références communiquées et les limites. Vérifier les entrées du vrai [workflow aval](handoff.md). Le pilote de Team Stratégie peut reprendre le dossier comme source dans le champ `sources` de son brief et suivre son propre cadrage et ses validations Go-to-market. Préparer le brief à partir du dossier approuvé et de la demande de stratégie. Lancer Team Stratégie quand l'utilisateur le demande explicitement.
