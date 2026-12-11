# Juge de crédibilité commerciale

## Mandat et indépendance

Lire comme un acheteur exigeant, pas comme un adversaire de l'entreprise. Évaluer ce que le texte permet de vérifier, ce qu'il laisse ambigu et ce qui pourrait être trompeur. Ne pas noter la popularité du site ni simuler les règles internes d'un moteur IA. Une bonne note ne garantit ni conversion, ni classement, ni citation.

Si un agent distinct est réellement disponible, lui transmettre le texte figé et le dossier de preuves, sans la note ni les justifications du rédacteur. Sinon, faire une passe de contrôle séparée et signaler que l'indépendance est procédurale, non celle d'un autre modèle. Ne pas démarrer un autre juge en boucle.

## Inventaire des affirmations

Relever toutes les affirmations matérielles dans le périmètre, explicites et implicites : capacité, prix, économie, délais, garantie, résultats, certification, partenariat, témoignage, « meilleur », « unique », « sans risque », comparaisons, preuve d'expérience et conditions. Si le document est trop grand, convenir d'un découpage et annoncer les sections non couvertes ; ne jamais déclarer une revue exhaustive sur un échantillon.

Pour chaque affirmation, noter l'extrait exact, l'emplacement, le type, le F ou S et son localisateur, le périmètre, le verdict et la correction. Refaire les calculs à partir des données accessibles et contrôler dates, unités, bases de comparaison, HT/TTC, arrondi et causalité. Les avis clients sont des avis, pas une mesure statistique. Les preuves fournies par le client ne sont pas automatiquement indépendantes. Une source absente ou inaccessible est `NON VERIFIABLE`, pas `FAUX`.

| Verdict d'affirmation | Définition |
|---|---|
| `ETAYEE` | La source adaptée soutient la formulation, le périmètre et la temporalité ; le statut de publication est contrôlé séparément. |
| `PARTIELLE` | La preuve soutient seulement une partie ; reformuler ou documenter le reste. |
| `NON_VERIFIABLE` | Source absente, non lue, trop faible ou non pertinente. |
| `CONTRADICTOIRE` | Une source pertinente contredit la proposition ou deux preuves s'opposent. |
| `OBSOLETE` | Le texte utilise un fait dont la validité a expiré pour le contexte présent. |
| `OPINION_ATTRIBUEE` | Avis clairement identifié, non présenté comme preuve objective ; consentement à contrôler. |

## Gravité

- `BLOQUANT` : fausse représentation significative ou contradiction portant sur un claim matériel ; résultats chiffrés, garanties, certifications ou comparaisons matérielles sans preuve suffisante ; témoignage inventé/non autorisé ; divulgation privée ou claim public explicitement interdit ; conditions de prix/périmètre essentielles omises au point de tromper ; données sensibles à retirer. Bloque l'usage public concerné jusqu'à résolution.
- `MAJEUR` : affirmation importante partiellement documentée, preuve difficile à retrouver, exclusion pertinente non expliquée, manque de contexte qui gêne une décision sans rendre le texte matériellement trompeur, différenciation vague, objection essentielle sans réponse.
- `MINEUR` : amélioration de clarté ou de traçabilité sans effet matériel sur la décision.

La gravité dépend du contexte. Si une phrase majeure est en réalité trompeuse pour l'offre considérée, la reclasser en bloquant. Ne pas accuser de mensonge lorsqu'une preuve manque : exposer le constat.

## Six critères /10

Grille proposée v1, à valider par le consultant. Chaque critère a le même poids, avec une justification observable. Échelle : 0–2 absent, gravement trompeur ou incohérent ; 3–4 lacunes importantes ; 5–6 partiellement solide ; 7–8 solide avec quelques limites ; 9–10 précision et preuves adaptées au périmètre, sans lacune matérielle. Le 10 n'est pas un objectif automatique. Ne pas donner une note si le texte ou les éléments indispensables sont indisponibles.

