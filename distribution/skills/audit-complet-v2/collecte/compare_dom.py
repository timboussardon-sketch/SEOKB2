import re,html,hashlib,os,sys
D=sys.argv[1]; os.chdir(D)
def main_text(b):
    m=re.search(r"<main[^>]*>(.*?)</main>",b,re.S|re.I); body=m.group(1) if m else (re.search(r"<body[^>]*>(.*?)</body>",b,re.S|re.I) or re.search(r"(.*)",b,re.S)).group(1)
    body=re.sub(r"<(script|style|nav|footer|header|noscript|svg)[^>]*>.*?</\1>","",body,flags=re.S|re.I)
    t=html.unescape(re.sub(r"<[^>]+>"," ",body)); return re.sub(r"\s+"," ",t).strip()
def links(b):
    m=re.search(r"<main[^>]*>(.*?)</main>",b,re.S|re.I); body=m.group(1) if m else b
    body=re.sub(r"<(nav|footer|header)[^>]*>.*?</\1>","",body,flags=re.S|re.I)
    return sorted({re.sub(r"[?#].*$","",h).rstrip("/") for h in re.findall(r'<a[^>]+href=["\']([^"\'#][^"\']*)',body,re.I) if not h.startswith(("mailto","tel","javascript"))})
def meta(b):
    t=re.search(r"<title[^>]*>(.*?)</title>",b,re.S|re.I); c=re.search(r'rel=["\']canonical["\'][^>]*href=["\']([^"\']+)',b) or re.search(r'href=["\']([^"\']+)["\'][^>]*rel=["\']canonical',b)
    r=re.search(r'name=["\']robots["\'][^>]*content=["\']([^"\']*)',b,re.I); h1=re.findall(r"<h1[^>]*>(.*?)</h1>",b,re.S|re.I)
    return (html.unescape(t.group(1).strip()) if t else None, c.group(1) if c else None, r.group(1) if r else None, len(h1))
for u in [l.strip() for l in open("pages5.txt") if l.strip()]:
    h=hashlib.md5(u.encode()).hexdigest(); f="html/"+re.sub(r"[^a-z0-9]+","-",u.lower()).strip("-")+".html"
    try: ini=open(f,encoding="utf-8",errors="ignore").read(); dom=open(f"dom/{h}.html",encoding="utf-8",errors="ignore").read()
    except Exception as e: print(u,"manque",e); continue
    if len(dom)<2000: print(u,"DOM vide/échec",len(dom)); continue
    ti,td=main_text(ini),main_text(dom); li,ld=links(ini),links(dom)
    wi,wd=len(ti.split()),len(td.split())
    si=set(ti.split()); sd=set(td.split()); jac=len(si&sd)/max(1,len(si|sd))
    print(f"{u}\n  mots initial {wi} / rendu {wd} ; recouvrement vocabulaire {jac:.2f}\n  liens texte initial {len(li)} / rendu {len(ld)} ; seulement rendu {sorted(set(ld)-set(li))[:5]} ; seulement initial {sorted(set(li)-set(ld))[:5]}\n  title/canonical/robots/H1 initial {meta(ini)}\n                              rendu {meta(dom)}")
