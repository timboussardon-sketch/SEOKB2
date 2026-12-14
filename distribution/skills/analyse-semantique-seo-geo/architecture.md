# Clusters et architecture SEO

## Entrées et provenance

Dans le coffre du client, travailler dans une sortie neuve, hors du skill. Lancer avec Python de l’environnement dédié. Les chemins de données sont des exemples à adapter.

```sh
python3 -B "$SKILL/scripts/inventaire.py" "$COFFRE" "$SITE" inventaire.json
python3 -B "$SKILL/scripts/deux_analyses.py" source.json calcul --title "$CLIENT" --architecture --snapshot --preview
python3 -B "$SKILL/scripts/architecture.py" calcul/snapshot.json revue.json final "$CLIENT"
python3 -B "$SKILL/scripts/verifier.py" calcul/similarites.xlsx calcul/proximite.xlsx final/clusters.xlsx
```

Inventaire local par chemins et empreintes. Pour des captures HTML nommées par slug, passer en dernier argument leur dossier (home.html ou index.html pour la racine). Contrôler manuellement URL finales et canonicals. Les liens extraits incluent les menus. Sans crawl complet, la liste sans lien entrant reste un échantillon. Relire les pièces, distinguer mentions et preuves. Rassembler sélection business, GSC par requête et URL, questions commerciales et GEO, intentions, pages, crawl, offres, ICP et personas, zones, objectifs de conversion, objections et preuves. Dater et citer chaque donnée. Conserver absences et vrais zéros. N'envoyer aucune donnée privée à un service tiers sans accord.

Pour une reprise Google, relever les plages natives en valeurs non arrondies et aligner les champs d’après les en-têtes. Le script source_google.py convertit le format à deux vues avec la norme en colonne C et vérifie le classement. Entrée JSON avec q = Requêtes B5:G, c = Contenus B5:I, v = Vecteurs B5:dernière dimension, p = Proximité B5:I et ids = identifiants des deux documents. Finir à la dernière ligne utile. Avec un seul classeur, suivre SKILL.md. Ne pas ressaisir les vecteurs. Les écarts de texte, d’ordre ou de modèle exigent une reprise contrôlée.

## Partition et arbitrage

Le premier calcul enregistre partition.json avec arbre, partitions testées, mesures, centroïdes et voisins. Les hauteurs de fusion sont propres au corpus. Comparer silhouette, cohésion, séparation, stabilité entre coupes voisines, isolées et accord avec les intentions connues. L'accord métier mesure la concordance avec les étiquettes disponibles, sans validation indépendante. Relire les compromis. Le choix statistique ne décide pas de l’architecture. Les cas isolés peuvent le rester. Ne pas présenter la partition brute de travail comme une remise finale.

Préparer revue.json en lisant chaque formulation et ses voisins. Réutiliser les identifiants métier des versions précédentes, même si les formulations changent. Classer les faux positifs et les faux négatifs. Justifier chaque séparation, rapprochement et réaffectation. Une question commerciale n’est pas automatiquement une hypothèse GEO. Respecter la granularité de l’offre, la tâche et le niveau d’engagement. Lancer directement deux_analyses.py avec --review revue.json à la place de --architecture si la revue est déjà prête. Après une révision métier, réutiliser le snapshot sans réentraîner.

