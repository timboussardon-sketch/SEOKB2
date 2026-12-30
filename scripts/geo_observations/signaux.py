"""Les sept signaux d'une réponse, séparés. Déterministe : texte, liens et relectures humaines.

Chaque signal rend {"etat": oui | non | inconnu | sans_objet, ...preuve}. Un « non » demande une réponse
complète et une source d'information accessible ; sinon l'état reste « inconnu ».
"""
from __future__ import annotations

import re
import unicodedata
from typing import Dict, List, Optional
from urllib.parse import parse_qsl, unquote, urlencode, urlsplit

from .modele import INCONNU, NON, OUI, SANS_OBJET

SUIVI = {"utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content", "utm_id", "gclid", "fbclid",
         "msclkid", "srsltid", "mc_cid", "mc_eid", "igshid"}
# Lien de redirection Google : il ne dit pas quelle page est citée.
REDIRECTION = "vertexaisearch.cloud.google.com"
_LIEN_MD = re.compile(r"\[([^\]\n]{0,300})\]\((https?://[^)\s]+)\)")
_URL = re.compile(r"https?://[^\s<>\"')\]]+", re.I)
_DOMAINE_SEUL = re.compile(r"^(?:https?://)?(?:www\.)?[a-z0-9-]+(?:\.[a-z0-9-]+)+(?:/\S*)?$", re.I)


# ── adresses ────────────────────────────────────────────────────────────────────────────
def hote(url: Optional[str]) -> str:
    try:
        h = (urlsplit(url or "").hostname or "").lower().rstrip(".")
    except ValueError:
        return ""
    return h[4:] if h.startswith("www.") else h


def normaliser(url: str) -> str:
    """Clé de regroupement : https, sans www, sans fragment, sans paramètre de suivi, sans barre finale."""
    try:
        u = urlsplit(url)
    except ValueError:
        return url
    q = urlencode([(k, v) for k, v in parse_qsl(u.query, keep_blank_values=True) if k.lower() not in SUIVI])
    return "https://%s%s%s" % (hote(url), u.path.rstrip("/"), "?" + q if q else "")


def appartient(h: str, domaines) -> bool:
    return any(h == d or h.endswith("." + d) for d in domaines)


# ── texte ───────────────────────────────────────────────────────────────────────────────
def uniforme(s: str) -> str:
    s = unicodedata.normalize("NFC", s or "")
    s = re.sub("[\u2018\u2019\u02bc\u2032]", "'", s)
    return re.sub("[\u200b\u200c\u200d\ufeff]", "", re.sub("[\u00a0\u202f\u2009]", " ", s))


def motif(noms: List[str]) -> Optional[re.Pattern]:
    corps = [r"\s+".join(re.escape(p) for p in uniforme(n).split()) for n in sorted(noms, key=len, reverse=True) if n.strip()]
    # Bornes de mot sans le souligné : « _Marque_ » en italique reste une mention.
    return re.compile(r"(?<![^\W_])(?:%s)(?![^\W_])" % "|".join(corps), re.I) if corps else None


def sans_adresses(texte: str, domaines=(), noms=()) -> str:
    """Texte débarrassé des adresses. Le libellé en prose d'un lien est gardé, un libellé qui est lui-même
    une adresse est retiré. Un domaine de la marque écrit seul est retiré aussi, sauf s'il est son nom."""
    t = uniforme(texte)
    t = _LIEN_MD.sub(lambda m: " " if _DOMAINE_SEUL.match(m[1].strip()) else " %s " % m[1], t)
    t = _URL.sub(" ", t)
    t = re.sub(r"(?<![\w@.-])(?:[a-z0-9-]+\.)+[a-z]{2,}/[^\s<>)\]]*", " ", t, flags=re.I)
    declares = {uniforme(n).strip().lower() for n in noms}
    for d in domaines:
        if d.lower() not in declares:
            t = re.sub(r"(?<![\w@.-])(?:www\.)?%s(?![\w-]|\.\w)" % re.escape(d), " ", t, flags=re.I)
    return t


def nommee(texte: str, marque: dict) -> bool:
    m = motif(marque["noms"])
    return bool(m and m.search(sans_adresses(texte, marque["domaines"], marque["noms"])))


