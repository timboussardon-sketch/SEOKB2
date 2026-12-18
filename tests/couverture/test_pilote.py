"""Cas isolés. Les seules écritures Git ciblent un dépôt jetable de test."""
import os, unittest, tempfile, subprocess
from pathlib import Path
import sys

SCRIPTS = Path(__file__).resolve().parents[2] / "distribution/skills/team-redaction/scripts/couverture"
sys.path.insert(0, str(SCRIPTS))

from sources import analyse, status
from recherche import run, collect
ROOT=Path(__file__).resolve().parent

class Pilote(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.p=Path(temp.name).resolve()
        self.a=self.p/'a.md'
        self.a.write_text('source',encoding='utf-8')
    def git(self,*args):
        env={k:v for k,v in os.environ.items() if not k.startswith('GIT_')}
        env.update(GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull)
        return subprocess.check_output(['git','-C',str(self.p),'-c','user.name=Pilote',
                  '-c','user.email=test@example.invalid',*args],env=env).decode().strip()
    def init(self):
        self.git('init','-q','-b','base')
        self.git('add','a.md')
        self.git('commit','-qm','base')
        return self.git('rev-parse','HEAD')
    def test_divergence(self):
        initial=self.init()
        # Historiques synthétiques, aucune branche distante réelle.
        def chain(tree,n):
            prev=initial
            for i in range(n):
                prev=self.git('commit-tree',tree,'-p',prev,'-m','essai '+str(i))
            return prev
        self.a.write_text('nouveauté publiée',encoding='utf-8')
        self.git('add','a.md')
        ref=chain(self.git('write-tree'),93)
        self.git('update-ref','refs/heads/publie',ref)
        self.git('restore','--staged','--worktree','a.md')
        local=chain(self.git('rev-parse','HEAD^{tree}'),62)
        self.git('update-ref','refs/heads/base',local)
        self.a.write_text('travail local à garder',encoding='utf-8')
        for i in range(217):
            (self.p/f"note{i}.md").write_text(str(i))
        before=self.git('status','--porcelain','-uall')
        self.assertEqual(len(before.splitlines()),218)
        d=analyse(self.p,['a.md'],'publie',ref)
        self.assertEqual(status(d),1)
        self.assertEqual(d['git']['commits_locaux_seuls'],62)
        self.assertEqual(d['git']['commits_reference_seuls'],93)
        self.assertEqual(d['git']['ecarts_fichiers'],['a.md'])
        self.assertEqual(self.git('status','--porcelain','-uall'),before)
        self.assertEqual(self.git('rev-parse','HEAD'),local)
        self.assertEqual(self.a.read_text(encoding='utf-8'),'travail local à garder')
    def test_identique(self):
        ref=self.init()
        self.assertEqual(status(analyse(self.p,['a.md'],'HEAD',ref)),0)
    def test_modification_hors_perimetre(self):
        ref=self.init()
        (self.p/'b.md').write_text('local')
        self.assertEqual(status(analyse(self.p,['a.md'],'HEAD',ref)),0)
    def test_changement_sans_commit(self):
        # Adapté le 14/12/2026 : le pilote rendait 1. Un brouillon local, quand la référence n'a pas
        # bougé, est une version plus récente et non une version manquée. Il est signalé sans bloquer.
        ref=self.init()
        self.a.write_text('brouillon')
        d=analyse(self.p,['a.md'],'HEAD',ref)
        self.assertEqual(status(d),0)
        self.assertEqual(d['git']['ecarts_fichiers'],['a.md'])
        self.assertEqual(d['git']['versions_locales'],['a.md'])
        self.assertEqual(d['git']['a_lire_dans_la_reference'],[])
    def test_reference_inconnue(self):
        self.init()
        self.assertEqual(status(analyse(self.p,['a.md'],'HEAD')),2)
    def test_mauvaise_reference(self):
        self.init()
        self.assertEqual(status(analyse(self.p,['a.md'],'HEAD','0'*40)),1)
    def test_hors_git(self):
        m=analyse(self.p,['a.md'])
        self.assertEqual(status(m),2)
        m['compilateur']='v1'
        self.assertEqual(status(analyse(self.p,['a.md'],manifest=m,compiler='v1')),0)
        self.assertEqual(status(analyse(self.p,['a.md'],manifest=m,compiler='v2')),1)
        self.a.write_text('source modifiée',encoding='utf-8')
        self.assertEqual(status(analyse(self.p,['a.md'],manifest=m,compiler='v1')),1)
    def test_absence(self):
        self.assertEqual(status(analyse(self.p,['manque.md'])),1)
    def test_sortie_du_dossier(self):
        with self.assertRaises(ValueError): analyse(self.p,['../a.md'])
        with self.assertRaises(ValueError): collect(self.p,['../a.md'])
    def test_mini_corpus(self):
        d=ROOT/'demo'
        rows=run(d/'plan.json',d/'docs',d/'corrige.json')['essais']
        self.assertEqual(len(rows),6)
        for r in rows:
            self.assertEqual(r['rangs_de_reference'],[1] if r['question']=='action' else [])

if __name__=='__main__':
    unittest.main(verbosity=2)
