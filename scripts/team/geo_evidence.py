"""GEO receipts and metrics. All aggregation is local and deterministic."""
from collections import Counter
from datetime import datetime
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from evidence import digest, phase_inputs, site_key

MODES = ('public_ui', 'api_search', 'api_model')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def cells(panel):
    protocol = panel['protocol']
    return [(q['id'], engine, n) for q in panel['questions'] for engine in protocol['engines']
            for n in range(1, protocol['repetitions'] + 1)]


def cell(row):
    return row['question_id'], row['engine'], row['repetition']


def project_rows(panel, rows, approved_files):
    seen = {}
    for row in rows:
        key = cell(row)
        require(key not in seen and key in cells(panel), 'Reçu importé hors panel ou en double.')
        if row['status'] == 'ok':
            require(row.get('source_file') in approved_files, 'Original absent de la transmission GEO.')
        seen[key] = row
    questions = {q['id']: q['question'] for q in panel['questions']}
    mode = panel['protocol']['mode']
    for q, engine, n in cells(panel):
        seen.setdefault((q, engine, n), dict(question_id=q, engine=engine, repetition=n,
                        status='not_tested', question=questions[q], mode=mode,
                        error='Aucun reçu validé pour ce passage.'))
    return dict(observations=list(seen.values()), limitations=[
        'Les passages sans reçu restent non mesurés.'] if any(r['status'] != 'ok' for r in seen.values()) else [])


def host(value):
    url = urlsplit(value)
    require(url.scheme in ('http', 'https') and url.hostname and not url.username and not url.password, 'URL de citation invalide.')
    return url.hostname.lower().removeprefix('www.')


def metrics(panel, rows, site):
    brands = panel['protocol']['brands']
    client = brands[0]['id']
    site_host = site_key(site).split('/')[0].split(':')[0]
    result = []
    for q in panel['questions']:
        for engine in panel['protocol']['engines']:
            samples = [row for row in rows if row['question_id'] == q['id'] and row['engine'] == engine]
            valid = [row for row in samples if row['status'] == 'ok']
            mentions = Counter()
            recommendations = Counter()
            cited = citation_responses = classified = 0
            urls = Counter()
            for row in valid:
                for brand in brands:
                    if any(re.search(r'(?<!\w)' + re.escape(alias) + r'(?!\w)', row['response'], re.I)
                           for alias in brand['aliases']):
                        mentions[brand['id']] += 1
                if row['recommendations'] is not None:
                    recommendations.update(row['recommendations'].keys())
                    classified += 1
                contains_citation = any(host(link) == site_host for link in row['native_citations'])
                if contains_citation or row.get('unresolved_citations', 0) == 0:
                    cited += contains_citation
                    citation_responses += 1
                urls.update(set(row['native_citations']))
            den = len(valid)
            total_mentions = sum(mentions.values())
            result.append(dict(question_id=q['id'], engine=engine, mode=panel['protocol']['mode'],
              country=panel['protocol']['country'], language=panel['protocol']['language'],
              planned=len(samples), valid=den, errors=sum(r['status'] == 'error' for r in samples),
              not_tested=sum(r['status'] == 'not_tested' for r in samples),
              state='unmeasured' if not den else 'exploratory' if den < 30 else 'observed',
              client_mentions=[mentions[client], den] if den else None,
              client_recommendations=[recommendations[client], classified] if classified else None,
              client_citations=[cited, citation_responses] if citation_responses else None,
              recommendation_coverage=classified, citation_coverage=citation_responses,
              models=dict(Counter(r['model'] for r in valid)),
              mention_share={b['id']: [mentions[b['id']], total_mentions] if total_mentions else None for b in brands},
              sources=dict(sorted(urls.items())), domains=dict(sorted(Counter(
                  domain for row in valid for domain in {host(link) for link in row['native_citations']}).items()))))
    return result


