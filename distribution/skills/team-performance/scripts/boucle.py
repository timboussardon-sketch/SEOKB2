"""Boucle d'apprentissage mensuelle : douze étapes, dans l'ordre, sur une édition Team Performance.

`observer` tient les étapes 1 à 6 et passe AVANT les décisions : les relevés GEO du mois y deviennent des constats
que `decide` lit dans la même édition. `conclure` tient les étapes 7 à 12, une fois les mises en ligne du mois évaluées.
Aucun accès réseau, aucune écriture hors de l'édition. Rien n'est exécuté chez une autre équipe.

Une absence de mesure reste une absence de mesure. Un résultat indécidable reste au registre, avec sa raison.
"""
import contextlib
import importlib.util
import io
import json
import os
import re
import tempfile
from collections import defaultdict
from math import comb
from pathlib import Path

from chemins import preparer, runtime
from storage import digest, last_day, next_month

SCHEMA = "boucle-apprentissage/1"
ETAPES = ("Engagements précédents", "Données SEO", "Observations GEO", "Gains et pertes", "Nouvelles questions", "Nouvelles sources citées",
          "Modifications réalisées", "Résultats commerciaux", "Hypothèses", "Priorités stratégiques", "Transmission aux équipes",
          "Enseignements")
REGISTRE = runtime() / "teams/registre.py"
TYPE = "question-ia-sans-citation"
CLE, CLE_SANS_PAGE = "reponses-ia", "reponses-ia-sans-page"
METRIQUE = "questions-citees"
HASARD = 0.05  # Test exact de Fisher, unilatéral, question par question.
MINIMUM = 30  # Même seuil que geo_observations.metriques : en dessous, un écart reste exploratoire.
FIGES = ("etat_initial", "hypothese", "preuve", "metrique_cible", "responsable", "verification_le", "questions")
REQUIS = ("etat_initial", "hypothese", "preuve", "metrique_cible", "responsable", "verification_le")
EQUIPES = {"incident": "team-technique", "mesure": "team-performance", "optimisation": "team-redaction", "maillage": "team-redaction",
           "redaction": "team-redaction", "distribution": "team-off-site", "acquisition": "team-strategie", "experience": "team-performance",
           "production": "team-strategie-contenu"}
VERDICTS = ("validée", "invalidée", "indécidable", "en cours", "non testée")
INTERROGATIF = re.compile(r"\?|^(?:comment|pourquoi|quel(?:le)?s?|combien|où|quand|qui|que|qu['’]|est[- ]ce|peut[- ]on|faut[- ]il|"
                          r"how|why|what|which|when|where|who|can|should|is|are|does)\b", re.I)


def etape(n, etat, resume):
    return dict(n=n, titre=ETAPES[n - 1], etat=etat, resume=resume)


# ── étape 3 : lecture par question ──────────────────────────────────────────────────────
def questions_ia(cfg, projet, croisement):
    """Une ligne par mois, protocole et question. Seules les réponses retenues par le croisement comptent :
    ses doublons, ses réponses hors période et ses relevés illisibles sont déjà écartés."""
    vue = (croisement or {}).get("visibilite") or {}
    if not vue.get("protocoles"):
        return []
    import croisement_ia
    preparer()
    from geo_observations import lecteurs
    from geo_observations.__main__ import charger_pages_tierces, charger_relectures
    from geo_observations.signaux import REDIRECTION, analyser, appartient, hote
    protocoles = {p["id"]: p for p in vue["protocoles"]}
    retenues = {}
    for f in croisement["faits"]:
        d = f["dimensions"]
        if f["mesure"] == "taux-citation-integree" and d["situation"] == croisement_ia.TOUTES:
            retenues.update({i: (f["mois"], d["protocole"]) for i in f["preuves"]})
    relectures, tierces = (charge(p) if p.is_file() else {} for charge, p in
                           zip((charger_relectures, charger_pages_tierces), croisement_ia.annexes(projet, cfg)))
    marque = {k: cfg["ia"]["marque"][k] for k in ("noms", "domaines")}
    rivaux = [d for c in cfg["ia"].get("concurrents", []) for d in c.get("domaines", [])]
    groupes = defaultdict(list)
    for chemin in croisement_ia.releves(projet, cfg)[0]:
        try:
            lues = lecteurs.lire(chemin)
        except (ValueError, KeyError, TypeError, OSError):
            continue  # Déjà consigné par le croisement.
        for o in lues:
            if o["id"] in retenues:
                groupes[(*retenues[o["id"]], o["prompt"])].append(o)
    sorties = []
    for (mois, ident, question), lignes in sorted(groupes.items()):
        p = protocoles[ident]
        cite, nomme, sources, pages = [], [], defaultdict(int), set()
        for o in lignes:
            s = analyser(o, marque, tierces, relectures.get(o["id"]))
            a, b = s["citation_integree"], s["panneau_sources"]
            if "oui" in (a["etat"], b["etat"]):
                cite.append("oui")
            else:
                cite.append("non" if a["etat"] == "non" and (b["etat"] == "non" or o.get("surface") == "api") else "inconnu")
            nomme.append(s["mention"]["etat"])
            pages.update(a.get("urls", []) + b.get("urls", []))
            for h in {hote(c.get("url")) or c.get("domaine") or "" for c in [*(o.get("citations") or []), *(o.get("panneau") or [])]}:
                if h and h != REDIRECTION:
                    sources[h] += 1
        exploitables = sum(o["statut"] in ("ok", "tronquee") for o in lignes)
        cites = cite.count("oui")
        manque = exploitables - cites - cite.count("non")
        etat = "citée" if cites else "absente" if exploitables and not manque else "inconnu"
        sorties.append(dict(
            id=digest([mois, ident, question])[:12], mois=mois, protocole=ident, moteur=p["moteur"], question=question, etat=etat,
            reponses=exploitables, citees=cites, indeterminees=manque, nommees=nomme.count("oui"), nom_connu="inconnu" not in nomme,
            exploratoire=exploitables < MINIMUM, conditions_inconnues=p["conditions_inconnues"],
            du=min(o["date"][:10] for o in lignes), au=max(o["date"][:10] for o in lignes), pages=sorted(pages),
            sources={h: dict(reponses=n, nature="propre" if appartient(h, marque["domaines"]) else "concurrent" if appartient(h, rivaux) else "tierce")
                     for h, n in sorted(sources.items())}))
    return sorties


def reference(lignes, mois, ligne):
    """Le dernier mois mesuré de la même question, dans les mêmes conditions."""
    avant = [x for x in lignes if x["mois"] < mois and x["reponses"] and (x["protocole"], x["question"]) == (ligne["protocole"], ligne["question"])]
    return max(avant, key=lambda x: x["mois"], default=None)


