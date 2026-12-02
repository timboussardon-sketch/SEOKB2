# Onglet Analyse : la page de suivi consultant (mode engagé)

Depuis le 11/11/2026, cet onglet est réservé aux clients engagés : il suppose un retour hebdomadaire du client (ce qui a été fait, la capacité), qu'un audit entrant gratuit n'a pas. Pour un audit entrant, l'ordre de production du Résumé tient ce rôle (`livrables.md` § Résumé, bloc 4).

## La demande de Tim (21/10/2026)

« Une page qui explique sans jargon les contradictions sur le site, qui teste les CTA, qui regarde comme moi, un consultant, et fait un rapport simple anti IA ». Puis, le même jour : l'appeler **Analyse**, la placer **sous Résumé**, et passer de « voici les problèmes » à « voici ce qu'on fait maintenant, et pourquoi », semaine après semaine. Sa consigne : « Commence par une synthèse qui explique la priorité business. Sépare les corrections, les décisions à prendre et les hypothèses à tester. Construis une roadmap à partir de nos actions réalisées, de notre capacité disponible et des résultats observés. Chaque semaine, explique ce qui a changé et ajuste les prochaines actions. N'invente pas d'impact chiffré sans données. »

Techniquement, le module de vues la porte en `V[8]` ; `assemble.py` affiche son bouton sous Résumé, numéroté 2, et décale l'affichage des suivants (Indexation 3 … Mots-clés business 8, Stratégie GEO 9). Les `data-view` ne changent pas. Avec le contrat business, l'assembleur place en tête de l'onglet le bloc « Moyens, obstacles et mesure » du contrat (capacité, actions, suivi par opportunité).

## Collecte

