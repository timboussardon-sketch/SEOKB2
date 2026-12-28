import hashlib,importlib.util,json,os,re,shlex,sqlite3,stat,subprocess,sys,tempfile,threading,time,unittest,zipfile
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('sauvegarde',ROOT/'scripts/sauvegarde.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Sauvegarde(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();t=Path(self.tmp.name);self.coffre=t/'coffre';self.dest=t/'dest'
  for rel,txt in [('wiki/a.md','A'),('raw/b.md','B'),('.claude/skills/x/SKILL.md','X'),('.env.local','SECRET'),('wiki/.env','S2'),('_backups/old.md','O'),('.seokb/base/wiki/c.md','C'),('CLAUDE.md','CL')]:
   p=self.coffre/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(txt)
 def tearDown(self):self.tmp.cleanup()
 def test_aller_retour(self):
  r=m.sauvegarder(self.coffre,self.dest);out=Path(self.tmp.name)/'restore'
  m.restaurer(Path(r['archive']),out)
  self.assertEqual((out/'wiki/a.md').read_text(),'A');self.assertEqual((out/'.claude/skills/x/SKILL.md').read_text(),'X')
  for absent in ['.env.local','wiki/.env','_backups/old.md','.seokb/base/wiki/c.md']:self.assertFalse((out/absent).exists(),absent)
 def test_destination_dans_le_coffre_refusee(self):
  with self.assertRaises(ValueError):m.sauvegarder(self.coffre,self.coffre/'wiki')
 def test_rotation(self):
  import time
  for _ in range(3):m.sauvegarder(self.coffre,self.dest,garder=2);time.sleep(1.1)
  self.assertEqual(len(list(self.dest.glob('coffre-*.zip'))),2)
 def test_restauration_dossier_non_vide_refusee(self):
  r=m.sauvegarder(self.coffre,self.dest)
  with self.assertRaises(ValueError):m.restaurer(Path(r['archive']),self.coffre)

SUIVI='.seokb/suivi/projets/site-a/suivi.json'
PRIVES={SUIVI:'{"contenus":[1,2]}','.seokb/suivi/icones/a.svg':'<svg/>','.seokb/teams/registre.json':'[{"nom":"Exemple"}]','.seokb/teams/suivi/mission.md':'mission'}

@unittest.skipIf(os.name=='nt','Droits de fichiers propres à macOS et Linux')
class Droits(unittest.TestCase):
 def test_donnees_privees_refermees(self):
  with tempfile.TemporaryDirectory() as t:
   t=Path(t);coffre=t/'coffre'
   ecrire(coffre,{**PRIVES,'wiki/a.md':'A'})
   archive=Path(m.sauvegarder(coffre,t/'dest')['archive'])
   self.assertEqual(stat.S_IMODE(archive.stat().st_mode),0o600)
   m.restaurer(archive,t/'out')
   for nom in ('.seokb/suivi','.seokb/teams'):
    for p in [t/'out'/nom,*(t/'out'/nom).rglob('*')]:
     self.assertEqual(stat.S_IMODE(p.stat().st_mode),0o700 if p.is_dir() else 0o600,str(p))
   self.assertNotEqual(stat.S_IMODE((t/'out/wiki/a.md').stat().st_mode),0o600)

def ecrire(coffre,textes):
 for rel,txt in textes.items():
  p=coffre/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(txt,encoding='utf8')

class Suivi(unittest.TestCase):
 def setUp(self):
  tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
  self.t=Path(tmp.name).resolve();self.coffre=self.t/'coffre';self.out=self.t/'out'
  ecrire(self.coffre,{**PRIVES,'config/editorial.yaml':'version: 1\nprofile: standard\n','.seokb/manifest.json':'{}','.seokb/base/wiki/c.md':'C'})
  self.base=self.coffre/'.seokb/suivi/reponses.sqlite'
 def cycle(self):
  bilan=m.sauvegarder(self.coffre,self.t/'dest');m.restaurer(Path(bilan['archive']),self.out);return bilan
 def test_suivi_equipes_et_choix_editorial_restaures(self):
  self.cycle()
  for rel in [*PRIVES,'config/editorial.yaml','.seokb/manifest.json']:
   self.assertEqual((self.out/rel).read_bytes(),(self.coffre/rel).read_bytes(),rel)
  self.assertFalse((self.out/'.seokb/base').exists())
 def test_base_ouverte(self):
  """Une ligne validée est encore dans le fichier -wal, une autre n'est pas validée."""
  with closing(sqlite3.connect(self.base)) as db:
   db.execute('PRAGMA journal_mode=WAL');db.execute('PRAGMA wal_autocheckpoint=0')
   db.execute('CREATE TABLE r(v)');db.execute("INSERT INTO r VALUES('validée')");db.commit()
   db.execute("INSERT INTO r VALUES('en cours')")
   avant=self.base.read_bytes();bilan=self.cycle()
   self.assertEqual(self.base.read_bytes(),avant)
  self.assertNotIn('bases_illisibles_copiees_telles_quelles',bilan)
  self.assertEqual([p.name for p in self.out.glob('.seokb/suivi/reponses*')],['reponses.sqlite'])
  with closing(sqlite3.connect(self.out/'.seokb/suivi/reponses.sqlite')) as db:
   self.assertEqual(db.execute('SELECT v FROM r').fetchall(),[('validée',)])
   self.assertEqual(db.execute('PRAGMA integrity_check').fetchone(),('ok',))
 def test_base_laissee_par_un_arret_brutal(self):
  """La copie reprend les lignes du fichier -wal ; la base et ce fichier restent tels quels."""
  with closing(sqlite3.connect(self.t/'vive.sqlite')) as db:
   db.execute('PRAGMA journal_mode=WAL');db.execute('CREATE TABLE r(v)');db.execute("INSERT INTO r VALUES('validée')");db.commit()
   for fin in ('','-wal'):self.base.with_name(self.base.name+fin).write_bytes((self.t/('vive.sqlite'+fin)).read_bytes())
  avant={fin:self.base.with_name(self.base.name+fin).read_bytes() for fin in ('','-wal')}
  self.cycle()
  self.assertEqual({fin:self.base.with_name(self.base.name+fin).read_bytes() for fin in avant},avant)
  with closing(sqlite3.connect(self.out/'.seokb/suivi/reponses.sqlite')) as db:
   self.assertEqual(db.execute('SELECT v FROM r').fetchall(),[('validée',)])
 def test_ecritures_pendant_la_sauvegarde(self):
  """Deux lignes par transaction : la copie n'en contient jamais une seule."""
  with closing(sqlite3.connect(self.base)) as db:
   db.execute('CREATE TABLE r(n,t)');db.executemany('INSERT INTO r VALUES(?,?)',[(-1-i//2,'x'*4000) for i in range(600)]);db.commit()
  fin=threading.Event();ecrits=[]
  def ecrivain():
   with closing(sqlite3.connect(self.base,timeout=20)) as db:
    while not fin.is_set():
     n=len(ecrits)
     with db:
      db.execute('INSERT INTO r VALUES(?,?)',(n,'y'*4000));db.execute('INSERT INTO r VALUES(?,?)',(n,'y'*4000))
     ecrits.append(n)
  f=threading.Thread(target=ecrivain);f.start()
  try:
   while not ecrits:time.sleep(.01)
   bilan=self.cycle()
  finally:fin.set();f.join()
  self.assertNotIn('bases_illisibles_copiees_telles_quelles',bilan)
  with closing(sqlite3.connect(self.out/'.seokb/suivi/reponses.sqlite')) as db:
   self.assertEqual(db.execute('PRAGMA integrity_check').fetchone(),('ok',))
   self.assertEqual(db.execute('SELECT n FROM r GROUP BY n HAVING count(*)<>2').fetchall(),[])
 def test_base_occupee(self):
  with closing(sqlite3.connect(self.base)) as db:
   db.execute('CREATE TABLE r(v)');db.commit();db.execute('BEGIN EXCLUSIVE')
   with self.assertRaisesRegex(ValueError,'Base occupée'):m.copier_base(self.base,self.t/'copie',attente=0)
 def test_echec_sans_archive_partielle(self):
  with patch.object(m,'copier_base',side_effect=ValueError('Base occupée')):
   with closing(sqlite3.connect(self.base)) as db:db.execute('CREATE TABLE r(v)');db.commit()
   with self.assertRaises(ValueError):self.cycle()
  self.assertEqual(list((self.t/'dest').iterdir()),[])
 def test_base_illisible_gardee_et_signalee(self):
  self.base.write_bytes(b'SQLite format 3\0'+b'abime'*300)
  bilan=self.cycle()
  self.assertEqual(bilan['bases_illisibles_copiees_telles_quelles'],['.seokb/suivi/reponses.sqlite'])
  self.assertEqual((self.out/'.seokb/suivi/reponses.sqlite').read_bytes(),self.base.read_bytes())
 def test_fichier_temporaire_disparu(self):
  vrai=m.fichiers
  with patch.object(m,'fichiers',lambda root:[*vrai(root),self.coffre/'.seokb/suivi/tmpdisparu']):bilan=self.cycle()
  self.assertEqual(bilan['fichiers'],len(PRIVES)+2)
  self.assertTrue((self.out/SUIVI).is_file())

class Restauration(unittest.TestCase):
 """Commandes données dans le skill, exécutées sur un coffre installé puis perdu."""
 def setUp(self):
  tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
  self.t=Path(tmp.name).resolve();self.coffre=self.t/'mon coffre';self.out=self.t/'coffre restauré'
  self.lancer(ROOT/'scripts/install.py','--target',self.coffre,'--editorial-profile','standard')
  ecrire(self.coffre,{**PRIVES,'wiki/note.md':'NOTE'})
 def lancer(self,*args,code=0):
  r=subprocess.run([sys.executable,'-X','utf8',*map(str,args)],capture_output=True,encoding='utf8',cwd=self.t)
  self.assertEqual(r.returncode,code,r.stdout+r.stderr);return r.stdout+r.stderr
 def commandes(self,archive):
  texte=(ROOT/'distribution/skills/sauvegarde-coffre/SKILL.md').read_text(encoding='utf8').split('## Restaurer')[1]
  lignes=re.search(r'```\n(.*?)```',texte,re.S)[1].strip().splitlines()
  self.assertEqual(lignes.pop(0),'git clone https://github.com/timboussardon-sketch/SEOKB2.git seokb2-distribution')
  for ligne in lignes:
   ligne=ligne.replace('<archive.zip>',str(archive)).replace('<dossier vide>',str(self.out)).replace('<dossier>',str(self.out))
   self.assertTrue(ligne.startswith('python -X utf8 '),ligne)
   yield [a.replace('seokb2-distribution',str(ROOT)) for a in shlex.split(ligne)[3:]]
 def test_commandes_du_skill(self):
  archive=Path(m.sauvegarder(self.coffre,self.t/'dest')['archive']);self.coffre.rename(self.t/'perdu')
  for args in self.commandes(archive):sortie=self.lancer(*args)
  diagnostic=json.loads(sortie)
  self.assertEqual(diagnostic['modified_or_missing'],[]);self.assertEqual(diagnostic['editorial']['profile'],'standard')
  for rel in [*PRIVES,'wiki/note.md','config/editorial.yaml']:self.assertEqual((self.out/rel).read_bytes(),(self.t/'perdu'/rel).read_bytes(),rel)
 def vieillir(self):
  """Le coffre porte un skill d'une version antérieure, avec l'empreinte correspondante."""
  skill=self.coffre/'.claude/skills/mise-a-jour/SKILL.md';skill.write_text('ANCIEN');mf=self.coffre/'.seokb/manifest.json'
  etat=json.loads(mf.read_text());etat['files']['.claude/skills/mise-a-jour/SKILL.md']=hashlib.sha256(b'ANCIEN').hexdigest();mf.write_text(json.dumps(etat))
 def test_archive_d_une_version_anterieure(self):
  """Le manifeste restauré évite un conflit sur chaque skill qui a changé depuis."""
  self.vieillir();archive=Path(m.sauvegarder(self.coffre,self.t/'dest')['archive'])
  for args in self.commandes(archive):sortie=self.lancer(*args)
  self.assertEqual(json.loads(sortie)['modified_or_missing'],[])
 def test_archive_d_avant_2_17(self):
  self.vieillir();archive=self.t/'ancienne.zip'
  with zipfile.ZipFile(archive,'w') as z:
   for p in sorted(self.coffre.rglob('*')):
    rel=p.relative_to(self.coffre)
    if p.is_file() and rel.parts[0] in ('raw','wiki','.claude','CLAUDE.md','AGENTS.md'):z.write(p,rel.as_posix())
  restaurer,installer,diagnostic=self.commandes(archive)
  self.lancer(*restaurer);self.assertIn('mise-a-jour/SKILL.md',self.lancer(*installer,code=1))
  self.lancer(*installer,'--replace-modified')
  self.assertEqual(json.loads(self.lancer(*diagnostic))['modified_or_missing'],[])
  self.assertEqual((self.out/'wiki/note.md').read_text(),'NOTE')
  gardes=list(self.out.glob('_backups/seokb2/*/.claude/skills/mise-a-jour/SKILL.md'))
  self.assertEqual([p.read_text() for p in gardes],['ANCIEN'])
if __name__=='__main__':unittest.main()
