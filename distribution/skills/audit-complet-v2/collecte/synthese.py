
def _business_defaut(ici):
    """Module business commun : bibliothèque du coffre (.seokb/base) ou dépôt SEOKB2 (wiki/)."""
    from pathlib import Path as _P
    for parent in _P(ici).resolve().parents:
        for rel in ('.seokb/base/wiki/methodes/opportunites-business', 'wiki/methodes/opportunites-business'):
            if (parent / rel / 'valider.py').is_file():
                return str(parent / rel)
    raise RuntimeError('Module opportunites-business introuvable : définir SEO_BUSINESS_ROOT.')

import json,sys,os,re,collections
from urllib.parse import urlsplit
D=sys.argv[1]; os.chdir(D)
def norm(u): return re.sub(r"^https?://(www\.)?","",u or "").rstrip("/")
pages=json.load(open("crawl-initial.json"))
sm=[l.strip() for l in open("sitemap-urls.txt") if l.strip()]
smn={norm(u) for u in sm}
p5=[l.strip() for l in open("pages5.txt") if l.strip()]
print("== RELEVÉ", len(pages), "pages ; sitemap", len(sm))
codes=collections.Counter(p["code"] for p in pages); print("codes:",dict(codes))
red=[p for p in pages if p["redirects"]>0]; print("redirigées:",len(red), [(norm(p["url"]),"→",p["final"]) for p in red][:8])
noidx=[p for p in pages if (p["robots"] and "noindex" in p["robots"].lower()) or any("noindex" in x.lower() for x in p["x_robots"])]; print("noindex:",[norm(p["url"]) for p in noidx])
canmis=[(norm(p["url"]),p["canonical"]) for p in pages if p["code"]=="200" and p["canonical"] and norm(p["canonical"])!=norm(p["final"])]; print("canonical ≠ url:",len(canmis),canmis[:8])
nocan=[norm(p["url"]) for p in pages if p["code"]=="200" and not p["canonical"]]; print("sans canonical:",len(nocan),nocan[:6])
tit=collections.Counter(p["title"] for p in pages if p["code"]=="200"); print("titles dupliqués:",[(t,c) for t,c in tit.items() if c>1][:6])
notit=[norm(p["url"]) for p in pages if p["code"]=="200" and not p["title"]]; print("sans title:",notit[:6])
nodesc=[norm(p["url"]) for p in pages if p["code"]=="200" and not p["meta"]]; print("sans meta desc:",len(nodesc),nodesc[:6])
h1=collections.Counter(sum(1 for l,t in p["hn"] if l==1) for p in pages if p["code"]=="200"); print("nb H1 par page:",dict(h1))
h1dup=collections.Counter(t for p in pages if p["code"]=="200" for l,t in p["hn"] if l==1); print("H1 dupliqués:",[(t[:50],c) for t,c in h1dup.items() if c>1][:6])
def saut(hn):
    prev=0;s=[]
    for l,t in hn:
        if prev and l>prev+1: s.append(f"H{prev}→H{l}")
        prev=l
    return s
sauts=[(norm(p["url"]),saut(p["hn"])) for p in pages if p["code"]=="200" and saut(p["hn"])]; print("sauts de niveau:",len(sauts),sauts[:5])
mots=sorted([(p["words_main"],norm(p["url"])) for p in pages if p["code"]=="200"]); print("mots (min 8):",mots[:8]); print("mots (max 3):",mots[-3:])
ld=collections.Counter(); lderr=[]
for p in pages:
    for d in p["jsonld"]:
        if isinstance(d,dict) and "_erreur" in d: lderr.append(norm(p["url"]))
        elif isinstance(d,dict):
            g=d.get("@graph")
            if g: [ld.update([x.get("@type") if isinstance(x.get("@type"),str) else str(x.get("@type"))]) for x in g if isinstance(x,dict)]
            else: ld.update([d.get("@type") if isinstance(d.get("@type"),str) else str(d.get("@type"))])
print("jsonld types:",dict(ld),"erreurs:",lderr[:5]); print("pages sans jsonld:",sum(1 for p in pages if p["code"]=="200" and not p["jsonld"]))
hreflang=[norm(p["url"]) for p in pages if p.get("hreflang")]; print("pages avec hreflang:",len(hreflang))
ttfb=sorted(p["ttfb_s"] for p in pages if p["code"]=="200"); print("ttfb médian (curl depuis ce poste, indicatif):",round(ttfb[len(ttfb)//2],2) if ttfb else None)
# hors sitemap
hs=[l.strip() for l in open("hors-sitemap.txt") if l.strip()]; print("hors sitemap:",len(hs),hs[:12])
# maillage
gr=json.load(open("maillage/graph.json")); idx=json.load(open("maillage/index.json"))
links=gr if isinstance(gr,list) else gr.get("links") or gr.get("edges") or gr
print("graph keys sample:", (links[0].keys() if links else None))
inb=[l for l in links if l.get("in_body")]
cnt_in=collections.Counter(norm(l.get("to") or l.get("target")) for l in inb)
src_in=collections.defaultdict(set); anc=collections.defaultdict(collections.Counter)
for l in inb:
    t=norm(l.get("to") or l.get("target")); src_in[t].add(norm(l.get("from") or l.get("source"))); anc[t][(l.get("anchor") or l.get("text") or "")[:40]]+=1
cnt_out=collections.Counter(norm(l.get("from") or l.get("source")) for l in inb)
nav=collections.Counter(norm(l.get("to") or l.get("target")) for l in links if not l.get("in_body"))
allp={norm(p.get("url") or p.get("u")) for p in (idx if isinstance(idx,list) else idx.get("pages",[]))}
print("liens total",len(links),"in_body",len(inb),"pages crawlées",len(allp))
orph=[u for u in allp if cnt_in[u]==0]; dead=[u for u in allp if cnt_out[u]==0]
print("orphelines (0 lien texte entrant):",len(orph),sorted(orph)[:15]); print("impasses (0 lien texte sortant):",len(dead),sorted(dead)[:10])
print("== 5 PAGES")
for u in p5:
    n=norm(u); p=next((x for x in pages if norm(x["url"])==n),None)
    print(f"\n{n}\n  code {p['code'] if p else '?'} title={p['title'] if p else None}\n  meta={p['meta'][:150] if p and p['meta'] else None}\n  canonical={p['canonical'] if p else None} mots={p['words_main'] if p else None}\n  hn={[(l,t[:45]) for l,t in p['hn']][:14] if p else None}\n  jsonld={p['jsonld_types'] if p else None}\n  liens texte entrants={cnt_in[n]} depuis {len(src_in[n])} pages ; ancres={dict(anc[n].most_common(4))} ; menu={nav[n]} ; sortants texte={cnt_out[n]}")
print("\n== top pages par liens texte entrants:",cnt_in.most_common(8))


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
