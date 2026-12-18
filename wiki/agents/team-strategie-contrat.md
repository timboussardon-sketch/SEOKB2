# Team Stratégie · Contrat des preuves et transmissions

## Ouvrir ou reprendre

Lancer la Team Stratégie avec le nom, le site et les états d’accès. Le coffre courant sert de référence quand il correspond au site. Renseigner `vault` pour un autre coffre actif. Si plusieurs périmètres existent pour un site, confirmer le marché, la langue et le mode. Utiliser dans le brief uniquement les états `available`, `unavailable` ou `unknown`. Les clés reconnues sont `search_console`, `ai` et `external_review`. Ce dernier état demande l’accord explicite de transfert au fournisseur prévu pour la mission. Les secrets restent dans l’outil autorisé.

```json
{"workflow_version":5,"name":"Nom","site":"https://example.org","access":{"search_console":"unknown","ai":"unavailable"}}
```

- `start BRIEF.json` crée ou retrouve le dossier du périmètre. `next ID` affiche les preuves, contradictions et missions ciblées. Lire les pièces d’origine et leurs accords avant exploitation.
- `prepare ID` prépare les missions disponibles. Le pilote donne une seule mission à la fois, vérifie sa remise et consigne l’accord sur sa version. `run-ready ID` projette les livraisons compatibles en revue. Une projection locale économise la mission de recherche. Elle passe par la validation du résultat de la phase.
- Un élément non mesuré porte un motif. Search Console indisponible permet d’avancer avec les sources autorisées. GEO sans reçu conserve toutes les cellules du panel en état non relevé. Attendre l’accord sur les questions, la surface et le plafond avant une collecte. Seul un collecteur ou une capture réelle autorisée alimente le dossier.
- Pour un besoin isolé, transmettre les entrées connues et les seuls emplacements à compléter au responsable indiqué dans `specialist_requests`. Une mission de cadrage propre reste nécessaire pour l’arbitrage du projet. Les phases Go-to-market réalisées et validées sont des preuves réutilisables. Le pilote peut demander une investigation GTM précise si un arbitrage commercial manque.
- `refresh ID --message "motif"` relit le registre. Ajouter `--access ETATS.json` pour enregistrer les états d’accès révisés. Les phases dépendantes changent de version. Les missions et accords sans dépendance modifiée restent en place. Les anciens formats gardent leurs commandes et leur validation. Pour un ancien dossier sans projection, exploiter les livrables approuvés sur leur périmètre dans le nouveau projet explicite ou poursuivre l’ancien parcours avec `revise`.
- Les sorties vectorielles indiquent corpus, modèle, dimension, preuves et limites. Le calcul local requiert Python 3.11+, numpy, scipy, scikit-learn, openpyxl, Node et le moteur de tableurs attendu par le skill. Utiliser `SEOKB_SEMANTIC_PYTHON` dans un environnement isolé. Quand le corpus est insuffisant, demander un appui réel ou des vecteurs recevables avant de conclure.

## Registre des entrées

Déposer les reçus dans `wiki/pilotage/transmissions-strategie/*.json`. Leur propriétaire garde le document original. La projection JSON porte uniquement la donnée que le pilote doit reprendre. Les anciens dossiers repérés restent des candidats à vérifier. Pour convertir un Markdown, pointer vers le fichier historique et son accord, faire approuver la projection exacte une fois, et conserver le rapprochement dans le reçu.

| Donnée | Responsable | Slots |
|---|---|---|
| Offres, acheteurs, problème, conversion, questions commerciales | Cadrage | `offer`, `audience`, `problem`, `conversion`, `questions` |
| Référence Search Console | Cadrage | `gsc` |
| Constats techniques et éditoriaux | Audit | `indexation`, `performance`, `contenu`, `maillage`, `conversion_check` |
| Accessibilité GEO et relevé brut | Audit GEO | `access_ia`, `geo` |
| Candidats et demande | Mots-clés | `demand` |

