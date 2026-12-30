"""Présence dans les réponses IA, sessions, demandes et ventes : un historique, des preuves, quatre catégories d'attribution.

Aucun accès réseau. Le module s'active avec le bloc `ia` de config.json (references/croisement-ia.md).

La visibilité et l'attribution sont calculées séparément. `classer` ne reçoit ni mention, ni citation, ni
relevé de moteur : une vente ne peut pas être rattachée à l'IA parce qu'une citation la précède.
Un compte vaut zéro seulement si sa source couvre tout le mois. Sinon il vaut « au moins » ou null.
"""
import csv
import hashlib
import re
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from functools import lru_cache
from pathlib import Path
from statistics import mean
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from analyse import QUALIFIED, num, url_key
from imports import read_inputs
from chemins import preparer
from preuves import is_local, private_path
from storage import digest, last_day, load, next_month

SCHEMA = "croisement-ia/1"
CATEGORIES = {"directe": "Directement attribuable", "assistee": "Assistée", "declarative": "Déclarative",
              "non_attribuable": "Non attribuable"}
SIGNAUX = {"mention": "Mention", "recommandation": "Recommandation", "citation_integree": "Citation directe",
           "panneau_sources": "Panneau Sources"}
STATUTS = QUALIFIED | {"pending", "rejected", "lost"}
ASSISTANTS = {"ChatGPT": ["chatgpt.com", "chat.openai.com"], "Perplexity": ["perplexity.ai"], "Gemini": ["gemini.google.com"],
              "Copilot": ["copilot.microsoft.com"], "Claude": ["claude.ai"], "Mistral": ["chat.mistral.ai"],
              "DeepSeek": ["chat.deepseek.com"], "Grok": ["grok.com"], "Meta AI": ["meta.ai"]}
SANS_VALEUR = {"", "(direct)", "direct", "(none)", "(not set)", "inconnu", "unknown"}
IA_SANS_NOM = {"ia", "une ia", "assistant ia", "intelligence artificielle"}
TOUTES = "Toutes les situations"
SANS_SITUATION = "Situation non renseignée"
REPETITION = timedelta(hours=24)


EXPLOITABLES = ("ok", "tronquee")


def regles(p):
    fin = f"{p['signature_days']} jours" if p["signature_days"] is not None else "un délai non défini : le nombre de clients reste un minimum"
    return {
        "visibilite": "Réponses positives sur réponses déterminées. Une réponse inconnue sort du taux et reste comptée.",
        "part-de-voix": "Réponses qui nomment la marque, sur l'ensemble des réponses qui nomment la marque ou un concurrent déclaré. Une marque compte une fois par réponse.",
        "sessions": "Sessions dont la provenance mesurée est un assistant IA connu. Une session sans provenance n'est pas comptée comme IA.",
        "demandes": "Une demande par prospect, rangée au mois de sa première demande. Les essais et les répétitions sont retirés.",
        "directe": "La session de la première demande vient d'un assistant IA, d'après Analytics ou la provenance enregistrée par le formulaire.",
        "assistee": f"Une session antérieure du même visiteur vient d'un assistant IA, dans les {p['attribution_days']} jours avant la demande. La session de la demande a une autre provenance ou une provenance inconnue.",
        "declarative": "Le prospect a répondu qu'il venait d'une IA. Aucune session ne le confirme.",
        "non_attribuable": "Aucune trace, une autre provenance, ou des traces contradictoires.",
        "qualification": f"Dernier statut du CRM : qualifié, opportunité ou signé. La cohorte est close {p['qualification_days']} jours après la fin du mois.",
        "clients": f"Un client par compte, rangé au mois de sa première demande. La cohorte est close après {fin}.",
        "chiffre-affaires": "Ventes signées avec montant, devise et pièce. Seules les ventes directes et assistées entrent dans le chiffre d'affaires relié à l'IA, sur deux lignes séparées.",
        "limite": "Une citation, une hausse de mentions ou deux courbes qui montent ensemble n'attribuent aucune vente.",
    }


# ── lecture ─────────────────────────────────────────────────────────────────────────────
class Journal:
    """Les écarts trouvés, comptés par contrôle. Rien n'est retiré sans y laisser une ligne."""
    def __init__(self):
        self.lignes = defaultdict(list)

    def note(self, controle, ref):
        self.lignes[controle].append(ref)

    def sortie(self):
        return [dict(controle=k, nombre=len(v), references=v) for k, v in sorted(self.lignes.items())]


def pluriel(n, mot):
    return f"{n} {mot}" + ("s" if n > 1 else "")


def moment(valeur, zone):
    """Jour civil du projet, et instant exact quand l'heure est connue."""
    texte = str(valeur)
    if "T" not in texte and " " not in texte:
        return date.fromisoformat(texte), None
    t = datetime.fromisoformat(texte.replace("Z", "+00:00"))
    t = t.astimezone(zone) if t.tzinfo else t.replace(tzinfo=zone)
    return t.date(), t


def avant(a, b, strict=False):
    """a précède b. Sans heure, deux dates égales ne suffisent pas pour un ordre strict."""
    if a[1] and b[1]:
        return a[1] < b[1] or not strict and a[1] == b[1]
    return a[0] < b[0] or not strict and a[0] == b[0]


def fichiers(projet, cfg, mois):
    base = projet / "inputs"
    chemins = [base / (mois + ".json")]
    for spec in cfg.get("imports", {}).values():
        p = base / spec["path"].replace("{month}", mois)
        if p.resolve().is_relative_to(base.resolve()):
            chemins += [p, p.with_suffix(".meta.json")]
    return sorted({p for p in chemins if p.is_file()})


def releves(projet, cfg):
    """Fichiers de relevés GEO, dans inputs/ia/visibilite ou aux emplacements déclarés par le projet."""
    ia, trouves, absents = cfg["ia"], [], []
    for p in [projet / "inputs/ia/visibilite", *(Path(x).expanduser() for x in ia.get("releves", []))]:
        if p.is_dir():
            trouves += [*p.glob("*.json"), *p.glob("*.jsonl")]
        elif p.is_file():
            trouves.append(p)
        elif p != projet / "inputs/ia/visibilite":
            absents.append(str(p))
    return sorted({p.resolve() for p in trouves}), absents


def annexes(projet, cfg):
    return [projet / "inputs/ia" / nom for nom in ("relectures.jsonl", "pages-tierces.jsonl")]


def mois_connus(projet, cfg, dernier):
    base, trouves = projet / "inputs", {dernier}
    for motif in ["{month}.json", *(s["path"] for s in cfg.get("imports", {}).values() if "{month}" in s["path"])]:
        expression = re.compile(re.escape(motif).replace(re.escape("{month}"), r"(\d{4}-\d\d)", 1).replace(re.escape("{month}"), r"\1"))
        for f in base.glob(motif.replace("{month}", "????-??")):
            m = expression.fullmatch(str(f.relative_to(base)))
            if m and m[1] <= dernier:
                trouves.add(m[1])
    mois, courant = [], min(trouves)
    while courant <= dernier:
        mois.append(courant)
        courant = next_month(courant)
    return mois


