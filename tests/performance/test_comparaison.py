import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'distribution/skills/team-performance' / 'scripts'))
from comparaison import agreger, comparer_portefeuille, intentions, requetes_page


class Comparaisons(unittest.TestCase):
    def test_repartition_du_portefeuille(self):
        # Chiffres inventés : trois baisses, deux hausses, quatre stables, puis des adresses vues d'un seul côté.
        avant = dict(a=40, b=20, c=5, d=3, e=0, f=7, g=0, h=1, i=2, ancienne=4)
        apres = dict(a=10, b=12, c=4, d=9, e=2, f=7, g=0, h=1, i=2, neuve=6)
        cote = lambda x: {k: {'clicks': n} for k, n in x.items()}
        result = comparer_portefeuille(cote(avant), cote(apres), [*avant, 'neuve', 'jamais-vue'])
        self.assertEqual(result['comparable'], dict(urls=9, before=78, after=47, losses=-39, gains=8, net=-31, losing=3, winning=2, stable=4))
        self.assertEqual(sorted(p['delta'] for p in result['pages'] if p['delta'] is not None)[:3], [-30, -8, -1])
        self.assertEqual(len(result['pages']), 12)
        self.assertTrue(any(p['before'] == 0 and p['statut'] == 'comparable' for p in result['pages']))
        self.assertEqual([p['delta'] for p in result['pages'] if p['statut'] != 'comparable'], [None] * 3)

    def test_intentions_plurielles_et_lignes_masquees(self):
        self.assertEqual(intentions('Consultant à Lille', {'local':['lille'],'prestation':['consultant']}), ['local','prestation'])
        self.assertEqual(intentions('élément sans classe', {}), ['inconnu'])
        rows = [dict(keys=['page','terme'],clicks=3,impressions=10,position=2),dict(keys=['page','terme'],clicks=1,impressions=30,position=10)]
        data = agreger(rows, (0,1))
        self.assertEqual(data['page','terme']['position'],8)
        self.assertEqual(requetes_page('page', {'clicks':5}, data)['clics_non_ventiles'],1)
        self.assertIsNone(requetes_page('page', None, data)['clics_non_ventiles'])

    def test_extraction_independante_et_grain_incompatible(self):
        from comparaison import ventilations, enrichir_acquisition
        def fetch(session, prop, debut, fin, dims):
            if 'device' in dims: raise TimeoutError()
            return [dict(keys=['https://exemple.test/', 'terme'], clicks=2, impressions=10, position=9)]
        lots=ventilations(None,fetch,'scope','2026-01-01','2026-01-10')
        lots['pays']['fin']='2026-01-11'
        result={'pages':[{'url':'https://exemple.test/','metrics':{'clicks':4}}]}
        enrichir_acquisition(result,{'from':'2026-01-01','through':'2026-01-10','breakdowns':lots},{})
        pieces=result['pages'][0]['ventilations_gsc']
        self.assertEqual(pieces['clics_non_ventiles'],2)
        self.assertNotIn('appareils',pieces)
        self.assertNotIn('pays',pieces)

    def test_reste_de_page_et_transfert_visible(self):
        from comparaison import autres_pages
        def observation(u,q,c,n):
            return dict(keys=[u,q],clicks=c,impressions=n,position=6)
        old=agreger([observation('p1','terme a',10,100),observation('p1','terme b',20,60),observation('p2','terme b',3,10)],(0,1))
        new=agreger([observation('p1','terme a',11,150),observation('p1','terme b',0,5),observation('p1','autre',4,200),observation('p3','terme b',0,2)],(0,1))
        for table,page_clicks,expected in [(old,36,26),(new,18,7)]:
            self.assertEqual(page_clicks-table['p1','terme a']['clicks'],expected)
        self.assertEqual(requetes_page('p1',{'clicks':36},old)['clics_non_ventiles'],6)
        self.assertEqual(requetes_page('p1',{'clicks':18},new)['clics_non_ventiles'],3)
        self.assertEqual(sum(p['clicks'] for p in autres_pages('terme b','p1',new)),0)

    def test_deploiement_ne_prouve_pas_une_signature(self):
        from portefeuille import validate_business
        for item in [dict(indicateur="Contrats signés",valeur=2,source_kind="deployment",preuve="référence de contrôle"),
                     dict(indicateur="Demandes qualifiées",valeur=6,preuve="journal de publication")]:
            summary, blockers = validate_business({"mesures":[item]})
            self.assertIsNone(summary["mesures"][0]["valeur"])
            self.assertTrue(blockers)
        summary, blockers = validate_business({"mesures":[dict(indicateur="Contrats signés",valeur=0,preuve="registre commercial exhaustif")]})
        self.assertEqual(summary["mesures"][0]["valeur"],0)
        self.assertFalse(blockers)
