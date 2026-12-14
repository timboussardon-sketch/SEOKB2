"""Normalise les plages Google originales et vérifie les deux classements."""
import json,sys
from pathlib import Path
import numpy as np
from cosinus import check

def convert(src):
    q,c,v,p=[src[k][3:] for k in ('q','c','v','p')]
    codes=[r[0] for r in q]
    check(codes==[r[0] for r in c]==[r[0] for r in v] and len(set(codes))==len(q),'Codes désalignés')
    x=np.array([r[2:] for r in v],float)
    check(np.allclose(np.linalg.norm(x,axis=1),1,rtol=0,atol=1e-10),'Normes invalides')
    mat=np.clip(x@x.T,-1,1)
    anchor=src['q'][0][0]; a=codes.index(anchor); b=codes.index(src['p'][0][0])
    rows=[]
    names={'Intention':'intent','Page proposée':'url','Action proposée':'action','Preuve à réunir':'proof','Origine':'source','Impressions':'impressions','Clics':'clicks'}
    for i,(code,t,s,near,score,txt) in enumerate(q):
        j=max((j for j in range(len(q)) if j!=i),key=lambda j:round(mat[i,j],12))
        check(abs(s-mat[a,i])<1e-10 and near==codes[j] and abs(score-mat[i,j])<1e-10 and txt==q[j][1],f'Voisin différent {code}')
        rows.append(dict(id=code,text=t,**{names[h]:u for h,u in zip(src['c'][2][1:],c[i][1:]) if h in names}))
    order=sorted((j for j in range(len(q)) if j!=b),key=lambda j:round(1-mat[b,j],12))
    for rank,(r,j) in enumerate(zip(p,order,strict=True),1):
        check(r[:3]==[codes[j],q[j][1],rank] and abs(r[3]-mat[b,j])<1e-10 and abs(r[4]+r[3]-1)<1e-10 and r[5:8]==c[j][1:4],f'Rang différent {rank}')
    return dict(rows=rows,model=src['v'][0][0],vectors=x.tolist(),anchor=anchor,order=[r[:2] for r in q],notes=[src['c'][i][0] for i in range(2)],meta={'sheets':src['ids']})
if __name__=='__main__':
    d=convert(json.loads(Path(sys.argv[1]).read_text()))
    Path(sys.argv[2]).write_text(json.dumps(d,ensure_ascii=False))
    print(len(d['rows']),d['anchor'],d['model'])
