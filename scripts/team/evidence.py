"""Scoped and versioned evidence consumed by the strategy coordinator."""
from datetime import date
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

CANDIDATE_DIRS = ('wiki/cadrage', 'wiki/audit', 'wiki/keywords')

DIRECTORY = Path('wiki/pilotage/transmissions-strategie')
SLOTS = {
    'cadrage': dict.fromkeys(('offer', 'audience', 'problem', 'conversion', 'questions'), 'cadrage'),
    'diagnostic': {
        **dict.fromkeys(('indexation', 'performance', 'contenu', 'maillage', 'conversion_check'), 'audit'),
        'gsc': 'cadrage', 'access_ia': 'audit-geo',
    },
    'exploration': {'demand': 'mots-cles'},
    'observations': {'geo': 'audit-geo'},
}
OWNERS = {slot: owner for slots in SLOTS.values() for slot, owner in slots.items()}
BUSINESS = ('offer', 'audience', 'problem', 'conversion')
DIAGNOSTICS = ('indexation', 'performance', 'contenu', 'maillage', 'conversion_check')
ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}\Z')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def site_key(value):
    url = urlsplit(value if '://' in value else 'https://' + value)
    if url.scheme not in ('https', 'http') or not url.hostname or url.username or url.password or url.query or url.fragment:
        raise ValueError('Site HTTP(S) requis, sans identifiants, paramètres ni fragment.')
    suffix = (':' + str(url.port)) if url.port else ''
    return url.hostname.lower().removeprefix('www.') + suffix + url.path.rstrip('/')


def scope(brief):
    return {'site': site_key(brief['site']), 'market': brief.get('market'), 'language': brief.get('language')}


def file_in(vault, relative):
    if not isinstance(relative, str) or not relative.strip() or Path(relative).is_absolute():
        raise ValueError('Chemin relatif au coffre requis pour une preuve.')
    path = (vault / relative).resolve()
    if not path.is_relative_to(vault) or not path.is_file():
        raise ValueError('Preuve absente ou hors coffre : ' + relative)
    return path


def reference(vault, obj):
    path = file_in(vault, obj.get('source_file'))
    if digest(path) != obj.get('sha256'):
        raise ValueError('Empreinte différente : ' + str(obj.get('source_file')))
    return path


def verify(vault, record, today):
    if record.get('schema') != 1 or not ID.fullmatch(str(record.get('id', ''))):
        raise ValueError('Schéma ou identifiant de transmission invalide.')
    if type(record.get('version')) is not int or record['version'] < 1:
        raise ValueError('Version de transmission invalide.')
    if record.get('slot') not in OWNERS or OWNERS[record['slot']] != record.get('owner'):
        raise ValueError('Responsable incompatible avec la donnée.')
    if record.get('usage') not in ('local', 'public'):
        raise ValueError('Droits de réutilisation locale à vérifier.')
    observed = date.fromisoformat(record['observed_on'])
    expires = date.fromisoformat(record['valid_until'])
    if observed > today or expires < observed:
        raise ValueError('Fenêtre de validité incohérente.')
    approval = record['approval']
    approved_at = date.fromisoformat(approval['date'])
    approval_file = reference(vault, approval)
    if not observed <= approved_at <= today or not isinstance(approval['reference'], str) or not approval['reference'].strip():
        raise ValueError('Validation datée et référence requises.')
    if approval['reference'] not in approval_file.read_text(encoding='utf-8'):
        raise ValueError('Référence de validation absente de sa pièce.')
    artifact = reference(vault, record['artifact'])
    if approval_file.name == 'etat.json' and approval_file.parent.name == '.team':
        state = json.loads(approval_file.read_text(encoding='utf-8'))
        selected = [p for p in state['phases'] if p['id'] == approval.get('phase') and p['statut'] == 'valide']
        if len(selected) != 1:
            raise ValueError('Phase source sans validation active.')
        phase = selected[0]
        fingerprints = hashlib.sha256()
        approved_paths = []
        for name in sorted(phase['fichiers']):
            path = Path(name).resolve()
            if not path.is_relative_to(vault) or not path.is_file():
                raise ValueError('Livrable validé absent ou hors coffre.')
            approved_paths.append(path)
            fingerprints.update(str(path).encode())
            fingerprints.update(bytes.fromhex(digest(path)))
        journal = [j for j in state['journal'] if j['phase'] == phase['id'] and j['action'] == 'valide']
        if (fingerprints.hexdigest() != phase['empreinte'] or artifact not in approved_paths or not journal or
            journal[-1]['message'] != approval['reference'] or journal[-1]['date'][:10] != approval['date']):
            raise ValueError('Projection absente de la phase approuvée ou accord obsolète.')
    elif record['artifact']['sha256'] not in approval_file.read_text(encoding='utf-8'):
        raise ValueError('L’accord doit désigner la projection exacte par son empreinte.')
    if artifact.suffix.lower() != '.json':
        raise ValueError('Projection JSON requise pour le contrat automatisé.')
    sources = record['sources']
    if not isinstance(sources, list) or not sources:
        raise ValueError('Sources originales requises.')
    for source in sources:
        reference(vault, source)
    payload = json.loads(artifact.read_text(encoding='utf-8'))
    if not isinstance(payload, dict) or payload.get('slot') != record['slot'] or 'value' not in payload:
        raise ValueError('Projection incompatible avec la donnée.')
    return expires, payload['value']


