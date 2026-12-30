# Croisement IA : des réponses aux clients

Le module relie quatre séries : la présence dans les réponses des IA, les sessions venues des IA, les demandes et les ventes. Il s'ajoute à la revue du mois quand `config.json` porte le bloc `ia`. Sans ce bloc, la revue ne change pas.

Code : `scripts/croisement_ia.py`.

## Activer

```json
{
  "ia": {
    "marque": {"noms": ["Atelier Nord"], "domaines": ["atelier.test"]},
    "concurrents": [{"nom": "Maison Sud", "noms": ["Maison Sud"], "domaines": ["maison-sud.test"]}],
    "releves": ["~/releves/atelier"],
    "formulaires_commerciaux": ["devis", "contact"],
    "signature_days": 90,
    "assistants": {"Nom affiché": ["domaine.test"]}
  }
}
```

| Champ | Rôle |
|---|---|
| `marque` | Requis. Noms et domaines cherchés dans les réponses. |
| `concurrents` | Requis pour la part de voix. Sans lui, elle reste non mesurée. |
| `releves` | Dossiers ou fichiers de relevés, en plus de `inputs/ia/visibilite/`. Les formats lus figurent dans `.seokb/runtime/geo_observations/README.md`. |
| `formulaires_commerciaux` | Identifiants `form_id` à compter. Sans lui, tous les formulaires comptent et un contrôle le signale. |
| `signature_days` | Délai après lequel une cohorte de clients est close. Sans lui, le nombre de clients reste « au moins ». Ce délai vient du client. |
| `assistants` | Domaines à ajouter à la liste du script. |

`attribution_days` et `qualification_days` gardent le sens qu'ils ont dans le reste de la revue.

`inputs/ia/relectures.jsonl` et `inputs/ia/pages-tierces.jsonl` reprennent les formats de `geo_observations`. Une marque nommée sans formule de recommandation attend une relecture. Tant qu’une réponse reste à déterminer, le rapport donne deux limites au lieu d’un taux et ne calcule aucun écart.

## Déposer les exports

Les trois sources vont dans `inputs/AAAA-MM.json` ou passent par `imports`, comme les autres. Chacune déclare `from`, `through`, `updated_at` et `scope`.

| Source | Champs |
|---|---|
| `sessions` | Une ligne par session : `session_id`, `visitor_id`, `started_at`, `referrer`, `utm_source`, `entry_url`. Ou une ligne agrégée : `date`, `source`, `entry_url`, `sessions`. Un seul des deux grains par mois. |
| `formulaires` | `submission_id`, `submitted_at`, `form_id`, `entry_url`. Si connus : `session_id`, `visitor_id`, `lead_id`, `referrer`, `utm_source`, `declared_source`, `test`. |
| `crm` | Les champs habituels, plus `submission_ids`, `account_id`, `deal_id`, `merged_into`, `declared_source`, `revenue_proof`. `exhaustive: true` si toutes les demandes y figurent. |

Pour comparer deux mois, renseigner aussi `tracking_version` sur `sessions` et `formulaires`, et `qualification_rule` sur `crm`. Une valeur absente rend la comparaison impossible. `tracking_change` et `consent_change` signalent un changement pendant le mois.

Les identifiants sont des pseudonymes. Un export qui contient un nom, un email, un téléphone, un message ou une adresse est refusé en entier.

Un export agrégé donne le nombre de sessions IA et leurs pages d'entrée. Il ne permet pas de relier une demande à une session : il faut alors `session_id` dans le formulaire, ou la provenance enregistrée par le formulaire.

## Règles d'attribution

Chaque demande reçoit une seule catégorie. La première règle vérifiée l'emporte.

1. **Non attribuable, traces contradictoires.** Le formulaire et la session se contredisent, ou l'adresse porte la balise d'une IA alors que le visiteur vient d'un autre site.
2. **Directement attribuable.** La session de la première demande vient d'une IA.
3. **Assistée.** Une session antérieure du même visiteur vient d'une IA, dans la fenêtre `attribution_days`.
4. **Déclarative.** Le prospect a choisi une IA dans `declared_source`. Une réponse en texte libre est signalée et n'est pas classée.
5. **Non attribuable.** Autre provenance, visite trop ancienne, session absente ou aucune trace. Le motif est conservé.

Une déclaration qui accompagne une trace mesurée est gardée à côté, sans changer la catégorie. Un champ `source` ou `attribution` saisi dans le CRM ne prouve rien.

**Une citation n'attribue aucune vente.** La fonction qui classe les demandes ne reçoit aucun relevé de réponse. Un essai vérifie que les ventes ne bougent pas quand les citations changent. Les dates des actions livrées servent de repère, sans conclusion d'effet.

Le chiffre d'affaires exige un montant, une devise et une pièce (`revenue_proof`). Il s'affiche pour les ventes directes et assistées, sur deux lignes. Les devises ne s'additionnent pas.

## Cohortes, données manquantes, séries

- Une demande, sa qualification et sa vente restent au mois de la première demande.
- Une cohorte est close quand les sources couvrent le mois, que le CRM est à jour après le délai et qu'aucun dossier n'attend. Avant, la valeur se lit « au moins ».
- Zéro veut dire mesuré et nul. Une source absente donne « non mesuré ».
- Les réponses des IA sont rangées par protocole : moteur, modèle, surface, pays, langue, recherche, mémoire, personnalisation. Un changement ouvre une autre série et le rapport écrit la rupture.
- Dans une série, l'écart entre deux mois porte sur les questions communes, à poids égal. Sous 30 réponses, il reste à confirmer.

## Lire et transmettre

Chaque édition contient `ia.md`, `ia/historique.json` et `ia/historique.csv`. Dans l'historique, un fait porte son identifiant, son mois, ses dimensions, son numérateur, son dénominateur, son état, sa période, sa règle et ses preuves. `pieces` garde l'empreinte de chaque fichier lu.

```sh
python -X utf8 .claude/skills/team-performance/scripts/performance.py CLIENT mois 2026-11
python -X utf8 .claude/skills/team-performance/scripts/performance.py CLIENT ia --month 2026-11
python -X utf8 .claude/skills/team-performance/scripts/performance.py CLIENT ia dashboard --month 2026-11
```

La dernière commande dépose le résumé dans le dashboard, page Résultats business. Le résumé ne contient aucun identifiant de prospect, de session ou d'envoi. Le client le voit après le partage par le consultant.

## Contrôle avant remise

1. Ouvrir `ia.md` et lire « Ce qui reste ouvert », « Contrôles » et « Couverture des sources ».
2. Pour chaque demande directe ou assistée, retrouver la ligne citée dans `dossiers[].traces`.
3. Pour chaque montant, ouvrir la pièce.
4. Vérifier qu'aucune phrase du rapport ne relie une citation à une vente.

## Ce que le module ne voit pas

- Une visite sans provenance. Elle est comptée à part, jamais comme IA.
- Les aperçus IA de Google, qui arrivent avec la même provenance que la recherche Google.
- Un prospect qui change d'appareil ou refuse la mesure : sa demande peut être non attribuable alors qu'une IA a joué un rôle.
