"""Rapprochement entre partition, arbitrages éditoriaux sourcés et SERP comparables."""
import json,sys,os,subprocess,tempfile
from pathlib import Path
from collections import Counter,defaultdict
from itertools import combinations
import numpy as np
from clustering import cluster,metrics,serp,check,group
from cosinus import norm
WAIT='À vérifier'
TITLES=['Synthèse','Clusters vectoriels','Clusters définitifs','Mapping SEO','Maillage interne',"Graphe d'entités",'Opportunités de contenu','Méthodologie']
HEAD=[
'Indicateur|Valeur|Lecture et décision',
'ID cluster|Requête représentative|Nombre de requêtes|Similarité moyenne|Similarité minimale|Distance moyenne au centroïde|Cluster voisin|Distance au cluster voisin|Coefficient de silhouette|Requêtes atypiques|Requêtes ambiguës|ID médoïde|Membres|Centroïde brut',
'ID requête|Requête|Source|Cluster vectoriel initial|Cluster sémantique définitif|Sous-cluster|Intention|Micro-intention|Similarité avec le médoïde|Distance au centroïde|Chevauchement SERP|Statut de validation|Justification de l’arbitrage|Thématique principale|Sujet|Sous-thématique|Entités|Problème|Besoin|Maturité commerciale|Offre|Cible|Zone|Conversion attendue|Médoïde final|Voisin initial|Cosinus voisin|Écart de besoin|Décision|Jaccard|Source métier|Impressions|Clics|ID de comparaison|SERP communes et différences|Similarité médoïde brut|Distance au centre brut',
'Cluster|Sous-cluster|Mot-clé principal|Mots-clés secondaires|Questions GEO|URL existante|URL cible|Type de page|Action recommandée|Priorité business|Justification|Intention principale|Micro-intentions|Membres|Risque de concurrence|Preuve ou condition|Relations entre clusters|Source',
'URL source|URL cible|Cluster source|Cluster cible|Similarité des contenus|Relation sémantique|Ancre|Section d’insertion|Justification lecteur|Priorité|Statut|Rôle source|Rôle cible|Source ou contrôle',
'Cluster|Entité|Type|Relation|Objet|Couverture|Page ou section|Source|Statut',
'Cluster|Canal|Manque|Réponse proposée|Preuve à produire|Responsable|Condition|Priorité|Source',
'Élément|Valeur ou seuil|Groupes|Isolées|Cohésion|Séparation|Silhouette|Stabilité|Accord métier|Détail ou source']
ACTIONS={'Conserver','Optimiser','Créer','H2','H3','FAQ','Étudier une fusion','Différer','Hors périmètre'}
def join(xs):
    return ' · '.join(dict.fromkeys(str(x) for x in xs if x not in (None,'')))