# ── étape 4 ─────────────────────────────────────────────────────────────────────────────
def hasard(peu, sur_a, beaucoup, sur_b):
    """Probabilité d'un écart au moins aussi grand si rien n'avait changé entre les deux relevés."""
    total = peu + beaucoup
    return sum(comb(sur_b, k) * comb(sur_a, total - k) for k in range(beaucoup, min(total, sur_b) + 1) if total - k <= sur_a) / comb(sur_a + sur_b, total)


def evolutions(lignes, mois):
    sorties = []
    for x in (x for x in lignes if x["mois"] == mois):
        a = reference(lignes, mois, x)
        raisons = []
        if not x["reponses"]:
            raisons.append("aucune réponse exploitable")
        elif x["conditions_inconnues"]:
            raisons.append("conditions inconnues : " + ", ".join(x["conditions_inconnues"]))
        if not x["reponses"]:
            pass
        elif not a:
            ailleurs = [y for y in lignes if y["mois"] < mois and y["reponses"] and (y["moteur"], y["question"]) == (x["moteur"], x["question"])]
            raisons.append("conditions de mesure changées" if ailleurs else "première mesure de cette question")
        elif "inconnu" in (a["etat"], x["etat"]):
            raisons.append("réponses non déterminées")
        sens = None if raisons else {("absente", "citée"): "gain", ("citée", "absente"): "perte"}.get((a["etat"], x["etat"]), "stable")
        net = None
        if sens in ("gain", "perte"):
            petit, grand = (a, x) if sens == "gain" else (x, a)
            net = hasard(petit["citees"], petit["reponses"], grand["citees"], grand["reponses"]) < HASARD
        sorties.append(dict(net=net, observation=x["id"], moteur=x["moteur"], question=x["question"], sens=sens or "non comparable", raisons=raisons,
                            de=a["mois"] if a else None, depuis=a["au"] if a else None, jusque=x["au"],
                            avant=[a["citees"], a["reponses"]] if a and not raisons else None, apres=[x["citees"], x["reponses"]],
                            exploratoire=x["exploratoire"] or bool(a and a["exploratoire"])))
    return sorties


def panel(lignes, mois):
    """Ce qui a changé dans le questionnaire et les conditions, moteur par moteur."""
    lignes, sorties = [x for x in lignes if x["reponses"]], {}  # Un relevé en panne ne change pas le questionnaire.
    for moteur in sorted({x["moteur"] for x in lignes if x["mois"] <= mois}):
        suite = sorted({x["mois"] for x in lignes if x["moteur"] == moteur and x["mois"] <= mois})
        if suite[-1] != mois:
            sorties[moteur] = dict(etat="non mesuré ce mois", dernier=suite[-1])
            continue
        if len(suite) == 1:
            sorties[moteur] = dict(etat="premier relevé")
            continue
        a, b = ([x for x in lignes if (x["moteur"], x["mois"]) == (moteur, m)] for m in suite[-2:])
        qa, qb, pa, pb = {x["question"] for x in a}, {x["question"] for x in b}, {x["protocole"] for x in a}, {x["protocole"] for x in b}
        sorties[moteur] = dict(etat="inchangé" if qa == qb and pa == pb else "changé", de=suite[-2], ajoutees=sorted(qb - qa), retirees=sorted(qa - qb),
                               communes=len(qa & qb), conditions_changees=not pa & pb)
    return sorties


# ── étape 5 ─────────────────────────────────────────────────────────────────────────────
def requetes(brut):
    """Requêtes interrogatives de la Search Console, ou None si l'export n'a pas ce grain."""
    gsc = (brut or {}).get("sources", {}).get("gsc") or {}
    ventilation = (gsc.get("breakdowns") or {}).get("requetes") or {}
    rang = list(ventilation.get("dimensions") or gsc.get("dimensions") or []).index("query") if "query" in (
        ventilation.get("dimensions") or gsc.get("dimensions") or []) else None
    vues, connu = defaultdict(int), False
    for r in ventilation.get("rows") or gsc.get("rows") or []:
        q = r.get("query") or (r["keys"][rang] if rang is not None and r.get("keys") else None)
        if q:
            connu = True
            if INTERROGATIF.search(q.strip()):
                vues[q.strip().lower()] += r.get("impressions") or 0
    return dict(vues) if connu else None


def nouvelles_questions(lignes, mois, brut, brut_avant):
    connues = {x["question"] for x in lignes if x["mois"] < mois}
    du_mois = {x["question"] for x in lignes if x["mois"] == mois}
    sorties = [dict(question=q, origine="questionnaire", lecture="Ajoutée au questionnaire. Aucune évolution mesurable avant le prochain relevé.")
               for q in sorted(du_mois - connues)] if connues else []
    ici, avant = requetes(brut), requetes(brut_avant)
    if ici is not None and avant is not None:
        sorties += [dict(question=q, origine="Search Console", impressions=n, lecture="Requête absente de l'export précédent.")
                    for q, n in sorted(ici.items(), key=lambda x: (-x[1], x[0])) if q not in avant and q not in {c.lower() for c in connues | du_mois}][:30]
    etats = dict(questionnaire="absent" if not du_mois else "comparé" if connues else "premier relevé",
                 search_console="absent" if ici is None else "comparé" if avant is not None else "premier relevé")
    return sorties, etats


# ── étape 6 ─────────────────────────────────────────────────────────────────────────────
def nouvelles_sources(lignes, mois):
    """Un domaine est nouveau s'il n'a jamais été cité sur la même question, dans les mêmes conditions.
    Une question ou un protocole qui débute ne fait pas de ses sources des nouveautés. Un relevé plus gros cite
    mécaniquement plus de domaines : `net` écarte ceux que ce seul effet suffit à expliquer."""
    trouvees = defaultdict(lambda: dict(questions=[], reponses=0, net=False))
    comparees = 0
    for x in (x for x in lignes if x["mois"] == mois and not x["conditions_inconnues"]):
        avant = [y for y in lignes if y["mois"] < mois and y["reponses"] and (y["protocole"], y["question"]) == (x["protocole"], x["question"])]
        if not avant:
            continue
        comparees += 1
        connus, deja = {h for y in avant for h in y["sources"]}, sum(y["reponses"] for y in avant)
        for h, s in x["sources"].items():
            if h not in connus and s["nature"] != "propre":
                t = trouvees[(h, s["nature"])]
                t["questions"].append(dict(moteur=x["moteur"], question=x["question"], observation=x["id"]))
                t["reponses"] += s["reponses"]
                t["net"] = t["net"] or hasard(0, deja, s["reponses"], x["reponses"]) < HASARD
    return [dict(domaine=h, nature=n, **t) for (h, n), t in sorted(trouvees.items(), key=lambda k: (not k[1]["net"], -k[1]["reponses"], k[0]))], comparees


