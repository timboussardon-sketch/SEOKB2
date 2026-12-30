"""Régressions d'une clôture couvrant les pages actives et les anciennes URL."""
import csv
from copy import deepcopy
from datetime import datetime
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'distribution/skills/team-performance'/"scripts"))
from analyse import analyse
from decisions import decide, render
from engine import review_status

BASE="https://test.example/"
MONTH="2024-05"
AT="2024-06-11"
CFG={"domain":"test.example","qualification_days":10,"expected_sources":["gsc","analytics","crm"]}
URLS=[BASE+str(i) for i in range(5)]
SECTIONS=["Résultat business","Ce qui explique le mois","Décisions à prendre","Revue par page et par groupe","Prochain mois","Apprentissages"]


def source(rows):
    return {"from":MONTH+"-01","through":MONTH+"-31","rows":rows}


def inputs():
    raw={"sources":{"gsc":source([{"url":u,"date":"2024-05-01","clicks":10+i,"impressions":100+i} for i,u in enumerate(URLS)]),
                    "cms":source([{"url":u,"title":f"Service {i}","date":"2024-05-10","content":"Texte du service",
                                   "version":"v1","status":200} for i,u in enumerate(URLS[:4])]),
                    "sitemap":source([{"url":u} for u in URLS[:4]]),
                    "behavior":source([{"url":URLS[0],"date":"2024-05-03","pageviews":50}])},
         "portfolio_comparison":{"reference":"2024-04-01 au 15","periode":"2024-05-01 au 15","pages":[
             {"url":u,"before":20,"after":20+delta,"delta":delta,"statut":"comparable"} for u,delta in zip(URLS,[-8,-7,-5,1,0])]},
         "business_summary":{"periode":"mai", "mesures":[dict(indicateur="Demandes reçues",valeur=3,unite="demandes",
                                                                     perimetre="formulaire",preuve="/Users/prive/archives/formulaire.json",limite="Une seule source.")]},
         "change_reviews":[{"action":"Corriger le formulaire","reference":"v0","version":"v1","objectif":"Recevoir les demandes",
                            "fenetre":"mai", "resultat":"Trois réceptions établies","decision":"Maintenir","preuve":"preuves/form.json"}],
         "findings":[{"key":"mauvaise-canonique","urls":[URLS[1]],"title":"Retirer une redirection du sitemap","fact":"Redirection déclarée",
                      "action":"Réparer le sitemap","proof":"preuve sitemap","kind":"optimisation","hours":0.5,"confirmed":True}]}
    return raw


def run(raw):
    a=analyse(CFG,raw,{},MONTH,AT)
    d=decide(CFG,raw,a,{},MONTH,AT)
    return a,d


