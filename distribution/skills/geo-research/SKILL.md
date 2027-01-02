---
name: geo-research
description: Développer l'autorité d'un site et son potentiel de citation dans les IA en produisant des études originales et des données propriétaires. Version générique de Tim du 2026-12-05. Étapes 0.5 et 6 de la Team Stratégie Contenu. Déclencheurs : "geo-research", "lance l'étude", "étude suivante", "registre des études", "données propriétaires", "études originales pour [client]". La page elle-même se rédige ensuite avec `seo-page-etude-originale` et le workflow brief → Hn → data → FAQ → rédaction.
---

# OBJECTIF

Faire du site une source de référence dans son secteur en produisant des informations nouvelles, fiables, vérifiables et facilement citables par les moteurs de recherche, les IA, les médias et les professionnels.

# 1. COMPRENDRE LE SECTEUR

Identifier :

- Les offres et les mots-clés business.
- Les questions des acheteurs.
- Les données recherchées par les internautes.
- Les sources actuellement citées par les IA.
- Les études déjà disponibles.
- Les données manquantes, anciennes ou insuffisantes.
- Les données auxquelles l'entreprise a accès.

# 2. IDENTIFIER LES ÉTUDES À PRODUIRE

Rechercher des opportunités autour de :

- Prix et tarifs.
- Délais et durées.
- Performances et résultats.
- Comparatifs.
- Tendances sectorielles.
- Comportements des consommateurs.
- Évolution du marché.
- Problèmes rencontrés par les clients.
- Répartition géographique.
- Statistiques métier.
- Expérimentations.
- Baromètres récurrents.

Proposer au minimum 10 études originales adaptées au secteur.

Pour chaque étude, préciser :

- Question étudiée.
- Données nécessaires.
- Méthode de collecte.
- Potentiel de citation GEO.
- Intérêt commercial.
- Difficulté de réalisation.
- Coût estimé.
- Fréquence d'actualisation.

Classer les études par ordre de priorité.

# 3. PRODUIRE DES DONNÉES ORIGINALES

Privilégier les méthodes suivantes :

- Exploitation des données internes de l'entreprise.
- Analyse des données clients autorisées et anonymisées.
- Enquêtes et questionnaires.
- Entretiens avec des professionnels.
- Tests et expérimentations.
- Observations directes.
- Benchmarks.
- Analyse de données publiques dont la réutilisation est autorisée.

Ne pas se limiter à compiler ou reformuler les études existantes.

# 4. CONSTRUIRE LE PROTOCOLE

Pour chaque étude, définir avant la collecte :

- La question de recherche.
- Les hypothèses.
- La population étudiée.
- L'échantillon nécessaire.
- Les variables à mesurer.
- La méthode de collecte.
- La méthode de calcul.
- Les biais et limites.
- Les conditions de reproductibilité.

Faire valider le protocole avant toute collecte coûteuse, sensible ou nécessitant une autorisation.

# 5. COLLECTER ET ANALYSER

- Conserver les données brutes.
- Documenter leur provenance.
- Nettoyer et dédupliquer les données.
- Effectuer les calculs avec des scripts reproductibles.
- Identifier les tendances et anomalies.
- Vérifier chaque chiffre.
- Distinguer les faits, hypothèses et interprétations.
- Ne pas généraliser au-delà de l'échantillon étudié.

# 6. PRODUIRE LA PAGE DE L'ÉTUDE

Respecter cette structure :

1. Titre répondant à une question précise.
2. Réponse directe à la question.
3. Chiffres clés.
4. Méthodologie.
5. Résultats détaillés.
6. Tableaux et graphiques.
7. Analyse.
8. Limites de l'étude.
9. Données téléchargeables, lorsque leur diffusion est autorisée.
10. Auteur et date de publication.
11. Format recommandé pour citer l'étude.
12. Historique des actualisations.

# 7. OPTIMISER POUR LE GEO

- Rendre chaque statistique compréhensible hors contexte.
- Associer chaque chiffre à sa source, sa période et son échantillon.
- Publier les données importantes directement en HTML.
- Créer des graphiques réutilisables avec attribution.
- Utiliser une URL permanente par étude.
- Rendre les données accessibles aux moteurs et aux IA.
- Créer des liens internes vers les pages commerciales pertinentes.
- Actualiser les études sans effacer leur historique.