- groups est une liste d’objets, un par sous-cluster. Champs cluster (ID principal stable), sub (ID stable), ids (codes des membres dans l’ordre éditorial, mot-clé principal en premier), theme, topic, name, entities, problem, need, stage, offer, target_user, zone, conversion, relations, existing, target, type, action, priority, reason, risk, evidence et source. Chaque code apparaît une fois. Pour les questions GEO, renseigner kind=geo ou une source GEO. Garder la provenance et les identifiants d’origine dans le corpus.
- details est un objet indexé par code avec micro, éventuelles précisions de cible, problème, intention, justification reason, compare (autre code SERP), serp_reason et status. Distinguer observations, hypothèses et arbitrages. duplicate_reasons est indexé par chaque code répété après normalisation. Justifier la conservation ou revoir la correspondance source.
- serps est indexé par code. Pour les médoïdes, les divergences et les cas ambigus, exploiter les exports ou la collecte Google autorisée à langue, localisation, date et appareil identiques. Enregistrer lang, location, device, date, source, organic (dix objets url finale, domain, type, intent, format), intention dominante, local et Maps séparés. Comparer URL et domaines communs, types, formats, intention et pack local. Documenter le choix dans serp_reason. Un export manquant, incomplet ou incompatible donne « À vérifier ». Ne jamais substituer un moteur différent ni fabriquer une SERP. Ne pas déclencher de dépense.
- Choisir une action parmi Conserver, Optimiser, Créer, H2, H3, FAQ, Étudier une fusion, Différer, Hors périmètre. Distinguer une nouvelle section d’une nouvelle page. Pour Créer, fournir demand et distinct avec preuves et SERP. Contrôler les URL, les redirections et le chevauchement GSC avant toute conclusion sur la cannibalisation.
- links, entities et gaps sont des tableaux de lignes dans l’ordre des colonnes de HEAD dans architecture.py. Renseigner les 14 champs du lien, 9 de la relation et 9 de l’opportunité. Laisser la similarité des contenus vide en l’absence de calcul sur les pages. Sinon préciser content_vectors_source. Distinguer Existant et Proposé. Distinguer piliers, pages business, intermédiaires, satellites et complémentaires. Donner la raison pour le lecteur, la section, l’ancre et la priorité. Vérifier liens interclusters et orphelines. Transmettre les propositions à l’agent Maillage.
- Couvrir produits, services, problèmes, solutions, technologies, équipements, lieux, métiers, acteurs et cas d’usage selon pertinence. Distinguer couverture complète, partielle, absence vérifiée et inconnue. Séparer SEO et GEO pour les questions sans réponse, intentions, sous-thèmes, entités, objections, comparatifs, cas et données propriétaires. Chaque manque doit avoir une preuve, un responsable et une condition.
- sources et limits sont des listes de textes. highlights contient des couples titre et recommandation. Archiver localement inventaire, décisions, instantané, partition et contrôles. La commande de contrôle à trois fichiers refuse une simple partition brute.

## Livraison

Importer les fichiers séparément, sans toucher aux originaux. Le troisième s’intitule « Clusters et architecture SEO ». Vérifier les huit onglets, filtres sur les lignes d’en-tête (ligne 4 pour le troisième, 7 pour les deux premiers), volets figés, valeurs, formules et B5. Quand la conversion omet les filtres, les appliquer dans les nouveaux documents natifs. Contrôler un masquage puis rétablir la vue complète. Contrôler notamment zéro création, doublons de destination, cellules sans métrique et les valeurs négatives. Tester une autre référence, effacer et restaurer B5. Le troisième fichier reste indépendant. Vérifier que son corpus et celui des deux autres coïncident. Remettre les liens, la méthode, les limites et les arbitrages ouverts à la Team Stratégie avant tout brief. Ne jamais publier ou modifier le site.

## Analyse sémantique SEO et GEO

La mise à jour installe le skill et ses scripts, sans installer de logiciel externe. Pour cette analyse, utiliser un environnement Python 3.11 ou plus récent et installer si autorisé `numpy scipy scikit-learn openpyxl` dans cet environnement. Pour le coordinateur, définir `SEOKB_SEMANTIC_PYTHON` avec le chemin absolu de son interpréteur si différent du Python courant. Pour reproduire une analyse, conserver la version exacte du modèle, ses appuis, l’ordre des textes et le snapshot.

Le générateur XLSX requiert Node et le moteur de tableurs Codex. Si la détection locale échoue, définir `CODEX_PRIMARY_RUNTIME_NODE` avec le chemin de Node et `CODEX_PRIMARY_RUNTIME_NODE_MODULES` avec le dossier node_modules qui contient @oai/artifact-tool. Vérifier les prérequis depuis le coffre avec le Python retenu.

```sh
python -X utf8 .claude/skills/analyse-semantique-seo-geo/scripts/environnement.py
```

Sans moteur, le calcul seul reste possible avec cosinus.py. Sans accès Google autorisé, garder les classeurs locaux vérifiés et indiquer que les documents Google ne sont pas livrés. Ne pas envoyer le corpus à un tiers sans accord. Voir le guide architecture.md du skill pour les options, le format de revue et les contrôles.
