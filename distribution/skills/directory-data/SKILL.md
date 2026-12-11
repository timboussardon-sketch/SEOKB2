---
name: directory-data
description: >-
  Trouve, note et prépare les pages « directory » d'un site : des pages-index denses, adossées
  à une source publique citable, conçues pour ranker par densité et se faire citer par les
  moteurs de réponse. Deux modes. Mode LISTE : idées de directories, cinq filtres durs (source
  publique citable, manque réel dans la langue du marché, format extractible, assez de
  matière, audience = acheteurs du site), note sur /10, top classé ; si aucune idée ne passe,
  rien n'est proposé. Mode BUILD : données de seed vérifiées et gabarit index + pages filles,
  sur le pattern technique du site s'il existe. Édition élève du skill de directories de Tim.
  Déclencheurs : « directory data », « trouve des idées de directory », « note ces
  directories », « quelle directory créer », « construis la directory sur [sujet] ». Étape 5
  de la Team Stratégie Contenu (agent contenu-directories).
---

# Directory data : trouver, noter et préparer les directories d'un site

## Ce qu'est une directory

Une page-**index dense** adossée à une **source publique et citable**, avec des **pages filles** sourcées, conçue pour deux effets à la fois :

1. **Ranker** par densité sémantique et autorité thématique.
2. **Se faire citer** par les moteurs de réponse : réponse en tête, tableaux, affirmations atomiques, bloc Sources.

L'audience visée est l'acheteur du site. La page prouve l'expertise de l'entité en même temps qu'elle range. Exemples de formes : un document officiel traduit et découpé section par section, avec le verbatim et le lien vers la page source ; un journal daté d'événements relevés sur une source officielle (début, fin, durée).

---

## Mode LISTE : trouver et noter les meilleures directories

### Pipeline

1. **Cadrer l'axe** : les offres et les questions des acheteurs (dans la Team Stratégie Contenu : `01-mots-cles-questions.md` et le registre d'études).
2. **Générer largement** : 10 à 20 idées candidates, sans autocensure.
3. **Passer les 5 filtres durs** : une idée ne survit que si elle coche les cinq.
4. **Noter les survivantes sur /10.**
5. **Sortir le top classé** et la recommandation de laquelle construire en premier.

### Les 5 filtres durs (tout ou rien)

| # | Filtre | Élimine si… |
|---|---|---|
| 1 | **Source publique et citable** | la donnée devrait être inventée, estimée, ou vient d'une source secondaire non vérifiable. La source est officielle ou primaire (administration, loi, documentation officielle, document public) et relevable. Sa licence permet la réutilisation, son `robots.txt` et ses conditions d'utilisation acceptent la lecture. |
| 2 | **Manque réel dans la langue du marché** | une référence sérieuse existe déjà dans cette langue, ou l'idée double une page que le site a déjà. |
| 3 | **Format extractible** | le sujet ne se met pas en réponse courte + tableau + affirmations atomiques : non citable par les IA. |
| 4 | **Assez de matière** | il n'y a pas de quoi remplir de vraies pages filles (le corpus doit être remplissable, même si le seed démarre mince). |
| 5 | **Audience = acheteurs du site** | le sujet ne parle pas aux acheteurs, ou ne prouve pas l'expertise de l'entité. |

Jamais une source d'un concurrent du client.

### Notation /10 (déterministe)

- **Demande (0–4)** : à quel point la recherche est réelle et récurrente chez les acheteurs. Un volume ne s'affiche que s'il vient d'un export de l'utilisateur (Keyword Planner, Search Console), sinon « non mesuré ».
- **Différenciation (0–3)** : ampleur du manque dans la langue du marché + force de l'angle (durée exacte, verbatim traduit, attribut expliqué…).
- **Conversion (0–3)** : proximité avec l'acheteur du site + preuve d'expertise.
- **Frein de fraîcheur (−0 à −2)** : retirer des points si la valeur décroît sans mise à jour **et** qu'aucun plan de maintenance (rappel, relevé périodique) n'existe. Un dossier historique figé ne perd rien ; un journal vivant non tenu perd 2.