# ── problèmes : registre commun des équipes ───────────────────────────────────────────
def registre_technique():
    chemin = Path(os.environ.get("SEOKB_REGISTRE_TECHNIQUE", REGISTRE))
    if not chemin.is_file():
        return None
    spec = importlib.util.spec_from_file_location("registre_technique", chemin)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def problemes(lignes, mois, precedent, domaine):
    """Statuts nouveau, connu, aggravé, corrigé, revenu et non recontrôlé, rendus par registre.py lui-même."""
    ancien = precedent or {"passages": [], "problemes": {}}
    par_cible = defaultdict(list)
    for x in (x for x in lignes if x["mois"] == mois):
        par_cible[f"{x['moteur']} · {x['question']}"].append(x)
    technique = registre_technique()
    if technique is None:
        return dict(ancien, problemes={i: p if p["statut"] == "corrigé" else dict(p, statut="non recontrôlé") for i, p in ancien["problemes"].items()}), \
            ["registre des problèmes introuvable, statuts non calculés"]
    constats, controlees, notes = [], [], []
    for cible, choix in sorted(par_cible.items()):
        vieux = ancien["problemes"].get(technique.ident(dict(type=TYPE, cible=cible)))
        x = next((c for c in choix if vieux and c["protocole"] == vieux["protocole"]), max(choix, key=lambda c: (c["reponses"], c["protocole"])))
        meme = not vieux or x["protocole"] == vieux["protocole"]
        if x["etat"] == "inconnu":
            continue
        if x["etat"] == "citée":
            if meme and not x["conditions_inconnues"]:
                controlees.append(cible)
            elif vieux and vieux["statut"] != "corrigé":
                notes.append(f"{cible} : citée ce mois, mais dans d'autres conditions que le constat. Correction non établie.")
            continue
        gravite = "mineur" if x["nommees"] or not x["nom_connu"] else "important"
        if not meme and vieux["statut"] != "corrigé":
            gravite = vieux["gravite"]  # Un changement de conditions n'aggrave pas un problème.
        controlees.append(cible)
        constats.append(dict(type=TYPE, cible=cible, gravite=gravite, constat=f"Site cité dans 0 réponse sur {x['reponses']}, nommé dans {x['nommees']}.",
                             preuve=f"{domaine} · {x['du']} au {x['au']} · protocole {x['protocole']} · observation {x['id']}",
                             attendu="Au moins une réponse cite une page du site.", verification="Même question, mêmes conditions, au prochain relevé.",
                             moteur=x["moteur"], question=x["question"], protocole=x["protocole"], observation=x["id"], releve_au=x["au"], reponses=x["reponses"], exploratoire=x["exploratoire"]))
    with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
        base, passage = Path(t) / "registre", Path(t) / mois
        base.mkdir()
        (passage / "constats").mkdir(parents=True)
        (base / "registre.json").write_text(json.dumps(ancien, ensure_ascii=False), encoding="utf-8")
        (passage / "constats/geo.json").write_text(json.dumps(dict(controles=[TYPE], cibles_controlees={TYPE: controlees}, constats=constats), ensure_ascii=False), encoding="utf-8")
        technique.compare(base, passage)
        technique.applique(base, passage)
        return json.loads((base / "registre.json").read_text(encoding="utf-8")), notes


# ── étape 7 ─────────────────────────────────────────────────────────────────────────────
def pages_par_question(cfg, lignes, engagements):
    pages = {}
    for x in sorted(lignes, key=lambda x: x["mois"]):
        if x["pages"]:
            pages[x["question"]] = x["pages"][0].split("#")[0]
    for e in engagements:
        for q in e.get("questions") or []:
            if str(e.get("target") or "").startswith("http"):
                pages[q] = e["target"]
    pages.update((cfg.get("ia") or {}).get("pages_par_question") or {})
    return pages


def rapprocher(url, depuis, jusque, tickets):
    """Les actions mises en ligne entre deux mesures sur la même page. Une date ne prouve aucun effet."""
    ids = sorted(t["id"] for t in tickets if url and url in t["urls"] and t.get("deployed_on") and
                 (not depuis or t["deployed_on"][:10] > depuis) and t["deployed_on"][:10] <= jusque)
    return dict(actions=ids, lecture="page non désignée" if not url else "aucune modification enregistrée" if not ids else
                "une modification, effet non démontré" if len(ids) == 1 else "plusieurs modifications, effets non séparables")


# ── constats transmis aux décisions du même mois ────────────────────────────────────────
def constats_geo(cfg, mois, registre, pages, connus):
    """Un dossier par page, jamais un par question. Un dossier déjà arbitré garde son mandat mot pour mot."""
    ouverts = [p for p in registre["problemes"].values() if p["statut"] in ("nouveau", "connu", "aggravé", "revenu")]
    groupes = defaultdict(list)
    for p in ouverts:
        groupes[pages.get(p["question"])].append(p)
    from decisions import ticket_id
    sorties = []
    for url, lot in sorted(groupes.items(), key=lambda x: x[0] or ""):
        lot.sort(key=lambda p: (p["question"], p["moteur"]))
        cle, cible = (CLE, url) if url else (CLE_SANS_PAGE, f"https://{cfg['domain']}/")
        n = len(lot)
        fiche = dict(
            key=cle, urls=[cible], kind="optimisation", work_group=CLE, owner="Consultant", hours=0.5, observed_on=max(p["releve_au"] for p in lot),
            title="Répondre aux questions sur lesquelles les IA ne citent pas le site" if url else "Désigner la page qui répond aux questions sans citation",
            fact=f"{n} question(s) sans aucune citation du site : " + " ; ".join(f"{p['question']} ({p['moteur']}, {p['statut']})" for p in lot),
            proof=[p["preuve"] for p in lot],
            action="Lire les sources citées sur ces questions, les comparer à la page, puis proposer une modification précise." if url else
                   "Choisir pour chaque question la page qui doit y répondre, ou décider de ne pas la suivre.",
            objective=dict(metric=METRIQUE, baseline=0, target=1, direction="min"), next_check=str(last_day(next_month(mois))),
            hypothesis="Si la page répond à ces questions avec des faits vérifiables, au moins une réponse la citera.",
            alternatives=["Changement du modèle ou des conditions de mesure", "Variation d'une réponse à l'autre", "Autre modification de la page ou des sources citées"],
            missing=["Estimation du triage initial, à chiffrer après lecture.", "Cible par défaut, une question citée sur ce lot. À confirmer à l'accord."],
            confidence="faible" if any(p["exploratoire"] for p in lot) else "moyenne",
            acceptance="Une modification précise, ou la raison de ne rien modifier, est consignée avec ses sources.")
        deja = connus.get(ticket_id(cle, [cible]))
        if deja and deja["events"]:
            for k in ("action", "owner", "hours", "dependencies", "acceptance", "expected_version", "objective", "rollback", "preserve", "handoff", "next_check",
                      "steps", "followup_kpi", "correction_condition", "hypothesis", "title", "kind", "route_to"):
                if deja.get(k) is not None:
                    fiche[k] = deja[k]
                else:
                    fiche.pop(k, None)
        sorties.append(dict(fiche, questions=[{k: p[k] for k in ("moteur", "question", "protocole", "reponses")} for p in lot]))
    return sorties


