"""Lecture des relevés existants, sans jamais les réécrire. Un lecteur par format, une forme commune en sortie.

Formats lus :
  geo-citations 1 et 2   <GEO_CITATIONS_DIR>/runs/<site>/<date>.json, si l'outil est installé
  requête                une ligne avec `parametres`, le corps de la requête envoyée
  reçu                   une ligne avec `response` et `native_citations`
  réponses               une ligne avec `reponse`, `statut`, `liens`
  sources                une ligne avec `text`, `citedSources`
  import                 geo-observation/1, saisie d'interface ou autre source (modele.valider_import)

Provenance de chaque dimension : « enregistre » (dans le relevé), « code_collecteur » (la requête versionnée
la fixe), « config_actuelle » (retrouvée par le texte exact du prompt), « dossier » (date du dossier).
Une dimension sans provenance est inconnue.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Dict, Iterable, List, Optional

from .modele import APPEL_ISOLE, CONDITIONS, DIMENSIONS, NON_PARAMETRE, SCHEMA, valider_import

ICI = Path(__file__).resolve()
KB = Path(os.environ["SEOKB_VAULT"]).expanduser().resolve() if os.environ.get("SEOKB_VAULT") else \
    next((p for p in ICI.parents if (p / ".seokb").is_dir()), ICI.parents[2])
GEO = Path(os.environ.get("GEO_CITATIONS_DIR", str(Path.home() / "Code" / "geo-citations")))

# Requête versionnée de geo-citations (lib/engines.mjs). Première version : 31/07/2026 04:18 UTC. Les
# relevés plus anciens n'ont pas de code vérifiable : leurs conditions restent inconnues.
CODE_DEPUIS = "2026-07-31T04:18:14"
GEMINI_8192_DEPUIS = "2026-10-26T03:43:16"  # commit c530792
TRONQUEES = {"MAX_TOKENS", "length", "incomplete", "max_tokens", "pause_turn"}


def _sans_vide(d: dict) -> dict:
    return {k: v for k, v in d.items() if v is not None}


def _requete_geo_citations(moteur: str, date: str) -> dict:
    if date < CODE_DEPUIS:
        return {}
    base = dict(APPEL_ISOLE, langue=NON_PARAMETRE)
    if moteur == "openai":
        return dict(base, pays="FR", recherche_web="laissee_au_modele", reglages={})
    if moteur == "perplexity":
        return dict(base, pays="FR", recherche_web="integree", reglages={})
    if moteur == "gemini":
        return dict(base, pays=NON_PARAMETRE, recherche_web="laissee_au_modele",
                    reglages={"sortie_max": 8192 if date >= GEMINI_8192_DEPUIS else 1600})
    if moteur == "claude":
        return dict(base, pays="FR", recherche_web="laissee_au_modele",
                    reglages={"outil": "web_search_20250305", "recherches_max": 5, "sortie_max": 1600})
    return {}


def conditions_ligne(ligne: dict, date_releve: str) -> dict:
    """Conditions de mesure d'une ligne geo-citations, hors modèle : enregistrées, sinon lues dans le code
    versionné. None = inconnue. Sert aussi à voids/, qui compare deux relevés cellule par cellule."""
    c = ligne.get("conditions") or _requete_geo_citations(ligne.get("engine"), _iso(date_releve) or "")
    return {k: c.get(k) for k in CONDITIONS if k not in ("moteur", "modele")}


def requete_openai(corps: dict) -> dict:
    """Conditions lues dans un corps de requête OpenAI Responses."""
    outil = next((t for t in corps.get("tools") or [] if str(t.get("type", "")).startswith("web_search")), None)
    isole = not any(corps.get(k) for k in ("instructions", "previous_response_id", "conversation")) and isinstance(corps.get("input", ""), str)
    return dict(APPEL_ISOLE if isole else {"surface": "api"}, langue=NON_PARAMETRE,
                pays=((outil or {}).get("user_location") or {}).get("country") or NON_PARAMETRE,
                recherche_web="desactivee" if not outil else "imposee" if isinstance(corps.get("tool_choice"), dict) else "laissee_au_modele",
                reglages=_sans_vide({"contexte_recherche": (outil or {}).get("search_context_size"),
                                     "raisonnement": (corps.get("reasoning") or {}).get("effort")}))


def _iso(date: Optional[str]) -> Optional[str]:
    return re.sub(r"T(\d{2})-(\d{2})-(\d{2})$", r"T\1:\2:\3", date) if date else None


def _relatif(chemin: Path) -> str:
    for racine in (GEO, KB):
        try:
            return "%s/%s" % (racine.name, chemin.resolve().relative_to(racine.resolve()))
        except ValueError:
            continue
    return str(chemin)


def _observation(chemin: Path, index: int, fmt: str, *, enregistre: dict, code: dict, **reste) -> dict:
    """Assemble une observation. L'enregistré prime sur le code ; le reste vaut None."""
    provenance, dims = {}, {}
    for d in DIMENSIONS:
        if enregistre.get(d) is not None:
            dims[d], provenance[d] = enregistre[d], "enregistre"
        elif d in code and code[d] is not None:
            dims[d], provenance[d] = code[d], "code_collecteur"
        else:
            dims[d] = None
    source = _relatif(chemin)
    obs = {"id": "%s#%d" % (source, index), "source": source, "releve": source, "format": fmt, **dims, "provenance": provenance,
           "modele_demande": None, "passage": None, "statut": "ok", "texte": None, "citations": None,
           "citations_completes": True, "panneau": None, "non_resolues": 0, "recherche_executee": None, "prevues": None}
    obs.update(reste)
    return obs


