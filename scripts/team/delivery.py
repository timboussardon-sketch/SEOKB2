"""Decision trace and local handoffs for an approved strategy."""
from pathlib import Path
from urllib.parse import urlsplit

SECTIONS = {
    'business': ('Synthèse business', {'cadrage'}),
    'donnees': ('Données propriétaires', {'cadrage', 'exploration'}),
    'diagnostic': ('Diagnostic SEO/GEO', {'diagnostic'}),
    'questions': ('Questions commerciales', {'cadrage', 'exploration'}),
    'mots-cles': ('Mots-clés business', {'priorisation'}),
    'intentions': ('Micro-intentions', {'exploration', 'analyse-semantique'}),
    'visibilite': ('Visibilité GEO initiale', {'observations'}),
    'sources-ia': ('Sources IA', {'observations'}),
    'opportunites': ('Opportunités', {'opportunites'}),
    'urls': ('Architecture SEO/GEO', {'architecture', 'analyse-semantique'}),
    'preuves': ('Stratégie de preuves', {'exploration', 'opportunites'}),
    'optimisation': ('Plan d’optimisation', {'architecture', 'roadmap'}),
    'distribution': ('Autorité et distribution', {'roadmap'}),
    'mesure': ('Protocole de mesure', {'roadmap'}),
    'roadmap': ('Roadmap 90 jours', {'roadmap'}),
}

DESTINATIONS = {
    'cadrage': 'team-cadrage', 'audit': 'team-audit', 'audit-geo': 'team-audit-geo',
    'mots-cles': 'team-mots-cles', 'contenu': 'team-strategie-contenu', 'redaction': 'team-redaction',
    'technique': 'team-technique', 'off-site': 'team-off-site', 'performance': 'team-performance',
}


def sections(mode):
    return [key for key in SECTIONS if mode != 'seo' or key not in ('visibilite', 'sources-ia')]


def check(ok, message):
    if not ok:
        raise ValueError(message)


def present(value):
    return isinstance(value, str) and value.strip()


def approved(task, phase):
    return next(m['result']['stage_payload'] for m in task['upstream'] if m['phase'] == phase)


def checks_by_id(task):
    checks = approved(task, 'diagnostic')['checks']
    return {row['id']: row for row in checks}


def questions(task):
    catalog = {}
    business = approved(task, 'cadrage').get('questions', [])
    groups = [business, *(c['questions'] for c in approved(task, 'exploration')['candidates'])]
    for group in groups:
        for row in group:
            if row['id'] in catalog:
                check(row['question'] == catalog[row['id']]['question'], 'Question avec le même ID et deux formulations.')
            catalog[row['id']] = row
    return catalog


def validate_opportunities(task, opportunities):
    q = questions(task)
    by_id = checks_by_id(task)
    candidates = {row['keyword']: row for row in approved(task, 'exploration')['candidates']}
    geo = {row['question_id'] for m in task['upstream'] if m['phase'] == 'observations'
           for row in m['result']['stage_payload']['observations'] if row['status'] == 'ok'}
    seen = set()
    for row in opportunities:
        check(row['id'] not in seen, 'Identifiant d’opportunité dupliqué.')
        seen.add(row['id'])
        question = q.get(row.get('question_id'))
        check(question, 'Opportunité sans question commerciale connue.')
        observation = row.get('observation')
        check(isinstance(observation, dict), 'Observation structurée requise.')
        identity, kind = observation.get('id'), observation.get('kind')
        if kind == 'diagnostic':
            check(identity in by_id and by_id[identity]['status'] == 'observed', 'Constat diagnostic non observé.')
        elif kind == 'question':
            check(identity == question['id'] and question['status'] == 'observed', 'Question issue du terrain requise.')
        elif kind == 'demande':
            check(identity in row['keyword_refs'] and candidates.get(identity, {}).get('demand_status') == 'observed',
                  'Signal de demande non observé.')
        elif kind == 'geo':
            check(identity in geo, 'Aucune réponse GEO valide pour cette cellule.')
        elif kind == 'hypothese':
            check(row['demand_status'] != 'observed' and present(observation.get('reason')), 'Hypothèse à justifier.')
        else:
            raise ValueError('Type d’observation inconnu.')


