"""Dix lectures autonomes du registre mensuel. Le registre et ses données restent inchangés."""
from __future__ import annotations

from copy import deepcopy
import unicodedata


CONTRACTS = {
    "donnees": (
        "Manifestes d’import, inventaire, cohorte et rapprochement des URL.",
        "Rapprocher les bornes, la fraîcheur, les doublons et la couverture des versions.",
        "Chaque source conserve son statut. Un export partiel ne certifie pas le mois.",
        "Corriger l’export de la source en défaut puis réviser le même mois."),
    "acquisition": (
        "GSC et Bing par URL et période, panel GEO déclaré et historique mensuel.",
        "Lire séparément les moteurs, le CTR pondéré, les segments et la tendance par page.",
        "Conserver les volumes et les bornes propres à chaque moteur et panel.",
        "Importer les données du moteur ou du panel manquant. Un clic ne prouve aucune citation."),
    "conversion": (
        "Entrées Analytics éligibles, cohortes CRM dédupliquées, assistances et objectifs.",
        "Rapprocher les populations comparables, distinguer taux direct et contributions assistées.",
        "Contrôler les dénominateurs, les échantillons, les statuts en attente et la date de maturité.",
        "Vérifier identifiants, grain, périmètres et dernière actualisation CRM."),
    "comportement": (
        "Événements, expositions et clics CTA, erreurs, abandons, débuts et fins de formulaire.",
        "Localiser la première rupture observée et calculer le rapport clics/expositions si défini.",
        "L’exposition n’est un dénominateur valide que pour le même CTA, la même fenêtre et le même grain.",
        "Rassembler un relevé au bon grain et contrôler le parcours sur un environnement de recette."),
    "review": (
        "Version CMS, contenu capturé, brief, extrait relu, objectif et version mesurée.",
        "Rapprocher la preuve qualitative du rôle, du contenu, du contexte et de l’empreinte.",
        "Distinguer vérification mécanique, relecture attestée, cache et absence de snapshot.",
        "Rouvrir la lecture du rôle, des preuves, de la promesse et du passage à l’action."),
    "diagnostic": (
        "Dossiers avec faits, hypothèses, diagnostics concurrents, versions et pièces.",
        "Relier chaque écart à son dossier, sa portée et au contrôle permettant de trancher.",
        "Partager un dossier seulement pour un défaut commun confirmé et reproduit.",
        "Reproduire le fait, documenter la cause concurrente et rattacher la preuve à la version pertinente."),
    "patterns": (
        "Traits observables, versions mesurées, groupes comparables et résultats par segment.",
        "Examiner effectifs, médianes par page, contre-exemples et retrait de la page dominante.",
        "Écarter toute généralisation en présence d’inversion par segment ou de versions inconnues.",
        "Renseigner les deux états du trait et tester une autre cohorte avant toute généralisation."),
    "priorisation": (
        "Dossiers ouverts, accords, reports, dépendances, effort et capacité.",
        "Lire le lot budgété et les contrôles de bilan, puis retrouver les preuves de chaque arbitrage.",
        "Les engagements déjà pris et les urgences sont visibles avec leur coût et leurs dépendances.",
        "Chiffrer l’effort inconnu, résoudre la dépendance, renseigner la capacité ou arbitrer le report."),
    "experimentation": (
        "Objectifs, références, échéances, preuves de déploiement et résultats des contrôles.",
        "Relier version prévue, version observée, résultat, garde-fou et décision de chaque test.",
        "Vérifier portée acceptée, preuve de publication et comparabilité avant tout bilan.",
        "Documenter l’état du test, le témoin pertinent et la prochaine observation attendue."),
    "apprentissage": (
        "Bilans à portée stable, preuves, résultats infirmés et hypothèses exploratoires.",
        "Transformer un bilan exploitable en proposition de brief limitée à son contexte.",
        "Une expérience isolée reste un enseignement local. La généralisation exige une réplication.",
        "Attendre une mesure comparable et un contrôle sur une autre cohorte."),
}
ALIASES = {"acquisition-seo-et-geo":"acquisition","acquisition-seo-geo":"acquisition",
           "seo-geo":"acquisition","review-page":"review","review-de-page":"review"}


def normalized(name):
    plain = unicodedata.normalize("NFKD", str(name).strip().casefold())
    name = "-".join("".join(c for c in plain if not unicodedata.combining(c)).split())
    name = ALIASES.get(name,name)
    if name not in CONTRACTS:
        raise ValueError(f"Compétence inconnue. Choisir parmi {', '.join(CONTRACTS)}.")
    return name


def pick(row, *keys):
    return {key: row.get(key) for key in keys}


def pref(page, names):
    refs = page.get("source_refs", {})
    return {name:refs[name] for name in names if name in refs}


