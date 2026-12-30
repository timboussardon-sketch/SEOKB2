"""Observations GEO. Lecture seule sur les relevés, aucun appel réseau.

    python -X utf8 .seokb/runtime/geo_obs.py --site monsite                                  séries et métriques d'un site geo-citations
    python -X utf8 .seokb/runtime/geo_obs.py --fichiers f.jsonl dossier/ --nom Marque --domaine marque.fr
    python -X utf8 .seokb/runtime/geo_obs.py --inventaire                                   dimensions connues par format, tous relevés
    python -X utf8 .seokb/runtime/geo_obs.py --valider saisie.jsonl                         contrôle d'un import geo-observation/1
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import date
from pathlib import Path

from . import lecteurs
from .metriques import regrouper
from .modele import CONDITIONS, DIMENSIONS, NON, OUI, SIGNAUX, valider_import
from .signaux import motif, normaliser, uniforme

SORTIES = lecteurs.KB / "wiki" / "geo-observations"
ENTETE = '---\ntype: source\nsource_type: test-terrain\ntitle: "Observations GEO, %s"\ncreated: %s\nupdated: %s\ntags: [geo, mesure]\nconfidence: medium\nstatus: stable\nsources: 1\n---\n\n'


def charger_pages_tierces(chemin) -> dict:
    """JSONL : {"url", "documente": true|false, "verifie_le": "AAAA-MM-JJ", "preuve"}, une page lue par ligne."""
    out = {}
    for n, l in enumerate(Path(chemin).read_text(encoding="utf-8").split("\n"), 1):
        if l.strip():
            p = json.loads(l)
            if type(p.get("documente")) is not bool or not p.get("url") or not p.get("verifie_le"):
                raise ValueError("%s ligne %d : url, documente (true ou false) et verifie_le requis" % (chemin, n))
            out[normaliser(p["url"])] = p
    return out


def charger_relectures(chemin) -> dict:
    """JSONL : {"id": observation, "etat": "oui"|"non"|"inconnu", "extrait", "par", "date"}."""
    out = {}
    for n, l in enumerate(Path(chemin).read_text(encoding="utf-8").split("\n"), 1):
        if l.strip():
            r = json.loads(l)
            if not r.get("id") or r.get("etat") not in ("oui", "non", "inconnu") or not r.get("par"):
                raise ValueError("%s ligne %d : id, etat et par requis" % (chemin, n))
            out[r["id"]] = r
    return out


def relectures_existantes(site: str, observations: list, marque: dict) -> dict:
    """Relectures déjà faites dans l'application geo-citations (app/checks/<site>.json, clé `reviewed`)."""
    f = lecteurs.GEO / "app" / "checks" / ("%s.json" % site)
    regles = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    m, out = motif(marque["noms"] + regles.get("aliases", [])), {}
    for o in observations if regles.get("reviewed") and m else []:
        cle = json.dumps([o["prompt"], o["moteur"], o["passage"], o["texte"]], ensure_ascii=False, separators=(",", ":"))
        r = regles["reviewed"].get(hashlib.sha256(cle.encode("utf-8")).hexdigest())
        if r:
            choisie = any(m.search(uniforme(n)) for n in r.get("names") or [])
            etat = OUI if choisie else NON if r.get("complete") else "inconnu"
            out[o["id"]] = {"etat": etat, "extrait": r.get("quote")}
    return out


def _valeur(v) -> str:
    return "inconnu" if v is None else json.dumps(v, ensure_ascii=False, sort_keys=True) if isinstance(v, dict) else str(v)


def _cellule(m: dict) -> str:
    c, pc = m["couverture"], lambda x: str(x).replace(".", ",")
    if not c["determinees"]:
        texte = "non mesuré" if c["inconnues"] or not c["sans_objet"] else "sans objet"
    else:
        texte = "%d/%d" % (m["numerateur"], m["denominateur"])
        if m["taux"] is not None:
            texte += " (%s %%)" % pc(m["taux"])
    if c["inconnues"]:
        texte += ", %d inconnues" % c["inconnues"]
        if c["determinees"]:
            texte += " (entre %s et %s %%)" % tuple(pc(b) for b in m["bornes"])
    return texte + (", %d sans liste" % c["sans_objet"] if c["sans_objet"] else "")


