# Boucle d'apprentissage mensuelle

Code : `scripts/boucle.py` et `scripts/enseignements.py`. La boucle tourne dans chaque édition de `mois`. Elle ne lit que des fichiers locaux.

## Ordre des opérations

| Étape | Ce qui est lu | Ce qui en sort |
|---|---|---|
| 1. Engagements précédents | `strategie-validee.json`, boucle du mois précédent | Actions encore ouvertes |
| 2. Données SEO | Sources attendues du projet | Sources complètes ou à compléter |
| 3. Observations GEO | Relevés du croisement IA, datés du mois | Une ligne par question et par moteur |
| 4. Gains et pertes | Même question, mêmes conditions ; clics Google comparables | Gain, perte, stable ou non comparable |
| 5. Nouvelles questions | Questionnaire, requêtes interrogatives Search Console | Questions et leur origine |
| 6. Nouvelles sources | Domaines cités sur les questions comparables | Domaines tiers et concurrents |
| Décisions | Constats 3 à 6 et dossiers existants | Dossiers, plan et arbitrages du mois |
| 7. Modifications réalisées | Mises en ligne prouvées | Variation et actions sur la même page |
| 8. Résultats commerciaux | CRM et cohortes du croisement IA | Bilan clos, partiel ou non mesuré, et ventes signées sur les demandes des mois antérieurs |
| 9. Hypothèses | Dossiers à échéance | Validée, invalidée, indécidable, en cours, non testée |
| 10. Priorités | Tout ce qui précède | Propositions à valider |
| 11. Transmission | Dossiers acceptés et complets | Un fichier par équipe |
| 12. Enseignements | Hypothèses jugées | Fiches après accord |

Un relevé sans aucune réponse exploitable (crédit épuisé, panne) compte comme non mesuré : les problèmes passent « non recontrôlé » et la comparaison suivante repart du dernier relevé exploitable.

Un domaine cité pour la première fois figure au rapport si l'écart dépasse ce que la taille du relevé explique. Les autres restent dans `boucle.json`.

Un relevé daté d'un autre mois n'entre pas dans le mois. Un relevé arrivé après la première édition en crée une nouvelle, avec un nouveau plan.

## Les sept champs d'une action

`etat_initial`, `hypothese`, `preuve`, `metrique_cible`, `responsable`, `deploye_le`, `verification_le`. Un champ absent figure dans `manquants`. Une action acceptée mais incomplète n'est pas transmise.

À la mise en ligne, les champs qui décrivent l'attente sont figés. Une réécriture ultérieure est signalée et la valeur d'origine reste celle du bilan. Une nouvelle portée ouvre une nouvelle fiche, l'ancienne est rangée dans `precedentes`.

Un dossier issu d'un relevé propose par défaut une cible d'une question citée. Le consultant la confirme ou la remplace par un constat de même clé et de même page, avec `expected_version`.

## Statuts des problèmes

Une question sans aucune citation du site est un problème. Son statut est calculé par `.seokb/runtime/teams/registre.py` : nouveau, connu, aggravé, corrigé, revenu, non recontrôlé.

Un problème passe « corrigé » si la même question est remesurée dans les mêmes conditions et obtient une citation. Question retirée, modèle changé ou mois sans relevé : « non recontrôlé ».

## Quand une hypothèse est jugée

Le verdict demande une mise en ligne prouvée, une échéance atteinte et une mesure comparable. Pour les questions suivies par les IA, il demande aussi 30 réponses par question avant et après. L'écart est testé question par question (test exact de Fisher, unilatéral, seuil de 5 %) : passer de 0 à 1 citation sur 30 ne suffit pas, passer de 0 à 5 suffit.

Le résultat est indécidable si une autre modification a touché la page dans la même période, si le questionnaire ou les conditions ont changé, ou si le relevé précède l'échéance. Il reste au registre avec sa raison. Un mois sans mesure n'efface pas un bilan déjà rendu.

## Doublons

- Une page donne un seul dossier, quel que soit le nombre de questions et de moteurs.
- Un relevé déposé deux fois compte une fois.
- Un engagement relié à son dossier par `ticket` et `scope` ne forme qu'une action. Sans ce lien, une alerte signale les deux lignes sur la même page.
- Une transmission garde sa clé. `nouveau: false` indique qu'un mois précédent l'a déjà portée.

## Réglages dans `config.json`

`ia.pages_par_question` associe une question à la page qui doit y répondre : `{"question exacte": "https://exemple.fr/page"}`. Sans lui, la boucle prend la cible d'un engagement qui liste la question dans `questions`, puis la dernière page citée. Sinon elle ouvre un seul dossier pour désigner les pages.

`coffre` donne le chemin du coffre où ranger les enseignements du client. Sans lui, ils restent dans le dossier privé du projet.

## Déposer un enseignement

```sh
python -X utf8 .claude/skills/team-performance/scripts/performance.py CLIENT enseignement ENS-XXXXXXXX retenir --month 2026-11 --message "Mots exacts du consultant"
python -X utf8 .claude/skills/team-performance/scripts/performance.py CLIENT enseignement ENS-XXXXXXXX retenir --month 2026-11 --portee généralisable --hypothese H-012 --enonce "Énoncé sans client" --message "Mots exacts du consultant"
python -X utf8 .claude/skills/team-performance/scripts/performance.py CLIENT enseignement ENS-XXXXXXXX rejeter --month 2026-11 --message "Mots exacts du consultant"
```

La portée par défaut est le client. La fiche va dans `<coffre>/wiki/apprentissage/enseignements/`, ou dans le dossier privé du projet.

Une portée généralisable crée une fiche dans `wiki/preuves/`, liée à une hypothèse existante de `wiki/hypotheses.md`. Ce registre n’est pas fourni : le créer dans le coffre avec un tableau dont la première colonne porte l’identifiant, par exemple `| H-001 | Énoncé | ouvert |`. L'énoncé est refusé s'il contient le nom du client, son domaine ou une adresse. La fiche reste « candidat » tant que deux projets distincts ne vont pas dans le même sens, et « contradictoire » s'ils s'opposent. Le statut de l'hypothèse ne change pas : il se tranche en revue, avec le consultant.

Un résultat indécidable ne se dépose pas.
