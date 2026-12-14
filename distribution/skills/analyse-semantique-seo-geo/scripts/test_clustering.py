import unittest
import numpy as np
from clustering import cluster,serp
from architecture import build

class TestClusters(unittest.TestCase):
    def setUp(self):
        self.d=dict(model='Fixture',rows=[dict(id=str(i),text=f'Texte {i}',intent=str(i//2)) for i in range(5)],vectors=[[1,0],[1,0],[0,1],[0,1],[-1,0]])
    def test_anchor(self):
        raw=cluster(self.d)
        self.assertEqual(raw,cluster(dict(self.d,anchor='4')))
        self.assertTrue(any(len(v['ids'])==1 for v in raw['groups'].values()))
        self.assertEqual(sum(len(v['ids']) for v in raw['groups'].values()),5)
    def test_serp(self):
        a=dict(lang='fr',location='Ville A',device='mobile',date='2026-01-01',source='test',organic=[dict(url=f'https://example.org/{i}') for i in range(11)])
        b=dict(a,organic=a['organic'][1:])
        self.assertAlmostEqual(serp(a,b)['jaccard'],9/11)
        self.assertAlmostEqual(serp(a,b)['overlap'],.9)
        for alt in [dict(device='desktop'),dict(organic=b['organic'][:-1]),dict(location='Ville B')]:
            self.assertIsNone(serp(a,dict(b,**alt)))
    def test_coverage(self):
        raw=cluster(self.d)
        for ids in [[],['1','1'],['2','3']]:
            with self.assertRaises(ValueError):
                build(self.d,dict(groups=[dict(ids=ids,reason='test',action='Différer',cluster='A',sub='B')]),raw)
    def test_two(self):
        d=dict(self.d,rows=self.d['rows'][:2],vectors=[[1,0],[-1,0]])
        self.assertEqual(cluster(d)['tests'][0]['isolated'],2)
        self.assertTrue(all(r[10]=='À vérifier' for r in build(d,{},cluster(d))[2]['rows']))
