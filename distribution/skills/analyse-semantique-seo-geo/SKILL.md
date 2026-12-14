---
name: analyse-semantique-seo-geo
description: Analyse sémantique SEO et GEO pour la Team Stratégie ou à la demande. Clustering vectoriel, intentionnel et SERP, architecture SEO, similarité cosinus, proximité, deux analyses, deux Google Sheets, cartographie, cocon ou rapprochement de questions et passages.
---

# Analyse sémantique SEO et GEO

La Team Mots-clés applique ce skill après sélection business et avant les briefs. Pour toute analyse complète, produire trois Google Sheets distincts sur un corpus unique. Livrer Similarité cosinus, Proximité vectorielle et Clusters et architecture SEO. Lire aussi [la procédure de clustering](architecture.md) et appliquer les sections 5 et 6 à la troisième vue. La Team Stratégie rapproche ensuite le diagnostic et les clusters pour arrêter ses décisions.

Respecter une demande explicite d’une seule vue, de « deux analyses », de « similarité et proximité », de « deux Google Sheets » ou d’Excel. Pour une explication seule, répondre sans créer de documents. Ne transmettre aucun contenu client à un tiers sans autorisation. Aucun changement de site.

## 1. Préparer un corpus unique

Reprendre langue, zone, offre, période et périmètre retenus. Annoncer la référence dans cet ordre de préférence : choix de l’utilisateur (code ou requête), B5 de la source, requête métier documentée, première ligne. Pas de quota. Conserver l'original et l'ordre. Une formulation exacte par ligne. Lire les plages utiles des Sheets en valeurs non arrondies, sans modifier la source. Accepter CSV/TSV UTF-8, onglet XLSX et JSON de textes ou d'objets. Pour une liste collée créer le JSON dans le dossier de travail.

Exemple : [{"id":"Q001","text":"réparation de vélos","source":"Candidat SEO"}]. Conserver les codes disponibles, générer Q001, Q002… pour les autres. Attributs facultatifs : source, intent, url, action, proof, impressions, clicks. Séparer requêtes observées, candidats SEO, questions clients attestées et hypothèses GEO. Garder pays, dates et périmètre des mesures. Conserver les vrais zéros et les absences vides. Distinguer impressions et volumes, agrégats par requête et couples requête–URL. Compléter intentions et actions si étayées. Seul text entre dans le calcul.

Examiner codes répétés et textes normalisés identiques, notamment la ponctuation porteuse de sens. Tenir une correspondance de travail pour chaque ligne, variante et provenance. Résoudre les codes en conflit et documenter chaque regroupement ou exclusion. Ne jamais additionner des mesures de périmètres incertains. Les variantes signalées sont conservées par défaut.

## 2. Produire les classeurs

Définir SKILL avec le chemin absolu du dossier de ce SKILL.md. Travailler dans le projet, hors du skill, dans une sortie neuve. Utiliser Python 3.11+ pour cette analyse. Vérifier les dépendances selon architecture.md. Utiliser le moteur Codex via CODEX_PRIMARY_RUNTIME_NODE et CODEX_PRIMARY_RUNTIME_NODE_MODULES, ou le runtime local par défaut. Appliquer les consignes tableur et destination. Aucun appel à une API d'embeddings.

Privilégier les vecteurs déjà calculés si textes et ordre inchangés. Un seul classeur avec Requêtes, Contenus et Vecteurs suffit. Pour Google natif, extraire Requêtes B8:C, Contenus C8:I, Vecteurs B5 (modèle), D8 jusqu'à la dernière dimension et codes B. Contrôler chaque alignement. Créer un JSON avec rows, vectors, model, anchor (code ou indice à partir de zéro), éventuellement meta et notes (deux textes). Ne pas reconstruire les vecteurs à partir de scores arrondis.

```sh
python3 -B "$SKILL/scripts/deux_analyses.py" analyse-source.xlsx outputs/reprise --title "Nom du client" --preview --snapshot
python3 -B "$SKILL/scripts/deux_analyses.py" requetes.csv outputs/nouvelle-analyse --title "Nom du client" --anchor "requête de référence" --dim 40 --note "Source et période vérifiées" --preview --snapshot
```

Adapter les exemples. Omettre --anchor pour garder B5. --sheet choisit l'onglet brut. Deux --note au plus pour sources, dates, zone et limites. Réutiliser les vecteurs du projet. Pour reproduire un calcul, reprendre les formulations dans le même ordre, les appuis distincts, la dimension et la version du modèle. Sans ces éléments, signaler tout nouveau calcul.

Méthode française par défaut : LSA locale sensible au vocabulaire. Normaliser Unicode, casse et ponctuation. Combiner à poids égaux TF-IDF mots et bigrammes et TF-IDF caractères 3 à 5 aux frontières des mots. SVD tronquée, graine 42, 12 itérations, 40 dimensions par défaut limitées aux données. Garder la dimension effective. Normaliser en L2. Avec moins de quatre textes distincts, rechercher un appui réel (--context appui.json, liste métier pour ajustement uniquement), reprendre des vecteurs ou utiliser un modèle local adapté. Deux formulations au minimum dans les résultats.

