import json, re, subprocess, sys, html
from pathlib import Path
urls=[u.strip() for u in open(sys.argv[1]) if u.strip()]
out=[]
for u in urls:
    r=subprocess.run(["curl","-sL","-A","Mozilla/5.0 (Macintosh)","-w","\n__META__%{http_code}|%{url_effective}|%{num_redirects}|%{time_starttransfer}","--max-time","30",u],capture_output=True,text=True)
    body,_,meta=r.stdout.rpartition("\n__META__")
    code,eff,nred,ttfb=meta.split("|") if meta else ("ERR",u,"0","0")
    hdr=subprocess.run(["curl","-sIL","-A","Mozilla/5.0","--max-time","20",u],capture_output=True,text=True).stdout
    xrobots=re.findall(r"(?i)^x-robots-tag:\s*(.+)$",hdr,re.M)
    def g(p,flags=re.I|re.S):
        m=re.search(p,body,flags); return html.unescape(m.group(1).strip()) if m else None
    title=g(r"<title[^>]*>(.*?)</title>")
    desc=g(r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']*)["\']') or g(r'<meta[^>]+content=["\']([^"\']*)["\'][^>]+name=["\']description["\']')
    robots=g(r'<meta[^>]+name=["\']robots["\'][^>]+content=["\']([^"\']*)["\']')
    canon=g(r'<link[^>]+rel=["\']canonical["\'][^>]+href=["\']([^"\']*)["\']') or g(r'<link[^>]+href=["\']([^"\']*)["\'][^>]+rel=["\']canonical["\']')
    hn=[(int(l),re.sub(r"<[^>]+>","",t).strip()) for l,t in re.findall(r"<h([1-6])[^>]*>(.*?)</h\1>",body,re.I|re.S)]
    ld=[]
    for blk in re.findall(r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',body,re.I|re.S):
        try: ld.append(json.loads(blk))
        except Exception as e: ld.append({"_erreur":str(e)[:80]})
    main=re.search(r"<main[^>]*>(.*?)</main>",body,re.I|re.S) or re.search(r"<body[^>]*>(.*?)</body>",body,re.I|re.S)
    txt=re.sub(r"<(script|style|nav|footer|header)[^>]*>.*?</\1>","",main.group(1) if main else body,flags=re.I|re.S)
    txt=re.sub(r"<[^>]+>"," ",txt); words=len(re.findall(r"\w+",txt))
    out.append({"url":u,"code":code,"final":eff,"redirects":int(nred),"ttfb_s":float(ttfb or 0),"bytes":len(body),"title":title,"meta":desc,"robots":robots,"x_robots":xrobots,"canonical":canon,"hn":hn,"jsonld_types":[ (d.get("@type") if isinstance(d,dict) else "?") for d in ld],"jsonld":ld,"words_main":words,"hreflang":len(re.findall(r'hreflang=',body))})
    print(u,code,nred,title and title[:50],file=sys.stderr)
json.dump(out,open(sys.argv[2],"w"),ensure_ascii=False,indent=1)