def validate_actions(task, actions):
    opportunities = {item['id']: item for item in approved(task, 'opportunites')['opportunities']}
    architecture = approved(task, 'architecture')
    targets = {item['id']: item for item in [*architecture['destinations'], *architecture.get('resources', [])]}
    if task['mission']['phase'] == 'consolidation':
        previous = {a['id']: a for a in approved(task, 'roadmap')['actions']}
    else:
        previous = {}
    for action in actions:
        opportunity = opportunities.get(action.get('opportunity_id'))
        target = targets.get(action.get('target_id'))
        check(opportunity and target, 'Chaîne action, opportunité et destination incomplète.')
        check(set(action['keyword_refs']) <= set(opportunity['keyword_refs']), 'Périmètre de l’action hors opportunité.')
        check(action['target'] == (target.get('url') or target['id']), 'Cible différente de la décision d’architecture.')
        check(action.get('recipient') in DESTINATIONS, 'Équipe destinataire de l’action requise.')
        check(action.get('decision_type') in ('execute', 'investigate'), 'Type de décision requis.')
        if opportunity['observation']['kind'] == 'hypothese':
            check(action['decision_type'] == 'investigate', 'Une hypothèse ouvre une investigation.')
        if action['decision_type'] == 'execute':
            check(present(action.get('owner')), 'Responsable d’exécution requis.')
        check(present(action.get('indicator')) and present(action.get('measurement_window')), 'Indicateur et fenêtre de mesure requis.')
        baseline = action.get('baseline')
        check(isinstance(baseline, dict) and baseline.get('status') in ('observed', 'unmeasured'), 'État de référence requis.')
        check('value' in baseline and ('source_ref' in baseline if baseline['status'] == 'observed'
                                     else baseline['value'] is None and present(baseline.get('reason'))),
              'Référence initiale ou motif de non-mesure requis.')
        if baseline['status'] == 'observed':
            check(baseline['value'] is not None and baseline['source_ref'] in action['source_refs'],
                  'Référence mesurée sans valeur et source approuvée de l’action.')
        old = previous.get(action['id'])
        if old:
            check(all(action[k] == old[k] for k in ('target_id', 'opportunity_id')), 'ID action réaffecté à un autre objet.')


def targets_valid(payload):
    destinations = payload['destinations']
    resources = payload.get('resources', [])
    for resource in resources:
        check(present(resource.get('id')) and present(resource.get('title')), 'Ressource avec ID et titre requis.')
        if resource.get('url'):
            check(urlsplit(resource['url']).scheme in ('https', 'http') and not urlsplit(resource['url']).fragment,
                  'URL de ressource invalide ou avec fragment.')
    items = [*destinations, *resources]
    check(len({d['id'] for d in items}) == len(items), 'ID de destination dupliqué.')


def render(project, revision, strategy, plan, opportunities):
    by_id = {o['id']: o for o in opportunities}
    lines = ['# Stratégie SEO/GEO · ' + project['name'], '', 'Révision ' + str(revision), '',
             '## Les prochaines décisions', '']
    for action in plan['actions'][:3]:
        lines.append(f"- **{action['title']}** · {action['target']} · {action['owner'] or 'Responsable à confirmer'}")
        lines.append(f"  {action['reason']} Réussite attendue : {action['done_when']}")
        if action['depends_on']:
            lines.append('  Dépendances : ' + ', '.join(action['depends_on']))
    for part in strategy['sections']:
        lines.extend(['', '## ' + SECTIONS[part['id']][0], '', part['content']])
    lines.extend(['', '### Registre des actions', ''])
    for action in plan['actions']:
        opportunity = by_id[action['opportunity_id']]
        lines.append(f"- **{action['id']} · {action['title']}** · question {opportunity['question_id']} · "
                     f"observation {opportunity['observation']['id']} · opportunité {opportunity['id']} · "
                     f"cible {action['target']} · réussite {action['done_when']}")
    if strategy['limits']:
        lines.extend(['', '### Limites', '', *('- ' + limit for limit in strategy['limits'])])
    return '\n'.join(lines) + '\n'


def handoff(project, mission, recipient, actions, opportunities, targets, installed, previous):
    reference = {'mission_id': mission['id'], 'sha': mission['sha'], 'version': mission['version']}
    work = []
    for action in actions:
        opportunity = opportunities[action['opportunity_id']]
        work.append(dict(action, opportunity=opportunity, destination=targets[action['target_id']]))
    return dict(schema=1, id=project['id'] + ':' + recipient, version=mission['version'],
                replaces=previous,
                project_id=project['id'], site=project['site'], recipient=recipient,
                skill=DESTINATIONS[recipient], route='installed' if installed else 'manual',
                decision=reference, state='approved_for_handoff', actions=work)


def performance_actions(packet, approved_on, source):
    return [dict(id=packet['project_id'] + ':' + a['id'], action_id=a['id'], action=a['title'], source=source, version=str(packet['version']),
                 validation=approved_on[:10], critere=a['done_when'], echeance=a['due'],
                 target=a['target'], baseline=a['baseline'], indicator=a['indicator'],
                 measurement_window=a['measurement_window']) for a in packet['actions']
            if a['decision_type'] == 'execute']


def skill_available(vault, recipient):
    name = DESTINATIONS[recipient]
    return any((root / name / 'SKILL.md').is_file() for root in
               (vault / '.claude/skills', vault / '.agents/skills'))
