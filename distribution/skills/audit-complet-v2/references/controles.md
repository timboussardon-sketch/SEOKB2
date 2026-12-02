# Contrôles avant de remettre

Ils portent sur la version à remettre : le fichier Word dont l'empreinte est dans son manifeste. Les sections 2 à 8 sont à `audit-qualite`, les sections 1, 9 et 10 au pilote. Les commandes se lancent depuis la racine du coffre ; sous Windows, `python -X utf8` remplace `python3`.

## 1. La génération a réussi

```bash
python3 .claude/skills/audit-complet-v2/rapport_word.py generer <dossier>/rapport.json [--remplace]
```

Lire le retour. Une structure refusée ne produit aucun fichier : livrer alors l'ancien serait une faute. Un code 1 avec « formulations interdites » renvoie `rapport.json` au rédacteur.

## 2. Le fichier

```bash
python3 .claude/skills/audit-complet-v2/rapport_word.py verifier <fichier.docx>
bash .claude/skills/audit-complet-v2/rendu_pages.sh <fichier.docx> <dossier de contrôle>/rendu.pdf   # sur Mac avec Pages : ouvrir et lire chaque page
pandoc -f docx -t plain <fichier.docx>                  # le texte entier du fichier, à relire
```

- Le fichier se relit, ses parties sont celles du manifeste, dans l'ordre, et l'empreinte correspond.
- Page de titre : site, marché, mode, période, version et date justes.
- Sommaire présent, une entrée par partie.
- Tableaux : aucune colonne vide de bout en bout, aucun en-tête répété dans les cellules, aucune variable sortie telle quelle (`{…}`, `None`, `null`, `nan`).
- Sur le PDF du rendu : aucune ligne coupée dans une cellule, aucun mot coupé dans un en-tête, aucun titre seul en bas de page, aucun tableau plus étroit que le texte.
- Sans Pages, l'agent écrit « rendu non vérifié par l'agent » : l'utilisateur ouvre le fichier dans Word ou LibreOffice et le relit avant toute remise.

## 3. Les constats de tête, reproduits

