import argparse, csv, json, re, unicodedata, sys
from pathlib import Path
import numpy as np
from openpyxl import load_workbook

FIELDS = ['source','intent','url','action','proof','impressions','clicks']
def norm(t):
    return ' '.join(re.findall(r'[^\W_]+',unicodedata.normalize('NFKC',str(t)).casefold()))
def key(t):
    return ''.join(c for c in unicodedata.normalize('NFD',norm(t)) if not unicodedata.combining(c))
def check(ok,msg):
    if not ok: raise ValueError(msg)

def read(path,sheet=None,refit=False):
    p=Path(path)
    if p.suffix.lower()=='.json':
        data=json.loads(p.read_text('utf-8-sig'))
        return data if isinstance(data,dict) else {'rows':data}
    anchor=None
    if p.suffix.lower()=='.xlsx':
        w=load_workbook(p,data_only=True,read_only=True)
        if not sheet and {'Requêtes','Contenus','Vecteurs'}<=set(w.sheetnames):
            q,c,v=[w[s] for s in ('Requêtes','Contenus','Vecteurs')]
            rows=[]; vectors=[]
            cv=list(c.values)[7:]; vv=list(v.values)[7:]
            legacy=key(c['C7'].value)=='intention'
            fields=['intent','url','action','proof','source','impressions','clicks'] if legacy else FIELDS
            for i,row in enumerate(list(q.values)[7:]):
                if not any(row[1:3]): continue
                check(i<len(cv) and row[1]==cv[i][1],'Code Contenus décalé')
                rows.append(dict(zip(['id','text']+fields,[*row[1:3],*cv[i][2:9]])))
                if not refit:
                    check(i<len(vv) and row[1]==vv[i][1] and (key(v['C7'].value)=='norme' or not vv[i][2] or row[2]==vv[i][2]),'Vecteurs décalés ou texte modifié')
                    vectors.append(list(vv[i][3:]))
            return dict(rows=rows,vectors=vectors,model=v['B5'].value,anchor=q['B5'].value,notes=[q[f'B{i}'].value or '' for i in (3,4)])
        ws=w[sheet] if sheet else w.active
        table=list(ws.values)
    else:
        with p.open(encoding='utf-8-sig',newline='') as f:
            lines=f.read()
            sep='\t'
            if p.suffix.lower()!='.tsv':
                headers={'text','requete','requete ou question','top queries','mot cle','question','query'}
                def quality(sep):
                    for line in csv.reader(lines.splitlines(True),delimiter=sep):
                        if any(key(t) in headers for t in line):
                            return len(line)
                    return 0
                sep=max(',;\t',key=quality)
            table=list(csv.reader(lines.splitlines(True),delimiter=sep))
    aliases={'requete':'text','requete ou question':'text','top queries':'text','mot cle':'text','question':'text','query':'text','code':'id','intention':'intent','preuve':'proof','clics':'clicks','page':'url'}
    for i,line in enumerate(table):
        names=[aliases.get(key(t),key(t)) if t else '' for t in line]
        if 'text' in names:
            if i>=5 and len(table[4])>1: anchor=table[4][1]
            check(names.count('text')==1,'Choisir une seule colonne texte')
            rows=[]
            for j,r in enumerate(table[i+1:],i+2):
                if not any(v not in ('',None) for v in r): continue
                obj={k:v for k,v in zip(names,r) if k}
                check(obj.get('text'),f'Texte manquant ligne {j}')
                rows.append(obj)
            return dict(rows=rows,anchor=anchor)
    raise ValueError('En-tête de requête introuvable')

def options():
    p=argparse.ArgumentParser()
    p.add_argument('source'); p.add_argument('output',type=Path)
    for x in ('anchor','sheet','context','model','revision'): p.add_argument('--'+x)
    p.add_argument('--dim',type=int)
    for x in ('refit','full','large','snapshot','preview'): p.add_argument('--'+x,action='store_true')
    p.add_argument('--review',type=Path)
    p.add_argument('--architecture',action='store_true')
    p.add_argument('--title',default='Analyse sémantique')
    p.add_argument('--note',action='append')
    return p.parse_args()

