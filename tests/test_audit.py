#!/usr/bin/env python3
"""Audit complet V2 : scripts de collecte, contrat business et assemblage sur un coffre installé."""
import hashlib, importlib.util, json, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
SKILL = RACINE / 'distribution' / 'skills' / 'audit-complet-v2'

def lance(*args, cwd=None, ok=True):
    r = subprocess.run([sys.executable, '-X', 'utf8', '-B', *map(str, args)], capture_output=True, text=True, cwd=cwd)
    if ok and r.returncode: raise AssertionError(r.stdout + r.stderr)
    return r

def module(chemin):
    spec = importlib.util.spec_from_file_location(chemin.stem, chemin)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m

VUES = '''# -*- coding: utf-8 -*-
from cartes import minis
SITE = "exemple.fr"; DATE = "02/12/2026"; SOUS_TITRE = " · 5 pages"; GSC = False
RESUME_TXT = "Essai d'assemblage."
BUSINESS_CONTRACT = 'business-v1'
BUSINESS_INPUT = 'data/opportunites-business.json'
GEO_CONTRACT = 'geo-business-v1'
GEO_STATE = 'pending'
V = {}
for n in range(8):
    V[n] = f"""{minis([("5", "pages lues", "bleu")])}<h2>Onglet {n}</h2><p>Paragraphe de l'onglet {n}.</p>"""
V[7] += "<!-- business-opportunities -->"
V[9] = "<p>Citations IA non relevées pour cet audit.</p>"
'''

