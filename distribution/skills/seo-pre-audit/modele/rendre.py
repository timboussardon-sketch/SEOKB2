#!/usr/bin/env python3
"""Pages de pré-audit en tableaux de couleur (exemple : exemple.json).

Usage : python3 rendre.py donnees.json DOSSIER_DE_SORTIE
Écrit trois pages HTML autonomes :
  document-complet-<slug>-prive.html   tout le call, pour le consultant
  fiche-call-<slug>-prive.html         un seul écran, à garder sous les yeux
  pre-audit-<slug>.html                le tableau à montrer au prospect
"""
import html, json, pathlib, sys

COUL = {"vert": "o", "orange": "m", "rouge": "n", "jaune": "k", "bleu": "g"}
REP = {"oui": ("Oui", "o"), "partie": ("En partie", "m"), "non": ("Pas vue", "n")}
RANG = {"oui": 0, "partie": 1, "non": 2}
CSS = """*{box-sizing:border-box;margin:0;padding:0;-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{font-family:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;color:#111;background:#fff;font-size:17px;line-height:1.25;padding:16px 22px}
h1{font-size:22px;font-weight:650}.t{display:flex;justify-content:space-between;align-items:center;gap:20px;margin-bottom:10px}
.l span{padding:5px 11px;margin-left:6px;font-size:15px;display:inline-block}
table{width:100%;border-collapse:collapse;table-layout:fixed;margin-bottom:12px}
th,td{border:2px solid #fff;padding:8px 11px;text-align:left;overflow-wrap:break-word}thead th{background:#2f4fe0;color:#fff;font-size:19px}
tbody th{background:#e4e7ee;font-weight:650;font-size:16px}td{background:#f2f4f8}.d td{font-weight:650}
.o{background:#bfe8cd}.m{background:#ffe0a3}.n{background:#ffbdb3}.g{background:#d9e2ff;font-weight:650}.k{background:#ffe95c;font-weight:650}"""
CSS_FICHE = "@media print{@page{size:A4 landscape;margin:8mm}body{padding:0;font-size:13.5px}thead th{font-size:16px}tbody th{font-size:13px}th,td{padding:5px 9px}}"
CSS_DOC = """body{max-width:1240px;margin:0 auto;padding:28px 26px 80px;line-height:1.4}h1{font-size:32px;margin-bottom:6px}h2{font-size:25px;color:#2f4fe0;margin:40px 0 12px}h3{font-size:19px;margin:22px 0 8px}p{margin-bottom:9px;max-width:85ch}
.dis{background:#fff3b8;padding:14px 18px;font-size:19px;max-width:none}
@media print{@page{size:A4 landscape;margin:10mm}body{padding:0;font-size:13.5px;max-width:none}tr{break-inside:avoid}h2,h3{break-after:avoid}}"""
e = html.escape


def cel(x):
    if isinstance(x, dict):
        return f'<td class="{COUL[x["couleur"]]}">{e(x["texte"])}</td>'
    return f"<td>{e(x)}</td>"


def tab(tetes, lignes, largeurs):
    r = "<table><colgroup>" + "".join(f'<col style="width:{w}%">' for w in largeurs) + "</colgroup><thead><tr>"
    r += "".join(f"<th>{e(t)}</th>" for t in tetes) + "</tr></thead><tbody>"
    for li in lignes:
        r += f"<tr><th>{e(li[0])}</th>" + "".join(cel(x) for x in li[1:]) + "</tr>"
    return r + "</tbody></table>"


def page(titre, css, corps):
    for a, b in ((" ?", "\u00a0?"), (" :", "\u00a0:"), ("« ", "«\u00a0"), (" »", "\u00a0»")):
        corps = corps.replace(a, b)
    return (f'<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<meta name="robots" content="noindex,nofollow"><title>{e(titre)}</title><style>{css}</style></head><body>{corps}</body></html>')


def compte(d):
    r = [q["reponse"] for c in d["clients"] for q in c["questions_ia"]]
    return {k: r.count(k) for k in REP}


