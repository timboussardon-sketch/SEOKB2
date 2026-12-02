---
name: roadmap-audit
description: |
  Roadmap semaine par semaine à partir des recommandations d'un audit SEO. Lit les « À faire » des onglets (Indexation, Liens internes, Contenu, Vitesse, Données structurées, Mots-clés business, Résumé) et le relevé consultant (boutons, contradictions), les transforme en actions typées (correction, décision, hypothèse) avec impact, effort et dépendances dans `reco.json`, puis `roadmap.py` les range par semaine selon le temps du client et écrit `suivi.json`, affiché par l'onglet Analyse (`audit-complet-v2/analyse.py`). Ne rédige aucun onglet : il ordonne ce que les onglets ont déjà établi.

  TOUJOURS utiliser ce skill quand l'utilisateur dit : "/roadmap-audit", "roadmap semaine par semaine", "roadmap à partir des reco", "planifie les actions de l'audit", "qu'est-ce qu'on fait en semaine 1", "la roadmap de l'onglet Analyse", ou après la rédaction des onglets d'un audit complet (audit-complet-v2, phase 7), avant le rapport.
---

# roadmap-audit

Tim, 21/10/2026, devant la roadmap de l'onglet Analyse d'organikk.co : « c'est nul, on a pas un skill roadmap semaine par semaine en fonction des reco ? ». Les 4 lignes de priorités écrites à la main ne venaient de rien : aucun lien avec les « À faire » des 7 onglets, aucun ordre justifié, aucune action nommée.

Ce skill fait une seule chose : prendre les recommandations déjà écrites dans l'audit et les mettre dans l'ordre, semaine par semaine, avec la raison de l'ordre.

## Nouvelles missions business — priorité sur les valeurs historiques ci-dessous

Pour `business-v1`, lire `.seokb/base/wiki/methodes/opportunites-business.md`. Les actions et leur ordre viennent du contrat partagé. Capacité absente ou nulle : pas de calendrier ajouté. Aucun impact, effort ou délai par défaut ; aucune conversion automatique des points en heures. L’ancien planificateur est conservé uniquement pour les dossiers historiques.

```bash
python3 -B .claude/skills/roadmap-audit/roadmap.py --business DOSSIER/data/opportunites-business.json --output DOSSIER/suivi-business-v1.json --previous DOSSIER/suivi.json
```

Omettre `--previous` sans suivi existant. Le mode business conserve l’état historique complet et le journal, sans transférer automatiquement un accord à une nouvelle action. Le lien d’identifiants est explicite ; un état `fait` ancien doit être réconcilié avant nouvelle planification. L’assembleur reçoit le bundle déjà calculé et rend les moyens avec `integration.resources(bundle)` ; ne pas passer le nouveau JSON à `vue()` historique. Les dates explicites du contrat exigent source et capacité connue. Chaque nouvelle dépense ou action reste à valider.

## Fichiers

| Fichier | Rôle |
|---|---|
| `<audit>/reco.json` | les actions, tirées des onglets, écrites par le rédacteur (source) |
| `roadmap.py` (ce dossier) | le rangement par semaine, déterministe |
| `<audit>/suivi.json` | la sortie, lue par `audit-complet-v2/analyse.py` (onglet Analyse) |

```
python3 .claude/skills/roadmap-audit/roadmap.py <audit>/reco.json
python3 .claude/skills/audit-complet-v2/assemble.py <slug> <module-vues> <sortie.html>
```

`suivi.json` garde, action par action, `statut`, `date_fait`, `note`, `controle_resultat` et le journal : relancer le script ne perd rien de ce que le client a confirmé.

## Étape 1 : extraire les actions des onglets

Une action par ligne « À faire » des onglets et du Résumé, plus les actions du relevé consultant (boutons, formulaires, contradictions). Une recommandation qui dit deux choses donne deux actions.

Chaque action de `reco.json` :

