# Piloter une mission de rédaction

Une mission concerne un seul contenu, une version de travail et un coffre. Le profil s’ajoute aux cinq phases, aux vérifications et aux accords habituels. Aucun code de sortie n’autorise une publication. Ne pas publier le journal ou les preuves de travail.

## Ouverture obligatoire avant toute délégation

Identifier la racine du projet actif, jamais celle de la bibliothèque commune ou d’un autre client. Pour une copie de travail, utiliser le coffre de référence du projet, y déposer dans le dossier de travail une copie fidèle des versions à contrôler et vérifier leur empreinte contre les fichiers réels. Ne pas utiliser une autre configuration en cas de problème.

Le pilote lance `scripts/editorial.py` du skill `team-redaction` sous Python 3.10 ou plus. Les chemins des pièces sont relatifs au projet. Exemple en shell depuis le coffre, avec les variables adaptées au contenu. `PILOTE` désigne ce script. Choisir un identifiant de mission neuf et stable.

```sh
projet="$PWD"
mission="guide-2026-12-14-v1"
piloter_redaction() {
  python3 "$PILOTE" "$1" --project "$projet" --mission "$mission" "${@:2}"
}
piloter_redaction start --operation reecriture --original dossier/initial.md
piloter_redaction assign --role recherche --agent recherche-1
piloter_redaction assign --role redacteur --agent auteur-1
```

Opérations possibles : `creation`, `reecriture`, `optimisation`, `mise-a-jour`. En création, conserver le premier jet avant la première retouche. Pour une page existante sans original antérieur, donner le motif réel avec `--original-absent` et inscrire la limite dans le suivi interne. Au retour dans une mission, exécuter `resume`, relire le journal et reprendre uniquement les phases restées valides. Le pilote relit la configuration et les fichiers de règles à chaque commande.

Pour chaque rôle, lancer `assign` avec un identifiant de session distinct par intervenant. Le lecteur de compréhension reçoit les seules consignes du paquet aveugle et le texte visible, dans l’ordre décrit ci-dessous. Transmettre aux autres rôles **la sortie complète** avec la cible, la promesse, le territoire, la période et les pièces pertinentes. Joindre les spécifications en entier dans le paquet ou fournir des fichiers vérifiés de même empreinte. Le coordinateur conserve l’identifiant réel de la session dans le suivi. Aucun travail délégué si la commande échoue. Les règles sont locales, sans recours à la mémoire du modèle.

## Lancement du Juge contenu

Pour le premier avis sur un article et chaque nouvelle évaluation après correction, le pilote lance l’agent indépendant `juge-contenu` avec Sonnet (`sonnet`) dans Claude Code ou GPT-6.1 Sol (`gpt-6.1-sol`) dans Codex. Dans Codex, utiliser `fork_turns="none"` et joindre le dossier de contrôle au mandat. Si l’agent ou son modèle est indisponible, le signaler à l’utilisateur et laisser le jugement en attente, sans utiliser le modèle du pilote. Cette règle concerne uniquement le Juge contenu.

Après le contrôle des faits et des omissions, exécuter `piloter_redaction assign --role juge-contenu --agent juge-1` avec un identifiant de session distinct. Choisir dans `lancement` la ligne du logiciel utilisé. Le modèle est fixé dans la fiche de l’agent. Transmettre le mandat complet, le brief, les sources autorisées, la version exacte du texte, ses preuves et le rendu disponible. Le champ `lancement` du journal indique la configuration demandée. Seul le retour de l’agent atteste que le jugement a eu lieu.

Après le premier verdict, le rédacteur applique `reecriture-francais` pour un texte français puis exécute `slop.mjs`. Si le texte, ses preuves ou son rendu changent, refaire `assign` et relancer le même rôle sur la version corrigée. Conserver dans le suivi l’empreinte de la version, les sept notes justifiées, la moyenne sur 10, le verdict et les corrections ou limites avant validation. Le vérificateur garde la responsabilité du contrôle factuel.

## Profil standard

Garder les validations, l’audit d’omissions, la relecture et le jugement éditorial existants. Lancer les commandes `validate` ci-dessous avant les validations ordinaires, sans exiger d’avis juridique ou de réécriture supplémentaire. Si aucun changement n’est nécessaire, préserver le texte.

## Profil juridique

L’auditeur et le vérificateur travaillent indépendamment du rédacteur. Pour ces deux missions, commencer par la promesse et la cible seules. Demander au vérificateur de consigner sa référence indépendante avant d’ouvrir les conclusions du rédacteur. Ne pas lui fournir un verdict attendu. Réserver la section de tests de la spécification 02 aux évaluations, en cachant les réponses dans les épreuves en aveugle. Le lecteur de compréhension intervient dans une session distincte des autres intervenants.