def inventory(brief, today=None):
    today = today or date.today()
    vault = Path(brief['vault']).resolve()
    expected = scope(brief)
    matches = {slot: [] for slot in OWNERS}
    warnings = []
    directory = (vault / DIRECTORY).resolve()
    if not directory.is_relative_to(vault):
        raise ValueError('Registre des transmissions hors coffre.')
    for path in sorted(directory.glob('*.json')):
        relative = str(path.relative_to(vault))
        try:
            file_in(vault, relative)
            raw = path.read_bytes()
            record = json.loads(raw)
            if not isinstance(record, dict):
                raise ValueError('Transmission JSON objet requise.')
            if record.get('scope') != expected:
                continue
            expires, value = verify(vault, record, today)
            state = 'expired' if expires < today else 'reusable'
            matches[record['slot']].append(dict(
                state=state, id=record['id'], version=record['version'], owner=record['owner'],
                source_file=relative, sha256=hashlib.sha256(raw).hexdigest(),
                artifact=record['artifact'], approval=record['approval'], sources=record['sources'], valid_until=record['valid_until'],
                value=value,
            ))
        except (ValueError, OSError, TypeError, KeyError, AttributeError) as exc:
            warnings.append({'file': relative, 'reason': str(exc)})
    resolved = {}
    for slot, entries in matches.items():
        if not entries:
            access = {'gsc': 'search_console', 'geo': 'ai'}.get(slot)
            unavailable = access and brief.get('access', {}).get(access) == 'unavailable'
            resolved[slot] = {'state': 'unavailable' if unavailable else 'missing', 'owner': OWNERS[slot]}
            continue
        # A new version replaces only the same logical evidence. Two distinct IDs
        # disagreeing on a slot must be reconciled by its owner.
        latest = [e for e in entries if not any(
            other['id'] == e['id'] and other['version'] > e['version'] for other in entries)]
        if len(latest) == 1:
            resolved[slot] = latest[0]
        else:
            resolved[slot] = {'state': 'conflict', 'owner': OWNERS[slot], 'candidates': [
                {k: e[k] for k in ('id', 'version', 'source_file', 'sha256', 'state')} for e in latest]}
    suggestions = []
    host_aliases = {expected['site'].split('/')[0], expected['site'].split('/')[0].split('.')[0]}
    for location in CANDIDATE_DIRS:
        base = vault / location
        if not base.is_dir() or not base.resolve().is_relative_to(vault):
            continue
        for path in sorted(base.glob('*/')):
            if path.resolve().is_relative_to(vault) and any(alias in path.name.casefold() for alias in host_aliases):
                suggestions.append(str(path.relative_to(vault)))
    registry = vault / '.seokb/teams/registre.json'
    if registry.is_file() and registry.resolve().is_relative_to(vault):
        try:
            for row in json.loads(registry.read_text(encoding='utf-8')):
                if not row.get('site') or site_key(row['site']) != expected['site']:
                    continue
                folder = Path(row['dossier']).resolve()
                if folder.is_relative_to(vault) and (folder / '.team/etat.json').is_file():
                    suggestions.append(str(folder.relative_to(vault)))
        except (ValueError, TypeError, KeyError, AttributeError, OSError) as exc:
            warnings.append({'file': str(registry.relative_to(vault)), 'reason': str(exc)})
    return {'scope': expected, 'slots': resolved, 'warnings': warnings, 'legacy_candidates': sorted(set(suggestions))}