def fiche(d, prive):
    cs, n = d["clients"], compte(d)
    w = [15] + [85 / len(cs)] * len(cs)
    titre = f'Call {d["contact"]}, {d["heure"]} (privé)' if prive else f'{d["prospect"]} : vos clients et leurs questions'
    s = f'<div class="t"><h1>{e(titre)}</h1><div class="l">{"Le" if prive else "Votre"} site répond :<span class="o">oui, {n["oui"]}</span><span class="m">en partie, {n["partie"]}</span><span class="n">pas vu, {n["non"]}</span></div></div>'
    s += "<table><colgroup>" + "".join(f'<col style="width:{x}%">' for x in w) + "</colgroup><thead><tr><th>Client</th>"
    s += "".join(f'<th>{e(c["nom"])}</th>' for c in cs) + "</tr></thead><tbody>"
    for cle in cs[0]["tableau"]:
        gras = ' class="d"' if cle in ("Il appelle quand", "Ou quand") else ""
        s += f"<tr{gras}><th>{e(cle)}</th>" + "".join(cel(c["tableau"][cle]) for c in cs) + "</tr>"
    if prive:
        s += "<tr><th>Il rapporte</th>" + "".join(cel({"texte": c["rapporte"], "couleur": "bleu"}) for c in cs) + "</tr>"
    tri = [sorted(c["questions_ia"], key=lambda q: RANG[q["reponse"]]) for c in cs]
    haut = max(map(len, tri))
    for i in range(haut):
        s += "<tr>" + (f'<th rowspan="{haut}">Il demande à ChatGPT</th>' if i == 0 else "")
        s += "".join(f'<td class="{REP[t[i]["reponse"]][1]}">{e(t[i]["court"])}</td>' if i < len(t) else "<td></td>" for t in tri) + "</tr>"
    s += "</tbody></table>"
    if prive:
        b = [q for q in d["questions_call"] if q.get("court")]
        s += "<table><colgroup>" + "".join(f'<col style="width:{x}%">' for x in [15] + [85 / len(b)] * len(b)) + "</colgroup><thead><tr><th>À demander</th>"
        s += "".join(f'<th>{e(q["sujet"])}</th>' for q in b) + "</tr></thead><tbody>"
        haut = max(len(q["court"]) for q in b)
        for i in range(haut):
            s += "<tr>" + (f'<th rowspan="{haut}">Jaune : à poser en premier</th>' if i == 0 else "")
            s += "".join(f'<td class="{"k" if i == 0 else ""}">{e(q["court"][i]) if i < len(q["court"]) else ""}</td>' for q in b) + "</tr>"
        s += "</tbody></table>"
    else:
        s += f'<p style="font-size:14px;color:#555">{e(d["auteur"])}, {e(d["date"])}. Hypothèses à confirmer avec vous, questions non testées dans ChatGPT. « Pas vu » : sur les pages lues.</p>'
    return page(("PRIVÉ : fiche du call " + d["prospect"]) if prive else titre, CSS + CSS_FICHE, s)


def complet(d):
    cs, n = d["clients"], compte(d)
    lien = f' <a href="{e(d["lien_visio"])}">Ouvrir la visio</a>' if d.get("lien_visio") else ""
    o = [f'<h1>{e("Call " + d["contact"] + ", " + d["prospect"])} (privé)</h1><p>{e(d["date"])}, {e(d["heure"])}, {e(d["duree"])}.{lien}</p>']

    def bloc(titre, corps):
        o.append(f"<h2>{bloc.i}. {e(titre)}</h2>{corps}")
        bloc.i += 1
    bloc.i = 1
    k = len(cs)
    bloc("Pour ouvrir", f'<p class="dis">{e(d["ouverture"])}</p>')
    bloc("Ce que le prospect demande", tab(["Sujet", "Ce qui est écrit dans ses emails"], d["demande"], [18, 82]))
    bloc("L'entreprise", tab(["Point", "À retenir"], d["entreprise"], [18, 82]))
    li = [[cle] + [c["tableau"][cle] for c in cs] for cle in cs[0]["tableau"]]
    li.append(["Il rapporte"] + [{"texte": c["rapporte"], "couleur": "bleu"} for c in cs])
    bloc("Les types de clients", tab(["Client"] + [c["nom"] for c in cs], li, [15] + [85 / k] * k))
    a = d["angles"]
    bloc("Par où commencer", tab([""] + a["noms"], a["lignes"], [16] + [84 / len(a["noms"])] * len(a["noms"])) + f'<p>{e(a["note"])}</p>')
    q = f'<p>Sur {sum(n.values())} questions, le site répond à {n["oui"]}, en partie à {n["partie"]}, et {n["non"]} n\'ont pas de réponse vue.</p>'
    for c in cs:
        q += f'<h3>{e(c["nom_long"])}</h3>' + tab(["Question", "Réponse", "Où"], [[x["question"], {"texte": REP[x["reponse"]][0], "couleur": {"oui": "vert", "partie": "orange", "non": "rouge"}[x["reponse"]]}, x["ou"] or "Sur aucune page lue"] for x in c["questions_ia"]], [56, 14, 30])
    bloc("Ce que les clients peuvent demander à ChatGPT", q)
    li = []
    for b in d["questions_call"]:
        for i, x in enumerate(b["questions"]):
            li.append([b["sujet"] if i == 0 else "", {"texte": x, "couleur": "jaune"} if i == 0 and b.get("court") else x])
    bloc("Les questions à poser", "<p>En jaune : à poser en premier.</p>" + tab(["Sujet", "Question"], li, [18, 82]))
    t = d["travailler"]
    bloc("Les façons de travailler", tab([""] + t["noms"], t["lignes"], [16] + [84 / len(t["noms"])] * len(t["noms"])))
    bloc("En cas d'hésitation", tab(["Le prospect dit", "Tu réponds"], d["objections"], [28, 72]))
    bloc("Pour conclure", f'<p class="dis">{e(d["conclusion"])}</p>')
    bloc("À savoir", tab(["Point", "Détail"], d["a_savoir"], [18, 82]))
    return page("PRIVÉ : document complet " + d["prospect"], CSS + CSS_DOC, "".join(o))


def controle(d):
    assert d.get("auteur"), "champ « auteur » manquant"
    for c in d["clients"]:
        assert c["tableau"].keys() == d["clients"][0]["tableau"].keys(), f'lignes différentes : {c["nom"]}'
        for q in c["questions_ia"]:
            assert q["reponse"] in REP, q
            assert q["reponse"] == "non" or q["ou"], f'preuve manquante : {q["question"]}'


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    d = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
    controle(d)
    out = pathlib.Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    for nom, h in ((f'document-complet-{d["slug"]}-prive.html', complet(d)), (f'fiche-call-{d["slug"]}-prive.html', fiche(d, True)), (f'pre-audit-{d["slug"]}.html', fiche(d, False))):
        (out / nom).write_text(h, encoding="utf-8"); print(out / nom)