# ── étapes 1 à 6 ────────────────────────────────────────────────────────────────────────
def observer(projet, cfg, mois, brut, analyse, croisement, precedent, brut_avant, connus):
    precedent = precedent or {}
    domaine, engagements = cfg["domain"], brut.get("engagements_strategiques") or []
    etapes = []
    repris = [f for f in precedent.get("actions", []) if f["verdict"]["verdict"] in ("en cours", "non testée", "indécidable")]
    etapes.append(etape(1, "fait" if repris or engagements else "rien à reprendre", f"{len(engagements)} engagement(s) de la stratégie, {len(repris)} action(s) encore ouverte(s)."))

    sources = analyse.get("sources", {})
    attendues = cfg.get("expected_sources", [])
    ouvertes = [s for s in attendues if sources.get(s, {}).get("status") != "complet"]
    etapes.append(etape(2, "partiel" if ouvertes else "fait", "À compléter : " + ", ".join(ouvertes) + "." if ouvertes else f"{len(attendues)} source(s) attendue(s), toutes complètes."))

    lignes = questions_ia(cfg, projet, croisement)
    du_mois = [x for x in lignes if x["mois"] == mois]
    exploitables = sum(x["reponses"] for x in du_mois)
    if exploitables:
        raison = None
        etapes.append(etape(3, "fait", f"{len({x['question'] for x in du_mois})} question(s), {exploitables} réponse(s) exploitables, du {min(x['du'] for x in du_mois)} au {max(x['au'] for x in du_mois)}."))
    else:
        raison = "bloc ia absent de config.json" if not croisement else "relevé sans aucune réponse exploitable" if du_mois else "aucun relevé daté de ce mois" if lignes else croisement["visibilite"]["raison"]
        etapes.append(etape(3, "non mesuré", raison[0].upper() + raison[1:] + "."))

    geo = evolutions(lignes, mois)
    comparaison = analyse.get("portfolio_comparison") or {}
    clics = [dict(url=r["url"], avant=r.get("before"), apres=r.get("after"), ecart=r["delta"]) for r in comparaison.get("pages", [])
             if isinstance(r.get("delta"), (int, float)) and r["delta"]]
    clics.sort(key=lambda r: (-abs(r["ecart"]), r["url"]))
    compte = {s: sum(x["sens"] == s for x in geo) for s in ("gain", "perte", "stable", "non comparable")}
    comparables = sum(compte.values()) - compte["non comparable"]
    etapes.append(etape(4, "fait" if comparables and comparaison else "partiel" if comparables or comparaison else "non mesuré",
                        f"IA : {compte['gain']} question(s) gagnée(s), {compte['perte']} perdue(s), {compte['stable']} stable(s), {compte['non comparable']} non comparable(s). "
                        + (f"Google : {sum(r['ecart'] > 0 for r in clics)} page(s) en hausse, {sum(r['ecart'] < 0 for r in clics)} en baisse." if comparaison else "Google : aucune période comparable.")))

    questions, etats = nouvelles_questions(lignes, mois, brut, brut_avant)
    etapes.append(etape(5, "fait" if "comparé" in etats.values() else "non mesuré", f"{len(questions)} nouvelle(s). Questionnaire : {etats['questionnaire']}. Search Console : {etats['search_console']}."))
    domaines, comparees = nouvelles_sources(lignes, mois)
    etapes.append(etape(6, "fait" if comparees else "non mesuré", f"{sum(d['net'] for d in domaines)} domaine(s) nettement nouveau(x) sur {comparees} question(s) comparable(s), {len(domaines)} vu(s) pour la première fois." if comparees else "Aucune question comparable à un relevé précédent."))

    pages = pages_par_question(cfg, lignes, engagements)
    registre, notes = problemes(lignes, mois, precedent.get("problemes"), domaine)
    return dict(schema=SCHEMA, mois=mois, etapes=etapes, geo=dict(etat="mesuré" if exploitables else "non mesuré", raison=raison, questions=du_mois), panel=panel(lignes, mois),
                evolutions=dict(ia=geo, google=clics), nouvelles_questions=questions, nouvelles_sources=domaines, problemes=registre, notes=notes, pages=pages, constats=constats_geo(cfg, mois, registre, pages, connus))


# ── étapes 7 et 8 ───────────────────────────────────────────────────────────────────────
def modifications(observation, tickets, depuis):
    """Relie chaque variation aux mises en ligne prouvées. `tickets` sort des décisions : les livraisons du mois y sont."""
    mois, evolutions_ = observation["mois"], observation["evolutions"]
    ia = [dict(x, rapprochement=rapprocher(observation["pages"].get(x["question"]), x["depuis"], x["jusque"], tickets))
          if x["sens"] in ("gain", "perte") else x for x in evolutions_["ia"]]
    recentes = [t for t in tickets if (t.get("deployed_on") or "")[:7] >= depuis]
    google = [dict(r, rapprochement=rapprocher(r["url"], None, str(last_day(mois)), recentes)) for r in evolutions_["google"][:20]]
    livrees = sorted(t["id"] for t in tickets if (t.get("deployed_on") or "")[:7] == mois)
    relies = sum(bool(x.get("rapprochement", {}).get("actions")) for x in [*ia, *google])
    return dict(ia=ia, google=google), livrees, etape(7, "fait" if tickets else "rien à reprendre",
                f"{len(livrees)} mise(s) en ligne ce mois. {relies} variation(s) avec une modification sur la même page.")


def suivre_cohortes(croisement, mois, precedent):
    """Toutes les cohortes connues, avec ce qui a bougé depuis le mois précédent.

    Une demande se signe souvent après son mois. Ne lire que la cohorte du mois cacherait ces ventes."""
    avant = {c["mois"]: c for c in ((precedent or {}).get("commercial") or {}).get("cohortes", [])}
    sorties = []
    for c in (c for c in (croisement or {}).get("cohortes", []) if c["connu"] and c["mois"] <= mois):
        lignes = {k: {n: v[n] for n in ("demandes", "qualifies", "clients", "ca", "ventes_a_verifier")} for k, v in c["lignes"].items()}
        vieille, ecarts = avant.get(c["mois"]), {}
        for k, v in lignes.items() if vieille else ():
            bouge = {n: v[n] - vieille["lignes"][k][n] for n in ("demandes", "qualifies", "clients")
                     if None not in (v[n], vieille["lignes"][k][n]) and v[n] != vieille["lignes"][k][n]}
            if bouge:
                ecarts[k] = bouge
        close = not any(c["ouvert"].values())
        sorties.append(dict(mois=c["mois"], premiere_lecture=not vieille, close=close, nouvellement_close=bool(close and vieille and not vieille["close"]), ouvert=c["ouvert"], lignes=lignes, ecarts=ecarts))
    return sorties


