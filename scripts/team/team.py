"""Durable strategy team coordinator. CLI mutates only its own data directory."""
from __future__ import annotations
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import uuid

from paths import pid_alive, team_root, vault_root

ROLES = ('analyse-semantique', 'pilote', 'go-to-market', 'business', 'recherche', 'strategie-mot-cle', 'diagnostic-seo', 'visibilite-ia', 'architecture-roadmap', 'qualite')
PHASES = ('intentions', 'questions', 'preuves')


def now():
    return datetime.now(timezone.utc).isoformat()


def dump(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def sha(value):
    return hashlib.sha256(dump(value).encode()).hexdigest()


class Team:
    def __init__(self, root=None):
        self.root = Path(root or team_root()).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        with self.db() as db:
            db.executescript('''
                CREATE TABLE IF NOT EXISTS projects(id TEXT PRIMARY KEY, data TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS missions(id TEXT PRIMARY KEY, project_id TEXT NOT NULL, data TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS strategy_handoffs(id TEXT, version INTEGER, body TEXT NOT NULL,
                    received_at TEXT, PRIMARY KEY(id,version));
                CREATE TABLE IF NOT EXISTS history(mission_id TEXT, version INTEGER, data TEXT, archived_at TEXT);
                CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY AUTOINCREMENT, project_id TEXT, mission_id TEXT, action TEXT, detail TEXT, created TEXT);
            ''')

    @contextmanager
    def db(self):
        db = sqlite3.connect(self.root / 'team.sqlite3', timeout=30)
        try:
            db.execute('BEGIN IMMEDIATE')
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def _get(self, db, table, identity):
        row = db.execute('SELECT data FROM ' + table + ' WHERE id=?', (identity,)).fetchone()
        if not row:
            raise ValueError('Projet ou mission introuvable : ' + identity)
        return json.loads(row[0])

    def _save(self, db, mission):
        mission['updated'] = now()
        db.execute('INSERT OR REPLACE INTO missions VALUES(?,?,?)', (mission['id'], mission['project_id'], dump(mission)))

    def _event(self, db, project_id, mission_id, action, detail):
        db.execute('INSERT INTO events(project_id,mission_id,action,detail,created) VALUES(?,?,?,?,?)', (project_id, mission_id, action, dump(detail), now()))

    def _missions(self, db, project_id):
        missions = [json.loads(row[0]) for row in db.execute('SELECT data FROM missions WHERE project_id=? ORDER BY rowid', (project_id,))]
        return [m for m in missions if m['status'] != 'retired']

    def _new(self, db, project_id, role, phase, subject, depends):
        m = dict(id=uuid.uuid4().hex, project_id=project_id, role=role, phase=phase, subject=subject,
                 depends=list(depends), status='queued', version=1, result=None, artifact_path=None,
                 sha=None, execution=None, approval=None, correction=None, source_files=[], created=now(), updated=now())
        self._save(db, m)
        self._event(db, project_id, m['id'], 'created', {'role': role, 'phase': phase})
        return m

    def start(self, brief):
        if not isinstance(brief, dict):
            raise ValueError('Brief JSON objet requis.')
        version = brief.get('workflow_version', 4 if {'objective', 'request'} <= brief.keys() else 5)
        if version == 5:
            brief = dict(brief)
            brief.setdefault('objective', 'Objectif commercial à confirmer')
            brief.setdefault('request', 'Lancer la stratégie SEO/GEO')
            brief.setdefault('mode', 'seo-geo')
            brief['access'] = self._access(brief.get('access', {}))
        for key in ('name', 'site', 'objective', 'request'):
            if not isinstance(brief.get(key), str) or not brief[key].strip():
                raise ValueError('Champ requis : ' + key)
        if brief.get('mode') not in ('seo', 'geo', 'seo-geo'):
            raise ValueError('Mode attendu : seo, geo ou seo-geo.')
        if type(version) is not int or version not in (1, 2, 3, 4, 5):
            raise ValueError('Version workflow attendue : 1, 2, 3, 4 ou 5.')
        if version == 4:
            brief = dict(brief, semantic_after='priorisation')
        elif 'semantic_after' in brief:
            raise ValueError('Parcours historique sans étape sémantique.')
        if version == 5:
            brief['semantic_after'] = 'priorisation'
        keywords = brief.get('seeds', brief.get('keywords', [])) if version >= 3 else brief.get('keywords')
        if not isinstance(keywords, list) or (version < 3 and not 5 <= len(keywords) <= 10):
            raise ValueError('Fournir de 5 à 10 mots-clés business validés pour le workflow historique.')
        if any(not isinstance(k, str) or not k.strip() for k in keywords):
            raise ValueError('Chaque mot-clé indicatif doit être une chaîne non vide.')
        keywords = [' '.join(k.split()) for k in keywords]
        if len(set(k.casefold() for k in keywords)) != len(keywords):
            raise ValueError('Les mots-clés doivent être uniques.')
        vault_input = brief.get('vault', str(vault_root()))
        if not isinstance(vault_input, str) or not vault_input.strip():
            raise ValueError('Chemin de coffre invalide.')
        vault = Path(vault_input).expanduser().resolve()
        if not vault.is_dir() or not (vault / 'AGENTS.md').is_file():
            raise ValueError('Le coffre doit exister et contenir AGENTS.md.')
        brief = dict(brief, vault=str(vault), workflow_version=version)
        if version >= 3:
            brief.pop('keywords', None)
            brief['seeds'] = keywords
        else:
            brief['keywords'] = keywords
        p = dict(id=uuid.uuid4().hex, brief=brief, name=brief['name'], site=brief['site'], mode=brief['mode'], created=now())
        with self.db() as db:
            if version == 5:
                from evidence import inventory, scope
                snapshot = inventory(brief)
                matches = [json.loads(row[0]) for row in db.execute('SELECT data FROM projects ORDER BY rowid DESC')]
                for project in matches:
                    old = project['brief']
                    if old.get('workflow_version') == 5 and old['vault'] == brief['vault'] and scope(old) == snapshot['scope'] and old['mode'] == brief['mode']:
                        return dict(project=project, mission=self._missions(db, project['id'])[0], resumed=True)
                p.update(evidence=snapshot, revision=1)
            db.execute('INSERT INTO projects VALUES(?,?)', (p['id'], dump(p)))
            m = self._new(db, p['id'], 'pilote', 'cadrage', {'seeds' if version >= 3 else 'keywords': keywords}, [])
        return dict(project=p, mission=m)

    def _integrity(self, mission):
        result = mission['result']
        if not result or sha(result) != mission['sha']:
            raise ValueError('Version du livrable invalide : ' + mission['id'])
        artifact = Path(mission['artifact_path']).resolve()
        artifact.relative_to(self.root)
        if not artifact.is_file() or artifact.read_text(encoding='utf-8') != result['artifact_markdown']:
            raise ValueError('Livrable modifié ou absent : ' + mission['id'])
        for source in mission.get('source_files', []):
            path = Path(source['path'])
            if str(path.resolve()) != source['resolved_path'] or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != source['sha256']:
                raise ValueError('Pièce source modifiée ou absente : ' + source['path'])

    def _approved(self, db, identity, seen=None):
        seen = set() if seen is None else seen
        if identity in seen:
            raise ValueError('Cycle de dépendances.')
        seen.add(identity)
        m = self._get(db, 'missions', identity)
        if m['status'] != 'approved' or not m['approval'] or m['approval']['sha'] != m['sha']:
            raise ValueError('Validation requise : ' + identity)
        self._integrity(m)
        project = self._get(db, 'projects', m['project_id'])
        if project['brief'].get('workflow_version') == 5:
            from evidence import checkpoints, phase_inputs
            checkpoints(Path(project['brief']['vault']), phase_inputs(project, m['phase']).values())
        for dep in m['depends']:
            self._approved(db, dep, seen.copy())
        return m

    def _upstream(self, db, m):
        collected = {}
        def visit(identity):
            item = self._approved(db, identity)
            for dep in item['depends']:
                if dep not in collected:
                    visit(dep)
            collected[identity] = item
        for dep in m['depends']:
            visit(dep)
        return list(collected.values())

    def _validate_keyword(self, db, m, result):
        if m['role'] == 'strategie-mot-cle' and result['status'] == 'review':
            from keyword_adapter import validate
            validate({'project': self._get(db, 'projects', m['project_id']), 'mission': m,
                      'upstream': self._upstream(db, m)}, result)

    def _validate_stage(self, db, m, result, execution=None):
        project = self._get(db, 'projects', m['project_id'])
        if project['brief'].get('workflow_version', 1) in (2, 3, 4, 5) and m['role'] != 'strategie-mot-cle':
            from contracts import validate
            trace = execution if execution is not None else m.get('execution') or {}
            validate({'project': project, 'mission': m, 'upstream': self._upstream(db, m),
                      'workspace': trace.get('workspace')}, result)

    def _check_workflow(self, db, m):
        from orchestration import check_mission
        check_mission(self, db, m)

    def _needs_bundle(self, db, mission):
        project = self._get(db, 'projects', mission['project_id'])
        if project['brief'].get('workflow_version', 1) >= 3:
            return mission['phase'] == 'consolidation'
        return mission['role'] == 'architecture-roadmap'

    def _check_portfolio(self, db, m, result):
        from orchestration import check_portfolio_revision
        check_portfolio_revision(self._get(db, 'projects', m['project_id']),
                                 self._missions(db, m['project_id']), m, result)

    def _ready(self, db, m):
        self._check_workflow(db, m)
        if m['status'] != 'queued':
            raise ValueError('Mission non disponible : ' + m['status'])
        for dep in m['depends']:
            self._approved(db, dep)
        if self._needs_bundle(db, m):
            self._bundle(db, m['project_id'])

    def add_mission(self, project_id, role, phase, subject=None, depends=None):
        if role not in ROLES or not isinstance(phase, str) or not phase.strip():
            raise ValueError('Rôle ou phase invalide.')
        if role == 'strategie-mot-cle':
            raise ValueError('Utiliser fanout puis advance pour les missions par mot-clé.')
        subject, depends = subject or {}, depends or []
        if not isinstance(subject, dict) or not depends:
            raise ValueError('Objet subject et dépendances explicites requis.')
        with self.db() as db:
            project = self._get(db, 'projects', project_id)
            if project['brief'].get('workflow_version', 1) in (2, 3, 4, 5):
                raise ValueError('Workflow structuré : utiliser prepare pour créer les missions du graphe.')
            for dep in depends:
                m = self._get(db, 'missions', dep)
                if m['project_id'] != project_id:
                    raise ValueError('Dépendance hors projet.')
            if role == 'architecture-roadmap':
                bundle = self._bundle(db, project_id)
                depends = list(dict.fromkeys(list(depends) + [entry['phases'][-1]['id'] for entry in bundle['keywords']]))
            return self._new(db, project_id, role, phase, subject, depends)

    def fanout(self, project_id):
        with self.db() as db:
            p = self._get(db, 'projects', project_id)
            missions = self._missions(db, project_id)
            if p['brief'].get('workflow_version', 1) >= 3:
                from orchestration import portfolio
                keywords = portfolio(p, missions, approved_only=True)
                gate = 'strategie-globale' if p['brief'].get('semantic_after')=='priorisation' else 'priorisation'
                predecessor = next((m for m in missions if m['phase']==gate),None)
                if predecessor is None:
                    raise ValueError('Stratégie et analyse sémantique à valider avant les spécialistes.')
            else:
                keywords = p['brief']['keywords']
                predecessor = next(m for m in missions if m['phase'] == 'cadrage' and m['role'] == 'pilote')
            self._approved(db, predecessor['id'])
            subjects = {}
            if p['brief'].get('workflow_version') == 5:
                from orchestration import specifications
                subjects = {s['subject']['keyword']: s['subject'] for s in specifications(p, missions)
                            if s['phase'] == 'intentions'}
            result = []
            for keyword in keywords:
                existing = next((m for m in missions if m['role'] == 'strategie-mot-cle' and m['phase'] == 'intentions' and m['subject']['keyword'] == keyword), None)
                result.append(existing or self._new(db, project_id, 'strategie-mot-cle', 'intentions', subjects.get(keyword) or {'keyword': keyword, 'agent_key': project_id + ':keyword-' + str(keywords.index(keyword) + 1)}, [predecessor['id']]))
            return result

    def advance(self, identity):
        with self.db() as db:
            m = self._approved(db, identity)
            if m['role'] != 'strategie-mot-cle' or m['phase'] not in PHASES[:-1]:
                raise ValueError('Seules intentions et questions peuvent avancer.')
            phase = PHASES[PHASES.index(m['phase']) + 1]
            existing = next((n for n in self._missions(db, m['project_id']) if n['role'] == m['role'] and n['phase'] == phase and n['subject'].get('keyword') == m['subject']['keyword']), None)
            return existing or self._new(db, m['project_id'], m['role'], phase, dict(m['subject']), [identity])

    def _bundle(self, db, project_id):
        p = self._get(db, 'projects', project_id)
        missions = self._missions(db, project_id)
        from orchestration import portfolio
        keywords = portfolio(p, missions, approved_only=True)
        if p['brief'].get('workflow_version', 1) >= 3:
            selected = next(m for m in missions if m['phase'] == 'priorisation')
            self._approved(db, selected['id'])
        entries = []
        for keyword in keywords:
            phases = []
            for phase in PHASES:
                matches = [m for m in missions if m['role'] == 'strategie-mot-cle' and m['subject'].get('keyword') == keyword and m['phase'] == phase]
                if len(matches) != 1:
                    raise ValueError('Stratégie incomplète : ' + keyword + ' / ' + phase)
                approved = self._approved(db, matches[0]['id'])
                self._validate_keyword(db, approved, approved['result'])
                phases.append(approved)
            entries.append({'keyword': keyword, 'phases': phases})
        return {'project_id': project_id, 'keywords': entries, 'generated': now()}

    def bundle(self, project_id):
        with self.db() as db:
            return self._bundle(db, project_id)

    @staticmethod
    def validate_result(result):
        if not isinstance(result, dict):
            raise ValueError('Résultat objet requis.')
        required = ('status', 'summary', 'artifact_markdown', 'facts', 'blockers', 'next_actions')
        if any(k not in result for k in required) or result['status'] not in ('review', 'blocked'):
            raise ValueError('Résultat incomplet ou statut invalide.')
        for key in ('summary', 'artifact_markdown'):
            if not isinstance(result[key], str) or not result[key].strip():
                raise ValueError('Texte requis : ' + key)
        for key in ('facts', 'blockers', 'next_actions'):
            if not isinstance(result[key], list):
                raise ValueError('Liste requise : ' + key)
        if 'source_files' in result:
            raise ValueError('Les empreintes des sources sont produites par le contrôleur.')
        if '_execution' in result:
            raise ValueError('La trace doit provenir du fournisseur, séparément du livrable.')
        return result

    def _source_snapshot(self, db, m, result, execution):
        project = self._get(db, 'projects', m['project_id'])
        if project['brief'].get('workflow_version', 1) not in (2, 3, 4, 5) or m['role'] == 'strategie-mot-cle' or result['status'] != 'review':
            return []
        vault = Path(project['brief']['vault']).resolve()
        roots = [vault]
        if execution and execution.get('workspace'):
            roots.append(Path(execution['workspace']).resolve())
        paths = {}
        def walk(value):
            if isinstance(value, dict):
                for field, child in value.items():
                    if field in ('source_file', 'trace_file', 'business_dataset') and child is not None:
                        if not isinstance(child, str) or not child.strip():
                            raise ValueError('Référence fichier source invalide : ' + field)
                        raw = Path(child).expanduser()
                        raw = raw if raw.is_absolute() else vault / raw
                        resolved = raw.resolve()
                        if not any(resolved.is_relative_to(root) for root in roots) or not resolved.is_file():
                            raise ValueError('Pièce source absente ou hors périmètre : ' + child)
                        paths[str(raw)] = {'path': str(raw), 'resolved_path': str(resolved),
                                           'sha256': hashlib.sha256(resolved.read_bytes()).hexdigest()}
                    else:
                        walk(child)
            elif isinstance(value, list):
                for child in value:
                    walk(child)
        if project['brief'].get('workflow_version') == 5:
            from evidence import checkpoints, phase_inputs
            paths.update(checkpoints(vault, phase_inputs(project, m['phase']).values()))
        walk(result.get('stage_payload', {}))
        return [paths[name] for name in sorted(paths)]

    def _submit(self, db, m, result, execution=None):
        self.validate_result(result)
        self._check_workflow(db, m)
        if m['status'] not in ('queued', 'running'):
            raise ValueError('Réviser avant de remplacer un livrable existant.')
        for dep in m['depends']:
            self._approved(db, dep)
        if self._needs_bundle(db, m):
            self._bundle(db, m['project_id'])
        self._validate_keyword(db, m, result)
        self._validate_stage(db, m, result, execution)
        self._check_portfolio(db, m, result)
        project = self._get(db, 'projects', m['project_id'])
        if project['brief'].get('workflow_version') == 5 and m['phase'] == 'observations' and result['status'] == 'review':
            from geo_evidence import metrics
            panel = next(p['result']['stage_payload'] for p in self._upstream(db, m) if p['phase'] == 'panel')
            payload = result['stage_payload']
            result = dict(result, stage_payload=dict(payload, metrics=metrics(panel, payload['observations'], project['site'])))
        source_files = self._source_snapshot(db, m, result, execution)
        folder = self.root / 'artifacts' / m['id']
        folder.mkdir(parents=True, exist_ok=True)
        artifact = folder / ('v%s.md' % m['version'])
        if artifact.exists():
            raise ValueError('Version de livrable déjà présente.')
        artifact.write_text(result['artifact_markdown'], encoding='utf-8')
        m.update(status=result['status'], result=result, artifact_path=str(artifact), sha=sha(result), execution=execution, source_files=source_files)
        self._save(db, m)
        self._event(db, m['project_id'], m['id'], 'submitted', {'sha': m['sha'], 'execution': execution})
        return m

    def submit(self, identity, result, execution=None):
        with self.db() as db:
            m = self._get(db, 'missions', identity)
            if m['status'] == 'running':
                raise ValueError('Mission en cours : seul son fournisseur peut remettre le résultat.')
            self._require_previous_review(db, m)
            return self._submit(db, m, result, execution)

    def approve(self, identity, fingerprint, message, user_approved=False):
        if not user_approved or not isinstance(message, str) or not message.strip():
            raise ValueError('Accord humain explicite et message exact requis.')
        with self.db() as db:
            m = self._get(db, 'missions', identity)
            if m['status'] != 'review' or fingerprint != m['sha']:
                raise ValueError('Version non présentée ou empreinte incorrecte.')
            self._integrity(m)
            self._check_workflow(db, m)
            self._validate_keyword(db, m, m['result'])
            self._validate_stage(db, m, m['result'])
            self._check_portfolio(db, m, m['result'])
            for dep in m['depends']:
                self._approved(db, dep)
            if self._needs_bundle(db, m):
                self._bundle(db, m['project_id'])
            m.update(status='approved', approval={'sha': fingerprint, 'message': message, 'at': now()})
            self._save(db, m)
            self._event(db, m['project_id'], identity, 'approved', m['approval'])
            project = self._get(db, 'projects', m['project_id'])
            if project['brief'].get('workflow_version') == 5 and m['phase'] == 'priorisation':
                kept = m['result']['stage_payload']['keywords']
                for item in self._missions(db, m['project_id']):
                    if item['role'] == 'strategie-mot-cle' and item['subject']['keyword'] not in kept:
                        item['status'] = 'retired'
                        self._save(db, item)
                        self._event(db, item['project_id'], item['id'], 'retired', {'priorisation': m['sha']})
            return m

    def revise(self, identity, message):
        if not message.strip():
            raise ValueError('Consigne de correction requise.')
        with self.db() as db:
            m = self._get(db, 'missions', identity)
            missions = self._missions(db, m['project_id'])
            affected = {identity}
            changed = True
            while changed:
                changed = False
                for item in missions:
                    if set(item['depends']) & affected and item['id'] not in affected:
                        affected.add(item['id'])
                        changed = True
            # Consolidations depend on the complete portfolio even if not named explicitly.
            project = self._get(db, 'projects', m['project_id'])
            if m['role'] == 'strategie-mot-cle' and project['brief'].get('workflow_version', 1) < 3:
                affected.update(n['id'] for n in missions if n['role'] == 'architecture-roadmap')
                while True:
                    added = {n['id'] for n in missions if set(n['depends']) & affected} - affected
                    if not added:
                        break
                    affected.update(added)
            if any(n['status'] == 'running' for n in missions if n['id'] in affected):
                raise ValueError('Attendre la fin des missions en cours avant correction.')
            self._reset(db, missions, affected, message, identity)
            return {'affected': sorted(affected)}

    def _reset(self, db, missions, affected, message, identity=None):
        for item in missions:
            if item['id'] not in affected:
                continue
            db.execute('INSERT INTO history VALUES(?,?,?,?)', (item['id'], item['version'], dump(item), now()))
            item.update(version=item['version'] + 1, status='queued', previous_result=item['result'], result=None,
                        sha=None, artifact_path=None, approval=None, execution=None, source_files=[],
                        correction=message if identity is None or item['id'] == identity else 'Entrée révisée : ' + identity)
            self._save(db, item)
            self._event(db, item['project_id'], item['id'], 'revised', {'reason': item['correction']})

    def retry(self, identity):
        with self.db() as db:
            m = self._get(db, 'missions', identity)
            if m['status'] != 'failed':
                raise ValueError('retry réservé aux échecs techniques ; utiliser revise pour un blocage métier.')
            m['status'] = 'queued'
            self._save(db, m)
            self._event(db, m['project_id'], identity, 'retry', {})
            return m

    def recover(self, identity):
        with self.db() as db:
            m = self._get(db, 'missions', identity)
            if m['status'] != 'running':
                raise ValueError('recover réservé aux missions interrompues en cours.')
            pid = m.get('owner_pid')
            if not isinstance(pid, int) or pid <= 0:
                raise ValueError('PID propriétaire absent ; vérifier manuellement le processus.')
            if pid_alive(pid):
                raise ValueError('Processus propriétaire toujours actif ; attendre sa fin.')
            m.update(status='failed', error='Processus propriétaire arrêté ; reprise explicite requise.')
            self._save(db, m)
            self._event(db, m['project_id'], identity, 'recovered', {'owner_pid': pid})
            return m

    def _require_previous_review(self, db, mission):
        for other in self._missions(db, mission['project_id']):
            if other['id'] == mission['id']:
                continue
            label = f"{other['role']} / {other['phase']}"
            if other['status'] == 'running':
                raise ValueError(f'Mission en cours : attendre la remise de {label}.')
            if other['status'] == 'review':
                raise ValueError(f'Contrôle en attente : examiner la remise de {label}.')

    def run(self, identity, provider=None):
        with self.db() as db:
            m = self._get(db, 'missions', identity)
            self._ready(db, m)
            self._require_previous_review(db, m)
            project = self._get(db, 'projects', m['project_id'])
            upstream = self._upstream(db, m)
            m['status'] = 'running'
            m['owner_pid'] = os.getpid()
            m['attempt_id'] = uuid.uuid4().hex
            self._save(db, m)
            self._event(db, m['project_id'], identity, 'started', {})
        workspace = self.root / 'workspaces' / identity / ('v%s-%s' % (m['version'], uuid.uuid4().hex))
        workspace.mkdir(parents=True, exist_ok=False)
        try:
            task = {'project': project, 'mission': m, 'upstream': upstream}
            result = None
            if project['brief'].get('workflow_version') == 5:
                from evidence import local_result, phase_inputs
                # Only the selected phase receives vault evidence, never unrelated records.
                scoped = dict(project, evidence={'slots': phase_inputs(project, m['phase'])})
                task = dict(task, project=scoped)
                result = local_result(task)
                if result is not None:
                    result['_execution'] = {'provider': 'local', 'workspace': str(workspace), 'mode': 'projection du coffre'}
            if result is None:
                if provider is None:
                    from providers import run as provider
                result = provider(task, workspace)
            result = dict(result)
            execution = result.pop('_execution', None)
            if not isinstance(execution, dict):
                raise ValueError('Trace du fournisseur absente.')
            with self.db() as db:
                current = self._get(db, 'missions', identity)
                if current['status'] != 'running' or current.get('attempt_id') != m['attempt_id'] or current['version'] != m['version']:
                    raise ValueError('La tentative ne possède plus cette mission.')
                return self._submit(db, current, result, execution)
        except BaseException as exc:
            with self.db() as db:
                current = self._get(db, 'missions', identity)
                if current['status'] == 'running' and current.get('attempt_id') == m['attempt_id'] and current['version'] == m['version']:
                    current.update(status='failed', error=type(exc).__name__ + ': ' + str(exc)[:600])
                    self._save(db, current)
                    self._event(db, current['project_id'], identity, 'failed', {'error': current['error']})
            raise

    def prepare(self, project_id):
        from orchestration import prepare
        return prepare(self, project_id)

    def run_ready(self, project_id, max_jobs=1, workers=1, provider=None):
        from orchestration import run_ready
        return run_ready(self, project_id, max_jobs, workers, provider)

    def next(self, project_id):
        with self.db() as db:
            project = self._get(db, 'projects', project_id)
        if project['brief'].get('workflow_version', 1) in (2, 3, 4, 5):
            from orchestration import inspect
            return inspect(self, project_id)
        with self.db() as db:
            self._get(db, 'projects', project_id)
            missions = self._missions(db, project_id)
            ready, review, blocked = [], [], []
            for m in missions:
                if m['status'] == 'review':
                    review.append(m)
                elif m['status'] == 'queued':
                    try:
                        self._ready(db, m)
                        ready.append(m)
                    except ValueError as exc:
                        blocked.append(dict(m, blocking_reason=str(exc)))
                elif m['status'] in ('blocked', 'failed', 'running'):
                    blocked.append(m)
            recommendation = 'Présenter les livrables à valider.' if review else 'Exécuter une mission disponible.' if ready else 'Examiner les blocages.' if blocked else 'Créer les missions de la phase suivante dans le périmètre validé.'
            return {'project_id': project_id, 'ready': ready, 'review': review, 'blocked': blocked, 'recommendation': recommendation}

    @staticmethod
    def _access(access):
        if not isinstance(access, dict) or not set(access) <= {'search_console', 'ai', 'external_review'}:
            raise ValueError('Accès attendus : search_console, ai et external_review.')
        if any(state not in ('available', 'unavailable', 'unknown') for state in access.values()):
            raise ValueError('Accès : renseigner un état, sans secret ni identifiant.')
        return dict(access)

    def refresh(self, project_id, message, access=None):
        from evidence import SLOTS, inventory
        if not isinstance(message, str) or not message.strip():
            raise ValueError('Motif d’actualisation requis.')
        with self.db() as db:
            project = self._get(db, 'projects', project_id)
            if project['brief'].get('workflow_version') != 5:
                raise ValueError('Dossier historique : réviser les phases concernées avec revise.')
            brief = project['brief']
            old = project['evidence']
            if access is not None:
                brief = dict(brief, access=self._access(access))
            fresh = inventory(brief)
            changed = {slot for slot, row in fresh['slots'].items() if old['slots'].get(slot) != row}
            if brief.get('access', {}).get('ai') != project['brief']['access'].get('ai'):
                changed.add('geo')
            if not changed and old == fresh and brief == project['brief']:
                return {'project': project, 'affected': [], 'changed_slots': []}
            phases = {phase for phase, slots in SLOTS.items() if changed.intersection(slots)}
            missions = self._missions(db, project_id)
            affected = {item['id'] for item in missions if item['phase'] in phases}
            while True:
                added = {item['id'] for item in missions if set(item['depends']) & affected} - affected
                if not added:
                    break
                affected.update(added)
            if any(item['status'] == 'running' for item in missions if item['id'] in affected):
                raise ValueError('Attendre la remise de la mission en cours.')
            project.update(brief=brief, evidence=fresh, revision=project['revision'] + 1)
            db.execute('UPDATE projects SET data=? WHERE id=?', (dump(project), project_id))
            self._reset(db, missions, affected, message)
            self._event(db, project_id, None, 'evidence-refreshed',
                        {'changed_slots': sorted(changed), 'revision': project['revision'], 'message': message})
            return {'project': project, 'affected': sorted(affected), 'changed_slots': sorted(changed)}

    def _final_delivery(self, db, project_id):
        project = self._get(db, 'projects', project_id)
        if project['brief'].get('workflow_version') != 5:
            raise ValueError('Contrat de remise structurée disponible à partir du workflow 5.')
        final = next((m for m in self._missions(db, project_id) if m['phase'] == 'controle'), None)
        if final is None:
            raise ValueError('Contrôle final approuvé requis pour la remise.')
        final = self._approved(db, final['id'])
        if final['result']['stage_payload']['verdict'] != 'conforme':
            raise ValueError('La remise attend un contrôle conforme.')
        phases = {m['phase']: m for m in self._upstream(db, final)}
        return project, final, phases

    def geo_import(self, project_id, source_file):
        from evidence import file_in
        from geo_evidence import project_legacy_batch
        with self.db() as db:
            project = self._get(db, 'projects', project_id)
            if project['brief'].get('workflow_version') != 5:
                raise ValueError('L’import de lots GEO est disponible à partir du workflow 5.')
            panel = next((m for m in self._missions(db, project_id) if m['phase'] == 'panel'), None)
            if panel is None:
                raise ValueError('Panel approuvé requis avant projection.')
            panel = self._approved(db, panel['id'])['result']['stage_payload']
            vault = Path(project['brief']['vault']).resolve()
            return project_legacy_batch(panel, file_in(vault, source_file), vault, project['site'])

    def delivery(self, project_id):
        from delivery import DESTINATIONS, handoff, performance_actions, render, skill_available
        with self.db() as db:
            project, final, phases = self._final_delivery(db, project_id)
            plan = phases['consolidation']
            payload = {phase: phases[phase]['result']['stage_payload']
                       for phase in ('consolidation', 'strategie-globale', 'opportunites', 'architecture')}
            actions = payload['consolidation']['actions']
            opportunities = {o['id']: o for o in payload['opportunites']['opportunities']}
            architecture = payload['architecture']
            targets = {d['id']: d for d in [*architecture['destinations'], *architecture.get('resources', [])]}
            packets = []
            for recipient in DESTINATIONS:
                selected = [a for a in actions if a['recipient'] == recipient or recipient == 'performance']
                ident = project_id + ':' + recipient
                key = (ident, plan['version'])
                row = db.execute('SELECT body FROM strategy_handoffs WHERE id=? AND version=?', key).fetchone()
                if row:
                    packet = json.loads(row[0])
                else:
                    previous = db.execute('SELECT MAX(version) FROM strategy_handoffs WHERE id=?', (ident,)).fetchone()[0]
                    if not selected and previous is None:
                        continue
                    packet = handoff(project, plan, recipient, selected, opportunities, targets,
                                     skill_available(Path(project['brief']['vault']), recipient), previous)
                    packet['quality'] = {'mission_id': final['id'], 'sha': final['sha']}
                    if recipient == 'performance':
                        packet['engagements'] = performance_actions(packet, plan['approval']['at'], plan['artifact_path'])
                    db.execute('INSERT INTO strategy_handoffs(id,version,body) VALUES(?,?,?)', (*key, dump(packet)))
                packets.append(dict(packet, sha256=sha(packet)))
            return {'project_id': project_id, 'revision': project['revision'], 'handoffs': packets,
                    'markdown': render(project, project['revision'], payload['strategie-globale'],
                                       payload['consolidation'], opportunities.values())}

    def receive(self, project_id, recipient, fingerprint):
        from delivery import DESTINATIONS
        if recipient not in DESTINATIONS:
            raise ValueError('Destinataire inconnu.')
        with self.db() as db:
            _, _, phases = self._final_delivery(db, project_id)
            key = project_id + ':' + recipient, phases['consolidation']['version']
            row = db.execute('SELECT body,received_at FROM strategy_handoffs WHERE id=? AND version=?', key).fetchone()
            if not row or sha(json.loads(row[0])) != fingerprint:
                raise ValueError('Version de transmission courante ou empreinte incorrecte.')
            timestamp = row[1] or now()
            if row[1] is None:
                db.execute('UPDATE strategy_handoffs SET received_at=? WHERE id=? AND version=?', (timestamp, *key))
                self._event(db, project_id, None, 'handoff-received',
                            {'id': key[0], 'version': key[1], 'sha256': fingerprint})
            return {'id': key[0], 'version': key[1], 'received_at': timestamp, 'packet': json.loads(row[0])}

    def status(self, project_id=None):
        with self.db() as db:
            projects = [json.loads(r[0]) for r in db.execute('SELECT data FROM projects ORDER BY rowid')]
            if project_id:
                projects = [self._get(db, 'projects', project_id)]
            missions = [m for p in projects for m in self._missions(db, p['id'])]
            events = [dict(seq=r[0], project_id=r[1], mission_id=r[2], action=r[3], detail=json.loads(r[4]), created=r[5]) for r in db.execute('SELECT * FROM events ORDER BY seq DESC LIMIT 100') if not project_id or r[1] == project_id]
            return {'projects': projects, 'missions': missions, 'events': events}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=None, help='dossier des données (défaut : wiki/projets/team-strategie/data du coffre)')
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('start'); p.add_argument('brief', type=Path)
    p = sub.add_parser('refresh'); p.add_argument('project'); p.add_argument('--message', required=True); p.add_argument('--access', type=Path)
    p = sub.add_parser('geo-import'); p.add_argument('project'); p.add_argument('source_file')
    p = sub.add_parser('delivery'); p.add_argument('project')
    p = sub.add_parser('receive'); p.add_argument('project'); p.add_argument('recipient'); p.add_argument('sha')
    p = sub.add_parser('status'); p.add_argument('project', nargs='?')
    for command in ('next', 'fanout', 'bundle', 'prepare'):
        p = sub.add_parser(command); p.add_argument('project')
    for command in ('advance', 'retry', 'recover', 'run'):
        p = sub.add_parser(command); p.add_argument('mission')
    p = sub.add_parser('run-ready'); p.add_argument('project'); p.add_argument('--max-jobs', type=int, default=1); p.add_argument('--workers', type=int, default=1)
    p = sub.add_parser('add-mission'); p.add_argument('project'); p.add_argument('--role', required=True, choices=ROLES); p.add_argument('--phase', required=True); p.add_argument('--subject', type=Path); p.add_argument('--depends', nargs='+', required=True)
    p = sub.add_parser('submit'); p.add_argument('mission'); p.add_argument('result', type=Path)
    p = sub.add_parser('approve'); p.add_argument('mission'); p.add_argument('sha'); p.add_argument('--message', required=True); p.add_argument('--user-approved', action='store_true')
    p = sub.add_parser('revise'); p.add_argument('mission'); p.add_argument('--message', required=True)
    args = parser.parse_args()
    team = Team(args.root)
    try:
        if args.command == 'start': result = team.start(json.loads(args.brief.read_text(encoding='utf-8')))
        elif args.command == 'refresh': result = team.refresh(args.project, args.message, json.loads(args.access.read_text(encoding='utf-8')) if args.access else None)
        elif args.command == 'geo-import': result = team.geo_import(args.project, args.source_file)
        elif args.command == 'delivery': result = team.delivery(args.project)
        elif args.command == 'receive': result = team.receive(args.project, args.recipient, args.sha)
        elif args.command == 'status': result = team.status(args.project)
        elif args.command in ('next', 'fanout', 'bundle', 'prepare'): result = getattr(team, args.command)(args.project)
        elif args.command in ('advance', 'retry', 'recover', 'run'): result = getattr(team, args.command)(args.mission)
        elif args.command == 'run-ready': result = team.run_ready(args.project, args.max_jobs, args.workers)
        elif args.command == 'add-mission': result = team.add_mission(args.project, args.role, args.phase, json.loads(args.subject.read_text(encoding='utf-8')) if args.subject else {}, args.depends)
        elif args.command == 'submit': result = team.submit(args.mission, json.loads(args.result.read_text(encoding='utf-8')))
        elif args.command == 'approve': result = team.approve(args.mission, args.sha, args.message, args.user_approved)
        elif args.command == 'revise': result = team.revise(args.mission, args.message)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, OSError, RuntimeError) as exc:
        parser.exit(1, str(exc) + '\n')


if __name__ == '__main__':
    main()
