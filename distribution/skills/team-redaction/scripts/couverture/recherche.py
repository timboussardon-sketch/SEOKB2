"""Comparer des recherches SQLite FTS5, en lecture seule, sur des notes choisies.
Cet outil analyse les candidats. Il ne décide jamais de la justesse d'un fait.
"""
from pathlib import Path
import argparse
import sqlite3
import json
import hashlib
import re
import sys

def collect(root, paths):
    root = Path(root).resolve(strict=True)
    docs = {}
    for name in paths:
        rel=Path(name)
        if rel.is_absolute() or '..' in rel.parts or rel.as_posix()!=name or '.git' in rel.parts:
            raise ValueError(f"Chemin refusé : {name}")
        path = root / rel
        if (not path.is_relative_to(root) or path.resolve()!=path
                or path.suffix.lower() not in {'.md','.txt'} or not path.is_file()):
            raise ValueError(f"Document refusé : {name}")
        if name in docs:
            raise ValueError(f"Document en double : {name}")
        docs[name] = path.read_text(encoding='utf-8-sig').rstrip() + '\n'
    if not docs:
        raise ValueError("Plan vide")
    return docs

def split(doc, mode):
    if mode == "texte":
        yield 0, doc
        return
    title = re.search(r'(?m)^title:\s*(.*)|^# (.*)', doc)
    prefix = title.group(0) if title else ''
    for j, sec in enumerate(re.split(r'(?m)(?=^#{1,3} )', doc)):
        if sec.strip():
            yield j, (prefix + '\n' + sec if mode == 'section+titre' else sec)

def search(docs, queries, k):
    if not queries or not 1 <= k <= 100:
        raise ValueError("Plan de recherche ou limite non valide")
    for mode in ('texte','section','section+titre'):
        db = sqlite3.connect(':memory:')
        try:
            db.execute('CREATE VIRTUAL TABLE rec USING fts5(id UNINDEXED, section UNINDEXED, body)')
            db.executemany('INSERT INTO rec VALUES(?,?,?)',
               ((name, j, text) for name,doc in docs.items() for j,text in split(doc,mode)))
            count = db.execute('SELECT count(*) FROM rec').fetchone()[0]
            for key, query in queries.items():
                if not query.strip():
                    raise ValueError("Requête vide")
                hits = db.execute('SELECT id,section FROM rec WHERE rec MATCH ? ORDER BY rank,id,section LIMIT ?', (query,k))
                yield dict(mode=mode, units=count, question=key,
                           results=[{'doc':d,'bloc':b} for d,b in hits])
        finally:
            db.close()

def run(planfile, root, oracle=None):
    plan = json.loads(Path(planfile).read_text(encoding='utf-8'))
    docs = collect(root, plan['docs'])
    digests = {p: hashlib.sha256(s.encode('utf-8')).hexdigest() for p,s in docs.items()}
    if 'sha256' in plan and digests != plan['sha256']:
        raise ValueError("L'échantillon ne correspond pas aux empreintes du plan")
    rows = list(search(docs,plan['queries'],plan['k']))
    # L'évaluation intervient une fois tous les classements terminés.
    if oracle:
        expected = json.loads(Path(oracle).read_text(encoding='utf-8'))
        for r in rows:
            ref = expected.get(r['mode'])
            if ref is None:
                continue
            targets = {(d,b) for d,b in ref}
            possible = {(d,b) for d,doc in docs.items() for b,_ in split(doc,r['mode'])}
            if not targets <= possible:
                raise ValueError("Corrigé incompatible avec les blocs")
            r['rangs_de_reference'] = [i for i,x in enumerate(r['results'],1)
                                        if (x['doc'],x['bloc']) in targets]
    return dict(sqlite=sqlite3.sqlite_version, k=plan['k'], sha256=digests, essais=rows)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('plan')
    p.add_argument('dossier')
    p.add_argument('--corrige', help='Identifiants vérifiés des passages attendus, hors recherche')
    a = p.parse_args()
    try:
        out=run(a.plan,a.dossier,a.corrige)
    except (sqlite3.Error, OSError, ValueError, TypeError, KeyError) as e:
        sys.exit(f"Test impossible (vérifier FTS5, fichiers et plan) : {e}")
    print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__ == '__main__':
    main()