# ── geo-citations ───────────────────────────────────────────────────────────────────────
def _questions(site: Optional[str]) -> Dict[str, dict]:
    f = GEO / "sites" / ("%s.json" % site)
    if not site or not f.exists():
        return {}
    qs = json.loads(f.read_text(encoding="utf-8")).get("questions") or []
    return {q["q"]: q for q in qs if isinstance(q, dict) and q.get("q")}


def _descriptif(obs: dict, question: dict) -> None:
    for dim, valeur in (("intention", question.get("intent")), ("situation_achat", question.get("situation") or question.get("need"))):
        if obs[dim] is None and valeur:
            obs[dim], obs["provenance"][dim] = valeur, "config_actuelle"


def _geo1(chemin: Path, d: dict) -> List[dict]:
    qs, out = _questions(d.get("site")), []
    debut = _iso(d["date"])
    for i, r in enumerate(d.get("results") or []):
        cond = r.get("conditions") or {}
        date = cond.get("date") or debut
        code = {} if cond else _requete_geo_citations(r["engine"], debut)
        erreur, texte = r.get("error"), r.get("text")
        cites, completes = None, True
        if not erreur and isinstance(r.get("nativeCitations"), list):
            cites = [_sans_vide({"url": c["url"], "debut": c.get("start"), "fin": c.get("end"), "titre": c.get("title")}) for c in r["nativeCitations"] if c.get("url")]
        elif not erreur and isinstance(r.get("citedSources"), list):
            # `anchored: false` : source listée par l'API sans passage du texte, donc pas une citation intégrée.
            cites = [_sans_vide({"url": s.get("url"), "domaine": s.get("domain")}) for s in r["citedSources"] if s.get("anchored") is not False]
            completes = False
        out.append(_observation(
            chemin, i, "geo-citations/1",
            enregistre=dict(cond, date=date, prompt=r["question"], moteur=r["engine"], modele=r.get("model")), code=code,
            modele_demande=r.get("modelRequested"), passage=r.get("run"), texte=texte,
            statut="erreur" if erreur else "vide" if texte is None or not texte.strip() else "tronquee" if r.get("finishReason") in TRONQUEES else "ok",
            citations=cites, citations_completes=completes, non_resolues=r.get("unresolvedCitations") or 0,
            sources_api=None if erreur else sorted({s["url"] for s in r.get("citedSources") or [] if s.get("anchored") is False and s.get("url")}),
            recherche_executee=r.get("searchInvoked"), prevues=d.get("runsPerQuestion"), mode=d.get("mode")))
        _descriptif(out[-1], qs.get(r["question"], {}))
    return out


_STATUT2 = {"ok": "ok", "unresolved_citation": "ok", "truncated": "tronquee", "empty": "vide", "refusal": "refus",
            "api_error": "erreur", "unavailable": "non_exploitable"}
_RECHERCHE2 = {"imposee": "imposee", "naturelle": "laissee_au_modele", "integree": "integree"}


