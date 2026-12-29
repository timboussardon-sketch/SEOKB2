import importlib.util,json,os,shutil,subprocess,sys,tempfile,unittest
from unittest import mock
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('installer',ROOT/'scripts/install.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Migration(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.target=Path(self.tmp.name)/'coffre avec espaces';self.target.mkdir()
 def tearDown(self):self.tmp.cleanup()
 def install(self,**kw):return m.install(ROOT,self.target,**kw)
 def test_juge_profiles_in_manifest_and_rollback(self):
  personal=self.target/'.codex/config.toml'
  personal.parent.mkdir()
  personal.write_text('# personnel')
  agent=self.target/'.codex/agents/autre.toml'
  agent.parent.mkdir()
  agent.write_text('# autre agent')
  receipt=self.install(editorial_profile='standard')
  files=json.loads((self.target/'.seokb/manifest.json').read_text())['files']
  claude='.claude/agents/juge-contenu.md'
  codex='.codex/agents/juge-contenu.toml'
  skill='.claude/skills/juge-contenu/SKILL.md'
  for path in (claude,codex,skill):
   self.assertEqual(files[path],m.digest((self.target/path).read_bytes()))
  self.assertEqual([p for p in files if p.startswith('.codex/')],[codex])
  front=(self.target/claude).read_text(encoding='utf8').split('---',2)[1].splitlines()
  self.assertIn('name: juge-contenu',front)
  self.assertIn('model: sonnet',front)
  config=(self.target/codex).read_text(encoding='utf8')
  self.assertIn('model = "gpt-6.1-sol"',config.splitlines())
  self.assertIn('model_reasoning_effort = "low"',config.splitlines())
  for path in (claude,codex):
   instructions=(self.target/path).read_text(encoding='utf8')
   self.assertIn(skill,instructions)
   self.assertNotIn('~/',instructions)
  self.assertEqual(self.install()['changes'],0)
  (self.target/codex).unlink()
  check=subprocess.run([sys.executable,str(self.target/'.seokb/runtime/doctor.py')],capture_output=True,text=True)
  self.assertEqual(check.returncode,1)
  self.assertEqual(json.loads(check.stdout)['modified_or_missing'],[codex])
  self.assertEqual(self.install()['changes'],1)
  m.restore(self.target,Path(receipt['backup']))
  self.assertFalse((self.target/claude).exists())
  self.assertFalse((self.target/codex).exists())
  self.assertEqual(personal.read_text(),'# personnel')
  self.assertEqual(agent.read_text(),'# autre agent')
 def test_personal_juge_never_overwritten(self):
  for name in ('.claude/agents/juge-contenu.md','.codex/agents/juge-contenu.toml'):
   with self.subTest(path=name):
    path=self.target/name
    path.parent.mkdir(parents=True)
    path.write_text('PERSONNEL')
    with self.assertRaisesRegex(ValueError,'Conflits locaux'):self.install()
    self.assertEqual(path.read_text(),'PERSONNEL')
    self.assertFalse((self.target/'.seokb').exists())
    path.unlink()
 def test_fresh_idempotent_personal_preserved_rollback(self):
  for rel in ['raw/client.md','wiki/client.md','.claude/settings.local.json','.claude/skills/personnel/SKILL.md']:
   p=self.target/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('PERSONNEL')
  first=self.install();self.assertEqual(self.install()['changes'],0)
  self.assertEqual((self.target/'raw/client.md').read_text(),'PERSONNEL')
  m.restore(self.target,Path(first['backup']));self.assertFalse((self.target/'.seokb/manifest.json').exists());self.assertEqual((self.target/'wiki/client.md').read_text(),'PERSONNEL')
 def test_modified_skill_aborts_before_any_write(self):
  self.install();skill=self.target/'.claude/skills/mise-a-jour/SKILL.md';skill.write_text('CUSTOM');before=(self.target/'.seokb/manifest.json').read_bytes()
  with self.assertRaises(ValueError):self.install()
  self.assertEqual(skill.read_text(),'CUSTOM');self.assertEqual((self.target/'.seokb/manifest.json').read_bytes(),before)
 def test_symlink_refused(self):
  outside=Path(self.tmp.name)/'outside';outside.mkdir();(self.target/'.seokb').symlink_to(outside)
  with self.assertRaises(ValueError):self.install()
  self.assertEqual(list(outside.iterdir()),[])
 def test_legacy_migration(self):
  legacy=self.target/'organikk-seo-system/skills/mise-a-jour/SKILL.md';legacy.parent.mkdir(parents=True);legacy.write_text('ancien')
  installed=self.target/'.claude/skills/mise-a-jour/SKILL.md';installed.parent.mkdir(parents=True);installed.write_text('ancien')
  self.install();self.assertIn('SEOKB2',installed.read_text());self.assertEqual(legacy.read_text(),'ancien')
 def test_custom_skill_collision(self):
  f=self.target/'.claude/skills/mise-a-jour/SKILL.md';f.parent.mkdir(parents=True);f.write_text('personnel')
  with self.assertRaises(ValueError):self.install()
  self.assertFalse((self.target/'.seokb').exists())
 def test_dry_run_does_not_create_target(self):
  target=self.target/'absent';m.install(ROOT,target,dry=True);self.assertFalse(target.exists())
 def test_failed_write_rolls_back(self):
  from unittest.mock import patch
  real=m.os.replace;count=0
  def fail(src,dst):
   nonlocal count
   count+=1
   if count==3:raise OSError('simulated failure')
   return real(src,dst)
  with patch.object(m.os,'replace',side_effect=fail):
   with self.assertRaises(OSError):self.install()
  self.assertFalse((self.target/'.seokb/manifest.json').exists())
  self.assertFalse((self.target/'.claude/skills/mise-a-jour/SKILL.md').exists())
 def test_generated_hooks_execute_with_python_fallback(self):
  payload=m.plan(ROOT,self.target)
  runtime=self.target/'.seokb/runtime';runtime.mkdir(parents=True)
  for script in ['update.py','doctor.py']:
   (runtime/script).write_text('import json,sys\nprint(json.dumps([sys.argv,sys.flags.utf8_mode]))\n')
  bindir=self.target/'bin';bindir.mkdir()
  bash=shutil.which('bash')
  for fallback in [False,True]:
   for name in ['python3','python']:
    p=bindir/name
    if p.exists() or p.is_symlink():p.unlink()
   if fallback:
    (bindir/'python3').write_text('#!/bin/sh\nexit 1\n');(bindir/'python3').chmod(0o755)
   (bindir/('python' if fallback else 'python3')).symlink_to(sys.executable)
   env={**os.environ,'PATH':str(bindir),'CLAUDE_PROJECT_DIR':str(self.target)}
   for name,script,args in [('mettre-a-jour','update.py',[]),('verifier-maj','update.py',['--check']),('installer-skills','doctor.py',[])]:
    hook=self.target/(name+'.sh');hook.write_bytes(payload['.claude/hooks/'+name+'.sh'])
    subprocess.run([bash,'-n',str(hook)],check=True,capture_output=True)
    result=subprocess.run([bash,str(hook)],env=env,check=True,capture_output=True,text=True)
    argv,utf8=json.loads(result.stdout)
    self.assertEqual(argv,[str(runtime/script),*args]);self.assertEqual(utf8,1)
  (bindir/'python').unlink()
  result=subprocess.run([bash,str(hook)],env=env,capture_output=True,text=True)
  self.assertEqual(result.returncode,127);self.assertIn('Python 3.10+ introuvable',result.stderr)
 def test_accents_preserves_avec_defaut_windows(self):
  lire,ecrire=Path.read_text,Path.write_text
  sources={'CLAUDE.md':'# Méthode\nIl a dit “oui”.\n','AGENTS.md':'# Équipe\n','.claude/settings.json':'{"env":{"NOTE":"élève"}}'}
  for rel,texte in sources.items():
   p=self.target/rel;p.parent.mkdir(exist_ok=True);p.write_bytes(texte.encode('utf-8'))
  with mock.patch.object(Path,'read_text',lambda s,encoding=None,errors=None:lire(s,encoding or 'cp1252',errors)),mock.patch.object(Path,'write_text',lambda s,d,encoding=None,errors=None:ecrire(s,d,encoding or 'cp1252',errors)):
   self.install();self.install()
  for rel,attendu in (('CLAUDE.md','Méthode'),('CLAUDE.md','“oui”'),('AGENTS.md','Équipe'),('.claude/settings.json','élève')):
   self.assertIn(attendu,(self.target/rel).read_bytes().decode('utf-8'))
 def test_fichier_non_utf8_refuse_sans_rien_modifier(self):
  p=self.target/'CLAUDE.md';p.write_bytes('Méthode'.encode('cp1252'))
  with self.assertRaisesRegex(ValueError,'Enregistrer ce fichier en UTF-8'):self.install()
  self.assertEqual(p.read_bytes(),'Méthode'.encode('cp1252'));self.assertFalse((self.target/'.seokb').exists())
if __name__=='__main__':unittest.main(verbosity=2)
