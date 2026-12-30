import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'distribution/skills/team-performance'/'scripts'))
from analyse import analyse, gsc_export, interval, last_day, patterns, review_page

BASE = 'https://exemple.test/'
URL = BASE+'offre'
GUIDE = BASE+'guide'
CONFIG = {'domain':'exemple.test','qualification_days':7,'attribution_days':30}
MONTH = '2024-02'
LATE = '2024-03-12'


def src(rows, **meta):
    return {'from':'2024-02-01','through':'2024-02-29','updated_at':LATE,'cohort':'prospects éligibles','rows':rows,**meta}


def page(url=URL,role='commercial',**fields):
    text = '<h1>Location</h1><p>Acheter à Lyon</p><a href="/offre">Voir</a>'
    return dict({'url':url,'role':role,'content':text,'version':'v1','status':200,
                 'editorial_review':{'version':'v1','evidence':'Acheter à Lyon','assessment':'Lieu vérifié.'}},**fields)


def visits(n,url=URL,**fields):
    return dict(url=url,date='2024-02-15',visits=n,eligible=n,**fields)


def lead(i,status='qualified',url=URL,**fields):
    return dict(lead_id=str(i),entry_date='2024-02-15',entry_url=url,status=status,**fields)


def run(sources,previous=None,month=MONTH,asof=LATE,**config):
    return analyse(dict(CONFIG,**config),{'sources':sources},previous or {},month,asof)


