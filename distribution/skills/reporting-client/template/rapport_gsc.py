"""Génère les tableaux, points à retenir et courbes GSC dans le format du reporting client."""

import argparse
from datetime import date, timedelta
from html import escape
import json
from math import ceil, floor, log10
from pathlib import Path

from rapport_pdf import dec, delta, document, n, points_a_retenir, rendre, table

AI_HELP = 'https://support.google.com/webmasters/answer/16984139?hl=fr'
COUNTS = ('clicks', 'impressions', 'ctr', 'position')
METRICS = ('Clics', 'Impressions', 'CTR', 'Position moyenne')
CHARTS = list(zip(COUNTS, METRICS))
STYLE_GSC = ('figure.chart svg{display:block;width:100%;height:126pt}td,th{overflow-wrap:anywhere}'
             'h2:first-child{margin-top:0}.points-a-retenir li{margin:5px 0}')


def first_row(view):
    return next(iter(view.get('lignes', [])), {})


def values(row):
    return [row.get(key) for key in COUNTS]


def printable(index, value):
    if value is None:
        return '—'
    if index < 2:
        return n(value)
    return dec(value * 100, 2) + ' %' if index == 2 else dec(value, 2)


def dates(pair):
    return ' – '.join(date.fromisoformat(day).strftime('%d/%m/%Y') for day in pair)


def trend(rows, period, key, label, pivot):
    start, end = map(date.fromisoformat, period)
    factor = 100 if key == 'ctr' else 1
    day_count = (end - start).days
    by_day = {date.fromisoformat(row['keys'][0]): row[key] * factor for row in rows if row.get(key) is not None}
    if not by_day:
        return None
    low = min(by_day.values()) if key == 'position' else 0
    high = max(by_day.values())
    scale = 10 ** floor(log10((high - low) / 4)) if high > low else 1
    step = next(c * scale for c in (1, 2, 5, 10) if c * scale >= (high - low) / 4)
    bottom, top = floor(low / step) * step, ceil(high / step) * step
    top = max(top, bottom + step)
    x = lambda day: 63 + 813 * (day - start).days / max(day_count, 1)
    y = lambda value: 39 + 176 * ((value - bottom) if key == 'position' else (top - value)) / (top - bottom)
    title = escape(label)
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 256" role="img" aria-label="{title}">',
           '<rect width="900" height="256" fill="white"/>',
           f'<text x="3" y="18" fill="#2956b2" font-family="system-ui, sans-serif" font-size="16" font-weight="600">{title}</text>']

    def text(x_coord, y_coord, label, align='middle'):
        return f'<text x="{x_coord:.1f}" y="{y_coord:.1f}" text-anchor="{align}" fill="#50586a" font-family="system-ui, sans-serif" font-size="13">{label}</text>'

    for i in range(round((top-bottom)/step) + 1):
        value = bottom + i*step
        y_pos = y(value)
        tick = n(value) if float(value).is_integer() else dec(value, max(1, -floor(log10(step))))
        svg.extend([f'<path d="M63 {y_pos:.1f}H876" stroke="#e5e7eb"/>', text(55,y_pos+4,tick,'end')])
    for offset in sorted({round(i*day_count/6) for i in range(7)}):
        day = start + timedelta(days=offset)
        svg.append(text(x(day),240,day.strftime('%d/%m')))
    pivot_date = date.fromisoformat(pivot) if pivot else None
    if pivot_date and start <= pivot_date <= end:
        marker = x(pivot_date)
        svg.append(f'<path d="M{marker:.1f} 35V215" stroke="#16794b" stroke-dasharray="5 4"/>')
        svg.append(text(marker + 7 if marker < 450 else marker - 7,33,'Début du mandat','start' if marker < 450 else 'end'))
    previous = None
    for day, value in sorted(by_day.items()):
        color = '#16794b' if pivot_date and day >= pivot_date else '#2f4fe0'
        if previous and day-previous[0] == timedelta(days=1):
            svg.append(f'<path d="M{x(previous[0]):.1f} {y(previous[1]):.1f}L{x(day):.1f} {y(value):.1f}" stroke="{color}" stroke-width="2.2"/>')
        svg.append(f'<circle cx="{x(day):.1f}" cy="{y(value):.1f}" r="1.25" fill="{color}"/>')
        previous = (day,value)
    return ''.join(svg) + '</svg>'


