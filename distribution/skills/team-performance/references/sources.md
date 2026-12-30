# Contrat des sources du registre Performance

Le consultant dépose les exports dans le répertoire privé `inputs/` du projet enregistré par `init`. L’analyse interroge la période civile de `config.timezone`. Elle conserve les entrées et leurs métadonnées avec chaque édition. Pour remonter à une observation, ouvrir le fichier `entrees.json` de la même édition puis la source et le numéro indiqués. Par exemple, `analytics#rows/2` désigne la deuxième ligne du tableau `sources.analytics.rows`.

## Charger un mois

Le fichier `inputs/2024-02.json` accepte cette forme. Les URL et chiffres de cet exemple sont fictifs.

```json
{
  "sources": {
    "cms": {
      "from": "2024-02-01", "through": "2024-02-29", "updated_at": "2024-03-01",
      "scope": "exemple.test", "access": "export CMS", "rows": [
        {"url":"https://exemple.test/offre","version":"v3","status":200,
         "content":"<h1>Location à la journée</h1><p>Le pied est inclus.</p>",
         "role":"commercial","intent":"Comparer le prix de la location",
         "next_action":"Demander un devis","measured_version":"v3",
         "editorial_review":{"version":"v3","evidence":"Le pied est inclus.",
           "assessment":"Le lecteur sait quel accessoire est compris.","preserve":"Le pied est inclus."}}
      ]
    },
    "analytics": {
      "from":"2024-02-01","through":"2024-02-29","updated_at":"2024-03-01",
      "scope":"exemple.test","cohort":"première entrée organique, France, visiteurs éligibles",
      "rows":[{"date":"2024-02-08","url":"https://exemple.test/offre","eligible":18,"visits":18,
               "events":2,"segment":"France · organique","channel":"organic","country":"FR","device":"mobile"}]
    },
    "crm": {
      "from":"2024-02-01","through":"2024-02-29","updated_at":"2024-03-31","exhaustive":true,
      "scope":"exemple.test","cohort":"première entrée organique, France, visiteurs éligibles",
      "rows":[{"lead_id":"id-pseudonyme-17","entry_date":"2024-02-08","entry_url":"https://exemple.test/offre",
               "submitted_at":"2024-02-10","status":"qualified","qualified_at":"2024-02-14",
               "segment":"France · organique","form_id":"devis",
               "assists":[{"url":"https://exemple.test/guide","date":"2024-02-09"}]}]
    }
  },
  "findings": [],
  "events": []
}
```

Les clés `from` et `through` indiquent des **jours inclus effectivement couverts**. Une capture du seul 18 février déclare le 18 aux deux bornes. Un export agrégé portant sur tout février peut déclarer le 1er et le 29. Conserver les champs `scope`, `filters`, `units`, `access`, `updated_at`, `limits` et `timezone` pour que le consultant puisse reproduire la lecture. `partial: true`, `missing_days` ou `error` signalent une extraction interrompue ou comportant une lacune. Une source attendue dans `expected_sources` reste ouverte tant que sa période est incomplète. Les jours de publication des plateformes et leurs délais de consolidation sont propres à chaque service.

Déclarer le domaine dans `domain` et les hôtes supplémentaires autorisés dans `domains`. Chaque URL d’inventaire, d’entrée et d’assistance doit relever du périmètre. Conserver une URL par variante fonctionnelle, langue ou produit. Un fragment est retiré de la clé de page. La casse du chemin, les paramètres et les variantes avec ou sans barre finale restent distincts. Les rapprochements de contenu partagent éventuellement un `logical_id` documenté.

Saisir les mesures sous forme de nombres finis positifs ou nuls. Écrire `0` pour un zéro réellement mesuré, `null` pour une valeur inconnue. Les lignes de mesure doivent représenter des groupes disjoints. Écarter notamment le cumul d’une ligne « tous appareils » et de ses lignes par appareil. Les lignes exactement dupliquées et les `event_id` déjà rencontrés dans une même source sont écartés et signalés. Une même observation exportée sous deux libellés différents demande une réconciliation avant import.

