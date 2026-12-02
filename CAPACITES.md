# Capacités et limites de SEOKB2 2.6.0

| Composant | État et prérequis |
|---|---|
| Installation, sauvegarde, diagnostic, mise à jour | Python 3.10+ et Git ; accès GitHub pour mise à jour |
| Dashboard local et recherche de notes | Python standard ; recherche textuelle ; aucune base vectorielle requise |
| Base SEO | Corpus filtré du 5 novembre et références du pack élèves 1.5.6 ; certains anciens liens restent hors corpus |
| Skills SEO | Pack élèves 1.5.6 adapté ; les scripts métier conservent leurs dépendances propres |
| Stratégie GEO | Pilote distribué en dix étapes ; collecte réelle conditionnée aux outils disponibles et aux autorisations de coût |
| Team stratégie | Python 3.10+ et Claude Code (`claude`) ou Codex (`codex`, connexion ChatGPT) dans le PATH ; chaque mission d'un spécialiste consomme l'accès de l'élève à cet agent ; spécialistes en lecture seule sur le coffre, le coordinateur enregistre leurs livrables ; testée sur macOS, avec un faux agent et un appel réel de Claude Code |
| Team mots-clés | Claude Code : le pilote est la session, les six agents sont des sous-agents de `.claude/agents/` ; Python 3.10+ pour le suivi d'état ; volumes seulement depuis un export Keyword Planner ou la Search Console de l'utilisateur ; suivi d'état et installation testés, aucune exécution complète des 14 étapes sur un cas réel dans cette version |
| Team audit | Claude Code : le pilote est la session, les cinq agents sont des sous-agents de `.claude/agents/` (dont `audit-analyse`, lancé une fois par skill d'analyse) ; Python 3.10+, `curl`, `python -m pip install jsonschema` et pandoc pour le rapport Word ; Chrome pour le rendu, Lighthouse (Node 18+) pour la vitesse, Playwright pour les captures et le relevé consultant, clé `PAGESPEED_API_KEY` pour les données de terrain : chaque outil absent laisse sa mesure « non disponible » ; SERP Google France relevées par l'élève, volumes depuis ses exports Keyword Planner, relevé de citations IA seulement avec un outil qu'il connecte ; rien n'est publié ni envoyé ; installation, suivi d'état, collecte, contrôle des analyses et génération du rapport Word testés sur macOS (rendu relu dans Pages), aucun audit complet mené par les agents sur un cas réel, non testé sous Windows |
| Dossier d'opportunités chiffré | Le validateur requiert `python -m pip install jsonschema` ; un dossier qualitatif n'en a pas besoin |
| Citations IA | Panel et analyse utilisables ; service privé de Tim absent ; connecter un outil ou fournir des observations |
| GSC, SERP, navigateurs, API | Accès de l'élève à configurer ; aucune donnée collectée par l'installation |
| Veille arXiv | Collecte manuelle par les outils web disponibles ; pas de runner personnel |
| Agent prospect | Code dans `.seokb/base/agent-prospect/`, à copier hors du coffre ; Node.js et PostgreSQL local ; simulation sans clé ; mode réel : clé API Claude ou Claude Code ; envoi : compte Resend de l'élève ; aucun envoi sans son clic |
| Annonce des mises à jour | Vérification au démarrage de Claude Code, une fois par jour ; Git et accès au dépôt ; silencieuse si à jour |
| Brief du matin, réponse à un fil | Skills sans dépendance ; lisent le coffre ; messagerie et agenda seulement par un connecteur que l'élève autorise ; rien n'est envoyé ; aucune tâche planifiée |
| Sauvegarde du coffre | Python standard ; destination choisie par l'élève (dossier synchronisé ou disque externe) ; archive non chiffrée ; planification à faire soi-même |
| Alertes Search Console et récap du jour | Python standard ; alertes : identifiants OAuth Search Console de l'élève en lecture seule (`GSC_CREDENTIALS`) ; envoi : Gmail de l'élève (mot de passe d'application) et/ou WhatsApp via CallMeBot (service tiers, le texte y transite) ; récap condensé par `claude` s'il est dans le PATH, sinon liste brute ; tâche horaire posée seulement sur accord (Mac, Windows, Linux) ; planification testée sur macOS, Windows et Linux non testés ; envois Gmail et WhatsApp non testés avec un compte réel dans cette version |
| Index vectoriel, routines, newsletters, campagnes et listes de prospection de Tim | Références historiques archivées ; non installées et non promises comme actives |

La validation de cette version porte sur l'installation, la migration, la conservation des fichiers, les conflits, le diagnostic, la navigation locale et la team stratégie (coordinateur, contrats, enchaînement des phases, provider avec faux agent, un appel réel de Claude Code sur un cas fictif). Elle n'atteste pas une exécution complète de chaque workflow SEO ni une collecte externe. Les nouvelles évolutions métier du coffre de Tim qui ne figurent pas dans le pack portable sont conservées comme références historiques, sans promesse d'exécution.
