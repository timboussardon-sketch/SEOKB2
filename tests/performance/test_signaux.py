"""Cohortes hors CRM aux points d'entrée de la revue, des compétences et du rendu."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'distribution/skills/team-performance'/"scripts"))
from analyse import analyse
from competences import evaluate
from decisions import decide, render


CFG={"domain":"banc.example","intent_lexicon":{"locale":["près"],"achat":["tarif"]}}
URLS=["https://banc.example/"+p for p in ("guide-a","guide-b","offre","archive")]
MONTH="2024-04"
NOW="2024-05-05"


def source(rows):
    return {"from":MONTH+"-01","through":MONTH+"-30","rows":rows}


def inputs():
    cms=source([{"url":u,"version":"v1","date":"2024-04-15","title":"Comment choisir ?" if i==0 else "Les délais",
                 "role":"guide" if i<2 else "commercial" if i==2 else "inconnu","status":200,"content":"Texte daté",
                 "offer":"service","audience":"entreprises"} for i,u in enumerate(URLS)])
    gsc=source([{"url":u,"date":"2024-04-10","clicks":n,"impressions":100,"position":8} for u,n in zip(URLS,[3,8,10,5])])
    gsc["breakdowns"]={"requetes":{"dimensions":["page","query"],"debut":gsc["from"],"fin":gsc["through"],"rows":[
        {"keys":[URLS[0],"tarif près du port"],"clicks":2,"impressions":30},
        {"keys":[URLS[1],"modes de livraison"],"clicks":6,"impressions":90}]}}
    return {"sources":{"cms":cms,"gsc":gsc,
                       "analytics":source([{"url":u,"date":"2024-04-10","visits":20,"onward":i}
                                           for i,u in enumerate(URLS)])}}


class SignalTest(unittest.TestCase):
    def review(self,raw):
        analysis=analyse(CFG,raw,{},MONTH,NOW)
        return {"project":"essai","month":MONTH,"asof":NOW,"status":"partiel","analysis":analysis,
                "decisions":decide(CFG,raw,analysis,{},MONTH,NOW)}

    def test_measured_cohorts_across_four_dimensions_without_crm(self):
        reg=self.review(inputs()); a=reg["analysis"]
        self.assertIsNone(a["business"]["qualified"])
        signals=evaluate("patterns",reg,URLS[0])["resultat"]["cohortes"]
        self.assertEqual({s.get("dimension") for s in signals},{"acquisition","intention","parcours","contenu"})
        self.assertTrue(all(set(s["cohort_urls"])==set(URLS[:2]) for s in signals))
        for s in signals:
            self.assertEqual(s["status"],"signal exploratoire")
            self.assertEqual(s["population"]["admissibles"],2)
            self.assertTrue(s["periode"] and s["alternative"] and s["next_test"] and s["preuves"])
        intent=next(s for s in signals if "locale" in s["trait"])
        self.assertEqual(intent["groups"]["numérateur"],30)
        self.assertEqual(intent["groups"]["dénominateur"],120)
        self.assertEqual(intent["counterexamples"],[URLS[1]])
        self.assertFalse(evaluate("patterns",reg,URLS[2])["resultat"]["cohortes"])
        lessons=evaluate("apprentissage",reg)["resultat"]
        self.assertFalse(lessons["propositions"])
        self.assertEqual(len(lessons["signaux"]),5)
        with tempfile.TemporaryDirectory() as folder:
            render(reg,folder)
            for filename in ("plan.md","decisions.md"):
                body=(Path(folder)/filename).read_text(encoding="utf-8").split("## Apprentissages")[1]
                for word in ("Requêtes visibles","Titre formulé", "Clics et impressions","Passages vers"):
                    if filename=="plan.md":
                        self.assertIn(word,body)
                if filename=="decisions.md":
                    for heading in ("Acquisition","Intention","Parcours","Contenu"):
                        self.assertIn(heading,body)

    def test_unknown_captured_dates_or_missing_denominator_limit_conclusions(self):
        raw=inputs()
        raw["sources"]["cms"]["rows"][1]["date"]="2024-04-16"
        del raw["sources"]["analytics"]
        raw["sources"]["behavior"]=source([{"url":u,"date":"2024-04-12","pageviews":8} for u in URLS[:2]])
        raw["sources"]["gsc"]["breakdowns"]["requetes"]["fin"]="2024-04-29"
        reg=self.review(raw)
        sig=evaluate("patterns",reg,URLS[0])["resultat"]["cohortes"]
        self.assertFalse({"intention","contenu"} & {p["dimension"] for p in sig})
        flow=next(s for s in sig if s["dimension"]=="parcours")
        self.assertEqual(flow["status"],"indécidable")
        self.assertEqual(flow["groups"]["vues"],16)
        self.assertIn(URLS[3],reg["analysis"]["pattern_limits"]["url_hors_cohortes_de_role"])

    def test_comparable_losses_include_counterexample_and_neutral(self):
        raw=inputs()
        raw["sources"]["cms"]["rows"][2]["role"]="guide"
        raw["portfolio_comparison"]={"periode":"avril entier","reference":"mars entier","pages":[
            {"url":u,"before":n,"after":v,"delta":v-n} for u,n,v in zip(URLS,[3,8,10],[1,9,10])]}
        sig=next(s for s in self.review(raw)["analysis"]["patterns"] if s.get("dimension")=="acquisition")
        self.assertEqual(sig["groups"]["stables"],1)
        self.assertEqual(sig["groups"]["variation médiane"],0)
        self.assertEqual(set(sig["counterexamples"]),set(URLS[1:3]))
