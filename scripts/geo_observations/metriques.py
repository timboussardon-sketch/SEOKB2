"""Séries et métriques. Chaque métrique garde son numérateur, son dénominateur et sa couverture.

Aucun score composite, aucune moyenne entre séries. Un signal inconnu sort du dénominateur, reste compté, et retire le taux.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from typing import Dict, List, Optional

from .modele import CONDITIONS, INCONNU, NON, OUI, SANS_OBJET, SIGNAUX, cle_serie, conditions_inconnues, empreinte
from .signaux import analyser

ECHANTILLON_MIN = 30


def _taux(n: int, d: int) -> Optional[float]:
    return round(100 * n / d, 1) if d else None


def metrique(etats: List[str], prevues: int, non_exploitables: int = 0) -> dict:
    """non_exploitables : erreurs, refus et réponses vides, comptés à part (tous « inconnu » dans `etats`).

    Le taux n'est donné que si toutes les réponses exploitables sont déterminées. Une réponse inconnue ne
    l'est pas au hasard : pour la recommandation, ce sont justement celles qui nomment la marque. Diviser
    par les seules réponses déterminées donnerait 0 % ou 100 % à tort. Il reste alors les bornes.
    """
    c = Counter(etats)
    num, den, so = c[OUI], c[OUI] + c[NON], c[SANS_OBJET]
    inconnues = c[INCONNU] - non_exploitables
    possibles = den + inconnues
    return {
        "numerateur": num, "denominateur": den, "taux": None if inconnues else _taux(num, den),
        # Le taux si toutes les réponses inconnues étaient « non », puis si toutes étaient « oui ».
        "bornes": [_taux(num, possibles), _taux(num + inconnues, possibles)] if possibles else None,
        "couverture": {"determinees": den, "sans_objet": so, "inconnues": inconnues, "non_exploitables": non_exploitables,
                       "observees": len(etats), "prevues": prevues, "taux": _taux(den + so, prevues)},
        "exploratoire": den < ECHANTILLON_MIN,
    }


def metriques(lignes: List[dict], prevues: int) -> dict:
    ko = sum(l["statut"] not in ("ok", "tronquee") for l in lignes)
    out = {s: metrique([l["signaux"][s]["etat"] for l in lignes], prevues, ko) for s in SIGNAUX}
    positions = Counter(l["signaux"]["liste_ordonnee"].get("position") for l in lignes if l["signaux"]["liste_ordonnee"]["etat"] == OUI)
    out["liste_ordonnee"]["positions"] = {str(p): n for p, n in sorted(positions.items())}
    return out


def regrouper(observations: List[dict], marque: dict, pages_tierces=None, relectures: Optional[Dict[str, dict]] = None) -> List[dict]:
    """Observations d'une marque rangées en séries. Rend une liste triée de séries."""
    relectures = relectures or {}

    # Un appel en erreur ne rend pas de modèle. Il rejoint la série du relevé quand un seul modèle y a
    # répondu dans les mêmes conditions ; sinon son modèle reste inconnu.
    def groupe(o):
        return empreinte([o["releve"], o["prompt"]] + [o[c] for c in CONDITIONS if c != "modele"])
    servis = defaultdict(set)
    for o in observations:
        if o["modele"]:
            servis[groupe(o)].add(o["modele"])

    series: Dict[str, dict] = {}
    for o in observations:
        candidats = servis[groupe(o)]
        cle = cle_serie(o, marque, next(iter(candidats)) if len(candidats) == 1 else None)
        sid = empreinte(cle)
        s = series.setdefault(sid, {"serie": sid, "prompt": o["prompt"], "conditions": {c: cle[c] for c in CONDITIONS},
                                    "conditions_inconnues": conditions_inconnues(cle), "lignes": []})
        s["lignes"].append(dict(o, signaux=analyser(o, marque, pages_tierces, relectures.get(o["id"]))))

    # Passages prévus : connus par couple question × moteur d'un relevé. Quand un couple se partage entre
    # plusieurs séries, le prévu n'est pas répartissable : on garde l'observé.
    partage = defaultdict(set)
    for sid, s in series.items():
        for l in s["lignes"]:
            partage[(l["releve"], l["prompt"], l["moteur"])].add(sid)

    out = []
    for sid, s in series.items():
        par = defaultdict(list)
        for l in s["lignes"]:
            par[l["releve"]].append(l)
        releves = []
        for nom, ls in par.items():
            attendu = ls[0].get("prevues") or 0
            seul = len(partage[(nom, s["prompt"], s["conditions"]["moteur"])]) == 1
            prevues = max(len(ls), attendu) if seul else len(ls)
            releves.append({"releve": nom, "date": min(l["date"] for l in ls), "mode": ls[0].get("mode"), "prevues": prevues,
                            "statuts": dict(Counter(l["statut"] for l in ls)), "metriques": metriques(ls, prevues)})
        releves.sort(key=lambda r: (r["date"], r["releve"]))
        comparable = not s["conditions_inconnues"]
        ensemble = metriques(s["lignes"], sum(r["prevues"] for r in releves)) if comparable or len(releves) == 1 else None
        executees = [l["recherche_executee"] for l in s["lignes"] if l["recherche_executee"] is not None]
        out.append({
            "serie": sid, "prompt": s["prompt"],
            "intentions": sorted({l["intention"] for l in s["lignes"] if l["intention"]}),
            "situations_achat": sorted({l["situation_achat"] for l in s["lignes"] if l["situation_achat"]}),
            "conditions": s["conditions"], "conditions_inconnues": s["conditions_inconnues"],
            "releves_comparables": comparable,
            "raison": None if comparable else "condition(s) inconnue(s) : %s" % ", ".join(s["conditions_inconnues"]),
            "recherche_executee": {"numerateur": sum(map(bool, executees)), "denominateur": len(executees)},
            "ensemble": ensemble, "releves": releves, "observations": [_sortie(l) for l in s["lignes"]],
        })
    out.sort(key=lambda s: (s["prompt"], s["conditions"]["moteur"] or "", s["releves"][0]["date"], s["serie"]))
    return out


def _sortie(l: dict) -> dict:
    """Observation publiée : dimensions, provenance et signaux. Le texte de la réponse reste dans le relevé."""
    from .modele import DIMENSIONS
    signaux = l["signaux"]
    return {"id": l["id"], **{d: l[d] for d in DIMENSIONS}, "provenance": l["provenance"], "passage": l["passage"], "statut": l["statut"],
            "recherche_executee": l["recherche_executee"], "texte_empreinte": empreinte(l["texte"]) if l["texte"] else None,
            "url": sorted({u for s in ("citation_integree", "panneau_sources", "url_texte") for u in signaux[s].get("urls", [])}),
            "signaux": signaux}


def differences(a: dict, b: dict) -> List[str]:
    """Conditions qui séparent deux séries."""
    return [c for c in CONDITIONS if a["conditions"][c] != b["conditions"][c]]