class AnalyticsTests(unittest.TestCase):
    def test_independent_and_absent_sources(self):
        r = run({'cms':src([page()]),'analytics':src([visits(40)])})
        self.assertEqual(r['coverage']['total'],1)
        self.assertEqual(r['sources']['crm']['status'],'absent')
        self.assertIsNone(r['pages'][0]['metrics']['qualified'])
        self.assertEqual(r['coverage']['reviewed'],1)
        self.assertEqual(r['pages'][0]['qualitative']['headings'],1)
        r = run({'crm':src([lead(1)],exhaustive=True)})
        self.assertIsNone(r['pages'][0]['metrics']['eligible'])
        self.assertEqual(r['business']['qualified'],1)
        self.assertEqual(r['coverage']['partial'],1)

    def test_version_kind_tracks_latest_observed_version(self):
        sources={'cms':src([page(date='2024-02-20',version='xyz',version_kind='html_sha256')]),
                 'versions':src([page(date='2024-02-01',version='net-id',version_kind='netlify_deploy_id')])}
        self.assertEqual(run(sources)['pages'][0]['version_kind'],'html_sha256')
        first=run(sources)
        del sources['cms']['rows'][0]['version_kind']
        reread=run(sources, previous=first)['pages'][0]
        self.assertIsNone(reread['version_kind'])
        self.assertEqual(reread['version_change'], 'références de version non comparables')

    def test_property_is_independent_and_dates_are_explicit(self):
        from decisions import data_line
        daily = [{'keys':['2024-02-01'],'clicks':2,'impressions':12},
                 {'keys':['2024-02-03'],'clicks':1,'impressions':6}]
        month = {'gsc':src([dict(url=URL,date='2024-02-01',clicks=4,impressions=29)],
                           property_daily=daily, through='2024-02-03')}
        a=run(month)
        self.assertEqual(a['pages'][0]['metrics']['clicks'],4)
        self.assertEqual(a['business']['clicks'],4)
        self.assertEqual(a['business']['gsc_property'],dict(status='partiel', days=2, clicks=3,
                         impressions=18, **{'from':'2024-02-01','through':'2024-02-03'}))
        summary=' '.join(data_line(a))
        self.assertIn('total de la propriété** · 3 clics',summary)
        self.assertIn('lignes par URL** · 4 clics',summary)
        self.assertIn('2 jours documentés du 2024-02-01 au 2024-02-03',summary)

    def test_invalid_property_totals_never_contaminate_pages(self):
        good={'keys':['2024-02-15'],'clicks':2,'impressions':10}
        variants=[{}, good, dict(good,keys=['2024-02-30']), dict(good,keys=['2024-03-01']),
                  dict(good,keys=['2024-02-20'],impressions=float('inf')), dict(good,keys=['2024-02-20'],clicks=-1),
                  dict(good,keys=['2024-02-20'],clicks=True)]
        for bad in variants:
            with self.subTest(bad=bad):
                a=run({'gsc':src([dict(url=URL,date='2024-02-15',clicks=9,impressions=20)], property_daily=[good,bad])})
                self.assertEqual(a['business']['gsc_property']['status'],'indisponible')
                self.assertIsNone(a['business']['gsc_property']['clicks'])
                self.assertEqual(a['business']['clicks'],9)
                self.assertTrue(any('propriété' in x for x in a['quality']))

    def test_guide_assists_qualified_dedup_and_revenue(self):
        rows=[lead(1,'won',assists=[GUIDE,GUIDE],form_id='a',revenue=100,currency='EUR'),
              lead(1,'won',assists=[GUIDE],form_id='b',revenue=100,currency='EUR')]
        r=run({'cms':src([page(),page(GUIDE,'guide')]),
               'analytics':src([visits(18),visits(40,GUIDE,onward=6)]),
               'crm':src(rows,exhaustive=True)})
        guide=next(p for p in r['pages'] if p['url']==GUIDE)
        self.assertEqual(r['business']['qualified'],1)
        self.assertEqual(r['business']['revenue'],100)
        self.assertEqual(guide['metrics']['qualified'],0)
        self.assertEqual(guide['metrics']['assists'],1)
        self.assertEqual(guide['verdict'],'contribution au parcours')

    def test_small_numbers_and_pending(self):
        sources={'cms':src([page(),page(GUIDE)]),'analytics':src([visits(18),visits(40,GUIDE)]),
                 'crm':src([lead(i,'pending' if i>=2 else 'qualified') for i in range(10)],exhaustive=True)}
        r=run(sources)
        p=next(p for p in r['pages'] if p['url']==URL)
        self.assertEqual(p['metrics']['qualified'],2)
        self.assertEqual(p['metrics']['pending'],8)
        self.assertEqual(p['metrics']['interval_95'], interval(2,18))
        self.assertEqual(r['commercial']['status'],'en attente')
        q=next(p for p in r['pages'] if p['url']==GUIDE)
        self.assertAlmostEqual(q['metrics']['interval_95'][1],.08762,places=4)
        self.assertEqual(q['metrics']['qualified'],0)
        sources['crm']['rows']=[lead(i) for i in range(6)]
        sources['cms']['rows'][0]['goal']={'metric':'rate','target':.10}
        p=next(p for p in run(sources)['pages'] if p['url']==URL)
        self.assertEqual(p['verdict'],'objectif observé atteint')
        self.assertIn('amplification',p['next_check'])

    def test_unknown_zero_redirect_and_history(self):
        redirect=page(BASE+'vieux',status=301,target_url=URL)
        first=run({'cms':src([page(),redirect,page(GUIDE,'guide')]),
                   'analytics':src([visits(0)])})
        pages={p['url']:p for p in first['pages']}
        self.assertEqual(pages[URL]['metrics']['visits'],0)
        self.assertIsNone(pages[GUIDE]['metrics']['visits'])
        self.assertEqual(pages[redirect['url']]['verdict'],'redirection')
        r=run({},first,'2024-03','2024-04-08')
        self.assertEqual(r['coverage']['total'],3)
        self.assertEqual(r['pages'][0]['status'],'inventaire actuel indisponible')
        self.assertIn('2024-02',r['pages'][0]['history'])

    def test_one_confirmed_component_forty_pages_unknown_separate(self):
        incident={'code':'form','component':'footer','evidence':'Erreur constatée au clic','confirmed':True}
        unknown=dict(incident,confirmed=False,code='similaire')
        rows=[page(BASE+str(i),issues=[incident,unknown]) for i in range(40)]
        r=run({'cms':src(rows)})
        incidents=[g for g in r['issues'] if g['confirmed']]
        self.assertEqual(len(incidents),1)
        self.assertEqual(len(incidents[0]['urls']),40)
        self.assertEqual(len(r['issues']),41)
        self.assertTrue(all(p['verdict']=='incident confirmé' for p in r['pages']))

    def test_incompatible_denominator_and_future_qualifications(self):
        sources={'analytics':src([visits(1)]),'crm':src([lead(1),lead(2)],exhaustive=True)}
        p=run(sources)['pages'][0]
        self.assertIsNone(p['metrics']['rate'])
        self.assertTrue(p['limits'])
        sources['crm']=src([lead(1,qualified_at='2024-04-01')],exhaustive=True)
        r=run(sources)
        self.assertEqual(r['business']['qualified'],0)
        self.assertEqual(r['business']['pending'],1)
        sources['crm']['through']='2024-02-27'
        self.assertEqual(run(sources)['sources']['crm']['status'],'partiel')

    def test_mixed_goals_conflicting_entries_and_filtered_period(self):
        r=run({'crm':src([lead(1),lead(1,url=GUIDE),dict(lead(2),entry_date='2024-01-01')],exhaustive=True),
               'analytics':src([visits(3)])})
        self.assertEqual(r['business']['leads'],1)
        self.assertEqual(r['sources']['crm']['status'],'partiel')
        self.assertIsNone(r['pages'][0]['metrics']['rate'])

    def test_two_languages_versions_and_review_evidence(self):
        pages=[page(BASE+'en?model=1'),page(BASE+'fr?model=1'),page(BASE+'en?model=2')]
        pages[0]['editorial_review']['evidence']='texte étranger au snapshot'
        pages[1]['editorial_review']['version']='v0'
        r=run({'cms':src(pages)})
        self.assertEqual(r['coverage']['total'],3)
        self.assertEqual(len(r['review_queue']),2)
        self.assertEqual(r['coverage']['reviewed'],1)

    def test_dimensioned_gsc_and_duplicate_count(self):
        class Session:
            def post(self,url,*,json,timeout):
                self.dimensions=json['dimensions']
                return self
            def raise_for_status(self):
                pass
            def json(self):
                return {'rows':[{'keys':['2024-02-15',URL],'clicks':20,'impressions':200,'position':3}]}
        client=Session()
        result=gsc_export(client,'sc-domain:exemple.test','2024-02','2024-02-29')
        self.assertEqual(client.dimensions,['date','page'])
        result['rows']*=2
        r=run({'gsc':result})
        self.assertEqual(r['business']['clicks'],20)
        self.assertEqual(r['pages'][0]['metrics']['ctr'],.1)
        self.assertTrue(r['quality'])

    def test_simpson_and_unknown_version(self):
        # Trait A : 48/60 et 1/10 ; témoin B : 9/10 et 12/60.
        pages=[]
        for i,(flag,d,n,s) in enumerate([(True,60,48,'chaud'),(True,10,1,'froid'),
                                         (False,10,9,'chaud'),(False,60,12,'froid')]):
            pages.append(dict(url=BASE+str(i),role='commercial',offer='O',audience='A',age_band='établie',
                              context='France',version='v1',measured_version='v1',traits={'prix':flag},
                              comparable=True,metrics=dict(eligible=d,qualified=n,rate=n/d,pending=0),
                              segments={s:{'eligible':d,'qualified':n}}))
        pages.append(dict(pages[1],url=BASE+'non-connue',measured_version=None))
        r=patterns(pages)[0]
        self.assertEqual(r['status'],'inversion par segment')
        self.assertEqual(len(r['exclusions']),1)
        self.assertEqual(r['groups']['present']['qualified'],49)
        self.assertIn('without_dominant',r)
        self.assertNotIn('experiment',r)

    def test_history_period_and_equivalent_window(self):
        first=run({'analytics':src([visits(12),dict(visits(8),date='2024-02-29')])})
        r=run({'analytics':{'from':'2024-03-01','through':'2024-03-27','rows':[dict(visits(15),date='2024-03-15')]}},
              first,'2024-03','2024-03-31')
        row=r['pages'][0]['comparison']['visits']
        self.assertEqual(row['equivalent']['prior'],12)
        self.assertEqual(row['equivalent']['current'],15)
        self.assertAlmostEqual(row['daily_prior'],20/29)
        self.assertEqual(last_day('2024-02').day,29)

    def test_rate_requires_cohort_and_latest_qualification_export(self):
        sources={'analytics':src([visits(18)]),'crm':src([lead(1)],exhaustive=True)}
        sources['analytics'].pop('cohort')
        sources['crm']['updated_at']='2024-02-29'
        r=run(sources)
        self.assertIsNone(r['pages'][0]['metrics']['rate'])
        self.assertEqual(r['commercial']['status'],'en attente')

    def test_assist_dates_and_grounded_coverage(self):
        rows=[lead(1,assists=[{'url':GUIDE,'date':'2024-02-15'},
                              {'url':BASE+'apres','date':'2024-02-16'}])]
        r=run({'cms':src([page(GUIDE,'guide'),page(BASE+'calme')]),'crm':src(rows,exhaustive=True)})
        by_url={p['url']:p for p in r['pages']}
        self.assertEqual(r['coverage']['total'],3)
        self.assertEqual(r['coverage']['measured'],2)
        self.assertEqual(by_url[GUIDE]['metrics']['assists'],1)
        self.assertIn('crm',by_url[GUIDE]['source_refs'])
        self.assertFalse(by_url[BASE+'calme']['measured_directly'])
        self.assertEqual(by_url[GUIDE]['kpi']['metric'],'onward_rate')

    def test_scope_domains_and_cache_revalidation(self):
        first=run({'cms':src([page(),page('https://en.exemple.test/a')])},domains=['en.exemple.test'])
        self.assertEqual(first['coverage']['total'],2)
        current=page()
        current['content'] += ' Nouveau positionnement.'
        updated=run({'cms':{'from':'2024-03-01','through':'2024-03-31','rows':[current]}},
                    first,'2024-03','2024-04-08')
        item=next(p for p in updated['pages'] if p['url']==URL)
        self.assertEqual(item['review'],'partielle')
        self.assertIn('Revalider',item['qualitative']['next_step'])

    def test_previous_attestation_is_not_a_fresh_review_for_changed_signals(self):
        doc=page()
        first=run({'cms':src([doc])})['pages'][0]
        status,key,details=review_page(doc,CONFIG,first,['baisse observée'],'2024-03')
        self.assertEqual(status,'partielle')
        self.assertIsNone(details['review_evidence'])
        self.assertEqual(key,first['review_key'])
        status,key,_=review_page(doc,CONFIG,first,[],'2024-03')
        self.assertEqual(status,'empreinte inchangée')
        doc['editorial_review']['reviewed_month']='2024-03'
        status,key,details=review_page(doc,CONFIG,first,['échantillon tournant'],'2024-03')
        self.assertEqual(status,'relue')
        self.assertEqual(key,first['review_key'])
        self.assertEqual(details['review_evidence']['reviewed_month'],'2024-03')

    def test_inputs_immutable_and_interproject_scope(self):
        original={'cms':src([page(),page('https://autre.test/offre')])}
        copied=copy.deepcopy(original)
        first=run(original)
        self.assertEqual(original,copied)
        self.assertEqual(first,run(original))
        self.assertEqual(first['coverage']['total'],1)


if __name__=='__main__':
    unittest.main()