def signature(projet, cfg, mois):
    """Dates et tailles des fichiers lus, pour ne relancer que sur un changement."""
    chemins = [*(f for m in mois_connus(projet, cfg, mois) for f in fichiers(projet, cfg, m)), *releves(projet, cfg)[0],
               *(p for p in annexes(projet, cfg) if p.is_file())]
    return [[str(p), p.stat().st_mtime_ns, p.stat().st_size] for p in chemins]


def parametres(cfg):
    ia = cfg["ia"]
    marque = ia.get("marque") or {}
    if not marque.get("noms") or not marque.get("domaines"):
        raise ValueError("ia.marque : noms et domaines requis")
    noms = [n.casefold() for n in marque["noms"]]
    for c in ia.get("concurrents", []):
        if not c.get("nom") or not c.get("noms"):
            raise ValueError("ia.concurrents : nom et noms requis pour chaque concurrent")
        noms += [n.casefold() for n in c["noms"]]
    if len(noms) != len(set(noms)):
        raise ValueError("ia : un même nom désigne deux marques")
    delai = ia.get("signature_days")
    if delai is not None and (type(delai) is not int or delai < 0):
        raise ValueError("ia.signature_days : nombre de jours ou null")
    return dict(attribution_days=int(cfg.get("attribution_days", 30)), qualification_days=cfg["qualification_days"], signature_days=delai,
                formulaires_commerciaux=ia.get("formulaires_commerciaux"), concurrents=[c["nom"] for c in ia.get("concurrents", [])],
                assistants=tuple((nom, tuple(hotes)) for nom, hotes in {**ASSISTANTS, **ia.get("assistants", {})}.items()))


def couverture(source, erreur, mois, asof):
    """Complet, partiel ou absent. Un mois en cours reste partiel."""
    if erreur or not source:
        return dict(etat="absent", raison=erreur or "export absent")
    fiche = {k: source[k] for k in ("from", "through", "updated_at", "scope", "filters", "tracking_version", "qualification_rule", "access") if k in source}
    try:
        du, au = date.fromisoformat(source["from"][:10]), min(date.fromisoformat(source["through"][:10]), asof)
    except (KeyError, TypeError, ValueError):
        return dict(fiche, etat="partiel", raison="bornes de couverture absentes")
    raisons = []
    if du > date.fromisoformat(mois + "-01") or au < last_day(mois):
        raisons.append(f"export du {du} au {au}")
    if source.get("partial") or source.get("missing_days") or source.get("error"):
        raisons.append("lacune déclarée par la source")
    return dict(fiche, etat="partiel" if raisons else "complet", raison=" ; ".join(raisons) or None)


# ── provenance ──────────────────────────────────────────────────────────────────────────
@lru_cache(maxsize=65536)
def hote(valeur):
    texte = str(valeur or "").strip().lower()
    try:
        h = urlsplit(texte if "://" in texte else "//" + texte).hostname or ""
    except ValueError:
        return ""
    return h.removeprefix("www.").rstrip(".")


@lru_cache(maxsize=65536)
def assistant(valeur, connus):
    texte = str(valeur or "").strip().lower()
    h = hote(texte)
    for nom, hotes in connus:
        if texte == nom.lower() or any(h == x or h.endswith("." + x) for x in hotes):
            return nom
    return None


def provenance(ligne, connus, propres, analytics=False):
    """(état, assistant). États : ia, autre, inconnue, contradictoire.

    `source` est une mesure dans Analytics seulement. Dans un CRM, ce champ peut être saisi à la main."""
    referent, balise = ligne.get("referrer"), ligne.get("utm_source") or (ligne.get("source") if analytics else None)
    if hote(referent) in propres or str(referent or "").strip().lower() in SANS_VALEUR:
        referent = None
    if str(balise or "").strip().lower() in SANS_VALEUR:
        balise = None
    par_referent, par_balise = assistant(referent, connus), assistant(balise, connus)
    # Une adresse balisée par un assistant peut être recopiée ailleurs : les deux traces doivent concorder.
    if referent and balise and (par_referent or par_balise) and par_referent != par_balise:
        return "contradictoire", None
    nom = par_referent or par_balise
    return ("ia", nom) if nom else ("autre", None) if referent or balise else ("inconnue", None)


def declaration(valeur, connus):
    """Réponse exacte au choix proposé. Un texte libre se relit : « Claude » peut être une personne."""
    texte = str(valeur or "").strip()
    if not texte:
        return None, False
    nom = assistant(texte, connus) or ("Assistant non précisé" if texte.casefold() in IA_SANS_NOM else None)
    mots = r"(?<!\w)(?:ia|ai|gpt|%s)(?!\w)" % "|".join(re.escape(n.lower()) for n, _ in connus)
    return nom, not nom and bool(re.search(mots, texte.lower()))


# ── sessions ────────────────────────────────────────────────────────────────────────────
MESURES = {"sessions", "_ref", "users"}


def lire_sessions(par_mois, couv, p, propres, zone, asof, journal):
    individuelles, mois_sortie = {}, {}
    for mois, source in par_mois.items():
        etat = couv[mois]["sessions"]
        if etat["etat"] == "absent":
            mois_sortie[mois] = dict(etat="absent", grain=None, lignes=[])
            continue
        lignes = []
        for i, brute in enumerate(source["rows"], 1):
            r = dict(brute, _ref=f"{mois}/sessions#rows/{i}")
            try:
                r["_quand"] = moment(r.get("started_at") or r["date"], zone)
            except (KeyError, ValueError):
                journal.note("session sans date lisible", r["_ref"])
                continue
            if r["_quand"][0].isoformat()[:7] != mois or r["_quand"][0] > asof:
                journal.note("session hors du mois de son export", r["_ref"])
                continue
            r["_url"] = url_key(r.get("entry_url") or r.get("url"))
            if not r.get("session_id") and not num(r.get("sessions")):
                journal.note("session sans identifiant ni compte", r["_ref"])
                continue
            lignes.append(r)
        grains = {bool(r.get("session_id")) for r in lignes}
        cles = {frozenset(k for k in r if k not in MESURES and not k.startswith("_")) for r in lignes if not r.get("session_id")}
        if len(grains) > 1 or len(cles) > 1:
            # Un total et son détail dans le même export se compteraient deux fois.
            journal.note("grains mélangés dans l'export des sessions, mois non compté", f"{mois}/sessions")
            mois_sortie[mois] = dict(etat="incomparable", grain=None, lignes=[])
            continue
        gardees, vues = [], {}
        for r in sorted(lignes, key=lambda r: (r["_quand"][0], r["_ref"])):
            if r.get("session_id"):
                ident, connue = str(r["session_id"]), individuelles.get(str(r["session_id"]))
                if connue:
                    pareille = {k: v for k, v in connue.items() if k[0] != "_"} == {k: v for k, v in r.items() if k[0] != "_"}
                    journal.note("session en double" if pareille else "session en double, contenus différents", r["_ref"])
                    continue
                individuelles[ident] = r
                gardees.append(r)
                continue
            cle = tuple(sorted((k, str(v)) for k, v in r.items() if k not in MESURES and k[0] != "_"))
            if cle not in vues:
                vues[cle] = r
                gardees.append(r)
            elif vues[cle].get("sessions") == r["sessions"]:
                journal.note("ligne de sessions en double", r["_ref"])
            else:
                journal.note("deux comptes pour la même ligne de sessions, aucun retenu", r["_ref"])
                gardees = [x for x in gardees if x is not vues[cle]]
                etat = dict(etat, etat="partiel")
        for r in gardees:
            r["_etat"], r["_ia"] = provenance(r, p["assistants"], propres, analytics=True)
            if r["_etat"] == "contradictoire":
                journal.note("provenance contradictoire, session non comptée comme IA", r["_ref"])
        mois_sortie[mois] = dict(etat="mesure" if etat["etat"] == "complet" else "partiel",
                                 grain="session" if grains == {True} else "agrégé", lignes=gardees)
    visiteurs = defaultdict(list)
    for s in individuelles.values():
        if s.get("visitor_id"):
            visiteurs[str(s["visitor_id"])].append(s)
    return mois_sortie, individuelles, visiteurs