- Chaque constat qui soutient une P1 se retrouve dans une synthèse ou un export du dossier : URL, valeur, date. La commande et sa sortie font la preuve.
- Les URL, chiffres et dates de la synthèse du rapport sont revérifiés dans la source, pas dans `rapport.json`.
- Une action lourde (fusion, redirection, suppression, changement d'URL) a ses vérifications dans le dossier : historique, clics, liens externes, intention, destination. Sinon elle sort du plan ou devient « à vérifier ».
- Trois lignes de « Vérifié, rien à corriger » sont rejouées.
- Les analyses par skill : `python3 .claude/skills/audit-complet-v2/analyses.py verifier <dossier>` sans échec. Pour chaque analyse, ouvrir le SKILL.md et vérifier que toutes ses étapes figurent au tableau « Étapes du skill » et que sa sortie obligatoire est entière, titres compris.
- Chaque partie du diagnostic du rapport se retrouve dans son fichier d'analyse. Un constat du rapport absent de l'analyse, ou une conclusion changée, est à corriger.
- Pour chaque chute, cannibalisation ou écart GEO affirmé : une autre explication plausible a été cherchée (marque, saison, page remplacée, migration, changement de suivi, petit échantillon).

## 4. Les chiffres

```bash
python3 .claude/skills/audit-complet-v2/chiffres.py <dossier> --dashboard <dossier>/rapport-texte.md
```

- Chaque nombre du rapport est cherché dans la collecte. Un « calcul à refaire » est à corriger. Un « chiffre sans source » se recalcule par trois lignes de Python depuis un relevé (jamais de Read sur `lh/`, `psi/`, `maillage/`), ou repart chez le rédacteur.
- Chaque pourcentage nomme sa base ; deux chiffres voisins restent compatibles.
- Un taux est écrit `k/n` avec le pourcentage.
- Le comptage de mots, les positions et les temps ont la même définition dans tout le rapport.
- La même requête, au mot près, partout où elle est citée.
- Un zéro est une mesure ; une valeur inconnue est écrite comme inconnue, avec son motif.
- Un volume Keyword Planner est dit estimé. Un temps Lighthouse est dit mesuré en test.

## 5. Le business et les écarts

- Mode, offre, recherches et conversion du rapport sont ceux de `demande.json`.
- Chaque offre a son URL ; chaque angle a une preuve sur le site (URL et extrait) et une page nommée.
- En `entrant`, les quatre écarts ont chacun un constat étayé ou une limite documentée.
- « Ce qui bloque ces pages » ne cite que des pages nommées dans les angles. Le plan d'un audit entrant ne porte aucune date.
- Trois P1 au plus. Chaque action a ses sept champs dans `actions.json`.
- `python3 .seokb/base/wiki/methodes/opportunites-business/valider.py` sans erreur sur `data/opportunites-business.json` ; si `jsonschema` manque, le contrôle est écrit « non fait » et pourquoi.

## 6. Le GEO

- Le rapport dit ce qui a été fait : accès vérifié, relevé, ou « Citations IA non relevées pour cet audit. »
- Chaque surface est nommée par son produit et son mode de collecte.
- Mention, recommandation et citation ont trois comptes distincts, chacun sur sa base.
- Couverture donnée : réponses valides sur passages prévus, erreurs à part.
- Sous 30 passages valides par couple question × surface : le mot « exploratoire » ou « premier relevé ».
- Test de calcul de la spécification (section 5.5) : dix passages prévus, deux échecs, trois sans Aperçu IA, cinq avec sources, deux qui citent le client donnent 8/10, 5/8, 2/5 et 2/8.
- Aucun classement GEO non étayé ne soutient une décision.

## 7. Les formulations

```bash
T=<dossier>/rapport-texte.md
node .claude/skills/redaction-anti-ia/slop.mjs $T
grep -c ', mais ' $T                                    # motif « X, mais Y »
grep -ciE 'point de mesure|laboratoire|Score SEO' $T
grep -ciE 'écart de contenu|impact non démontré|correction certaine|levier mineur' $T
grep -ciE 'depuis les États-Unis|point de lecture' $T
grep -ciE 'investigate|retain|\bportes?\b du contrat' $T
grep -ciE '\b(low|medium|high)\b' $T                    # Faible, Moyen, Élevé
grep -ciE 'visibilité' $T                               # citations, positions, demandes
```

Tous à 0. Un vert ne vaut pas bon à remettre : le script ne voit pas une phrase générique. Relire la synthèse avec la question « cette phrase resterait-elle vraie sur un autre site ? » ; si oui, elle part.

## 8. Cohérence et fuites

- `releve-business.json`, `actions.json` et `rapport.json` portent les mêmes angles, les mêmes requêtes et les mêmes chiffres.
- Aucune adresse email, aucun secret, aucune donnée d'un autre client, aucun nom de famille, aucun concurrent du client nommé.
- Aucune URL avec un dièse.
- Les annexes se limitent à ce que le destinataire peut voir.

**Bloquent la présentation** : une action de tête sans preuve, un chiffre invérifiable, un écart majeur avec les données brutes, un classement GEO non étayé utilisé pour une décision, une fuite de données, un fichier qui ne correspond pas à la version vérifiée, une incohérence entre synthèse, chapitres et données. Une limite documentée peut rester visible.

## 9. Remise

- L'utilisateur reçoit le chemin du fichier, sa version, son empreinte, les trois premières actions et le verdict qualité. Son accord se consigne par `etat.py valide <dossier> controles`, avec ses mots.
- Puis `rapport_word.py remettre <fichier> --a "<destinataire>"` : la version remise ne s'écrase plus.
- Une nouvelle version après un accord repasse les sections 2 à 8 et l'accord.
- SEOKB2 ne publie rien et ne transmet rien : l'utilisateur remet lui-même le fichier.

## 10. Le coffre

Rapport dans `wiki/audit/`, note Keyword Planner dans `wiki/keywords/`, entrée `## [AAAA-MM-JJ] audit | <site>` dans `wiki/log.md`, index à jour, commit limité aux chemins de l'audit, pas de push. Les relevés bruts du dossier `audits/` restent hors du commit (`.gitignore` posé par `collecte.py`). Le dossier garde `remises.json` et l'empreinte de la version remise.