## Colonnes par source

| Source | Champs des lignes et usages | Contrôles et limites |
|---|---|---|
| `cms` | `url`, `status` HTTP, `target_url` si redirection, `version`, `content`, `date` de capture si connue. `role`, `offer`, `audience`, `intent`, `buying_stage`, `next_action`, `language`, `brief`, `goal`, `goal_origin`, `logical_id` décrivent la fonction de la page. `editorial_review` associe version, extrait exact, appréciation et passage à préserver. | Préférer la version en ligne à la date observée. La présence du texte sert au contrôle de structure. Une relecture exige un extrait retrouvable et une appréciation sur la version effectivement servie. Ajouter `editorial_review.reviewed_month` au format AAAA-MM pour dater un nouvel examen. Une alerte, une meilleure contribution ou la rotation d’échantillon déclenche une relecture avec attestation renouvelée. Une promesse, une objection ou une preuve à vérifier retourne au pilote. |
| `sitemap` | Une ligne par `url`, avec `date` si relevée. | La présence dans le sitemap contribue à l’inventaire. Vérifier la réponse HTTP avant de conclure à l’accessibilité ou à l’indexation. |
| `versions` | `url`, `version`, `content`, `date` de capture. Mêmes champs descriptifs que CMS. Ajouter `measured_version` uniquement si la version exposée à la cohorte est connue. | L’analyse retient les observations datées pour la version du cycle. Des déploiements multiples au cours du mois appellent une fenêtre segmentée. Conserver l’historique brut et signaler les changements concomitants. |
| `strategy` | `url`, offre, public, brief, intention, rôle, action attendue, `goal: {"metric":"rate","target":0.08}`, `goal_origin`. | Le KPI et sa cible viennent du brief daté. Un guide peut suivre `onward_rate`, un formulaire `completion_rate`, un comparatif `assists`. Les cibles de taux s’expriment entre 0 et 1. Un objectif reconstitué porte son origine. |
| `gsc` et `bing` | `url`, `date`, `clicks`, `impressions`, `position`. Ajouter `query`, `brand`, `device`, `country` selon le grain. Le format API tabulaire `dimensions:["date","page"]`, `rows:[{"keys":["2024-02-08","https://exemple.test/offre"],"clicks":2,"impressions":18,"position":4}]` est également accepté. | CTR = clics / impressions. La position est pondérée par les impressions. L’absence de requête ou de marque reste « inconnu ». Les données agrégées par page peuvent dépasser la somme visible par requête. Bing se lit séparément. |
| `geo` | `url` de destination observée, `date`, `mentions`, `citations`. Conserver nom du moteur, panel de prompts, pays, langue, période et protocole dans les métadonnées. | Les comptages portent uniquement sur les réponses du panel. La fréquence exige un dénominateur documenté. Une absence de mesure n’établit aucune absence de citation. |
| `analytics` | `url`, `date`, `visits`, `eligible`, `onward`, `events` pour les envois de formulaire, `form_starts`, `completions`, `segment`, `country`, `device`, `channel`. Renseigner `consent_change` ou `tracking_change` dans les métadonnées en cas de changement. | Compter un visiteur éligible une fois dans la cohorte d’entrée, même s’il revient plusieurs jours. Documenter l’événement et le rôle du dénominateur. Plusieurs événements peuvent appartenir au même prospect CRM. |
| `crm` | `lead_id` pseudonyme stable, `entry_url`, `entry_date`, `submitted_at`, `status` parmi `pending`, `qualified`, `rejected`, `opportunity`, `won`, `lost`. `status_at` ou `qualified_at` date le statut. Utiliser `form_id`, `segment`, `assists`, `revenue`, `currency` si disponibles. | Une demande compte une fois par prospect pseudonymisé dans la cohorte traitée. Deux entrées concurrentes indépartageables alimentent le total projet et le contrôle qualité. Les assistances sont dédupliquées par page et prospect qualifié. Pour un revenu agrégé, fournir le montant et une monnaie commune aux ventes gagnées. |
| `sessions` et `formulaires` | Lus par le croisement IA, hors de la revue des pages. Champs et règles dans [croisement-ia.md](croisement-ia.md). | Pseudonymes seulement. Un seul grain par mois pour les sessions. |
| `behavior` | `url`, `date`, `cta_views`, `cta_clicks`, `errors`, `abandons`, éventuellement `event_id`. | Une erreur observée motive une reproduction. Décrire l’unité, le CTA, sa version et le périmètre. Le quotient clics/expositions décrit des événements et peut dépasser un clic par exposition. Le pilote examine les causes et les autres changements possibles. |
| `deployments` | `url`, `date`, `version`, `evidence` pointant vers la recette ou le relevé en ligne. | La page conserve la référence au déploiement. Pour mettre à jour un dossier accepté, renseigner également l’événement `deployed` avec son identifiant et sa portée. |