# ── CRM et demandes ─────────────────────────────────────────────────────────────────────
def lire_crm(par_mois, couv, zone, asof, journal):
    """Un état par prospect : le dernier daté. Deux états le même jour laissent le dossier en attente."""
    lignes, renvois = defaultdict(list), {}
    for mois, source in par_mois.items():
        if couv[mois]["crm"]["etat"] == "absent":
            continue
        for i, brute in enumerate(source["rows"], 1):
            r = dict(brute, _ref=f"{mois}/crm#rows/{i}")
            ident = str(r.get("lead_id") or "").strip()
            if not ident or r.get("status") not in STATUTS:
                journal.note("fiche CRM sans identifiant ou sans statut connu", r["_ref"])
                continue
            if r.get("attribution"):
                journal.note("attribution écrite dans le CRM, ignorée sans trace", r["_ref"])
            try:
                r["_demande"] = moment(r.get("submitted_at") or r["entry_date"], zone)
                quand = r.get("status_at") or r.get("qualified_at") or r.get("updated_at") or source.get("updated_at")
                r["_statut_le"] = moment(quand, zone) if quand else None
            except (KeyError, ValueError):
                journal.note("fiche CRM sans date lisible", r["_ref"])
                continue
            if r["_demande"][0] > asof or r["_statut_le"] and r["_statut_le"][0] > asof:
                journal.note("fiche CRM datée après l'arrêté", r["_ref"])
                continue
            if r["_statut_le"] and r["_statut_le"][0] < r["_demande"][0]:
                journal.note("statut antérieur à la demande, ignoré", r["_ref"])
                r["status"], r["_statut_le"] = "pending", None
            if r.get("merged_into"):
                renvois[ident] = str(r["merged_into"])
            lignes[ident].append(r)

    def principal(ident):
        vus = set()
        while ident in renvois and ident not in vus:
            vus.add(ident)
            ident = renvois[ident]
        if ident in vus:
            journal.note("fusion de fiches en boucle", ident)
            return min(vus)
        return ident
    prospects = defaultdict(list)
    for ident, rs in lignes.items():
        cible = principal(ident)
        if cible != ident:
            journal.note("fiches fusionnées par le CRM", ident)
        prospects[cible] += rs
    fiches = {}
    for ident, rs in prospects.items():
        uniques = {digest({k: v for k, v in r.items() if k[0] != "_"}): r for r in rs}
        if len(uniques) < len(rs):
            journal.note("fiche CRM en double", ident)
        dates = [r for r in uniques.values() if r["_statut_le"]] or list(uniques.values())
        dernier = max(r["_statut_le"][0] if r["_statut_le"] else date.min for r in dates)
        finales = [r for r in dates if (r["_statut_le"][0] if r["_statut_le"] else date.min) == dernier]
        heures = [r["_statut_le"][1] for r in finales if r["_statut_le"]]
        if heures and all(heures):
            finales = [r for r in finales if r["_statut_le"][1] == max(heures)]
        etat = finales[0]
        conflit = len({r["status"] for r in finales}) > 1
        if conflit:
            journal.note("statuts contradictoires à la même date, dossier en attente", ident)
        fiches[ident] = dict(statut="pending" if conflit else etat["status"], etat=etat, lignes=list(uniques.values()))
    return fiches, principal


def demandes(par_mois, couv, fiches, principal, p, zone, asof, journal):
    """Réunit les envois de formulaire et les fiches CRM. Un prospect = une demande."""
    envois, liens = {}, {}
    for ident, f in fiches.items():
        for r in f["lignes"]:
            for s in r.get("submission_ids") or []:
                if liens.setdefault(str(s), ident) != ident:
                    journal.note("un envoi relié à deux prospects, premier lien gardé", str(s))
    retenus = p["formulaires_commerciaux"]
    for mois, source in par_mois.items():
        if couv[mois]["formulaires"]["etat"] == "absent":
            continue
        for i, brute in enumerate(source["rows"], 1):
            r = dict(brute, _ref=f"{mois}/formulaires#rows/{i}")
            ident = str(r.get("submission_id") or "").strip()
            try:
                r["_demande"] = moment(r["submitted_at"], zone)
            except (KeyError, ValueError):
                ident = ""
            if not ident:
                journal.note("envoi sans identifiant ou sans date", r["_ref"])
            elif r["_demande"][0].isoformat()[:7] != mois or r["_demande"][0] > asof:
                journal.note("envoi hors du mois de son export", r["_ref"])
            elif r.get("test") in (True, 1, "true", "1"):
                journal.note("envoi d'essai", r["_ref"])
            elif retenus is not None and r.get("form_id") not in retenus:
                journal.note("formulaire non commercial", r["_ref"])
            elif ident in envois:
                pareil = {k: v for k, v in envois[ident].items() if k[0] != "_"} == {k: v for k, v in r.items() if k[0] != "_"}
                journal.note("envoi en double" if pareil else "envoi en double, contenus différents, premier gardé", r["_ref"])
            else:
                envois[ident] = r
    dossiers, recents = {}, {}
    for ident, r in sorted(envois.items(), key=lambda x: (x[1]["_demande"][0], str(x[1]["_demande"][1] or ""), x[0])):
        lie = liens.get(ident)
        ecrit = principal(str(r["lead_id"])) if r.get("lead_id") else None
        if lie and ecrit and lie != ecrit:
            journal.note("envoi relié à un autre prospect dans le CRM, lien du CRM gardé", r["_ref"])
        cle = lie or ecrit
        if not cle and r.get("visitor_id"):
            # Sans fiche, deux envois rapprochés du même visiteur sur le même formulaire sont une répétition.
            avant_lui = recents.get((r["visitor_id"], r.get("form_id")))
            if avant_lui:
                a, b = avant_lui[1]["_demande"], r["_demande"]
                if (b[1] - a[1] <= REPETITION) if a[1] and b[1] else a[0] == b[0]:
                    cle = avant_lui[0]
        cle = cle or "envoi:" + ident
        if r.get("visitor_id"):
            recents[(r["visitor_id"], r.get("form_id"))] = (cle, r)
        if cle in dossiers:
            journal.note("nouvel envoi d'un prospect déjà compté", r["_ref"])
        dossiers.setdefault(cle, []).append(r)
    for ident, f in fiches.items():
        if ident not in dossiers:  # Demande reçue hors formulaire, ou formulaire absent de l'export.
            dossiers[ident] = [min(f["lignes"], key=lambda r: (r["_demande"][0], r["_ref"]))]
    return dossiers


