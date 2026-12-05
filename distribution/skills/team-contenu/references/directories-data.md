# Étape 5. Directories data

Demande de Tim du 05/12/2026 : « créer des directories data ».

## Ce que c'est

Une page-index dense, adossée à une source publique et citable, avec des pages filles sourcées. Elle sert à ranker par densité et à être citée par les moteurs de réponse. Méthode : skill `directory-data`.

## Méthode

Appliquer le mode LISTE de `.claude/skills/directory-data/SKILL.md` pour le client :

1. Idées tirées des mots-clés et questions de `01-mots-cles-questions.md` et des données du registre d'études.
2. Les cinq filtres durs, tout ou rien : source publique et citable ; manque réel dans la langue du marché ; format extractible ; assez de matière pour de vraies pages filles ; audience = acheteurs du client.
3. Notation /10 des survivantes selon la grille du skill.
4. Aucune idée ne passe : ne rien proposer, le dire.

Vérifier pour chaque source : licence de réutilisation, `robots.txt` et conditions d'utilisation. Jamais une source d'un concurrent du client.

## Plan à livrer (phase de team)

`$D/05-directories.md` : idées, filtres, notes, top classé, source et licence de chacune, modèle de pages (index + filles), URL sans `#`, ordre de construction.

Le mode BUILD dépend du site : réutiliser le pattern technique du dépôt du client s'il existe ; sinon livrer les données vérifiées (CSV ou JSON) et le gabarit de page, et laisser l'intégration à l'utilisateur. Les textes des pages index passent par `phases-page.json`.
