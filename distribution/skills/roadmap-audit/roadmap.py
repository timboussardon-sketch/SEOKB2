# -*- coding: utf-8 -*-
"""Roadmap semaine par semaine à partir des recommandations d'un audit.

usage : python3 roadmap.py <audit>/reco.json [<audit>/suivi.json]
  lit reco.json (les actions tirées des onglets, avec effort, impact, dépendances),
  range chaque action dans une semaine, écrit suivi.json (lu par analyse.py, onglet Analyse).
  Si suivi.json existe déjà : statut, date_fait, note, controle_resultat et journal sont conservés, action par action.

Règles (SKILL.md) :
  - une action ne se place jamais avant la semaine qui suit la fin de ce dont elle dépend (`apres`) ;
  - les décisions ne coûtent pas de temps de production, 4 au plus par semaine ;
  - les corrections se rangent par impact décroissant puis effort croissant, dans la limite du temps de la semaine ;
  - une hypothèse se place `delai` semaines après ce qu'elle attend (sa mesure, une correction), 1 par défaut, sans coût ;
  - le temps par semaine vient du client (`capacite.points_semaine`) ; sans lui, 4 points (une demi-journée), et la page le dit.
Points : petit = 1 (moins d'une heure), moyen = 2 (une demi-journée), gros = 4 (plusieurs jours, ou un développeur).
"""
def _business_defaut(ici):
    """Module business commun : bibliothèque du coffre (.seokb/base) ou dépôt SEOKB2 (wiki/)."""
    from pathlib import Path as _P
    for parent in _P(ici).resolve().parents:
        for rel in ('.seokb/base/wiki/methodes/opportunites-business', 'wiki/methodes/opportunites-business'):
            if (parent / rel / 'valider.py').is_file():
                return str(parent / rel)
    raise RuntimeError('Module opportunites-business introuvable : définir SEO_BUSINESS_ROOT.')

import json, sys, pathlib

POINTS = {"petit": 1, "moyen": 2, "gros": 4}
DEFAUT = 4
MAX_DECISIONS = 4
CHAMPS_ETAT = ("statut", "date_fait", "note", "controle_resultat")


def planifier(reco):
    acts = {a["id"]: dict(a) for a in reco["actions"]}
    for a in acts.values():
        a.setdefault("apres", []); a.setdefault("impact", 2); a.setdefault("effort", "petit"); a.setdefault("statut", "a_faire")
        for d in a["apres"]:
            if d not in acts:
                raise SystemExit(f"{a['id']} dépend de {d}, qui n'existe pas")
    cap = (reco.get("capacite") or {}).get("points_semaine") or DEFAUT
    semaine, charge, decis = {}, {}, {}
    restantes = set(acts)
    n = 0
    while restantes:
        n += 1
        if n > 52:
            raise SystemExit("plus de 52 semaines : une dépendance tourne en rond ou une action dépasse le temps d'une semaine")
        charge[n], decis[n] = 0, 0
        pretes = [a for i, a in acts.items() if i in restantes and all(d in semaine and semaine[d] + a.get("delai", 1) <= n for d in a["apres"])]
        pretes.sort(key=lambda a: (-a["impact"], POINTS.get(a["effort"], 1), a["id"]))
        for a in pretes:
            if a["type"] == "decision":
                if decis[n] >= MAX_DECISIONS:
                    continue
                decis[n] += 1
            elif a["type"] == "hypothese":
                pass
            else:
                p = POINTS.get(a["effort"], 1)
                if charge[n] + p > cap and charge[n] > 0:
                    continue
                charge[n] += p
            semaine[a["id"]] = n; restantes.discard(a["id"])
    out = []
    for i in sorted(acts, key=lambda i: (semaine[i], -acts[i]["impact"], i)):
        a = acts[i]; a["semaine"] = semaine[i]; out.append(a)
    roadmap = [{"semaine": w, "actions": [a["id"] for a in out if a["semaine"] == w]} for w in range(1, n + 1)]
    return out, roadmap, cap