Pour du multilingue nouveau ou une demande neuronale, remplacer --dim et --context par --model /chemin/local --revision "nom et version réels" avec modèle symétrique adapté. Installation sur autorisation seulement. Distinguer LSA et réseau neuronal. Ne pas comparer les scores de modèles différents. Si les textes changent, recalculer toute la liste avec --refit. Changer B5 seul ne réentraîne rien.

Au-delà de 300 lignes, estimer le coût quadratique avant --large. Garder toutes les paires. Si nécessaire proposer des blocs d'un espace commun et signaler toute couverture partielle.

## 3. Contrôler et interpréter

Dans similarites.xlsx, Requêtes B5 pilote D. E:G donne code, score et texte du voisin. Matrice détaille toutes les paires. Dans proximite.xlsx, Proximité B5 pilote B:I (code, texte, rang, cosinus, distance, intention, page, action). Contenus conserve origines, mesures et pistes. Vecteurs conserve modèle et coordonnées.

cos(a,b) = (a·b) / (‖a‖ × ‖b‖) dans [−1,1]. Distance = 1 − cos dans [0,2]. Près de zéro, la distance indique une proximité dans ce modèle. Vérifier les n(n−1)/2 paires, symétrie, normes non nulles, cosinus de soi égal à 1, diagonale vide, signes conservés et quatre décimales affichées. Trier les n−1 voisins par distance croissante, ex æquo à 12 décimales dans l'ordre initial. Tester plusieurs codes et B5 vide, rétablir la référence. Relancer au besoin python3 -B "$SKILL/scripts/verifier.py" similarites.xlsx proximite.xlsx. Examiner les aperçus, conserver le JSON de reprise dans le projet. Garder les fichiers de travail internes.

Relire des synonymes et un voisin trompeur. « réparation vélo prix » et « réparation vélo urgence » peuvent appeler des réponses différentes. Aucun seuil universel. Un score seul ne prédit ni classement ni citation IA et ne justifie ni fusion ni diagnostic de cannibalisation.

## 4. Livrer

Pour Excel, remettre les XLSX vérifiés. Pour Sheets, importer chaque fichier demandé séparément via google_drive_import_spreadsheet avec source_file absolu, upload_mode native_google_sheets, nom du projet et vue. Garder les droits, préserver les sources. Après une réponse incertaine ou une erreur, vérifier l'existant avant toute reprise.

Relire IDs, titres, onglets, formules et validations B5. Avec get_spreadsheet_cells et get_spreadsheet_range, comparer les valeurs effectives de Requêtes B8:G et Proximité B8:I jusqu'au bout au calcul local. Vérifier des échantillons de matrice, formats, volets figés et absence d'erreurs. Réparer uniquement les nouveaux documents puis relire. Remettre les liens demandés, modèle, dimension, effectif, paires, référence et usage de B5. En cas de blocage préciser la cause et distinguer fichiers locaux validés et documents natifs.

## 5. Cartographie ou cocon à la demande

Appliquer aussi la section 6. Extraire les passages H2/H3 avec titre, texte, URL, sans navigation ni répétitions. Anonymiser les données privées. Fournir id, text et kind égal à passage. Respecter les préfixes requête et document des modèles asymétriques. Chercher séparément les passages par produit scalaire de vecteurs unitaires. Relire et distinguer mention, réponse partielle et réponse étayée.

```sh
python3 -B "$SKILL/scripts/cosinus.py" entrees.json resultat.json --anchor Q01 --dim 40 --full
python3 -B "$SKILL/scripts/tableau.py" resultat.json analyse.html --title "Nom du projet"
```

Retirer --full pour limiter la mémoire. Réserver le HTML à une petite matrice complète. Ajouter --notes notes.txt pour les sources et limites.

## 6. Arbitrer et transmettre

- Regrouper par tâche, offre, lieu et résultat. Pour les ambiguïtés, comparer les URL finales organiques communes aux top 10 localisés, types et dates. Isoler Maps. Sans SERP, marquer la décision provisoire.
- Décrire sujet, relation, objet, source, statut. Relier problème, cause possible, prestation, équipement, lieu, intervenant et preuve. Distinguer symptôme et diagnostic, service hypothétique et offre confirmée.
- Par intention, indiquer la destination et choisir entre conserver, enrichir une section, créer, étudier une fusion ou différer. Vérifier les redirections. Exiger réponse distincte, demande crédible et matière pour créer une page.
- Préparer le graphe de liens puis confier la validation et la mise en œuvre à l’agent Maillage. Sur crawl disponible, séparer liens constatés et proposés avec URL source, section, ancre, URL finale et intérêt lecteur. Vérifier orphelines, profondeur et redirections. Accepter les liens entre sujets complémentaires. Qualifier le PageRank interne de simulation.
- Pour chaque manque, préciser preuve disponible ou à collecter, responsable et condition de publication. Séparer données propriétaires, sources publiques analysées et hypothèses. Privilégier bons anonymisés, cas documentés, photos autorisées, mesures et devis exploitables.
- Remettre tableau, incertitudes et priorités justifiées. Traiter la priorité éditoriale séparément avec seo-questions-utilisateurs et confier les briefs à la Team Contenu. Suivre par intention URL, clics hors marque, contacts qualifiés et citations observées sur panel stable. Dater la publication et comparer des périodes comparables après réexploration sans attribuer de causalité injustifiée.