def resultats_commerciaux(analyse, croisement, mois, precedent=None):
    cohorte = next((c for c in (croisement or {}).get("cohortes", []) if c["mois"] == mois), None)
    commercial = dict(etat=(analyse.get("commercial") or {}).get("status"), qualifiees=(analyse.get("business") or {}).get("qualified"),
                      ia=dict(ouvert=cohorte["ouvert"], lignes={k: {n: v[n] for n in ("demandes", "qualifies", "clients")} for k, v in cohorte["lignes"].items()}) if cohorte and cohorte["connu"] else None)
    commercial["cohortes"] = suivre_cohortes(croisement, mois, precedent)
    bougees = [c["mois"] for c in commercial["cohortes"] if c["mois"] < mois and (c["ecarts"] or c["nouvellement_close"])]
    mur = commercial["etat"] == "mature"
    return commercial, etape(8, "fait" if mur else "partiel" if commercial["ia"] or commercial["cohortes"] or commercial["qualifiees"] is not None else "non mesuré",
                        (f"{commercial['qualifiees']} demande(s) qualifiée(s)." if commercial["qualifiees"] is not None else "Demandes qualifiées inconnues.")
                        + ("" if mur else " Qualification non close : aucun bilan commercial définitif.")
                        + (" Demandes de mois antérieurs ayant évolué : " + ", ".join(bougees) + "." if bougees else ""))


# ── étape 9 ─────────────────────────────────────────────────────────────────────────────
def fiche_dossier(t, engagement, constat):
    """Les sept champs d'une action. Un champ absent reste nommé dans `manquants`, il n'est pas rempli."""
    but, e = t.get("objective") or {}, engagement or {}
    reference_ = e.get("baseline") if isinstance(e.get("baseline"), dict) else {}
    initial = None
    if but.get("baseline") is not None:
        initial = dict(metrique=but.get("metric"), valeur=but["baseline"], origine="dossier")
    elif reference_:
        initial = dict(metrique=e.get("indicator"), valeur=reference_.get("value"), origine=reference_.get("source_ref") or reference_.get("reason"))
    cible = dict(metrique=but["metric"], cible=but.get("target"), sens=but.get("direction")) if but.get("metric") and but.get("target") is not None else \
        dict(metrique=e["indicator"], cible=e["critere"], sens=None) if e.get("indicator") else None
    return dict(id=t["id"], origine="dossier", engagement=e.get("id"), titre=t.get("title") or t["action"], urls=t["urls"], type=t["kind"], portee=t["scope"],
                probleme=t["observation"], etat_initial=initial, hypothese=t.get("hypothesis") or e.get("hypothese"), preuve=t["proof"] or e.get("preuves"),
                metrique_cible=cible, responsable=t.get("owner") or e.get("responsable"), deploye_le=t.get("deployed_on"),
                verification_le=t.get("next_check") or e.get("echeance"), accepte_le=t.get("accepted_on"),
                questions=(constat or {}).get("questions"), hypothese_ref=e.get("hypothese_ref"))


def fiche_engagement(e):
    base = e.get("baseline") if isinstance(e.get("baseline"), dict) else None
    return dict(id=e["id"], origine="stratégie", engagement=e["id"], titre=e["action"], urls=[e["target"]] if str(e.get("target") or "").startswith("http") else [],
                type=None, portee=digest([e["id"], e["version"]]), probleme=None,
                etat_initial=dict(metrique=e.get("indicator"), valeur=base.get("value"), origine=base.get("source_ref") or base.get("reason")) if base else None,
                hypothese=e.get("hypothese"), preuve=e.get("preuves") or [e["source"]], metrique_cible=dict(metrique=e["indicator"], cible=e["critere"], sens=None) if e.get("indicator") else None,
                responsable=e.get("responsable"), deploye_le=None, verification_le=e.get("echeance"), accepte_le=e["validation"], questions=None, hypothese_ref=e.get("hypothese_ref"))


def figer(fiche, ancienne):
    """À la mise en ligne, l'attente est figée. Une réécriture ultérieure est signalée et n'entre pas dans le bilan."""
    fiche.update(ecarts=[], precedentes=list((ancienne or {}).get("precedentes", [])), fige=bool(fiche["deploye_le"]))
    if ancienne and ancienne["fige"]:
        if ancienne["portee"] == fiche["portee"] and ancienne["deploye_le"] == fiche["deploye_le"]:
            for k in FIGES:
                if fiche[k] != ancienne[k]:
                    if k not in ("preuve", "questions"):
                        fiche["ecarts"].append(f"{k} modifié après la mise en ligne, valeur d'origine conservée")
                    fiche[k] = ancienne[k]
        else:
            fiche["precedentes"].append({k: ancienne[k] for k in ("portee", "deploye_le", "verdict", *FIGES)})
    fiche["manquants"] = [k for k in REQUIS if not fiche[k]]
    return fiche