def ecrire(chemin_reco, chemin_suivi=None):
    reco = json.load(open(chemin_reco, encoding="utf-8"))
    chemin_suivi = pathlib.Path(chemin_suivi or pathlib.Path(chemin_reco).with_name("suivi.json"))
    ancien = json.load(open(chemin_suivi, encoding="utf-8")) if chemin_suivi.exists() else {}
    etat = {a["id"]: a for a in ancien.get("actions", [])}
    actions, roadmap, cap = planifier(reco)
    for a in actions:
        for k in CHAMPS_ETAT:
            if k in etat.get(a["id"], {}):
                a[k] = etat[a["id"]][k]
    for w in roadmap:  # titres de semaine écrits à la main, conservés
        for anc in ancien.get("roadmap", []):
            if anc["semaine"] == w["semaine"]:
                for k in ("priorite", "validation"):
                    if anc.get(k): w[k] = anc[k]
    suivi = {"site": reco["site"], "debut": reco["debut"],
             "capacite": (reco.get("capacite") or {}).get("texte") or ancien.get("capacite"),
             "capacite_points": cap, "capacite_supposee": not ((reco.get("capacite") or {}).get("points_semaine")),
             "roadmap": roadmap, "actions": actions, "journal": ancien.get("journal", reco.get("journal", []))}
    json.dump(suivi, open(chemin_suivi, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return suivi



def ecrire_business(input_path, output_path, previous_path=None):
    # Shared business module; override is only for staged integration tests.
    import os as _business_os
    from pathlib import Path as _BusinessPath
    _business_root = _BusinessPath(_business_os.environ.get("SEO_BUSINESS_ROOT") or _business_defaut(__file__)).resolve()
    sys.path.insert(0, str(_business_root))
    import integration as _business
    if _BusinessPath(_business.__file__).resolve().parent != _business_root:
        raise RuntimeError("Module business inattendu : " + str(_business.__file__))
    bundle = _business.load_bundle(input_path)
    from common import load, dump, write_output
    previous = load(previous_path) if previous_path else {}
    old = {a['id']: a for a in previous.get('actions', [])}
    actions = []
    for action in bundle['data']['actions']:
        item = dict(action)
        item['opportunity_ids'] = [o['id'] for o in bundle['data']['opportunities'] if action['id'] in o['action_ids']]
        # Preserve the full historical state separately, never promote it to approval.
        historical = old.get(action['id'], {})
        expected = {'fait':'done', 'bloque':'blocked'}.get(historical.get('statut'))
        if expected and action['status'] != expected:
            raise ValueError('Réconcilier le statut historique avant planification : ' + action['id'])
        item['legacy_state'] = historical or None
        actions.append(item)
    out = {'business_contract':'business-v1', 'input_path':str(_BusinessPath(input_path).resolve()),
           'content_sha256':bundle['result']['content_sha256'], 'actions':actions,
           'planning':bundle['result']['planning'], 'dates_assigned':False,
           'journal':previous.get('journal', []), 'legacy_snapshot':previous,
           'capacity_metric_id':bundle['data']['production_capacity_id']}
    write_output(output_path, dump(out), input_path)
    _business.record_execution(bundle, __file__, output_path)
    return out

if __name__ == "__main__" and sys.argv[1:2] == ['--business']:
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--business', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--previous')
    args=parser.parse_args()
    ecrire_business(args.business, args.output, args.previous)
    raise SystemExit(0)

if __name__ == "__main__":
    s = ecrire(*sys.argv[1:3])
    for w in s["roadmap"]:
        print(f"semaine {w['semaine']} :", ", ".join(w["actions"]))
    print(f"temps par semaine : {s['capacite_points']} points" + (" (supposé)" if s["capacite_supposee"] else ""))
