"""Règles indépendantes de la présentation. Une valeur sans mesure reste None."""
import datetime as dt
import hashlib
import json
import math
import re
from collections import defaultdict
from urllib.parse import urlsplit

def exiger(ok, message):
    if not ok:
        raise ValueError(message)

def empreinte(objet):
    return hashlib.sha256(json.dumps(objet, ensure_ascii=False, sort_keys=True, separators=(',', ':'),allow_nan=False).encode()).hexdigest()

def jour(s):
    d = dt.date.fromisoformat(s)
    exiger(str(d) == s, 'Date non canonique')
    return d

def ajouter(s, n):
    return (jour(s) + dt.timedelta(days=n)).isoformat()

def taux(n, d):
    return 100 * n / d if n is not None and d else None

def ecart(n, avant):
    if n is None or avant is None:
        return None, None
    return n - avant, taux(n - avant, avant)

def entier(n, nom):
    exiger(type(n) is int and n >= 0, 'Valeur invalide pour ' + nom)
    return n

def total(lignes):
    if not lignes:
        return None
    clics = sum(entier(r["clicks"], "clics") for r in lignes)
    impressions = sum(entier(r["impressions"], "impressions") for r in lignes)
    exiger(all(math.isfinite(r["position"]) and r["position"] >= 0 for r in lignes), "Position non valide")
    poids = sum(r["impressions"] * r["position"] for r in lignes)
    return dict(clics=clics, impressions=impressions, ctr=taux(clics, impressions),
                position=poids / impressions if impressions else None)

def serie(lignes):
    dates = [r["keys"][0] for r in lignes]
    exiger(bool(dates) and len(set(dates)) == len(dates), 'Jour dupliqué ou série vide')
    idx = dict(zip(dates, lignes))
    return [dict(date=d, **total([idx[d]])) for d in sorted(idx)]

def fenetre(lignes, fin, duree):
    idx = {r["keys"][0]: r for r in lignes}
    exiger(len(lignes) == len(idx), "Série dupliquée")
    def intervalle(d):
        dates = [ajouter(d, i) for i in range(1-duree, 1)]
        if not all(s in idx for s in dates):
            return None
        return dict(du=dates[0], au=d, **total([idx[s] for s in dates]))
    try:
        an = jour(fin).replace(year=jour(fin).year-1).isoformat()
    except ValueError:
        an = None
    return dict(actuel=intervalle(fin), avant=intervalle(ajouter(fin, -duree)),
                annuel=intervalle(an) if an else None, duree=duree)

def url_autorisee(url, domaine):
    p=urlsplit(url)
    exiger(p.scheme=='https' and p.netloc==domaine and not p.fragment and not p.query and not re.search(r'[\x00-\x20\\]',url),'URL hors mission')
    return url

def valider_contenus(contenus, domaine, fin):
    identites=set()
    urls=set()
    for c in contenus:
        exiger(c['id'] not in identites and re.fullmatch(r'[a-z0-9-]+', c['id']) and c['titre'], 'Contenu en double ou non identifié')
        identites.add(c['id'])
        if c.get('url'):
            url=url_autorisee(c['url'],domaine)
            exiger(url not in urls,'Adresse en double')
            urls.add(url)
        types=defaultdict(list)
        for e in c['etapes']:
            exiger(e['type'] in CATEGORIES and e['source'] and jour(e['date']) <= jour(fin),'Étape invalide')
            types[e['type']].append(e['date'])
        creation=types['redaction']+types['page']
        exiger(len(creation)<=1 and len(types['publication'])<=1, 'Première version ou publication dupliquée')
        if types['publication']:
            exiger(c.get('url') and (not creation or min(creation)<=types['publication'][0]), 'Publication sans adresse ou prématurée')
        exiger(not (types['attente'] and not c.get('finAttente') and types['publication']), 'Attente sans fin sur contenu publié')
    return contenus

CATEGORIES={'remise':'Remises','remis':'Remises historiques','redaction':'Articles rédigés','page':'Pages commerciales rédigées','reecriture':'Contenus réécrits',
            'optimisation':'Contenus optimisés','validation':'Contenus validés','publication':'Contenus publiés',
            'attente':'En attente','brief':'Briefs réalisés','reprise':'Textes fournis ou repris','preparation':'Préparations'}

def evenements(contenus, travaux, actions, rendezvous, engagements, mandat):
    events={}
    def ajouter_evt(cle, quand, categorie, titre, etat, detail, source, lien, cible, resultat=None):
        e=dict(id=cle,mission=mandat,date=quand,type=categorie,titre=titre,statut=etat,detail=detail,source=source,lien=lien,cible=cible,resultat=resultat)
        exiger(cle not in events or events[cle]==e,'Identifiant en conflit')
        exiger(source and jour(quand) and titre,'Événement sans preuve')
        events[cle]=e
    for c in contenus:
        for e in c['etapes']:
            cle='contenu-'+c['id']+'-'+e['type']+'-'+e['date']
            ajouter_evt(cle,e['date'],e['type'],c['titre'],'En attente' if e['type']=='attente' else 'Annulé' if e.get('annule') else 'Réalisé',
                        e.get('detail',c['detail']),e['source'],'contenu',c['id'])
    for a in travaux:
        ajouter_evt('act-'+a['id'],a['jour'],a.get('categorie','Travail'),a['titre'],'Réalisé',a['detail'],a['source'],'activite',a['id'],a.get('resultat'))
    for a in actions:
        ajouter_evt('plan-'+a['id'],a['date'],'Recommandation',a['titre'],'Proposé',a['raison'],a['source'],'action',a['id'])
    for r in rendezvous:
        if r['etat']=='tenu':
            ajouter_evt('call-'+r['id'],r['date'],'Rendez-vous',r['titre'],'Tenu',r['sujets'],r['source'],'call',r['id'])
    for p in engagements:
        ajouter_evt('eng-'+p['id'],p['date'],'Engagement',p['titre'],'Convenu',p['suite'],p['source'],'engagement',p['id'])
        if p['etat']=='Tenu':
            ajouter_evt('tenu-'+p['id'],p['realise'],'Engagement',p['titre'],'Tenu',p['suite'],p['preuve'],'engagement',p['id'])
    return sorted(events.values(), key=lambda x:(x['date'],x['id']), reverse=True)
