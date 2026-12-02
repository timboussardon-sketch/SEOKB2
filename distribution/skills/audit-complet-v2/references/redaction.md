# Rédaction d'un audit : la règle fondamentale et ce qui en découle

À lire avant la première ligne du rapport Word. Tout vient de corrections de Tim, datées. Les contrôles mécaniques correspondants sont dans `controles.md`.

## 1. La règle fondamentale (Tim, 29/09/2026)

Tim, 29/09/2026 au soir, en rejetant le style de tous les audits de la journée. Elle passe avant la méthode, avant le score, avant tout. Un audit qui ne la respecte pas ne se montre pas.

> « Arrête de parler comme une IA. Écris comme un expert SEO qui parle à un client : phrases simples, constats directs, pas de jargon inutile, pas de surjustification, pas de formulations du type "écart de contenu", "impact non démontré", "point de mesure" ou "correction certaine".
>
> Tu vois un problème → tu le dis. Tu sais quoi faire → tu donnes l'action. Tu n'as pas assez de données → tu le dis simplement.
>
> Pas besoin de transformer chaque constat en mini-thèse. »

Et, dans le même échange : **« FAIS DES PARAGRAPHES pour aérer les textes, c'est une règle fondamentale. »** Avec une capture d'un bloc de six phrases collées, légendée « interdit ».

Son diagnostic complet, à relire avant d'écrire : « Le problème n'est pas le fond, c'est la manière d'écrire. Tout est sur-structuré, sur-justifié et artificiellement précis. On sent le modèle qui veut prouver chaque phrase au lieu de simplement expliquer ce qui ne va pas. Il faut arrêter d'écrire comme un rapport qui cherche à se défendre devant un tribunal. Donne-moi les faits, ce qu'ils impliquent et ce qu'on fait. Point. »

## 2. Le registre, son exemple mot pour mot

> 56 pages ont juste « MARQUE » comme title → à corriger.
>
> 58 pages n'ont pas de meta description → à corriger, priorité faible.
>
> Les pages offres sont déjà solides → inutile de les gonfler davantage.
>
> Plusieurs chiffres marketing ne sont pas reliés à une preuve → ajouter la source ou le cas client.
>
> La page tarifs n'affiche aucun prix → tester une fourchette ou un prix d'entrée.
>
> Les H3 manquants et sauts H2 → H4 sont secondaires.

## 3. Des paragraphes, toujours

Un constat par paragraphe `<p>`, deux à trois phrases au maximum. Jamais six phrases dans le même bloc. Le découpage compte plus que la marge : un pavé reste un pavé avec 26 px autour.

Le format attendu est un constat suivi de son action, ligne par ligne : « 58 pages n'ont pas de meta description → à corriger, priorité faible », « la page tarifs n'affiche aucun prix → tester une fourchette ou un prix d'entrée », « les sauts H2 → H4 sont secondaires ». Un paragraphe qui enchaîne trois constats devient trois paragraphes (Tim, 29/09/2026, capture d'un bloc de huit lignes à l'appui : « interdit », puis « ET FAIS DES PARAGRAPHES pour aérer les textes !! c'est une règle fondamentale »).

Dans le rapport Word, un paragraphe est un bloc `p` de `rapport.json` : un constat par bloc. L'espacement vient du gabarit (`gabarit-rapport.docx`), il ne se règle pas dans le texte.

## 4. Ce qui est supprimé

**Les étiquettes de statut.** Plus de mesuré / déduit / hypothèse / non testable en tête de paragraphe ni en colonne de tableau, plus de légende qui les explique. Essayées le 29/09 à sa demande, rejetées le soir même : « les répétitions de "mesuré" sont typiques ». La rigueur reste dans le fond : on n'affirme pas une cause non démontrée, on écrit « à tester » ou « je ne sais pas pourquoi, il faudrait la Search Console ». On ne la balise plus.

**Les formulations qu'il a citées** : « écart de contenu », « écart de contenu face à ce qu'un prospect vient chercher », « impact non démontré », « ce n'est pas un frein SEO démontré », « correction certaine », « levier mineur », « point de mesure », « dans la SERP observée depuis le point de mesure », « un rôle que les autres pages n'ont pas ? ».

