# Schéma de la mémoire commerciale

## Emplacement et règles de coexistence

Respecter d'abord le dossier client et la convention du vault réellement présents. S'il existe déjà une base commerciale canonique, la compléter plutôt que créer une deuxième vérité. Sinon, proposer ce rangement relatif à la racine du vault (le slug doit être confirmé par l'identité du client) :

```text
raw/
  transcripts/                 # originaux existants, immuables
  data/                        # exports/documents existants, immuables
wiki/
  entities/                    # fiche client existante si présente
  sources/                     # notes sources existantes
  commercial/<slug>/
    base-commerciale.md       # synthèse des huit domaines, liens vers faits
    faits.md                   # registre canonique des assertions atomiques
    sources.md                 # index des pièces et localisateurs
    entretiens/YYYY-MM-DD-<sujet>.md
    juges/YYYY-MM-DD-<objet>-vNN.md
  index.md
  log.md
```

Dans un vault à client unique, la convention locale peut supprimer le sous-dossier slug si elle ne crée aucune ambiguïté. Un dossier inexistant ne justifie pas une migration. Ne jamais créer un dossier hors du vault sans accord. Utiliser des wikilinks Obsidian relatifs à la racine (`[[wiki/commercial/acme/faits#F-0001|F-0001]]`), et vérifier le lien sur disque. Les placeholders `<slug>` doivent être remplacés, pas laissés dans les livrables réels. Préserver les frontmatters et taxonomies du vault ; les modèles ajoutent `title`, `type`, `date`, `tags`, `client`, `version` comme proposition seulement.

## Hiérarchie : source → fait → synthèse → contenu

Une source S décrit une pièce originale. Un fait F exprime UNE proposition. La synthèse relie les F au contexte commercial, sans copier des chiffres divergents dans plusieurs notes. Les rapports d'entretien et de crédibilité référencent ces IDs. Une note source déjà existante est liée dans le registre plutôt que recopiée intégralement.

### Source (S-0001)

- ID stable, titre, type (transcript, page publique, CRM, contrat, export analytique, attestation, témoignage, document interne, autre).
- Client concerné, propriétaire/émetteur, date de la pièce (si inconnue : `NON DOCUMENTÉ`), date de consultation, chemin exact ou URL réellement ouverte, note source liée si elle existe.
- Localisateur : minute/ligne, page, section, ligne d'export, cellule, ou extrait bref identifiable. Si la source n'a pas été lue, marquer `NON ACCESSIBLE` et ne pas l'utiliser comme preuve.
- Accessibilité/confidentialité : `PUBLIC`, `INTERNE`, `RESTREINT` ; distinguer le droit de lire la pièce de celui d'en publier les détails.
- Version/hash si utile et disponible. Ne pas inventer de hash, de titre ni de date. Pour une page modifiable, conserver l'extrait et la date observée ; une copie brute ne peut être ajoutée qu'avec autorisation.

### Fait (F-0001)

ID stable par client. Utiliser la prochaine valeur libre, sans renuméroter les anciens. Une ligne commerciale peut demander plusieurs F (ex. montant, taxes, durée, conditions). Chaque F comporte :

| Champ | Règle |
|---|---|
| Assertion | Proposition courte, falsifiable quand possible ; mots exacts si objection ou citation |
| Domaine | `offre`, `cible`, `exclusion`, `resultat`, `objection`, `cas-client`, `difference`, `limite` |
| Portée | Offre, marché, segment, période, conditions, méthode et unités selon besoin |
| Nature | `FAIT`, `DECLARATION`, `OPINION`, `HYPOTHESE` |
| Preuve | `NON_DOCUMENTE`, `DECLARE`, `DOCUMENTE`, `CORROBORE`, `CONTRADICTOIRE`, `OBSOLETE` |
| Validation | `A_VALIDER`, `VALIDE`, `REJETE` ; décision, auteur et date si connue |
| Publication | `INTERNE`, `PUBLIC_AUTORISE`, `ANONYMISE_AUTORISE`, `INTERDIT`, `A_CONFIRMER` |
| Sources | ID S + localisateur précis ; plusieurs si nécessaire ; citer les pièces divergentes |
| Formulation publique | Version exacte permise, conditions, anonymisation ; vide si non autorisée |
| Cycle de vie | Date d'observation, date de revue prévue si utile, `remplace`/`remplace_par`, dépendances |

**Preuve ≠ validation ≠ publication.** Les trois axes sont indépendants :

- `DECLARE` : assertion rapportée, non étayée par une pièce adaptée (un verbatim du client prouve qu'il l'a dit, non que le résultat est vrai).
- `DOCUMENTE` : preuve primaire adaptée à l'assertion et consultée. Ex. tarif contractuel, export de mesure. Un site public documente le prix affiché à la date de lecture, pas le prix réellement payé.
- `CORROBORE` : plusieurs éléments réellement indépendants ou complémentaires confirment le même fait et son périmètre. Une répétition de la même déclaration n'est pas une corroboration.
- `CONTRADICTOIRE` : sources en désaccord, sans arbitrage suffisant.
- `OBSOLETE` : fait remplacé ou devenu inapplicable sur preuve d'un changement ; garder l'historique.
- `NON_DOCUMENTE` : pas de source probante disponible. Les questions manquantes peuvent rester dans la synthèse sans créer de faux faits.

Une hypothèse n'est jamais une affirmation publiable. Une opinion attribuée peut être publiable si consentie et explicitement présentée comme opinion. Une affirmation factuelle matérielle publique nécessite preuve adaptée (`DOCUMENTE` ou `CORROBORE`), validation et publication autorisée ; pour un témoignage, vérifier authenticité et consentement, attribuer le propos et ne pas en déduire un résultat général. Toute contradiction active exclut l'utilisation affirmative. Les données privées restent internes tant que l'autorisation de diffusion n'est pas établie. Une pièce publique peut être exploitée sous réserve du droit de citation, de la pertinence et des règles du projet, sans reproduire un contenu protégé inutilement.

## Règles métier par domaine

- Offre : montant, monnaie, HT/TTC si applicable, périodicité, durée, conditions, date de validité et livrables. Si le prix est sur devis, ne pas inventer de fourchette.
- Cible : acheteur vs utilisateur, déclencheur, situation, objectif, budget si confirmé, critères de choix, zones, offre associée. Distinguer ciblage souhaité et clientèle réellement observée.
- Exclusion : raison concrète, offre et contexte, formulation non dénigrante ; alternative uniquement si réellement adaptée et vérifiée. Pas d'exclusion fondée sur un attribut sensible ou non pertinent.
- Résultat : métrique, valeur initiale/finale, période, population/dénominateur, méthode et source, distinction corrélation/attribution, caractère atypique éventuel. Calculer seulement avec entrées vérifiées ; documenter formule et arrondi. Ne pas généraliser un cas.
- Objection : mots réellement prononcés, phase du parcours, contexte, source, réponse réelle et preuve ; fréquence seulement si corpus défini et comptage vérifiable. Une objection imaginée reste hypothèse.
- Cas client : contexte, problème, intervention, rôle réel de l'entreprise, période, résultat, facteurs externes, limites et droit d'utilisation du nom/logo/chiffres ; anonymisation approuvée si nécessaire.
- Différence : capacité ou choix de méthode précis, preuve. Une comparaison avec un concurrent requiert une source actuelle et un périmètre équivalent. Ne pas assimiler unicité et simple différenciation.
- Limite : inclus/exclus, dépendances, délais, garanties, conditions d'éligibilité, responsabilité respective. Une promesse de service ne doit pas être confondue avec une garantie de résultat.

## Conflits, mise à jour et dépendances

1. Comparer les faits candidats avec les faits existants : même proposition, nuance, changement réel ou contradiction. Réutiliser l'ID s'il s'agit d'une preuve supplémentaire du même fait ; créer un nouvel ID si la proposition change substantiellement.
2. Conserver les sources conflictuelles et indiquer ce qui les départagerait. Ne jamais décider sur la seule récence. Présenter les dates et périmètres au consultant.
3. Un changement confirmé (ex. nouveau tarif applicable au 1er janvier) peut rendre l'ancien fait obsolète pour l'avenir, mais pas faux pour le passé. Préserver période et liens.
4. Avant écriture : présenter les faits, statuts, fichiers et conséquences ; attendre validation explicite. La validation d'un lot n'autorise pas les faits retirés ou ajoutés après coup. Si une correction modifie un fait validé, rouvrir uniquement ce fait et les dépendances réellement touchées.
5. Après validation : écrire le lot, mettre à jour la synthèse et les liens de l'index/fiche entité, journaliser date, validateur, IDs, anciennes/nouvelles valeurs, fichiers et dépendances à revoir. Ne jamais publier ni pousser sur Git par défaut.
6. Fréquence de revue indicative : tarifs/offres lors de tout changement signalé et avant publication ; claims chiffrés lors de nouvelles mesures ; qualifications/garanties avant échéance ou publication ; objections/cas après chaque entretien pertinent. Pas de job automatique ni de délai inventé si la doctrine locale en prévoit un autre.

## Indicateurs de complétude

Indiquer 8 domaines sur 8 avec état `DOCUMENTE`, `PARTIEL` ou `NON DOCUMENTE`. Ne pas calculer un taux si le dénominateur est indéfini. Le nombre de domaines renseignés ne mesure ni la qualité ni la vérité. Les priorités sont : exactitude de l'offre, adéquation de la cible, preuves des claims importants et objections d'achat, puis enrichissement. Un élément non mesuré reste explicitement non mesuré.