def build(d,ctx,raw):
    rows=d['rows']; ids=[r['id'] for r in rows]; by=dict(zip(ids,rows)); idx={k:i for i,k in enumerate(ids)}
    X=np.array(d['vectors']); D=np.clip(1-X@X.T,0,2); np.fill_diagonal(D,0)
    items=raw['items']; groups=raw['groups']; best=raw['tests'][raw['best']]
    tables=[[] for _ in HEAD]; summary,vec,final,mapping,links,entities,gaps,method=tables
    def note(name,detail): method.append([name,None,None,None,None,None,None,None,None,str(detail)])
    for key,m in groups.items():
        vec.append([key,by[m['representative']]['text'],len(m['ids']),m['mean'],m['minimum'],m['radius'],m['nearest'],m['gap'],m['silhouette'],join(m['outliers']),join(m['ambiguous']),m['representative'],join(m['ids']),json.dumps(m['center'])])
    assignments={}; subgroups=ctx.get('groups',[])
    if not subgroups:
        subgroups=[dict(cluster=k,sub=k,ids=m['ids'],reason='Partition exploratoire. Arbitrer le besoin, la cible et les preuves avant publication.',action='Différer') for k,m in groups.items()]
    for g in subgroups:
        check(g['ids'] and g['cluster'] and g['sub'] and g['reason'].strip(),'Groupe vide ou décision sans motif')
        check(g['action'] in ACTIONS,'Action SEO inconnue')
        if g['action'] in ('Créer','Optimiser','Conserver','H2','H3','FAQ'):
            check(g.get('target') and g.get('evidence') and g.get('source'),'Destination ou preuve manquante')
        if g['action']=='Créer': check(g.get('demand') and g.get('distinct'),'Demande et besoin distinct à documenter')
        for i in g['ids']:
            check(i in by and i not in assignments,'ID absent ou dupliqué '+i); assignments[i]=g
    check(set(assignments)==set(ids),'Couverture incomplète '+str(set(ids)-set(assignments)))
    check(len({(g['cluster'],g['sub']) for g in subgroups})==len(subgroups),'Sous-cluster dupliqué')
    duplicate=group([norm(r['text']) for r in rows])
    dupes={ids[i] for a in duplicate.values() if len(a)>1 for i in a}
    if ctx.get('groups'): check(dupes<=set(ctx.get('duplicate_reasons',{})),'Doublons non justifiés')
    label=lambda i:assignments[i]['cluster']
    sub=lambda i:(label(i),assignments[i]['sub'])
    parent=group([label(i) for i in ids])
    for g in subgroups:
        a=[by[k] for k in g['ids']]
        geo=lambda r:r.get('kind')=='geo' or 'geo' in norm(r.get('source',''))
        keys=[r['text'] for r in a if not geo(r)]
        qs=[r['text'] for r in a if geo(r)]
        mapping.append([g['cluster'],g['sub'],keys[0] if keys else None,join(keys[1:]),'\n'.join(qs),g.get('existing'),g.get('target'),g.get('type'),g['action'],g.get('priority'),g['reason'],g.get('need') or join(r.get('intent') for r in a),join(ctx.get('details',{}).get(r['id'],{}).get('micro',r.get('intent')) for r in a),join(g['ids']),g.get('risk',WAIT),g.get('evidence') or join(r.get('proof') for r in a),g.get('relations'),g.get('source',WAIT)])
    centers={}
    for key,a in parent.items():
        m=metrics(X,D,a)
        for i,dist in zip(a,m['dist']): centers[ids[i]]=(ids[m['med']],dist)
    serpdata=ctx.get('serps',{})
    for code,record in serpdata.items():
        check(code in by,'SERP inconnue')
        note('SERP '+code,json.dumps(record,ensure_ascii=False))
    for i in ids:
        r=by[i]; g=assignments[i]; v=items[i]; neighbor=v['neighbor']; med,dist=centers[i]
        info={**g,**ctx.get('details',{}).get(i,{})}
        comparison=info.get('compare') or (med if i!=med else neighbor)
        check(comparison in by and comparison!=i,'Comparaison SERP incorrecte')
        result=serp(serpdata.get(i,{}),serpdata.get(comparison,{}))
        split=len({sub(k) for k in groups[v['group']]['ids']})>1
        merge=len({items[k]['group'] for k in g['ids']})>1
        change='Scinder et réaffecter' if split and merge else 'Séparer' if split else 'Rapprocher' if merge else 'Conserver'
        reason=info['reason']
        if result:
            check(info.get('serp_reason'),'Arbitrage SERP manquant pour '+i)
            reason+=' '+info['serp_reason']
        verdict=info.get('status',WAIT) if result and i not in dupes else WAIT
        final.append([i,r['text'],r.get('source') or WAIT,v['group'],label(i),g['sub'],r.get('intent') or info.get('intent'),info.get('micro'),1-D[idx[i],idx[med]],dist,result['overlap'] if result else WAIT,verdict,reason,info.get('theme'),info.get('topic'),info.get('name'),info.get('entities'),info.get('problem'),info.get('need'),info.get('stage'),info.get('offer'),info.get('target_user'),info.get('zone'),info.get('conversion'),med,neighbor,v['similarity'],('Autre cluster' if label(i)!=label(neighbor) else 'Autre sous-cluster' if sub(i)!=sub(neighbor) else 'Même sous-cluster') if ctx.get('groups') else WAIT,change,result['jaccard'] if result else WAIT,info.get('source',WAIT),r.get('impressions'),r.get('clicks'),comparison,json.dumps(result,ensure_ascii=False) if result else WAIT,v['medsim'],v['distance']])
    for sheet,key in [(links,'links'),(entities,'entities'),(gaps,'gaps')]:
        sheet.extend(ctx.get(key,[]))
    for l in links:
        check(l[0]!=l[1] and l[5] and l[8] and l[10] in ('Proposé','Existant') and l[13],'Lien sans motif ou statut')
        check(l[4] is None or (-1<=l[4]<=1 and ctx.get('content_vectors_source')),'Cosinus des pages non documenté')
    for lst in [entities,gaps]:
        check(all(r[0] in parent for r in lst),'Cluster inconnu')
    pages=lambda action:len({g.get('target') for g in subgroups if g['action']==action})
    uncertain=sum(r[11]==WAIT for r in final)
    counts=Counter(r[27] for r in final)
    summary.extend([['Formulations',len(ids),f"{len(ids)*(len(ids)-1)//2} paires. Les hypothèses ne sont pas des demandes observées."],['Clusters principaux',len(parent),'Arbitrages métier proposés.' if ctx.get('groups') else 'Partition brute en attente de relecture métier.'],['Sous-clusters',len(subgroups),'Une destination peut répondre à plusieurs besoins.'],['Requêtes isolées',best['isolated'],'Avant arbitrage, dans la partition vectorielle.'],['Pages à créer',pages('Créer'),'URL distinctes, sans création automatique.'],['Pages à optimiser',pages('Optimiser'),'Enrichissements de pages existantes.'],['Liens recommandés',sum(l[10]=='Proposé' for l in links),'Les liens déjà observés sont exclus.'],['Arbitrages à vérifier',uncertain,'Nombre de formulations dont la validation reste ouverte.'],['Groupes vectoriels',best['k'],'Isolées comprises.'],['Voisin dans un autre cluster',counts['Autre cluster'],'Nombre de relations orientées, pas de paires uniques.'],['Voisin dans un autre sous-cluster',counts['Autre sous-cluster'],'Au sein du même cluster principal.']])
    for title,detail in ctx.get('highlights',[]): summary.append([title,None,detail])
    note('Modèle',d['model']);note('Dimensions',str(X.shape[1])+' · norme L2. Cosinus et distance 1 − cosinus expriment le même signal. La proximité lexicale ne prédit pas le classement.')
    note('Algorithme','Classification hiérarchique ascendante, liaison moyenne sur toutes les distances cosinus. Aucun nombre de groupes imposé. La référence B5 ne participe pas au calcul.')
    note('Coupes','Zéro et hauteurs distinctes de fusion, échantillonnées à 100 au-delà. Rangs moyens de silhouette, stabilité et accord métier si connu, poids égaux. En cas d’égalité, première coupe. Sans silhouette valide, coupe zéro.')
    note('Indicateurs','Cohésion = cosinus moyen des paires internes. Séparation = moyenne des distances au groupe le plus proche, par liaison moyenne. Stabilité = Rand ajusté moyen avec les coupes adjacentes, sans rééchantillonnage. Accord métier = Rand ajusté avec les intentions renseignées.')
    note('Centroïdes','Moyenne des vecteurs. Distance cosinus au centre si non nul. Médoïde = somme minimale des distances, égalités dans l’ordre source. Les colonnes I et J des clusters définitifs se rapportent au cluster principal final.')
    note('Atypiques','Distance au centre supérieure au troisième quartile + 1,5 écart interquartile sur au moins 4 membres. Ambiguïté si silhouette non positive ou voisin externe, hors isolées. Statistique non définie laissée vide.')
    note('SERP','Top 10 organiques datés, même langue, lieu et appareil. URL finales communes / 10. Jaccard = intersection / union. Maps hors calcul. Sans deux relevés complets et comparables, À vérifier.')
    note('Arbitrages','Séparer si un groupe brut couvre plusieurs sous-clusters, rapprocher si plusieurs groupes bruts couvrent le même besoin. Décisions éditoriales à relire avant publication.')
    for s in d.get('notes',[]): note('Source',s)
    for sid in d.get('meta',{}).get('sheets',[]):note('Original','https://docs.google.com/spreadsheets/d/'+sid+'/edit')
    for s in ctx.get('sources',[]): note('Dossier',s)
    for s in ctx.get('limits',[]): note('Limite',s)
    for i,reason in ctx.get('duplicate_reasons',{}).items(): note('Doublon '+i,reason)
    for j,r in enumerate(raw['tests']):
        method.append(['Coupe retenue' if j==raw['best'] else 'Essai',*[r[k] for k in ('cut','k','isolated','cohesion','separation','silhouette','stability','business')],None])
    out=[]
    for name,h,body in zip(TITLES,HEAD,tables):
        header=h.split('|')
        check(all(len(line)==len(header) for line in body),name+' : nombre de colonnes')
        out.append(dict(name=name,head=header,rows=body))
    return out