class PortfolioTest(unittest.TestCase):
    def test_four_dimensions_and_active_history(self):
        a,d=run(inputs())
        p=a["pages"][0]
        self.assertEqual(set(p["dimensions"]),{"seo","parcours","commercial","contenu"})
        self.assertIn("50 vues",p["dimensions"]["parcours"][0]["fact"])
        self.assertIn("Service 0",p["dimensions"]["contenu"][0]["fact"])
        self.assertEqual(p["dimensions"]["commercial"],[])
        self.assertTrue(p["dimensions"]["seo"][0]["evidence"])
        self.assertEqual(p["verdict"],"recul d’acquisition")
        self.assertEqual(a["coverage"]["by_scope"]["portefeuille actif"]["total"],4)
        self.assertEqual(a["coverage"]["by_scope"]["historique ou hors inventaire actif"]["total"],1)
        groups={g["id"]:g for g in d["transversal_groups"]}
        self.assertEqual(set(groups["qualification"]["urls"]),set(URLS[:4]))
        self.assertEqual(groups["sitemap"]["owner"],"Technique")
        self.assertTrue(set(groups["sitemap"]["ticket_ids"]).isdisjoint(d["arbitrages"]))
        self.assertEqual(len(groups["qualification"]["ticket_ids"]),1)

    def test_priorities_need_full_reading_and_trace(self):
        raw=inputs()
        a,_=run(raw)
        loss=[p for p in a["pages"] if any(r.startswith("perte ") for r in p["priority_reasons"])]
        self.assertEqual([p["url"] for p in loss],URLS[:3])
        self.assertTrue(all(p["priority_review_pending"] for p in loss))
        note=dict(version="v1",reviewed_month=MONTH,reviewer="Consultant",evidence="Texte du service",assessment="Promesse et appel examinés.")
        raw["sources"]["cms"]["rows"][0]["editorial_review"]=note
        a,_=run(raw)
        self.assertEqual(a["pages"][0]["review_level"],"lecture partielle")
        note["review_scope"]="complete"
        a,_=run(raw)
        self.assertEqual(a["pages"][0]["review_level"],"lecture complète")
        self.assertFalse(a["pages"][0]["priority_review_pending"])
        self.assertNotEqual(review_status(CFG,a,MONTH,datetime.fromisoformat(AT),True,{})[0],"finalisé")
        single=analyse(CFG,raw,{},MONTH,AT,only_url=URLS[0])
        self.assertEqual(single["pages"][0]["priority_reasons"],a["pages"][0]["priority_reasons"])

    def test_business_confusion_and_crm_overrides_reopen_completion(self):
        raw=inputs()
        raw["business_summary"]["mesures"][0].update(indicateur="Demandes qualifiées", preuve="PageClic")
        raw["page_observations"]=[{"url":URLS[0],"dimension":"commercial","fact":"4 ventes qualifiées",
                                   "evidence":"GSC", "source_kind":"acquisition"}]
        a,_=run(raw)
        self.assertIsNone(a["business_summary"]["mesures"][0]["valeur"])
        self.assertFalse(a["pages"][0]["dimensions"]["commercial"])
        self.assertTrue(any("business" in b for b in a["validation_blockers"]))
        raw["page_observations"]=[{"url":URLS[0],"dimension":"commercial","fact":"Absence de rapprochement",
                                   "action":"Rapprocher les visiteurs éligibles et la cohorte d’entrée CRM.","evidence":"note du consultant"}]
        a,_=run(raw)
        self.assertTrue(any("masquerait" in b for b in a["validation_blockers"]))

    def test_missing_days_only_align_partial_months(self):
        from portefeuille import aligned_comparison
        prev={"month":"2024-05","pages":[{"url":URLS[0],"daily":{"clicks":{"2024-05-30":1,"2024-05-31":7}}}],
              "sources":{"gsc":{"status":"complet","effective_from":"2024-05-01","effective_through":"2024-05-31"}}}
        june={"month":"2024-06","pages":[{"url":URLS[0]}],"sources":{"gsc":{"status":"complet","effective_from":"2024-06-01","effective_through":"2024-06-30"}}}
        rows=[{"url":URLS[0],"date":"2024-06-30","clicks":2}]
        full=aligned_comparison(prev,june,rows)
        self.assertEqual(full["comparable"]["before"],8)
        self.assertEqual(full["comparable"]["net"],-6)
        june["sources"]["gsc"].update(status="partiel",effective_through="2024-06-15")
        partial=aligned_comparison(prev,june,rows)
        self.assertEqual(partial["comparable"]["urls"],0)
        self.assertIn("2024-05-15",partial["reference"])

    def test_last_dated_sitemap_and_inactive_history(self):
        raw=inputs()
        raw["sources"]["sitemap"]["rows"]=[{"url":URLS[0],"date":"2024-05-02"},
             {"url":URLS[1],"date":"2024-05-12"},{"url":URLS[2],"date":"2024-05-12"}]
        raw["sources"]["cms"]["rows"][2]["status"]=404
        raw["portfolio_comparison"]={"pages":[]}
        raw["sources"]["gsc"]["rows"]=[]
        a,_=run(raw)
        scopes={p["url"]:p["inventory_scope"] for p in a["pages"]}
        self.assertEqual(a["inventory_source"]["date"],"2024-05-12")
        self.assertEqual(scopes[URLS[1]],"portefeuille actif")
        self.assertIn("erreur",scopes[URLS[2]])
        old=next(p for p in a["pages"] if p["url"]==URLS[0])
        self.assertIn("historique",old["inventory_scope"])
        self.assertFalse(old["priority_review_pending"])

    def test_one_group_for_113_paraphrases_and_observations_can_be_valid(self):
        raw=inputs()
        urls=[BASE+"produit-"+str(i) for i in range(113)]
        raw["sources"]["sitemap"]["rows"]=[{"url":u} for u in urls]
        raw["sources"]["gsc"]["rows"]=[{"url":u,"date":"2024-05-15","clicks":i,"impressions":200+i} for i,u in enumerate(urls)]
        raw["page_observations"]=[{"url":u,"dimension":"commercial","fact":"Vérifier l’origine du formulaire.","evidence":"formulaires",
                              "action":("Relier les prospects au CRM." if i%2 else "Rapprocher les demandes de la cohorte commerciale.")} for i,u in enumerate(urls)]
        a,d=run(raw)
        group=next(g for g in a["shared_page_actions"] if g["id"]=="qualification")
        self.assertEqual(len(group["urls"]),113)
        self.assertTrue(any("113 URL" in v for v in d["duplicate_alerts"]))
        self.assertEqual(len([g for g in d["transversal_groups"] if g["id"]=="qualification"]),1)
        del raw["page_observations"]
        a,d=run(raw)
        self.assertFalse(any("Aucune intervention" in g["title"] for g in a["shared_page_actions"]))
        self.assertEqual(len({p["dimensions"]["seo"][0]["fact"] for p in a["pages"] if p["url"] in urls}),113)

    def test_cached_reading_only_satisfies_a_stable_priority(self):
        from portefeuille import enrich
        raw=inputs()
        a,_=run(raw)
        p=a["pages"][0]
        a["pages"]=[p]
        cfg={**CFG,"priority_urls":[p["url"]]}
        p["review"]="empreinte inchangée"
        p["review_reasons"]=[]
        p["qualitative"]={"review_evidence":{"review_scope":"complete","reviewed_month":"2024-04","reviewer":"Consultant","version":p["version"]}}
        p["priority_reasons"]=["page prioritaire du projet"]
        before={"pages":[deepcopy(p)]}
        raw["portfolio_comparison"]={"pages":[{"url":p["url"],"before":2,"after":2,"delta":0}]}
        enrich(a,raw,{},cfg,before)
        self.assertTrue(p["reuse_valid"])
        self.assertFalse(p["priority_review_pending"])
        raw["portfolio_comparison"]["pages"][0].update(after=1,delta=-1)
        enrich(a,raw,{},cfg,before)
        self.assertFalse(p["reuse_valid"])
        self.assertTrue(p["priority_review_pending"])

    def test_three_views_and_distinct_tasks(self):
        from decisions import consultant_text
        self.assertEqual(consultant_text("[Relevé](http://localhost:8123/fiche) · [Plan](plan.md)"), "Relevé · [Plan](plan.md)")
        for source in ("http://127.0.0.1:8000/", "http://[::1]/consultant", "file:///Users/client/dossier", "nom@example.test"):
            self.assertNotIn(source, consultant_text("Preuve " + source))
        raw=inputs()
        a,d=run(raw)
        reg={"project":"banctest","month":MONTH,"asof":AT,"status":"partiel","analysis":a,"decisions":d}
        with tempfile.TemporaryDirectory() as folder:
            render(reg,folder)
            out=Path(folder)
            for name in ("decisions.md","plan.md"):
                text=(out/name).read_text(encoding="utf-8")
                rubriques=[l[3:] for l in text.splitlines() if l.startswith("## ")]
                self.assertEqual(sorted(rubriques),sorted(SECTIONS))
                self.assertEqual(rubriques[0],"Revue par page et par groupe" if name=="decisions.md" else "Prochain mois")
            text=(out/"decisions.md").read_text(encoding="utf-8")
            self.assertNotIn("/Users/prive",text)
            self.assertNotIn("Trois réceptions établies",text)
            self.assertIn("Trois réceptions établies",(out/"annexe-interne.md").read_text(encoding="utf-8"))
            self.assertIn("(annexe-interne.md)",text)
            self.assertIn("formulaire.json",(out/"revue.md").read_text(encoding="utf-8"))
            with (out/"pages.csv").open(encoding="utf-8-sig") as fp:
                rows=list(csv.DictReader(fp))
            self.assertEqual(len(rows),5)
            self.assertIn("recul",rows[0]["Verdict"])
            self.assertNotIn("CRM",rows[0]["Suite"])
            self.assertIn("qualification",rows[0]["Groupe"])
            self.assertIn("50 vues",rows[0]["Parcours"])
            self.assertTrue(rows[0]["Motif de priorité"])