| Champ | Valeur |
|---|---|
| `id` | lettre de l'onglet + numéro : C (consultant), I (indexation), L (liens), K (contenu), V (vitesse), S (données structurées), M (mesure), D (décision), H (hypothèse) |
| `onglet` | le nom de l'onglet d'où vient la recommandation |
| `type` | `correction` : on peut la faire tout de suite. `decision` : un arbitrage avant de toucher aux pages. `hypothese` : on ne sait pas, on dit comment on le saura |
| `titre` | la recommandation, dans les mots de l'onglet, avec les adresses en `<code>` |
| `attendu` | ce que le client verra quand c'est fait |
| `verification` | comment on le vérifie, et quand |
| `impact` | 3 : dans « À faire maintenant » du Résumé ou premier chantier du relevé consultant. 2 : « À faire » d'un onglet. 1 : l'onglet dit « pas urgent », « quand on touchera à », « une ligne » |
| `effort` | `petit` : moins d'une heure (un lien, une date, un titre). `moyen` : une demi-journée (réécrire une page, faire indexer, une image). `gros` : plusieurs jours, ou un développeur (redirections en masse, versions de langue) |
| `apres` | les ids à finir avant. Une correction qui applique une décision dépend de la décision. Une hypothèse dépend de la mesure qui la lira |
| `delai` | hypothèses : semaines d'attente après `apres` (28 jours de Search Console = 4) |
| `qui` | le consultant, le client, Développeur |
| `controle` | optionnel : `{url, statut, contient, absent}`, rejoué par `analyse.py controle`. Seulement sur du texte présent dans le HTML brut |

Un effort n'est pas une estimation en heures : c'est une classe. Pas de chiffre d'impact : la page du client ne montre ni score ni points.

Avant d'écrire une action, relever le code HTTP et la redirection de chaque adresse qu'elle vise (`curl -s -o /dev/null -w '%{http_code} %{redirect_url}'`, `Accept-Language: fr-FR` ; `regard/codes-http.txt` quand `audit-collecte` l'a produit). Les onglets ont une date, le site bouge après. Une adresse en 410 ou redirigée : l'action ne se planifie pas. Elle est retirée, ou devient une décision (« la page revient-elle ? »), et le journal de `suivi.json` dit laquelle et pourquoi. organikk.co, 21/10/2026 : `/methode/` et `/bootcamp/` répondaient 410 et `/systeme/` redirigeait vers `/systeme-seo/` trois semaines après les onglets ; quatre actions sont sorties, le menu Bootcamp est devenu la décision D7.

Ce qui ne devient pas une action : « ne rien faire », « les quatre autres pages n'appellent aucune correction », « baliser les FAQ n'apporterait rien ». Ces phrases restent dans leur onglet.

## Étape 2 : ranger (`roadmap.py`)

Règles, dans cet ordre :

1. Une action ne se place jamais avant la semaine qui suit la fin de ses `apres`.
2. Les décisions ne coûtent pas de temps de production. 4 au plus par semaine : au-delà, le client ne tranche plus.
3. Les corrections prêtes se rangent par impact décroissant, puis effort croissant, puis id. La semaine se remplit jusqu'au temps disponible : petit = 1, moyen = 2, gros = 4 points.
4. Une hypothèse se place `delai` semaines après ses `apres`, sans coût.
5. Le temps par semaine vient du client (`capacite.points_semaine`, et `capacite.texte` pour l'afficher). Sans lui : 4 points, et l'onglet dit « la roadmap suppose une demi-journée, et se recalcule quand tu me le donnes ».

Le script refuse une dépendance vers un id absent et une boucle.

## Étape 3 : relire la sortie

- Chaque action de la semaine 1 se fait sans rien attendre. Si une semaine 1 contient une correction qui dépend d'une décision, `apres` manque.
- Une hypothèse ne tombe pas avant que sa mesure existe.
- Un `gros` seul dans sa semaine, c'est normal. Deux `gros` la même semaine, c'est le temps du client qui est faux.
- Les titres de semaine (`priorite`, `validation`) sont optionnels : s'ils sont écrits, ils disent la priorité business de la semaine, pas la liste des actions. Le tableau liste déjà les actions.

## Chaque semaine

Quand le client dit ce qui a été fait : `statut` à `fait` ou `bloque` dans `suivi.json`, `analyse.py controle`, puis relancer `roadmap.py` si une action s'ajoute ou change de dépendance. Une action faite ne revient jamais. Le journal garde ce qu'on observe et ce qui change.

## Ce que ce skill n'est pas

- `seo-roadmap-pseo` : calendrier de production de pages à partir d'une liste de mots-clés, pour un prospect.
- `roadmap-prestation` : l'ordre des étapes d'une mission Organikk, du jour 0 à l'autonomie.

Ici on séquence les corrections d'un audit déjà écrit.

## Contrôles

`slop.mjs` vert sur ce fichier et sur `reco.json`. Capture de « La suite, ajustée chaque semaine » en 1440 px et en 390 px : en mobile le tableau s'empile, une carte par semaine, aucune colonne hors écran. `verificateur-livrable` sur `reco.json`, `suivi.json` et le dashboard.
