import json,sys,hashlib,os
D=sys.argv[1]; os.chdir(D)
for u in [l.strip() for l in open("pages5.txt") if l.strip()]:
    h=hashlib.md5(u.encode()).hexdigest()
    try: lh=json.load(open(f"lh/{h}.json"))
    except: print(u,"absent"); continue
    a=lh["audits"]; bd=a.get("lcp-breakdown-insight",{}).get("details",{}).get("items",[])
    sub={}; node=""
    for it in bd:
        if it.get("type")=="table": sub={r["subpart"]:round(r["duration"]) for r in it.get("items",[])}
        if it.get("type")=="node": node=it.get("snippet","")[:110] or it.get("nodeLabel","")[:80]
    disc=[(i.get("label") or i.get("subpart"),i.get("value")) for i in a.get("lcp-discovery-insight",{}).get("details",{}).get("items",[]) if isinstance(i,dict)][:4]
    rb=a.get("render-blocking-insight",{}); rbi=[(i.get("url","")[-55:],round(i.get("wastedMs",0))) for i in rb.get("details",{}).get("items",[])[:3]] if rb.get("details") else []
    imgd=a.get("image-delivery-insight",{}); imgs=[(i.get("url","")[-45:],round((i.get("totalBytes") or 0)/1024),round((i.get("wastedBytes") or 0)/1024)) for i in imgd.get("details",{}).get("items",[])[:3]] if imgd.get("details") else []
    tot=a.get("total-byte-weight",{}).get("numericValue",0)/1024; js=a.get("unused-javascript",{}).get("details",{}).get("overallSavingsBytes",0)/1024
    fonts=a.get("font-display-insight",{}).get("details",{}).get("items",[])
    print(f"\n{u}\n  LCP {a['largest-contentful-paint']['numericValue']/1000:.2f}s | {node}\n  sous-parties(ms) {sub} | découverte {disc}\n  bloquants {rbi}\n  images {imgs} | poids {tot:.0f} Ko | JS inutilisé {js:.0f} Ko | polices {len(fonts)}")