def blocs_gsc(report, assets):
    """Retourne les points à retenir et les blocs GSC en HTML et Markdown."""
    overview, ai = (report['resultats'][scope] for scope in ('overall','generativeAi'))
    periods = report['periodes']
    points, markup, markdown = [], [], []
    assets.mkdir(parents=True, exist_ok=True)

    def heading(title, level=2, page=False):
        cls = ' class="brk"' if page else ''
        markup.append(f'<h{level}{cls}>{escape(title)}</h{level}>')
        markdown.extend(['#'*level+' '+title,''])

    def paragraph(text):
        markup.append(f'<p>{escape(text)}</p>')
        markdown.extend([text,''])

    def grid(headers, rows):
        markup.append(table(headers, [[(escape(c[0]),c[1]) if isinstance(c,tuple) else escape(c) for c in row] for row in rows], 'small'))
        md_row = lambda row: '| ' + ' | '.join((c[0] if isinstance(c,tuple) else c).replace('|', '\\|') for c in row) + ' |'
        markdown.extend([md_row(headers),md_row(['---']*len(headers)),*(md_row(row) for row in rows),''])

    def chart(dataset, key, label, filename):
        svg = trend(dataset.get('jours',{}).get('lignes',[]),periods['91_recent'],key,label,report.get('pivot'))
        if svg is None:
            paragraph(f'{label} · série quotidienne indisponible.')
            return
        (assets/filename).write_text(svg,encoding='utf-8')
        markup.append('<figure class="chart">'+svg+'</figure>')
        markdown.extend([f'![{label}]({assets.name}/{filename})',''])

    def summary(size, before, current):
        if before.get('clicks') is not None and current.get('clicks') is not None:
            points.append((f'Recherche Web sur {size} jours', f'{n(current["clicks"])} clics contre {n(before["clicks"])} sur la période précédente.'))

    heading('Performances Search Console')
    for size in (28,91):
        a,b = f'{size}_precedent',f'{size}_recent'
        before,current = (first_row(overview[key]['total']) for key in (a,b))
        heading('28 derniers jours' if size == 28 else 'Trois derniers mois · 91 jours',3)
        headers = ['Indicateur',dates(periods[a]),dates(periods[b]),'Écart']
        last_year = first_row(overview['91_an_dernier']['total']) if size == 91 else {}
        if last_year:
            headers.append('Même période en '+periods['91_an_dernier'][0][:4])
        rows = []
        for i,(label,start,end,year) in enumerate(zip(METRICS,values(before),values(current),values(last_year))):
            multiplier = 100 if i == 2 else 1
            kind = ('abs','abs','pt','pos')[i]
            change = delta(start*multiplier if start is not None else None,end*multiplier if end is not None else None,kind,2)
            rows.append([label,printable(i,start),printable(i,end),change]+([printable(i,year)] if last_year else []))
        grid(headers,rows)
        summary(size,before,current)
        if report.get('pays_principal'):
            local_before,local_now = (first_row(overview[k].get('marche',{})) for k in (a,b))
            if 'clicks' in local_before and 'clicks' in local_now:
                paragraph(f'Marché {report["pays_principal"]} · {n(local_now["clicks"])} clics contre {n(local_before["clicks"])}.')
    if report.get('pivot'):
        paragraph(f'Démarrage du mandat le {date.fromisoformat(report["pivot"]):%d/%m/%Y}. Les écarts sur ces fenêtres décrivent la visibilité observée.')
    heading('Courbes quotidiennes sur trois mois',page=True)
    for key, label in CHARTS:
        chart(overview['91_recent'],key,label+' par jour'+(' (%)' if key=='ctr' else ''),f'gsc-{key}.svg')

    heading('IA générative dans Google Search',page=True)
    paragraph('Aperçus IA et Mode IA. Ces clics sont déjà inclus dans les totaux de la recherche Web.')
    rows = []
    for key,scope in ai.items():
        view = scope['total']
        result = first_row(view)
        web = first_row(overview[key]['total'])
        if result:
            share = dec(100*result['clicks']/web['clicks'],1)+' %' if web.get('clicks') else '—'
            rows.append([dates(periods[key]),*(printable(i,v) for i,v in enumerate(values(result)[:3])),share])
        else:
            reason = {'aucune_ligne':'Aucune ligne renvoyée','historique_insuffisant':'Hors historique IA',
                      'non_disponible':f'Accès IA indisponible (HTTP {view.get("http","—")})'}.get(view['statut'],'Indisponible')
            rows.append([dates(periods[key]),'—','—','—',reason])
    grid(['Période','Clics IA','Impressions IA','CTR IA','Part des clics Web'], rows)
    last_ai = first_row(ai['91_recent']['total'])
    if last_ai:
        points.append(('IA générative de Google', f'{n(last_ai["clicks"])} clics et {n(last_ai["impressions"])} impressions en 91 jours.'))
    pages = ai['91_recent'].get('pages',{}).get('lignes',[])
    if pages:
        heading('Pages visibles dans les réponses IA sur trois mois',3)
        top = sorted(pages,key=lambda row:(-row['clicks'],-row['impressions'],row['keys'][0]))[:5]
        grid(['Page','Clics IA','Impressions IA'],[[row['keys'][0],n(row['clicks']),n(row['impressions'])] for row in top])
    chart(ai['91_recent'],'impressions','Impressions IA Google par jour','gsc-impressions-ia.svg')
    markup.append(f'<p><a href="{AI_HELP}">Documentation officielle du rapport IA de Google</a></p>')
    markdown.extend([f'[Documentation officielle du rapport IA de Google]({AI_HELP})',''])
    return points, ''.join(markup), '\n'.join(markdown)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('releve',type=Path)
    parser.add_argument('sortie',type=Path)
    parser.add_argument('--client')
    parser.add_argument('--pdf',action='store_true',help='Imprimer aussi le volet GSC avec Chrome')
    args = parser.parse_args()
    report = json.loads(args.releve.read_text(encoding='utf-8'))
    site = report['site']
    client = args.client or site
    end = report['arrete_au']
    points, body, markdown = blocs_gsc(report,args.sortie/'courbes-gsc')
    title = 'Reporting Search Console'
    if not points:
        points = [('Données indisponibles', 'Aucun total Web ou IA n’a été fourni pour les fenêtres comparées.')]
    resume = '\n'.join(f'- **{label}.** {detail}' for label, detail in points)
    collected = date.fromisoformat(report['releve_le'])
    frontmatter = (f'---\ntype: audit\ntitle: {title}\ncreated: {collected}\nupdated: {collected}\n'
                   'tags: [reporting, gsc]\nconfidence: medium\nstatus: draft\n---\n\n')
    (args.sortie/'reporting-gsc.md').write_text(
        frontmatter+f'# {title}\n\nSite : {site} · données au {end}\n\n## Points à retenir\n\n{resume}\n\n{markdown}',encoding='utf-8')
    html = document(client,site,'28 jours et 3 mois',f'Données au {end}','Google Search Console',report['releve_le'],
                    points_a_retenir(points)+body,STYLE_GSC)
    html_path = args.sortie/'reporting-gsc.html'
    if args.pdf:
        rendre(html,html_path,args.sortie/'reporting-gsc.pdf')
    else:
        html_path.write_text(html,encoding='utf-8')
    print(html_path)


if __name__ == '__main__':
    main()
