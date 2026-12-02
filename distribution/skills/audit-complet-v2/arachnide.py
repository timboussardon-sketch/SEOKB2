# -*- coding: utf-8 -*-
"""Arachnide SEO Spider (outil facultatif, dossier donné par ARACHNIDE_DIR) dans l'audit : synthèse courte et blocs pour les onglets.

usage :
  python3 arachnide.py digest <dossier-données>      # lit <dossier>/arachnide/*.json, écrit <dossier>/synthese-arachnide.txt
  from arachnide import blocs ; B = blocs(dossier)    # B['indexation'], B['liens'], B['vitesse'], B['donnees'], B['fiche'] : HTML prêt pour vues.py

Deux fichiers attendus dans <dossier>/arachnide/ : liste-*.json (mode liste, les pages relevées une à une)
et crawl-*.json (crawl libre plafonné : profondeur, liens entrants, Link Score). L'un des deux suffit.

Ce qu'on reprend d'Arachnide, vérifié sur un site de 202 pages le 21/10/2026 contre notre relevé (statuts, titles,
canonicals identiques sur 201 des 202 pages, la 202e étant une redirection rapportée par Arachnide et suivie par nous) : statuts et redirections, noindex, canonicalisées, absentes du sitemap,
liens entrants et Link Score, pages sans lien de contenu, poids du HTML, images lourdes ou sans dimensions,
JSON-LD absent ou en erreur, accès des robots IA, llms.txt.
Ce qu'on ne reprend jamais : le score de santé, « cannibalisation », « ratio texte faible », « alt vide »,
« title identique au H1 », et « quasi-doublons » : sur deux pages de département données à 100 % identiques,
35 % des mots distincts étaient communs. Un doublon se vérifie à la main, page contre page.
"""
import json, glob, sys, pathlib, html as H


def _charge(dossier):
    d = pathlib.Path(dossier) / "arachnide"
    out = {}
    for k in ("liste", "crawl"):
        f = sorted(glob.glob(str(d / f"{k}-*.json")))
        if f:
            out[k] = json.load(open(f[-1], encoding="utf-8"))
    if not out:
        raise SystemExit(f"aucun fichier liste-*.json ou crawl-*.json dans {d}")
    return out


def _issue(J, id_):
    for i in J.get("issues", []):
        if i["id"] == id_:
            return [(x["url"], x.get("detail", "")) if isinstance(x, dict) else (x, "") for x in (i.get("urls") or i.get("items") or [])]
    return []


def _ko(b):
    return f"{round(b / 1024):,}".replace(",", " ") + " Ko" if b < 1024 * 1024 else f"{b / 1024 / 1024:.1f}".replace(".", ",") + " Mo"


def _p(u, J):
    o = J["meta"].get("origin") or ""
    return u[len(o):] if o and u.startswith(o) else u


