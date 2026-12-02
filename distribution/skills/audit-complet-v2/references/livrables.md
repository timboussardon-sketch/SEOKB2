# Les livrables : dashboard, onglets, rapport

## 1. Le dashboard : coque et mécanique

Servi en local (`dashboard.html`), avec le rapport de pré-décision qui l'alimente. Sans lui, l'audit n'est pas terminé.

**Référence pixel perfect : `reference-dashboard-organikk-co.html`**, dans le dossier du skill (audit organikk.co du 28/09/2026, 5 pages, version 8 publiée). Tim, 28/09 : « c'est pixel perfect ce que chaque audit doit donner ». Chaque audit part de ce fichier, en garde la coque telle quelle (CSS, sidebar, cartes, tableaux, pastilles, infobulles `.aide`, blocs repliés `details.repli`, JS de navigation, retouche visuelle du 28/09 : cartes-liens sans soulignement, nombres à 44 px, légende courte puis détail en gris, pastilles du profil en lignes, ombres douces) et ne remplace que le contenu. Ne jamais redessiner la DA. `assemblage-exemple-organikk-co.py` montre comment le contenu de chaque vue a été injecté dans la coque (`view(n, html)`) : reproduire cette mécanique, pas réécrire l'HTML à la main. Toute correction demandée sur un onglet se répercute dans le skill dédié ET dans la référence, qui remplace la précédente.

Le Résumé de la référence date d'avant le 11/11/2026 : son ordre (score en tête) n'est plus celui du § 4. Le premier audit produit avec le Résumé en quatre blocs devient la référence de cet onglet et s'inscrit ici.

`vues.py` expose `SITE`, `DATE`, `SOUS_TITRE`, `GSC`, `RESUME_TXT`, les déclarations du contrat, `V[0]` à `V[7]`, `V[9]`, et `V[8]` en mode engagé. Dans une f-string, écrire `{minis(...)}`, jamais `""" + minis(...) + """` (29/09 : les `{R['g_min']}` sont sortis tels quels sur un audit) ; doubler les accolades d'un bloc CSS.

## 2. Les onglets, dans l'ordre

| # | Onglet | Mode | Ce qu'il porte |
|---|---|---|---|
| 0 | Fiche d'identité | tous | § 3 |
| 1 | Résumé | tous | quatre blocs business, score replié, § 4 |
| 2 | Indexation (« Indexabilité » sans Search Console) | tous | § 5 |
| 3 | Liens internes | tous | § 6 |
| 4 | Contenu et pertinence | tous | § 7 |
| 5 | Vitesse | tous | § 8 |
| 6 | Données structurées | tous | § 9 |
| 7 | Mots-clés business | tous | § 10 |
| 8 | Analyse (affiché sous Résumé) | engagé | `analyse-suivi.md` |
| 9 | Stratégie GEO | tous | § 11 |

Chaque onglet suit le gabarit de son skill dédié ; ce fichier assemble, il ne les duplique pas. Chaque onglet 0 à 7 s'ouvre sur des mini-cartes puis un graphique (§ 12), puis un diagnostic lisible en quinze secondes (`redaction.md` § 8).

## 3. Fiche d'identité (V[0])

Titre « site : N pages auditées, sur M déclarées au sitemap », périmètre avec les bases nommées, « ce que le site dit de lui-même » (table : promesse, hébergement, robots), familles de pages avec leur nombre, « ce que le demandeur a déclaré » (offre à développer, type de demande attendue, date ; ou « rien déclaré »), dans un bloc séparé de la promesse affichée ; les pages du périmètre (avec impressions / clics / position quand la Search Console est là) ; « comment cet audit a été mené » ; sources datées : crawl, Lighthouse, PageSpeed, Keyword Planner, SERP Google France (lecture consignée dans `serp-fr/serp.txt`, date), relevé citations IA (date, passages). Markdown simple (`.markdown`). Avec le contrat business, l'assembleur ajoute en fin de Fiche le bloc « Contexte et périmètre business » du contrat (périmètres, offres).

Arachnide : accès des robots de recherche et d'IA selon le robots.txt, présence d'un `llms.txt`.

## 4. Résumé (V[1]) : quatre blocs, lus en 60 secondes (Tim, 11/11/2026)

