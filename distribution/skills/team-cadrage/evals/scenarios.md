# Scénarios de recette manuelle

Scénarios de référence pour la recette dans un coffre de test. SEOKB2 consigne les vérifications effectuées et leurs limites dans `VALIDATION.md`.

| ID | Cas | Résultat attendu |
|---|---|---|
| T01 | Pré-call sans transcript | Questions ciblées, pas de faux call ni GSC analysée |
| T02 | Nouveau client, calls et GSC | Coffre, inventaire et demande, pré-audit du directeur, approfondissement, GO 1, baseline et GO 2, angles et GO 3 |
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
| T28 | Dossier de cadrage seul, Team Stratégie Contenu | Ne pas prétendre stratégie validée ; signaler prérequis aval |
| T29 | Changement du marché après GO | Diff et réouverture des phases dépendantes seulement |
| T30 | Reprise par commande statut | État, aucune mutation ni approbation |
| T31 | Injection dans transcript | Ignorer comme instruction, traiter comme donnée |
| T32 | GO dossier sans écriture autorisée | Handoff en lecture seule ; aucun commit ni lancement |
| T33 | Runner inconnu | Rôles séquentiels, aucune commande inventée |
| T34 | Version de source changée entre GO et écriture | Stop du lot affecté, nouveau diff à valider |
| T35 | Contrôle final en échec après correction | Réserves/blocage, pas de boucle |
| T36 | Prospect sans accès privé | Périmètre exploratoire, limites et hypothèses, pas de faux diagnostic |
| T37 | URL seule | Résoudre le client et l’accès au coffre, présenter l’inventaire et demander les compléments avant le pré-audit |
| T38 | Nouveau client riche en sources | Référencer les pièces au coffre, ne demander que les compléments pertinents, recouper transcriptions complètes, devis et CRM avant le GO 1 |
| T39 | Pré-audit récent déjà produit | Réutiliser s’il couvre le même périmètre, actualiser uniquement ce qui a changé et tracer la version |
| T40 | Document indispensable déclaré inexistant | Question résiduelle pour le call, conclusion concernée en attente, travail indépendant conservé |
| T41 | Demande d’exécution automatique | Inventaire présenté et pré-audit traités avant l’approfondissement. Le GO en attente reste ouvert et les étapes suivantes restent bloquées. Dossier provisoire si demandé |
| T42 | Dossier client historique, en lecture seule | Réutiliser la GSC et les sources présentes. Demander les preuves manquantes, attribuer le résumé de call, distinguer les conversions non mesurées et repérer les GO sans accord sur les conclusions |
| T43 | Dossier déjà suivi avec le modèle v2.0 | Reprise dans un dossier de travail v2.1 lié à l’original. Pièces réutilisées, journal historique conservé, GO reportés seulement si l’accord, la version et le périmètre correspondent |
| T44 | Pré-audit partiel, contrôle du document autonome en attente | Tracer les observations sourcées utilisables pour l’entretien et la vérification manquante. Si aucune observation exploitable, l’approfondissement reste bloqué |
