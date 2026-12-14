import sys,json
from pathlib import Path
import numpy as np
from openpyxl import load_workbook
from cosinus import read,check

def verify(paths):
    check(len(paths) in (2,3),'Deux ou trois classeurs attendus')
    extra=paths[2:]
    paths=paths[:2]
    baseline=None
    for path,view in zip(paths,['Requêtes','Proximité'],strict=True):
        data=read(path)
        x=np.asarray(data['vectors'],float)
        n=len(x); rows=data['rows']; codes=[r['id'] for r in rows]
        check(n>=2 and len(set(codes))==n and data['model'],'Corpus invalide')
        check(np.allclose(np.linalg.norm(x,axis=1),1,atol=1e-10,rtol=0),'Norme invalide')
        mat=np.clip(x@x.T,-1,1)
        check(np.allclose(mat,mat.T) and np.allclose(mat.diagonal(),1),'Cosinus invalides')
        if baseline is not None: check(data==baseline,'Les deux corpus divergent')
        baseline=data
        w=load_workbook(path,data_only=True)
        f=load_workbook(path)
        q=w['Requêtes']; m=w['Matrice']
        check(f[view].data_validations.count and any('B5' in dv for dv in f[view].data_validations.dataValidation),'Liste B5 absente')
        check(f['Requêtes']['D8'].data_type=='f','Formule manquante')
        check(w[view]['E8' if view=='Proximité' else 'D8'].number_format=='0.0000','Précision du score')
        if view=='Proximité': check(f[view]['B8'].data_type=='f','Formule de tri absente')
        a=codes.index(w[view]['B5'].value)
        check(q['B5'].value==codes[a],'Référence incohérente')
        for sheet in w:
            check(sheet.freeze_panes=='A8','En-têtes non figés')
            for row in sheet:
                for c in row:
                    check(c.data_type!='e',f'Erreur {sheet.title} {c.coordinate}')
        for i in range(n):
            k=i+8
            check(m.cell(k,2).value==m.cell(7,i+3).value==codes[i],'Codes matrice')
            for j in range(n):
                cell=m.cell(k,j+3)
                check(cell.number_format=='0.0000','Format du cosinus')
                check(cell.value is None if i==j else abs(cell.value-mat[i,j])<1e-10,f'Paire {i},{j}')
            order=sorted((j for j in range(n) if j!=i),key=lambda j:round(float(1-mat[i,j]),12))
            b=order[0]
            check(q[f'E{k}'].value==codes[b] and q[f'G{k}'].value==rows[b]['text'],'Voisin invalide')
            check(abs(q[f'F{k}'].value-mat[i,b])<1e-10 and abs(q[f'D{k}'].value-mat[i,a])<1e-10,'Scores invalides')
            if view=='Proximité':
                check([w['Ordre'].cell(j+8,i+3).value for j in range(n-1)]==[j+1 for j in order],'Ordre invalide')
                if i==a:
                    for rank,j in enumerate(order,1):
                        code,t,r,s,d,*attrs=[c.value for c in w[view][rank+7][1:9]]
                        check((code,t,r)==(codes[j],rows[j]['text'],rank) and abs(s-mat[a,j])<1e-10 and abs(d+s-1)<1e-10,'Rang invalide')
                        check([v or '' for v in attrs]==[rows[j][l] or '' for l in ('intent','url','action')],'Attributs décalés')
    if extra:
        from architecture import verify as verify_architecture
        verify_architecture(extra[0],baseline)
    print(json.dumps(dict(model=data['model'],dimension=x.shape[1],count=n,pairs=n*(n-1)//2,anchor=codes[a]),ensure_ascii=False))

if __name__=='__main__': verify(sys.argv[1:])