def phase_inputs(project, phase):
    snapshot = project.get('evidence', {}).get('slots', {})
    return {slot: snapshot[slot] for slot in SLOTS.get(phase, {}) if slot in snapshot}


def checkpoints(vault, entries):
    """Source snapshots use the same format as the coordinator's other proofs."""
    files = {}
    for entry in entries:
        if entry['state'] != 'reusable':
            continue
        if date.fromisoformat(entry['valid_until']) < date.today():
            raise ValueError('Pièce périmée : ' + entry['source_file'] + '. Actualiser le registre.')
        for ref in (entry, entry['artifact'], entry['approval'], *entry['sources']):
            path = reference(vault, ref)
            absolute = vault / ref['source_file']
            files[str(absolute)] = dict(path=str(absolute), resolved_path=str(path), sha256=ref['sha256'])
    return files


def plan(project, phase):
    entries = phase_inputs(project, phase)
    work = [{'slot': slot, 'owner': row['owner'], 'state': row['state']}
            for slot, row in entries.items() if row['state'] != 'reusable']
    return {'reuse': [slot for slot, row in entries.items() if row['state'] == 'reusable'],
            'request': work}


def local_result(task):
    """Project an admissible handoff into the existing review workflow."""
    project, phase = task['project'], task['mission']['phase']
    entries = phase_inputs(project, phase)
    if phase == 'analyse-semantique':
        from semantic_stage import insufficient_corpus
        if insufficient_corpus(task):
            refs = [{'mission_id': m['id'], 'sha': m['sha']} for m in task['upstream']]
            message = 'Corpus insuffisant pour calculer une proximité vectorielle. Intentions à examiner avec les preuves disponibles.'
            return dict(status='review', summary=message, artifact_markdown=message,
                        facts=[], blockers=[], next_actions=[],
                        stage_payload={'status': 'unmeasured', 'limits': message, 'source_refs': refs})
    if not entries:
        return None
    if any(entry['state'] == 'conflict' for entry in entries.values()):
        return dict(status='blocked', summary='Transmissions contradictoires', artifact_markdown='Résoudre le conflit dans le coffre.',
                    facts=[], blockers=[e['source_file'] for row in entries.values() if row['state'] == 'conflict'
                                       for e in row['candidates']], next_actions=[])
    available = {slot: entry for slot, entry in entries.items() if entry['state'] == 'reusable'}
    checkpoints(Path(project['brief']['vault']), available.values())
    refs = [{'mission_id': m['id'], 'sha': m['sha']} for m in task['upstream']]
    fields = {slot: entry['value'] for slot, entry in available.items()}
    if phase == 'cadrage' and len(available) == len(entries):
        payload = dict(business={field: fields[field] for field in BUSINESS}, questions=fields['questions'],
                       exploration_scope='Questions du dossier de cadrage signé pour le périmètre courant.',
                       unknowns=[], sources=[], user_context=project['brief']['request'])
    elif phase == 'diagnostic' and all(slot in available for slot in DIAGNOSTICS):
        payload = dict(checks=[check for slot in DIAGNOSTICS for check in fields[slot]], actions=[],
                       access_ia=fields.get('access_ia'), gsc=fields.get('gsc', {'status': 'unmeasured', 'reason': 'Aucune référence GSC validée pour ce périmètre.'}))
    elif phase == 'exploration' and 'demand' in fields:
        payload = dict(fields['demand'])
        payload['candidates'] = [dict(item, source_refs=refs) for item in payload['candidates']]
    elif phase == 'observations':
        from geo_evidence import project_rows
        panel = next(m['result']['stage_payload'] for m in task['upstream'] if m['phase'] == 'panel')
        if 'geo' not in fields and project['brief']['access'].get('ai') == 'available':
            return None
        files = {source['source_file'] for source in available.get('geo', {}).get('sources', [])}
        payload = project_rows(panel, fields.get('geo', []), files)
    else:
        return None
    payload['source_refs'] = refs
    sources = ''.join('\n- ' + entry['source_file'] for entry in available.values())
    return dict(status='review', summary='Projection locale à vérifier',
                artifact_markdown='## ' + phase + '\n\nDonnées à relire dans le paquet structuré.' + sources,
                facts=[], blockers=[], next_actions=[], stage_payload=payload)
