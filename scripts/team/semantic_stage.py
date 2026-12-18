"""Calcul local avant interprétation par le spécialiste. Aucun transfert externe."""
import os
from paths import skills_dir, python_executable
import json
import re
import unicodedata
from pathlib import Path
import subprocess

SCRIPTS = skills_dir()/'analyse-semantique-seo-geo/scripts'
PYTHON = os.environ.get('SEOKB_SEMANTIC_PYTHON') or python_executable()
ROLE = 'analyse-semantique'
SCHEMA = dict(model='modèle exact', dimension=0, count=0, pairs=0, anchor='code',
              files=[{'source_file':'chemin absolu de chaque XLSX vérifié dans l’ordre similarités, proximité, puis clusters si fourni'}],
              synonyms='exemples relus et interprétation', misleading='voisin trompeur examiné',
              limits='sources, doublons, couverture et limites', decisions='arbitrages à transmettre')
MISSION = """Interpréter tous les classeurs locaux fournis par le pilote dans semantic_analysis.
Contrôler le corpus, les synonymes et les voisins trompeurs. Ne déduire aucune fusion ou
priorité du seul score. Citer exploration et GTM avec leur version. Reprendre les statistiques
et les fichiers exacts, dont clusters.xlsx pour le nouveau parcours. Citer la sélection approuvée. Ne pas valider une partition brute sans arbitrage métier. Le pilote conserve le snapshot, examine les aperçus et gère
la remise au format autorisé. Aucun envoi, partage, appel externe ou modification de site."""

def corpus(task):
    from contracts import get_stage
    rows=[]
    selected=set(get_stage(task,'priorisation')['keywords']) if task['project']['brief'].get('semantic_after')=='priorisation' else None
    for c in get_stage(task,'exploration')['candidates']:
        if selected is not None and c['keyword'] not in selected:
            continue
        rows.append(dict(text=c['keyword'],intent=c['intent'],source='Requête observée' if c['demand_status']=='observed' else 'Candidat SEO',proof=c.get('source_file')))
        for q in c['questions']:
            rows.append(dict(text=q['question'],source={'observed':'Question observée','expertise':'Expertise','hypothesis':'Hypothèse GEO'}[q['status']],proof=q.get('source_file'),original_id=q['id']))
    for m in task['upstream']:
        if m['phase']=='questions' and m['role']=='strategie-mot-cle':
            for q in m['result']['keyword_payload']['questions']:
                rows.append(dict(text=q['question'],source='Hypothèse GEO' if q['status']=='hypothesis' else 'Question '+q['origin'],
                                 original_id=q['id'],keyword=m['subject']['keyword'],proof=q.get('source')))
    return rows

def insufficient_corpus(task):
    brief = task['project']['brief']
    options = brief.get('semantic_options', {})
    if brief.get('workflow_version') != 5 or any(options.get(k) for k in ('source', 'context')):
        return False
    unique = {' '.join(re.findall(r'[^\W_]+', unicodedata.normalize('NFKC', row['text']).casefold()))
              for row in corpus(task)}
    return len(unique) < 4


def run_local(script,*args):
    proc=subprocess.run([PYTHON,'-X','utf8','-B',SCRIPTS/script,*args],text=True,capture_output=True,encoding="utf-8",timeout=1200)
    if proc.returncode:
        raise ValueError('Analyse sémantique à reprendre. '+proc.stderr[-1200:])
    return proc.stdout

def prepare(task,workspace):
    run_local('environnement.py')
    brief=task['project']['brief']
    options=brief.get('semantic_options',{})
    vault=Path(brief['vault']).resolve()
    def local(name):
        p=(vault/options[name]).resolve()
        if not p.is_relative_to(vault) or not p.is_file():
            raise ValueError('Source sémantique absente ou hors coffre')
        return p
    if brief.get('semantic_after')=='priorisation':
        run_local('inventaire.py',vault,brief['site'],workspace/'inventaire.json')
    if 'source' in options:
        source=local('source')
    else:
        source=workspace/'corpus.json'
        source.write_text(json.dumps(corpus(task),ensure_ascii=False))
    args=['--title',brief['name'],'--snapshot','--preview']
    for name in ('anchor','sheet','dim'):
        if name in options: args.extend(['--'+name,str(options[name])])
    if 'context' in options: args.extend(['--context',local('context')])
    if options.get('large') is True: args.append('--large')
    if options.get('refit') is True: args.append('--refit')
    for note in options.get('notes',[]): args.extend(['--note',note])
    out=workspace/'analyse'
    trio=brief.get('semantic_after')=='priorisation'
    files=['similarites.xlsx','proximite.xlsx']
    if trio:
        args.append('--architecture')
        if 'review' in options: args.extend(['--review',local('review')])
        files.append('clusters.xlsx')
    cache_key = None
    if brief.get('workflow_version') == 5:
        from semantic_cache import calculation_key, restore
        cache_key = calculation_key(PYTHON, SCRIPTS, source, args)
        reused = restore(workspace, cache_key, out)
    else:
        reused = False
    if not reused:
        run_local('deux_analyses.py', source, out, *args)
    if cache_key:
        from semantic_cache import record
        record(workspace, cache_key, out)
    snap=json.loads((out/'snapshot.json').read_text())
    n=len(snap['rows'])
    return dict(model=snap['model'],dimension=len(snap['vectors'][0]),count=n,pairs=n*(n-1)//2,
                anchor=snap['anchor'],files=[dict(source_file=str(out/f)) for f in files],
                duplicates=snap['duplicates'],rows=snap['rows'],snapshot=str(out/'snapshot.json'),
                previews=[str(out/(v+'.png')) for v in ('similarites','proximite')])

def validate(task,p):
    from contracts import require,text
    if p.get('status') == 'unmeasured':
        require(insufficient_corpus(task) and not any(k in p for k in ('files', 'count', 'pairs', 'model', 'dimension')),
                'Un calcul sémantique non mesuré doit correspondre à un corpus insuffisant.')
        text(p.get('limits'), 'Limite du corpus')
        return
    for key in ('model','anchor','synonyms','misleading','limits','decisions'):
        text(p.get(key),key)
    for key in ('count','pairs','dimension'):
        require(type(p.get(key)) is int and p[key]>0,key)
    require(p['count']>=2 and p['pairs']==p['count']*(p['count']-1)//2,'Paires manquantes')
    ids={r['mission_id'] for r in p['source_refs']}
    require(any(m['id'] in ids and m['phase']=='exploration' for m in task['upstream']),'Exploration absente')
    roots=[Path(task['project']['brief']['vault']).resolve()]
    if task.get('workspace'): roots.append(Path(task['workspace']).resolve())
    trio=task['project']['brief'].get('semantic_after')=='priorisation'
    if trio:
        require(any(m['id'] in ids and m['phase']=='priorisation' for m in task['upstream']),'Sélection absente')
    require(isinstance(p.get('files'),list) and len(p['files'])==(3 if trio else 2),'Nombre de classeurs incorrect')
    paths=[]
    for entry in p['files']:
        require(isinstance(entry,dict) and isinstance(entry.get('source_file'),str),'Chemin manquant')
        path=Path(entry['source_file']).resolve()
        require(path.suffix=='.xlsx' and path.is_file() and any(path.is_relative_to(r) for r in roots),'Classeur absent ou hors périmètre')
        paths.append(path)
    require(len(set(paths))==len(paths),'Fichiers distincts requis')
    actual=json.loads(run_local('verifier.py',*paths))
    require(all(p.get(k)==v for k,v in actual.items()),'Calcul différent de la remise')
