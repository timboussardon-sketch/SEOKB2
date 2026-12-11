# base-commerciale-client — v1.0.0

Skill Claude Code pour SEOKB2 : mémoire commerciale sourcée, entretien client avant rédaction et juge de crédibilité commerciale. Les trois modes partagent un registre de faits et de sources unique par client.

## Installation manuelle

Extraire **le dossier entier** `base-commerciale-client` (pas seulement SKILL.md). Le placer dans l'un des dossiers suivants, après vérification qu'aucun skill homonyme n'existe :

- Projet SEOKB2 : `<racine-projet>/.claude/skills/base-commerciale-client/`
- Personnel : `~/.claude/skills/base-commerciale-client/`

Choisir une seule portée. Respecter la convention du dépôt si celui-ci possède un mécanisme d'installation/distribution dédié. Ne pas écraser un skill existant sans comparer et valider le diff. Aucun paquet Python, MCP ni API payante n'est requis.

Ouvrir Claude Code dans le projet/vault, puis lancer par exemple :

```text
/base-commerciale-client initialiser <nom-du-client>
/base-commerciale-client actualiser <nom-du-client> <source-ou-changement>
/base-commerciale-client consulter <nom-du-client> <sujet>
/base-commerciale-client entretien <nom-du-client> <page-ou-sujet>
/base-commerciale-client juge <nom-du-client> <fichier-ou-URL>
/base-commerciale-client complet <nom-du-client> <sujet-ou-page>
```

L'utilisation en langage naturel est également prévue par la description. Le skill prépare les modifications et attend la validation ; il n'installe pas de fichiers client automatiquement.

## Contenu

- `SKILL.md` : orchestration et règles de sécurité/provenance.
- `references/` : schéma du vault, entretien, juge et contrats d'intégration.
- `assets/` : cinq modèles Markdown prêts à adapter au vault réel.
- `evals/scenarios.md` : vingt scénarios d'acceptation à exécuter sur un coffre de test.

## Intégration et limites

Architecture conçue selon les conventions connues de SEOKB2 (raw immuable, wiki, log, preuves, validation humaine). Le chemin `wiki/commercial/<slug>/`, la grille commerciale à six critères et les seuils 8,5/10 et 7/10 sont des propositions v1, pas des conventions existantes vérifiées. Le skill respecte les conventions réelles si elles existent et demande une validation avant toute migration ou intégration. Aucun fichier local de votre SEOKB2, aucune team ni aucun routeur n'a été modifié. Les contrats d'intégration restent à brancher et les tests comportementaux Claude Code restent à exécuter.

Sources de conception : le playbook « How to do AI SEO so well it feels ILLEGAL » fourni par l'utilisateur (attributs, entretien, brand facts file, crédibilité) ; conventions SEOKB2 connues ; format Agent Skills : https://agentskills.io/specification ; documentation Claude Code : https://code.claude.com/docs/en/skills . Aucun résultat de ce playbook n'est présenté comme preuve universelle de performance.