def export(d,ctx,out,title,preview=True):
    out=Path(out); out.mkdir(exist_ok=True,parents=True)
    raw=cluster(d); sheets=build(d,ctx,raw)
    for name,obj in [('partition',raw),('architecture',sheets)]:
        (out/(name+'.json')).write_text(json.dumps(obj,ensure_ascii=False,allow_nan=False))
    from environnement import launch
    with tempfile.TemporaryDirectory() as folder:
        launch('architecture.mjs',Path(folder),out.resolve(),title,str(int(preview)))
    verify(out/'clusters.xlsx',d,sheets)

def verify(file,d,expected=None):
    from openpyxl import load_workbook
    wb=load_workbook(file,data_only=True)
    check(wb.sheetnames==TITLES,'Huit onglets attendus')
    for j,s in enumerate(wb):
        check(s.freeze_panes=='A5' and list(s.values)[3]==tuple(HEAD[j].split('|')),'En-têtes '+s.title)
        if expected:
            actual=list(s.values)[4:]
            check(len(actual)==len(expected[j]['rows']),s.title)
            for a,b in zip(actual,expected[j]['rows']):
                for x,y in zip(a,b,strict=True):
                    check((x==y or (x is None and y=='') or (isinstance(y,(float,int)) and x is not None and abs(x-y)<1e-9)),f'{s.title}: {x} ≠ {y}')
    final=list(wb.worksheets[2].values)[4:]
    check([(r[0],r[1]) for r in final]==[(r['id'],r['text']) for r in d['rows']],'Corpus différent')
    raw=cluster(d)
    check([r[3] for r in final]==[raw['items'][r[0]]['group'] for r in final],'Partition différente')
    check(all(r[4] and r[5] and r[12] for r in final),'Arbitrage vide')
    check(not any(s.data_type=='e' for sheet in wb for row in sheet for s in row),'Erreur de cellule')
    if expected is None:
        check(not any(str(r[12]).startswith('Partition exploratoire.') for r in final),'Relecture métier obligatoire avant remise')
    mapping=list(wb.worksheets[3].values)[4:]
    members={}
    for m in mapping:
        check(m[13] and m[10] and m[8] in ACTIONS,'Mapping incomplet')
        for key in m[13].split(' · '):
            check(key not in members,'Affectation en double')
            members[key]=(m[0],m[1])
    check(members=={r[0]:(r[4],r[5]) for r in final},'Mapping et requêtes incohérents')
    X=np.asarray(d['vectors']); D=np.clip(1-X@X.T,0,2);np.fill_diagonal(D,0)
    for a in group([r[4] for r in final]).values():
        stats=metrics(X,D,a)
        for i,t in zip(a,stats['dist']):
            r=final[i]; med=stats['med']
            check(r[24]==final[med][0] and abs(r[8]+D[i,med]-1)<1e-10 and (r[9]==t or abs(r[9]-t)<1e-10),'Métriques du cluster final')
    check(wb.worksheets[0]['B5'].value==len(final) and wb.worksheets[0]['B6'].value==len({r[4] for r in final}),'Synthèse incorrecte')
    return len({r[4] for r in final})

if __name__=='__main__':
    source,review,out,title=sys.argv[1:]
    export(json.loads(Path(source).read_text()),json.loads(Path(review).read_text()),out,title)