Les traits de pattern utilisent `traits: {"prix_avant_cta":true}`, avec `false` pour une absence observée et `null` pour l’inconnu. Compléter `measured_version`, `role`, `offer`, `audience`, `age_band` et `context`. Les segments de qualification du CRM et les segments de visiteurs éligibles d’Analytics doivent partager leurs libellés. La comparaison documente les exclusions, les médianes, les cas contraires et le résultat après retrait de la page dominante.

### Attribution et délais

`attribution_days` limite le délai entre l’entrée et la demande. `qualification_days` reporte le bilan commercial jusqu’à la fin du mois augmentée de ce délai. Le jour de calcul **et la fraîcheur du CRM** doivent avoir atteint cette échéance, avec une période complète et des statuts résolus. Les ventes et opportunités doivent être attribuées en amont selon le modèle documenté. `qualified`, `opportunity` et `won` alimentent le volume qualifié selon le dernier état retenu.

Pour calculer `rate`, les sources CRM et Analytics portent la même `cohort`, les mêmes dates couvertes et les mêmes métadonnées de périmètre, de canal, de filtres et de fuseau. Déclarer `crm.exhaustive: true` seulement si toutes les demandes de cette cohorte figurent dans l’export. La configuration peut fixer l’identifiant de référence dans `conversion_definitions.cohort`. Sans ces éléments, les volumes observés restent lisibles et le taux attend le rapprochement. Une assistance horodatée est contrôlée dans la fenêtre allant de l’entrée à la soumission. Une simple URL atteste l’assistance déclarée par le fournisseur avec une date inconnue. Ne jamais sommer les assistances de différentes pages pour calculer le nombre de ventes.

### Constats, actions et preuves

Dans une ligne CMS, `issues` accepte par exemple `[{"code":"confirmation","component":"form-devis","confirmed":true,"evidence":"Recette du 8 février, confirmation absente sur les cinq essais."}]`. Un composant partagé exige un défaut reproduit et attesté. Les autres observations gardent un dossier par URL.

`findings` fournit les décisions préparées par le pilote. Chaque ligne nomme `key`, `urls`, `fact`, `proof`, `action`, `preserve`, `owner`, `hours`, `kind`, `acceptance`, `rollback`, `expected_version`, `objective` et `next_check`. `objective` comprend le nom du KPI, sa référence `baseline`, sa cible `target` et `direction` (`min` si la cible est un minimum à atteindre, `max` si c’est un plafond). Employer les catégories `incident`, `mesure`, `optimisation`, `maillage`, `redaction`, `distribution`, `acquisition`, `experience`, `production`. Ajouter les dépendances par clé ou ID et les indications de transmission dans `handoff`. Le consultant peut fournir le fait, une hypothèse, les alternatives, un contrôle discriminant et les limites dans des champs distincts.

Donner un titre court dans `title`. Si une action comporte plusieurs opérations à exécuter dans un ordre précis, renseigner `steps` avec une liste ordonnée de consignes. Par exemple, `["Tester la demande sur téléphone.", "Vérifier le message de confirmation dans la boîte de réception."]`. L’ajout ou la modification de ces étapes change la portée du mandat. Les entrées sans ce champ gardent leur empreinte et les vues utilisent la consigne de travail enregistrée. Lors d’un suivi après déploiement, les vues reprennent la mesure datée et la nouvelle tâche de contrôle.

