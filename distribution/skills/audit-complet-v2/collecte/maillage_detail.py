import json,collections,re,sys,os
D=sys.argv[1]; os.chdir(D)
def norm(u): return re.sub(r"^https?://(www\.)?","",u).rstrip("/")
L=json.load(open("maillage/graph.json")); L=L if isinstance(L,list) else L.get("links")
idx=json.load(open("maillage/index.json")); allp={norm(p.get("url") or p.get("u")) for p in (idx if isinstance(idx,list) else idx.get("pages",[]))}
ed=[l for l in L if l.get("in_body") and not l.get("sitewide")]
print("pages",len(allp),"liens",len(L),"éditoriaux",len(ed),"gabarit/sitewide",sum(1 for l in L if l.get("sitewide")),"menu(non in_body)",sum(1 for l in L if not l.get("in_body")))
cin=collections.Counter(norm(l["target"]) for l in ed); src=collections.defaultdict(set); cout=collections.Counter(norm(l["source"]) for l in ed)
for l in ed: src[norm(l["target"])].add(norm(l["source"]))
orph=sorted(u for u in allp if cin[u]==0); dead=sorted(u for u in allp if cout[u]==0)
print("orphelines",len(orph),orph[:20]); print("impasses",len(dead),dead[:15])
print("top entrants",[(u,c,len(src[u])) for u,c in cin.most_common(10)])
p5=[norm(l.strip()) for l in open("pages5.txt") if l.strip()]
for u in p5:
    an=collections.Counter((l.get("anchor") or "").strip()[:45] for l in ed if norm(l["target"])==u)
    outs=sorted({norm(l['target']) for l in ed if norm(l['source'])==u})
    print(f"\n{u}: entrants {cin[u]} depuis {len(src[u])} pages ; ancres {dict(an.most_common(4))}\n   sortants {cout[u]} → {outs[:10]}")
# cibles non crawlées (liens vers hors-site interne ou 404?)
ext=collections.Counter(norm(l["target"]) for l in L if norm(l["target"]) not in allp and norm(l["target"]).startswith(norm(list(allp)[0]).split("/")[0]))
print("\ncibles internes hors crawl (liens vers pages non lues) :",len(ext),ext.most_common(8))
