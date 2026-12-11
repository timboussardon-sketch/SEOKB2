# Exécution dans SEOKB2

Le pilote est la session. Dans un coffre SEOKB2 installé, l'installateur fournit `phases.json`, le gestionnaire `.seokb/runtime/teams/etat.py` partagé avec Audit, Mots-clés et Contenu et les quatre sous-agents `cadrage-*` dans `.claude/agents/`. Le pilote garde CAD-00 et le pré-audit. Les fiches métier dans `agents/` sont l'instruction des missions.

| Phase suivie | Responsable | Pièce de travail |
|---|---|---|
| `inventaire` | Pilote | Périmètre, mode, coffre, inventaire des sources Obsidian et accès, exclus et inconnus |
| `collecte-documentaire` | Pilote | Inventaire présenté, pièces manquantes demandées au consultant et suites bloquées |
| `pre-audit` | Pilote | `seo-pre-audit` exécuté ou note récente réutilisée, périmètre et références |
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

Utiliser `python3` ou `py -3` si c'est la commande Python du poste. Lire les pièces avant `livre`. Réserver `valide` à un accord explicite du consultant sur le livrable et sa version. Une demande d’exécution automatique ne se propage à aucun `valide`. Quand un GO manque, rendre un provisoire limité aux phases autorisées. La baseline sans données conserve son GO. Garder des fichiers distincts par version et utiliser `corrige` quand une source affecte un accord. Rattacher séparément les autorisations d’écriture.

## Missions

Avant chaque lancement, contrôler `pret`, puis enregistrer `demarre`. Le pilote ne livre la collecte documentaire qu’après la présentation de l’inventaire et la demande au consultant. Il exécute ou reprend ensuite `seo-pre-audit`. Pour les missions déléguées, lancer l’agent du tableau dans Claude Code ou transmettre la fiche dans Codex. Donner le périmètre, les droits, les entrées versionnées et le retour attendu. Les missions commerciale et entretiens peuvent avancer en parallèle après le pré-audit. Pour la GSC et les angles, inclure les références et accords amont.

Le suivi enregistre le modèle de phases utilisé lors de `init`. En reprise, vérifier avec `status` que le dossier contient `collecte-documentaire` et `pre-audit`. Si elles sont présentes, garder ce dossier et rouvrir seulement les phases affectées avec `corrige`. Si elles manquent, conserver l’état historique en lecture seule. Lors d’une révision autorisée, ouvrir un dossier de travail voisin avec le modèle actuel et un lien vers le dossier d’origine. Référencer les pièces intactes et livrer les compléments manquants dans le nouvel ordre. Un accord antérieur reste utilisable comme source si son texte, sa version et son périmètre correspondent toujours au livrable repris. Vérifier chaque accord avant de le reporter. Une phrase d’exécution automatique déjà consignée laisse le GO en attente. Ne pas retoucher le journal historique.

Lors d'une remise, consigner en `transmission` le destinataire logique, la version du dossier, la date, les références communiquées et les limites. Vérifier les entrées du vrai [workflow aval](handoff.md). Le pilote de Team Stratégie peut reprendre le dossier comme source dans le champ `sources` de son brief et suivre son propre cadrage et ses validations Go-to-market. Préparer le brief à partir du dossier approuvé et de la demande de stratégie. Lancer Team Stratégie quand l'utilisateur le demande explicitement.