def releve(dossier):
    """Les faits, en dict ; sert au digest et aux blocs."""
    S = _charge(dossier)
    L, C = S.get("liste") or S.get("crawl"), S.get("crawl") or S.get("liste")
    pages = L["pages"]
    html = [p for p in pages if p.get("isHtml") and p.get("status") == 200]
    r = {"n_liste": len(pages), "n_crawl": len(C["pages"]), "mode": [k for k in S]}
    r["statuts"] = {}
    for p in pages:
        r["statuts"][str(p.get("status"))] = r["statuts"].get(str(p.get("status")), 0) + 1
    r["redirections"] = [(p["url"], p.get("redirectUrl")) for p in pages if p.get("redirectUrl")]
    r["noindex"] = [u for u, _ in _issue(C, "noindex")]
    r["canonicalisees"] = [(p["url"], p.get("canonical")) for p in C["pages"] if p.get("canonical") and p["canonical"].rstrip("/") != p["url"].rstrip("/") and p.get("status") == 200]
    r["hors_sitemap"] = [u for u, _ in _issue(C, "not-in-sitemap")]
    r["sans_lien_contenu"] = [u for u, _ in _issue(C, "no-content-inlinks")]
    r["un_seul_lien"] = [u for u, _ in _issue(C, "one-inlink")]
    r["orphelines"] = [u for u, _ in _issue(C, "orphan")]
    cp = [p for p in C["pages"] if p.get("isHtml") and p.get("status") == 200]
    r["link_score"] = sorted(((p["url"], p.get("linkScore") or 0, p.get("uniqueInlinks") or 0, p.get("contentInlinks") or 0, p.get("depth")) for p in cp), key=lambda x: (-x[1], x[0]))
    r["html_lourd"] = sorted(((p["url"], p.get("size") or 0) for p in html if (p.get("size") or 0) > 500 * 1024), key=lambda x: -x[1])
    imgs = L.get("images") or C.get("images") or []
    r["images_lourdes"] = sorted(((i["src"], i.get("size") or 0, i.get("pages") or 0) for i in imgs if (i.get("size") or 0) > 150 * 1024), key=lambda x: -x[1])
    r["images_sans_alt"] = sum(1 for i in imgs if i.get("missingAlt"))
    r["pages_img_sans_dimensions"] = [u for u, _ in _issue(L, "img-dimensions")]
    r["schema_absent"] = [u for u, _ in _issue(C, "schema-missing")]
    r["schema_invalide"] = [(u, d) for u, d in _issue(C, "schema-invalid")]
    r["hreflang"] = [(u, d) for k in ("hreflang-invalid", "hreflang-return", "hreflang-self", "hreflang-xdefault", "hreflang-target-error") for u, d in _issue(C, k)]
    m = C["meta"]
    r["robots_ia"] = m.get("botAccess") or []
    r["llms"] = m.get("llmsTxt")
    r["sitemap_urls"] = m.get("sitemapUrlCount")
    r["origin"] = m.get("origin", "")
    r["dates"] = (L["meta"].get("startedAt", "")[:10], C["meta"].get("startedAt", "")[:10])
    return r


def digest(dossier):
    r = releve(dossier)
    o = r["origin"]
    L = [f"# Arachnide : {o} ({r['dates'][0]}), {r['n_liste']} pages en liste, {r['n_crawl']} en crawl libre",
         f"statuts : {r['statuts']}", f"redirections internes : {len(r['redirections'])} {r['redirections'][:5]}",
         f"noindex : {len(r['noindex'])} {r['noindex'][:5]}", f"canonicalisées vers une autre adresse : {len(r['canonicalisees'])} {r['canonicalisees'][:5]}",
         f"indexables absentes du sitemap : {len(r['hors_sitemap'])} {r['hors_sitemap'][:8]}",
         f"sans lien dans un contenu : {len(r['sans_lien_contenu'])} {r['sans_lien_contenu'][:6]} ; un seul lien entrant : {r['un_seul_lien'][:6]} ; orphelines : {len(r['orphelines'])}",
         "Link Score (PageRank interne sur les pages du crawl libre, 100 = la plus liée) : " + str([(u.replace(o, ""), s, e) for u, s, e, _, _ in r["link_score"][:10]]),
         "   les moins liées : " + str([(u.replace(o, ""), s, e) for u, s, e, _, _ in r["link_score"][-8:]]),
         f"HTML > 500 Ko : {len(r['html_lourd'])} pages ; les plus lourdes : {[(u.replace(o, ''), _ko(b)) for u, b in r['html_lourd'][:5]]}",
         f"images > 150 Ko : {len(r['images_lourdes'])} ; les plus lourdes : {[(s[-70:], _ko(b), n) for s, b, n in r['images_lourdes'][:6]]} ; images sans alt : {r['images_sans_alt']} ; pages avec images sans dimensions : {len(r['pages_img_sans_dimensions'])}",
         f"JSON-LD absent : {r['schema_absent']} ; en erreur : {r['schema_invalide'][:5]}", f"hreflang : {r['hreflang'][:6] or 'aucun défaut, ou aucun hreflang'}",
         f"robots IA : {[(b['bot'], 'ok' if b.get('allowed') else 'bloqué') for b in r['robots_ia']]} ; llms.txt : {r['llms'] or 'absent'}", f"sitemap : {r['sitemap_urls']} adresses"]
    pathlib.Path(dossier, "synthese-arachnide.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
    return "\n".join(L)


def _t(tetes, lignes):
    return '<div class="tablewrap"><table><thead><tr>' + "".join(f"<th>{t}</th>" for t in tetes) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in l) + "</tr>" for l in lignes) + "</tbody></table></div>"