Le prospect lit d'abord ce que l'audit a trouvé pour son activité. La technique vient après, au service des pages nommées. Décision du 11/11 (audit du skill, proposition 1), qui applique les corrections du 28/09 (« il faut une roadmap complète des mots-clés qu'on va attaquer »), du 23/09 (synthèse en cinq sections, lue en 60 secondes) et du 11/11 (« des pages à créer ou des mots-clés à attaquer »).

Ordre fixe :

**Bouton « Copier le résumé pour Claude »** en tête, texte brut `RESUME_TXT` : les quatre blocs, puis le score et la confiance.

**Mini-cartes** (4) : pages lues · recherches mesurées (Keyword Planner) · recherches où le site est dans les 10 premiers sur Google France · pages à créer ou à renforcer. La phrase dit ce que le chiffre veut dire pour le client.

**Bloc 1 · Ce que le site vend, et à qui.** Un h2 qui nomme l'activité (« Un cabinet d'audit énergétique pour copropriétés, à Lyon »). Trois à cinq lignes : les offres lues sur le site (page, promesse citée mot pour mot), les marchés et segments servis d'après le site, et ce que le demandeur a déclaré (`demande.json`) quand il l'a fait. Chaque ligne a son URL. Ce que le site dit de lui-même et ce que le client a déclaré restent séparés ; sans déclaration, les offres sont des hypothèses et le texte le dit (« d'après vos pages »).

**Bloc 2 · Deux ou trois angles business.** Un h2 qui nomme ce que le prospect y gagne, avec le type de demande (devis, rendez-vous, vente, inscription) déclaré ou lu. Une carte (`.card`) par angle, h3 « Segment : proposition », puis en paragraphes courts :

1. le segment servi et l'offre concernée ;
2. la preuve sur le site (page, extrait cité) ;
3. le manque : ce qu'un prospect de ce segment cherche et ne trouve pas sur la page ;
4. la page à créer ou à renforcer, nommée (URL existante, ou URL proposée) ;
5. le mot-clé : mesuré (volume Keyword Planner et date) ou en hypothèse, dit comme tel ; qui est sur Google France sur cette recherche (type de page dominant, position du site ou « absent des N premiers », Aperçu IA ou non, date) ;
6. ce que l'IA répond aujourd'hui sur la question, quand le relevé citations existe.

Trois angles au plus. Un angle sans preuve sur le site n'existe pas. Le bloc est écrit par le rédacteur depuis `releve-business.json` ; l'intégration du contrat n'écrit pas ce texte.

**Bloc 3 · Ce qui bloque ces pages.** Un h2. Pour chaque page nommée au bloc 2 : ce qui, dans les onglets 2 à 6, l'empêche d'être lue, trouvée ou crue (non indexée, deux liens entrants, affichage en 6 s, title générique, données structurées fausses), un constat par paragraphe au format « constat → à faire », avec le lien vers l'onglet. Ce qui ne touche pas ces pages reste dans son onglet.

**Bloc 4 · Ordre de production.** Un h2. Liste numérotée, quatre à six lignes : page par page, ce qu'on fait en premier et pourquoi (correction préalable, preuve à ajouter, page qui en alimente une autre). Jamais de date ni de semaine : la capacité du client est inconnue (contrat : `capacity_unknown`). Pour un client engagé, la roadmap de l'onglet Analyse remplace ce bloc.

**Sans Search Console** : le bloc `_SANS_GSC` de l'assembleur vient ici (`<!-- sans-gsc -->` dans la vue).

**Replié, « Santé technique et on-page du périmètre audité »** (§ 13) : carte Site avec le score dans l'anneau et la confiance à côté ; tableau dimension / score / poids / contribution / confiance avec infobulles ; ce que mesure la confiance et son échelle ; barres « où chaque sujet en est, sur 100 » ; « Ce qui bloque » (toutes dimensions, barres, infobulle par ligne) ; « Sortie visible de chaque phase » (§ 14) ; « Ce que cet audit ne peut pas voir » (dont « Autorité externe non évaluée ») ; analyses conditionnelles ouvertes ou non et pourquoi (§ 15).

**Replié, « Dossier business : sources, mesures et décisions proposées »** : rendu du contrat, ajouté par l'assembleur.

Ce qui sort du Résumé : « État par zone » (méthode du 23/09 § 8 : chaque onglet ouvre sur son diagnostic), « La question centrale », « Les trois actions » et « Les autres actions » (les blocs 3 et 4 les remplacent), « Ce qui progresse » (dans l'onglet 7, avec Search Console).

## 5. Indexation (V[2])

`indexation-check`, section « La preuve, la conclusion et la priorité doivent correspondre » (28/09). Titre en diagnostic, ligne des comptes, paragraphe lisible en quinze secondes avec la raison du score, périmètre ; findings en trois temps classés par impact avec les cas dissociés page par page (table page / rôle / signal principal / action) ; « Ce qui ne bloque pas » (hors sitemap = constat, champ `indexed` obsolète exclu) ; conclusion ; preuves repliées (inspection Google de tout le sitemap en deux colonnes sitemap / pages référentes, contrôles HTTP-robots-404, rendu sur deux versions comparées texte et destinations, état HTTP actuel des URL hors sitemap) ; ce que les données ne permettent pas de conclure. Vérifications ouvertes terminées avant livraison, ou périmètre assumé dans le titre. Actions manuelles et sécurité : non vérifiés, interface requise. Le verdict peut être « aucun défaut confirmé ».

**Sans Search Console, l'onglet s'appelle « Indexabilité »** dans la barre latérale (`assemble.py` le fait quand `GSC=False`), la carte, le tableau du score et le titre de l'onglet. Il mesure ce qui peut empêcher l'indexation, pas l'indexation. Formule : « N pages sans blocage technique d'indexation détecté », jamais « sans problème d'indexation ». Les adresses inventées se jugent sur le **code HTTP** (404 ou 410 vérifié dans `soft404.txt`), jamais sur l'affichage d'une page « introuvable ».

Arachnide : noindex, canonicalisées vers une autre adresse, indexables absentes du sitemap, redirections internes, sur le crawl libre ; défauts hreflang (retour, auto-référence, x-default, cible en erreur) si le site a plusieurs langues.

## 6. Liens internes (V[3])

`maillage-systeme` (piliers, hubs, orphelines, impasses, ancres ; comptage par sources distinctes et liens du corps) chaîné avec `maillage-interne-gsc` (hiérarchie mère / fille, pages fortes sous-liées, tendances). Table des liens du corps par page (entrants, sources, ancres, navigation, sortants), ce que Search Console ajoute, priorités par rang justifié (observation, conséquence, bénéfice, test). Pas de score. Les pages nommées au bloc 2 du Résumé ont leur ligne.

Arachnide : Link Score (PageRank interne sur les pages du crawl libre, à dire comme tel), liens entrants distincts, liens depuis un contenu, profondeur ; pages liées seulement par le menu ou le pied de page ; un seul lien entrant.

## 7. Contenu et pertinence (V[4])

`seo-contenu-pertinence` sur les pages business prioritaires et un échantillon motivé des autres familles (intention et format lus sur la SERP France, question importante sans réponse, crédibilité des affirmations qui pèsent, title et meta systématiques), chaîné avec `seo-structure-hn` sur le sitemap complet (huit observations Hn, gravité jamais automatique). Aucune page notée sans savoir quelle version a été lue.

**Tableau page par page, en-têtes en mots de client** (Tim, 29/09) : Page · Ce que Google affiche sur cette recherche · Ce qu'est la page · Ce qu'un prospect cherche et ne trouve pas · Chiffres et promesses sans preuve · Fait doublon avec une autre page ? · Titre et description dans Google · Verdict. Jamais « Question sans réponse », « Affirmations sans appui », « valeur propre », « intention » (29/09 : « on comprend rien »). Puis ce qui bloque en trois temps, ce qui n'est pas retenu, le sous-contrôle Hn en table.

## 8. Vitesse (V[5])

`seo-core-web-vitals`, gabarit « Output obligatoire » : terrain d'abord (**LCP / INP / CLS au 75e percentile**, périmètre URL ou origine, mobile ou ordinateur, 28 jours) pour l'évaluation, Lighthouse pour le diagnostic (LCP décomposé, alerte redirections). Mobile par défaut, ordinateur si l'usage ou les résultats le justifient. Sans terrain : « Expérience réelle non évaluée ; les mesures de test, elles, sont disponibles. »

**En cartes de score, pas en tableau de chiffres** (Tim, 29/09). `cartes.py` : `cartes_terrain(mobile, desktop, note)` donne une carte par mesure réelle (affichage, réactivité, stabilité) ou une carte « n. d. » ; `cartes_pages(pages, principal)` donne une carte par page avec le score en gros, le temps d'affichage, puis ordinateur, mon poste, serveur et ce qui bloque en ligne source. Les tableaux restent possibles en complément replié, jamais seuls.

En plus des cartes, un tableau « D'où vient le temps, page par page » : élément principal (nœud LCP, `lcp-breakdown-insight` de Lighthouse 13), premier octet, délai de chargement, durée de chargement, attente du rendu, affichage. Un élément texte a délai et durée à 0, le dire. Le texte parle du « H1 » ou du « paragraphe principal », pas du « titre » (ambigu avec le title). Puis qualité de la mesure (variance, mesures écartées), priorités, non retenu, ce que la mesure ne permet pas de conclure.

Arachnide : poids du HTML (> 500 Ko), images > 150 Ko avec le nombre de pages qui les affichent, pages avec images sans dimensions.

## 9. Données structurées (V[6])

Pas de skill d'audit dédié. Trois contrôles, sur les pages business prioritaires et un exemplaire de chaque gabarit :

1. **Validité technique** : JSON-LD ou microdata lisible sans erreur, propriétés obligatoires du type présentes (test des résultats enrichis de Google ou validateur Schema.org, résultat daté).
2. **Correspondance avec le contenu visible** : chaque valeur balisée existe telle quelle sur la page. Un balisage qui dit ce que la page ne montre pas est un défaut, pas une opportunité.
3. **Exigences de la fonctionnalité Google visée** : quel résultat enrichi est cherché, existe-t-il encore pour ce type de site. Un balisage valide ne garantit pas l'affichage.

La question n'est pas « quel pourcentage de pages est balisé » mais **« un balisage pertinent est-il absent ou incorrect sur des pages où il peut réellement servir ? »**. Google a retiré les résultats enrichis FAQ le 7 mai 2026 (source citée par Tim, Google for Developers) : une FAQ visible reste utile au lecteur, son balisage `FAQPage` ne se présente plus comme une opportunité d'affichage. Table des trois contrôles, le point le plus net, note de clôture. Arachnide : pages sans JSON-LD, erreurs de parsing.

## 10. Mots-clés business (V[7])

Contrat business commun (05/11) : données Keyword Planner et Search Console accessibles, provenance, inconnues, décisions argumentées, **sans note /10** et sans score de priorité. Si la collecte manque ou échoue, dire ce qui reste à investiguer, sans compléter un quota.

Dans l'ordre : un verdict en deux phrases (« Diagnostic partiel » si requêtes ou conversions manquent, jamais de note sur cet onglet) ; avec Search Console, le bloc « Ce qui progresse, régresse et compte pour l'activité » (§ 16) ; la table des SERP France lues (requête · volume Keyword Planner · qui est devant et quel type de page · Aperçu IA · position du site · date, avec le nombre de résultats relevés) ; `<!-- business-opportunities -->`, que l'assembleur remplace par la synthèse des opportunités du contrat ; le top 20 (`top20.build(site, business_input=...)`, Keyword Planner + chaîne des cinq skills, nommé outil de tri) avec volume, CPC, « Probabilité estimée de clic après réponse IA » (fort / moyen / faible, méthode écrite au-dessus : prestataire, lieu, achat → forte ; guide, méthode → moyenne ; définition, comparatif → faible), Search Console, décision ; ce que l'analyse ne permet pas de conclure ; exclusions et vérifications repliées.

Les sorties de `seo-quick-win` et `seo-cannibalisation` s'y fondent sans leurs noms de phase : des apparitions sans clic s'écrivent « ciblage à vérifier », pas « gain rapide » ; un recouvrement de contenu s'écrit « offre proche, rôle à clarifier », pas « conflit probable » sans requêtes communes. Aucun terme de procédure dans le texte client. Requêtes absentes de l'extraction : établir pourquoi, jamais « lire dans l'interface ». GSC ne représente pas tout le marché (requêtes anonymisées, lignes non restituées) : l'absence d'une requête n'écarte rien.

## 11. Stratégie GEO (V[9]) : deux niveaux (règle du 26/10, précisée le 11/11)

Tout audit garde l'onglet (Tim, 26/10/2026 : « mets stratégie GEO dans un onglet de chaque audit complet, c'est une règle »). Son contenu dépend du mode.

**Audit entrant, `GEO_STATE = 'pending'`.** L'assembleur ouvre l'onglet sur « Stratégie GEO : en attente » (texte fixe dans `assemble.py`). Dessous, le rédacteur met :

1. le relevé de citations IA sur cinq questions, quand l'utilisateur a donné le go sur son coût : les cinq questions (formulées comme un prospect les pose à une IA, tirées des angles du bloc 2), et par moteur le nombre de réponses où le site est cité en source et où la marque est nommée, puis les domaines cités à sa place. Format du rapport de citations du 29/10 (`wiki/methodes/rapport-pdf-neutre-organikk.md`) : résultat par question, limites du relevé. Outil : skill `geo-citations` ; sous 30 passages par question, le dire : « relevé indicatif, N passages par question » ;
2. sinon la phrase « Citations IA non relevées pour cet audit. » ;
3. ce que la stratégie complète ajouterait, trois lignes au plus, sans promesse.

Pas de mini-cartes obligatoires sur cet onglet.

**Audit engagé, `GEO_STATE = 'complete'`.** Les treize parties du contrat dans l'ordre (`integration.GEO_SECTIONS` : Synthèse business, Données propriétaires, Cinq mots-clés business maximum, Micro-intentions, Panel de questions IA, Groupes de visibilité, Cartographie des URLs, Matrice des preuves, Plan d'optimisation, Distribution externe, Dashboard GEO × business, Roadmap sur 90 jours, Top 10 des actions), dossier business validé, accords sur le panel, la roadmap et les textes dans `etat.json`. Skill `strategie-geo`.