def compute(a):
    data=read(a.source,a.sheet,a.refit)
    rows=[dict(text=r) if isinstance(r,str) else dict(r) for r in data['rows']]
    n=len(rows)
    check(n>=2,'Deux formulations nécessaires')
    if a.full and n>300 and not a.large: raise ValueError(f'{n*(n-1)//2} paires, au moins {8*n*n} octets pour la matrice dense. Estimer aussi les classeurs avant --large.')
    ids={str(r['id']) for r in rows if r.get('id') not in (None,'')}
    seen=set(); variants={}; seq=1
    for i,r in enumerate(rows):
        if r.get('id') in (None,''):
            while f'Q{seq:03d}' in ids: seq+=1
            r['id']=f'Q{seq:03d}'; seq+=1
        code=r['id']=str(r['id'])
        check(code.strip() and code.casefold() not in seen,f'Code vide ou répété ligne {i+1} : {code}')
        seen.add(code.casefold())
        check(isinstance(r.get('text'),str) and norm(r['text']),f'Texte invalide ligne {i+1}')
        variants.setdefault(norm(r['text']),[]).append(code)
        for k in ('clicks','impressions'):
            if isinstance(r.get(k),str) and r[k].isdigit(): r[k]=int(r[k])
    duplicates=[v for v in variants.values() if len(v)>1]
    if duplicates: print('Variantes conservées, à examiner',duplicates,file=sys.stderr)
    codes=[r['id'] for r in rows]; texts=[r['text'] for r in rows]
    anchor=a.anchor if a.anchor is not None else data.get('anchor')
    if anchor in (None,''): anchor=0
    if isinstance(anchor,int):
        check(0<=anchor<n,'Indice de référence invalide')
        anchor=codes[anchor]
    if anchor not in codes:
        check(texts.count(anchor)==1,'Référence inconnue ou ambiguë')
        anchor=codes[texts.index(anchor)]
    print('Référence',anchor,texts[codes.index(anchor)])
    if data.get('vectors') is not None and not a.refit:
        check(not any((a.model,a.dim,a.context,a.revision)),'Utiliser --refit pour changer de modèle')
        model=data['model']; x=np.asarray(data['vectors'],float)
        check('order' not in data or data['order']==[list(t) for t in zip(codes,texts)],'Ordre ou texte modifié, utiliser --refit')
    elif a.model:
        check(Path(a.model).is_dir() and a.revision and not (a.context or a.dim),'Modèle local et révision requis, sans dimension ni appui')
        from sentence_transformers import SentenceTransformer
        x=SentenceTransformer(a.model,local_files_only=True).encode(texts).astype(float)
        model=a.revision
    else:
        import sklearn
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.decomposition import TruncatedSVD
        from scipy.sparse import hstack
        ctx=json.loads(Path(a.context).read_text()) if a.context else []
        check(isinstance(ctx,list) and all(isinstance(t,str) and norm(t) for t in ctx),'Appui JSON invalide')
        docs=list(map(norm,texts+ctx))
        check(len(set(docs))>=4,'Appui réel, modèle local ou vecteurs requis')
        m=hstack([TfidfVectorizer(analyzer=an,ngram_range=rg,token_pattern=r'(?u)\b\w+\b' if an=='word' else None).fit_transform(docs) for an,rg in [('word',(1,2)),('char_wb',(3,5))]])
        dim=min(40 if a.dim is None else a.dim,*m.shape)
        x=TruncatedSVD(dim,n_iter=12,random_state=42).fit_transform(m)[:n]
        model=f'LSA TF-IDF mots + caractères · scikit-learn {sklearn.__version__} · sensible au vocabulaire'
        print('Nouveau calcul',model)
    check(model and x.ndim==2 and len(x)==n and np.isfinite(x).all(),'Coordonnées ou modèle invalides')
    lengths=np.linalg.norm(x,axis=1)
    check(np.all(lengths>1e-14),'Vecteur nul')
    x=x/lengths[:,None]
    notes=a.note or data.get('notes') or []
    check(isinstance(notes,list) and len(notes)<=2,'Deux notes au maximum')
    result=dict(rows=rows,vectors=x.tolist(),model=model,anchor=anchor,notes=notes,meta=data.get('meta',{}),order=list(zip(codes,texts)),duplicates=duplicates)
    if a.full: result['matrix']=np.clip(x@x.T,-1,1).tolist()
    return result

if __name__=='__main__':
    args=options(); result=compute(args)
    with args.output.open('x') as f: json.dump(result,f,ensure_ascii=False)
