# -*- coding: utf-8 -*-
"""Tableau « D'où vient le temps, page par page » (règle 16 du skill) depuis lh/ et psi/ d'un dossier.
Usage : python3 lcp_table.py <site>  → écrit <site>/lcp_table.html et affiche un résumé des trois mesures serveur."""
import json, glob, os, sys, hashlib, html

def ms(v): return "0" if not v else f"{round(v):,}".replace(",", " ") + " ms"
def s_(v): return f"{v/1000:.2f}".replace(".", ",") + " s"

def build(site):
    pages = [l.strip() for l in open(os.path.join(site, "pages5.txt")) if l.strip()]
    host = pages[0].split("/")[2]
    rows, ttfb_lh, srt, ttfb_psi = [], [], [], []
    for u in pages:
        h = hashlib.md5(u.encode()).hexdigest()
        f = os.path.join(site, f"lh/{h}.json")
        if not os.path.exists(f): continue
        d = json.load(open(f)); a = d["audits"]
        path = u.replace(f"https://{host}", "") or "/"
        lcp = a["largest-contentful-paint"]["numericValue"]
        srt.append(a["server-response-time"]["numericValue"])
        ph, node = {}, ""
        det = a.get("lcp-breakdown-insight", {}).get("details", {})
        try:
            for it in det["items"]:
                for row in it.get("items", []):
                    k = row.get("phase") or row.get("label"); v = row.get("duration") or row.get("timing") or 0
                    if k: ph[k] = v
        except Exception: pass
        sdet = json.dumps(det, ensure_ascii=False)
        i = sdet.find('"nodeLabel"')
        if i >= 0:
            j = sdet.find('"', i + 13); k = sdet.find('"', j + 1)
            node = sdet[j + 1:k]
        snip = ""
        i = sdet.find('"snippet"')
        if i >= 0:
            j = sdet.find('"', i + 10); k = sdet.find('"', j + 1); snip = sdet[j + 1:k]
        tag = snip.split()[0].lstrip("<").rstrip(">") if snip else ""
        el = {"h1": "H1", "p": "paragraphe", "img": "image", "span": "texte", "div": "bloc", "h2": "H2", "a": "lien", "picture": "image"}.get(tag.lower(), tag or "élément")
        if node: el += " « " + html.escape(node[:38].replace("\\u2026", "…")) + ("… »" if len(node) > 38 else " »")
        t = ph.get("Time to first byte", 0); ttfb_lh.append(t)
        rows.append(f'<tr><td class="mono">{path}</td><td>{el}</td><td class="num">{ms(t)}</td><td class="num">{ms(ph.get("Resource load delay", 0))}</td><td class="num">{ms(ph.get("Resource load duration", 0))}</td><td class="num">{ms(ph.get("Element render delay", 0))}</td><td class="num">{s_(lcp)}</td></tr>')
        fp = os.path.join(site, f"psi/{h}-mobile.json")
        if os.path.exists(fp):
            try:
                pa = json.load(open(fp))["lighthouseResult"]["audits"]; ttfb_psi.append(pa["server-response-time"]["numericValue"])
            except Exception: pass
    table = ('<div class="tablewrap"><table>\n<thead><tr><th>Page</th><th>Élément principal</th><th class="num">Premier octet</th><th class="num">Délai de chargement</th><th class="num">Durée de chargement</th><th class="num">Attente du rendu</th><th class="num">Affichage</th></tr></thead>\n<tbody>\n'
             + "\n".join(rows) + '\n</tbody></table></div>')
    rng = lambda l: (ms(min(l)) + " à " + ms(max(l))) if l else "n. d."
    resume = dict(premier_octet=rng(ttfb_lh), traitement=rng(srt), google=rng(ttfb_psi))
    open(os.path.join(site, "lcp_table.html"), "w", encoding="utf-8").write(table)
    return table, resume

if __name__ == "__main__":
    t, r = build(sys.argv[1]); print(r); print(t)
