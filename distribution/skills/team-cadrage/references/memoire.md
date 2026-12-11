# Mémoire, état et reprise

1. Découvrir les chemins réels à partir de l'index et des règles du projet. Réutiliser le dossier client et la base commerciale canonique ; pas de migration automatique.
2. Les sources brutes dans `raw/` restent inchangées. La connaissance validée est dans `wiki/` selon la convention effective. L'index et `wiki/log.md` sont actualisés seulement si la convention locale le prévoit et le lot est autorisé.
3. En l'absence d'emplacement canonique, proposer `wiki/cadrage/<client-slug>/` avec `cadrage.md`, `baseline-gsc.md`, `angles-candidats.md`, `handoff.md`. Liens vers les faits et documents existants plutôt que copie. Ne pas inventer de chemins vers le CRM, la GSC ou le runtime.
4. État minimal : client, périmètre, version du dossier, statut, mode, sources datées, références de versions, GO 1/2/3 (date, version, approbateur si disponible, périmètre du GO), GO d'écriture de base distinct, questions ouvertes, dépendances. Réutiliser le registre du runtime s'il existe ; sinon le tableau des validations du dossier suffit. Pas de base d'état concurrente.
5. Les agents proposent des sorties en lecture seule ; CAD-00 et le skill propriétaire écrivent uniquement le lot autorisé. Avant écriture, comparer versions ou empreintes réelles, relire les modifications, noter les échecs partiels. Un GO ne vaut que sur la version présentée. Pas d'approbation implicite.
6. En révision, identifier faits/mesures touchés, versions de livrables consommatrices, proposer un diff et rouvrir les validations concernées. Préserver les autres phases. Le statut ne lance aucune tâche ni écriture.

## Confidentialité

Ne pas copier de coordonnées, identifiants secrets ni extraits CRM inutiles dans les livrables. Respecter autorisations d'accès et droits de publication. Distinguer utilisable en interne et publiable. Aucun transfert externe, aucun email, aucune publication automatique.