def _geo2(chemin: Path, d: dict) -> List[dict]:
    detail = (d.get("protocol") or {}).get("detail") or {}
    qs = {q["id"]: q for q in (d.get("config") or {}).get("questions") or []}
    # Conversation : champ du protocole depuis le 30/12/2026. Avant, chaque adaptateur V2 envoyait déjà
    # une conversation neuve (engines/*.mjs).
    conv = detail.get("conversation") or {}
    out = []
    for i, r in enumerate(d.get("results") or []):
        m = (detail.get("engines") or {}).get(r["engine"]) or {}
        rech = m.get("search") or {}
        enr = {"date": r.get("at") or _iso(d["date"]), "prompt": r["question"], "moteur": r["engine"], "modele": r.get("model"),
               "pays": (m.get("location") or {}).get("country") or (NON_PARAMETRE if m else None),
               "langue": detail.get("language") or NON_PARAMETRE, "recherche_web": _RECHERCHE2.get(rech.get("mode")),
               "surface": conv.get("surface"), "personnalisation": conv.get("personalization"), "memoire": conv.get("memory"),
               "contexte_conversationnel": conv.get("context"), "tour": conv.get("turn"),
               "reglages": _sans_vide({k: v for k, v in dict({a: b for a, b in m.items() if a not in ("provider", "model", "location", "search")},
                                                            **{"recherche_" + a: b for a, b in rech.items() if a != "mode"}).items()}) if m else None}
        q = qs.get(r.get("questionId")) or {}
        cites = [{"url": s["url"], "titre": s.get("title")} for s in r.get("sources") or [] if s.get("status") == "cited" and s.get("url")]
        out.append(_observation(chemin, i, "geo-citations/2", enregistre=enr, code=dict(APPEL_ISOLE),
                                modele_demande=r.get("modelRequested"), passage=r.get("run"), texte=r.get("text"),
                                statut=_STATUT2.get(r.get("status"), "non_exploitable"), citations=cites,
                                non_resolues=r.get("unresolvedCitations") or 0,
                                sources_api=sorted({s["url"] for s in r.get("sources") or [] if s.get("status") == "listed"}),
                                recherche_executee=r.get("searchInvoked"), prevues=d.get("runsPerQuestion"), mode=d.get("mode")))
        _descriptif(out[-1], q)
    return out


# ── collecteurs privés du coffre ────────────────────────────────────────────────────────
def _date_dossier(chemin: Path) -> Optional[str]:
    for partie in reversed(chemin.parts):
        m = re.search(r"(20\d\d-\d\d-\d\d)", partie)
        if m:
            return m[1]
    return None


def _moteur(ligne: dict) -> str:
    texte = " ".join(str(ligne.get(k) or "") for k in ("engine", "provider", "model")).lower()
    return "gemini" if "gemini" in texte else "openai"