def juger(fiche, t, questions_mois, tickets, mois, asof):
    """Un objectif atteint ne valide l'hypothèse que si une seule modification peut l'expliquer."""
    def rendre(verdict, raison, mesure=None, **k):
        return dict(mois=mois, verdict=verdict, raison=raison, mesure=mesure, **k)
    if t is None:
        return rendre("non testée", "Aucun dossier rapproché. Mise en œuvre à vérifier.")
    if not fiche["deploye_le"]:
        return rendre("non testée", "Aucune mise en ligne prouvée.")
    if t["state"] in ("déploiement hors accord", "version à réconcilier"):
        return rendre("indécidable", f"Dossier « {t['state']} ».")
    if not fiche["hypothese"]:
        return rendre("indécidable", "Aucune hypothèse écrite avant la mise en ligne.")
    if t["state"] == "régression observée":
        return rendre("invalidée", "Régression observée.", t.get("observed_value"))
    echeance = fiche["verification_le"]
    if not echeance:
        return rendre("indécidable", "Aucune échéance de vérification convenue.")
    if asof < echeance or t["state"] == "test en cours":
        return rendre("en cours", f"Vérification prévue le {echeance}.")
    sens, mesure, jour = None, None, None
    if t["state"] in ("objectif atteint", "objectif manqué"):
        sens, mesure, jour = t["state"] == "objectif atteint", t["observed_value"], t["measured_on"]
    elif (fiche["metrique_cible"] or {}).get("metrique") == METRIQUE and fiche["questions"]:
        par = {(x["moteur"], x["question"], x["protocole"]): x for x in questions_mois}
        suivies = [par.get((q["moteur"], q["question"], q["protocole"])) for q in fiche["questions"]]
        if not any(x["reponses"] for x in questions_mois):
            return rendre("en cours", "Vérification prévue dans un mois suivant.") if echeance > str(last_day(mois)) else rendre("indécidable", "Aucun relevé IA ce mois.")
        if None in suivies:
            return rendre("indécidable", "Questions retirées du questionnaire ou conditions de mesure changées.")
        if any(x["conditions_inconnues"] for x in suivies):
            return rendre("indécidable", "Conditions de mesure inconnues.")
        if min(x["du"] for x in suivies) <= fiche["deploye_le"][:10] or max(x["au"] for x in suivies) < echeance:
            return rendre("indécidable", "Relevé antérieur à l'échéance ou à cheval sur la mise en ligne.")
        if any(x["etat"] == "inconnu" for x in suivies):
            return rendre("indécidable", "Réponses non déterminées.")
        mesure, jour = sum(x["etat"] == "citée" for x in suivies), max(x["au"] for x in suivies)
        if any(x["exploratoire"] for x in suivies) or any(q["reponses"] < MINIMUM for q in fiche["questions"]):
            return rendre("indécidable", f"Moins de {MINIMUM} réponses par question.", mesure)
        # Toutes ces questions partaient de zéro citation : une citation isolée ne suffit pas à conclure.
        nettes = sum(x["etat"] == "citée" and hasard(0, q["reponses"], x["citees"], x["reponses"]) < HASARD for q, x in zip(fiche["questions"], suivies))
        sens = mesure >= fiche["metrique_cible"]["cible"]
        if sens and nettes < fiche["metrique_cible"]["cible"]:
            return rendre("indécidable", "Quelques citations apparues, écart compatible avec la variation d'une réponse à l'autre.", mesure)
    if sens is None:
        return rendre("indécidable", t["decision"])
    debut = fiche["deploye_le"][:7] + "-01"
    autres = sorted(o["id"] for o in tickets if o["id"] != fiche["id"] and set(o["urls"]) & set(fiche["urls"]) and o.get("deployed_on") and debut <= o["deployed_on"][:10] <= (jour or asof)[:10])
    if autres:
        return rendre("indécidable", ("Objectif atteint" if sens else "Objectif manqué") + ", mais d'autres modifications ont touché la même page : " + ", ".join(autres) + ".", mesure, conteste=True)
    return rendre("validée" if sens else "invalidée", "Objectif atteint à l'échéance, mesure comparable." if sens else "Objectif manqué à l'échéance, mesure comparable.", mesure)


# ── étape 10 ────────────────────────────────────────────────────────────────────────────
def reviser(actions, observation, plan):
    """Des propositions. La stratégie validée ne change qu'après l'accord du consultant."""
    ids_plan = {r["id"] for r in plan["rows"]}
    geo = {(c["key"], c["urls"][0]): c for c in observation["constats"]}
    sorties = []

    def proposer(f, proposition, motif, du_mois=False):
        sorties.append(dict(action=f["id"], engagement=f["engagement"], titre=f["titre"], proposition=proposition, motif=motif, observe_ce_mois=du_mois, etat="à valider"))
    pertes = {observation["pages"].get(x["question"]) for x in observation["evolutions"]["ia"] if x["sens"] == "perte"}
    for f in actions:
        v = f["verdict"]
        if v["mois"] == observation["mois"] and v["verdict"] == "invalidée":
            proposer(f, "Revoir l'hypothèse avant toute nouvelle modification", v["raison"], True)
        elif v["verdict"] == "indécidable" and f["fige"]:
            proposer(f, "Conserver la version et refaire la mesure", v["raison"])
        elif v["verdict"] == "validée" and f["nouveau_verdict"]:
            proposer(f, "Maintenir, puis étudier l'extension aux pages comparables", v["raison"], True)
        elif f["engagement"] and not f["fige"] and set(f["urls"]) & (pertes - {None}):
            proposer(f, "Avancer", "Une question suivie n'obtient plus de citation sur cette page.", True)
        elif f["origine"] == "stratégie" and set(f["urls"]) & {u for (cle, u) in geo if cle == CLE}:
            proposer(f, "Réexaminer avec les questions sans citation", "La même page est visée par un dossier issu du relevé IA du mois.", True)
        elif f["origine"] == "dossier" and (f["cle"], f["urls"][0]) in geo and not f["accepte_le"] and not f["fige"]:
            proposer(f, "Ajouter au plan" if f["id"] in ids_plan else "Arbitrer, hors capacité du mois", geo[(f["cle"], f["urls"][0])]["fact"], True)
    return sorties


# ── étape 11 ────────────────────────────────────────────────────────────────────────────
def transmissions(nom, actions, revisions, tickets, deja):
    paquets, bloquees, cles = defaultdict(list), [], dict(deja)
    for f in actions:
        t = tickets.get(f["id"])
        if not t or not t.get("accepted_on") or f["fige"] or t.get("defer_until"):
            continue
        if f["manquants"]:
            bloquees.append(dict(action=f["id"], manquants=f["manquants"]))
            continue
        equipe = "team-technique" if t.get("route_to") == "Technique" else EQUIPES[t["kind"]]
        cle = digest([nom, f["id"], f["portee"]])[:16]
        paquets[equipe].append(dict(cle=cle, etat="accord donné", nouveau=cle not in deja, **{k: f[k] for k in ("id", "titre", "urls", "portee", *REQUIS, "deploye_le", "questions")},
                                    action=t["action"], reception=t["acceptance"], retour_arriere=t["rollback"]))
        cles.setdefault(cle, None)
    for r in revisions:
        cle = digest([nom, r["action"], r["proposition"]])[:16]
        paquets["team-strategie"].append(dict(r, cle=cle, nouveau=cle not in deja))
        cles.setdefault(cle, None)
    return dict(paquets), bloquees, cles