**Les interdits déjà en vigueur** : « laboratoire », le motif « X, mais Y » (Tim, 29/09/2026 : « ça fait très synthèse IA » ; deux phrases, ou « Seul problème : », « En revanche, », « lui, »), « Ce que j'ai vérifié », « Ma priorité », « sur le plan technique », « ce que Google voit réellement », « les anomalies qui restent touchent… », « le score de cette dimension est pénalisé surtout par… », « Ce n'est pas une validation de… », « selon la langue du navigateur » quand on peut le dire plus naturellement.

**Le vocabulaire de méthode** (Tim, 29/09/2026 : « Arrête de parler comme une IA. Écris comme un expert SEO qui parle à un client »). Interdits dans tout texte lu par le client : « écart de contenu », « impact non démontré », « point de mesure », « correction certaine », « portée stratégique », « gravité mesurée », « finding en trois temps », « non testable » partout où « je n'ai pas la donnée » suffit, et les termes de procédure du contrat business (portes, phases, capté, exposé, `investigate`, `retain`). Les statuts mesuré / déduit / hypothèse restent une discipline de raisonnement : ils se disent en français dans la phrase (« à vérifier », « c'est ma piste, pas une certitude »), ils ne s'affichent plus comme des étiquettes. La doctrine ne change pas, seule sa mise en mots change : on ne confond toujours pas une mesure et son effet, et chaque chiffre garde sa base.

**Le lieu de lecture des SERP comme réserve.** Depuis le 11/11/2026 les SERP se lisent depuis la France (lecture consignée dans `serp-fr/serp.txt`, voir `livrables.md` § 8). « 6e dans la SERP observée depuis le point de mesure », « 6e depuis les États-Unis » et la phrase de réserve par partie disparaissent. Une position s'écrit avec sa date : « 6e sur Google France le 11/11 ». Une SERP qui n'a pas pu être lue depuis la France ne se cite pas : « SERP non lue » dans la partie concernée, rien dans la synthèse. Une SERP lue depuis les États-Unis avec une recherche web ne remplace jamais la lecture France.

**Les noms de famille.** Jamais le nom de famille d'une personne dans un audit, l'initiale suffit.

## 5. Ce qui remplace

| Au lieu de | Écrire |
|---|---|
| « 6e dans la SERP observée depuis le point de mesure » | « 6e sur Google France le 11/11 » |
| « aucun prix : écart de contenu, test business, impact SEO non démontré » | « La page tarifs n'affiche aucun prix. À tester : une fourchette ou un prix d'entrée. » |
| « Un rôle que les autres pages n'ont pas ? » (en-tête du tableau Contenu) | « Fait doublon avec une autre page ? » |
| un paragraphe qui explique pourquoi on ne peut pas conclure | « à tester », ou « je ne sais pas pourquoi, il faudrait la Search Console » |
| « Dépendance : aucune. Test de validation : recrawl du graphe. Effort faible, confiance forte, risque faible. » | « On peut faire cette modification tout de suite. Ensuite, on relancera le crawl pour vérifier que les liens sont bien en place. » |
| « Ce qui se décide sans ces données / Ce qui attend des preuves » | « On peut déjà clarifier le rôle de ces deux pages. En revanche, on manque encore d'informations pour choisir les recherches à cibler ou décider de les fusionner. » |
| « 61 pages propres, mais l'accueil n'existe qu'après JavaScript » | « Indexation : 61 pages sans problème. L'accueil dépend entièrement du JavaScript. » |

Les trois familles **Corrections / Optimisations / Tests business** restent : elles trient les actions. Ne pas les commenter.

## 6. Écrire comme un consultant qui explique à son client (Tim, 28/09/2026)

Règle de rédaction fondamentale : écrire comme un consultant SEO qui explique à son client, pas comme un logiciel d'audit. Le client doit pouvoir reprendre le texte en rendez-vous sans traduire chaque phrase. Garder les chiffres, les URL, les exemples et la précision ; changer la manière de les expliquer : un langage naturel n'est pas une analyse moins détaillée.

Ne pas transformer une recommandation en succession d'étiquettes : pas de cases « dépendance », « confiance », « risque », « signal attendu » remplies systématiquement ; les limites et les vérifications s'intègrent dans les phrases quand elles apportent quelque chose. Verbes directs (« ajouter un lien », « vérifier les recherches », « expliquer la différence entre deux chiffres »), jamais d'abstractions (« établir le ciblage », « mettre les chiffres en cohérence », « appeler la candidature depuis elle »).