# ── attribution ─────────────────────────────────────────────────────────────────────────
def classer(envois, fiche, sessions, visiteurs, p, propres, journal):
    """Une catégorie par demande, avec sa preuve. Aucun relevé de citation n'entre ici."""
    demande, traces = envois[0], []
    quand, connus = demande["_demande"], p["assistants"]
    par_envoi = provenance(demande, connus, propres)
    session = sessions.get(str(demande.get("session_id") or ""))
    if session and not avant(session["_quand"], quand):
        journal.note("session postérieure à la demande, ignorée", demande["_ref"])
        session = None
    par_session = (session["_etat"], session["_ia"]) if session else ("inconnue", None)
    dites = [(declaration(r.get("declared_source"), connus), r) for r in [*envois, *(fiche["lignes"] if fiche else [])]]
    dite = next(((d[0], r) for d, r in dites if d[0]), None)
    for d, r in dites:
        if d[1]:
            journal.note("déclaration en texte libre à relire", r["_ref"])
    socle = dict(declaration=dite[0] if dite else None, declaration_ref=dite[1]["_ref"] if dite else None)

    def rendre(categorie, nom, raison):
        return dict(socle, categorie=categorie, assistant=nom, raison=raison, traces=traces)
    franches = {x for x in (par_envoi, par_session) if x[0] != "inconnue"}
    contradictoire = len(franches) > 1 or any(x[0] == "contradictoire" for x in franches)
    if contradictoire:
        journal.note("traces contradictoires sur la demande", demande["_ref"])
        return rendre("non_attribuable", None, "traces contradictoires")
    if any(x[0] == "ia" for x in franches):
        if par_envoi[0] == "ia":
            traces.append(dict(type="provenance enregistrée par le formulaire", ref=demande["_ref"], date=str(quand[0])))
        if par_session[0] == "ia":
            traces.append(dict(type="session de la demande", ref=session["_ref"], session=str(session["session_id"]), date=str(session["_quand"][0])))
        return rendre("directe", next(iter(franches))[1], "session de la demande")
    visiteur = demande.get("visitor_id") or (session or {}).get("visitor_id")
    anciennes = [s for s in visiteurs.get(str(visiteur), []) if visiteur and s["_ia"] and s is not session and avant(s["_quand"], quand, strict=True)]
    utiles = [s for s in anciennes if (quand[0] - s["_quand"][0]).days <= p["attribution_days"]]
    if utiles:
        utiles.sort(key=lambda s: (s["_quand"][0], s["_ref"]))
        traces += [dict(type="session antérieure du même visiteur", ref=s["_ref"], session=str(s["session_id"]), date=str(s["_quand"][0])) for s in utiles]
        return rendre("assistee", utiles[-1]["_ia"], "session antérieure du même visiteur")
    if dite:
        traces.append(dict(type="réponse du prospect", ref=dite[1]["_ref"], date=str(dite[1]["_demande"][0])))
        return rendre("declarative", dite[0], "réponse du prospect")
    raison = (f"visite IA de plus de {p['attribution_days']} jours" if anciennes else "autre provenance mesurée" if franches else
              "session absente de l'export" if demande.get("session_id") and not session else "aucune trace de provenance")
    return rendre("non_attribuable", None, raison)


def montants(projet, dossiers, journal):
    """Rattache chaque vente à un client et vérifie son montant. Un montant sans pièce n'entre pas au chiffre d'affaires."""
    comptes, affaires = defaultdict(list), defaultdict(list)
    for d in dossiers:
        d["client"], d["ca"], d["devise"], d["ca_etat"] = False, None, None, None
        if d["statut"] == "won":
            comptes[d["compte"]].append(d)
    for compte, ds in comptes.items():
        ds.sort(key=lambda d: (d["demande_le"], d["id"]))
        ds[0]["client"] = True  # Le client appartient à sa première demande.
        if len(ds) > 1:
            journal.note("plusieurs prospects signés pour un même compte, un client compté", compte)
        for d in ds:
            affaires[d["affaire"] or "compte:" + compte].append(d)
    for affaire, ds in affaires.items():
        porteur, valeurs = ds[0], {(d["_etat"].get("revenue"), d["_etat"].get("currency")) for d in ds}
        montant, devise = next(iter(valeurs))
        piece = next((d["_etat"].get("revenue_proof") for d in ds if d["_etat"].get("revenue_proof")), None)
        if is_local(piece):
            try:
                piece = piece if private_path(projet, piece).is_file() else None
            except ValueError:
                piece = None
            if not piece:
                journal.note("pièce de vente introuvable", affaire)
        if len(valeurs) > 1:
            porteur["ca_etat"] = "montants à rapprocher"
            journal.note("montants différents pour une même vente, aucun retenu", affaire)
        elif not num(montant) or not re.fullmatch(r"[A-Z]{3}", str(devise or "")):
            porteur["ca_etat"] = "montant ou devise absents"
        elif not piece:
            porteur["ca_etat"] = "montant sans pièce"
        else:
            porteur.update(ca=montant, devise=devise, ca_etat="vérifié", ca_piece=piece)


