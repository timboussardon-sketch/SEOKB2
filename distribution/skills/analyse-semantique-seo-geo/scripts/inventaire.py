"""Inventaire local des pièces candidates du client, sans envoi et sans validation implicite."""
import re,sys,json,hashlib
from pathlib import Path
from urllib.parse import urljoin,urlsplit
from html.parser import HTMLParser
class Links(HTMLParser):
    def __init__(self,url):
        super().__init__(); self.url=url; self.href=None; self.edges=[]
    def handle_starttag(self,tag,attrs):
        if tag=='a':
            self.href=dict(attrs).get('href'); self.parts=[]
    def handle_data(self,s):
        if self.href: self.parts.append(s)
    def handle_endtag(self,tag):
        if tag=='a' and self.href:
            u=urljoin(self.url,self.href).split('#')[0]
            if urlsplit(u).netloc==urlsplit(self.url).netloc and u!=self.url:
                self.edges.append(dict(source=self.url,target=u,anchor=' '.join(' '.join(self.parts).split())))
            self.href=None
def scan(root,site,html_dir=None):
    files=[]; edges=[]; pages=set()
    patterns={'GSC':'gsc|search.console|baseline|queries','Offres, ICP et conversion':'gtm|commercial|offre|persona|icp|cadrage|clientele|parcours','Questions et mots-clés':'keyword|question|geo|recherche|cluster|requ.te|mot.cl|cosinus','Pages et crawl':'crawl|page|url|html|sitemap|maillage|architecture','SERP':'serp|top.10','Mandat et zones':'perimetre|zone|diagnostic|recap|strat.gie|local'}
    for f in sorted(root.rglob('*')):
        if f.is_symlink() or not f.is_file() or not f.resolve().is_relative_to(root):continue
        rel=f.relative_to(root)
        if any(i in ('.git','.seokb','.claude','.agents','.codex','Base SEO','.obsidian','node_modules','.venv','__pycache__','livraison') for i in rel.parts):continue
        if f.suffix.lower() not in ('.json','.csv','.tsv','.xlsx','.html','.md','.txt','.pdf','.docx'):continue
        tags=[k for k,v in patterns.items() if re.search(v,str(rel),re.I)]
        if tags or rel.parts[0]=='raw':
            with f.open('rb') as handle:
                files.append(dict(path=str(rel),topics=tags,sha256=hashlib.file_digest(handle,'sha256').hexdigest(),status='À qualifier'))
        if html_dir and f.parent==html_dir and f.suffix=='.html':
            url=urljoin(site,'/' if f.stem in ('home','index') else '/'+f.stem+'/')
            parser=Links(url); parser.feed(f.read_text(errors='replace'));pages.add(url)
            edges.extend(dict(e,file=str(rel)) for e in parser.edges)
    return dict(files=files,pages=sorted(pages),links=edges,without_inbound_in_sample=sorted(pages-{e['target'] for e in edges}),limit='Échantillon local. Sans crawl complet, aucune page orpheline confirmée.')
if __name__=='__main__':
    root,site,out,*rest=sys.argv[1:]
    result=scan(Path(root).resolve(),site,Path(rest[0]).resolve() if rest else None)
    Path(out).write_text(json.dumps(result,ensure_ascii=False,indent=1))
    print(len(result['files']),len(result['pages']),len(result['links']))
