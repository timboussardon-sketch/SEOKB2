# Interfaces proposées avec SEOKB2

Ces contrats décrivent ce que les teams peuvent consommer et produire. Ils n'affirment pas que les skills actuels disposent déjà des points d'appel nécessaires. Avant de les connecter, lire leurs fichiers réels, vérifier leurs noms et mécanismes d'état, proposer un diff et obtenir le GO. Aucun changement automatique d'AGENTS.md, de CLAUDE.md, du routeur, de `etat.py` ni des teams.

| Team / skill | Quand consulter | Consomme | Produit en retour (candidat, jamais validation implicite) |
|---|---|---|---|
| Team Audit (entrant) | Cadrage et diagnostic public | Offre/cible publiques, preuves disponibles, limites connues | Lacunes et contradictions publiques, questions prospect. Pas de données privées sans accès et accord. |
| Team Audit (engagé) | Cadrage et analyse du site client | Base commerciale validée, objectifs, preuves | Écarts constatés et sources lues ; pas de changement de stratégie par simple ingestion. |
| Team Mots-clés | Avant qualification et sélection des axes business | Offres, cible, exclusions, objections, vocabulaire des acheteurs | Requêtes/questions candidates ; les mots-clés business restent validés par le consultant. |
| Stratégie SEO/GEO | Avant les questions IA et l'arbitrage | Attributs, critères de choix, preuves, limites, offre et conversion | Attributs manquants à confirmer, observations de citations, questions à explorer ; ne pas convertir une sortie IA en fait. |
| Team Stratégie de contenu | Avant sélection des pages et briefs | Faits, objections, cas, questions et contraintes de publication | Besoins de matière originale et pages/intention concernées ; une page par intention distincte. |
| Team Rédaction | Avant rédaction, après brief/structure | Brief d'apport original, faits autorisés, sources précises, limites | Brouillon sourcé, nouveaux claims candidats, demandes de preuve ; ne pas inventer de preuve. |
| Vérificateur factuel | Après brouillon, avant contrôle final | Inventaire des assertions et sources | Écarts factuels. Le juge commercial réutilise ces observations vérifiables et ne les tient pas pour acquises. |
| Juge-contenu | Évaluation de la valeur pour le lecteur | Preuves et apports originaux du brief, rapport de crédibilité | Score existant du juge-contenu, distinct de celui du juge commercial. |
| Roadmap / reporting | Après validation des décisions et résultats | Faits vérifiés, lacunes et propriétaires, objectifs qualifiés | Mesures datées, résultats, décisions et actions candidates ; aucun chiffre estimé en cas de donnée absente. |

## Contrat de lecture (mode consulter)

Entrée minimale : client ou chemin de son coffre, team demandeuse, sujet/page/intention, destination interne ou publique. Si déjà présents dans l'état courant, les réutiliser. Sortie en Markdown, sans écriture :

```text
CLIENT / OFFRE / MARCHE
SUJET / INTENTION / CONVERSION QUALIFIEE
FAITS AUTORISES : F-ID | formulation | portée | source précise
FAITS INTERNES : F-ID | usage permis | interdiction publique
OBJECTIONS / EXCLUSIONS PERTINENTES
LACUNES : donnée | impact | preuve à obtenir
SOURCES REELLEMENT LUES
VERSION DU REGISTRE / DATE DE CONSULTATION
```

N'envoyer à une team que les faits pertinents et autorisés pour sa destination, pas le dossier commercial complet. Pour un document public, ne transmettre dans le brief rédactionnel que les formulations publiables et les interdictions génériques nécessaires ; ne pas transmettre le détail confidentiel. Si l'agent tourne dans un environnement externe, vérifier d'abord l'autorisation de transmission.

## Workflow recommandé pour une page

Cadrage commercial déjà validé → stratégie et intention validées → brief / structure existants → consultation de la base → entretien seulement si des preuves ou apports originaux utiles manquent → validation des faits → rédaction via la team existante → vérification factuelle → juge de crédibilité → juge-contenu → validation humaine de la version finale → publication par le workflow autorisé.

Si une phase de rédaction est déjà validée, ne la rouvrir que si la modification touche réellement son contenu. Une correction de style sans nouveau claim ne nécessite pas de refaire la collecte commerciale. Un claim nouveau, un changement de tarif ou une nouvelle contradiction rouvre uniquement le contrôle concerné. Le vérificateur ne doit pas rappeler automatiquement le rédacteur en boucle ; le rapport revient au pilote avec une liste bornée d'actions.

## Non-régression avant intégration

- Lire la version réelle du système et ses règles ; ne pas écraser les chemins ou formats existants.
- Vérifier que `consulter` ne change aucun fichier, ne lance aucun outil payant et ne redemande pas l'offre déjà présente.
- Vérifier que le skill ne se déclenche pas pour une simple recherche de mots-clés, un audit technique ou une correction de langue.
- Tester un client à la fois, une mise à jour de tarif, une contradiction, un cas non publiable, puis le handoff rédaction et les deux juges distincts.
- Vérifier que chaque modification nécessite un GO, que les dépendances sont identifiées, et qu'une seconde passe infructueuse se termine sans boucle.
- Ajouter les appels aux teams une par une seulement après validation du pilote ; ne pas fusionner les scores ni modifier les critères du juge-contenu.
