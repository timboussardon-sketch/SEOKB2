# Mode engagé : la partie « Suivi » du rapport

Réservée aux clients accompagnés et aux sites de l'utilisateur : elle suppose un retour régulier du client (ce qui a été fait, le temps disponible) qu'un audit de prospect n'a pas. En `entrant`, l'ordre de production de la synthèse tient ce rôle.

## La demande de Tim (21/10/2026)

« Une page qui explique sans jargon les contradictions sur le site, qui teste les CTA, qui regarde comme moi, un consultant, et fait un rapport simple anti IA ». Puis : passer de « voici les problèmes » à « voici ce qu'on fait maintenant, et pourquoi ». Sa consigne : « Commence par une synthèse qui explique la priorité business. Sépare les corrections, les décisions à prendre et les hypothèses à tester. Construis une roadmap à partir de nos actions réalisées, de notre capacité disponible et des résultats observés. Chaque semaine, explique ce qui a changé et ajuste les prochaines actions. N'invente pas d'impact chiffré sans données. »

Cette demande valait pour l'onglet Analyse du dashboard. Elle vaut pour la partie `suivi` du rapport Word, placée avant les annexes.

## Collecte

`regard-collecte.cjs`, lancé par `audit-collecte` en mode engagé : `node .claude/skills/audit-complet-v2/regard-collecte.cjs <dossier> --sitemap <url>`, si Playwright est installé. Il ouvre chaque page en 1366 px et 390 px, relève les boutons d'action, les formulaires, les phrases qui portent un chiffre ou une promesse, teste chaque destination une fois et prend une capture du premier écran. Sortie : `regard/regard-digest.md`, que lit le rédacteur. **Aucun formulaire n'est envoyé.** LinkedIn, X, Instagram, Facebook bloquent les robots : « non vérifiable », jamais « cassé ». Une page marquée REDIRIGÉE a été lue dans une autre langue : la rouvrir avant d'écrire.

Puis le code HTTP et la redirection de chaque adresse du sitemap et des anciennes adresses connues dans `regard/codes-http.txt` : aucune action ne se planifie sur une page en 410 ou redirigée.

## Le travail du rédacteur

Croiser les affirmations d'une page à l'autre (même sujet, deux chiffres ; même offre, deux promesses ; même libellé de bouton, deux comportements), puis **revérifier chaque constat à la main** et en garder la trace dans `regard/verifs-manuelles.md`. Une contradiction se cite mot pour mot, avec les deux adresses. Deux chiffres qui ne mesurent pas la même chose ne sont pas une contradiction : le dire, et dire ce qu'il faudrait préciser.

## La feuille de route

Skill `roadmap-audit`, à lire en entier et à appliquer complètement. Le rédacteur écrit `<dossier>/reco.json` (une action par « à faire » du rapport, avec type, effort, dépendances), `.claude/skills/roadmap-audit/roadmap.py reco.json` range les actions par semaine selon le temps du client et écrit `suivi.json`. Capacité `null` tant que le client ne l'a pas donnée, et le rapport le dit. Jamais de feuille de route écrite à la main sans ce fichier.

Chaque action de `suivi.json` : `id`, `semaine`, `type` (`correction` : on peut la faire tout de suite ; `decision` : elle demande un arbitrage commercial ; `hypothese` : on ne sait pas, on dit comment on le saura), `statut` (`a_faire`, `fait`, `bloque`), `qui`, `attendu`, `verification`.

## Ce que porte la partie `suivi`

1. **Notre lecture de la situation** : le problème principal, son effet probable sans chiffre inventé (« je n'ai pas tes chiffres de prises de contact, je ne peux pas dire combien de demandes ça coûte »), et ce qui se corrige tout de suite contre ce qui demande une décision.
2. **Trois tableaux séparés**, Corrections, Décisions à prendre, Hypothèses à tester. Colonnes : Action · Qui · Ce qu'on attend · Comment on vérifie · État. Une action faite n'y revient jamais. Les hypothèses s'affichent dès la première version, avec le moment où on les teste.
3. **La suite** : la feuille de route à 30, 60 et 90 jours quand le contrat la prévoit, puis Terminé et Bloqué, écrits même vides (« Rien de bloqué. »).
4. **Le journal**, le plus récent en premier : ce qu'on observe, ce qui change dans les priorités.

Les tableaux de preuve vont en annexe : contradictions (Sujet · Sur une page · Sur une autre · À faire) et boutons (Bouton · Où · Résultat du clic · Verdict : « Fonctionne », « S'affiche » pour un formulaire non envoyé, « À clarifier », « Cassé »).

## À chaque point de suivi

Quand le client ou l'utilisateur dit ce qui a été fait : passer les actions en `fait` ou `bloque`, relancer `regard-collecte.cjs` si des pages ont changé, ajouter une entrée au journal, ajuster la suite. Puis produire une **nouvelle version** du rapport (`version` augmentée dans `rapport.json`) ou un rapport de suivi dans un nouveau dossier quand il s'agit d'une nouvelle vague. Ne jamais ressortir une recommandation déjà faite. Ne jamais marquer `fait` sur la seule foi d'un contrôle automatique : la confirmation vient du client.

Pour comparer deux vagues : même panel, mêmes conditions, avant, après, nombre de mesures comparables. Les revues à 28, 56 et 90 jours sont des repères ; sur un site peu exposé, une fenêtre plus longue.

## Ton

La règle fondamentale (`redaction.md`). On parle comme un consultant qui a cliqué partout : « Un prospect, lui, fait la division. » Pas de score dans cette partie.