def manifests(analysis, names):
    sources = analysis.get("sources", {})
    return {name:sources.get(name,{"status":"absent"}) for name in names}


def donnees(analysis, pages):
    return {"sources":analysis.get("sources", {}),"qualite":analysis.get("quality", []),
            "couverture_portefeuille":analysis.get("coverage", {}),"qualification":analysis.get("commercial", {}),
            "inventaire":[pick(p,"url","version","status","measured_directly","review","source_refs","limits") for p in pages]}


def acquisition(analysis, pages):
    rows = []
    for page in pages:
        geo = pick(page["metrics"], "mentions", "citations")
        rows.append({"url":page["url"],"moteurs":page.get("search", {}),"geo":geo,
                     "m_1":pick(page.get("comparison", {}),"clicks","impressions"),
                     "meme_mois_an_precedent":pick((page.get("year_ago") or {}).get("metrics",{}),"clicks","impressions"),
                     "tendance":[pick(v,"month","clicks","impressions") for v in page.get("trend",[])],
                     "preuves":pref(page,("gsc","bing","geo"))})
    return {"sources":manifests(analysis,("gsc","bing","geo")),"pages":rows}


def conversion(analysis, pages):
    rows = []
    for page in pages:
        rows.append({"url":page["url"],"role":page["role"],"kpi_du_role":page.get("kpi"),
                     "mesures":pick(page["metrics"],"eligible","leads","qualified","pending","assists","rate",
                                    "interval_95","opportunities","won","revenue","currency"),
                     "assistances":page.get("assist_evidence", []),"segments":page.get("segments", {}),
                     "comparaison":pick(page.get("comparison", {}),"eligible","leads","qualified"),
                     "preuves":pref(page,("analytics","crm")),"limites":page.get("limits", [])})
    return {"sources":manifests(analysis,("analytics","crm")),"maturite_portefeuille":analysis.get("commercial", {}),
            "pages":rows}


def comportement(analysis, pages):
    rows = []
    for page in pages:
        measures = pick(page["metrics"],"visits","onward","onward_rate","events","cta_views","cta_clicks",
                        "errors","abandons","pageviews","form_starts","completions","completion_rate")
        views, clicks = measures["cta_views"],measures["cta_clicks"]
        # Bon grain nécessaire : une même exposition peut susciter plusieurs clics. Dans
        # ce cas, on expose les chiffres absolus sans en tirer un taux de visiteurs.
        measures["clics_par_exposition"] = clicks/views if views and clicks is not None else None
        if measures["errors"]:
            observed = f"{measures['errors']} erreur(s) enregistrée(s). Vérifier le parcours et sa version."
        elif measures["abandons"]:
            observed = f"{measures['abandons']} abandon(s) observé(s). Examiner le point de sortie."
        elif not pref(page,("behavior","analytics")):
            observed = "Parcours non mesuré."
        else:
            observed = "Aucune rupture localisée avec ces observations."
        rows.append({"url":page["url"],"mesures":measures,"observation":observed,
                     "segments_analytics":page.get("analytics_segments", {}),
                     "preuves":pref(page,("behavior","analytics")),"limites":page.get("limits", [])})
    return {"sources":manifests(analysis,("analytics","behavior")),"pages":rows}


def review(analysis, pages):
    wanted = {p["url"] for p in pages}
    return {"pages":[pick(p,"url","role","offer","audience","intent","next_action","goal","goal_origin","kpi",
                          "status","version","measured_version","review","review_key","review_reasons","qualitative",
                          "version_change","content_fingerprint","content_change","offer_visibility","verdict","limits","next_check","source_refs","review_level","dimensions","inventory_scope","priority_reasons","priority_review_pending") for p in pages],
            "a_relire":[p for p in analysis.get("review_queue",[]) if p["url"] in wanted]}


def diagnostic(pages, tickets):
    return {"dossiers":[pick(t,"id","scope","urls","component","confirmed","title","fact","proof","hypothesis",
                             "alternatives","confidence","missing","discriminating_check","preserve","action",
                             "acceptance","owner","handoff","next_check") for t in tickets],
            "observations":[pick(p,"url","version","verdict","limits","next_check","source_refs","dimensions","review_level","priority_reasons","inventory_scope") for p in pages]}


def selected_patterns(analysis, page):
    items = analysis.get("patterns", [])
    if page is None:
        return items
    # Le filtrage choisit la cohorte à laquelle appartient la page. Un taux présenté
    # pour une cohorte reste calculé avec l'ensemble des pages de cette cohorte.
    return [p for p in items if (page["url"] in p["cohort_urls"] if "cohort_urls" in p else
            (p["trait"] in page.get("traits",{}) or page["url"] in p.get("exclusions",{}))
            and all(str(page.get(k) or "")==str(v) for k,v in p["context"].items()))]