def validate_panel(protocol):
    require(protocol['mode'] in MODES, 'Distinguer interface, API avec recherche et API sans recherche.')
    require(len(protocol['engines']) == len(set(protocol['engines'])), 'Moteurs en double.')
    brands = protocol.get('brands')
    require(isinstance(brands, list) and brands, 'Identité du client et alias du panel requis.')
    ids, aliases = set(), set()
    for brand in brands:
        identity, values = brand.get('id'), brand.get('aliases')
        require(isinstance(identity, str) and identity.strip() and identity not in ids, 'Identifiant de marque invalide.')
        require(isinstance(values, list) and values and all(isinstance(a, str) and a.strip() for a in values), 'Alias de marque requis.')
        for alias in values:
            normalized = alias.strip().casefold()
            require(normalized not in aliases and normalized == alias.casefold(), 'Alias ambigu ou non normalisé.')
            aliases.add(normalized)
        ids.add(identity)


def read_original(task, row):
    project = task['project']
    vault = Path(project['brief']['vault']).resolve()
    raw = Path(row['source_file'])
    path = (raw if raw.is_absolute() else vault / raw).resolve()
    workspace = Path(task['workspace']).resolve() if task.get('workspace') else None
    require(path.is_file() and (path.is_relative_to(vault) or (workspace and path.is_relative_to(workspace))), 'Reçu GEO hors périmètre.')
    require(digest(path) == row.get('receipt_sha256'), 'Empreinte du reçu GEO différente.')
    if row.get('provenance') == 'imported_original':
        entry = phase_inputs(project, 'observations').get('geo', {})
        allowed = {str((vault / s['source_file']).resolve()) for s in entry.get('sources', [])}
        require(entry.get('state') == 'reusable' and str(path) in allowed, 'Original GEO absent du registre validé.')
    else:
        require(row.get('provenance') == 'collected' and workspace, 'Provenance GEO absente.')
        require(task['project']['brief']['access'].get('ai') == 'available', 'Accès GEO non confirmé.')
        trace = (workspace / 'geo-receipts.jsonl').resolve()
        require(trace.parent == workspace and trace.is_file() and row.get('trace_file') == str(trace),
                'Journal original du collecteur requis.')
        event = {'type': 'geo.provider_response', 'provider': row['provider'], 'engine': row['engine'],
                 'source_id': row['source_id'], 'receipt_sha256': row['receipt_sha256']}
        require(event in [json.loads(line) for line in trace.read_text(encoding='utf-8').splitlines() if line.strip()],
                'Réponse fournisseur non liée à la trace du collecteur.')
    data = json.loads(path.read_text(encoding='utf-8'))
    if row.get('format') == 'geo-citations':
        return legacy_original(data, row.get('record_index'), row['receipt_sha256'])
    return data


def validate(task, panel, payload):
    rows = payload.get('observations')
    require(isinstance(rows, list), 'Observations GEO requises.')
    expected, seen, ids = set(cells(panel)), set(), set()
    questions = {q['id']: q['question'] for q in panel['questions']}
    protocol = panel['protocol']
    for row in rows:
        key = cell(row)
        require(type(row['repetition']) is int and key in expected and key not in seen, 'Cellule GEO hors panel ou en double.')
        seen.add(key)
        require(row.get('question') == questions[row['question_id']] and row.get('mode') == protocol['mode'], 'Question ou mode modifié.')
        status = row.get('status')
        if status in ('error', 'not_tested'):
            require(set(row) <= {'status', 'question_id', 'question', 'engine', 'mode', 'repetition', 'error'}
                    and isinstance(row.get('error'), str) and row['error'].strip(), 'Passage manquant ou échoué avec résultats ou motif absent.')
            continue
        require(status == 'ok', 'Statut GEO inconnu.')
        if protocol['paid']:
            require(row.get('provenance') == 'imported_original', 'Le workflow importe les passages payants exécutés séparément avec accord.')
        original = read_original(task, row)
        require(isinstance(original, dict), 'Recherche effective non attestée dans le reçu GEO.')
        for field in ('question', 'response', 'mode', 'engine', 'model', 'provider', 'source_id', 'collected_at',
                      'country', 'language', 'native_citations', 'text_links'):
            require(field in original and original[field] == row.get(field), 'Original GEO différent : ' + field)
        for field in ('response', 'model', 'provider', 'source_id', 'collected_at'):
            require(isinstance(row[field], str) and row[field].strip(), 'Champ GEO absent : ' + field)
        instant = datetime.fromisoformat(row['collected_at'])
        require(instant.tzinfo is not None, 'Horodatage du reçu GEO sans fuseau horaire.')
        require(row['country'] == protocol['country'] and row['language'] == protocol['language'], 'Marché ou langue GEO incompatible.')
        identity = row['provider'], row['source_id']
        require(identity not in ids, 'Même reçu compté plusieurs fois.')
        ids.add(identity)
        for key in ('native_citations', 'text_links'):
            require(isinstance(row[key], list), 'Liens GEO structurés requis.')
            for link in row[key]:
                host(link)
        unresolved = original.get('unresolved_citations', 0)
        require(type(unresolved) is int and unresolved >= 0 and row.get('unresolved_citations', 0) == unresolved,
                'Nombre de citations non résolues incohérent.')
        recommendations = row.get('recommendations')
        require('recommendations' in row and (recommendations is None or isinstance(recommendations, dict)),
                'Recommandations avec extraits ou état non qualifié requis.')
        brands = {b['id']: b['aliases'] for b in protocol['brands']}
        for brand, excerpt in (recommendations or {}).items():
            require(brand in brands and isinstance(excerpt, str) and excerpt.strip() and excerpt in row['response']
                    and any(alias.casefold() in excerpt.casefold() for alias in brands[brand]), 'Recommandation sans extrait de réponse.')
    require(seen == expected, 'Chaque cellule GEO doit apparaître, y compris en l’absence de mesure.')
    require(isinstance(payload.get('limitations'), list), 'Limites GEO requises.')
    return metrics(panel, rows, task['project']['brief']['site'])


