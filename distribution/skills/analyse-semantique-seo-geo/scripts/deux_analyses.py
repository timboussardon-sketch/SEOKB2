import os,subprocess,sys,tempfile,json
from pathlib import Path
from cosinus import options,compute
a=options(); a.full=True
d=compute(a)
out=a.output.resolve()
out.mkdir(parents=True,exist_ok=False)
here=Path(__file__).resolve().parent
from environnement import launch
with tempfile.TemporaryDirectory() as folder:
    tmp=Path(folder)
    (tmp/'input.json').write_text(json.dumps(dict(d,title=a.title,preview=a.preview),ensure_ascii=False),encoding='utf-8')
    launch('build.mjs',tmp,out)
subprocess.run([sys.executable,'-X','utf8','-B',here/'verifier.py',out/'similarites.xlsx',out/'proximite.xlsx'],check=True)
if a.architecture or a.review:
    from architecture import export
    export(d,json.loads(a.review.read_text()) if a.review else {},out,a.title,a.preview)
if a.snapshot or a.architecture or a.review:
    d.pop('matrix')
    (out/'snapshot.json').write_text(json.dumps(d,ensure_ascii=False))