Pas de bénéfice commercial automatique : expliquer le lien concret avec le parcours du visiteur, sans promettre des clics ou des ventes. Distinguer une erreur confirmée d'un point à vérifier : « 100 entreprises accompagnées » et « 14 missions B2B » ne sont pas forcément contradictoires, il faut d'abord savoir ce que chaque chiffre recouvre.

## 7. Ne pas condenser toute l'analyse en quelques paragraphes (Tim, 28/09/2026)

Seconde correction le même jour : « Tu écris encore comme une IA qui cherche à condenser toute son analyse en quelques paragraphes. Je ne veux PAS de ça. » Le principe pour tout le rapport : **n'essaie pas de montrer tout ce que tu as analysé, fais comprendre ce que tu as trouvé.** Les données prouvent le constat, elles ne deviennent pas le texte.

- Une idée principale par phrase. Phrases courtes.
- Commencer par le constat le plus important, puis les chiffres qui permettent de le comprendre, puis pourquoi c'est un problème seulement quand ce n'est pas évident, puis ce qu'il faut faire (une liste « À faire » numérotée en fin de section).
- Ne pas mettre toutes les nuances, preuves et réserves dans la même phrase. Ne pas répéter « Google », « indexation », « pages » quand le contexte est évident.
- Aucun paragraphe n'est une démonstration méthodologique. Méthode et limites vont dans une petite note séparée, seulement quand elles sont nécessaires.
- Pas de gras au milieu de longs paragraphes pour fabriquer une hiérarchie. Pas de ton « expert » : précis et normal.

L'exemple attendu par Tim, à reproduire pour chaque partie du diagnostic (constat → chiffres → problèmes → À faire → phrase de clôture) :

> Dans l'ensemble, l'indexation du site est bonne. Sur les 30 pages présentes dans le sitemap, 22 sont indexées.
>
> Aucun problème technique majeur ne bloque Google : les 30 pages répondent correctement, aucune n'est bloquée par le robots.txt et les 5 pages analysées en détail peuvent bien être explorées et indexées.
>
> Le problème concerne surtout 8 pages du sitemap qui ne sont toujours pas indexées. Deux sont des pages d'offre, donc je commencerais par celles-ci.
>
> Il y a aussi un problème à corriger sur certaines versions FR/EN : 3 pages ne répondent pas de la même manière selon la langue du navigateur.
>
> Enfin, 76 anciennes URL redirigent aujourd'hui vers une page d'offre sans rapport avec leur ancien contenu. Il faudra revoir ces redirections plutôt que de toutes les envoyer au même endroit.
>
> ### À faire
> 1. Vérifier pourquoi les 2 pages d'offre ne sont pas indexées et les traiter en priorité.
> 2. Corriger le comportement des versions FR/EN.
> 3. Reprendre les 76 anciennes URL et décider lesquelles doivent être redirigées, supprimées ou conservées.
>
> Sur les 30 pages du sitemap, 22 sont donc correctement indexées. Le problème existe. Il est concentré sur quelques groupes d'URL bien identifiés.

Ce qu'il remplace : « Google indexe correctement la majorité de ce que vous lui déclarez : 22 des 30 pages du sitemap sont indexées, les 30 répondent normalement sans rien lui interdire, le fichier robots.txt n'exclut rien, et les cinq pages étudiées sont impeccables, y compris dans ce que Google voit réellement de leur contenu. »

Le ton attendu pour une action, exemple donné par Tim :

> **1. Ajouter des liens vers les pages Audit SEO et Bootcamp**
> Sur les 30 pages analysées, aucune ne contient de lien vers /audit-seo/. Pourtant, la page /methode/ présente déjà l'audit comme la première étape de l'accompagnement. C'est un endroit logique pour proposer au lecteur de découvrir cette offre.
> Pour le Bootcamp, le seul lien vers /bootcamp/ vient du plan du site. Le menu « Bootcamp », présent sur 26 pages, envoie directement vers la candidature, sans passer par la page de présentation.
> Je te recommande donc d'ajouter un lien vers l'audit depuis /methode/ et /systeme/, puis de faire pointer le menu vers /bootcamp/. Le visiteur pourra ainsi découvrir le programme avant d'accéder à la candidature.
> Ces modifications peuvent être faites dès maintenant. Une fois les liens ajoutés, on relancera le crawl pour vérifier qu'ils pointent bien vers les bonnes pages.

Cette règle s'applique au rapport Word et à tout texte lu par le client.

## 8. L'ordre de lecture est celui de l'impact (relecture d'expert, 28/09/2026)

