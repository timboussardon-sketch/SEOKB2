#!/usr/bin/env python3
"""Teams mots-clés et audit : suivi d'état (scripts/teams/etat.py) et installation des agents."""
import json, subprocess, sys, tempfile, unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
ETAT = RACINE / 'scripts' / 'teams' / 'etat.py'

def lance(script, *args, ok=True):
    r = subprocess.run([sys.executable, '-X', 'utf8', str(script), *args], capture_output=True, text=True)
    if ok and r.returncode: raise AssertionError(r.stdout + r.stderr)
    return r

class Etat(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.coffre = Path(self.tmp.name) / 'coffre'
        lance(RACINE / 'scripts' / 'install.py', '--target', str(self.coffre))
        self.etat = self.coffre / '.seokb' / 'runtime' / 'teams' / 'etat.py'
        self.projet = self.coffre / 'wiki' / 'keywords' / 'team-exemple'; self.projet.mkdir(parents=True)
    def tearDown(self): self.tmp.cleanup()
    def lire(self): return json.loads((self.projet / '.team' / 'etat.json').read_text(encoding='utf-8'))
    def phase(self, pid): return next(p for p in self.lire()['phases'] if p['id'] == pid)

    def test_installation(self):
        agents = sorted(p.name for p in (self.coffre / '.claude' / 'agents').glob('mots-cles-*.md'))
        self.assertEqual(len(agents), 6)
        self.assertTrue((self.coffre / '.claude' / 'skills' / 'team-mots-cles' / 'phases.json').is_file())
        roles = {p['role'] for p in json.loads((self.coffre / '.claude/skills/team-mots-cles/phases.json').read_text())['phases']} - {'pilote'}
        self.assertEqual(roles, {a[:-3] for a in agents})

    def test_cycle_accord(self):
        lance(self.etat, 'init', 'mots-cles', str(self.projet), '--nom', 'Exemple', '--site', 'exemple.test')
        self.assertTrue((self.coffre / '.seokb' / 'teams' / 'registre.json').is_file())
        f = self.projet / 'cadrage.md'; f.write_text('cadrage v1')
        lance(self.etat, 'demarre', str(self.projet), 'cadrage')
        lance(self.etat, 'livre', str(self.projet), 'cadrage', str(f))
        self.assertIn('cadrage', lance(self.etat, 'status', str(self.projet)).stdout)
        f.write_text('cadrage modifié après présentation')
        refus = lance(self.etat, 'valide', str(self.projet), 'cadrage', '--message', 'ok', ok=False)
        self.assertNotEqual(refus.returncode, 0)
        lance(self.etat, 'livre', str(self.projet), 'cadrage', str(f))
        lance(self.etat, 'valide', str(self.projet), 'cadrage', '--message', 'ok pour le cadrage')
        self.assertEqual(self.phase('cadrage')['statut'], 'valide')
        self.assertEqual(self.phase('cadrage')['accord_recu']['message'], 'ok pour le cadrage')

    def test_phase_bloquee_sans_dependance(self):
        lance(self.etat, 'init', 'mots-cles', str(self.projet), '--nom', 'Exemple')
        self.assertNotEqual(lance(self.etat, 'demarre', str(self.projet), 'collecte', ok=False).returncode, 0)

    def test_correction_remet_les_dependantes(self):
        lance(self.etat, 'init', 'mots-cles', str(self.projet), '--nom', 'Exemple')
        for pid in ('cadrage', 'collecte'):
            f = self.projet / (pid + '.md'); f.write_text(pid)
            lance(self.etat, 'demarre', str(self.projet), pid); lance(self.etat, 'livre', str(self.projet), pid, str(f))
            lance(self.etat, 'valide', str(self.projet), pid, '--message', 'ok ' + pid)
        lance(self.etat, 'corrige', str(self.projet), 'cadrage', '--message', 'le marché est la Suisse')
        self.assertNotEqual(self.phase('cadrage')['statut'], 'valide')
        self.assertNotEqual(self.phase('collecte')['statut'], 'valide')

class Audit(unittest.TestCase):
    """Team audit : agents installés, ordre des phases, accord sur le coût avant le relevé payant."""
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.coffre = Path(self.tmp.name) / 'coffre'
        lance(RACINE / 'scripts' / 'install.py', '--target', str(self.coffre))
        self.etat = self.coffre / '.seokb' / 'runtime' / 'teams' / 'etat.py'
        self.projet = self.coffre / 'audits' / '2026-12-02-exemple'; self.projet.mkdir(parents=True)
        lance(self.etat, 'init', 'audit', str(self.projet), '--nom', 'exemple.fr', '--site', 'exemple.fr')
    def tearDown(self): self.tmp.cleanup()
    def phase(self, pid):
        etat = json.loads((self.projet / '.team' / 'etat.json').read_text(encoding='utf-8'))
        return next(p for p in etat['phases'] if p['id'] == pid)
    def livre(self, pid):
        f = self.projet / (pid + '.md'); f.write_text(pid)
        lance(self.etat, 'demarre', str(self.projet), pid); lance(self.etat, 'livre', str(self.projet), pid, str(f))

    def test_installation(self):
        agents = {p.stem for p in (self.coffre / '.claude' / 'agents').glob('audit-*.md')}
        phases = json.loads((self.coffre / '.claude/skills/team-audit/phases.json').read_text(encoding='utf-8'))['phases']
        self.assertEqual({p['role'] for p in phases} - {'pilote'}, agents)
        self.assertEqual(len(agents), 5)
        for f in ('SKILL.md', 'references/controles.md', 'references/livrables.md', 'references/specification.md', 'collecte/collecte.py',
                  'business_public.py', 'rapport_word.py', 'analyses.py', 'gabarit-rapport.docx', 'exemple/rapport.json'):
            self.assertTrue((self.coffre / '.claude/skills/audit-complet-v2' / f).is_file(), f)

    def test_releve_payant_attend_l_accord(self):
        self.livre('demande'); self.livre('collecte'); self.livre('citations-questions')
        r = lance(self.etat, 'pret', str(self.projet), 'citations-releve', ok=False)
        self.assertNotEqual(r.returncode, 0); self.assertIn('sans accord enregistré', r.stdout + r.stderr)
        lance(self.etat, 'valide', str(self.projet), 'citations-questions', '--message', 'go pour 5 questions, 2 moteurs')
        self.assertIn('go pour 5 questions', lance(self.etat, 'pret', str(self.projet), 'citations-releve').stdout)

    def test_livraison_hors_ordre_refusee(self):
        f = self.projet / 'rapport.json'; f.write_text('{}')
        self.assertNotEqual(lance(self.etat, 'livre', str(self.projet), 'redaction', str(f), ok=False).returncode, 0)
        self.assertEqual(self.phase('redaction')['statut'], 'attente')

    def test_sans_releve_la_redaction_peut_tourner(self):
        self.livre('demande'); self.livre('collecte')
        lance(self.etat, 'sans-objet', str(self.projet), 'citations-questions', '--message', 'pas de relevé, aucun outil')
        self.assertEqual(self.phase('citations-releve')['statut'], 'sans-objet')
        # la rédaction attend les analyses par skill
        r = lance(self.etat, 'pret', str(self.projet), 'redaction', ok=False)
        self.assertNotEqual(r.returncode, 0); self.assertIn('analyses', r.stdout + r.stderr)
        self.livre('analyses')
        lance(self.etat, 'pret', str(self.projet), 'redaction')

    def test_archivage_apres_accord_sur_le_rapport(self):
        self.livre('demande'); self.livre('collecte')
        lance(self.etat, 'sans-objet', str(self.projet), 'citations-questions', '--message', 'pas de relevé')
        for pid in ('analyses', 'redaction', 'assemblage', 'controles'): self.livre(pid)
        self.assertNotEqual(lance(self.etat, 'demarre', str(self.projet), 'archivage', ok=False).returncode, 0)
        lance(self.etat, 'valide', str(self.projet), 'controles', '--message', 'ok pour le rapport')
        self.livre('archivage')
        self.assertIn('Toutes les phases sont terminées', lance(self.etat, 'status', str(self.projet)).stdout)

class Cadrage(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.coffre = Path(temporary.name) / 'coffre'
        lance(RACINE / 'scripts' / 'install.py', '--target', str(self.coffre))
        self.etat = self.coffre / '.seokb/runtime/teams/etat.py'
        self.projet = self.coffre / '.seokb/teams/cadrage/exemple-fr'
        lance(self.etat, 'init', 'cadrage', str(self.projet), '--nom', 'Exemple', '--site', 'exemple.test')

    def livre(self, phase, texte=None):
        fichier = self.projet / (phase + '.md')
        fichier.write_text(texte or phase, encoding='utf-8')
        lance(self.etat, 'demarre', str(self.projet), phase)
        lance(self.etat, 'livre', str(self.projet), phase, str(fichier))
        return fichier

    def valide(self, phase, message):
        return lance(self.etat, 'valide', str(self.projet), phase, '--message', message)

    def test_installation_et_registre_communs(self):
        skill = self.coffre / '.claude/skills/team-cadrage'
        agents = {p.stem for p in (self.coffre / '.claude/agents').glob('cadrage-*.md')}
        phases = json.loads((skill / 'phases.json').read_text(encoding='utf-8'))['phases']
        self.assertEqual(agents, {'cadrage-commercial', 'cadrage-entretiens',
                                  'cadrage-search-console', 'cadrage-angles-business'})
        self.assertEqual({p['role'] for p in phases} - {'pilote'}, agents)
        self.assertEqual([p['id'] for p in phases if p['validation']], ['contexte', 'baseline', 'dossier'])
        self.assertEqual(next(p['role'] for p in phases if p['id'] == 'pre-audit'), 'pilote')
        self.assertTrue((self.coffre / '.claude/skills/base-commerciale-client/SKILL.md').is_file())
        self.assertTrue((skill / 'references/seokb2.md').is_file())
        self.assertTrue((skill / 'references/pieces-attendues.md').is_file())
        self.assertTrue((skill / 'assets/inventaire-documentaire.md').is_file())
        self.assertTrue((self.coffre / '.claude/skills/seo-pre-audit/SKILL.md').is_file())
        self.assertIn(str(self.projet), lance(self.etat, 'liste').stdout)

    def test_trois_accords_et_baseline_indisponible(self):
        self.livre('inventaire', 'Prospect avec site public, sans coffre client ou accès privé confirmé')
        attente = lance(self.etat, 'pret', str(self.projet), 'pre-audit', ok=False)
        self.assertNotEqual(attente.returncode, 0)
        self.assertIn('collecte-documentaire est', attente.stderr)
        self.livre('collecte-documentaire', 'Inventaire montré. Demande de brief et de GSC par export ou accès autorisé.')
        attente = lance(self.etat, 'pret', str(self.projet), 'commercial', ok=False)
        self.assertNotEqual(attente.returncode, 0)
        self.assertIn('pre-audit est', attente.stderr)
        self.livre('pre-audit', 'Pré-audit du site public par le directeur, éléments à confirmer')
        self.livre('entretiens')
        self.livre('commercial')
        self.livre('contexte', 'Contexte exploratoire soumis. Le consultant a demandé une exécution automatique.')
        attente = lance(self.etat, 'pret', str(self.projet), 'baseline', ok=False)
        self.assertNotEqual(attente.returncode, 0)
        self.assertIn('contexte est livrée sans accord', attente.stderr)
        self.valide('contexte', 'Accord sur le marché et les offres')
        self.livre('baseline', 'NON ACCESSIBLE — demander un export Web France')
        self.assertNotEqual(lance(self.etat, 'pret', str(self.projet), 'angles', ok=False).returncode, 0)
        self.valide('baseline', 'Accord sur ce constat d’indisponibilité')
        self.livre('angles')
        dossier = self.livre('dossier')
        self.assertNotEqual(lance(self.etat, 'pret', str(self.projet), 'transmission', ok=False).returncode, 0)
        dossier.write_text('version modifiée après remise', encoding='utf-8')
        refus = lance(self.etat, 'valide', str(self.projet), 'dossier', '--message', 'accord', ok=False)
        self.assertNotEqual(refus.returncode, 0)
        self.assertIn('a changé depuis la livraison', refus.stderr)
        lance(self.etat, 'livre', str(self.projet), 'dossier', str(dossier))
        self.valide('dossier', 'Accord sur le dossier révisé')
        self.livre('transmission')
        self.assertIn('Toutes les phases sont terminées', lance(self.etat, 'status', str(self.projet)).stdout)
        self.assertFalse((self.coffre / 'wiki/cadrage').exists())

    def test_revision_du_contexte_rouvre_les_suites(self):
        for phase in ('inventaire', 'collecte-documentaire', 'pre-audit', 'commercial', 'entretiens', 'contexte'):
            self.livre(phase)
        self.valide('contexte', 'Accord contexte')
        self.livre('baseline')
        self.valide('baseline', 'Accord baseline')
        self.livre('angles')
        self.livre('dossier')
        self.valide('dossier', 'Accord dossier')
        lance(self.etat, 'corrige', str(self.projet), 'contexte', '--message', 'Le marché change')
        state = json.loads((self.projet / '.team/etat.json').read_text(encoding='utf-8'))
        statuses = {p['id']: p['statut'] for p in state['phases']}
        self.assertEqual(statuses['commercial'], 'livre')
        self.assertEqual(statuses['entretiens'], 'livre')
        for phase in ('baseline', 'angles', 'dossier'):
            self.assertEqual(statuses[phase], 'a-revoir')
        self.assertNotEqual(lance(self.etat, 'pret', str(self.projet), 'transmission', ok=False).returncode, 0)


if __name__ == '__main__': unittest.main()
