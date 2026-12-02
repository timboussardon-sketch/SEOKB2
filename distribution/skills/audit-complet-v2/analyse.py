# -*- coding: utf-8 -*-
"""Onglet « Analyse » (V[8]) : page de suivi consultant, alimentée par <audit>/suivi.json.

Tim, 21/10/2026 : « voilà où on en est, ce qu'on a appris et ce qu'on fait ensuite ».
Trois blocs : la lecture de la situation, cette semaine, la suite ajustée chaque semaine.
Les actions se rangent en corrections, décisions à prendre, hypothèses à tester.
Une action terminée ne revient jamais dans « Cette semaine ».

usage :
  python3 analyse.py controle <audit>/suivi.json   # relance les contrôles en ligne, écrit le résultat dans suivi.json
  from analyse import vue ; V[8] = vue(chemin_suivi, lecture_html, preuves_html)
"""
def _business_defaut(ici):
    """Module business commun : bibliothèque du coffre (.seokb/base) ou dépôt SEOKB2 (wiki/)."""
    from pathlib import Path as _P
    for parent in _P(ici).resolve().parents:
        for rel in ('.seokb/base/wiki/methodes/opportunites-business', 'wiki/methodes/opportunites-business'):
            if (parent / rel / 'valider.py').is_file():
                return str(parent / rel)
    raise RuntimeError('Module opportunites-business introuvable : définir SEO_BUSINESS_ROOT.')

import json, sys, datetime as dt, urllib.request, html as H

ETIQ = {"correction": "Correction", "decision": "Décision", "hypothese": "Hypothèse"}
FAMILLES = [("correction", "Corrections", "On peut les faire tout de suite."),
            ("decision", "Décisions à prendre", "À trancher avant de toucher aux pages."),
            ("hypothese", "Hypothèses à tester", "On ne sait pas encore. Voilà comment on le saura.")]


