"""Revue de cohortes et de versions. Aucun accès réseau pendant analyse().

Les sources sont des exports à grain disjoint. Les dates sont civiles dans le
fuseau du projet. Les bornes from/through sont inclusives. Le CRM contient
une ligne par observation d'un prospect pseudonymisé. Ses demandes sont
attribuées à l'entrée, ses assistances sont comptées séparément. Les taux
sont des fractions. Une ligne absente n'est pas une mesure de zéro.
"""
from __future__ import annotations

import calendar
import hashlib
import json
import math
from collections import Counter, defaultdict
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
from statistics import median
from urllib.parse import urlsplit

NAMES = ('cms', 'sitemap', 'versions', 'strategy', 'gsc', 'bing', 'geo', 'analytics',
         'behavior', 'crm', 'deployments')
SNAPSHOTS = {'cms', 'sitemap', 'versions', 'strategy'}
QUALIFIED = {'qualified', 'won', 'opportunity'}
HORS_PAGES = {'sessions', 'formulaires'}  # Lues par croisement_ia, à un autre grain que la revue des pages.
COUNTS = {'gsc': ('clicks', 'impressions'), 'bing': ('clicks', 'impressions'),
          'analytics': ('eligible', 'visits', 'onward', 'events', 'form_starts', 'completions'),
          'behavior': ('cta_views', 'cta_clicks', 'pageviews', 'errors', 'abandons'),
          'geo': ('mentions', 'citations')}
COMPARE = {'clicks':'gsc', 'impressions':'gsc', 'eligible':'analytics', 'visits':'analytics',
           'onward':'analytics', 'qualified':'crm', 'leads':'crm'}


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(',', ':')).encode()).hexdigest()


def last_day(month):
    start = date.fromisoformat(month + '-01')
    return start.replace(day=calendar.monthrange(start.year, start.month)[1])


def civil(value):
    return date.fromisoformat(str(value)[:10])


def url_key(value):
    if not isinstance(value, str):
        return None
    try:
        parsed = urlsplit(value)
    except ValueError:
        return None
    if parsed.scheme not in ('https', 'http') or not parsed.hostname or parsed.username:
        return None
    # Les langues, variantes de chemin, casse et paramètres fonctionnels restent distincts.
    return parsed._replace(fragment='').geturl()