**Total = Demande + Différenciation + Conversion − Frein.**

### Sortie attendue

Un tableau classé :

| Directory | URL proposée (sans `#`) | Source et licence | Note /10 |
|---|---|---|---|

Puis, par idée retenue, 3 à 4 lignes : demande, différenciation, conversion, frein. Terminer par la recommandation : laquelle construire en premier (meilleur rapport valeur/effort).

> **Règle absolue.** Trouver les meilleures. Si aucune idée ne passe les 5 filtres, ne rien proposer : dire qu'aucune ne tient. Ne jamais lister une idée dont la source oblige à inventer.

---

## Mode BUILD : préparer une directory choisie

Le BUILD commence après l'accord de l'utilisateur sur le top classé.

### Si le site a un dépôt de code accessible

Repérer le pattern déjà en place pour les pages de liste (fichier de données, page index, gabarit des pages filles, sitemap) et le cloner. Ne rien réinventer, ne pas écrire une page à la main par entrée. Structure type :

- un fichier de données typé : constantes de source (URL, version ou date de relevé), regroupement (thème, chapitre, famille) avec libellé et description, entrées vérifiées, fonctions `publiees()`, `parSlug()`, `voisins()` (maillage dans le même thème). Quand l'effet n'est pas certain, un champ `certitude` (`confirmé` / `documenté` / `hypothèse`) : jamais une hypothèse présentée comme un fait ;
- une page index : fil d'Ariane, H1, date de relevé, réponse en tête, carte d'identité de la source, sections groupées (listes ou tableaux), « La méthode », « Sources », lien vers une autre directory et vers la page de contact ;
- un gabarit unique des pages filles, générées depuis les entrées publiées : fil d'Ariane, H1, réponse en tête, détail, voisins, « Sources » ;
- l'index et les pages filles ajoutés au sitemap.

Montrer le rendu en local à l'utilisateur. Aucune mise en ligne par l'agent.

### Sans dépôt de code

Livrer les données vérifiées (CSV ou JSON, une ligne par entrée avec sa source et sa date de relevé, licence en tête) et le gabarit de page en Markdown. L'intégration reste à l'utilisateur.

### Règles de contenu (non négociables)

- **Jamais inventer** une donnée, une source, un chiffre, une date. Seed = entrées vérifiées uniquement.
- **Source primaire d'abord** : officielle ou publique. Les sources secondaires seulement en vérification.
- **Datation honnête** : dater au mois si le jour n'est pas prouvable.
- **Bloc Sources obligatoire**, liens `target="_blank" rel="noopener nofollow"`.
- **Maillage croisé** entre directories quand le sujet recoupe.
- **Ton factuel dans la voix de la marque, y compris dans les champs de données** (résumés, causes, descriptions de famille). Jargon anglais traduit, termes techniques expliqués à la première occurrence. Passer `ton-de-voix` (ou le fichier de voix de la marque) et `redaction-anti-ia` sur toute la copie avant de livrer. Une citation verbatim d'une source officielle reste telle quelle.
- **Jamais de `#` dans une URL**, aucun sommaire en ancres.

### Skills en appui

`seo-page-statistiques` (formats citables, réponse en tête), `seo-entites-vectorielles` (densité), `seo-cluster-aeo` (architecture), `seo-page-etude-originale` (données propriétaires), `ton-de-voix` (voix).

---

## Rappel de doctrine

Une directory ne vaut que par sa **source** et sa **fidélité**. Le seed peut démarrer mince : ce qui compte, c'est que chaque ligne tienne face à sa source, et que le corpus soit remplissable. Une directory sans source citable, ou dont la valeur repose sur une donnée inventée, ne se construit pas : elle ne passe même pas le mode LISTE.
