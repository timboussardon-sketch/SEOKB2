import _env
"""Contrôles sans client, réseau, ni service d'embeddings."""
import unittest
from pathlib import Path
import tempfile
import json
from semantic_stage import run_local
from orchestration import specifications

class SemanticTests(unittest.TestCase):
    def test_graph(self):
        for mode in ('seo','seo-geo'):
            brief=dict(workflow_version=4,mode=mode)
            project=dict(id='fixture',brief=brief)
            specs=lambda:{s['phase']:s for s in specifications(project)}
            self.assertNotIn('analyse-semantique',specs())
            brief['semantic_after']='exploration'
            graph=specs()
            m=graph['analyse-semantique']
            self.assertEqual(m['dependencies'],[graph[k]['key'] for k in ('diagnostic','exploration')])
            self.assertEqual(graph['panel' if mode=='seo-geo' else 'opportunites']['dependencies'],[m['key']])

    def test_precomputed_negative_ties_and_resume(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            src=root/'input.json'
            src.write_text(json.dumps(dict(rows=[dict(text='Vélo',clicks=0),'Vélo !','Bicyclette','Location','Entretien'],vectors=[[1,0],[1,0],[-1,0],[0,1],[0,-1]],anchor=2,model='Synthétique')))
            out=root/'calcul'
            run_local('deux_analyses.py',src,out,'--snapshot')
            snap=json.loads((out/'snapshot.json').read_text())
            self.assertEqual(snap['duplicates'],[['Q001','Q002']])
            self.assertEqual(snap['anchor'],'Q003')
            for source in ('similarites.xlsx','proximite.xlsx','snapshot.json'):
                result=root/(source+'.json')
                run_local('cosinus.py',out/source,result,'--anchor','Q004','--full')
                d=json.loads(result.read_text())
                self.assertEqual(d['anchor'],'Q004')
                self.assertEqual(d['rows'][0]['clicks'],0)
                self.assertEqual(d['matrix'][0][2],-1)
                self.assertEqual(d['vectors'],snap['vectors'])

    def test_no_external_review_by_default(self):
        from unittest.mock import patch
        import providers
        task=dict(mission=dict(phase='analyse-semantique'),project=dict(brief={}))
        with tempfile.TemporaryDirectory() as td, patch('semantic_stage.prepare',return_value={}), patch('providers.choose_agent') as choose:
            result=providers.run(task,td)
            self.assertEqual(result['status'],'blocked')
            self.assertEqual(result['_execution']['provider'],'local')
            choose.assert_not_called()

    def test_invalid_inputs(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            src=root/'input.json'
            for rows,msg in [(['un','deux'],'Appui réel'),([dict(id='Z',text='mot')]*4,'Code vide ou répété'),([str(i) for i in range(301)],'45150 paires')]:
                src.write_text(json.dumps(rows))
                with self.assertRaisesRegex(ValueError,msg):
                    run_local('cosinus.py',src,root/'result.json','--full')
