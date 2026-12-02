# Contrôles avant de montrer le dashboard

Faits par `audit-qualite` (sections 2 à 7) et par le pilote (sections 1, 8 et 9), sur le fichier assemblé. Les commandes se lancent depuis la racine du coffre.

## 1. L'assemblage a réussi

```bash
python3 -B .claude/skills/audit-complet-v2/assemble.py <site> <dossier>/vues.py <dossier>/dashboard.html
```

Lire le retour. Si le module casse, l'assemblage échoue sans rien écrire et on livrerait l'ancien fichier. Avec le contrat business, un `dashboard.html.business.json` est écrit à côté : il atteste les fichiers chargés, pas la collecte.

## 2. Les greps, tous à 0 sauf le dernier

```bash
H=<dossier>/dashboard.html
grep -c ', mais ' $H                                               # motif « X, mais Y »
grep -cE 'class="tag">(mesuré|déduit|hypothèse|non testable)' $H    # étiquettes de statut
grep -c 'point de mesure' $H
grep -ci 'laboratoire' $H
grep -c 'Score SEO' $H                                             # c'est « Santé technique et on-page du périmètre audité »
grep -ciE 'depuis les États-Unis|point de lecture' $H              # les SERP se lisent depuis la France
grep -c 'Note /10' $H                                              # plus de note /10 au top 20
grep -o 'class="minis"' $H | wc -l                                 # 8 : onglets 0 à 7 ; 9 avec l'onglet Analyse
```

Le grep nu sur `class="tag"` ne rendra jamais 0 : la classe sert aux variantes de mots-clés du top 20.

## 3. slop.mjs

```bash
node .claude/skills/redaction-anti-ia/slop.mjs <dossier>/dashboard.html <rapport.md>
```

Vert sur le dashboard et sur le rapport. Un vert ne vaut pas bon à livrer : il ne voit pas une phrase générique. Relire le Résumé avec la question « cette phrase resterait-elle vraie sur un autre site ? » ; si oui, elle part.

## 4. Les captures, lues

`node .claude/skills/audit-complet-v2/collecte/shot.cjs <dossier>/dashboard.html <dossier-captures> --vues 1,2,5,9 --largeurs 1440,390` (Playwright installé à la racine du coffre ; ajouter la vue 8 en mode engagé). Chaque PNG s'ouvre et se lit ; `aeration.json` donne les marges mesurées, les paragraphes de plus de trois phrases et les variables sorties telles quelles. Sans Playwright, les captures ne sont pas faites : le dire à l'utilisateur, qui ouvre alors le dashboard dans son navigateur aux deux largeurs. Vérifier : l'aération (paragraphes séparés, pas de pavé), aucune variable Python sortie telle quelle (`{R['g_min']}` sur un audit du 29/09), aucune colonne hors écran en 390 px (le tableau de la roadmap s'empile, `table.rm-table`), les mini-cartes en bleu grainé.

## 5. Les chiffres

- `python3 .claude/skills/audit-complet-v2/chiffres.py <dossier>` (30/11/2026) : chaque nombre du texte visible du dashboard est cherché dans les fichiers de la collecte ; `--dashboard <rapport.md>` contrôle le rapport de la même façon. Un « calcul à refaire » est à corriger. Chaque « chiffre sans source » se recalcule depuis une synthèse ou, par trois lignes de Python, depuis un relevé brut (jamais de Read sur `lh/`, `psi/`, `maillage/`) : la commande et sa sortie font la preuve. Celui qui ne se retrouve pas repart chez le rédacteur. Sur trois audits de Tim du 13/11, 15 à 19 valeurs sortaient par audit : comptages de mots calculés à la rédaction, poids d'images, repères Google. Au-dessous de 100, un nombre se retrouve toujours quelque part : le script ne remplace pas les points suivants.
- Le vecteur de confiance comparé au vecteur de couverture (Tim, 29/09 : onze audits sur dix-huit sortaient à exactement 70 %). Le maillage suit la part du site crawlée ; les cinq autres dimensions nomment leur échantillon. Deux audits de sites différents avec le même vecteur : il a été recopié.
- Chaque pourcentage nomme sa base ; deux chiffres voisins restent compatibles.
- Le comptage de mots, les positions et les temps serveur ont la même définition dans tous les onglets.
- La même requête, au mot près, dans tous les onglets qui la citent.
- Une dimension non évaluée sort du total et s'affiche « non évaluée » ; un 100 par défaut est une erreur.

## 6. Le business

- `valider.py` sans erreur sur `data/opportunites-business.json` ; `validation` à `proposed`.
- Chaque offre du bloc 1 a son URL ; chaque angle du bloc 2 a une preuve sur le site (URL et extrait) et une page nommée ; chaque mot-clé dit s'il est mesuré (volume, date Keyword Planner) ou en hypothèse.
- Le bloc 3 ne cite que des pages nommées au bloc 2 ; le bloc 4 ne porte aucune date ni semaine.
- Les termes du contrat (`investigate`, `retain`, portes, scénarios) n'apparaissent pas hors du bloc replié « Dossier business ».
- Compter « Non estimable avec les données disponibles » dans le dashboard : chaque occurrence est dans un bloc replié ; une occurrence dans les quatre blocs est à corriger.

## 7. L'onglet Stratégie GEO

- `GEO_STATE = 'pending'` : l'onglet ouvre sur « Stratégie GEO : en attente » (assemble.py) ; le relevé de citations IA, s'il existe, donne le nombre de passages par question et le dit sous 30 ; sinon la phrase « Citations IA non relevées pour cet audit. »
- `GEO_STATE = 'complete'` : les treize parties dans l'ordre, dossier business validé, `etat.json` avec les accords sur le panel, la roadmap et les textes.

## 8. Avant de montrer

- `_data/email.json` : `angle_1`, `angle_2`, `action`, chacun 260 caractères au plus, dans les mots du Résumé.
- Le dashboard est servi en local (`python3 -m http.server <port> --directory <dossier>`), l'adresse répond et ouvre bien le fichier contrôlé.
- L'utilisateur voit le lien, les décisions principales et le résultat des contrôles. Rien n'est publié ni envoyé depuis la session d'audit.

## 9. Le coffre

Rapport dans `wiki/audit/`, note Keyword Planner dans `wiki/keywords/`, entrée `## [AAAA-MM-JJ] audit | <site>` dans `wiki/log.md`, index à jour, commit limité aux chemins de l'audit, pas de push. Les relevés bruts du dossier `audits/` restent hors du commit (`.gitignore` posé par `collecte.py`).