def _lire(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (audit Organikk)"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:
        return None, str(e)


def controler(chemin):
    """Chaque action peut porter un contrôle : {url, statut?, contient?, absent?}. Vrai quand tout est respecté."""
    s = json.load(open(chemin, encoding="utf-8"))
    jour = dt.date.today().isoformat()
    for a in s["actions"]:
        c = a.get("controle")
        if not c:
            continue
        code, texte = _lire(c["url"])
        ok, detail = True, []
        if "statut" in c and code != c["statut"]:
            ok = False; detail.append(f"répond {code}")
        for t in c.get("contient", []):
            if t not in texte: ok = False; detail.append(f"« {t} » absent")
        for t in c.get("absent", []):
            if t in texte: ok = False; detail.append(f"« {t} » encore présent")
        a["controle_resultat"] = {"date": jour, "ok": ok, "detail": " ; ".join(detail)}
    json.dump(s, open(chemin, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return s


def _semaine(s):
    debut = dt.date.fromisoformat(s["debut"])
    return max(1, (dt.date.today() - debut).days // 7 + 1)


def _etat(a, n=1):
    r = a.get("controle_resultat")
    if a["statut"] == "a_faire" and a.get("semaine", 1) > n:
        return f'<span class="etat e-ame">Semaine {a["semaine"]}</span>'
    if a["statut"] == "fait":
        return '<span class="etat e-ok">Fait</span>'
    if a["statut"] == "bloque":
        return '<span class="etat e-crit">Bloqué</span>'
    if r and r["ok"]:
        return '<span class="etat e-ok">Corrigé en ligne</span>'
    return '<span class="etat e-ame">À faire</span>'


def _verif(a):
    r = a.get("controle_resultat")
    v = a["verification"]  # peut porter du <code>, comme le titre
    if r:
        v += f'<br><small>Contrôle du {dt.date.fromisoformat(r["date"]).strftime("%d/%m")} : {"validé" if r["ok"] else H.escape(r["detail"])}</small>'
    return v


def _done_badge(action):
    return ' <span class="etat e-ok">Fait</span>' if action['statut'] == 'fait' else ''


def vue(chemin, lecture, preuves=""):
    s = json.load(open(chemin, encoding="utf-8"))
    n = _semaine(s)
    # corrections et décisions : semaine en cours et retards ; hypothèses : toutes, pour qu'on sache dès le départ ce qu'on testera
    actives = [a for a in s["actions"] if a["statut"] != "fait" and (a.get("semaine", 1) <= n or a["type"] == "hypothese")]
    out = [lecture]

    out.append(f'<h3>Cette semaine</h3>\n<p>Semaine {n}, à partir du {dt.date.fromisoformat(s["debut"]).strftime("%d/%m/%Y")}.')
    cap = s.get("capacite")
    if cap:
        out.append(f' Temps disponible : {H.escape(cap)}.</p>')
    elif s.get("capacite_supposee"):
        out.append(' Je n\'ai pas encore ton temps disponible par semaine : la roadmap suppose une demi-journée, et se recalcule quand tu me le donnes.</p>')
    else:
        out.append(' Je n\'ai pas encore ton temps disponible par semaine : le rythme ci-dessous est à ajuster quand tu me le donnes.</p>')
    for cle, titre, chapo in FAMILLES:
        lot = [a for a in actives if a["type"] == cle]
        if not lot:
            continue
        out.append(f'<h4>{titre}</h4>\n<p>{chapo}</p>\n<div class="tablewrap"><table>\n<thead><tr><th>Action</th><th>Qui</th><th>Ce qu\'on attend</th><th>Comment on vérifie</th><th>État</th></tr></thead><tbody>')
        for a in lot:
            out.append(f'<tr><td>{a["titre"]}</td><td>{H.escape(a["qui"])}</td><td>{H.escape(a["attendu"])}</td><td>{_verif(a)}</td><td>{_etat(a, n)}</td></tr>')
        out.append('</tbody></table></div>')

    out.append('<h3>La suite, ajustée chaque semaine</h3>')
    out.append('<div class="tablewrap"><table class="rm-table">\n<thead><tr><th>Semaine</th><th>Ce qu\'on fait</th><th>Comment on saura</th><th>Où on en est</th></tr></thead><tbody>')
    par_id = {a["id"]: a for a in s["actions"]}
    for w in s["roadmap"]:
        lot = [par_id[i] for i in w.get("actions", [])] or [a for a in s["actions"] if a.get("semaine") == w["semaine"]]
        faites = sum(a["statut"] == "fait" for a in lot)
        if w["semaine"] < n or (lot and faites == len(lot)):
            ou = f"{faites} sur {len(lot)} terminées" if lot else "passée"
        elif w["semaine"] == n:
            ou = f"en cours : {faites} sur {len(lot)} terminées" if lot else "en cours"
        else:
            ou = "à venir"
        fait = (f'<p><b>{H.escape(w["priorite"])}</b></p>' if w.get("priorite") else "")
        fait += '<ul class="rm">' + "".join(f'<li><small>{a["id"]} · {ETIQ[a["type"]]}</small> {a["titre"]}{_done_badge(a)}</li>' for a in lot) + '</ul>'
        saura = (f'<p>{H.escape(w["validation"])}</p>' if w.get("validation") else "") + '<ul class="rm">' + "".join(f'<li>{a["verification"]}</li>' for a in lot if a["type"] != "decision") + '</ul>'
        out.append(f'<tr><td class="num" data-label="Semaine">{w["semaine"]}</td><td data-label="Ce qu\'on fait">{fait}</td><td data-label="Comment on saura">{saura}</td><td data-label="Où on en est">{ou}</td></tr>')
    out.append('</tbody></table></div>')

    faites = [a for a in s["actions"] if a["statut"] == "fait"]
    bloquees = [a for a in s["actions"] if a["statut"] == "bloque"]
    # les quatre rubriques de Tim restent visibles même vides : une absence se dit
    out.append('<h4>Terminé</h4>' + ('<ul>' + "".join(f'<li>{a["titre"]} ({a.get("date_fait", "")}){" : " + H.escape(a["note"]) if a.get("note") else ""}</li>' for a in faites) + '</ul>' if faites else '<p>Aucune action confirmée comme terminée à ce jour.</p>'))
    out.append('<h4>Bloqué</h4>' + ('<ul>' + "".join(f'<li>{a["titre"]} : {H.escape(a.get("note", "raison à préciser"))}</li>' for a in bloquees) + '</ul>' if bloquees else '<p>Rien de bloqué.</p>'))
    for j in reversed(s.get("journal", [])):
        out.append(f'<h4>Point du {dt.date.fromisoformat(j["date"]).strftime("%d/%m/%Y")}</h4>')
        for k, lab in (("observe", "Ce qu'on observe"), ("change", "Ce qui change dans les priorités")):
            if j.get(k):
                out.append(f'<p><b>{lab}.</b> {H.escape(j[k])}</p>')
    out.append(preuves)
    return "\n".join(out)


if __name__ == "__main__" and sys.argv[1:2] == ["controle"]:
    s = controler(sys.argv[2])
    for a in s["actions"]:
        if a.get("controle_resultat"):
            r = a["controle_resultat"]; print(("ok " if r["ok"] else "non"), a["id"], r["detail"])


def vue_business(bundle, lecture="", preuves=""):
    """The assembler passes its already calculated bundle; no automatic week."""
    # Shared business module; override is only for staged integration tests.
    import os as _business_os
    from pathlib import Path as _BusinessPath
    _business_root = _BusinessPath(_business_os.environ.get("SEO_BUSINESS_ROOT") or _business_defaut(__file__)).resolve()
    sys.path.insert(0, str(_business_root))
    import integration as _business
    if _BusinessPath(_business.__file__).resolve().parent != _business_root:
        raise RuntimeError("Module business inattendu : " + str(_business.__file__))
    return _business.CSS + lecture + _business.resources(bundle) + preuves
