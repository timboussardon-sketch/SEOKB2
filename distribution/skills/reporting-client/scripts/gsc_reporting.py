"""Collecte les fenêtres standard du reporting client et le périmètre IA Google."""

import argparse
import calendar
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
import json
from pathlib import Path
from urllib.error import HTTPError

from gsc_avant_apres import CREDS, query, token


def previous_year(day):
    year = day.year - 1
    return day.replace(year=year, day=min(day.day, calendar.monthrange(year, day.month)[1]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('site', help='Propriété Search Console')
    parser.add_argument('dossier', type=Path)
    parser.add_argument('--au', type=date.fromisoformat, help='Date d’arrêt incluse, par défaut dernière date définitive')
    parser.add_argument('--pays', help='Code ISO alpha-3, pour une vue du marché principal')
    parser.add_argument('--pivot', type=date.fromisoformat, help='Date documentée de début de la prestation')
    parser.add_argument('--creds', type=Path, default=CREDS, help='Identifiants OAuth Search Console')
    args = parser.parse_args()

    credentials = token(args.creds)
    today = date.today()
    available = query(args.site, credentials, today - timedelta(days=14), today, ['date'])
    if not available:
        parser.error('Aucune donnée Web définitive sur les 15 derniers jours. Vérifier la propriété et la collecte.')
    latest = max(date.fromisoformat(row['keys'][0]) for row in available)
    end = args.au or latest
    if end > latest:
        parser.error(f'Dernière date définitive Web disponible : {latest}.')

    periods = {}
    for size in (28, 91):
        start = end - timedelta(days=size - 1)
        periods[f'{size}_precedent'] = (start - timedelta(days=size), start - timedelta(days=1))
        periods[f'{size}_recent'] = (start, end)
    first, last = periods['91_recent']
    periods['91_an_dernier'] = (previous_year(first), previous_year(last))

    scopes = ('overall', 'generativeAi')
    payloads = {
        scope: {period: {} for period in periods if scope == 'overall' or period != '91_an_dernier'}
        for scope in scopes
    }
    views = {'total': [], 'jours': ['date'], 'pages': ['page'], 'pays': ['country'],
             'appareils': ['device'], 'requetes': ['query']}
    if args.pays:
        views['marche'] = []

    tasks = []
    for scope, windows in payloads.items():
        for period in windows:
            for view, dimensions in views.items():
                if view in ('total', 'jours', 'marche'):
                    tasks.append((scope, period, view, dimensions))
                elif scope == 'generativeAi' and period.endswith('_recent') and view in ('pages', 'pays', 'appareils'):
                    tasks.append((scope, period, view, dimensions))
                elif scope == 'overall' and period.startswith('28_') and view in ('pages', 'requetes'):
                    tasks.append((scope, period, view, dimensions))

    def fetch(task):
        scope, period, view, dimensions = task
        start, stop = periods[period]
        filters = [{'dimension': 'country', 'operator': 'equals', 'expression': args.pays.upper()}] if view == 'marche' else None
        if scope == 'generativeAi' and start < date(2026, 5, 18):
            return task, {'statut': 'historique_insuffisant', 'premiere_date_possible': '2026-05-18'}
        try:
            rows = query(args.site, credentials, start, stop, dimensions, filters, scope=scope)
        except HTTPError as error:
            if scope != 'generativeAi' or error.code not in (400, 403, 404):
                raise
            return task, {'statut': 'non_disponible', 'http': error.code}
        return task, {'statut': 'ok' if rows else 'aucune_ligne', 'lignes': rows}

    with ThreadPoolExecutor(4) as workers:
        for (scope, period, view, _), data in workers.map(fetch, tasks):
            payloads[scope][period][view] = data

    report = {
        'site': args.site, 'type': 'web', 'releve_le': str(today),
        'derniere_date_web_definitive': str(latest), 'arrete_au': str(end),
        'pivot': str(args.pivot) if args.pivot else None,
        'pays_principal': args.pays.upper() if args.pays else None,
        'periodes': {name: [str(d) for d in dates] for name, dates in periods.items()},
        'resultats': payloads,
    }
    args.dossier.mkdir(parents=True, exist_ok=True)
    output = args.dossier / 'gsc-reporting.json'
    output.write_text(json.dumps(report, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f'{output} · Web arrêté au {end} · 28 jours, 91 jours, IA générative')


if __name__ == '__main__':
    main()