def legacy_original(document, index, source_hash):
    """Read a stored geo-citations batch without running the collector."""
    if type(index) is not int or not 0 <= index < len(document['results']):
        raise ValueError('Index de passage absent du lot GEO.')
    entry = document['results'][index]
    stamp = datetime.strptime(document['date'], '%Y-%m-%dT%H-%M-%S').isoformat() + '+00:00'
    if entry.get('error') or entry.get('searchInvoked') is not True:
        return None
    response = entry['text']
    citations = list(dict.fromkeys(c['url'] for c in entry['citedSources'] if c.get('url')))
    text_links = [match.rstrip('.,;:!?)]}') for match in re.findall(r"https?://[^\s<>\"']+", response)]
    return dict(question=entry['question'], response=response, mode='api_search', engine=entry['engine'],
                model=entry['model'], provider=entry['engine'], source_id=f'{source_hash}:{index}',
                collected_at=stamp, country='unknown', language='unknown', native_citations=citations,
                text_links=list(dict.fromkeys(text_links)), unresolved_citations=entry.get('unresolvedCitations', 0))


def project_legacy_batch(panel, path, vault, site):
    relative = str(path.relative_to(vault))
    source_hash = digest(path)
    document = json.loads(path.read_text(encoding='utf-8'))
    require(site_key(site).split('/')[0] in {site_key(target).split('/')[0] for target in document['targets']},
            'Domaine du lot GEO différent du projet.')
    protocol = panel['protocol']
    require((protocol['mode'], protocol['country'], protocol['language']) == ('api_search', 'unknown', 'unknown'),
            'Cet export utilise une API avec recherche et ne documente ni la langue ni le pays.')
    question_ids = {q['question']: q['id'] for q in panel['questions']}
    require(len(question_ids) == len(panel['questions']), 'Deux cellules du panel utilisent le même texte.')
    rows = []
    allowed = set(cells(panel))
    for index, original in enumerate(document['results']):
        base = dict(question_id=question_ids.get(original['question']), engine=original['engine'],
                    repetition=original['run'], question=original['question'], mode='api_search')
        if cell(base) not in allowed:
            continue
        canonical = legacy_original(document, index, source_hash)
        if canonical is None:
            base.update(status='error' if original.get('error') else 'not_tested',
                        error='Erreur dans le lot d’origine.' if original.get('error') else 'Recherche effective non attestée.')
        else:
            base.update(canonical, status='ok', source_file=relative, receipt_sha256=source_hash,
                        record_index=index, format='geo-citations', recommendations=None, provenance='imported_original')
        rows.append(base)
    require(rows, 'Aucune cellule du panel dans ce lot GEO.')
    return {'slot': 'geo', 'value': rows}