# ── visibilité ──────────────────────────────────────────────────────────────────────────
def visibilite(projet, cfg, mois, zone, asof, journal):
    vide = dict(etat="absent", raison=None, protocoles=[], comparaisons=[], ruptures=[])
    preparer()
    try:
        from geo_observations import lecteurs
        from geo_observations.__main__ import charger_pages_tierces, charger_relectures
        from geo_observations.metriques import metrique, regrouper
        from geo_observations.modele import CONDITIONS, empreinte
        from geo_observations.signaux import nommee
    except ImportError:
        return dict(vide, raison="module geo_observations absent du coffre, relancer la mise à jour de SEOKB2"), [], []
    trouves, absents = releves(projet, cfg)
    for x in absents:
        journal.note("emplacement de relevé introuvable", x)
    observations, vues, erreurs = [], {}, []
    for f in trouves:
        try:
            lues = lecteurs.lire(f)
        except (ValueError, KeyError, TypeError, OSError) as exc:
            erreurs.append(str(f))
            journal.note("relevé illisible", f"{f.name} : {exc}")
            continue
        for o in lues:
            try:
                jour = moment(o["date"], zone)[0]
            except (TypeError, ValueError):
                journal.note("réponse sans date", o["id"])
                continue
            if jour > asof or not mois[0] <= jour.isoformat()[:7] <= mois[-1]:
                continue
            cle = empreinte([o["date"], o["prompt"], o["moteur"], o["modele"], o["passage"], o["statut"], o["texte"]], 32)
            if cle in vues:
                journal.note("réponse IA en double", o["id"])
                continue
            vues[cle] = o
            observations.append(dict(o, _mois=jour.isoformat()[:7]))
    if not observations:
        return dict(vide, raison="relevés illisibles" if erreurs else "aucun relevé sur la période"), [], trouves
    relectures, tierces = (charge(p) if p.is_file() else {} for charge, p in zip((charger_relectures, charger_pages_tierces), annexes(projet, cfg)))
    marque = {k: cfg["ia"]["marque"][k] for k in ("noms", "domaines")}
    rivales = [dict(nom=c["nom"], noms=c["noms"], domaines=c.get("domaines", [])) for c in cfg["ia"].get("concurrents", [])]
    par_id = {o["id"]: o for o in observations}
    groupes, inconnues = {}, {}
    for s in regrouper(observations, marque, tierces, relectures):
        ident = empreinte(s["conditions"])
        groupes.setdefault(ident, dict(conditions=s["conditions"], cases=defaultdict(list)))
        inconnues[ident] = s["conditions_inconnues"]
        for o in s["observations"]:
            groupes[ident]["cases"][par_id[o["id"]]["_mois"]].append(o)

    def bloc(lignes):
        signaux = {k: metrique([o["signaux"][k]["etat"] for o in lignes], len(lignes), sum(o["statut"] not in EXPLOITABLES for o in lignes)) for k in SIGNAUX}
        lisibles = [par_id[o["id"]] for o in lignes if o["statut"] == "ok"]
        voix = dict(taux=None, raison="aucun concurrent déclaré" if not rivales else "aucune réponse complète")
        if rivales and lisibles:
            comptes = {c["nom"]: sum(nommee(o["texte"], c) for o in lisibles) for c in rivales}
            nous = sum(nommee(o["texte"], marque) for o in lisibles)
            somme = nous + sum(comptes.values())
            voix = dict(numerateur=nous, denominateur=somme, taux=round(100 * nous / somme, 1) if somme else None, reponses=len(lisibles),
                        concurrents=comptes, raison=None if somme else "aucune marque suivie nommée")
        return dict(reponses=len(lignes), exploitables=sum(o["statut"] in EXPLOITABLES for o in lignes),
                    questions=len({o["prompt"] for o in lignes}), signaux=signaux, part_de_voix=voix,
                    du=min(o["date"][:10] for o in lignes), au=max(o["date"][:10] for o in lignes))
    protocoles, faits, comparaisons = [], [], []
    for ident, g in groupes.items():
        fiche = dict(id=ident, moteur=g["conditions"]["moteur"], conditions=g["conditions"], conditions_inconnues=inconnues[ident], mois={})
        for m, lignes in sorted(g["cases"].items()):
            situations = defaultdict(list)
            for o in lignes:
                situations[o["situation_achat"] or SANS_SITUATION].append(o)
            fiche["mois"][m] = {TOUTES: bloc(lignes), **{k: bloc(v) for k, v in sorted(situations.items())}}
            for situation, b in fiche["mois"][m].items():
                refs = [o["id"] for o in (lignes if situation == TOUTES else situations[situation])]
                dims = dict(protocole=ident, moteur=fiche["moteur"], situation=situation)
                for k, x in b["signaux"].items():
                    faits.append(fait(m, "taux-" + k.replace("_", "-"), dims, x["taux"], "mesure" if x["taux"] is not None else "partiel" if x["numerateur"] or x["denominateur"] else "inconnu", b["du"], b["au"],
                                      "visibilite", refs, x["numerateur"], x["denominateur"]))
                v = b["part_de_voix"]
                faits.append(fait(m, "part-de-voix", dims, v["taux"], "mesure" if v["taux"] is not None else "inconnu", b["du"], b["au"], "part-de-voix", refs,
                                  v.get("numerateur"), v.get("denominateur")))
        suite = sorted(g["cases"])
        for a, b in zip(suite, suite[1:]):
            comparaisons += comparer_questions(ident, fiche["moteur"], a, b, g["cases"][a], g["cases"][b], inconnues[ident])
        protocoles.append(fiche)
    protocoles.sort(key=lambda x: (x["moteur"] or "", min(x["mois"]), x["id"]))
    ruptures = []
    for a in protocoles:
        for b in protocoles:
            if a["moteur"] == b["moteur"] and a["id"] != b["id"] and max(a["mois"]) < min(b["mois"]):
                ruptures.append(dict(moteur=a["moteur"], de=max(a["mois"]), a=min(b["mois"]), protocoles=[a["id"], b["id"]],
                                     conditions=[c for c in CONDITIONS if a["conditions"][c] != b["conditions"][c]]))
    return dict(etat="partiel" if erreurs else "mesure", raison=pluriel(len(erreurs), "relevé") + " non lu" if erreurs else None,
                protocoles=protocoles, comparaisons=comparaisons, ruptures=ruptures), faits, trouves


def comparer_questions(ident, moteur, a, b, avant_, apres, inconnues):
    """Écart à questions égales : chaque question commune pèse autant, quel que soit son nombre de réponses."""
    sorties = []
    for k in SIGNAUX:
        taux = []
        for lignes in (avant_, apres):
            par = defaultdict(list)
            for o in lignes:
                if o["statut"] in EXPLOITABLES and o["signaux"][k]["etat"] != "sans_objet":
                    par[o["prompt"]].append({"oui": 1, "non": 0}.get(o["signaux"][k]["etat"]))
            taux.append(par)
        communes = sorted(set(taux[0]) & set(taux[1]))
        flou = sum(par[q].count(None) for par in taux for q in communes)
        raisons = (["conditions inconnues : " + ", ".join(inconnues)] if inconnues else []) + ([] if communes else ["aucune question commune mesurée"])
        # Une réponse indéterminée ne l'est pas au hasard : ce sont souvent celles qui nomment la marque.
        raisons += [pluriel(flou, "réponse") + " à déterminer"] if flou else []
        ligne = dict(mesure="taux-" + k.replace("_", "-"), protocole=ident, moteur=moteur, de=a, a=b, comparable=not raisons, raisons=raisons,
                     questions_communes=len(communes), avant=None, apres=None, ecart=None)
        if not raisons:
            x, y = (100 * mean(mean(par[q]) for q in communes) for par in taux)
            ligne.update(avant=round(x, 1), apres=round(y, 1), ecart=round(y - x, 1),
                         exploratoire=min(sum(len(par[q]) for q in communes) for par in taux) < 30)
        sorties.append(ligne)
    return sorties


