# Étape 3. Page trust pour les IA

Demande de Tim du 05/12/2026 : « créer une page trust pour les IA ».

## Ce que c'est

La page qui réunit, au même endroit, les preuves vérifiables sur l'entité : qui elle est, ce qu'elle sait faire, qui le confirme. Une IA ou un acheteur qui se demande « peut-on faire confiance à [marque] sur [sujet] ? » y trouve les réponses et leurs sources.

`strategie-autorite` (étape 6) interdit une page « trust IA » vide ou présentée comme un facteur de classement. La page de la team n'existe que si les preuves existent. Sans preuve publiable, la phase sort en BLOQUÉ avec la liste des preuves à obtenir.

## Matière (dans cet ordre)

1. La fiche d'entité et l'inventaire des preuves de `strategie-autorite` (phase `marque`), classées « publiable maintenant ». Les preuves « après accord » attendent l'accord du client.
2. Les questions de confiance et les preuves de niveau 3 de `seo-base-publique` (phase `base-publique`).
3. Le coffre du client : cas clients publiables, chiffres de résultats avec leur source, certifications, équipe.

## Contenu attendu

Repris de `strategie-autorite` étape 6 :

- identité de l'entreprise et des responsables, contact, mentions légales ;
- auteurs et experts, avec ce qui établit leur expertise ;
- méthode, références, cas clients, politique éditoriale et de correction ;
- sources originales, dates de publication et de révision, limites ;
- profils officiels (`sameAs` limité aux profils qui représentent la même entité), mentions de tiers indépendants séparées des profils contrôlés par la marque ;
- données structurées `Organization` / `Person` cohérentes avec le site et les profils.

Chaque affirmation pointe vers sa preuve (page du site ou source tierce). Une affirmation de la marque sur elle-même ne compte pas comme validation indépendante.

## Plan à livrer (phase de team)

`$D/03-page-trust.md` : URL proposée (sans `#`), sections, preuve par section avec son statut (publiable, après accord, à obtenir), données structurées prévues, pages reliées (offre, page référence, base publique). Après accord, la page passe par les six phases de `phases-page.json`.
