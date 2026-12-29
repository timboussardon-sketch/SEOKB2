import copy, json, os, subprocess, sys, tempfile, unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
SKILL = RACINE / 'distribution/skills/seo-pre-audit'
PAGES = ('document-complet-exemple-prive.html', 'fiche-call-exemple-prive.html', 'pre-audit-exemple.html')


class PreAudit(unittest.TestCase):
    def setUp(self):
        temporaire = tempfile.TemporaryDirectory(); self.addCleanup(temporaire.cleanup)
        self.dossier = Path(temporaire.name) / 'coffre avec espaces'; self.dossier.mkdir()
        self.donnees = json.loads((SKILL / 'modele/exemple.json').read_text(encoding='utf-8'))

    def rendre(self, donnees, *options):
        source = self.dossier / 'donnees.json'
        source.write_text(json.dumps(donnees, ensure_ascii=False), encoding='utf-8')
        env = {**os.environ, 'PYTHONUTF8': '0', 'PYTHONCOERCECLOCALE': '0', 'LC_ALL': 'en_US.ISO8859-1'}
        return subprocess.run([sys.executable, *options, str(SKILL / 'modele/rendre.py'), str(source), str(self.dossier / 'sortie')],
                              capture_output=True, env=env)

    def page(self, nom):
        return (self.dossier / 'sortie' / nom).read_text(encoding='utf-8').replace('\u00a0', ' ')

    def test_trois_pages_en_utf8(self):
        r = self.rendre(self.donnees); self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual({p.name for p in (self.dossier / 'sortie').iterdir()}, set(PAGES))
        self.assertIn('PRIVÉ', self.page(PAGES[0]))
        for partie in range(1, 12):
            self.assertIn(f'<h2>{partie}. ', self.page(PAGES[0]))

    def test_encodage_toujours_precise(self):
        r = self.rendre(self.donnees, '-X', 'warn_default_encoding', '-W', 'error::EncodingWarning')
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_page_du_prospect(self):
        self.donnees['auteur'] = 'Société & Test'
        for c in self.donnees['clients']: c['rapporte'] = 'MONTANT PRIVÉ'
        self.assertEqual(self.rendre(self.donnees).returncode, 0)
        prospect = self.page(PAGES[2])
        self.assertIn('Société &amp; Test', prospect)
        for prive in ('MONTANT PRIVÉ', 'Il rapporte', 'À demander', self.donnees['questions_call'][0]['court'][0]):
            self.assertNotIn(prive, prospect)
            self.assertIn(prive, self.page(PAGES[1]))

    def test_donnees_incompletes_refusees(self):
        sans_auteur = copy.deepcopy(self.donnees); del sans_auteur['auteur']
        auteur_vide = {**self.donnees, 'auteur': ''}
        sans_preuve = copy.deepcopy(self.donnees)
        next(q for q in sans_preuve['clients'][0]['questions_ia'] if q['reponse'] == 'oui')['ou'] = ''
        for cas in (sans_auteur, auteur_vide, sans_preuve):
            self.assertNotEqual(self.rendre(cas).returncode, 0)
            self.assertFalse((self.dossier / 'sortie').exists())

    def test_edition_eleve(self):
        for p in SKILL.rglob('*'):
            if p.is_file() and '__pycache__' not in p.parts:
                texte = p.read_text(encoding='utf-8')
                for motif in ('/Users/', '~/', 'seo-kb', 'Tim ', 'Organikk', 'Roadmap 90', 'squelette'):
                    self.assertNotIn(motif, texte, p.name)


if __name__ == '__main__':
    unittest.main()