def num(value):
    return isinstance(value, (float, int)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0


def total(rows, field):
    values = [r.get(field) for r in rows]
    if values and all(num(v) for v in values):
        return sum(values)
    return None


def ratio(a, b):
    return a / b if num(a) and num(b) and b else None


def projected_sources(config, supplied):
    configured = config.get('sources', [])
    return tuple(n for n in dict.fromkeys([*NAMES, *configured, *supplied]) if n not in HORS_PAGES)


def load_sources(config, supplied, month, asof):
    start, end = civil(month+'-01'), last_day(month)
    host = config.get('domain')
    allowed = {urlsplit(h if '://' in h else '//'+h).hostname for h in
               ([host] if isinstance(host, str) else []) + list(config.get('domains', [])) + list(config.get('allowed_hosts', []))}
    manifests, data, quality = {}, {}, []
    for name in projected_sources(config, supplied):
        src = supplied.get(name)
        if not isinstance(src, dict) or not isinstance(src.get('rows'), list):
            manifests[name] = {'status':'absent', 'from':None, 'through':None, 'days':0,
                               'limits':str((src or {}).get('error', 'export absent')) if isinstance(src,dict) else 'export absent'}
            data[name] = []
            continue
        meta = {k:v for k,v in src.items() if k not in ('rows', 'property_daily', 'breakdowns')}
        manifests[name] = meta
        data[name] = []
        try:
            left, right = max(start,civil(src['from'])), min(end,asof,civil(src['through']))
        except (ValueError, KeyError, TypeError):
            meta.update(status='partiel', days=0, limits='Période de couverture inconnue')
            quality.append(f'{name} : bornes absentes ou invalides, export écarté.')
            continue
        days = max(0,(right-left).days+1)
        meta.update(days=days, effective_from=str(left) if days else None,
                    effective_through=str(right) if days else None, access=src.get('access',src.get('mode','import local')),
                    status='complet' if left==start and right==end else 'partiel')
        if src.get('partial') not in (None,False) or src.get('error') or src.get('missing_days'):
            quality.append(f'{name} : lacune ou interruption déclarée par la source.')
            meta['status'] = 'partiel'
        ignored = 0
        seen = set()
        duplicates = 0
        for pos, row in enumerate(src['rows'],1):
            if not isinstance(row, dict):
                ignored += 1
                continue
            row = dict(row)
            if 'keys' in row and name in ('gsc','bing') and src.get('dimensions'):
                dims = src['dimensions']
                if len(dims)!=len(row['keys']):
                    ignored += 1
                    continue
                row.update(dict(zip(dims,row['keys'])))
                row['url'] = row.get('page')
            u = url_key(row.get('entry_url' if name=='crm' else 'url'))
            if not u or (allowed and urlsplit(u).hostname not in allowed):
                ignored += 1
                continue
            row['url'] = u
            if name in COUNTS and any(row.get(k) is not None and not num(row[k]) for k in COUNTS[name]):
                ignored += 1
                continue
            if name in SNAPSHOTS and any(k in row and not isinstance(row[k],typ) for k,typ in
                                         (('content',str),('traits',dict),('issues',list),('editorial_review',dict))):
                ignored += 1
                continue
            if name in SNAPSHOTS and any(not isinstance(i,dict) for i in row.get('issues',[])):
                ignored += 1
                continue
            when = row.get('entry_date' if name=='crm' else 'date')
            if when:
                try:
                    if not left <= civil(when) <= right:
                        continue
                except ValueError:
                    ignored += 1
                    continue
            elif name not in SNAPSHOTS or not days:
                ignored += 1
                continue
            if name in COUNTS:
                key = (row.get('event_id') or fingerprint(row))
                if key in seen:
                    duplicates += 1
                    continue
                seen.add(key)
            row['_source'] = f'{name}#rows/{pos}'
            data[name].append(row)
        if ignored or duplicates:
            meta['status'] = 'partiel'
            quality.append(f'{name} : {ignored} ligne(s) hors contrat, {duplicates} doublon(s) exclus.')
        meta['retained_rows'] = len(data[name])
    return manifests,data,quality


def gsc_property_totals(rows, manifest, month):
    """Agrégation indépendante au grain propriété/jour. Un export incohérent reste inutilisable."""
    unavailable = dict(status='indisponible', clicks=None, impressions=None, days=0)
    if rows is None:
        return dict(unavailable, limit='Export journalier par propriété absent.')
    if not isinstance(rows, list) or not rows:
        return dict(unavailable, limit='GSC propriété : tableau journalier vide ou invalide.')
    dates = set()
    try:
        first = date.fromisoformat(manifest['effective_from'])
        last = date.fromisoformat(manifest['effective_through'])
        for row in rows:
            keys = row.get('keys')
            if not isinstance(keys, list) or len(keys) != 1:
                raise ValueError('une date unique attendue dans keys')
            day = date.fromisoformat(keys[0])
            if day.isoformat() != keys[0] or not first <= day <= last:
                raise ValueError('date hors des bornes effectives ou format invalide')
            if day in dates:
                raise ValueError('date dupliquée')
            if not all(num(row.get(k)) for k in ('clicks','impressions')):
                raise ValueError('compte de clics ou d’impressions invalide')
            dates.add(day)
    except (ValueError, AttributeError, KeyError, TypeError, OverflowError) as exc:
        return dict(unavailable, limit=f'GSC propriété : export journalier rejeté ({exc}).')
    complete = len(dates) == last_day(month).day
    return {'status':'complet' if complete else 'partiel','from':str(min(dates)), 'through':str(max(dates)),
            'days':len(dates), 'clicks':total(rows,'clicks'), 'impressions':total(rows,'impressions')}


def search_metrics(rows):
    clicks, impressions = total(rows,'clicks'), total(rows,'impressions')
    position = None
    if impressions and all(num(r.get('position')) for r in rows):
        position = sum(r['position']*r['impressions'] for r in rows)/impressions
    segments = {}
    for key in ('brand','country','device','query'):
        grouped = defaultdict(list)
        for row in rows:
            grouped[str(row.get(key,'inconnu'))].append(row)
        segments[key] = {k:{'clicks':total(v,'clicks'),'impressions':total(v,'impressions')}
                         for k,v in sorted(grouped.items())}
    return dict(clicks=clicks, impressions=impressions, ctr=ratio(clicks,impressions),
                position=position, segments=segments)


def attribution(rows, meta, config, asof, quality):
    leads = defaultdict(list)
    invalid = 0
    for row in rows:
        if not isinstance(row.get('lead_id'),(str,int)) or isinstance(row['lead_id'],bool) or not str(row['lead_id']).strip() or not isinstance(row.get('status'),str) or row.get('status') not in QUALIFIED|{'pending','rejected','lost'}:
            invalid += 1
            continue
        try:
            entry = civil(row['entry_date'])
            requested = civil(row.get('submitted_at',row['entry_date']))
            delay = (requested-entry).days
            if requested > asof or delay < 0 or delay > int(config.get('attribution_days',30)):
                continue
        except (ValueError, TypeError):
            invalid += 1
            continue
        leads[str(row['lead_id'])].append(row)
    by_url, assists, assist_refs, conflicts = defaultdict(list), defaultdict(set), defaultdict(list), 0
    all_leads = []
    for ident, rows in sorted(leads.items()):
        rows.sort(key=lambda r:(r['entry_date'],r['url']))
        first = rows[0]
        first_urls = {r['url'] for r in rows if r['entry_date']==first['entry_date']}
        # Deux entrées indépartageables restent dans le total projet.
        entry_url = first['url'] if len(first_urls)==1 else None
        if not entry_url:
            conflicts += 1
        observations = []
        for row in rows:
            status = row['status']
            updated = row.get('status_at') or row.get('qualified_at') or row.get('updated_at') or meta.get('updated_at')
            try:
                if updated and civil(updated)>asof:
                    continue
                if updated and civil(updated)<civil(row['entry_date']):
                    raise ValueError('chronologie')
            except ValueError:
                invalid += 1
                continue
            observations.append((str(updated or ''),status,row))
        observations.sort(key=lambda t:t[0])
        if not observations:
            status, latest = 'pending',first
        else:
            when, status, latest = observations[-1]
            if len({s for d,s,r in observations if d==when})>1:
                conflicts += 1
                status = 'pending'
        lead = {'status':status,'segment':first.get('segment','inconnu'),
                'date':first['entry_date'], 'revenue':latest.get('revenue'),
                'currency':latest.get('currency',config.get('currency'))}
        all_leads.append(lead)
        if entry_url:
            by_url[entry_url].append(lead)
        for row in rows:
            assisted = row.get('assists') or []
            if not isinstance(assisted,list):
                invalid += 1
                continue
            for item in assisted:
                address = item.get('url') if isinstance(item,dict) else item
                u = url_key(address)
                if not u:
                    invalid += 1
                    continue
                if isinstance(item,dict):
                    try:
                        day = civil(item['date'])
                        start = civil(first['entry_date'])
                        last_touch = civil(row.get('submitted_at',row['entry_date']))
                        if not start <= day <= min(asof,last_touch,start+timedelta(days=int(config.get('attribution_days',30)))):
                            continue
                    except (KeyError,ValueError):
                        invalid += 1
                        continue
                if u!=entry_url and status in QUALIFIED and entry_url:
                    assists[u].add(ident)
                    assist_refs[u].append({'ref':row['_source'], 'date':item.get('date') if isinstance(item,dict) else None})

    if conflicts or invalid:
        quality.append(f'CRM : {conflicts} conflit(s) d’attribution ou de statut, {invalid} ligne(s) invalide(s).')
        meta['status'] = 'partiel'
    return by_url,assists,assist_refs,all_leads


def role_segments(rows):
    result = {}
    for field in ('channel','country','device','segment'):
        groups = defaultdict(list)
        for row in rows:
            groups[str(row.get(field,'inconnu'))].append(row)
        result[field] = {label:{k:total(rs,k) for k in ('visits','eligible','onward','events')}
                         for label,rs in sorted(groups.items())}
    return result


def lead_counts(leads, measured):
    if not measured:
        return dict.fromkeys(('leads','qualified','pending','won','opportunities','revenue'))
    won = [l for l in leads if l['status']=='won']
    currencies = {l['currency'] for l in won}
    revenue = total(won,'revenue') if len(currencies)==1 and None not in currencies else None
    return {'leads':len(leads), 'qualified':sum(l['status'] in QUALIFIED for l in leads),
            'pending':sum(l['status']=='pending' for l in leads),
            'won':len(won),'opportunities':sum(l['status'] in {'opportunity','won'} for l in leads),
            'revenue':revenue, 'currency':next(iter(currencies)) if revenue is not None else None}


class Structure(HTMLParser):
    def __init__(self):
        super().__init__()
        self.headings, self.links, self.forms = 0, [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ('h1','h2','h3'):
            self.headings += 1
        elif tag=='a' and dict(attrs).get('href'):
            self.links.append(dict(attrs)['href'])
        elif tag=='form':
            self.forms += 1


def editorial_change(doc, previous):
    """Une révision de livraison est distincte d'une modification de l'objet éditorial."""
    if not doc.get('version'):
        return 'version courante non observée'
    if not previous.get('version'):
        return 'première version observée'
    before = previous.get('content_fingerprint')
    after = doc.get('content_fingerprint')
    if before and after and previous.get('content_fingerprint_kind') == doc.get('content_fingerprint_kind'):
        return 'contenu métier inchangé' if before == after else 'modification du contenu établie'
    kind = doc.get('version_kind')
    if kind in {'editorial_revision','main_content_sha256','article_body_sha256'} and kind == previous.get('version_kind'):
        return ('contenu métier inchangé' if previous['version']==doc['version'] else 'modification du contenu établie')
    return 'changement éditorial non déterminé'


def control_due(value, cutoff):
    if value is True:
        return True
    try:
        return isinstance(value,str) and civil(value) <= cutoff
    except ValueError:
        return False


def review_page(doc, config, previous, signals, month):
    content = doc.get('content') or ''
    version = doc.get('version')
    profile = {k:config.get(k) for k in ('offer','audience','editorial_profile','conversion_definitions','country','language')}
    editorial = doc.get('editorial_review') or {}
    version_ref = [doc['version_kind'], version] if doc.get('version_kind') else version
    business_fp = doc.get('content_fingerprint')
    item = ['contenu métier',doc.get('content_fingerprint_kind'),business_fp] if business_fp else [version_ref,content]
    key = fingerprint([*item,profile,{k:doc.get(k) for k in
                       ('role','offer','audience','intent','next_action','goal','traits','context','brief','issues')}])
    same = key==previous.get('review_key')
    access = str(doc.get('status',''))
    if access.startswith(('3','4','5')) or not doc:
        return 'inaccessible',key,None
    if not content or not version:
        return 'partielle',key,None
    prior = previous.get('qualitative') or {}
    attestation = fingerprint(editorial) if editorial else None
    prior_attestation = prior.get('attestation_hash')
    if not prior_attestation and prior.get('review_evidence'):
        prior_attestation = fingerprint(prior['review_evidence'])
    if same and not signals and prior.get('review_evidence') and (not editorial or attestation==prior_attestation):
        excerpt = prior['review_evidence'].get('evidence')
        if previous.get('version')==version:
            return 'empreinte inchangée',key,prior
        if business_fp and previous.get('content_fingerprint')==business_fp and excerpt and excerpt in content:
            return 'empreinte inchangée',key,dict(prior,reused_content_fingerprint=business_fp,
                                                 prior_version=previous.get('version'))
    html = Structure()
    html.feed(str(content))
    exact = bool(isinstance(editorial.get('evidence'),str) and editorial['evidence'] and editorial['evidence'] in content
                 and editorial.get('version')==version and editorial.get('assessment'))
    instruction = 'Relire promesse, preuves, objections, CTA et passage à l’action selon Juge contenu.'
    if attestation and previous and attestation==prior_attestation and (signals or not same or not prior.get('review_evidence')):
        exact = False
        instruction = 'Revalider la relecture pour ce cycle et ses signaux. Fournir une attestation datée du mois.'
    if editorial.get('reviewed_month') and editorial['reviewed_month']!=month:
        exact = False
        instruction = 'La relecture fournie porte sur un autre mois. Obtenir une attestation pour ce cycle.'
    result = dict(headings=html.headings, link_destinations=html.links, forms=html.forms,attestation_hash=attestation,
                  review_evidence=editorial if exact else None,
                  excerpt=content[:240],next_step=None if exact else instruction)
    return ('relue' if exact else 'partielle'),key,result


def daily_totals(rows, key, date_key='date'):
    groups = defaultdict(list)
    for r in rows:
        if r.get(date_key):
            groups[str(r[date_key])[:10]].append(r)
    return {day:total(rs,key) for day,rs in groups.items()}


def comparisons(current, previous, manifests, reference, month):
    out = {}
    if not previous:
        return out
    for metric,source in COMPARE.items():
        value, prior = current['metrics'].get(metric), previous['metrics'].get(metric)
        metadata, earlier = manifests[source],reference.get('sources',{}).get(source,{})
        days, prev_days = metadata.get('days'),earlier.get('days')
        comparison = dict(current=value, prior=prior, period=reference.get('month'),
                          daily_current=ratio(value,days),daily_prior=ratio(prior,prev_days),
                          delta=value-prior if num(value) and num(prior) else None)
        if days and prev_days and metadata.get('effective_from') and earlier.get('effective_from'):
            left = max(civil(metadata['effective_from']).day,civil(earlier['effective_from']).day)
            right = min(civil(metadata['effective_through']).day,civil(earlier['effective_through']).day)
            if left<=right:
                def matching(page):
                    daily = page.get('daily',{}).get(metric,{})
                    vals = [v for k,v in daily.items() if left<=civil(k).day<=right]
                    return sum(vals) if vals and all(num(x) for x in vals) else None
                comparison['equivalent'] = {'first_day':left,'last_day':right,'current':matching(current),'prior':matching(previous)}
        out[metric] = comparison
    return out


def diagnostic(metrics, role, goal, issues, limit, version, status):
    if status.startswith('3'):
        return 'redirection', 'Vérifier la destination, le suivi de migration et le trafic historique.'
    if status in ('absente de l’inventaire courant','404','410'):
        return 'disparition à vérifier', 'Contrôler la réponse HTTP et l’usage antérieur avant toute décision.'
    if any(i.get('confirmed') and i.get('evidence') for i in issues):
        return 'incident confirmé','Reproduire le constat et exécuter le test de réception du dossier.'
    if metrics['pending']:
        return 'qualification ouverte','Relire la cohorte CRM à maturité.'
    if metrics['rate'] is None and role not in ('guide','comparatif'):
        return 'mesure incomplète','Rapprocher les visiteurs éligibles et la cohorte d’entrée CRM.'
    if role=='guide' and (metrics['onward'] or metrics['assists']):
        return 'contribution au parcours','Conserver le passage vers l’offre et suivre les demandes assistées.'
    k, target = goal.get('metric'),goal.get('target')
    if not limit and num(target) and num(metrics.get(k)) and metrics[k]>=target:
        return 'objectif observé atteint','Préserver la version et évaluer une amplification sur un public comparable.'
    if not limit and num(target) and num(metrics.get(k)):
        return 'objectif observé non atteint','Contrôler le premier point de rupture et les changements concomitants.'
    return 'observation','Conserver la version et contrôler au prochain cycle.'


def aggregate_issues(pages):
    from decisions import ticket_id
    groups = {}
    for page in pages:
        ids = []
        for issue in page.pop('_issues'):
            if not isinstance(issue,dict) or not issue.get('code') or not issue.get('evidence'):
                continue
            shared = bool(issue.get('confirmed') is True and issue.get('component'))
            ident = ticket_id(issue.get('key') or issue['code'],[page['url']],issue['component'] if shared else None)
            group = groups.setdefault(ident,dict(issue,id=ident,confirmed=shared or issue.get('confirmed') is True,
                                                 urls=[],evidence=[],proofs=[]))
            ids.append(ident)
            if page['url'] not in group['urls']:
                group['urls'].append(page['url'])
            ev = str(issue['evidence'])
            if ev not in group['evidence']:
                group['evidence'].append(ev)
            group['proofs'].append(dict(url=page['url'],version=page['version'],evidence=ev))
        page['issues'] = sorted(set(ids))
    return list(groups.values())


def cohort_stats(group):
    eligible = sum(g[1] for g in group)
    qualified = sum(g[2] for g in group)
    return dict(pages=len(group),eligible=eligible,qualified=qualified,rate=ratio(qualified,eligible),
                median=median([n/d for _,d,n in group]) if group else None)


def patterns(pages):
    """Comparer deux états connus d'un trait sur les versions exposées."""
    contexts = defaultdict(list)
    fields = ('role','offer','audience','age_band','context')
    for page in pages:
        contexts[tuple(str(page.get(k) or '') for k in fields)].append(page)
    found = []
    for context, candidates in sorted(contexts.items()):
        for trait in sorted({k for p in candidates for k in p['traits']}):
            groups,seg = {True:[],False:[]}, defaultdict(lambda:{True:[],False:[]})
            excluded = {}
            for p in candidates:
                url,metrics,value = p['url'],p['metrics'],p['traits'].get(trait)
                if not all(context):
                    excluded[url] = 'Contexte de comparaison incomplet.'
                elif not p['version'] or p['version']!=p['measured_version']:
                    excluded[url] = 'Version effectivement mesurée inconnue.'
                elif type(value) is not bool or metrics['rate'] is None or metrics['pending'] or not p['comparable']:
                    excluded[url] = 'Trait, qualification ou population non comparable.'
                else:
                    groups[value].append((url,metrics['eligible'],metrics['qualified']))
                    for label,nums in p['segments'].items():
                        if nums.get('eligible') and num(nums.get('qualified')):
                            seg[label][value].append((url,nums['eligible'],nums['qualified']))
            totals = {flag:cohort_stats(group) for flag,group in groups.items()}
            expr = dict(trait=trait,context=dict(zip(fields,context)),exclusions=excluded,
                        groups={'present':totals[True],'absent':totals[False]},segments={},counterexamples=[],
                        status='indécidable', conclusion='Renseigner les deux états du trait et les versions mesurées.')
            found.append(expr)
            if not all(groups.values()):
                continue
            diff = totals[True]['rate']-totals[False]['rate']
            segment_diffs = []
            comparable_segments = True
            for label,sg in sorted(seg.items()):
                with_trait,without = cohort_stats(sg[True]),cohort_stats(sg[False])
                expr['segments'][label] = dict(present=with_trait,absent=without)
                if label!='inconnu' and all(sg.values()):
                    segment_diffs.append(with_trait['rate']-without['rate'])
                else:
                    comparable_segments = False
            dominant = max(groups[True]+groups[False],key=lambda t:t[1])[0]
            trimmed = [cohort_stats([i for i in groups[flag] if i[0]!=dominant]) for flag in (True,False)]
            sensitivity = (trimmed[0]['rate']-trimmed[1]['rate']) if all(r['pages'] for r in trimmed) else None
            expr['without_dominant'] = dict(removed=dominant,difference=sensitivity)
            expr['counterexamples'] = [u for flag in (True,False) for u,d,n in groups[flag]
                                       if (n/d-totals[not flag]['median'])*(1 if flag else -1)*diff<=0]
            if segment_diffs and all(diff*x<0 for x in segment_diffs):
                expr.update(status='inversion par segment',conclusion='Le sens de l’écart s’inverse dans chaque segment comparable. Écarter la généralisation.')
            elif (not comparable_segments or not segment_diffs or sensitivity is None or sensitivity*diff<=0
                  or any(x*diff<=0 for x in segment_diffs)):
                expr.update(status='signal exploratoire',conclusion='Signal sensible à la composition ou à la page dominante. Recruter des pages comparables.')
            else:
                expr.update(status='hypothèse à tester',conclusion='Association observationnelle à vérifier sur une autre cohorte.',
                            experiment=dict(change=f"Modifier uniquement le trait « {trait} ».",control='Pages comparables conservant la version actuelle.',
                                            baseline=expr['groups'],kpi='Demandes qualifiées / visiteurs éligibles',
                                            guardrail='Complétions du formulaire, erreurs, recul des pages témoins.',
                                            duration='Un cycle civil entier suivi de la fenêtre de qualification.',
                                            success='Fixer le gain minimal métier avant répartition. Comparer avec le témoin à maturité.',
                                            stop='Interrompre si incident confirmé ou modification concurrente de la mesure.'))
    return found


def interval(n, d):
    """Intervalle de Wilson 95 %, descriptif, unité d'analyse visiteurs éligibles."""
    if not num(n) or not num(d) or not d or n>d:
        return None
    p,z = n/d,1.959964
    den = 1+z*z/d
    centre = (p+z*z/(2*d))/den
    half = z*math.sqrt(p*(1-p)/d+z*z/(4*d*d))/den
    return [max(0.,centre-half),min(1.,centre+half)]


def analyse(config, inputs, previous, month, asof, only_url=None):
    asof = civil(asof)
    previous = previous or {}
    if previous.get('domain') and previous['domain']!=config.get('domain'):
        raise ValueError('Le registre historique appartient à un autre domaine.')
    manifests,data,quality = load_sources(config,inputs.get('sources',{}),month,asof)
    index = defaultdict(lambda:defaultdict(list))
    for source,rows in data.items():
        for row in rows:
            index[row['url']][source].append(row)
    prev_pages = {r['url']:r for r in previous.get('pages',[])}
    leads,assists,assist_refs,all_leads = attribution(data['crm'],manifests['crm'],config,asof,quality)
    crm = manifests['crm']
    complete_cohort = bool(crm.get('exhaustive') is True and crm['status']=='complet')
    global_leads = lead_counts(all_leads, bool(all_leads) or complete_cohort)
    due = last_day(month)+timedelta(days=int(config.get('qualification_days',30)))
    updated = crm.get('updated_at') or crm.get('through')
    try:
        mature = bool(updated and min(civil(updated),asof)>=due)
    except ValueError:
        mature = False
    commercial_status = ('inconnue' if crm['status']=='absent' else
                         'mature' if mature and crm['status']=='complet' and not global_leads['pending'] else 'en attente')
    commercial = dict(status=commercial_status, mature_on=str(due), pending=global_leads['pending'])
    business = dict(global_leads, eligible=total(data['analytics'],'eligible'),
                    visits=total(data['analytics'],'visits'), clicks=total(data['gsc'],'clicks'))
    gsc_source = inputs.get('sources', {}).get('gsc') or {}
    daily = gsc_source.get('property_daily') if isinstance(gsc_source, dict) else None
    property_report = gsc_property_totals(daily, manifests['gsc'], month)
    business['gsc_property'] = property_report
    business['impressions'] = total(data['gsc'], 'impressions')
    if daily is not None and property_report['status'] == 'indisponible':
        quality.append(property_report['limit'])
    urls = sorted(set(index)|set(prev_pages))
    # Les pages apparaissant seulement comme assistances appartiennent au domaine autorisé.
    hosts = {urlsplit(u).hostname for u in urls}
    urls = sorted(set(urls)|{u for u in assists if urlsplit(u).hostname in hosts})
    pages = []
    prev_month = str(civil(month+'-01')-timedelta(days=1))[:7]
    adjacent = previous.get('month')==prev_month
    stable_sample = None
    stable = sorted({row["url"] for row in [*data["cms"], *data["versions"]]
                     if str(row.get("status")) == "200" and row.get("version") and
                     row["version"] == prev_pages.get(row["url"], {}).get("version")})
    if stable:
        start = civil(month+"-01")
        stable_sample = stable[(start.year*12 + start.month) % len(stable)]
    best_volume = max((len([l for l in group if l['status'] in QUALIFIED]) for group in leads.values()),default=0)
    if only_url is not None:
        urls = [u for u in urls if u == only_url]
    for u in urls:
        sources,prev = index[u],prev_pages.get(u,{})
        # Les métadonnées de stratégie peuvent décrire un objectif. Seule une
        # observation de version ou du CMS atteste ce qui est actuellement servi.
        docs = sorted(sources['versions']+sources['cms'],key=lambda r:r.get('date') or '')
        doc = {}
        captured = {}
        for r in docs:
            # La nature de la référence appartient à la ligne qui porte sa valeur.
            # Une autre capture peut fournir un SHA alors que la précédente nommait un déploiement.
            if 'version' in r:
                doc['version_kind'] = r.get('version_kind')
                doc['content_fingerprint'] = r.get('content_fingerprint')
                doc['content_fingerprint_kind'] = r.get('content_fingerprint_kind')
                source = manifests[r['_source'].split('#',1)[0]]
                day = r.get('date') or (source.get('through') if source.get('from')==source.get('through') else None)
                captured = dict(date=day,title=r.get('title'),traits=r.get('traits',{}))
            doc.update({k:v for k,v in r.items() if k not in ('version_kind','content_fingerprint','content_fingerprint_kind')})
        project = {}
        for r in sources['strategy']:
            project.update(r)
        project.update(doc)
        historical_status = ('absente de l’inventaire courant' if manifests['cms']['status']=='complet'
                             else 'inventaire actuel indisponible')
        status = str(doc.get('status','inventoriée' if doc else 'accès à vérifier' if any(rows for name,rows in sources.items() if name != 'cycle_inventory') else historical_status))
        role = project.get('role') or prev.get('role') or 'inconnu'
        analytics = sources['analytics']
        counts = lead_counts(leads[u],bool(leads[u]) or complete_cohort)
        search = search_metrics(sources['gsc'])
        metrics = dict(counts,**{k:v for k,v in search.items() if k!='segments'})
        metrics.update({k:total(analytics,k) for k in COUNTS['analytics']})
        metrics.update({k:total(sources['behavior'],k) for k in COUNTS['behavior']})
        metrics.update({k:total(sources['geo'],k) for k in COUNTS['geo']})
        metrics['assists'] = len(assists[u]) if assists[u] or complete_cohort else None
        metrics['rate'] = ratio(metrics['qualified'],metrics['eligible'])
        limits = []
        source_analytics = manifests['analytics']
        aligned = (crm.get('effective_from'),crm.get('effective_through'))==(source_analytics.get('effective_from'),source_analytics.get('effective_through'))
        declared = config.get('conversion_definitions',{}).get('cohort') if isinstance(config.get('conversion_definitions',{}),dict) else None
        cohort = crm.get('cohort')
        aligned = bool(aligned and crm.get('exhaustive') is True and cohort and cohort==source_analytics.get('cohort') and (not declared or declared==cohort))
        if metrics['rate'] is not None and not aligned:
            limits.append('La même cohorte de visiteurs éligibles doit être attestée dans Analytics et le CRM.')
        for key in ('scope','channel','cohort','filters','timezone'):
            if crm.get(key)!=source_analytics.get(key):
                aligned = False
        if metrics['rate'] is not None and (metrics['rate']>1 or not aligned or
                (num(metrics['eligible']) and num(metrics['leads']) and metrics['leads']>metrics['eligible'])):
            metrics['rate'] = None
            limits.append('Dénominateur Analytics et cohorte CRM incompatibles.')
        if crm['status']!='absent' and num(metrics['events']) and metrics['leads']!=metrics['events'] and metrics['leads'] is not None:
            limits.append('Écart entre les événements formulaire et les demandes dédupliquées. Vérifier répétitions et consentement.')
        if source_analytics.get('consent_change') or source_analytics.get('tracking_change'):
            limits.append('Changement de collecte Analytics. Isoler les observations avant et après.')
        metrics['interval_95'] = interval(metrics['qualified'],metrics['eligible']) if metrics['rate'] is not None else None
        metrics['onward_rate'] = ratio(metrics['onward'],metrics['visits'])
        metrics['completion_rate'] = ratio(metrics['completions'],metrics['form_starts'])
        goal = project.get('goal') or {}
        if not isinstance(goal,dict):
            goal = {}
        goal_metric = goal.get('metric')
        if goal_metric=='rate' and metrics['interval_95'] and num(goal.get('target')):
            low,high = metrics['interval_95']
            if low<=goal['target']<=high:
                limits.append('Intervalle du taux compatible avec des résultats des deux côtés de l’objectif.')
        if commercial_status!='mature' and goal_metric in ('qualified','leads','rate','won','revenue'):
            limits.append('Cohorte commerciale encore ouverte ou incomplète.')
        if goal_metric in COMPARE and manifests[COMPARE[goal_metric]]['status']!='complet':
            limits.append('Source du KPI incomplète.')
        if crm['status']=='absent':
            limits.append('Export CRM absent.')
        if not analytics:
            limits.append('Aucune ligne Analytics pour cette page.')
        segment_rows = defaultdict(list)
        segment_leads = defaultdict(list)
        for r in analytics:
            segment_rows[str(r.get('segment','inconnu'))].append(r)
        for lead in leads[u]:
            segment_leads[str(lead['segment'])].append(lead)
        segments = {s:dict(eligible=total(segment_rows[s],'eligible'),
                           **lead_counts(segment_leads[s],bool(segment_leads[s]) or complete_cohort))
                    for s in sorted(set(segment_rows)|set(segment_leads))}
        source_refs = {s:[r['_source'] for r in rs] for s,rs in sources.items() if rs}
        if assist_refs[u]:
            source_refs['crm'] = sorted(set(source_refs.get('crm',[]))|{r['ref'] for r in assist_refs[u]})
        direct_measurement = any(sources[name] for name in (*COUNTS,'crm')) or bool(assist_refs[u])
        reasons = []
        content_change = editorial_change(doc,prev)
        if content_change=='première version observée':
            reasons.append('première observation de cette version')
        elif content_change=='modification du contenu établie':
            reasons.append(content_change)
        if adjacent:
            old = prev.get('metrics',{})
            if any(num(old.get(k)) and num(metrics[k]) and metrics[k]<old[k] for k in ('clicks','qualified','onward')):
                reasons.append('baisse observée')
        if u==stable_sample:
            reasons.append('échantillon tournant')
        if best_volume and metrics['qualified']==best_volume:
            reasons.append('meilleure contribution qualifiée')
        due_test = control_due(doc.get('test_due'), min(asof,last_day(month)))
        if due_test:
            reasons.append('test arrivé à échéance')
        if doc.get('issues') or set(limits)-set(prev.get('limits',[])):
            reasons.append('écart, limite ou contrôle dû')
        review,review_key,qualitative = review_page(project if doc else {},config,prev,reasons,month)
        if review=='empreinte inchangée' and not qualitative.get('review_evidence'):
            review='partielle'
        if not doc and status!='absente de l’inventaire courant':
            review='partielle'
        raw_issues = doc.get('issues') or []
        verdict,check = diagnostic(metrics,role,goal,raw_issues,limits,doc.get('version'),status)
        page = dict(url=u,role=role,title=doc.get('title'),version=doc.get('version'),version_kind=doc.get('version_kind'),status=status,review=review,review_key=review_key,
                    qualitative=qualitative,review_reasons=reasons,metrics=metrics,verdict=verdict,next_check=check,
                    sources=list(source_refs),source_refs=source_refs,limits=limits,segments=segments,
                    measured_directly=direct_measurement,assist_evidence=assist_refs[u],
                    comparable=bool(commercial_status=='mature' and source_analytics['status']=='complet' and aligned
                                    and not source_analytics.get('consent_change') and not source_analytics.get('tracking_change')),
                    search=dict(gsc=search,bing=search_metrics(sources['bing'])),analytics_segments=role_segments(analytics),goal=goal,
                    goal_origin=project.get('goal_origin','brief importé' if goal else 'inconnu'),
                    target_url=doc.get('target_url'),traits=doc.get('traits') or {},_issues=raw_issues)
        page['content_snapshot'] = captured
        page.update(content_fingerprint=doc.get('content_fingerprint'), content_fingerprint_kind=doc.get('content_fingerprint_kind'),
                    content_change=content_change,test_due=due_test,publication=None)
        publication_day = doc.get('published_at') or doc.get('first_published_at')
        if publication_day:
            try:
                published = civil(publication_day)
                if published.isoformat()[:7]==month and published<=asof:
                    page['publication'] = {'date':str(published),'preuve':doc.get('publication_evidence') or doc.get('_source')}
            except ValueError:
                pass
        for key in ('offer','audience','age_band','context','intent','next_action','measured_version','distribution','logical_id',
                    'language','buying_stage','brief','preserve'):
            page[key] = project.get(key,config.get(key))
        metric = goal.get('metric') or {'guide':'onward_rate','formulaire':'completion_rate','comparatif':'assists'}.get(role,'rate')
        denominator = {'onward_rate':'visits','completion_rate':'form_starts','rate':'eligible'}.get(metric)
        numerator = {'onward_rate':'onward','completion_rate':'completions','rate':'qualified'}.get(metric,metric)
        if prev and not doc:
            page['version_change']='version actuelle à contrôler'
        elif not prev.get('version'):
            page['version_change']='première version observée' if page.get('version') else 'version non observée'
        elif prev.get('version_kind')!=page['version_kind']:
            page['version_change']='références de version non comparables'
        elif prev.get('version')!=page['version']:
            page['version_change']='version différente observée'
        elif prev.get('review_key')!=page['review_key']:
            page['version_change']='contexte ou contenu modifié sous la même version'
        else:
            page['version_change']='version inchangée'
        page['deployment_refs'] = [{k:r[k] for k in ('_source','version','version_kind','date','evidence') if k in r}
                                   for r in sources['deployments']]
        page['kpi'] = dict(metric=metric,numerator=metrics.get(numerator),denominator=metrics.get(denominator),
                           value=metrics.get(metric),target=goal.get('target'),origin=page['goal_origin'] if goal else 'reconstruit selon le rôle')
        page['daily'] = {k:daily_totals(sources[source],k) for k,source in COMPARE.items() if source!='crm'}
        days = Counter(l['date'][:10] for l in leads[u])
        qualified_days = Counter(l['date'][:10] for l in leads[u] if l['status'] in QUALIFIED)
        page['daily']['leads'] = dict(days)
        page['daily']['qualified'] = {d:qualified_days[d] for d in days}
        page['comparison'] = comparisons(page,prev,manifests,previous,month) if adjacent else {}
        page['history'] = dict(prev.get('history',{}))
        if prev and previous.get('month'):
            page['history'][previous['month']] = {key:prev.get(key) for key in ('version','version_kind','content_fingerprint','content_fingerprint_kind','content_change','status','metrics','review_key','verdict')}
        prior_year = str(civil(month+'-01').year-1)+month[4:]
        page['year_ago'] = page['history'].get(prior_year)
        page['trend'] = [{'month':k,**{m:v.get('metrics',{}).get(m) for m in COMPARE}} for k,v in sorted(page['history'].items())]
        pages.append(page)
    issues = aggregate_issues(pages)
    counts = Counter(p['review'] for p in pages)
    coverage = dict(total=len(pages),measured=sum(p['measured_directly'] for p in pages),
                    reviewed=counts['relue'],cached=counts['empreinte inchangée'],partial=counts['partielle'],inaccessible=counts['inaccessible'])
    queue = [dict(url=p['url'],version=p['version'],review_key=p['review_key'],reasons=p['review_reasons'],
                  evidence=p['source_refs'],next_check=(p['qualitative'] or {}).get('next_step') or p['next_check'])
             for p in pages if p['review']=='partielle']
    result = dict(month=month,asof=str(asof),domain=config.get('domain'),pages=pages,sources=manifests,coverage=coverage,quality=quality,
                  business=business,commercial=commercial,patterns=patterns(pages),issues=issues,review_queue=queue)
    from comparaison import enrichir_acquisition
    from portefeuille import enrich
    enrichir_acquisition(result, gsc_source if isinstance(gsc_source,dict) else {}, config)
    enrich(result, inputs, data, config, previous)
    from resultats_pages import import_role_results
    import_role_results(result,inputs)
    from signaux import enrichir_signaux
    enrichir_signaux(result)
    return result


def gsc_export(session, property_name, month, through, dimensions=('date','page')):
    """Relevé Search Console du mois, en lecture seule.

    Le client authentifié et la dernière date *vérifiée* sont fournis par
    l'appelant. Aucun compte machine n'est découvert ou utilisé implicitement.
    """
    from gsc_lecture import fetch
    start = civil(month+'-01')
    end = min(last_day(month),civil(through))
    if end<start or 'date' not in dimensions or 'page' not in dimensions:
        raise ValueError('Dates ou dimensions GSC incompatibles avec la revue.')
    response = fetch(session,property_name,str(start),str(end),list(dimensions))
    return {'from':str(start),'through':str(end),'property':property_name,'access':'Search Console API en lecture seule',
            'dimensions':list(dimensions),'units':['clicks','impressions','position'],'rows':response}