# ── étape 12 ────────────────────────────────────────────────────────────────────────────
def enseignements(nom, actions, journal, mois, precedents):
    """Un résultat appartient d'abord au client où il a été mesuré. Sa généralisation est une décision séparée."""
    acquis = {e["id"]: e for e in precedents}
    for f in actions:
        v = f["verdict"]
        if v["verdict"] not in ("validée", "invalidée", "indécidable") or not f["fige"]:
            continue
        ident = "ENS-" + digest([nom, f["id"], f["portee"], f["deploye_le"]])[:8]
        neuf = dict(id=ident, action=f["id"], titre=f["titre"], urls=f["urls"], hypothese=f["hypothese"], hypothese_ref=f["hypothese_ref"], verdict=v["verdict"], raison=v["raison"], mesure=v["mesure"],
                    etat_initial=f["etat_initial"], metrique_cible=f["metrique_cible"], deploye_le=f["deploye_le"], mois=mois, preuve=f["preuve"],
                    portee="client", historique=[])
        avant = acquis.get(ident)
        if avant:
            neuf["historique"] = list(avant["historique"])
            if avant["verdict"] == v["verdict"]:
                neuf["mois"] = avant["mois"]
            else:
                neuf["historique"].append({k: avant[k] for k in ("mois", "verdict", "raison", "mesure")})
        acquis[ident] = neuf
    for e in acquis.values():
        e.update(etat="à valider" if e["verdict"] != "indécidable" else "indécidable, à remesurer", decision=None, portee="client")
        for d in (d for d in journal if d["id"] == e["id"]):
            e.update(etat=d["decision"] if d["verdict"] == e["verdict"] else "à revoir, le verdict a changé", decision=d, portee=d["portee"])
    return sorted(acquis.values(), key=lambda e: (e["mois"], e["id"]))


# ── étapes 7 à 12 ───────────────────────────────────────────────────────────────────────
def conclure(nom, observation, analyse, croisement, decisions, precedent, courant, journal, asof):
    precedent, courant, mois = precedent or {}, courant or {}, observation["mois"]
    evolutions_, livrees, sept = modifications(observation, decisions["tickets"], precedent.get("mois") or mois)
    commercial, huit = resultats_commerciaux(analyse, croisement, mois, precedent)
    observation = dict(observation, evolutions=evolutions_)
    tickets = {t["id"]: t for t in decisions["tickets"]}
    constats = {(c["key"], c["urls"][0]): c for c in observation["constats"]}
    lies, seuls = {}, []
    for e in decisions.get("strategie", []):
        t = tickets.get(e.get("ticket"))
        if t and e.get("scope") == t["scope"] and t["id"] not in lies:
            lies[t["id"]] = e
        else:
            seuls.append(e)
    # L'édition courante du mois prime : une révision tardive ne rouvre pas une attente déjà figée.
    anciennes = {**{f["id"]: f for f in precedent.get("actions", [])}, **{f["id"]: f for f in courant.get("actions", []) if f["fige"] or f["accepte_le"]}}
    dernier = {f["id"]: f for f in precedent.get("actions", [])}
    actions, alertes = [], list(observation["notes"])
    for t, f in [*((t, fiche_dossier(t, lies.get(t["id"]), constats.get((t["key"], t["urls"][0])))) for t in tickets.values()), *((None, fiche_engagement(e)) for e in seuls)]:
        vieille = anciennes.get(f["id"])
        # Une question citée depuis quitte le constat du mois. Le lot accepté, lui, ne change plus.
        if vieille and vieille["questions"] and vieille["portee"] == f["portee"] and (f["accepte_le"] or not f["questions"]):
            f["questions"] = vieille["questions"]
        figer(f, vieille)
        f["cle"] = t["key"] if t else None
        f["verdict"] = juger(f, t, observation["geo"]["questions"], decisions["tickets"], mois, asof)
        histoire = [v for v in dernier.get(f["id"], {}).get("verdicts", []) if v["mois"] != mois]
        acquis = histoire[-1] if histoire else None
        if acquis and acquis["verdict"] in ("validée", "invalidée") and f["verdict"]["verdict"] == "indécidable" and not f["verdict"].get("conteste") and \
                all(vieille.get(k) == f[k] for k in ("portee", "deploye_le")):
            f["verdict"] = acquis  # Un mois sans mesure n'efface pas un bilan déjà rendu.
            histoire = histoire[:-1]
        f["nouveau_verdict"] = f["verdict"]["mois"] == mois and (not histoire or histoire[-1]["verdict"] != f["verdict"]["verdict"])
        f["verdicts"] = [*histoire, f["verdict"]]
        alertes += [f"{f['id']} · {x}." for x in f["ecarts"]]
        actions.append(f)
    par_page = defaultdict(list)
    for f in actions:
        for u in f["urls"]:
            par_page[u].append(f)
    for u, lot in sorted(par_page.items()):
        dossiers = [f["id"] for f in lot if f["origine"] == "dossier"]
        alertes += [f"{f['id']} · engagement et dossier(s) {', '.join(dossiers)} visent {u}. À rapprocher pour ne pas compter deux fois la même action."
                    for f in lot if f["origine"] == "stratégie" and dossiers]
    actions.sort(key=lambda f: (f["origine"], f["id"]))
    etapes = [*observation["etapes"], sept, huit]
    n = {v: sum(f["verdict"]["verdict"] == v for f in actions) for v in VERDICTS}
    etapes.append(etape(9, "fait" if n["validée"] + n["invalidée"] else "partiel" if n["indécidable"] or n["en cours"] else "rien à trancher", ", ".join(f"{v} {n[v]}" for v in VERDICTS) + "."))
    revisions = reviser(actions, observation, decisions["plan"])
    etapes.append(etape(10, "à valider" if revisions else "rien à proposer", f"{len(revisions)} proposition(s), dont {sum(r['observe_ce_mois'] for r in revisions)} issue(s) des observations du mois."))
    paquets, bloquees, cles = transmissions(nom, actions, revisions, tickets, precedent.get("transmises", {}))
    etapes.append(etape(11, "fait" if paquets else "rien à transmettre", ", ".join(f"{k} {len(v)}" for k, v in sorted(paquets.items())) + "." if paquets else "Aucune action acceptée ni priorité à revoir."))
    if bloquees:
        etapes[-1]["resume"] += f" {len(bloquees)} action(s) retenue(s), fiche incomplète."
    acquis = enseignements(nom, actions, journal or [], mois, precedent.get("enseignements", []))
    attente = sum(e["etat"].startswith("à") for e in acquis)
    etapes.append(etape(12, "à valider" if attente else "fait" if acquis else "rien à retenir", f"{len(acquis)} résultat(s) conservé(s), {attente} à valider."))
    return dict({k: v for k, v in observation.items() if k != "notes"}, etapes=etapes, livrees=livrees, commercial=commercial, actions=actions, revisions=revisions, transmissions=paquets, bloquees=bloquees,
                transmises={k: v or mois for k, v in cles.items()}, enseignements=acquis, alertes=alertes)


# ── rapport ─────────────────────────────────────────────────────────────────────────────
def valeur(x):
    return "inconnu" if x is None else x