# ── historique ──────────────────────────────────────────────────────────────────────────
def fait(mois, mesure, dimensions, valeur, etat, du, au, regle, preuves, numerateur=None, denominateur=None):
    return dict(id=digest([mois, mesure, dimensions])[:16], mois=mois, mesure=mesure, dimensions=dimensions, valeur=valeur, numerateur=numerateur,
                denominateur=denominateur, etat=etat, du=du, au=au, regle=regle, preuves=preuves)


def comparer_mois(mois, valeurs, conditions, nom):
    """Compare un mois au précédent seulement si la mesure n'a pas changé entre les deux."""
    sorties = []
    for a, b in zip(mois, mois[1:]):
        raisons = []
        for m in (a, b):
            raisons += [f"{m} : {r}" for r in valeurs[m][1]]
        for cle, x in conditions[a].items():
            y = conditions[b][cle]
            if x is None or y is None:
                raisons.append(f"{cle} non renseigné")
            elif x != y:
                raisons.append(f"{cle} différent")
        va, vb = valeurs[a][0], valeurs[b][0]
        if not raisons and (va is None or vb is None):
            raisons.append("valeur absente")
        sorties.append(dict(mesure=nom, de=a, a=b, comparable=not raisons, raisons=raisons, avant=va, apres=vb, ecart=None if raisons else vb - va))
    return sorties


def construire(projet, cfg, dernier, now, actions=()):
    """L'historique complet jusqu'au mois demandé. Rejouer les mêmes fichiers rend le même résultat."""
    p, zone, asof, journal = parametres(cfg), ZoneInfo(cfg["timezone"]), now.date(), Journal()
    propres = {h.removeprefix("www.") for h in (cfg["domain"], *cfg.get("domains", []))}
    mois = mois_connus(projet, cfg, dernier)
    sources, couv, pieces = {k: {} for k in ("sessions", "formulaires", "crm")}, {}, []
    for m in mois:
        lu = read_inputs(projet, cfg, m, now)
        couv[m] = {}
        for nom in sources:
            sources[nom][m] = lu["sources"].get(nom)
            couv[m][nom] = couverture(sources[nom][m], lu["import_errors"].get(nom), m, asof)
        pieces += [dict(mois=m, fichier=str(f.relative_to(projet)), sha256=hashlib.sha256(f.read_bytes()).hexdigest()) for f in fichiers(projet, cfg, m)]
    vue, faits, lus = visibilite(projet, cfg, mois, zone, asof, journal)
    pieces += [dict(mois=None, fichier=str(f), sha256=hashlib.sha256(f.read_bytes()).hexdigest()) for f in [*lus, *(x for x in annexes(projet, cfg) if x.is_file())]]
    ses, individuelles, visiteurs = lire_sessions(sources["sessions"], couv, p, propres, zone, asof, journal)
    fiches, principal = lire_crm(sources["crm"], couv, zone, asof, journal)
    dossiers = []
    for ident, envois in demandes(sources["formulaires"], couv, fiches, principal, p, zone, asof, journal).items():
        fiche, premier = fiches.get(ident), envois[0]
        etat = fiche["etat"] if fiche else {}
        session = individuelles.get(str(premier.get("session_id") or ""))
        dossiers.append(dict(classer(envois, fiche, individuelles, visiteurs, p, propres, journal), id=ident, demande_le=str(premier["_demande"][0]),
                             mois=premier["_demande"][0].isoformat()[:7], envois=[r["submission_id"] for r in envois if r.get("submission_id")],
                             page=url_key(premier.get("entry_url")) or (session or {}).get("_url"), statut=fiche["statut"] if fiche else None,
                             statut_le=str(etat["_statut_le"][0]) if etat.get("_statut_le") else None, compte=str(etat.get("account_id") or ident),
                             affaire=etat.get("deal_id"), preuves=[r["_ref"] for r in [*envois, *(fiche["lignes"] if fiche else [])]], _etat=etat))
    hors = [d for d in dossiers if d["mois"] not in mois]
    for d in hors:
        journal.note("demande antérieure au premier mois suivi", d["id"])
    dossiers = sorted((d for d in dossiers if d["mois"] in mois), key=lambda d: (d["demande_le"], d["id"]))
    montants(projet, dossiers, journal)

    acquisition, cohortes, echeances = [], [], set()
    for m in mois:
        s, bornes = ses[m], couv[m]["sessions"]
        du, au = bornes.get("from") or m + "-01", bornes.get("through") or str(last_day(m))
        ia = [r for r in s["lignes"] if r["_ia"] and r["_etat"] == "ia"]
        compte = lambda rs: sum(1 if r.get("session_id") else r["sessions"] for r in rs)
        connu = s["etat"] in ("mesure", "partiel")
        pages, assistants = defaultdict(list), defaultdict(list)
        for r in ia:
            pages[(r["_url"] or "page inconnue", r["_ia"])].append(r)
            assistants[r["_ia"]].append(r)
        acquisition.append(dict(mois=m, etat=s["etat"], grain=s["grain"], total=compte(s["lignes"]) if connu else None, ia=compte(ia) if connu else None,
                                sans_provenance=compte([r for r in s["lignes"] if r["_etat"] == "inconnue"]) if connu else None,
                                contradictoires=compte([r for r in s["lignes"] if r["_etat"] == "contradictoire"]) if connu else None,
                                assistants={k: compte(v) for k, v in sorted(assistants.items())},
                                pages=[dict(url=u, assistant=n, sessions=compte(v)) for (u, n), v in sorted(pages.items(), key=lambda x: (-compte(x[1]), x[0]))]))
        faits.append(fait(m, "sessions-ia", {}, compte(ia) if connu else None, s["etat"], du, au, "sessions", [r["_ref"] for r in ia]))
        for (u, n), v in pages.items():
            faits.append(fait(m, "sessions-ia-par-page", dict(page=u, assistant=n), compte(v), s["etat"], du, au, "sessions", [r["_ref"] for r in v]))

        crm, form = couv[m]["crm"], couv[m]["formulaires"]
        rs = [d for d in dossiers if d["mois"] == m]
        recu = crm["etat"] != "absent" or form["etat"] != "absent"
        frais = str(crm.get("updated_at") or "")[:10]
        manque = [n for n, x in (("formulaires", form), ("CRM", crm)) if x["etat"] != "complet"]
        if crm["etat"] == "complet" and not (sources["crm"][m] or {}).get("exhaustive"):
            manque.append("exhaustivité du CRM")
        sans_fiche = sum(d["statut"] is None for d in rs)

        def maturite(delai):
            if delai is None:
                return ["délai de signature non défini"]
            fin = last_day(m) + timedelta(days=delai)
            echeances.add(str(fin))
            raisons = [f"{n} à compléter" for n in manque]
            if asof < fin or frais < str(fin):
                raisons.append(f"cohorte ouverte jusqu'au {fin}")
            if sans_fiche:
                raisons.append(pluriel(sans_fiche, "demande") + " sans fiche CRM")
            return raisons
        attente = sum(d["statut"] == "pending" for d in rs)
        ouvert = dict(demandes=[f"{n} à compléter" for n in manque], qualifies=maturite(p["qualification_days"]) + ([pluriel(attente, "dossier") + " en attente"] if attente else []),
                      clients=maturite(p["signature_days"]))
        lignes = {}
        for cat in CATEGORIES:
            ds = [d for d in rs if d["categorie"] == cat]
            suivi_crm = crm["etat"] != "absent"
            ca = defaultdict(float)
            for d in ds:
                if d["ca"] is not None:
                    ca[d["devise"]] += d["ca"]
            relie = cat in ("directe", "assistee")
            lignes[cat] = dict(demandes=len(ds) if recu else None, qualifies=sum(d["statut"] in QUALIFIED for d in ds) if suivi_crm else None,
                               attente=sum(d["statut"] == "pending" for d in ds) if suivi_crm else None, clients=sum(d["client"] for d in ds) if suivi_crm else None,
                               ca={k: round(v, 2) for k, v in sorted(ca.items())} if relie and suivi_crm else None,
                               ventes_a_verifier=sum(d["ca_etat"] not in (None, "vérifié") for d in ds) if suivi_crm else None,
                               assistants=dict(Counter(d["assistant"] for d in ds if d["assistant"])), raisons=dict(Counter(d["raison"] for d in ds)))
            for nom, regle in (("demandes", cat), ("qualifies", "qualification"), ("clients", "clients")):
                v = lignes[cat][nom]
                faits.append(fait(m, nom, dict(attribution=cat), v, "absent" if v is None else "au-moins" if ouvert[nom] else "mesure", m + "-01", str(last_day(m)), regle,
                                  list(dict.fromkeys([t["ref"] for d in ds for t in d["traces"]] + [x for d in ds for x in d["preuves"]]))))
            for devise, v in (lignes[cat]["ca"] or {}).items():
                faits.append(fait(m, "chiffre-affaires", dict(attribution=cat, devise=devise), v, "au-moins" if ouvert["clients"] or lignes[cat]["ventes_a_verifier"] else "mesure",
                                  m + "-01", str(last_day(m)), "chiffre-affaires", [d["ca_piece"] for d in ds if d["ca"] is not None and d["devise"] == devise]))
        entrees = Counter((d["page"] or "page inconnue", d["categorie"]) for d in rs if d["categorie"] != "non_attribuable")
        cohortes.append(dict(mois=m, connu=recu, lignes=lignes, ouvert=ouvert, sans_fiche=sans_fiche,
                             pages=[dict(url=u, attribution=c, demandes=n) for (u, c), n in sorted(entrees.items(), key=lambda x: (-x[1], x[0]))]))

    meta = lambda nom, cles: {m: {c: couv[m][nom].get(k) for c, k in cles.items()} for m in mois}
    changement = lambda m: [k for k, t in (("tracking_change", "mesure modifiée pendant le mois"), ("consent_change", "consentement modifié pendant le mois")) if (sources["sessions"][m] or {}).get(k)]
    comparaisons = comparer_mois(mois, {a["mois"]: (a["ia"], ([] if a["etat"] == "mesure" else [f"sessions {a['etat']}"]) + changement(a["mois"])) for a in acquisition},
                                 {m: dict(x, grain=ses[m]["grain"]) for m, x in meta("sessions", {"périmètre": "scope", "version de mesure": "tracking_version"}).items()}, "sessions-ia")
    for cat in ("directe", "assistee", "declarative"):
        for nom, source, cles in (("demandes", "formulaires", {"périmètre": "scope", "version de mesure": "tracking_version"}),
                                  ("qualifies", "crm", {"périmètre": "scope", "règle de qualification": "qualification_rule"}),
                                  ("clients", "crm", {"périmètre": "scope", "règle de qualification": "qualification_rule"})):
            comparaisons += [dict(x, attribution=cat) for x in comparer_mois(mois, {c["mois"]: (c["lignes"][cat][nom], c["ouvert"][nom]) for c in cohortes}, meta(source, cles), nom)]
    doubles = [k for k, n in Counter(f["id"] for f in faits).items() if n > 1]
    if doubles:
        raise ValueError("Deux mesures portent la même identité dans l'historique")
    if p["formulaires_commerciaux"] is None and any(couv[m]["formulaires"]["etat"] != "absent" for m in mois):
        journal.note("formulaires commerciaux non désignés, tous sont comptés", "config.json")
    return dict(schema=SCHEMA, domaine=cfg["domain"], du=mois[0], au=dernier, parametres=dict(p, assistants=sorted(n for n, _ in p["assistants"])), regles=regles(p),
                categories=CATEGORIES, signaux=SIGNAUX, couverture=couv, visibilite=vue, acquisition=acquisition, cohortes=cohortes, comparaisons=comparaisons,
                controles=journal.sortie(), echeances=sorted(echeances), actions=livraisons(actions, mois),
                dossiers=[{k: v for k, v in d.items() if k[0] != "_"} for d in dossiers],
                faits=sorted(faits, key=lambda f: (f["mois"], f["mesure"], f["id"])), pieces=pieces)