def _c(u, o):
    return f"<code>{H.escape(u.replace(o, '') or '/')}</code>"


def blocs(dossier, n_score=8):
    """HTML par onglet. Chaque bloc dit d'où vient la mesure ; les phrases d'interprétation restent au rédacteur."""
    r = releve(dossier); o = r["origin"]; B = {}
    lig = [[_c(u, o), "interdite à Google (noindex)"] for u in r["noindex"]]
    lig += [[_c(u, o), f"renvoie Google vers {_c(c, o)}"] for u, c in r["canonicalisees"]]
    lig += [[_c(u, o), "indexable, absente du sitemap"] for u in r["hors_sitemap"]]
    lig += [[_c(u, o), f"redirigée vers {_c(c, o)}"] for u, c in r["redirections"]]
    B["indexation"] = (_t(["Adresse", "Constat du crawl"], lig) if lig else "<p>Aucune page interdite, redirigée ou absente du sitemap parmi les pages parcourues.</p>") + \
        f'<p class="note">Crawl libre de {r["n_crawl"]} pages depuis l\'accueil ({r["dates"][1]}), en suivant les liens, sans exécuter le JavaScript.</p>'
    ls = r["link_score"]
    B["liens"] = _t(["Page", "Poids dans le maillage, sur 100", "Pages qui la lient", "Liens depuis un contenu", "Clics depuis l'accueil"],
                    [[_c(u, o), s, e, c, d] for u, s, e, c, d in ls[:n_score]] + ([["…", "", "", "", ""]] if len(ls) > 2 * n_score else []) + [[_c(u, o), s, e, c, d] for u, s, e, c, d in ls[-n_score:]]) + \
        (("<p>Pages liées seulement par le menu ou le pied de page, jamais depuis un texte : " + ", ".join(_c(u, o) for u in r["sans_lien_contenu"]) + ".</p>") if r["sans_lien_contenu"] else "") + \
        (("<p>Une seule page les lie : " + ", ".join(_c(u, o) for u in r["un_seul_lien"]) + ".</p>") if r["un_seul_lien"] else "") + \
        f'<p class="note">Le poids est un PageRank interne calculé sur les {r["n_crawl"]} pages du crawl libre, pas sur tout le site : il classe ces pages entre elles.</p>'
    B["vitesse"] = _t(["Page", "Poids du HTML"], [[_c(u, o), _ko(b)] for u, b in r["html_lourd"][:6]]) + \
        (f"<p>{len(r['html_lourd'])} pages sur {r['n_liste']} dépassent 500 Ko de HTML.</p>" if r["html_lourd"] else "<p>Aucune page ne dépasse 500 Ko de HTML.</p>") + \
        (_t(["Image", "Poids", "Pages qui l'affichent"], [[f"<code>{H.escape(s.split('/')[-1][:60])}</code>", _ko(b), n] for s, b, n in r["images_lourdes"][:6]]) if r["images_lourdes"] else "<p>Aucune image au-dessus de 150 Ko.</p>") + \
        (f"<p>Images sans largeur ni hauteur déclarées, ce qui fait bouger la page pendant le chargement : sur {len(r['pages_img_sans_dimensions'])} pages.</p>" if r["pages_img_sans_dimensions"] else "")
    B["donnees"] = ("<p>Pages sans aucun JSON-LD : " + ", ".join(_c(u, o) for u in r["schema_absent"]) + ".</p>" if r["schema_absent"] else "<p>Toutes les pages parcourues portent un JSON-LD.</p>") + \
        (_t(["Page", "Erreur"], [[_c(u, o), H.escape(str(d))] for u, d in r["schema_invalide"][:8]]) if r["schema_invalide"] else "")
    bots = r["robots_ia"]
    B["fiche"] = _t(["Robot", "Accès au site"], [[H.escape(b["bot"]), "autorisé" if b.get("allowed") else "bloqué par robots.txt"] for b in bots]) + \
        (f"<p>Un fichier llms.txt est en place ({_ko(r['llms']['size'])}).</p>" if isinstance(r["llms"], dict) else "<p>Pas de fichier llms.txt.</p>")
    return B


if __name__ == "__main__" and sys.argv[1:2] == ["digest"]:
    print(digest(sys.argv[2]))