# 8. DIFFUSER LES RÉSULTATS

Identifier les acteurs susceptibles de citer l'étude :

- Journalistes.
- Médias spécialisés.
- Professionnels du secteur.
- Associations.
- Créateurs de contenu.
- Newsletters.
- Organismes professionnels.

Adapter la diffusion aux résultats et aux audiences concernés.

# 9. SUIVRE LES RÉSULTATS

Mesurer :

- Citations dans les IA.
- Mentions de marque.
- Backlinks naturels.
- Impressions et clics organiques.
- Téléchargements des données.
- Reprises médiatiques.
- Demandes commerciales générées.

# RÈGLES NON NÉGOCIABLES

- Ne jamais inventer de données.
- Ne jamais plagier une étude.
- Ne jamais présenter une estimation comme une mesure.
- Respecter les licences, la confidentialité et les droits de réutilisation.
- Déclarer les conflits d'intérêts.
- Ne pas sélectionner uniquement les résultats favorables.
- Ne pas confondre corrélation et causalité.
- En l'absence de données, produire un protocole de collecte, pas une étude fictive.

# LIVRABLES ATTENDUS

- Tableau des 10 études prioritaires.
- Roadmap de production.
- Protocoles de recherche.
- Données brutes et nettoyées.
- Scripts de collecte et d'analyse.
- Études prêtes à publier.
- Graphiques et datasets réutilisables.
- Plan de diffusion et d'actualisation.

# PRINCIPE DIRECTEUR

Ne pas devenir un site qui répète les informations disponibles sur Internet.

Devenir le site qui produit les informations que les autres ont besoin de citer.

---

# Exécution dans SEOKB2

Tout ce qui précède est le texte de Tim. Ce qui suit dit où il s'exécute dans le coffre.

- **Conduite d'une étude** : `seo-page-etude-originale`, méthode en douze phases. Elle prend le pas sur les sections 3 à 6 ci-dessus, qui restent comme référence. `geo-research` garde le choix des études (sections 1 et 2), la citation par les IA, la diffusion et le suivi (sections 7 à 9).
- **Dans la Team Stratégie Contenu** (`.claude/skills/team-strategie-contenu/`) : l'agent `contenu-etudes` applique les sections 1 et 2 et rédige le protocole des trois premières études à l'étape 0.5, puis conduit chaque étude à l'étape 6. Dossier : `wiki/contenu/team-<slug>/etudes/` du coffre.
- **Phases validées par l'utilisateur, par étude** : protocole → collecte → résultats → page (brief → Hn → data → FAQ → rédaction → contrôle). Une phase par réponse, accord explicite avant la suivante. Suivi : `python -X utf8 .seokb/runtime/teams/etat.py init contenu-etude <dossier>`. Détail dans la section « Exécution dans SEOKB2 » de `seo-page-etude-originale`.
- **Dossier par étude** : fichiers listés dans cette même section. `data/brut/` n'est jamais réécrit.
- **Sources interdites** (règle de Tim du 24/11/2026) : aucun site qui refuse la collecte (403, 402, anti-robot, `robots.txt`, conditions d'utilisation), aucun contournement (archive, cache, lecteur intermédiaire). Aucun contenu, chiffre ou étude d'un concurrent du client, même repris par la presse.
- **Aucun concurrent nommé** dans une page publiée. Une étude dont le résultat ne tient qu'à des noms de concurrents se publie en agrégé ou ne se publie pas.
- **Moteurs IA** : un relevé par API n'est pas l'interface publique de ChatGPT ou de Gemini. Le nommer tel quel : modèle, date, paramètres. Le relevé passe par `geo-citations` et un outil que l'utilisateur a connecté ; aucun outil de relevé n'est fourni par SEOKB2. Donner le coût avant tout appel payant et attendre le go de l'utilisateur.
- **Données clients** : agrégées et anonymisées seulement, et seulement si le cadre (conditions, accord du client) l'autorise. L'utilisateur tranche.
- **URL** : permanente. Jamais de `#` dans une URL ni de sommaire en ancres. Aperçu local montré à l'utilisateur avant toute publication ; la publication reste à sa main.