def _ligne(chemin: Path, i: int, r: dict) -> dict:
    if "parametres" in r:  # la requête est enregistrée avec la réponse
        fmt, prompt, texte, date = "requete", r["texte_question"], r.get("reponse"), r.get("date")
        code, modele = requete_openai(r["parametres"]), r.get("modele_servi")
        liens = r.get("liens")
    elif "response" in r:  # reçu de la stratégie GEO
        fmt, prompt, texte, date = "recu", r["question"], r["response"], r.get("collected_at")
        code, modele, liens = {}, r.get("model"), r.get("native_citations")
    elif "reponse" in r or "statut" in r:
        fmt, prompt, texte, date = "reponses", r["question"], r.get("reponse"), r.get("observed_at")
        code, modele, liens = {}, r.get("model"), r.get("liens")
        if liens is None and isinstance(r.get("domaines_cites"), list):
            liens = [{"domain": d} for d in r["domaines_cites"]]
    else:
        fmt, prompt, texte, date = "sources", r["question"], r.get("text"), None
        code, modele = {}, r.get("model")
        liens = [s for s in r["citedSources"] if s.get("anchored") is not False] if isinstance(r.get("citedSources"), list) else None
    erreur = bool(r.get("error") or r.get("erreur") or r.get("statut") == "erreur")
    recherche = r.get("recherche_web")
    if recherche is None and isinstance(r.get("recherches"), int):
        recherche = r["recherches"] > 0
    if liens is not None:
        liens = [{"url": l} if isinstance(l, str) else _sans_vide({"url": l.get("url"), "domaine": l.get("domain"), "titre": l.get("title")}) for l in liens]
    enr = {"date": date or _date_dossier(chemin), "prompt": prompt, "moteur": _moteur(r), "modele": modele}
    if fmt == "recu":  # le collecteur a écrit le marché et la langue déclarés
        enr.update({k: v for k, v in (("pays", r.get("country")), ("langue", r.get("language"))) if v not in (None, "unknown")})
        enr["surface"] = "interface" if r.get("mode") == "public_ui" else "api"
    elif r.get("provider") and "API" in r["provider"]:
        enr["surface"] = "api"
    exige = code.get("recherche_web") == "imposee" and recherche is False
    obs = _observation(chemin, i, fmt, enregistre=enr, code=code, passage=r.get("run") or r.get("n") if fmt in ("sources", "requete") else r.get("tour"),
                       statut="erreur" if erreur else "vide" if not (texte or "").strip() else "non_exploitable" if exige else
                       "tronquee" if r.get("finish_reason") in TRONQUEES else "ok",
                       texte=texte, citations=None if erreur else liens,
                       citations_completes=fmt != "sources" and not (liens and "url" not in liens[0]),
                       non_resolues=r.get("unresolved_citations") or r.get("liens_non_resolus") or 0, recherche_executee=recherche)
    if fmt == "recu":
        obs["releve"] = str(Path(obs["source"]).parent)  # un reçu par passage : le relevé est le dossier
    if fmt == "requete":  # chaque jalon (jour) est un relevé
        obs["releve"] = "%s@j%s" % (obs["source"], r.get("jour"))
    if date is None and obs["date"]:
        obs["provenance"]["date"] = "dossier"
    return obs


def _importee(chemin: Path, i: int, r: dict) -> dict:
    erreurs = valider_import(r)
    if erreurs:
        raise ValueError("%s ligne %d : %s" % (chemin, i + 1, " ; ".join(erreurs)))
    obs = _observation(chemin, i, SCHEMA, enregistre=r, code={}, passage=r.get("passage"), statut=r["statut"], texte=r.get("texte"),
                       citations=r.get("citations"), panneau=r.get("panneau"), non_resolues=r.get("non_resolues", 0),
                       recherche_executee=r.get("recherche_executee"))
    if r.get("releve"):
        obs["releve"] = r["releve"]
    return obs


# ── entrée ──────────────────────────────────────────────────────────────────────────────
def lire(chemin) -> List[dict]:
    chemin = Path(chemin)
    if chemin.is_dir():
        return [o for f in sorted([*chemin.glob("*.json"), *chemin.glob("*.jsonl")]) for o in lire(f)]
    brut = chemin.read_text(encoding="utf-8")
    if chemin.suffix == ".jsonl":
        lignes = [json.loads(l) for l in brut.split("\n") if l.strip()]
    else:
        d = json.loads(brut)
        if isinstance(d, dict) and isinstance(d.get("results"), list):
            return _geo2(chemin, d) if (d.get("schema") or 1) >= 2 else _geo1(chemin, d)
        lignes = d if isinstance(d, list) else [d]
    return [_importee(chemin, i, l) if l.get("schema") else _ligne(chemin, i, l) for i, l in enumerate(lignes)]


def fichiers_site(site: str) -> List[Path]:
    return sorted((GEO / "runs" / site).glob("*.json"))


def marque_site(site: str) -> dict:
    f = GEO / "sites" / ("%s.json" % site)
    c = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    return {"noms": c.get("nameVariants") or [], "domaines": c.get("targets") or []}


def releves_coffre() -> List[Path]:
    """Relevés rangés dans le coffre."""
    motifs = ("wiki/**/releve*.jsonl", "wiki/strategie-geo/*/releve-ia/recus")
    return sorted({p for m in motifs for p in KB.glob(m)})


def inventaire(observations: Iterable[dict]) -> dict:
    """Ce que chaque format documente : nombre d'observations où chaque dimension est connue."""
    out: Dict[str, dict] = {}
    for o in observations:
        f = out.setdefault(o["format"], {"observations": 0, "exploitables": 0, "connues": {d: 0 for d in DIMENSIONS}})
        f["observations"] += 1
        f["exploitables"] += o["statut"] in ("ok", "tronquee")
        for d in DIMENSIONS:
            f["connues"][d] += o[d] is not None
    return out
