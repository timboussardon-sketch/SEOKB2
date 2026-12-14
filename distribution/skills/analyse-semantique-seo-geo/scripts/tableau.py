import json, argparse, html
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('source'); p.add_argument('output'); p.add_argument('--title',default='Similarités'); p.add_argument('--notes')
a=p.parse_args(); d=json.loads(Path(a.source).read_text())
e=html.escape
with open(a.output,'x') as f:
    f.write('<!doctype html><meta charset=utf-8><style>body{font:15px system-ui}td,th{padding:6px;border-bottom:1px solid #ccc}th{background:#e7efff;text-align:left}</style><h1>'+e(a.title)+'</h1><p>'+e(Path(a.notes).read_text() if a.notes else d['model'])+'</p><table><tr><th>Formulation</th>'+''.join('<th>'+e(r['id'])+'</th>' for r in d['rows'])+'</tr>')
    for i,(r,row) in enumerate(zip(d['rows'],d['matrix'])):
        f.write('<tr><th>'+e(r['id']+' · '+r['text'])+'</th>'+''.join('<td>'+('' if i==j else f'{v:.4f}')+'</td>' for j,v in enumerate(row))+'</tr>')
    f.write('</table>')