def rendre(titre: str, series: list) -> str:
    L = ["# Observations GEO : %s" % titre, "",
         "Généré le %s, sans appel aux moteurs. %d séries. Chaque case : réponses positives sur réponses déterminées, "
         "puis réponses inconnues parmi les exploitables. Sans taux quand une réponse est inconnue : seules les bornes tiennent. Sous %d réponses déterminées, le relevé est exploratoire." % (date.today().isoformat(), len(series), 30), ""]
    prompt = None
    for s in series:
        if s["prompt"] != prompt:
            prompt = s["prompt"]
            L += ["## %s" % prompt, ""]
            if s["intentions"] or s["situations_achat"]:
                L += ["Intention : %s. Situation d'achat : %s." % (", ".join(s["intentions"]) or "inconnue", ", ".join(s["situations_achat"]) or "inconnue"), ""]
        L += ["### Série %s" % s["serie"], "", " ; ".join("%s : %s" % (c, _valeur(s["conditions"][c])) for c in CONDITIONS) + ".", ""]
        if not s["releves_comparables"]:
            L += ["Relevés non comparables entre eux, %s." % s["raison"], ""]
        L += ["| Relevé | Réponses | %s |" % " | ".join(SIGNAUX.values()), "|---|---|%s" % ("---|" * len(SIGNAUX))]
        lignes = [(r["date"][:16], r["prevues"], sum(r["statuts"].get(x, 0) for x in ("ok", "tronquee")), r["metriques"]) for r in s["releves"]]
        if len(lignes) > 1 and s["ensemble"]:
            lignes.append(("Ensemble", sum(l[1] for l in lignes), sum(l[2] for l in lignes), s["ensemble"]))
        for nom, prevues, ok, m in lignes:
            L.append("| %s | %d sur %d | %s |" % (nom, ok, prevues, " | ".join(_cellule(m[k]) for k in SIGNAUX)))
        L.append("")
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser(prog="geo_obs.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--site")
    ap.add_argument("--fichiers", nargs="+", default=[])
    ap.add_argument("--nom", action="append", default=[], help="nom de la marque, répétable")
    ap.add_argument("--domaine", action="append", default=[], help="domaine de la marque, répétable")
    ap.add_argument("--depuis", help="date AAAA-MM-JJ : ignore les observations plus anciennes")
    ap.add_argument("--pages-tierces", help="JSONL des pages tierces lues")
    ap.add_argument("--relectures", help="JSONL des recommandations relues")
    ap.add_argument("--sortie", help="dossier de sortie (wiki/geo-observations par défaut)")
    ap.add_argument("--observations", action="store_true", help="écrit aussi chaque observation (JSONL, une par ligne)")
    ap.add_argument("--inventaire", action="store_true")
    ap.add_argument("--valider")
    a = ap.parse_args()

    if a.valider:
        fautes = 0
        for n, l in enumerate(Path(a.valider).read_text(encoding="utf-8").split("\n"), 1):
            if not l.strip():
                continue
            try:
                e = valider_import(json.loads(l))
            except ValueError:
                e = ["JSON invalide"]
            fautes += bool(e)
            for x in e:
                print("ligne %d : %s" % (n, x))
        print("%d ligne(s) à corriger" % fautes if fautes else "import valide")
        return 1 if fautes else 0

    if a.inventaire:
        fichiers = sorted((lecteurs.GEO / "runs").glob("**/*.json")) + lecteurs.releves_coffre()
        inv = lecteurs.inventaire(o for f in fichiers for o in lecteurs.lire(f))
        for fmt, v in sorted(inv.items()):
            print("\n%s : %d observations, %d exploitables" % (fmt, v["observations"], v["exploitables"]))
            for d in DIMENSIONS:
                print("  %-25s %d/%d" % (d, v["connues"][d], v["observations"]))
        return 0

    if not a.site and not a.fichiers:
        ap.error("--site, --fichiers, --inventaire ou --valider requis")
    marque = lecteurs.marque_site(a.site) if a.site else {"noms": [], "domaines": []}
    marque = {"noms": a.nom or marque["noms"], "domaines": a.domaine or marque["domaines"]}
    if not marque["noms"] and not marque["domaines"]:
        ap.error("marque inconnue : --nom et --domaine requis")
    fichiers = (lecteurs.fichiers_site(a.site) if a.site else []) + [Path(f) for f in a.fichiers]
    obs = [o for f in fichiers for o in lecteurs.lire(f)]
    if a.depuis:
        obs = [o for o in obs if (o["date"] or "") >= a.depuis]
    if not obs:
        print("aucune observation", file=sys.stderr)
        return 1
    relectures = relectures_existantes(a.site, obs, marque) if a.site else {}
    if a.relectures:
        relectures.update(charger_relectures(a.relectures))
    series = regrouper(obs, marque, charger_pages_tierces(a.pages_tierces) if a.pages_tierces else None, relectures)
    titre = a.site or (marque["noms"] or marque["domaines"])[0]
    dossier = Path(a.sortie) if a.sortie else SORTIES
    dossier.mkdir(parents=True, exist_ok=True)
    base = "%s-%s" % (date.today().isoformat(), titre.replace("/", "-").replace(" ", "-").lower())
    lignes = [dict(o, serie=s["serie"]) for s in series for o in s.pop("observations")]
    if a.observations:
        (dossier / (base + "-observations.jsonl")).write_text("".join(json.dumps(o, ensure_ascii=False) + "\n" for o in lignes), encoding="utf-8")
    contenu = {"schema": "geo-series/1", "genere_le": date.today().isoformat(), "marque": marque, "series": series}
    (dossier / (base + ".json")).write_text(json.dumps(contenu, ensure_ascii=False, indent=1), encoding="utf-8")
    (dossier / (base + ".md")).write_text(ENTETE % (titre.replace('"', "'"), date.today().isoformat(), date.today().isoformat()) + rendre(titre, series), encoding="utf-8")
    print("%d observations, %d séries, %d à conditions inconnues" % (len(obs), len(series), sum(not s["releves_comparables"] for s in series)))
    print("%s/%s.{md,json}" % (dossier, base))
    return 0


if __name__ == "__main__":
    sys.exit(main())