Un élément d’`events` conserve `id`, `scope`, `date`, `evidence` et `type`. Les types sont `accepted`, `deferred` avec `until: "AAAA-MM"`, `deployed` avec `version`, et `measured` avec `version`, `value`, `metric`, `comparable`, `confounders` et `guardrail_breached` si connu. Lire le `scope` dans le ticket de la dernière édition. L’empreinte rattache un accord à l’intervention précise.

## Brancher des fichiers séparés ou Search Console

Le projet peut lire un fichier par source sous `inputs/`. Chaque `path` accepte `{month}`. Les métadonnées des CSV se trouvent dans un fichier voisin portant le même nom et le suffixe `.meta.json`, par exemple `analytics/2024-02.meta.json`. Un CSV doit porter son en-tête et utiliser une virgule comme séparateur. La conversion de type accepte `int`, `float`, `json`, `str`. Les fichiers JSON portent directement les métadonnées et leur tableau `rows`.

```json
{
  "imports": {
    "analytics": {"path":"analytics/{month}.csv","columns":{"eligible":"int","visits":"int","events":"int","onward":"int"}},
    "crm": {"path":"crm/{month}.json"},
    "cms": {"path":"technique/{month}.json","format":"technique"}
  }
}
```

L’adaptateur Technique lit la date du passage, les URL, les statuts, les destinations et les titres du fichier de collecte. Ce snapshot peut être complété par `versions` et `strategy`. Chaque adaptateur en erreur laisse une trace et les autres sources sont traitées.

La configuration optionnelle ci-dessous lit Search Console avec un compte de service déjà autorisé en lecture sur la propriété. Utiliser un chemin privé existant dans le projet réel. La démonstration repose entièrement sur les imports fictifs.

```json
{
  "imports": {"gsc":{"path":"gsc/{month}.json"}},
  "gsc_api":{"enabled":true,"property":"sc-domain:exemple.test","credential_file":"/chemin/prive/compte-lecture.json"}
}
```

Le connecteur vérifie la dernière date observée, pagine les résultats et conserve la dernière extraction réussie lorsqu’une requête échoue. L’horloge et le nombre de jours depuis la clôture ne prouvent pas la disponibilité des dernières données. Les exports Bing, GEO, Analytics, CRM et comportementaux sont fournis en lecture locale par leur propriétaire.

### Résultat propre au rôle d’une page

`page_role_results` est une liste facultative de relevés mensuels, une ligne par URL. Fournir `url`, `role`, `metric` (libellé humain), `unit`, `value` (nombre observé ou null), `status` (statut de la source), `source` (producteur), `scope` (canaux, population et portée d’attribution), `from`, `through` et `evidence`. Les dates ISO couvrent la fenêtre effectivement observée dans le mois. Renseigner `limit` pour les exclusions ou les données manquantes. Un zéro mesuré reste un zéro. Une mesure tous canaux conserve cette portée dans le registre, la synthèse et la roadmap. Une mesure de navigation n’atteste pas une conversion.

Exemple fictif pour une page d’orientation, avec huit passages mesurés.

```json
{"url":"https://exemple.test/accueil","role":"Orientation","metric":"Clics vers une offre","unit":"clics","value":8,"status":"Liens identifiés","source":"Suivi des liens","scope":"Tous canaux, destinations identifiées","from":"2024-05-01","through":"2024-05-15","evidence":"preuves/liens-mai.csv","limit":"Les demandes après le clic sont inconnues."}
```

Pour comparer la mesure du rôle à la période précédente, fournir aussi `comparable: true` et `baseline` avec `value`, `from`, `through`, `source` et `scope` pour le même indicateur et la même unité. Le moteur accepte les mois civils successifs ou les mêmes jours de deux mois adjacents si producteur et portée concordent. Une comparaison de clics SEO utilise séparément `portfolio_comparison`. Les adresses présentes uniquement dans la comparaison restent identifiées dans le CSV. Une pièce locale manquante, une fenêtre invalide ou deux relevés concurrents pour une URL rouvrent le contrôle. Sur une entrée ancienne, le moteur conserve le KPI disponible et les inconnues.