**Anciens dossiers sans `GEO_STATE`** : contrôle historique des quatorze titres (`assemble.py`), inchangé.

## 12. Mini-cartes et graphiques par onglet (Tim, 29/09/2026)

« Des graphiques par onglet, des mini cards résumé en début pour la lisibilité et la compréhension, sans jargon ». Composants dans `cartes.py`, CSS injecté par `assemble.py` (`CSS_MINIS`) : `minis([(valeur, phrase en mots de client, ton)])` donne 3 ou 4 cartes **en bleu Organikk grainé** (dégradé outremer #2f4fe0 → #7fa0ff avec le grain de la DA, texte blanc, sans bord gauche coloré : Tim a refusé le liseré épais du 29/09) où le ton ne colore qu'un point devant la phrase (vert / orange / rouge / bleu / gris ; la phrase dit ce que le chiffre veut dire pour le client : « pages que Google peut lire et garder », pas « URL en 200 ») ; `barres(titre, [(libellé, valeur, ton)], unité, seuil=…, ton=fonction)` donne un graphique en barres avec repère pointillé (2,5 s pour l'affichage) ; `pile(titre, segments)` une répartition (liens du menu / bandeaux / texte, pages par famille) ; `graf_vitesse(PAGES)`, `graf_vitesse_poste(PAGES)`, `graf_volumes(D)` sont automatiques (le dernier lit `top20_rows.json`).

Par onglet : Fiche = pages du sitemap, pages lues, accès Search Console, technologie + répartition par famille ; Résumé = les quatre mini-cartes du § 4, barres du score dans le bloc replié ; Indexabilité = pages lisibles, bloquées, fausses adresses, rendu JavaScript + mots avant JavaScript par page ; Liens = liens du texte, min vers les offres, max, contact + barres reçus par page et pile menu / bandeaux / texte ; Contenu = corrections certaines, pages à renforcer, pages sans rien à corriger, Hn + mots par page ; Vitesse = test Google, mon poste, pages qui attendent le JavaScript, visiteurs réels + les deux graphiques automatiques ; Données structurées = pages valides, contradictions, fil d'Ariane, corrections + types par pages ; Mots-clés = recherches lues, présence, 20 triés, la plus demandée + volumes du top 20.

## 13. Score et confiance (bloc replié du Résumé)

**Le score s'appelle « Santé technique et on-page du périmètre audité »**, jamais « Score SEO » (29/09) : il dit l'état des pages, pas la place dans Google. Barème : Phase 7A du fichier historique (`.seokb/base/raw/bootcamp4/workflow-audit-bootcamp4.md`) (pondération par dimension, pénalités par gravité d'une cause validée, plafonds), source de vérité unique (Tim, 28/09) ; ce skill l'applique, ne le reproduit pas. Deux règles en l'appliquant : l'observation seule ne retire aucun point ; une dimension non évaluée sort du total (poids renormalisés) et s'affiche « non évaluée », jamais 100 par défaut.

**Carte « Site »** (Tim, 28/09) : l'anneau porte le score en gros, seul (`.av.score`, sans avatar, sans initiale, sans pastille), avec son infobulle de calcul. Ni logo ni lettre : un logo embarqué se rendait décalé, Tim a tranché pour le score.

**Chaque score a une infobulle** (`.aide`) : par dimension, le départ à 100, chaque cause retenue avec sa gravité, sa portée et ses points, ce qui a été vu mais non retenu ; par confiance, ce qui a été mesuré et ce qui manque ; sur le global, l'arithmétique pondérée et les plafonds testés ; sur chaque ligne de « Ce qui bloque », la gravité et pourquoi pas le cran au-dessus (28/09).

**La confiance s'affiche et s'explique, en texte visible** (Tim, 29/09 : « le score de confiance doit être affiché et expliqué »). Une confiance rangée dans une infobulle ne compte pas comme affichée. Il faut, sans survol : la confiance globale à côté du score global partout où le score apparaît (carte Site, texte du bouton « Copier le résumé pour Claude ») ; une phrase qui dit ce que la confiance mesure (sur combien de preuves directes le score repose, pas l'état du site) ; l'échelle de lecture (au-dessus de 85 %, preuves directes et complètes ; de 60 à 85 %, un échantillon ou des mesures de test seules ; en dessous de 60 %, il faut les données manquantes avant de décider) ; par dimension, la raison de sa confiance dans le tableau ou juste en dessous (mesuré sur combien de pages, ce qui manque, nommé). Le calcul reste montré (moyenne pondérée par les mêmes poids que le score, renormalisation dite quand une dimension sort du total). Les infobulles restent, en plus du texte, jamais à sa place.

**La confiance suit ce qui a été mesuré** (29/09 : sur dix-huit audits du jour, onze sortaient à exactement 70 % de confiance globale, et neuf portaient le même vecteur 60/60/70/90/90/80). Le maillage suit la part du site crawlée, sans exception : c'est un graphe, un crawl partiel donne un graphe partiel (400 pages crawlées sur 685, c'est 58 % de confiance sur cette dimension, pas 80 %). Les cinq autres dimensions se calculent sur ce qui a été mesuré pour elles et le livrable nomme l'échantillon : sur un site à gabarits, 200 pages homogènes disent beaucoup des 685 (« contrôlé sur 200 des 685 pages, toutes bâties sur le même gabarit ») ; 29 % après 200 pages identiques serait aussi faux que 90 % après dix. Le vecteur ne se recopie jamais d'un audit à l'autre : seules les valeurs qui viennent d'une cause commune se répètent (sans Search Console, l'indexabilité et le contenu plafonnent partout). Avant de rendre, comparer le vecteur de confiance au vecteur de couverture.

**Couverture et confiance** s'affichent à part : pages lues / contrôlées, données non observées nommées (indexation réelle, recherches, clics, visiteurs réels, conversions). Une dimension non observable ne reçoit pas une note élevée par défaut.

## 14. Chaque phase a une sortie visible

Pour chaque phase, le livrable dit laquelle de ces quatre formes s'applique, une seule : **résultats** (ce que la phase a trouvé, chiffres et base) · **aucune anomalie retenue** (la phase a tourné sur N pages, rien ne pèse, et pourquoi) · **non testable** (ce qui manquait et ce qu'il faudrait) · **échec d'exécution** (lancée, non aboutie, cause). Une absence de résultat n'est jamais ambiguë. Les Quick Wins et les cannibalisations ont longtemps tourné sans apparaître : la règle vient de là.

## 15. Analyses conditionnelles : des déclencheurs, pas une check-list pour tous

Elles se lancent quand une phase fait apparaître le déclencheur, et le Résumé (bloc replié) dit lesquelles ont été ouvertes et pourquoi, ou pourquoi aucune.

| Déclencheur observé | Analyse à ouvrir |
|---|---|
| Catalogue avec filtres, tris ou variantes produisant des URL distinctes | Facettes et variantes : URL indexables vs canoniques, paramètres, pages de filtre en concurrence |
| Plusieurs langues ou pays servis, `hreflang` présent | Versions linguistiques : cohérence `hreflang`, canonicals croisés, page servie par pays |
| Établissement physique, zone de chalandise, requêtes locales dans la GSC | Présence locale : fiche Google Business Profile, cohérence NAP, pages locales |
| Plusieurs milliers d'URL avec symptômes d'exploration (découvertes non indexées en masse, crawl irrégulier) | Logs serveur : ce que Googlebot explore, à quelle fréquence, ce qu'il ignore |
| Fondamentaux corrects et sites classés sur les requêtes prioritaires visiblement mieux dotés en liens | Autorité externe ciblée : les liens font partie des systèmes de classement, un audit limité au site ne mesure pas ce contexte |

Sans données de liens, le Résumé porte « Autorité externe non évaluée. » Jamais, à sa place, une recommandation de contenu faute d'autre explication.

## 16. Bloc « Ce qui progresse, régresse et compte pour l'activité » (avec Search Console)

Répond à une question : où la performance change-t-elle, depuis quand, et quelles pages business sont concernées ? Dans l'onglet 7 depuis le 11/11 (avant : Résumé).

1. **Périodes comparables** : la période analysée contre la précédente de même durée (90 contre 90), et contre N-1 quand l'activité est saisonnière.
2. **Segments seulement s'ils changent le diagnostic** : familles de pages, marque / hors marque, pays, appareil. Une baisse portée par un seul pays ou le seul mobile n'est pas une baisse du site.
3. **Les positions GSC sont des moyennes**, qui varient selon le lieu, l'appareil et le moment. Un mouvement de position moyenne se qualifie après avoir vu de quelles requêtes il vient (organikk.co, 26/09 : 5,9 → 30,6 par des impressions ajoutées très bas, pas une perte sur les requêtes qui comptent).
4. **Objectifs business** : ceux que le client a déclarés, pas ce que le site dit de lui-même.
5. **Conversions** : si disponibles et fiables, elles priorisent. Sinon, la phrase fixe : « L'importance commerciale est estimée à partir de l'offre et des objectifs du client ; la contribution aux conversions n'est pas mesurée. »
6. **Potentiel commercial et résultat observé** : deux colonnes, jamais confondues.

```markdown
## Ce qui progresse, régresse et compte pour l'activité

Période [A] contre [B] (même durée). [Saisonnalité : comparé aussi à N-1 / non pertinent.]

| Page ou famille | Impressions A → B | Clics A → B | Position A → B | Depuis quand | Objectif business lié | Conversions observées |
|---|---:|---:|---:|---|---|---|

[Une phrase par mouvement significatif : de quelles requêtes il vient, quel segment le porte.]
```

## 17. Arachnide SEO Spider, second crawl (Tim, 21/10/2026 : « do it pour améliorer le dash et le skill »)

Outil local facultatif, MIT, dépôt public `https://github.com/Jacckisback/arachnide-seo-spider` (Node 18+). Il n'est pas fourni avec SEOKB2 : clone-le où tu veux, lance `npm install`, puis donne son dossier dans la variable `ARACHNIDE_DIR`. Sans lui, l'étape est passée et les onglets se passent de ses blocs. Il ne remplace pas `collecte.py` : il le double. Testé sur un site de 202 pages le 21/10 : statuts, titles, H1 et adresses de référence identiques à notre relevé sur 201 des 202 pages, la 202e étant une redirection qu'Arachnide rapporte et que nous avions suivie ; 3 minutes pour 202 + 300 pages à 3 requêtes simultanées.

```
cd "$ARACHNIDE_DIR"
node src/cli.mjs --list <dossier>/liste-pages.txt --images --lang fr --concurrency 3 --out <dossier>/arachnide   # les pages relevées une à une
node src/cli.mjs https://<site>/ --max 300 --lang fr --concurrency 3 --out <dossier>/arachnide                  # crawl libre depuis l'accueil
```

Renommer les JSON produits en `arachnide/liste-<date>.json` et `arachnide/crawl-<date>.json`, puis `python3 .claude/skills/audit-complet-v2/arachnide.py digest <dossier>` écrit `synthese-arachnide.txt` (2 Ko, le seul fichier que le rédacteur lit). Dans `vues.py` : `from arachnide import blocs ; AR = blocs(D)` puis `{AR['fiche']}`, `{AR['indexation']}`, `{AR['liens']}`, `{AR['vitesse']}`, `{AR['donnees']}`, chacun sous un h3 et une ou deux phrases du rédacteur qui disent ce que le client doit en retenir. Ce que chaque onglet en prend : § 3, 5, 6, 8, 9.

**Ce qu'on ne reprend jamais** : son score de santé et sa note A-F, « cannibalisation de mots-clés », « ratio texte / HTML faible », « alt vide (décoratives) », « title identique au H1 », et ses « quasi-doublons » : deux pages de département données à 100 % identiques avaient 35 % de mots distincts en commun (vérifié à la main le 21/10). Ses corrections automatiques par IA, ses rapports et son plan d'action n'entrent pas dans l'audit. Un constat Arachnide qui finit dans un onglet se revérifie une fois à la main (curl, ou lecture de la page), comme tout le reste.

## 18. Sortie 1 : le rapport de pré-décision

Fichier `wiki/audit/YYYY-MM-DD-slug.md`, format `wiki/methodes/rapport-audit-seo-format.md` (brief de Tim du 23/09). Avec le contrat : `rapport.py CONTRAT --body RAPPORT-SOURCE.md --audience audit --output NOUVEAU-RAPPORT.md` ; le texte source contient une fois `<!-- business-context -->`, puis `<!-- business-summary -->` après le titre, avant le diagnostic. Trois opportunités visibles au premier niveau, surplus replié. Dans cet ordre :

1. Les deux ou trois angles business du Résumé, en une ligne chacun, puis l'ordre de production.
2. Diagnostic principal : une phrase, la cause structurante, pas une liste d'erreurs.
3. Les chiffres à retenir : 3 à 5, ceux qui illustrent le diagnostic.
4. Santé technique et on-page sur 100, pondérée par dimension, confiance séparée en %, dimensions non évaluées nommées et score dit « partiel » le cas échéant. Chaque dimension reste factuelle dans son onglet ; seule la synthèse porte un score et une lecture.
5. Problèmes (3 maximum) et opportunités (5 maximum), séparés : Preuve (2 à 4 données), Pourquoi c'est important, Action, Confiance (forte / moyenne / faible). Chaque problème en trois temps : observation prouvée → conséquence ou risque justifié → bénéfice attendu.
6. Actions P1 / P2 / P3, 3 P1 maximum : pourquoi, preuve, signal attendu (jamais un résultat chiffré promis), dépendance préalable, test de validation (ce qui distingue « correction appliquée » de « résultat SEO observé »), effort Faible / Moyen / Élevé (jamais en heures), confiance, risque Faible / Moyen / Élevé. Toute action à risque élevé (suppression, 301, fusion, changement d'URL) porte « À valider avant déploiement » et sa checklist.
7. Ce que les données ne permettent pas de conclure, avec « données insuffisantes » ou « ne rien faire » quand c'est le cas, et toujours la ligne « Autorité externe non évaluée » quand aucune donnée de liens n'a été regardée.

Puis le plan des 30 prochains jours (Maintenant, 3 actions max · Ensuite · À surveiller), l'analyse détaillée repliable et les annexes par phase. Règles d'écriture : `redaction.md` § 11.

**Structure d'une priorité dans un onglet** (validée le 23/09/2026, référence `wiki/audit/2026-09-22-organikk-co.md`) : une phrase de cadrage, « Ce qu'on observe » (faits chiffrés en liste, pages en code), « Pourquoi c'est prioritaire » (deux phrases), « Action » (liste numérotée courte), « Impact attendu » et « Risque » en gras ; puis « à surveiller avant d'agir » pour la page dont la cause n'est pas isolée ; puis « Autres pages à surveiller » : chiffres séparés par « · », une phrase, verdict en gras (« Aucune action recommandée », « À vérifier avant toute modification »).

## 19. Données et pré-requis

- **Ce que le demandeur a déclaré** (offre à développer, type de demande attendue), dans `demande.json`. Sans déclaration : les offres lues sur le site sont des hypothèses, écrites comme telles dans la Fiche et le Résumé.
- **Données de conversion** (GA4, CRM, formulaire) quand elles existent et sont fiables (client engagé). Sinon, la phrase fixe du § 16.
- **GSC** en priorité par le MCP du site s'il existe (ex. `gsc-organikk`), sinon API ou export. Avec l'accès à la propriété : rapports Actions manuelles et Problèmes de sécurité de l'interface, l'inspection d'URL ne les couvre pas.
- **Lighthouse** en local au terminal ; clé API PageSpeed Insights pour les données terrain. Sans terminal : Phase 1bis « non testable », dite comme telle.
- **SERP** : Google France, lu depuis la France. SEOKB2 ne fournit pas d'outil de lecture : l'utilisateur relève lui-même les résultats (navigation privée, depuis la France) et les consigne dans `serp-fr/serp.txt` avec la requête au mot près, la date, le lieu de lecture, les positions relevées et la présence d'un Aperçu IA. `serp.txt` dit combien de résultats ont été relevés, l'onglet n'en cite jamais plus. Sans ce fichier, la SERP est « non lue ».
- Aucun chiffre estimé ou inventé. « Non indexée » et « non testable » restent deux états distincts.