def priorisation(decisions, tickets):
    ids = {t["id"] for t in tickets}
    plan = decisions.get("plan",{})
    return {"budget_portefeuille":pick(plan,"month","capacity_hours","reserved_hours","committed_hours",
                                       "booked_hours","overrun_hours","scenarios"),
            "arbitrages":[k for k in decisions.get("arbitrages",[]) if k in ids],
            "semaines":[r for r in plan.get("rows",[]) if r["id"] in ids],
            "reports":[r for r in plan.get("deferred",[]) if r["id"] in ids],
            "dossiers":[pick(t,"id","urls","title","kind","owner","hours","dependencies","impact","confidence",
                             "regression_risk","scope","proof","state","next_check") for t in tickets]}


def experimentation(tickets, patterns):
    tracked = [t for t in tickets if t.get("kind")=="experience" or t.get("deployed_on") or t.get("objective")]
    return {"bilans":[pick(t,"id","urls","scope","state","objective","accepted_on","deployed_on","expected_version",
                           "observed_version","deployment_proof","measured_on","observed_value","measurement_proof",
                           "acceptance","rollback","next_check","decision","events") for t in tracked],
            "experiences_proposees":[pick(p,"trait","context","experiment","status","without_dominant")
                                     for p in patterns if p.get("experiment")]}


def apprentissage(tickets, patterns):
    proposals = []
    for t in tickets:
        if t.get("state") not in {"objectif atteint","objectif manqué","régression observée"}:
            continue
        if not t.get("measurement_proof") or not t.get("deployment_proof"):
            continue
        obj = t.get("objective") or {}
        intervention = t["action"]
        if t["state"]=="objectif atteint":
            instruction = f"Pour une page comparable, tester « {intervention} » en conservant « {t['preserve']} »."
        else:
            instruction = f"Avant de retester « {intervention} », documenter le point de rupture et vérifier le garde-fou."
        proposals.append({"dossier":t["id"],"portee":"client, proposition soumise au consultant",
                          "urls":t["urls"],"version":t["observed_version"],"objectif":obj,
                          "resultat":t["observed_value"],"verdict":t["state"],"date_mesure":t["measured_on"],
                          "preuves":[t["deployment_proof"],t["measurement_proof"]],"proposition_brief":instruction,
                          "condition_revision":"Comparer le même KPI après une réplication sur une autre cohorte."})
    return {"propositions":proposals,"signaux":[pick(p,"dimension","trait","context","periode","population","status","conclusion","counterexamples","alternative","next_test",
                                                      "exclusions","without_dominant") for p in patterns],
            "publication":"Toute modification d’un brief ou d’une méthode demande une décision distincte."}


def evaluate(name, registry, url=None):
    """Retourne une vue JSON sérialisable de l'édition indiquée, au périmètre demandé."""
    name = normalized(name)
    if not isinstance(registry,dict) or not isinstance(registry.get("analysis"),dict):
        raise ValueError("Fournir un registre Performance avec ses analyses mensuelles.")
    analysis = registry["analysis"]
    decisions = registry.get("decisions",{})
    pages = [page for page in analysis.get("pages",[]) if url is None or page["url"]==url]
    if url is not None and not pages:
        raise ValueError("URL absente de cette édition du registre.")
    tickets = [t for t in decisions.get("tickets",[]) if url is None or url in t["urls"]]
    signals = selected_patterns(analysis,pages[0] if url is not None else None)
    if name in ("donnees","acquisition","conversion","comportement","review"):
        result = {"donnees":donnees,"acquisition":acquisition,"conversion":conversion,
                  "comportement":comportement,"review":review}[name](analysis,pages)
    elif name=="diagnostic":
        result = diagnostic(pages,tickets)
    elif name=="patterns":
        result = {"cohortes":signals,"limites":analysis.get("pattern_limits",{}),"conclusion":None if signals else
                  "Aucun trait comparable documenté. Renseigner versions mesurées et contexte des deux groupes."}
    elif name=="priorisation":
        result = priorisation(decisions,tickets)
    elif name=="experimentation":
        result = experimentation(tickets,signals)
    else:
        result = apprentissage(tickets,signals)
    sources, treatment, checks, failure = CONTRACTS[name]
    return deepcopy({"competence":name,"projet":registry.get("project"),"mois":registry.get("month"),
                     "date_edition":registry.get("asof"),"empreinte_registre":registry.get("fingerprint"),
                     "url":url,"statut_edition":registry.get("status"),"limites_edition":registry.get("reasons",[]),
                     "contrat":{"entrees":sources,"traitement":treatment,"controle":checks,"en_cas_d_echec":failure},
                     "resultat":result})