def rapport(b, domaine):
    from decisions import cell, table
    L = [f"# Boucle d'apprentissage · {b['mois']}", "", f"{domaine}. Les priorités et les enseignements ci-dessous attendent un accord.", "", "## Les douze étapes", ""]
    L += table(["Étape", "État", "Constat"], [(f"{e['n']}. {e['titre']}", e["etat"], e["resume"]) for e in b["etapes"]])
    L += ["## Priorités à revoir", ""]
    L += table(["Action", "Proposition", "Motif", "Observé ce mois"], [(f"{r['titre']} ({r['action']})", r["proposition"], r["motif"], "oui" if r["observe_ce_mois"] else "non") for r in b["revisions"]]) if b["revisions"] else ["Aucune proposition.", ""]
    L += ["## Présence dans les réponses des IA", ""]
    if b["geo"]["etat"] == "mesuré":
        evo = {x["observation"]: x for x in b["evolutions"]["ia"]}
        L += table(["Question", "Moteur", "Réponses avec citation", "Évolution", "Modification rapprochée"], [
            (x["question"], x["moteur"], f"{x['citees']} sur {x['reponses']}" + (f", {x['indeterminees']} non déterminée(s)" if x["indeterminees"] else ""),
             evo[x["id"]]["sens"] + (f" : {', '.join(evo[x['id']]['raisons'])}" if evo[x["id"]]["raisons"] else "") + (", échantillon réduit" if x["exploratoire"] else ", écart possible par hasard" if evo[x["id"]]["net"] is False else ""),
             (evo[x["id"]].get("rapprochement") or {}).get("lecture", "")) for x in b["geo"]["questions"]])
    else:
        L += [f"Non mesurée : {b['geo']['raison']}.", ""]
    for moteur, p in b["panel"].items():
        if p["etat"] == "changé":
            L += [f"- {moteur} : questionnaire changé depuis {p['de']}. {len(p['ajoutees'])} question(s) ajoutée(s), {len(p['retirees'])} retirée(s), {p['communes']} commune(s)."
                  + (" Conditions de mesure différentes : aucune comparaison." if p["conditions_changees"] else "")]
        elif p["etat"] != "inchangé":
            L += [f"- {moteur} : {p['etat']}."]
    L += ["", "## Problèmes suivis", ""]
    suivis = sorted(b["problemes"]["problemes"].values(), key=lambda p: (p["statut"], p["cible"]))
    L += table(["Question et moteur", "Statut", "Gravité", "Constat", "Vu le"], [(p["cible"], p["statut"], p["gravite"], p["constat"], p["vu_le"]) for p in suivis]) if suivis else ["Aucun.", ""]
    L += ["## Nouvelles questions", "", *(f"- {cell(q['question'])} ({q['origine']}). {q['lecture']}" for q in b["nouvelles_questions"])] if b["nouvelles_questions"] else ["## Nouvelles questions", "", "Aucune relevée."]
    L += ["", "## Nouvelles sources citées", ""]
    nettes = [s for s in b["nouvelles_sources"] if s["net"]]
    L += table(["Domaine", "Nature", "Réponses", "Questions"], [(s["domaine"], s["nature"], s["reponses"], len(s["questions"])) for s in nettes[:20]]) if nettes else ["Aucune nette.", ""]
    reste = len(b["nouvelles_sources"]) - len(nettes[:20])
    L += [f"{reste} autre(s) domaine(s) vu(s) pour la première fois, liste dans `boucle.json`.", ""] if reste else []
    L += ["## Résultats commerciaux", ""]
    if b["commercial"]["cohortes"]:
        from croisement_ia import CATEGORIES, nombre, somme
        noms = dict(demandes="demandes", qualifies="qualifiées", clients="clients")
        L += table(["Mois de la demande", "Origine", "Demandes", "Qualifiées", "Clients signés", "Chiffre d'affaires vérifié", "Depuis le mois précédent", "Cohorte"], [
            (c["mois"], CATEGORIES[k], *(nombre(v[n], bool(c["ouvert"][n])) for n in noms), somme(v, bool(c["ouvert"]["clients"])) if k in ("directe", "assistee") else "non relié à l'IA",
             ", ".join(f"{noms[n]} {e:+d}" for n, e in c["ecarts"].get(k, {}).items()) or ("première lecture" if c["premiere_lecture"] else "inchangé"), "close" if c["close"] else "ouverte")
            for c in b["commercial"]["cohortes"][-4:] for k, v in c["lignes"].items()])
        L += ["Une vente qui suit une citation ou une mise en ligne ne leur est pas attribuée.", ""]
    else:
        L += ["Non mesurés par origine.", ""]
    L += ["## Actions suivies", ""]
    vives = [f for f in b["actions"] if f["fige"] or f["accepte_le"] or f["cle"] in (CLE, CLE_SANS_PAGE)]
    if vives:
        L += table(["Action", "État initial", "Hypothèse", "Preuve", "Cible", "Responsable", "En ligne le", "Vérification", "Verdict"], [
            (f"{f['titre']} ({f['id']})", f"{valeur(f['etat_initial']['valeur'])}" if f["etat_initial"] else "manquant", f["hypothese"] or "manquante", " ; ".join(map(str, f["preuve"] or [])) or "manquante",
             f"{f['metrique_cible']['metrique']} : {f['metrique_cible']['cible']}" if f["metrique_cible"] else "manquante", f["responsable"] or "manquant", f["deploye_le"] or "non", f["verification_le"] or "manquante",
             f"{f['verdict']['verdict']}. {f['verdict']['raison']}") for f in vives])
    autres = len(b["actions"]) - len(vives)
    L += [f"{autres} proposition(s) sans accord restent dans `boucle.json`." if autres else "", "", "## Résultats indécidables", ""]
    L += [f"- {cell(f['titre'])} ({f['id']}) : {cell(f['verdict']['raison'])}" for f in b["actions"] if f["verdict"]["verdict"] == "indécidable"] or ["Aucun."]
    L += ["", "## Enseignements", ""]
    L += table(["Référence", "Hypothèse", "Verdict", "Portée", "État"], [(e["id"], e["hypothese"], e["verdict"], e["portee"], e["etat"]) for e in b["enseignements"]]) if b["enseignements"] else ["Aucun résultat à retenir.", ""]
    if b["bloquees"]:
        L += ["## Actions retenues avant transmission", "", *(f"- {x['action']} : {', '.join(x['manquants'])}." for x in b["bloquees"]), ""]
    if b["alertes"]:
        L += ["## À vérifier", "", *(f"- {cell(a)}" for a in b["alertes"]), ""]
    return "\n".join(str(x) for x in L) + "\n"


def ecrire(b, domaine, dossier):
    from storage import save
    save(dossier / "boucle.json", b)
    (dossier / "boucle.md").write_text(rapport(b, domaine), encoding="utf-8")
    for equipe, lignes in b["transmissions"].items():
        save(dossier / "transmissions" / (equipe + ".json"), dict(schema="transmission-performance/1", mois=b["mois"], domaine=domaine, destinataire=equipe, actions=lignes))
