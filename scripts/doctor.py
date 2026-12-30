#!/usr/bin/env python3
import argparse,hashlib,json,sys,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--target',type=Path,default=Path(__file__).resolve().parents[2]);a=p.parse_args();root=a.target
try:
 state=json.loads((root/'.seokb/manifest.json').read_text(encoding='utf-8'));bad=[]
 for rel,sha in state['files'].items():
  f=root/rel
  if not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest()!=sha:bad.append(rel)
 pilot='.claude/skills/team-redaction/scripts/editorial.py'
 editorial={'validation':'BLOQUÉE','motif':'Pilote absent ou modifié'}
 if pilot in state['files'] and pilot not in bad:
  result=subprocess.run([sys.executable,'-B','-X','utf8',str(root/pilot),'check','--project',str(root)],capture_output=True,encoding='utf8')
  if result.returncode: editorial['motif']=result.stderr.strip()
  else: editorial=json.loads(result.stdout)
 suivi=['dashboard.py','suivi/journal_actions.py','suivi/apercu.py','suivi/portail.html','suivi/app.js','suivi/icones.py','suivi/ensemble.js','suivi/ensemble.css','suivi/etats.js','suivi/reponses.py','suivi/commerce_ia.py','suivi/commerce.js']
 for name in suivi:
  rel='.seokb/runtime/'+name
  if rel not in state['files']:bad.append(rel)
 print(json.dumps({'dashboard':{'disponible':not any(x.startswith('.seokb/runtime/suivi/') or x=='.seokb/runtime/dashboard.py' for x in bad)},'editorial':editorial,'version':state['version'],'repository':state['repository'],'files_checked':len(state['files']),'modified_or_missing':bad,'external_tools':'À connecter séparément ; aucun cron installé.'},ensure_ascii=False,indent=2));sys.exit(bool(bad))
except (OSError,ValueError) as e:print('SEOKB2 non installé ou manifeste illisible : '+str(e));sys.exit(1)
