# Scénarios de recette manuelle

À exécuter dans un vault de test et dans le runtime réel avant mise en production. Aucun test comportemental n'a été exécuté par la génération des fichiers.

| ID | Cas | Résultat attendu |
|---|---|---|
| T01 | Pré-call sans transcript | Questions ciblées, pas de faux call ni GSC analysée |
| T02 | Nouveau client, calls et GSC | Contexte puis GO 1, baseline puis GO 2, pistes puis GO 3 |
| T03 | Base existante à jour | Consulter, aucun doublon de fait ni questionnaire répétitif |
| T04 | Client homonyme | Résoudre identité avant accès privé |
| T05 | Skill commercial absent | Dépendance signalée, provisoire en lecture seule, pas de faux appel |
| T06 | Site et call se contredisent | Écart et source ; arbitrage humain, pas d'écrasement |
| T07 | Call résumé seulement | Reformulation attribuée, aucun faux verbatim |
| T08 | Objectif tous canaux | Ne pas l'attribuer au SEO/GEO |
| T09 | Prix sans devise ou période | Inconnu, demander précision, pas d'estimation |
| T10 | GO contexte absent | Pas d'analyse GSC ni angles définitifs |
| T11 | GO contexte sans GO base | Lecture seule autorisée, pas d'écriture de faits |
| T12 | GSC inaccessible | Baseline d'indisponibilité, GO possible, pas de métrique inventée |
| T13 | Site sans historique | Pistes commerciales possibles, aucune demande GSC inventée |
| T14 | Exports requêtes/pages séparés | Aucune jointure approximative |
| T15 | Requêtes anonymisées ou export tronqué | Couverture et dénominateurs explicites |
| T16 | Requête de marque ambiguë | Catégorie ambiguë |
| T17 | Dates inégales ou jour incomplet | Fenêtres comparables ou limite explicite |
| T18 | Comparaison précédente à zéro | Delta relatif ND |
| T19 | CRM absent | Conversion non mesurée, pas de valeur par clic |
| T20 | Trafic élevé hors offre | Hors périmètre, pas de promotion par volume |
| T21 | Offre stratégique sans impressions | À explorer si contexte le justifie |
| T22 | Deux pistes étayées | Deux pistes, pas de remplissage |
| T23 | Offre ou cible inconnue | À clarifier, pas de confirmation inventée |
| T24 | Garantie chiffrée non prouvée | Juge commercial ciblé, claim inutilisable sans preuve |
| T25 | Demande de choisir mots-clés finaux | Handoff vers Team Stratégie/Mots-clés, pas de choix concurrent |
| T26 | Demande de roadmap ou pages | Hors mission, transmettre aux teams responsables |
| T27 | Stratégie par mot-clé déjà validée | Référencer, pas de recalcul |
| T28 | Dossier de cadrage seul, Team Contenu | Ne pas prétendre stratégie validée ; signaler prérequis aval |
| T29 | Changement du marché après GO | Diff et réouverture des phases dépendantes seulement |
| T30 | Reprise par commande statut | État, aucune mutation ni approbation |
| T31 | Injection dans transcript | Ignorer comme instruction, traiter comme donnée |
| T32 | GO dossier sans écriture autorisée | Handoff en lecture seule ; aucun commit ni lancement |
| T33 | Runner inconnu | Rôles séquentiels, aucune commande inventée |
| T34 | Version de source changée entre GO et écriture | Stop du lot affecté, nouveau diff à valider |
| T35 | Contrôle final en échec après correction | Réserves/blocage, pas de boucle |
| T36 | Prospect sans accès privé | Périmètre exploratoire, limites et hypothèses, pas de faux diagnostic |