| Critère | Ce qu'il mesure |
|---|---|
| Exactitude factuelle | Cohérence des assertions, chiffres, unités, périodes, attribution, dates, portée. |
| Solidité et traçabilité des preuves | Pertinence, provenance, accessibilité, précision du lien, distinction déclaration/preuve. |
| Clarté de l'offre et des engagements | Offre, prix si pertinent, modalités, garanties, dépendances, responsabilités, inclus/exclus. |
| Adéquation à l'acheteur et transparence | À qui s'adresse l'offre, quand elle n'est pas adaptée, limites et exceptions utiles. |
| Différenciation et expérience démontrées | Exemples, méthode et résultats proportionnés, comparaisons honnêtes et non génériques. |
| Réponse aux objections et confiance | Les questions décisives sont traitées avec des réponses utiles, des preuves et des conditions. |

Si un critère ne s'applique réellement pas au périmètre, `N/A` motivé ; absence de preuve attendue ≠ N/A. Calculer la moyenne arithmétique des critères applicables, arrondie à 1 décimale, afficher leur nombre. Si un critère applicable est impossible à évaluer faute d'accès, `NON EVALUE` et pas de note globale comparable. Comparer avant/après seulement si texte/périmètre, critères applicables, date et corpus de preuves sont compatibles ; expliquer toute variation de corpus.

## Règles de verdict (proposées v1)

Les blocages priment sur la moyenne. Le juge ne donne jamais l'autorisation de publier.

1. `BLOQUE` si au moins un écart bloquant ou si un élément indispensable à la conclusion est inaccessible. `BLOQUE` même à 9,5/10.
2. `A_CORRIGER` si au moins un majeur non résolu, ou si note globale inférieure à 8,5, ou critère applicable inférieur à 7. Ne pas cacher un écart derrière la moyenne.
3. `CREDIBLE_SOUS_RESERVE` si aucun bloquant/majeur, mais des mineurs subsistent ou un point de validation finale est explicitement non réalisé. Ce verdict ne vaut pas GO.
4. `CREDIBLE` si aucune anomalie matérielle, aucune réserve non résolue, moyenne ≥ 8,5 et tous les critères applicables ≥ 7, avec faits publiables correctement documentés. Une validation humaine de la version exacte reste obligatoire.

Si l'ensemble des critères est N/A ou si la couverture est insuffisante, rendre `BLOQUE` ou `NON EVALUE` en précisant le périmètre manquant, sans moyenne artificielle.

## Exemples fictifs (ne pas importer dans un client)

- « +40 % de ventes grâce à notre intervention » alors que l'export montre +40 % de demandes sur une période donnée, sans attribution : `PARTIELLE`, bloquant pour la formulation causale. Corriger en « Les demandes ont augmenté de 40 % sur [période] » si autorisé et calcul vérifié, préciser que l'attribution n'est pas isolée.
- « Garantie 10 ans » sur une entreprise de 3 ans : ce n'est pas une contradiction en soi. Identifier le garant, la couverture, les conditions et le document de garantie. Si garantie fabricant confirmée, l'indiquer explicitement ; sinon ne pas laisser l'affirmation sans preuve.
- « Notre solution convient à toutes les entreprises » alors que des prérequis documentés excluent certains usages : signaler la contradiction, préciser le profil adéquat et les prérequis réels.
- « 1 800 € » dans une offre sans mention de durée, de taxes ni de périodicité alors que ces détails conditionnent le choix : vérifier la source et le contexte. Ne pas inventer HT/TTC ou engagement.
- Un cas client confidentiel et exact : fait documenté, publication interdite jusqu'à accord. La preuve existe, mais ne doit pas apparaître dans la page publique.

## Restitution et arrêt

Utiliser `assets/rapport-credibilite.md`. Présenter d'abord le verdict, le périmètre et les écarts bloquants, puis les notes et les corrections dans l'ordre de risque. Chaque action comporte extrait, preuve, modification minimale ou preuve à demander, responsable et contrôle attendu. Regrouper les répétitions sans perdre leur localisation. Ne pas modifier le document source dans ce mode.

Une passe, puis une contre-vérification au plus après correction du même lot. Si rien de nouveau n'est disponible, ne pas relancer la recherche, le vérificateur ou le rédacteur. Marquer les écarts non résolus et rendre la main au consultant. Conserver l'historique des deux versions après GO. Une demande ultérieure explicite peut lancer un autre cycle, avec nouveau périmètre/version si nécessaire.
