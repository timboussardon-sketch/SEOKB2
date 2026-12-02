import sys,re,html,subprocess,os
D=sys.argv[1]; os.chdir(D); os.makedirs("html",exist_ok=True)
UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0 Safari/537.36"
for u in [l.strip() for l in open("pages5.txt") if l.strip()]:
    b=subprocess.run(["curl","-sL","-A",UA,"-m","30",u],capture_output=True,text=True).stdout
    open("html/"+re.sub(r"[^a-z0-9]+","-",u.lower()).strip("-")+".html","w").write(b)
    main=re.search(r"<main[^>]*>(.*?)</main>",b,re.S|re.I); body=main.group(1) if main else b
    body=re.sub(r"<(script|style|nav|footer|header|noscript)[^>]*>.*?</\1>","",body,flags=re.S|re.I)
    t=re.sub(r"</(p|li|h[1-6]|div|td|tr|section|article)>","\n",body,flags=re.I); t=re.sub(r"<[^>]+>"," ",t); t=html.unescape(t)
    lines=[re.sub(r"\s+"," ",l).strip() for l in t.split("\n")]; lines=[l for l in lines if len(l)>25]
    seen=set(); lines=[l for l in lines if not (l in seen or seen.add(l))]
    chiffres=[l for l in lines if re.search(r"\d",l)][:18]
    ctas=re.findall(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*class="[^"]*(?:btn|button|cta)[^"]*"[^>]*>(.*?)</a>',b,re.S|re.I)
    ctas=[(h[:50],re.sub(r"<[^>]+>","",x).strip()[:40]) for h,x in ctas][:8]
    prix=[l for l in lines if re.search(r"(€|euro|tarif|prix|devis|gratuit)",l,re.I)][:6]
    print(f"\n#### {u}  ({len(' '.join(lines).split())} mots)")
    print("PREMIÈRES LIGNES:", " | ".join(lines[:6])[:700])
    print("CHIFFRES/AFFIRMATIONS:"); [print("  -",c[:180]) for c in chiffres]
    print("PRIX/DEVIS:"); [print("  -",c[:160]) for c in prix]
    print("CTA:",ctas)