def livraisons(tickets, mois):
    """Actions en ligne pendant la période, données comme repère. Leur date ne prouve aucun effet."""
    return sorted((dict(id=t["id"], titre=t.get("title") or t["action"], date=t["deployed_on"]) for t in tickets
                   if t.get("deployed_on") and mois[0] <= t["deployed_on"][:7] <= mois[-1]), key=lambda x: (x["date"], x["id"]))


DETAIL = ("dossiers", "faits", "pieces")


def resume(doc):
    """Ce que gardent le registre et le dashboard : aucun identifiant de prospect, de session ou d'envoi."""
    court = {k: v for k, v in doc.items() if k not in DETAIL}
    court["controles"] = [{k: c[k] for k in ("controle", "nombre")} for c in doc["controles"]]
    return court


def ecrire_csv(doc, chemin):
    dims = ["moteur", "protocole", "situation", "assistant", "page", "attribution", "devise"]
    with chemin.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "mois", "mesure", *dims, "valeur", "numerateur", "denominateur", "etat", "du", "au", "regle", "preuves"])
        for x in doc["faits"]:
            ligne = [x["id"], x["mois"], x["mesure"], *(x["dimensions"].get(k) for k in dims), x["valeur"], x["numerateur"], x["denominateur"], x["etat"], x["du"], x["au"], x["regle"], " ".join(x["preuves"])]
            w.writerow(["'" + v if isinstance(v, str) and v[:1] in "=+-@\t\r" else v for v in ligne])


# ── rapport ─────────────────────────────────────────────────────────────────────────────
def nombre(v, reserve=False):
    if v is None:
        return "non mesuré"
    texte = f"{v:,.2f}".rstrip("0").rstrip(".") if isinstance(v, float) else f"{v:,}"
    if reserve and not v:
        return "0 à ce stade"
    return ("au moins " if reserve else "") + texte.replace(",", " ").replace(".", ",")


