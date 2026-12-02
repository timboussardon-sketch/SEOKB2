import json,sys,hashlib,os,glob
D=sys.argv[1]; os.chdir(D)
def md5(u): return hashlib.md5(u.encode()).hexdigest()
def g(d,*ks):
    for k in ks:
        d=d.get(k) if isinstance(d,dict) else None
        if d is None: return None
    return d
for u in [l.strip() for l in open("pages5.txt") if l.strip()]:
    h=md5(u); row={"url":u}
    try:
        lh=json.load(open(f"lh/{h}.json")); a=lh["audits"]
        row["lh"]={"score":round((g(lh,"categories","performance","score") or 0)*100),"lcp":a["largest-contentful-paint"]["numericValue"]/1000,"cls":a["cumulative-layout-shift"]["numericValue"],"tbt":a["total-blocking-time"]["numericValue"],"ttfb":a["server-response-time"]["numericValue"],"lcp_el":(g(a,"largest-contentful-paint-element","details","items") or [{}])[0].get("node",{}).get("snippet","")[:80] if g(a,"largest-contentful-paint-element","details","items") else "","redirects":a.get("redirects",{}).get("numericValue")}
    except Exception as e: row["lh"]=f"absent ({e})"
    for s in ("mobile","desktop"):
        try:
            p=json.load(open(f"psi/{h}-{s}.json"))
            le=p.get("loadingExperience",{}); oe=p.get("originLoadingExperience",{})
            def field(x): 
                m=x.get("metrics",{}); return {k:(m.get(k,{}).get("percentile")) for k in ("LARGEST_CONTENTFUL_PAINT_MS","INTERACTION_TO_NEXT_PAINT","CUMULATIVE_LAYOUT_SHIFT_SCORE")} | {"cat":x.get("overall_category"),"id":x.get("id")}
            lr=p.get("lighthouseResult",{}); a=lr.get("audits",{})
            row[f"psi_{s}"]={"page_field":field(le) if le.get("metrics") else None,"origin_field":field(oe) if oe.get("metrics") else None,"lab_score":round((g(lr,"categories","performance","score") or 0)*100) if lr else None,"lab_lcp":(a.get("largest-contentful-paint",{}).get("numericValue") or 0)/1000 if a else None,"error":p.get("error",{}).get("message")}
        except Exception as e: row[f"psi_{s}"]=f"absent ({e})"
    try: row["dom_octets"]=os.path.getsize(f"dom/{h}.html")
    except: row["dom_octets"]=None
    print(json.dumps(row,ensure_ascii=False))