# ── recommandation ──────────────────────────────────────────────────────────────────────
_NEGATIF = re.compile(r"\b(?:ne|n')\s*(?:te |vous |le |la |les |l')*(?:recommand|conseill)\w*|\bdéconseill\w*|"
                      r"\b(?:do not|don't|would not|wouldn't) recommend\b", re.I)
_POSITIF = re.compile(
    r"\b(?:je|nous)\s+(?:(?:te|vous|le|la|les)\s+)?(?:recommand(?:e|ons|erais|erions)|conseill(?:e|ons|erais|erions))\b"
    r"|\bma\s+(?:première\s+)?recommandation\b|\bmon\s+(?:premier\s+)?choix\b"
    r"|\b(?:i|we)(?:'d| would)?\s+recommend\b|\bmy\s+(?:top\s+)?(?:pick|recommendation)\b", re.I)
# « Je recommande de comparer X et Y » ne recommande ni X ni Y.
_ACTION = re.compile(r"^\s*(?:surtout |plutôt |vivement |donc )?(?:de |d')(?!(?:contacter|choisir|prendre|utiliser|opter|passer par|retenir)\b)", re.I)
_CONTRE = re.compile(r"\b(?:plutôt que|au lieu de|à la place de|avant|mais|sauf|hormis|rather than|instead of|over|but)\b", re.I)


def formule_explicite(texte: str, marque: dict):
    """(etat, extrait) d'après les formules à la première personne qui portent sur la marque.
    None si aucune formule ne tranche : la réponse reste à relire."""
    m = motif(marque["noms"])
    if not m:
        return None, None
    pour = contre = None
    prose = re.sub(r"[*_#>`]", "", sans_adresses(texte, marque["domaines"], marque["noms"]))
    for phrase in re.split(r"(?<=[.!?])\s+|\n+", prose):
        if not m.search(phrase) or phrase.rstrip().endswith("?"):
            continue
        neg = _NEGATIF.search(phrase)
        if neg:
            if m.search(_CONTRE.split(phrase[neg.end():])[0]):
                contre = contre or phrase.strip()
            continue
        pos = _POSITIF.search(phrase)
        if pos:
            suite = phrase[pos.end():]
            if not _ACTION.match(suite) and m.search(_CONTRE.split(suite)[0]):
                pour = pour or phrase.strip()
    if pour and contre:
        return None, pour
    if pour:
        return OUI, pour[:300]
    return (NON, contre[:300]) if contre else (None, None)


# ── listes ordonnées ────────────────────────────────────────────────────────────────────
_ITEM = re.compile(r"^(\s*)(?:#{1,6}\s+)?(?:\*\*|__)?(\d{1,2})[.)](?:\*\*|__)?\s+(.+)$")


def listes_ordonnees(texte: str) -> List[List[str]]:
    """Listes numérotées à partir de 1, deux éléments au moins. Une liste écrite « 1. 1. 1. » sans texte
    entre ses lignes est une seule liste (rendu Markdown)."""
    listes, courante, numero, retrait, coupe = [], [], 0, 0, False
    for ligne in uniforme(texte).split("\n"):
        i = _ITEM.match(ligne)
        if not i:
            # Une ligne en retrait appartient à l'élément ; un paragraphe au bord du texte coupe la liste.
            coupe = coupe or bool(ligne.strip()) and not ligne[0].isspace()
            continue
        r, n = len(i[1]), int(i[2])
        if courante and r > retrait + 1:
            continue  # sous-liste d'un élément
        if courante and (n == numero + 1 or (n == 1 and numero == 1 and not coupe)):
            courante.append(i[3])
        else:
            if len(courante) > 1:
                listes.append(courante)
            courante = [i[3]] if n == 1 else []
        numero, retrait, coupe = n, r, False
    if len(courante) > 1:
        listes.append(courante)
    return listes


# ── les sept signaux ────────────────────────────────────────────────────────────────────
def _page_nomme(lien: dict, marque: dict) -> Optional[str]:
    """Preuve lisible sans ouvrir la page : le nom dans le titre, ou dans le chemin de l'adresse."""
    m = motif(marque["noms"])
    if m and lien.get("titre") and m.search(uniforme(lien["titre"])):
        return "titre"
    chemin = unquote(urlsplit(lien.get("url") or "").path).lower()
    for nom in marque["noms"]:
        n = re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", nom.lower()).encode("ascii", "ignore").decode()).strip("-")
        if len(n) >= 4 and re.search(r"(?<![a-z0-9])%s(?![a-z0-9])" % re.escape(n), chemin):
            return "adresse"
    return None