Dans `findings`, `followup_kpi` et `correction_condition` précisent si nécessaire l’indicateur du chantier et la condition de correction. Les changements explicites de ces deux consignes modifient la portée du mandat. Sans renseignement, la roadmap reprend le KPI de l’objectif ou du rôle, et la condition du dossier.

Pour évaluer une cible documentée du même indicateur, de la même portée et sur la fenêtre observée, transmettre `target` et `direction` (`min` ou `max`) sur le relevé.
Lorsqu’une cible explicite manque son seuil, le moteur propose un diagnostic des URL concernées sur la fenêtre documentée. Il regroupe les contrôles partageant rôle, mesure, cible, source et portée. Une correction éventuelle dépend de la collecte vérifiée et d’une rupture reproduite. Un résultat sans cible reste descriptif.

### Références de version et réception d'un déploiement

Dans chaque ligne de `cms` ou de `versions` qui porte une `version`, renseigner son `version_kind` si connu. Utiliser la même convention dans l'événement `deployed` et, lorsqu'il existe, dans le relevé `deployments`. Par exemple, `netlify_deploy_id` désigne l'identifiant d'une livraison Netlify et `html_sha256` l'empreinte des octets HTML. Deux valeurs ne se comparent que lorsque leurs types correspondent. Les anciens dossiers sans type de part et d'autre gardent leur comparaison historique. En l'absence d'une référence courante comparable sur toutes les URL, le registre conserve la recette du déploiement et indique « maintien actuel à vérifier ». Une divergence entre deux valeurs de même type ouvre une réconciliation.

Pour une mise en ligne sans protocole de mesure, garder `objective: {}` et `next_check: null`. Un accord et une pièce de déploiement vérifiés permettent d'établir la mise en ligne. En l'absence de mesure admissible, le bilan conserve l'effet comme non mesuré.

### Deux agrégations Search Console

`sources.gsc.rows` porte les mesures des pages. `business.clicks` et `business.impressions` en conservent la somme. Pour le total de la propriété, ajouter à cette même source `property_daily` issu d'une seconde requête Search Analytics sur la même propriété, avec les mêmes filtres et la seule dimension `date`. Exemple de ligne : `{"keys":["2026-10-01"],"clicks":3,"impressions":72}`. Chaque jour figure une seule fois dans les bornes effectivement couvertes. Le registre `business.gsc_property` distingue le nombre de jours disponibles, la période et les volumes à ce grain. Une date absente laisse une couverture partielle. Une ligne invalide ou un jour dupliqué rendent le total de propriété indisponible et conservent les mesures des pages.

## Ventilations et observations de page

La source GSC peut porter un objet `breakdowns` avec les entrées `requetes`, `appareils`, `pays` et `segments`. Chaque entrée donne `dimensions`, `debut`, `fin` et les `rows` API au grain exact. Une erreur ou une fenêtre différente écarte seulement ce grain. Le total des clics visibles par requête et le résidu se calculent contre le total de la page pour la même période. Une fenêtre partielle se compare aux mêmes jours du mois précédent. Deux mois civils complets utilisent toutes leurs dates.

Les snapshots cms/versions acceptent `content_fingerprint` et `content_fingerprint_kind`, calculés au même périmètre du contenu et des destinations entre deux versions. Le digest de l’enveloppe HTML ou l’ID du déploiement reste disponible pour l’audit. La comparaison typée évite de transformer une nouvelle enveloppe en réécriture de tout un portefeuille.

`page_observations` accepte des objets avec url, dimension (seo, parcours, commercial, contenu), fact, evidence et, si connus, version et action. `business_summary` décrit periode, mesures (indicateur, valeur ou null, unite, perimetre, preuve, limite) et conclusion. `change_reviews` est une liste avec action, objectif, reference, version, fenetre, resultat, decision et preuve. Les décisions initialement acceptées conservent leur identifiant et leur portée.
