"""Synthetic full-workflow cases. Tests never query a client or AI provider."""
import _env  # noqa: F401
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import contracts
from delivery import SECTIONS, sections
from evidence import DIRECTORY, DIAGNOSTICS, OWNERS, digest, inventory
from geo_evidence import project_legacy_batch, project_rows, validate as validate_geo
from keyword_adapter import load_methods
from semantic_stage import SCHEMA, prepare
from team import Team
from test_contracts_v3 import fixture_v3
from test_end_to_end import canonical

QUESTION = 'Comment organiser la reprise après un incident ?'
BUSINESS = dict(offer='Offre test', audience='Audience test', conversion='Conversion test', problem='Problème test')


class StrategyV5(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.vault = self.root / 'vault'
        self.vault.mkdir()
        (self.vault / 'AGENTS.md').write_text('Fixture synthétique', encoding='utf-8')
        self.source = self.vault / 'source.md'
        self.source.write_text(QUESTION + '\nDemande observée dans une fixture.', encoding='utf-8')
        call = self.vault / 'raw/clients/call.md'
        call.parent.mkdir(parents=True)
        call.write_text('Cas client réel et mesure datée. Comment choisir un logiciel de planning ? Le client veut réduire les erreurs.', encoding='utf-8')
        self.q = dict(id='Q-incident', question=QUESTION, status='observed',
                      source_file='source.md', excerpt=QUESTION)
        self.team = Team(self.root / 'data')
        self.brief = dict(name='Fixture', site='example.invalid', vault=str(self.vault),
                          access={'ai': 'unavailable', 'search_console': 'unavailable'})
        self.calls = []

    def ref(self, path):
        return dict(source_file=str(path.relative_to(self.vault)), sha256=digest(path))

    def register(self, slot, value, version=1, identity=None, expired=False, originals=()):
        identity = identity or slot
        today = date.today()
        observed = today - timedelta(days=3)
        end = observed if expired else today + timedelta(days=30)
        artifact = self.vault / f'{identity}-{version}.json'
        approval = self.vault / f'{identity}-{version}.md'
        artifact.write_text(json.dumps({'slot': slot, 'value': value}), encoding='utf-8')
        approval.write_text('Accord synthétique ' + digest(artifact), encoding='utf-8')
        record = dict(schema=1, id=identity, version=version, slot=slot, owner=OWNERS[slot],
                      scope=dict(site='example.invalid', market=None, language=None), observed_on=str(observed),
                      valid_until=str(end), usage='local', artifact=self.ref(artifact),
                      sources=[self.ref(self.source), *[self.ref(p) for p in originals]],
                      approval=dict(self.ref(approval), date=str(observed), reference='Accord synthétique'))
        path = self.vault / DIRECTORY / f'{identity}-{version}.json'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(record), encoding='utf-8')
        return path

    def research(self):
        return dict(candidates=[dict(keyword='plan de reprise', offer=BUSINESS['offer'], intent='Organiser la reprise',
                                     demand_status='observed', source_file='source.md', excerpt='Demande observée',
                                     questions=[self.q, *[dict(id='Q-var-' + str(i), original_id=self.q['id'],
                                         question=question, status='hypothesis', gap='Variante de test')
                                         for i, question in enumerate(('Comment vérifier les sauvegardes ?',
                                         'Qui appelle le support après la panne ?', 'Comment suivre le redémarrage ?'))]])], exclusions=[], unknowns=[])

    def check(self, slot):
        area = 'conversion' if slot == 'conversion_check' else slot
        return dict(id='A-' + slot, area=area, url='https://example.invalid/', status='observed',
                    finding='Constat synthétique', source_file='source.md', excerpt='Demande observée')

    def seed(self, cadrage=True, audit=True, demand=True):
        if cadrage:
            for slot, value in dict(BUSINESS, questions=[self.q]).items():
                self.register(slot, value)
        if audit:
            for slot in DIAGNOSTICS:
                self.register(slot, [self.check(slot)])
        if demand:
            self.register('demand', self.research())

    def provider(self, task, workspace):
        phase = task['mission']['phase']
        self.calls.append(phase)
        refs = [dict(mission_id=m['id'], sha=m['sha']) for m in task['upstream']]
        result = dict(status='review', summary='Données synthétiques', artifact_markdown='# Test',
                      facts=[], blockers=[], next_actions=[],
                      _execution=dict(provider='fixture', workspace=str(workspace)))
        if task['mission']['role'] == 'strategie-mot-cle':
            _, hashes = load_methods(task)
            if phase == 'intentions':
                payload = canonical.WorkflowTest.intentions()
            elif phase == 'questions':
                payload = canonical.WorkflowTest.questions()
            else:
                ids = ['m' + str(i) for i in range(1, 6)] + ['q' + str(i) for i in range(1, 16)]
                payload = {'scores': [dict(id=i, response_target='À documenter', score=0, missing='Test', evidence=[]) for i in ids]}
            return dict(result, keyword_payload=payload, method_hashes=hashes)
        if phase == 'analyse-semantique':
            review = dict(groups=[dict(cluster='S', sub='S1', ids=['Q001', 'Q002', 'Q003', 'Q004', 'Q005'],
                                      reason='Fixture', action='Différer', source='Synthétique')])
            (self.vault / 'revue.json').write_text(json.dumps(review), encoding='utf-8')
            task['project']['brief']['semantic_options'] = {'review': 'revue.json'}
            local = prepare(task, workspace)
            payload = {k: local.get(k, v) for k, v in SCHEMA.items()}
        elif phase == 'exploration':
            payload = self.research()
            payload['candidates'][0]['source_refs'] = refs
        elif phase == 'cadrage':
            payload = dict(business=BUSINESS, questions=[self.q], unknowns=[], exploration_scope='Fixture',
                           sources=[dict(source_file='source.md', excerpt=QUESTION)])
        else:
            payload = fixture_v3(task, self.source)['stage_payload']
        if phase == 'diagnostic':
            payload['checks'] = [self.check(slot) for slot in DIAGNOSTICS]
            payload['gsc'] = dict(status='unmeasured', reason='Aucun accès Search Console')
        if phase == 'panel':
            payload['protocol'].update(mode='api_search', brands=[dict(id='fixture', aliases=['Fixture']),
                                                                  dict(id='pair', aliases=['Pair'])])
        if phase == 'priorisation':
            payload['selections'][0]['commercial_outcome'] = 'Demande qualifiée sur une prestation'
        if phase == 'opportunites':
            payload['opportunities'][0].update(question_id=self.q['id'], observation={'kind': 'question', 'id': self.q['id']})
        if phase == 'architecture':
            payload['destinations'][0].update(status='existing', action='enrichir')
        if phase in ('roadmap', 'consolidation'):
            action = payload['actions'][0]
            action.update(target='https://example.invalid/test', opportunity_id='o1', target_id='u1',
                          decision_type='execute', owner='Consultant', indicator='Demandes qualifiées',
                          measurement_window='30 jours', baseline=dict(status='unmeasured', value=None, reason='Accès absent'))
            payload['actions'] = [dict(action, id='act-' + name, recipient=name, title='Action ' + name)
                                  for name in ('contenu', 'off-site', 'technique')]
        if phase == 'strategie-globale':
            payload['sections'] = [dict(id=key, content='Constat et limite synthétiques',
                                   source_refs=[ref for m, ref in zip(task['upstream'], refs) if m['phase'] in SECTIONS[key][1]])
                                   for key in sections(task['project']['brief']['mode'])]
        return dict(result, stage_payload=dict(payload, source_refs=refs))

    def through(self, project, last='controle'):
        for _ in range(25):
            wave = self.team.run_ready(project, provider=self.provider)
            self.assertFalse(wave['errors'], wave['errors'])
            self.assertEqual(len(wave['results']), 1, wave['next'])
            mission = wave['results'][0]
            self.team.approve(mission['id'], mission['sha'], 'Accord synthétique', True)
            if mission['phase'] == last:
                return mission
        self.fail('Phase non atteinte : ' + last)

    def test_no_cadrage_and_missing_gsc_ai_unmeasured(self):
        project = self.team.start(self.brief)['project']['id']
        self.through(project, 'observations')
        state = self.team.status(project)
        self.assertIn('cadrage', self.calls)
        self.assertIn('diagnostic', self.calls)
        self.assertNotIn('observations', self.calls)
        self.assertEqual(state['projects'][0]['evidence']['slots']['gsc']['state'], 'unavailable')
        observation = next(m for m in state['missions'] if m['phase'] == 'observations')
        self.assertIsNone(observation['result']['stage_payload']['metrics'][0]['client_citations'])

    def test_cadrage_partially_available_calls_only_missing_pieces(self):
        self.seed(audit=False, demand=False)
        project = self.team.start(self.brief)['project']['id']
        self.through(project, 'diagnostic')
        self.assertEqual(self.calls, ['diagnostic'])
        self.assertEqual(self.team.next(project)['specialist_requests']['cadrage']['request'], [])

    def test_reused_audit_and_research_full_strategy_delivery_and_replay(self):
        self.seed()
        project = self.team.start(self.brief)['project']['id']
        self.through(project)
        self.assertNotIn('diagnostic', self.calls)
        self.assertNotIn('exploration', self.calls)
        self.assertTrue(self.team.next(project)['complete'])
        delivery = self.team.delivery(project)
        self.assertEqual(self.team.delivery(project), delivery)
        packets = {p['recipient']: p for p in delivery['handoffs']}
        for name in ('contenu', 'off-site', 'performance', 'technique'):
            packet = packets[name]
            first = self.team.receive(project, name, packet['sha256'])
            self.assertEqual(first, self.team.receive(project, name, packet['sha256']))
            self.assertEqual(first['packet']['actions'][0]['destination']['status'], 'existing')
        self.assertEqual(len(packets['performance']['engagements']), 3)
        self.assertIn('Les prochaines décisions', delivery['markdown'])
        self.assertEqual(self.team.start(self.brief)['project']['id'], project)
        self.assertEqual(self.team.run_ready(project, provider=self.provider)['attempted'], [])
        self.assertEqual(len([e for e in self.team.status(project)['events'] if e['action'] == 'handoff-received']), 4)
        self.register('indexation', [self.check('indexation')], version=2)
        revision = self.team.refresh(project, 'Nouveau crawl synthétique')
        self.assertEqual(revision['changed_slots'], ['indexation'])
        self.assertEqual(revision['project']['revision'], 2)
        by_phase = {m['phase']: m for m in self.team.status(project)['missions']}
        self.assertEqual(by_phase['cadrage']['status'], 'approved')
        self.assertEqual(by_phase['exploration']['status'], 'approved')
        self.assertEqual(by_phase['diagnostic']['status'], 'queued')
        with self.assertRaises(ValueError):
            self.team.receive(project, 'contenu', packets['contenu']['sha256'])

    def test_conflict_staleness_changed_source_and_idempotent_start(self):
        self.register('offer', 'Périmètre périmé', expired=True)
        self.register('problem', 'Sujet A')
        self.register('problem', 'Sujet B', identity='autre')
        self.register('audience', 'Acheteur')
        with ThreadPoolExecutor(max_workers=3) as pool:
            projects = list(pool.map(lambda _: self.team.start(self.brief), range(3)))
        self.assertEqual(len({p['project']['id'] for p in projects}), 1)
        p = projects[0]['project']
        self.assertEqual(p['evidence']['slots']['offer']['state'], 'expired')
        self.assertEqual(p['evidence']['slots']['problem']['state'], 'conflict')
        self.assertEqual(self.team.run_ready(p['id'], provider=self.provider)['results'][0]['status'], 'blocked')
        self.assertFalse(self.calls)
        self.source.write_text('Source modifiée', encoding='utf-8')
        state = inventory(p['brief'])
        self.assertEqual(state['slots']['audience']['state'], 'missing')
        self.assertTrue(state['warnings'])

    def test_phase_validation_from_real_team_registry(self):
        path = self.register('offer', BUSINESS['offer'])
        record = json.loads(path.read_text())
        folder = self.vault / 'wiki/cadrage/example'
        from paths import vault_root
        script = vault_root() / '.seokb/runtime/teams/etat.py'
        artifact = str(self.vault / record['artifact']['source_file'])
        commands = [['init', 'cadrage', str(folder), '--nom', 'Fixture', '--site', 'example.invalid']]
        commands += [['livre', str(folder), phase, artifact] for phase in
                     ('inventaire', 'collecte-documentaire', 'pre-audit', 'commercial', 'entretiens', 'contexte')]
        commands.append(['valide', str(folder), 'contexte', '--message', 'Accord de recette'])
        for args in commands:
            subprocess.run([sys.executable, str(script), *args], check=True, capture_output=True, text=True)
        state = folder / '.team/etat.json'
        record['approval'] = dict(self.ref(state), date=str(date.today()), reference='Accord de recette', phase='contexte')
        path.write_text(json.dumps(record))
        project = self.team.start(self.brief)['project']
        self.assertEqual(project['evidence']['slots']['offer']['state'], 'reusable')

    def test_legacy_batch_import_does_not_count_unresolved_citations_or_unclassified_recommendations(self):
        panel = dict(questions=[dict(id='X', question=QUESTION)], protocol=dict(
            engines=['fixture'], repetitions=2, mode='api_search', country='unknown', language='unknown',
            paid=True, brands=[dict(id='fixture', aliases=['Fixture'])]))
        origin = self.vault / 'old-collector.json'
        raw = dict(question=QUESTION, engine='fixture', run=1, text='Fixture dans la réponse.',
                   model='fixture', searchInvoked=True, citedSources=[], unresolvedCitations=1)
        origin.write_text(json.dumps({'results': [raw, dict(raw, run=2, searchInvoked=False)],
                                       'date': '2026-01-07T10-00-00', 'targets': ['example.invalid']}))
        projection = project_legacy_batch(panel, origin, self.vault, self.brief['site'])
        self.register('geo', projection['value'], originals=[origin])
        project = self.team.start(self.brief)['project']
        metric = validate_geo(dict(project=project), panel,
                              project_rows(panel, projection['value'], {origin.name}))[0]
        self.assertEqual(metric['client_mentions'], [1, 1])
        self.assertIsNone(metric['client_citations'])
        self.assertIsNone(metric['client_recommendations'])
        self.assertEqual(metric['not_tested'], 1)

    def test_geo_native_citations_and_recommendations_require_original(self):
        panel = dict(questions=[dict(id='X', question=QUESTION)], protocol=dict(
            engines=['moteur test'], repetitions=2, mode='api_search', country='FR', language='fr',
            paid=False, brands=[dict(id='fixture', aliases=['Fixture']), dict(id='pair', aliases=['Pair'])]))
        origin = self.vault / 'geo-original.json'
        raw = dict(question=QUESTION, response='Je recommande Fixture. Pair est aussi cité.', provider='fixture',
                   engine='moteur test', mode='api_search', model='fixture', source_id='provider-001',
                   collected_at='2026-01-07T10:00:00+00:00', country='FR', language='fr',
                   native_citations=['https://example.invalid/offre'], text_links=[])
        origin.write_text(json.dumps(raw), encoding='utf-8')
        row = dict(raw, question_id='X', repetition=1, status='ok', provenance='imported_original',
                   source_file=origin.name, receipt_sha256=digest(origin), recommendations={'fixture': 'Je recommande Fixture.'})
        self.register('geo', [row], originals=[origin])
        project = self.team.start(self.brief)['project']
        task = dict(project=project)
        payload = project_rows(panel, [row], {origin.name})
        metric = validate_geo(task, panel, payload)[0]
        self.assertEqual(metric['client_citations'], [1, 1])
        self.assertEqual(metric['client_recommendations'], [1, 1])
        self.assertEqual(metric['mention_share']['fixture'], [1, 2])
        self.assertEqual(metric['not_tested'], 1)
        row['native_citations'] = []
        with self.assertRaisesRegex(ValueError, 'Original GEO différent'):
            validate_geo(task, panel, payload)


if __name__ == '__main__':
    unittest.main()