Le reçu contient `schema: 1`, `id` stable, `version` entière, `scope` avec site canonique, marché et langue (null si inconnus), `slot`, `owner`, `observed_on`, `valid_until`, `usage` égal à `local` ou `public`, `artifact`, `sources` et `approval`. Une référence fichier contient `source_file`, relatif au coffre, et `sha256`. La projection suit `{"slot":"offer","value":"Offre telle que validée"}`. Pour un constat, `value` est la liste des constats du domaine du contrat diagnostic. Pour la demande, c’est la structure de l’exploration. Les IDs de question et de constat sont stables. Renseigner `approval.date` et `approval.reference` par l’accord réel. Si l’accord est enregistré dans `.team/etat.json`, renseigner `approval.phase`. La projection doit figurer parmi les fichiers validés dans cet état. Pour un accord documenté hors de ce moteur, la pièce contient également l’empreinte exacte de la projection. Incrémenter la version à chaque nouvelle livraison de la même donnée. Deux identités concurrentes pour le même périmètre exigent une réconciliation par le propriétaire.

Une observation GEO importée pointe vers un original du fournisseur qui figure dans `sources`. Le protocole distingue interface publique, API avec recherche et API sans recherche. L’original enregistre question, réponse, surface, fournisseur, modèle, date et fuseau, pays, langue, identifiant d’origine, citations natives et liens du texte. Chaque recommandation retenue cite un extrait de la réponse. Les cellules du panel portent l’échec ou l’absence de relevé quand le reçu manque. Toute collecte payante passe par son circuit séparé d’autorisation et retourne ses reçus. Une variante issue d’une question commerciale garde la référence d’origine. La part des mentions est calculée sur les mentions des marques suivies, une occurrence au plus par marque et par réponse. Les citations natives et les liens textuels sont conservés séparément. Suivre les résultats par question et surface, avec nombres de réponses valides, échecs et non-tests.

Pour un lot `geo-citations` déjà exécuté et autorisé, `geo-import ID chemin/relatif.json` prépare la projection JSON à faire approuver. Elle renvoie à l’index et à l’empreinte du lot original. Ce format ancien atteste une date de démarrage de lot et la recherche effective par passage. Il ne documente pas le pays ni la langue de mesure. Prévoir un panel API avec ces deux champs `unknown`. Les recommandations restent à qualifier avec leurs extraits. Le pilote n’exécute aucun appel en important un lot.

## Remise et transmissions

La Team Stratégie décide du portefeuille et des URL avec le consultant. La Team Mots-clés documente la demande, les variantes et les exclusions. Prioriser selon l’offre, l’intention, les preuves et la capacité. Vérifier une URL existante avant de proposer une création. Clusters et calcul vectoriel éclairent l’analyse des intentions. La preuve, le choix de page et le critère de réussite restent explicites. Viser les ressources propriétaires citables et la distribution sans achat de liens.

Après contrôle conforme approuvé, `delivery ID` rend le rapport Markdown et les paquets locaux. Chaque action conserve sa question, son observation, son opportunité, sa destination, son responsable, sa dépendance, son indicateur, sa valeur initiale ou le motif de son absence et sa fenêtre de mesure. Les trois premières actions sont affichées en tête. La roadmap et ses paquets partagent les mêmes IDs et l’empreinte de la décision.

| Destinataire | Usage |
|---|---|
| Cadrage, Audit, Audit GEO, Mots-clés | Investigations ciblées et preuves attendues |
| Stratégie de contenu | URL, questions, intentions, pièces disponibles, objectif et critère. Vérifier la matière avant le brief |
| Rédaction | Dossier de production via le pilote et ses accords habituels |
| Technique | Constat, adresse, preuve, correction attendue et vérification |
| Off-site | Ressource, public lié à la question commerciale, objectif et critère mesurable. Passage par les accords de production et de diffusion |
| Performance | Actions validées, référence initiale, fenêtre d’observation et résultat attendu. Utiliser la liste `engagements` dans `inputs/strategie-validee.json` en préservant les autres engagements |

`receive ID DESTINATAIRE EMPREINTE` enregistre la lecture de la version courante une seule fois. Les équipes installées consomment le paquet dans leur propre circuit de validation. Pour une équipe distribuée séparément, la route est manuelle et le paquet reste local. Le suivi d’une action d’actualisation conserve les actions et versions précédentes. Les transmissions restent dans le coffre jusqu’à accord d’envoi ou de partage.