def somme(x, reserve):
    if x["ca"] is None:
        return "non mesuré"
    textes = [nombre(v, reserve) + " " + k for k, v in x["ca"].items()]
    if x["ventes_a_verifier"]:
        textes.append(pluriel(x["ventes_a_verifier"], "vente") + " au montant à vérifier")
    return ", ".join(textes) or "aucune vente"


def taux(x):
    """Le taux, ou ses deux limites tant que des réponses restent à déterminer."""
    if x.get("taux") is not None:
        return f"{nombre(float(x['taux']))} % ({x['numerateur']} sur {x['denominateur']})"
    reste, bornes = x.get("couverture", {}).get("inconnues"), x.get("bornes")
    if not reste or bornes == [0, 100]:
        return "non mesuré"
    return f"entre {nombre(float(bornes[0]))} et {nombre(float(bornes[1]))} %, {pluriel(reste, 'réponse')} à déterminer"


MESURES_LISIBLES = {"sessions-ia": "Sessions IA", "demandes": "Demandes", "qualifies": "Demandes qualifiées", "clients": "Clients signés",
                    **{"taux-" + k.replace("_", "-"): v for k, v in SIGNAUX.items()}}
ETATS = {"mesure": "complet", "partiel": "partiel", "absent": "absent", "incomparable": "grains mélangés"}


def rapport(r):
    from decisions import cell, table
    L = ["# Des réponses IA aux clients", "", f"Historique de {r['du']} à {r['au']}. {r['regles']['limite']}", "", "## Demandes et clients par origine", ""]
    lignes = []
    for c in r["cohortes"]:
        for cat, x in c["lignes"].items():
            o = c["ouvert"]
            ca = somme(x, bool(o["clients"] or x["ventes_a_verifier"])) if cat in ("directe", "assistee") else "non relié à l'IA"
            lignes.append((c["mois"], CATEGORIES[cat], nombre(x["demandes"], bool(o["demandes"])), nombre(x["qualifies"], bool(o["qualifies"])),
                           nombre(x["clients"], bool(o["clients"])), ca, "; ".join(f"{k} ({n})" for k, n in x["raisons"].items()) or "Aucune demande"))
    L += table(["Mois de la demande", "Attribution", "Demandes", "Qualifiées", "Clients signés", "Chiffre d'affaires vérifié", "Motifs"], lignes)
    reserves = [f"- {c['mois']}, {MESURES_LISIBLES[nom].lower()} : {', '.join(v)}." for c in r["cohortes"] for nom, v in c["ouvert"].items() if v]
    L += ["### Ce qui reste ouvert", "", *(reserves or ["Toutes les cohortes sont closes."]), "", "## Sessions venues des IA", ""]
    L += table(["Mois", "Sessions IA", "Toutes sessions", "Sans provenance", "Assistants", "État"], [
        (a["mois"], nombre(a["ia"], a["etat"] == "partiel"), nombre(a["total"], a["etat"] == "partiel"), nombre(a["sans_provenance"]), ", ".join(f"{k} {n}" for k, n in a["assistants"].items()) or "Aucun", ETATS[a["etat"]]) for a in r["acquisition"]])
    entrees = [(a["mois"], x["url"], x["assistant"], x["sessions"]) for a in r["acquisition"] for x in a["pages"][:20]]
    if entrees:
        L += ["### Pages d'entrée", "", *table(["Mois", "Page", "Assistant", "Sessions"], entrees)]
    L += ["## Présence dans les réponses", ""]
    v = r["visibilite"]
    if not v["protocoles"]:
        L += [f"Non mesurée : {v['raison']}.", ""]
    else:
        L += table(["Moteur", "Protocole", "Mois", "Situation d'achat", "Réponses", *SIGNAUX.values(), "Part de voix"], [
            (x["moteur"], x["id"], m, nom, b["exploitables"], *(taux(b["signaux"][k]) for k in SIGNAUX), taux(b["part_de_voix"])) for x in v["protocoles"] for m, bs in x["mois"].items() for nom, b in bs.items()])
        L += ["Deux protocoles différents ne se comparent pas.", ""]
        L += [f"- {x['moteur']} : rupture entre {x['de']} et {x['a']}, conditions différentes ({', '.join(x['conditions'])})." for x in v["ruptures"]] + [""]
    L += ["## Évolutions", ""]
    toutes = [*v["comparaisons"], *r["comparaisons"]]
    L += table(["Mesure", "Périmètre", "De", "À", "Avant", "Après", "Écart", "Lecture"], [
        (MESURES_LISIBLES[x["mesure"]], x.get("moteur") or CATEGORIES.get(x.get("attribution"), "Site"), x["de"], x["a"], nombre(x["avant"]), nombre(x["apres"]), nombre(x["ecart"]) if x["comparable"] else "non calculé",
         "échantillon réduit" if x.get("exploratoire") else "comparable" if x["comparable"] else "non comparable : " + ", ".join(dict.fromkeys(x["raisons"]))) for x in toutes])
    if r["actions"]:
        L += ["## Actions mises en ligne sur la période", "", "Ces dates servent de repère. Elles ne prouvent aucun effet.", "", *table(["Date", "Action"], [(x["date"], x["titre"]) for x in r["actions"]])]
    L += ["## Contrôles", "", *table(["Contrôle", "Lignes"], [(c["controle"], c["nombre"]) for c in r["controles"]])] if r["controles"] else ["## Contrôles", "", "Aucun écart relevé.", ""]
    L += ["## Couverture des sources", "", *table(["Mois", "Source", "État", "Raison"], [(m, k, x["etat"], x.get("raison") or "Mois entier couvert") for m, s in r["couverture"].items() for k, x in s.items()])]
    L += ["## Règles", "", *(f"- **{k}** : {cell(t)}" for k, t in r["regles"].items()), "", "L'historique complet, avec les preuves, est dans `ia/historique.json` et `ia/historique.csv`."]
    return L


def transmettre(edition, sortie):
    """Dépose le résumé pour le dashboard. Le client ne le voit qu'après le partage par le consultant."""
    from storage import save
    registre = load(edition)
    if not registre.get("ia"):
        raise ValueError("Cette édition ne contient pas de croisement IA. Configurer `ia`, puis relancer le mois.")
    if registre.get("synthetic"):
        raise ValueError("Des données fictives ne partent pas dans le dashboard d'un site.")
    site = registre["domain"].removeprefix("www.")
    cible = Path(sortie).expanduser() / (site + ".json")
    deja = load(cible, {})
    if deja and (deja["au"], deja["arrete_le"]) > (registre["month"], registre["asof"]):
        raise ValueError("Le dashboard affiche déjà un historique plus récent.")
    cible.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    save(cible, dict(registre["ia"], site=site, arrete_le=registre["asof"], statut=registre["status"], edition=edition.parent.name))
    return cible