1. Avant le brief, contrôler les versions et les connaissances applicables. Ouvrir le registre du projet, le RAG disponible, les renvois entre codes, les sources officielles et les décisions originales. Interroger chaque démarche séparément, même secondaire. Une recherche vide ne dispense jamais de vérifier les originaux. Écarter les synthèses incertaines. Contrôler les dates des actes, les exceptions, les obligations fiscales et administratives, les régularisations et les causes d’irrecevabilité. Aucun cabinet, forum ou service commercial. Sur évolution d’une source, identifier les contenus qui en dépendent, rouvrir les contrôles concernés et actualiser le relevé des sources.
2. Avant l’accord sur les données, appliquer le contrôle de couverture. Le vérificateur (`data`) et l’auditeur (`omissions-donnees`) rendent chacun un avis indépendant sur le même fichier et les mêmes sources. Le fichier des sources date chaque original, précise le champ, les passages et la version. L’actualiser dès qu’une preuve change. La trace séparée du pilote identifie les pièces, vérifications réellement exécutées et limites. Ne pas générer soi-même un avis favorable.
3. Le rédacteur applique la spécification 01 pendant la rédaction et après les retouches, y compris les passes de français clair. La précision juridique prime. Préserver les termes exacts, les conditions, les réserves et les passages clairs. Éclairer l’effet d’un terme lorsque le contexte ne suffit pas. Préserver le fichier initial, les titres, liens et format. Consigner les passages repris et les limites dans la trace de réécriture. La commande `rewrite` enregistre une copie de cette trace et l’empreinte du rendu remis. Transmettre les points incertains. Aucune recommandation individualisée.
4. Après la dernière modification, refaire la couverture sur le texte livré. Demander au vérificateur la comparaison complète de la spécification 02, sur l’original, les données, le dernier texte et le rendu final. Inclure les nouvelles démarches. Conserver les autres passes du workflow. Toute retouche revient au rédacteur, qui reprend le passage et ses dépendances. Rejouer les trois contrôles après toute modification du texte ou du rendu.
5. Soumettre le même rendu à un lecteur de compréhension. Extraire de `paquet_lecteur` la consigne `introduction`. Donner d’abord cette seule consigne avec le titre et l’introduction. Consigner la réponse avant de donner `consigne` et la page entière telle qu’elle apparaît, FAQ incluse. Garder le code, le brief, l’original, les sources de travail et les autres avis hors de la session. Le lecteur explique les conditions avec des faits, des pièces ou des effets reconnaissables. Sa trace JSON contient deux objets, `introduction` et `page`. Chacun porte un `verdict` et un objet `reponses`. Pour chacune des rubriques `compris`, `verification`, `condition` et `limite`, enregistrer `question`, `reponse` et `passage` cité mot pour mot. Pour une réserve, ajouter le `motif` au niveau de la lecture. Un blocage déterminant de l’introduction reste ouvert même si le corps apporte la réponse. L’avis global est conforme seulement si les deux lectures le sont.

```sh
piloter_redaction assign --role verificateur --agent controle-1 --stage data --file dossier/data.md --sources dossier/sources.md
# Recueillir la réponse authentique et reprendre le token du paquet précédent.
piloter_redaction review --agent controle-1 --stage data --token "$jeton_data" --answer dossier/avis-data.md --trace dossier/preuves-data.md
piloter_redaction assign --role auditeur-omissions --agent audit-1 --stage omissions-donnees --file dossier/data.md --sources dossier/sources.md
piloter_redaction review --agent audit-1 --stage omissions-donnees --token "$jeton_omissions_donnees" --answer dossier/avis-omissions-donnees.md --trace dossier/preuves-omissions-donnees.md
piloter_redaction validate --stage data --file dossier/data.md
# Après les accords habituels et la dernière passe. --original donne le premier jet en création.
piloter_redaction rewrite --agent auteur-1 --file dossier/final.md --original dossier/premier-jet.md --render dossier/rendu.html --trace dossier/trace-reecriture.md
piloter_redaction assign --role auditeur-omissions --agent audit-1 --stage omissions --file dossier/final.md --sources dossier/sources.md --render dossier/rendu.html
# Transmettre le mandat à l’auditeur indépendant et enregistrer sa réponse et sa trace.
piloter_redaction review --agent audit-1 --stage omissions --token "$TOKEN_OMISSIONS" --answer dossier/avis-omissions.md --trace dossier/trace-omissions.md
piloter_redaction assign --role verificateur --agent controle-2 --stage final --file dossier/final.md --sources dossier/sources.md --render dossier/rendu.html
piloter_redaction review --agent controle-2 --stage final --token "$jeton_final" --answer dossier/avis-final.md --trace dossier/preuves-final.md
piloter_redaction assign --role lecteur-comprehension --agent lecture-1 --stage comprehension --file dossier/final.md --render dossier/rendu.html
# Transmettre la consigne isolée et l’introduction d’abord. Enregistrer la réponse avant la lecture intégrale.
piloter_redaction review --agent lecture-1 --stage comprehension --token "$jeton_lecture" --answer dossier/avis-lecture.md --trace dossier/trace-lecture.md
piloter_redaction validate --stage final --file dossier/final.md --render dossier/rendu.html
```

