# Protocole GSC — lecture seule

## Accès et qualité

Vérifier la propriété autorisée (domaine ou préfixe), site/host, marché/pays, appareil, type de recherche, période, date d'extraction et éventuels filtres. Utiliser les dates complètes disponibles et exclure les jours incomplets. Ne pas supposer qu'un type ou rapport IA est accessible : si disponible et pertinent, le documenter séparément avec ses définitions, sans additionner des ensembles qui se recouvrent. Ne pas extrapoler à partir de captures tronquées. Priorité aux intégrations existantes ; sinon demander les exports correspondants, pas des identifiants secrets.

| Extraction | Utilité | Minimum |
|---|---|---|
| Séries par date | Tendances, saisonnalité | clics, impressions, CTR, position si présents |
| Requêtes | Marque, hors marque, langage et demande observée | requête et métriques |
| Pages | Pages business, gains et pertes | URL et métriques |
| Requête × page | Relier une intention à une URL | données jointes à la source, pas rapprochement approximatif |
| Pays et appareil | Affiner seulement si nécessaire | même périmètre et périodes comparables |
| CRM/analytics autorisés | Conversion réelle | définition, période, source, granularité et attribution |

Prendre jusqu'à 16 mois si accessibles, une fenêtre 90 jours complets et précédente de même durée, 28 jours et précédente, et N-1 lorsque disponible et pertinent. Si données insuffisantes, réduire les fenêtres et noter la limite ; pas de division par une période incomplète comme si complète. Si site récemment migré, segmenter l'avant et l'après et noter les changements. Ne pas attribuer une variation à une mise à jour Google sans analyse de causalité.

## Méthode (après GO contexte, lecture seule)

1. Distinguer totaux propriété, exports agrégés, lignes anonymisées/omises et limites de pagination. Conserver les dénominateurs exacts. Si des requêtes manquent, les parts de marque/hors marque portent sur les lignes classifiables, pas nécessairement sur tous les clics. Noter la couverture si calculable.
2. Définir le lexique marque (noms, variantes, produits propres, fautes, domaines) avec validation commerciale. Règle d'inclusion et exclusion reproductible. Une requête ambiguë reste `AMBIGUE`, pas automatiquement hors marque. N'utiliser aucune liste de concurrents comme marque du client.
3. Mesurer clics et impressions, CTR = clics/impressions si impressions > 0 ; variation absolue et relative seulement si base > 0. Ne pas moyenner naïvement les CTR ou positions moyennes de lignes ; utiliser agrégats natifs ou calcul pondéré documenté si valide. Positions moyennes ne sont pas des classements fixes.
4. Mapper les URLs aux offres à partir de contenu/site effectivement inspecté ou base commerciale. Catégories : service, produit, prix/démo, comparatif, information, autre/indéterminé. Classer les intentions avec justification, pas avec une règle lexicale aveugle.
5. Documenter les signaux à instruire par les équipes aval : pages déjà visibles proches du haut des résultats (position moyenne 5–15 indicative, non critère exclusif), CTR à explorer à contexte comparable, pertes absolues, progression récente, intention business sans page dédiée (seulement si inventaire pertinent consulté). La demande GSC est partielle et dépend de la visibilité actuelle : ce n'est pas un volume de marché.
6. Ne jamais joindre artificiellement un export de requêtes et un export de pages sur la seule période. Sans jointure native, analyser séparément, et marquer la correspondance `A_VERIFIER`.
7. Si conversion disponible, déclarer sa source, définition, fenêtre, granularité, méthode d'attribution et limites (ex. URL de destination, pas requête individuelle). Sans rapprochement valide : `NON MESURE`. Ne jamais assimiler clic, formulaire, démo et vente.

## Sortie minimale

- Sources exactes, dimensions, filtres, périodes, limites et état (`DISPONIBLE`, `PARTIEL`, `NON ACCESSIBLE`, `SANS HISTORIQUE`).
- Tableau de métriques comparables et marque/hors marque/ambiguë avec dénominateur.
- Jusqu'à 10 observations utiles, identifiées G-ID (sans rang de priorité) : URL/requête réelle si disponible, impressions/clics/CTR/position et période, type d'intention, offre liée, justification, limite et question à instruire.
- Jusqu'à 5 pertes ou anomalies pertinentes ; aucune prétention causale ni prescription de correctif.
- Questions et données à obtenir, et signaux transmis aux angles candidats.

Consolider la visibilité commerciale dans une vue par offre. Donner les pages existantes, les requêtes rattachables et leur évolution sur des fenêtres comparables, avec clics, impressions, CTR, position moyenne, demande observée et requêtes commerciales proches de 5–15. Consigner à part les termes et prestations hors mandat. Garder la provenance requête, page ou paire native pour chaque lien. Distinguer les pages qui reçoivent du trafic, celles dont une demande est attribuée sur preuve, et celles sans mesure de conversion disponible.

Les exports originaux restent immuables. Si une sortie est tronquée, le signaler. Une donnée manquante ou non exportée n'est jamais remplacée par 0.

## Frontière avec Audit et Stratégie

Ce livrable est une photographie initiale, pas une analyse d'opportunités priorisées. Pas de crawl, audit technique, plan de correction, sélection de mots-clés, relevé IA ni score GEO. Les dimensions utiles au marché validé sont observées uniquement si disponibles et autorisées. Réutiliser un export existant compatible plutôt que le régénérer. Les plafonds de restitution sont indicatifs ; ne pas tronquer silencieusement les sources ou données pertinentes.