class Collecte(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.dossier = Path(self.tmp.name) / 'coffre' / 'audits' / 'exemple'
        self.dossier.mkdir(parents=True); self.c = module(SKILL / 'collecte' / 'collecte.py')
    def tearDown(self): self.tmp.cleanup()

    def test_sitemap_et_normalisation(self):
        self.assertEqual(self.c.locs('<urlset><url><loc>https://exemple.fr/a</loc></url><url><loc> https://exemple.fr/b </loc></url></urlset>'),
                         ['https://exemple.fr/a', 'https://exemple.fr/b'])
        self.assertEqual(self.c.norm('https://www.exemple.fr/offre/'), 'exemple.fr/offre')

    def test_cle_lue_dans_le_env_local_du_coffre(self):
        (self.dossier.parents[1] / '.env.local').write_text('# réglages\nexport PAGESPEED_API_KEY="abc123"\nAUTRE=1\n', encoding='utf-8')
        self.assertEqual(self.c.env_local(self.dossier)['PAGESPEED_API_KEY'], 'abc123')

    def test_releves_bruts_hors_du_commit(self):
        self.c.ignorer_les_releves(self.dossier)
        ignore = (self.dossier / '.gitignore').read_text(encoding='utf-8')
        for motif in ('lh/', 'psi/', 'maillage/', 'crawl-initial.json'): self.assertIn(motif, ignore)

    def test_www_refait_la_liste(self):
        (self.dossier / 'maillage').mkdir()
        (self.dossier / 'sitemap-urls.txt').write_text('https://www.exemple.fr/\nhttps://www.exemple.fr/offre/\n', encoding='utf-8')
        (self.dossier / 'maillage' / 'index.json').write_text(json.dumps([{'url': 'https://exemple.fr/'}, {'url': 'https://exemple.fr/contact/'}]), encoding='utf-8')
        self.c.www(self.dossier)
        self.assertEqual((self.dossier / 'hors-sitemap.txt').read_text(encoding='utf-8'), 'https://www.exemple.fr/contact/')
        self.assertEqual(len((self.dossier / 'pages-a-relever.txt').read_text(encoding='utf-8').splitlines()), 3)

    def test_commande_inconnue_affiche_l_usage(self):
        r = lance(SKILL / 'collecte' / 'collecte.py', 'inconnu', ok=False)
        self.assertNotEqual(r.returncode, 0); self.assertIn('collecte.py releve', r.stderr)

class Portabilite(unittest.TestCase):
    def test_aucun_chemin_du_poste_de_l_auteur(self):
        fautes = []
        for dossier in (SKILL, RACINE / 'distribution/skills/team-audit', RACINE / 'distribution/skills/roadmap-audit', RACINE / 'distribution/agents'):
            for f in dossier.rglob('*'):
                if f.is_file() and f.suffix in ('.md', '.py', '.cjs', '.json'):
                    texte = f.read_text(encoding='utf-8')
                    for motif in ('/Users/', '~/Code', '~/.claude', 'process.env.HOME', 'audits-clients/'):
                        if motif in texte: fautes.append(f'{f.relative_to(RACINE)} : {motif}')
        self.assertEqual(fautes, [])

@unittest.skipUnless(importlib.util.find_spec('jsonschema'), 'jsonschema absent : python3 -m pip install jsonschema')
class Chaine(unittest.TestCase):
    """Relevé business d'exemple → contrat → validation → dashboard, depuis un coffre installé."""
    def test_contrat_puis_assemblage(self):
        with tempfile.TemporaryDirectory() as tmp:
            coffre = Path(tmp) / 'coffre'
            lance(RACINE / 'scripts' / 'install.py', '--target', coffre)
            skill = coffre / '.claude/skills/audit-complet-v2'; d = coffre / 'audits/2026-12-02-exemple'; d.mkdir(parents=True)
            (d / 'releve-business.json').write_bytes((skill / 'releve-business.exemple.json').read_bytes())
            lance(skill / 'business_public.py', d / 'releve-business.json', '--output', d / 'data/opportunites-business.json', cwd=coffre)
            lance(coffre / '.seokb/base/wiki/methodes/opportunites-business/valider.py', d / 'data/opportunites-business.json', cwd=coffre)
            (d / 'vues.py').write_text(VUES, encoding='utf-8')
            lance(skill / 'assemble.py', 'exemple.fr', d / 'vues.py', d / 'dashboard.html', cwd=coffre)
            html = (d / 'dashboard.html').read_text(encoding='utf-8')
            self.assertIn('Citations IA non relevées pour cet audit.', html)
            self.assertEqual(html.count('class="minis"'), 8)
            self.assertTrue((d / 'dashboard.html.business.json').is_file())
            # une sortie existante ne s'écrase pas sans --remplace
            self.assertNotEqual(lance(skill / 'assemble.py', 'exemple.fr', d / 'vues.py', d / 'dashboard.html', cwd=coffre, ok=False).returncode, 0)
            lance(skill / 'assemble.py', 'exemple.fr', d / 'vues.py', d / 'dashboard.html', '--remplace', cwd=coffre)
            self.assertIn('CHIFFRES SANS SOURCE : 0', lance(skill / 'chiffres.py', d, cwd=coffre).stdout)

class Analyses(unittest.TestCase):
    """Analyses par skill : la liste attendue selon le mode, et le refus d'une analyse absente ou incomplète."""
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.d = Path(self.tmp.name) / 'audits' / 'exemple'; (self.d / 'analyses').mkdir(parents=True)
    def tearDown(self): self.tmp.cleanup()
    def demande(self, gsc):
        (self.d / 'demande.json').write_text(json.dumps({'site': 'exemple.fr', 'mode': 'engage' if gsc else 'entrant', 'search_console': gsc}), encoding='utf-8')
    def analyse(self, skill, etat='exécutée', mots=120):
        h = hashlib.sha256((RACINE / 'distribution/skills' / skill / 'SKILL.md').read_bytes()).hexdigest()
        (self.d / 'analyses' / f'{skill}.md').write_text(
            f'# Analyse · {skill}\n\n- empreinte du SKILL.md : {h}\n\n## Étapes du skill\n\n| Étape | État | Preuve ou raison |\n|---|---|---|\n| Étape 1 | {etat} | synthèse |\n\n'
            f'## Sortie de pré-décision\n\nstatut\n\n## Sortie obligatoire\n\n{"mot " * mots}\n\n## Vérification finale\n\nfaite\n', encoding='utf-8')

    def test_liste_selon_la_search_console(self):
        self.demande(False); sortie = lance(SKILL / 'analyses.py', 'attendues', self.d).stdout
        self.assertNotIn('ABSENT', sortie); self.assertIn('seo-core-web-vitals', sortie); self.assertIn('non lancés sans Search Console', sortie)
        self.demande(True); sortie = lance(SKILL / 'analyses.py', 'attendues', self.d).stdout
        for skill in ('maillage-interne-gsc', 'seo-quick-win', 'seo-cannibalisation'): self.assertIn(skill + ' ', sortie)

    def test_analyse_absente_ou_incomplete_refusee(self):
        self.demande(False)
        self.assertNotEqual(lance(SKILL / 'analyses.py', 'verifier', self.d, ok=False).returncode, 0)
        for skill in ('indexation-check', 'maillage-systeme', 'seo-contenu-pertinence', 'seo-structure-hn', 'seo-core-web-vitals'): self.analyse(skill)
        self.assertIn('OK      seo-structure-hn', lance(SKILL / 'analyses.py', 'verifier', self.d).stdout)
        self.analyse('indexation-check', mots=10)      # sortie obligatoire trop courte pour un skill appliqué en entier
        r = lance(SKILL / 'analyses.py', 'verifier', self.d, ok=False)
        self.assertNotEqual(r.returncode, 0); self.assertIn('sortie obligatoire', r.stdout)
        self.analyse('indexation-check', etat='')      # une étape sans état
        self.assertIn('sans état', lance(SKILL / 'analyses.py', 'verifier', self.d, ok=False).stdout)

@unittest.skipUnless(shutil.which('pandoc'), 'pandoc absent : https://pandoc.org/installing.html')
class RapportWord(unittest.TestCase):
    """rapport.json d'exemple → fichier Word, vérification, remise, refus d'écrasement."""
    def test_generer_verifier_remettre(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp) / 'audits' / 'exemple'; d.mkdir(parents=True)
            (d / 'rapport.json').write_bytes((SKILL / 'exemple' / 'rapport.json').read_bytes())
            sortie = lance(SKILL / 'rapport_word.py', 'generer', d / 'rapport.json').stdout
            f = d / 'audit-seo-geo-lumaverre-fr-2026-12-02.docx'
            self.assertTrue(f.is_file()); self.assertIn('24 tableaux', sortie)
            self.assertEqual(lance(SKILL / 'rapport_word.py', 'verifier', f).stdout.count('OK      '), 5)
            # un fichier existant ne s'écrase pas sans --remplace, une version remise ne s'écrase jamais
            self.assertNotEqual(lance(SKILL / 'rapport_word.py', 'generer', d / 'rapport.json', ok=False).returncode, 0)
            lance(SKILL / 'rapport_word.py', 'remettre', f, '--a', 'essai')
            r = lance(SKILL / 'rapport_word.py', 'generer', d / 'rapport.json', '--remplace', ok=False)
            self.assertNotEqual(r.returncode, 0); self.assertIn('version', r.stdout + r.stderr)

    def test_structure_refusee(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = json.loads((SKILL / 'exemple' / 'rapport.json').read_text(encoding='utf-8'))
            r['parties'] = [p for p in r['parties'] if p['id'] != 'diagnostic-geo']
            (Path(tmp) / 'rapport.json').write_text(json.dumps(r, ensure_ascii=False), encoding='utf-8')
            sortie = lance(SKILL / 'rapport_word.py', 'generer', Path(tmp) / 'rapport.json', ok=False)
            self.assertNotEqual(sortie.returncode, 0); self.assertIn('parties attendues', sortie.stdout + sortie.stderr)

if __name__ == '__main__': unittest.main()