Constat brut → impact business → diagnostic → preuve → action → limite de la conclusion. Chaque partie du rapport s'ouvre sur un diagnostic que le client comprend en quinze secondes (« Indexation : 3 pages d'offre ne sont pas indexées », puis la ligne de chiffres), pas sur un relevé technique. Les findings se classent impact business → problème SEO → anomalie technique, jamais sitemap → indexation → canonical.

Quand les données éliminent déjà une hypothèse pour une page (12 liens entrants et non indexée : ce n'est pas le maillage), les cas se dissocient page par page avec leur signal principal et leur action, au lieu d'une recommandation générique. Un score qui surprend (« 22 sur 29 indexées, pourquoi 34 ? ») affiche sa raison principale à côté de lui. Une cause déjà comptée dans un finding n'est pas un second finding. Pas d'accumulation de problèmes : la conclusion juste est souvent « la majorité fonctionne, les anomalies restantes touchent des pages commerciales », plus précise et plus inquiétante pour les bonnes raisons. Les constats qui répondent à une autre question (des requêtes business sans impression relèvent des mots-clés, pas de l'indexation) changent de partie.

La synthèse applique cet ordre à l'audit entier : ce que le site vend, les angles business, ce qui bloque ces pages, l'ordre de production (`livrables.md`). Aucun score dans le rapport.

## 9. Une mesure, son effet, sa cause (Tim, 28 et 29/09/2026)

**Un fait mesuré n'est pas automatiquement un frein SEO démontré** (28/09). Chaque finding s'écrit en trois temps : observation prouvée → conséquence ou risque justifié → bénéfice attendu de la correction. « Aucun H1 détecté » est un fait ; « cela bloque la progression SEO » est une interprétation à justifier. Seul un finding complet pèse sur le score ou déclenche une action. L'audit ne cherche pas à être plus volumineux, il cherche à choisir la bonne action.

Trois règles mères du 29/09 (relecture d'un audit) :

- **Une observation certaine ne rend pas son impact SEO certain.** Un prix absent, un H1 → H3, un contenu rendu côté client sont des mesures ; leur effet sur le classement est une déduction ou une hypothèse, et se dit comme tel. Seule une gravité mesurée retire des points, jamais un effet supposé.
- **Une corrélation dans la SERP ne s'écrit jamais comme une causalité sans preuve.** « 3 liens internes » et « absente des 9 premiers » sont deux mesures ; « absente parce que 3 liens » est une hypothèse à tester (renforcer, puis relire la SERP). Formulation imposée : « hypothèse à tester », jamais « explique », « à cause de », « les 3 liens qu'elle reçoit, peut-être ».
- **Une métrique a une définition unique et une valeur cohérente dans tout le rapport.** Un comptage de mots (contenu principal, hors menu, pied et bandeaux, code initial ; accueil rendu client : « 0 → 2 849 »), une position, un temps serveur gardent la même définition d'un bout à l'autre du rapport. Trois mesures « serveur » existent et ne se confondent pas : premier octet depuis mon poste (Lighthouse, navigation complète), traitement serveur seul (`server-response-time`, ligne source des cartes), premier octet du test Google (mesuré depuis le réseau de Google, contre un cache). Le rapport les nomme et dit laquelle il utilise.

Applications :

- **Le mot « laboratoire » est interdit.** Écrire « test », « test Google » (PageSpeed Insights), « depuis mon poste » (Lighthouse local). Phrase fixe sans terrain : « Expérience réelle non évaluée ; les mesures de test, elles, sont disponibles. »
- **Rendu côté client** : écrire « le contenu principal et les liens de l'accueil dépendent du JavaScript », jamais « l'accueil dépend entièrement du JavaScript » (le menu et le H1 sont dans le code initial).
- **Pondération des défauts** : un défaut Hn mineur (H1 → H3 sans H2) vaut −2 au plus sur sa dimension à 10 %, jamais −5 ; il ne pèse pas comme un rendu client ou un défaut d'architecture. L'absence de prix, une promesse absente, un contenu que les pages affichées donnent et pas le site : opportunité business ou test à proposer, jamais « le problème principal », jamais une pénalité (29/09 : −12 retirés pour un prix absent, refusé).
- **Les recommandations se classent en trois familles** : **Corrections** (défaut mesuré, résultat certain : texte de démonstration lu par Google, rendu serveur du contenu principal, formules absentes de la page qui les vend), **Optimisations** (amélioration attendue, résultat à observer : renforcement du maillage, H2 manquant), **Tests business** (contenu et conversion, hors score : ajout de prix, page prix). Un rapport qui met le prix en Correction SEO certaine est faux.
- **Maillage** : jamais « 90 à 110 liens sortants diluent tout ». Écrire sur la hiérarchie et la distribution : « la hiérarchie des liens ne suit pas celle des offres », « la page hiérarchise ce qu'elle relie ».
- **SERP** : la même requête, au mot près, partout : « développeur web freelance site vitrine sur mesure » ne devient pas « site vitrine sur mesure » deux parties plus loin. Une SERP locale (ville, département) se lit avec la requête telle que le prospect la tape.

## 10. Discipline de précision (Tim, 26 et 27/09/2026, leçons de l'audit fusionn.co)

- **Cohérence numérique entre bases.** Chaque pourcentage ou ratio nomme sa base (sur combien de pages, quel périmètre) ; deux chiffres voisins restent arithmétiquement compatibles avant publication.
- **Un échantillon ne devient jamais une conclusion globale sans le dire.** 4 pages sur 22 confirmées « inconnues de Google » : le problème est confirmé sur les 4 testées, pas sur les 22. Le gabarit commun justifie de vérifier le reste en priorité, jamais d'extrapoler.
- **Une métrique répond à la question de sa section.** Une URL rejoint le sitemap sur une question binaire (canonique, indexable, voulue dans Google), pas sur ses impressions ou ses liens entrants.
- **Une classification d'outil tiers se décompose en faits.** Le `coverageState` de Google est une étiquette : statut HTTP observé, contenu servi, canonical calculé, puis l'étiquette, quatre faits distincts.
- **La sévérité suit la preuve d'impact.** Un mismatch de canonicalisation est une incohérence à nettoyer, pas une catastrophe, sauf preuve chiffrée. Citer la recommandation officielle de Google quand elle existe plutôt qu'assumer le pire.

## 11. Règles d'écriture du rapport

Chaque information est typée FACT, HYPOTHESIS ou ACTION ; un problème existe une seule fois, les observations qui en parlent fusionnent ; une anomalie n'est pas une priorité par défaut ; les pages business et les tendances GSC passent avant les anomalies techniques secondaires ; jamais de recommandation automatique de fusion, 301, suppression, réécriture ou création de page ; Google n'est jamais anthropomorphisé. Priorisation selon la doctrine de la bibliothèque : élagage en 301 jamais en 410 quand une page équivalente existe, meta tags en levier mineur, jamais d'achat de lien.

Aucun ID technique ni mot anglais (low / medium / high) ; la certitude affichée ne dépasse jamais la couverture des données (« aucun problème majeur détecté sur les URL inspectées », pas « Sain ») ; aucune action sur une page dont les requêtes ne sont pas connues (« à vérifier ») ; le nombre de mots seul n'est jamais un problème. Longueurs : diagnostic 70 mots, 4 chiffres, 3 problèmes de 40 mots, 6 actions, 3 opportunités de 35 mots, le reste replié. Ton factuel, mots bannis de Tim respectés, pas de tiret cadratin, aucune des cinq formules filtrées par la méthode du 23/09 (§ 57 à 60 de `wiki/methodes/rapport-audit-seo-format.md`).

## 12. Le texte d'accompagnement

Seulement si l'utilisateur veut un texte pour transmettre lui-même le rapport : même registre, un écran, les deux premiers angles de la synthèse en une phrase chacun et la première ligne de l'ordre de production. Les mots sont ceux du rapport : le lecteur doit retrouver dans le fichier ce que le texte annonce.

## Dans les mots du client (rapport Word)

Les quatre écarts du pilote ne s'écrivent jamais « écart » dans le rapport : « ce qu'un acheteur cherche et ne trouve pas », « une recherche sans page », « une promesse sans preuve montrée », « une page sans moyen de demander un devis ». Les actions sont à l'infinitif (« Ajouter trois chantiers… »), le client est vouvoyé quand on s'adresse à lui. Aucun concurrent du client n'est nommé : on écrit « deux annuaires », « un magazine de décoration ». Le mot « visibilité » se remplace par ce qu'on mesure : positions, citations, demandes. Dans le rapport Word, un paragraphe est un bloc `p` de `rapport.json` : un constat par bloc ; l'espacement vient du gabarit.