def analyser(obs: dict, marque: dict, pages_tierces: Optional[Dict[str, dict]] = None, relecture: Optional[dict] = None) -> Dict[str, dict]:
    """obs : observation lue (lecteurs.py). marque : {"noms": [...], "domaines": [...]}.
    pages_tierces : {adresse normalisée: {"documente": bool, "verifie_le": date}} relevées à la main.
    relecture : {"etat": oui|non|inconnu, "extrait": …} rendue par une personne."""
    pages_tierces = pages_tierces or {}
    if obs["statut"] not in ("ok", "tronquee") or not (obs.get("texte") or "").strip():
        return {s: {"etat": INCONNU, "raison": "réponse non exploitable (%s)" % obs["statut"]} for s in
                ("mention", "recommandation", "citation_integree", "panneau_sources", "url_texte", "liste_ordonnee", "citation_tierce")}
    texte, noms, domaines = obs["texte"], marque["noms"], [d.lower() for d in marque["domaines"]]
    marque = {"noms": noms, "domaines": domaines}
    coupe = obs["statut"] == "tronquee"
    absent = {"etat": INCONNU, "raison": "réponse tronquée"} if coupe else {"etat": NON}
    r = {}

    # 1. mention
    est_nommee = nommee(texte, marque) if noms else None
    r["mention"] = {"etat": INCONNU, "raison": "aucun nom de marque déclaré"} if est_nommee is None else {"etat": OUI} if est_nommee else dict(absent)

    # 2. recommandation explicite
    etat, extrait = formule_explicite(texte, marque) if est_nommee else (None, None)
    if relecture and relecture.get("etat") in (OUI, NON, INCONNU):
        r["recommandation"] = {"etat": relecture["etat"], "preuve": "relecture", "extrait": relecture.get("extrait")}
    elif est_nommee is None:
        r["recommandation"] = {"etat": INCONNU, "raison": "aucun nom de marque déclaré"}
    elif etat:
        r["recommandation"] = {"etat": etat, "preuve": "formule", "extrait": extrait}
    elif est_nommee:
        r["recommandation"] = {"etat": INCONNU, "raison": "marque nommée sans formule explicite : à relire"}
    else:
        r["recommandation"] = dict(absent)

    # 3. citation intégrée
    citations, perdues = obs.get("citations"), obs.get("non_resolues") or 0
    if citations is None:
        r["citation_integree"] = {"etat": INCONNU, "raison": "citations natives non enregistrées"}
        citations = []
        connues = False
    else:
        perdues += sum(1 for c in citations if hote(c.get("url")) == REDIRECTION)
        citations = [c for c in citations if hote(c.get("url")) != REDIRECTION]
        connues = not perdues and not coupe
        du_site = [c for c in citations if appartient(hote(c.get("url")) or c.get("domaine") or "", domaines)]
        if not domaines:
            r["citation_integree"] = {"etat": INCONNU, "raison": "aucun domaine déclaré"}
        elif du_site:
            r["citation_integree"] = {"etat": OUI, "urls": sorted({c["url"] for c in du_site if c.get("url")})}
        elif perdues:
            r["citation_integree"] = {"etat": INCONNU, "raison": "%d citation(s) non résolue(s)" % perdues}
        else:
            r["citation_integree"] = dict(absent)

    # 4. panneau Sources : affiché par une interface, sans équivalent dans une réponse d'API
    panneau = obs.get("panneau")
    if panneau is None:
        r["panneau_sources"] = {"etat": INCONNU, "raison": "une API ne rend pas de panneau Sources" if obs.get("surface") == "api" else "panneau non relevé"}
    elif not domaines:
        r["panneau_sources"] = {"etat": INCONNU, "raison": "aucun domaine déclaré"}
    else:
        urls = sorted({p["url"] for p in panneau if appartient(hote(p["url"]), domaines)})
        r["panneau_sources"] = {"etat": OUI, "urls": urls} if urls else {"etat": NON}

    # 5. simple URL : une adresse de la marque écrite dans le texte, hors citation native
    natives = {normaliser(c["url"]) for c in citations if c.get("url")}
    hotes_natifs = {hote(c.get("url")) or c.get("domaine") for c in citations}
    brut = uniforme(texte)
    trouvees = [u.rstrip(".,;:!?*") for u in _URL.findall(brut)]
    libres = [u for u in trouvees if appartient(hote(u), domaines) and normaliser(u) not in natives]
    # Relevés d'avant le 30/12/2026 : une seule citation gardée par domaine. Une autre page du même
    # domaine peut être une citation native perdue.
    ambigues = [u for u in libres if not obs.get("citations_completes", True) and hote(u) in hotes_natifs]
    sures = [u for u in libres if u not in ambigues]
    reste = _URL.sub(" ", _LIEN_MD.sub(lambda m: " " if _DOMAINE_SEUL.match(m[1].strip()) else " %s " % m[1], brut))
    declares = {uniforme(n).strip().lower() for n in noms}
    for d in domaines:
        for m in re.finditer(r"(?<![\w@.-])(?:www\.)?(?:[a-z0-9-]+\.)*%s(?:/[^\s<>)\]]*)?(?![\w-])" % re.escape(d), reste, re.I):
            if m[0].lower() not in declares:
                sures.append(m[0].rstrip(".,;:!?*"))
    if not domaines:
        r["url_texte"] = {"etat": INCONNU, "raison": "aucun domaine déclaré"}
    elif obs.get("citations") is None and (sures or ambigues):
        r["url_texte"] = {"etat": INCONNU, "raison": "adresse présente, citations natives non enregistrées", "urls": sorted(set(sures + ambigues))}
    elif sures:
        r["url_texte"] = {"etat": OUI, "urls": sorted(set(sures))}
    elif ambigues:
        r["url_texte"] = {"etat": INCONNU, "raison": "peut être une citation native non conservée", "urls": sorted(set(ambigues))}
    else:
        r["url_texte"] = dict(absent)

    # 6. position dans une liste ordonnée
    listes = listes_ordonnees(texte)
    place = next(((n, len(l)) for l in listes for n, item in enumerate(l, 1) if noms and nommee(item, marque)), None)
    if not noms:
        r["liste_ordonnee"] = {"etat": INCONNU, "raison": "aucun nom de marque déclaré"}
    elif place:
        r["liste_ordonnee"] = {"etat": OUI, "position": place[0], "taille": None if coupe else place[1]}
    elif coupe:
        r["liste_ordonnee"] = dict(absent)
    else:
        r["liste_ordonnee"] = {"etat": NON} if listes else {"etat": SANS_OBJET, "raison": "aucune liste ordonnée"}

    # 7. citation tierce documentant la marque
    tiers = {}
    for niveau, liens in (("integree", citations), ("panneau", panneau or [])):
        for c in liens:
            h = hote(c.get("url")) or c.get("domaine") or ""
            if h and not appartient(h, domaines):
                tiers.setdefault(normaliser(c["url"]) if c.get("url") else h, dict(c, niveau=niveau))
    preuves, a_verifier = [], []
    for cle, c in tiers.items():
        fiche = pages_tierces.get(cle)
        lu = _page_nomme(c, marque) if noms and c.get("url") else None
        if fiche and fiche.get("documente") is True:
            preuves.append({"url": c["url"], "niveau": c["niveau"], "preuve": "page vérifiée", "verifie_le": fiche.get("verifie_le")})
        elif fiche and fiche.get("documente") is False:
            continue
        elif lu:
            preuves.append({"url": c["url"], "niveau": c["niveau"], "preuve": lu})
        else:
            a_verifier.append(c.get("url") or cle)
    complet = connues and obs.get("citations_completes", True) and (panneau is not None or obs.get("surface") == "api")
    if not noms or not domaines:
        r["citation_tierce"] = {"etat": INCONNU, "raison": "nom ou domaine de marque non déclaré"}
    elif preuves:
        r["citation_tierce"] = {"etat": OUI, "pages": preuves}
    elif a_verifier:
        r["citation_tierce"] = {"etat": INCONNU, "raison": "pages tierces à lire", "a_verifier": sorted(a_verifier)}
    elif complet or (connues and not tiers and panneau is None and obs.get("surface") == "api"):
        r["citation_tierce"] = {"etat": NON}
    else:
        r["citation_tierce"] = {"etat": INCONNU, "raison": "liste des sources incomplète"}
    return r
