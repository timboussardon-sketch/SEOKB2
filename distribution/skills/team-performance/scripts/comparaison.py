"""Comparer deux exports du même niveau Search Console, sans imputer les lignes absentes."""
from collections import defaultdict
from math import isfinite
import re
import unicodedata


def _nombre(valeur):
    return isinstance(valeur, (int, float)) and not isinstance(valeur, bool) and isfinite(valeur) and valeur >= 0


def comparer_portefeuille(previous_map, current_map, urls=None):
    population = set(previous_map) | set(current_map) if urls is None else set(urls)
    pages = []
    for url in sorted(population):
        a = previous_map.get(url, {}).get('clicks')
        b = current_map.get(url, {}).get('clicks')
        if any(x is not None and not _nombre(x) for x in (a, b)):
            raise ValueError('Nombre de clics invalide')
        statut = ('comparable' if b is not None else 'sortante') if a is not None else (
            'entrante' if b is not None else 'sans ligne')
        pages.append(dict(url=url, statut=statut, before=a, after=b,
                          delta=b-a if statut == 'comparable' else None))
    commun = [p for p in pages if p['statut'] == 'comparable']
    deltas = [p['delta'] for p in commun]
    cmp = dict(urls=len(commun), before=sum(p['before'] for p in commun),
               after=sum(p['after'] for p in commun), losses=sum(x for x in deltas if x < 0),
               gains=sum(x for x in deltas if x > 0), net=sum(deltas),
               losing=sum(x < 0 for x in deltas), winning=sum(x > 0 for x in deltas),
               stable=sum(x == 0 for x in deltas))
    def cote(statut, key):
        rows = [p for p in pages if p['statut'] == statut]
        return dict(urls=len(rows), clicks=sum(p[key] for p in rows))
    return dict(comparable=cmp, entrantes=cote('entrante', 'after'), sortantes=cote('sortante', 'before'),
                sans_ligne=[p['url'] for p in pages if p['statut'] == 'sans ligne'], pages=pages)


def agreger(rows, indices):
    """Position moyenne pondérée par les impressions, exclusivement au grain transmis."""
    groupes = {}
    for row in rows:
        clics, impressions = row['clicks'], row['impressions']
        if not _nombre(clics) or not _nombre(impressions):
            raise ValueError('Ligne Search Console invalide')
        cle = tuple(row['keys'][i] for i in indices)
        g = groupes.setdefault(cle, dict(clicks=0, impressions=0, somme_position=0, impressions_position=0))
        g['clicks'] += clics
        g['impressions'] += impressions
        if _nombre(row.get('position')):
            g['somme_position'] += row['position'] * impressions
            g['impressions_position'] += impressions
    for g in groupes.values():
        poids, somme = g.pop('impressions_position'), g.pop('somme_position')
        g['position'] = somme / poids if poids else None
        g['ctr'] = g['clicks'] / g['impressions'] if g['impressions'] else None
    return groupes


def intentions(terme, lexique):
    """Lexique de projet ; plusieurs intentions peuvent coexister sur une requête."""
    def mots(s):
        s = ''.join(c for c in unicodedata.normalize('NFKD', s.casefold()) if not unicodedata.combining(c))
        return ' ' + ' '.join(re.findall(r'\w+', s)) + ' '
    q = mots(terme)
    return [k for k, valeurs in lexique.items() if any(mots(v) in q for v in valeurs if v)] or ['inconnu']


def requetes_page(url, total, periode, lexique=None):
    """Les requêtes visibles et leur résidu sont comparés à la même page et période."""
    lignes = sorted((dict(requete=q, intentions=intentions(q, lexique or {}), **g)
                     for (u, q), g in periode.items() if u == url),
                    key=lambda r: (-r['clicks'], -r['impressions'], r['requete']))
    visible = sum(r['clicks'] for r in lignes)
    clics = total.get('clicks') if total is not None else None
    residu = None if clics is None or visible > clics else clics-visible
    return dict(requetes=lignes, clics_visibles=visible, clics_non_ventiles=residu,
                ecart_grain=clics is not None and visible > clics)


def autres_pages(terme, url, groupes):
    return sorted((dict(url=u, **g) for (u, q), g in groupes.items() if q == terme and u != url),
                  key=lambda r: (-r['clicks'], -r['impressions'], r['url']))


GRAINS = {'requetes': ('page','query'), 'appareils': ('page','device'), 'pays': ('page','country'),
          'segments': ('page','query','device','country')}


def ventilations(session, fetch, propriete, debut, fin):
    mesures = {}
    for name, dimensions in GRAINS.items():
        lot = dict(dimensions=list(dimensions), debut=debut, fin=fin)
        try:
            lot['rows'] = fetch(session, propriete, debut, fin, list(dimensions))
        except Exception as exc:
            lot.update(rows=[], error=type(exc).__name__, limite='Extraction en lecture interrompue pour ce grain.')
        mesures[name] = lot
    return mesures


def enrichir_acquisition(result, supplied, config):
    # Chaque ventilation est calculée isolément : les pays et appareils ne s’additionnent jamais.
    lots = supplied.get('breakdowns') or {}
    if not lots:
        return
    groupes = {}
    for nom, dims in GRAINS.items():
        lot = lots.get(nom)
        if not isinstance(lot,dict) or lot.get('error') or lot.get('dimensions') != list(dims):
            continue
        if lot.get('debut') != supplied.get('from') or lot.get('fin') != supplied.get('through'):
            continue
        rows = lot.get('rows')
        if not isinstance(rows,list) or any(not isinstance(r,dict) or len(r.get('keys', [])) != len(dims) for r in rows):
            continue
        try:
            groupes[nom] = agreger(rows, range(len(dims)))
        except (ValueError, KeyError, TypeError):
            continue
    result['ventilations_gsc'] = {nom: ('disponible' if nom in groupes else 'absente ou incompatible') for nom in GRAINS}
    for page in result['pages']:
        url = page['url']
        pieces = {}
        if 'requetes' in groupes:
            pieces.update(requetes_page(url, page.get('metrics'), groupes['requetes'], config.get('intent_lexicon')))
        for nom in ('appareils','pays','segments'):
            if nom in groupes:
                pieces[nom] = [dict(dimensions=list(k[1:]), **v) for k,v in groupes[nom].items() if k[0] == url]
        page['ventilations_gsc'] = pieces
