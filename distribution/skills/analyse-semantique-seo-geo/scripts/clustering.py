"""Découpage exploratoire déterministe. Le choix de B5 n'intervient jamais."""
from collections import defaultdict
from hashlib import sha256
import json
import numpy as np
from scipy.cluster.hierarchy import linkage,fcluster
from scipy.spatial.distance import squareform
from scipy.stats import rankdata
from sklearn.metrics import adjusted_rand_score,silhouette_samples
from cosinus import check

def stable(prefix,keys):
    return prefix+sha256(json.dumps(sorted(keys),ensure_ascii=False).encode()).hexdigest()[:10]

def group(labels):
    groups=defaultdict(list)
    for i,k in enumerate(labels): groups[k].append(i)
    return dict(groups)

def metrics(X,D,members):
    a=np.array(members); sub=D[np.ix_(a,a)]
    pairs=sub[np.triu_indices(len(a),1)]
    center=X[a].mean(axis=0); norm=np.linalg.norm(center)
    distances=np.clip(1-X[a]@(center/norm),0,2) if norm>1e-12 else None
    med=int(a[np.argmin(np.round(sub.sum(axis=1),12))])
    return dict(med=med,center=center.tolist(),mean=float(1-pairs.mean()) if pairs.size else None,
        minimum=float(1-pairs.max()) if pairs.size else None,
        radius=float(distances.mean()) if distances is not None else None,
        dist=distances.tolist() if distances is not None else [None]*len(a))

def cluster(d):
    X=np.array(d['vectors'],float); rows=d['rows']; n=len(X)
    ids=[r['id'] for r in rows]
    check(n>=2 and len(set(ids))==n and np.allclose(np.linalg.norm(X,axis=1),1),'Corpus ou normes')
    M=np.asarray(d['matrix'],float) if 'matrix' in d else X@X.T
    check(M.shape==(n,n) and np.allclose(M,M.T) and np.allclose(M.diagonal(),1),'Matrice')
    M=np.clip((M+M.T)/2,-1,1); np.fill_diagonal(M,1)
    D=1-M
    Z=linkage(squareform(D),method='average')
    heights=np.unique(Z[:,2])
    if len(heights)>100: heights=heights[np.linspace(0,len(heights)-1,100,dtype=int)]
    cuts=np.unique(np.r_[0.,heights])
    splits=[fcluster(Z,t,criterion='distance') for t in cuts]
    tests=[]
    known=[i for i,r in enumerate(rows) if r.get('intent')]
    for j,(t,L) in enumerate(zip(cuts,splits)):
        g=group(L); k=len(g)
        sil=silhouette_samples(D,L,metric='precomputed') if 1<k<n else None
        within=[]; between=[]
        for a in g.values():
            sub=D[np.ix_(a,a)]
            within.extend(sub[np.triu_indices(len(a),1)])
            if k>1: between.append(min(D[np.ix_(a,b)].mean() for b in g.values() if a!=b))
        stability=[adjusted_rand_score(L,splits[u]) for u in (j-1,j+1) if 0<=u<len(splits)]
        business=adjusted_rand_score([rows[i]['intent'] for i in known],L[known]) if len(known)>1 else None
        tests.append(dict(cut=float(t),k=k,isolated=sum(len(a)==1 for a in g.values()),
          cohesion=float(1-np.mean(within)) if within else None,separation=float(np.mean(between)) if between else None,
          silhouette=float(sil.mean()) if sil is not None else None,stability=float(np.mean(stability)) if stability else None,
          business=business,labels=L.tolist()))
    candidates=[j for j,r in enumerate(tests) if r['silhouette'] is not None]
    if candidates:
        ranks=[]
        for field in ('silhouette','stability','business'):
            if tests[candidates[0]][field] is not None:
                ranks.append(rankdata([tests[j][field] for j in candidates]))
        best=candidates[int(np.argmax(np.sum(ranks,axis=0)))]
    else: best=0
    L=splits[best]; g=group(L)
    sil=silhouette_samples(D,L,metric='precomputed') if 1<len(g)<n else None
    names={k:stable('V-', [ids[i] for i in a]) for k,a in g.items()}
    items={}; groups={}
    for k,a in g.items():
        key=names[k]; m=metrics(X,D,a); med=m['med']
        near=min(((float(D[np.ix_(a,b)].mean()),names[l]) for l,b in g.items() if l!=k),default=(None,None))
        out=[]; amb=[]
        if len(a)>=4 and m['radius'] is not None:
            lo,hi=np.percentile(m['dist'],[25,75])
            out=[ids[i] for i,t in zip(a,m['dist']) if t>hi+1.5*(hi-lo)+1e-12]
        for i,t in zip(a,m['dist']):
            nn=min((j for j in range(n) if i!=j),key=lambda j:round(D[i,j],12))
            if len(a)>1 and (L[nn]!=k or (sil is not None and sil[i]<=0)): amb.append(ids[i])
            items[ids[i]]=dict(group=key,neighbor=ids[nn],similarity=float(M[i,nn]),medsim=float(M[i,med]),distance=t)
        groups[key]=dict(**m,ids=[ids[i] for i in a],representative=ids[med],nearest=near[1],gap=near[0],
            silhouette=float(sil[a].mean()) if sil is not None and len(a)>1 else None,outliers=out,ambiguous=amb)
    return dict(tests=tests,best=best,groups=groups,items=items,tree=Z.tolist())

def serp(a,b):
    fields=('lang','location','device','date')
    if not all(a.get(k) and a[k]==b.get(k) for k in fields): return None
    def organic(s):
        return {r['url']:r for r in s.get('organic',[])[:10] if r.get('url') and r.get('type')!='Maps'}
    x,y=organic(a),organic(b)
    if len(x)!=10 or len(y)!=10 or not a.get('source') or not b.get('source'): return None
    from urllib.parse import urlsplit
    domains=lambda z:{urlsplit(u).hostname for u in z if urlsplit(u).hostname}
    shared=x.keys()&y.keys()
    return dict(overlap=len(shared)/10,jaccard=len(shared)/len(x.keys()|y.keys()),urls=sorted(shared),domains=sorted(domains(x)&domains(y)))
