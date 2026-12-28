import importlib.util,json,re,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SKILL=ROOT/'distribution/skills/temps-web';APP=SKILL/'app'
spec=importlib.util.spec_from_file_location('temps_web',SKILL/'scripts/installer.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class TempsWeb(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.dossier=Path(self.tmp.name)/'dossier avec espaces'/'temps-web'
 def tearDown(self):self.tmp.cleanup()
 def test_app_complete_et_sans_appel_exterieur(self):
  manifeste=json.loads((APP/'manifest.json').read_text(encoding='utf8'))
  for f in [manifeste['background']['service_worker'],manifeste['action']['default_popup'],*manifeste['icons'].values(),
            'son.html','taches.json','sons/depart.wav','sons/rappel.wav','sons/fin.wav']:self.assertTrue((APP/f).is_file(),f)
  self.assertNotIn('host_permissions',manifeste)
  for f in [*APP.glob('*.js'),*APP.glob('*.html'),*APP.glob('*.css')]:
   urls=set(re.findall(r'https?://[^\s"\'`)]+',f.read_text(encoding='utf8')))-{'http://www.w3.org/2000/svg'}
   self.assertEqual(urls,set(),f.name)
 def test_installation_puis_mise_a_jour_garde_le_programme(self):
  self.assertEqual(m.installer(self.dossier)[0],None)
  copies={p.relative_to(self.dossier) for p in self.dossier.rglob('*') if p.is_file()}
  self.assertEqual(copies,{p.relative_to(APP) for p in APP.rglob('*') if p.is_file()})
  (self.dossier/'taches.json').write_text('MON PROGRAMME');(self.dossier/'journee.js').write_text('ancien')
  self.assertIsNotNone(m.installer(self.dossier)[0])
  self.assertEqual((self.dossier/'taches.json').read_text(),'MON PROGRAMME')
  self.assertEqual((self.dossier/'journee.js').read_bytes(),(APP/'journee.js').read_bytes())
 def test_une_installation_temps_web_devient_chrono_dans_le_meme_dossier(self):
  self.dossier.mkdir(parents=True);(self.dossier/'taches.json').write_text('MON PROGRAMME')
  (self.dossier/'manifest.json').write_text(json.dumps({'name':'Temps Web','version':'2.4.1'}),encoding='utf8')
  ancienne,nouvelle=m.installer(self.dossier)
  manifeste=json.loads((self.dossier/'manifest.json').read_text(encoding='utf8'))
  self.assertEqual((ancienne,manifeste['name'],manifeste['version']),('2.4.1','Chrono',nouvelle));self.assertNotEqual(ancienne,nouvelle)
  self.assertEqual((self.dossier/'taches.json').read_text(),'MON PROGRAMME')
 def test_autre_dossier_refuse_sans_rien_ecrire(self):
  self.dossier.mkdir(parents=True);(self.dossier/'notes.md').write_text('PERSONNEL')
  r=subprocess.run([sys.executable,str(SKILL/'scripts/installer.py'),'--dossier',str(self.dossier)],capture_output=True,text=True)
  self.assertEqual(r.returncode,1);self.assertIn('contient déjà autre chose',r.stderr)
  self.assertEqual([p.name for p in self.dossier.iterdir()],['notes.md'])
 @unittest.skipUnless(shutil.which('node'),'Node absent')
 def test_regles_de_la_journee(self):
  r=subprocess.run(['node','--test',str(ROOT/'tests/temps-web/journee.test.mjs')],capture_output=True,text=True)
  self.assertEqual(r.returncode,0,r.stdout[-2000:])
if __name__=='__main__':unittest.main()