### Reprise des contrôles

La sortie `portes` indique les avis à obtenir. Pour une nouvelle mission juridique, `validate --stage data` exige le vérificateur et l’auditeur sur les mêmes données et sources. Les missions ouvertes sans le contrôle d’omissions des données conservent la porte annoncée tant que l’empreinte du profil correspond. La validation finale exige des avis indépendants concordants du vérificateur et de l’auditeur sur le même texte, les mêmes données et les mêmes sources. Le lecteur examine le même texte rendu. Les trois avis et le reçu de réécriture se rapportent au même rendu.

Si la mise à jour change l’empreinte du profil juridique, conserver l’ancienne mission, son original et ses preuves. Ouvrir une mission avec un nouvel identifiant et l’original déjà conservé. Reprendre les livrables utiles, obtenir de nouveaux avis `data` et `omissions-donnees`, enregistrer la passe 01 puis refaire les trois contrôles finaux. Les missions standard dont la configuration et le profil sont inchangés peuvent être reprises avec `resume`.

Un avis manquant ou incompatible bloque la validation. Après une modification, refaire `assign` puis `review` sur les pièces corrigées. Une mission demande un avis authentique par intervenant. Le rédacteur, le vérificateur, l’auditeur et le lecteur de compréhension sont distincts. Après une retouche, choisir une nouvelle session pour la première lecture. Une lecture de diagnostic peut précéder la validation des données. La passe finale invalide tout avis de lecture déjà remis.

Le fichier d’avis contient le verdict en première ligne sans balisage. S’il n’y a aucune anomalie, le vérificateur rend uniquement `CONFORME`. Les rapports internes de l’auditeur générique et la note du juge restent distincts. Pour `À CORRIGER`, `CRITIQUE` ou `INDÉTERMINÉ`, localiser le problème, le risque, la preuve ou son absence et la correction minimale. Reprendre le brief, les données ou la rédaction selon l’origine. Vérifier les dépendances, puis refaire `assign`, `review` et `validate` sur les versions corrigées. Aucune note éditoriale ne lève un blocage. Ne pas convertir un ancien verdict « VALIDÉ » en contrôle juridique.

## Journal et limites

`.editorial/missions/<id>/journal.jsonl` conserve les événements horodatés. `etat.json` conserve l’état, les empreintes et les avis associés à cette mission. Conserver ces dossiers privés, hors des pages livrées. L’archive ne tient pas lieu de signature numérique. Le script vérifie les fichiers et l’ordre des opérations journalisées. Le pilote garde la preuve de la transmission en deux temps et de l’identité des sessions. Il vérifie que la trace contient des réponses précises en plus des verdicts. La qualité des sources, du sens et de la compréhension reste à évaluer par les intervenants. Ne jamais présenter ce contrôle comme une certification par un juriste.

Une erreur renvoie 2. Un contrôle défavorable enregistré renvoie 3. Ne pas poursuivre la validation. Une configuration absente, inconnue, invalide ou modifiée bloque la délégation et la validation. Après un changement de profil, ouvrir une nouvelle mission et réexaminer les contrôles concernés.

## Configuration et extension

Le fichier local `config/editorial.yaml` utilise le schéma YAML plat strict ci-dessous. Il accepte les commentaires et les valeurs de profil simples ou entre guillemets. Ne pas deviner le profil d’un nouveau projet. Choisir uniquement un profil validé.

```yaml
version: 1
profile: standard
```

L’autre profil livré est `ymyl_juridique`. Pour en ajouter un, créer son entrée dans `references/profiles.json`, définir ses consignes par rôle et ses documents versionnés sous `references/profiles/<profil>/` avec leurs empreintes SHA-256. Réutiliser le mode `standard` ou `double_review` si le contrat convient. Un autre type de contrôle exige un mode et ses tests. Ne pas copier l’équipe. Lancer les tests en isolation avant activation.