`regard-collecte.cjs` (dossier du skill), lancé par `audit-collecte` en mode engagé : `node regard-collecte.cjs <dossier> --sitemap <url>`. Il ouvre chaque page en 1366 px et 390 px (navigateur en `fr-FR`), relève les boutons d'action (libellé, destination, premier écran ou non, menu ou contenu), les formulaires (champs, champs obligatoires, bouton d'envoi), les phrases qui portent un chiffre ou une promesse, teste chaque destination une seule fois et prend une capture du premier écran. Sortie : `regard/regard-digest.md` (le rédacteur lit celui-là), `regard/regard.json`, `regard/captures/`. **Aucun formulaire n'est envoyé.** LinkedIn, X, Instagram, Facebook bloquent les robots : « non testable », jamais « cassé ». Une page marquée REDIRIGÉE a été lue dans une autre langue que celle demandée : la rouvrir en `en-US` avant d'écrire quoi que ce soit (organikk.co, 21/10 : les pages `/en/` redirigent un navigateur français vers la version FR, j'en avais tiré à tort « pages EN en français »).

Ensuite, le code HTTP et la redirection de chaque adresse du sitemap et des anciennes adresses connues (`curl -s -o /dev/null -w '%{http_code} %{redirect_url}'`, `Accept-Language: fr-FR`) dans `regard/codes-http.txt` : le rédacteur s'en sert pour ne pas planifier d'action sur une page en 410 ou redirigée.

## Le travail du rédacteur

Croiser les affirmations d'une page à l'autre (même sujet, deux chiffres ; même offre, deux promesses ; même libellé de bouton, deux comportements), regarder les captures, puis **revérifier chaque constat à la main** et en garder la trace dans `regard/verifs-manuelles.md` (sortie `curl | grep`, ou capture copiée dans `regard/captures/` pour ce qui est rendu en JavaScript). Une contradiction se cite mot pour mot, avec les deux adresses. Deux chiffres qui ne mesurent pas la même chose ne sont pas une contradiction : le dire, et dire ce qu'il faudrait préciser.

## La roadmap

Skill `roadmap-audit` (Tim, 21/10/2026 : « on a pas un skill roadmap semaine par semaine en fonction des reco ? »). Le rédacteur écrit `<audit>/reco.json` (une action par « À faire » des onglets et du relevé consultant, avec type, impact, effort, dépendances), `.claude/skills/roadmap-audit/roadmap.py reco.json` range les actions par semaine selon le temps du client et écrit `suivi.json`. Avec le contrat business : `roadmap.py --business … --output NOUVELLE-VERSION`, capacité `null` tant que le client ne l'a pas donnée. Jamais de roadmap écrite à la main sans ce fichier.

## Le suivi

`<audit>/suivi.json`, rendu par `analyse.py` (`vue(suivi, lecture, preuves)`). Il porte la date de début, la capacité disponible (`null` tant que le client ne l'a pas donnée, et la page le dit), la roadmap par semaine (ids des actions ; `priorite` et `validation` optionnels), les actions et le journal. Chaque action : `id`, `semaine`, `type` (`correction` = on peut la faire tout de suite ; `decision` = demande un arbitrage commercial avant de toucher aux pages ; `hypothese` = on ne sait pas, on dit comment on le saura), `statut` (`a_faire`, `fait`, `bloque`), `qui`, `attendu`, `verification`, et quand c'est possible un `controle` en ligne (`url`, `statut`, `contient`, `absent`) que `python3 analyse.py controle suivi.json` rejoue et date. Un contrôle ne s'écrit que sur du texte présent dans le HTML brut : ce qui est rendu en JavaScript se vérifie à la main, et l'action le dit.

## Structure de la page

Référence : l'audit organikk.co du 21/10/2026 (module de vues et `suivi.json`), non fourni : la structure ci-dessous suffit.

1. **La synthèse** : un h2 qui nomme la priorité business, une phrase sur ce qui a été fait, les `minis`, puis « Notre lecture de la situation » : le problème principal, son impact probable sans chiffre inventé (« je n'ai pas tes chiffres de prises de contact, je ne peux pas dire combien de demandes ça coûte »), et ce qui se corrige tout de suite contre ce qui demande une décision.
2. **Cette semaine** (généré) : les actions de la semaine en cours et des précédentes non terminées, en trois tableaux séparés, Corrections / Décisions à prendre / Hypothèses à tester. Colonnes : Action · Qui · Ce qu'on attend · Comment on vérifie · État. Une action `fait` n'y revient jamais. Les hypothèses s'affichent dès la semaine 1, avec la semaine où on les teste : le client sait d'emblée ce qu'on mesurera.
3. **La suite, ajustée chaque semaine** (généré) : la roadmap, semaine par semaine, avec les actions de la semaine (id, type, titre), leurs vérifications et « où on en est », puis Terminé et Bloqué, affichés même vides (« Rien de bloqué. » : une absence se dit), et le journal (« ce qu'on observe », « ce qui change dans les priorités »), le plus récent en premier.
4. **Les preuves**, repliées (`details.repli`) : le tableau des contradictions (Sujet · Sur une page · Sur une autre · À faire), le tableau des boutons (Bouton · Où · Résultat du clic · Verdict : `e-ok` « Fonctionne » pour un lien suivi jusqu'au bout, « S'affiche » pour un formulaire non envoyé, `e-ame` « À clarifier », `e-crit` « Cassé »), les remarques mobile. Puis une note de méthode d'une ligne.

## Rédaction, dans cet ordre

1. lire `regard/regard-digest.md` et les captures, revérifier à la main (`regard/verifs-manuelles.md`) ;
2. relever le code HTTP de chaque adresse visée par un « À faire » des onglets 2 à 7 et par le relevé (`regard/codes-http.txt`, écrit par la collecte ; compléter les adresses manquantes) ;
3. écrire `reco.json` (skill `roadmap-audit`, étape 1) ;
4. `python3 .claude/skills/roadmap-audit/roadmap.py reco.json` ;
5. écrire la lecture et les preuves dans le module de vues ;
6. assembler, puis les contrôles (`controles.md`).

**Pages qui ont changé depuis les onglets** (organikk.co, 21/10/2026 : `/methode/` et `/bootcamp/` répondaient 410 et `/systeme/` redirigeait vers `/systeme-seo/` alors que les onglets du 28/09 les décrivaient encore). Une action qui vise une page en 410 ou redirigée ne se place pas dans la roadmap : elle est retirée, ou devient une décision (« la page revient-elle ? »). La lecture de l'onglet dit quelles pages ont changé, et le journal dit quelles actions sortent et pourquoi. Les onglets d'origine ne se réécrivent pas pour autant : ils restent datés.

## Chaque semaine

Quand le client ou l'utilisateur dit ce qui a été fait : passer les actions concernées en `fait` (avec `date_fait` et une `note` si utile) ou `bloque` (avec la raison) ; relancer `analyse.py controle` ; relancer `regard-collecte.cjs` si des pages ont changé ; ajouter une entrée au journal ; ajuster la roadmap des semaines suivantes si la capacité ou les résultats l'imposent ; réassembler. Ne jamais ressortir une recommandation déjà faite. Ne jamais marquer `fait` sur la seule foi d'un contrôle automatique : il affiche « Corrigé en ligne », la confirmation vient du client.

## Ton

La règle fondamentale (`redaction.md`). On parle comme un consultant qui a cliqué partout : « Un prospect, lui, fait la division. » Pas de score sur cet onglet, il ne pèse pas dans la note globale. La coque `reference-dashboard-organikk-co.html` ne contient pas l'Analyse : `assemble.py` l'ajoute ; la référence de cet onglet est le test du 21/10 cité plus haut. Contrôles : `slop.mjs` vert, `grep -c ', mais '` = 0, capture de l'onglet en 1440 px et 390 px. En 390 px, le tableau de la roadmap s'empile (une carte par semaine, `table.rm-table` dans `assemble.py`) : aucune colonne hors écran.
