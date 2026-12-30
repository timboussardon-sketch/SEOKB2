from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'distribution/skills/team-performance'/'scripts'))
from analyse import analyse
from competences import CONTRACTS, evaluate
from decisions import decide
from demo import CLIENT, DOMAIN, FORM, GUIDE, STUDIO, make_inputs


class SkillViews(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        month, today = "2024-02","2024-03-12"
        inputs = make_inputs(month,"2024-02-29",today)
        cfg = {"domain":DOMAIN,"qualification_days":8,"capacity_hours":6}
        a = analyse(cfg,inputs,{},month,today)
        d = decide(cfg,inputs,a,{},month,today)
        cls.registry = {"project":CLIENT,"month":month,"asof":today,"analysis":a,"decisions":d,
                        "fingerprint":"empreinte-fictive","status":"partiel","reasons":["Démo locale."]}

    def test_ten_independent_views_are_json_and_leave_registry_untouched(self):
        original = deepcopy(self.registry)
        self.assertEqual(len(CONTRACTS),10)
        for name in CONTRACTS:
            with self.subTest(name=name):
                view = evaluate(name,self.registry)
                json.dumps(view,allow_nan=False)
                self.assertEqual(view["empreinte_registre"],self.registry["fingerprint"])
                self.assertTrue(all(view["contrat"].values()))
                self.assertIn("resultat",view)
                view["limites_edition"].append("Mutation du lecteur.")
        self.assertEqual(original,self.registry)

    def test_url_filter_keeps_budget_context_and_qualifications_separate(self):
        view = evaluate("conversion",self.registry,GUIDE)["resultat"]
        self.assertEqual(len(view["pages"]),1)
        p = view["pages"][0]
        self.assertEqual(p["kpi_du_role"]["metric"],"onward")
        self.assertEqual(p["kpi_du_role"]["value"],6)
        self.assertEqual(p["mesures"]["assists"],2)
        self.assertEqual(p["mesures"]["qualified"],0)
        plan = evaluate("priorisation",self.registry,FORM)["resultat"]
        self.assertEqual(plan["budget_portefeuille"]["capacity_hours"],6)
        self.assertTrue(plan["dossiers"])
        self.assertTrue(all(FORM in t["urls"] for t in plan["dossiers"]))

    def test_pages_version_sources_and_unknown_urls(self):
        p = evaluate("Review de page",self.registry,STUDIO)["resultat"]["pages"][0]
        self.assertTrue(p["qualitative"]["review_evidence"])
        a = evaluate("SEO GEO",self.registry,GUIDE)["resultat"]
        self.assertEqual(a["sources"]["bing"]["status"],"absent")
        self.assertTrue(a["pages"][0]["preuves"]["gsc"])
        b = evaluate("comportement",self.registry,FORM)["resultat"]["pages"][0]
        self.assertEqual(b["mesures"]["clics_par_exposition"],.5)
        self.assertIn("5 erreur",b["observation"])
        with self.assertRaisesRegex(ValueError,"URL absente"):
            evaluate("patterns",self.registry,"https://autre.test")
        with self.assertRaisesRegex(ValueError,"inconnue"):
            evaluate("finance",self.registry)
        with self.assertRaisesRegex(ValueError,"registre Performance"):
            evaluate("donnees",{})

    def test_learning_requires_both_deployment_and_measurement(self):
        reg=deepcopy(self.registry)
        t=reg["decisions"]["tickets"][0]
        t.update(state="objectif atteint",observed_version="v-test",observed_value=5,
                 deployed_on="2024-03-08",measured_on="2024-03-29",deployment_proof="recette.csv")
        self.assertFalse(evaluate("apprentissage",reg)["resultat"]["propositions"])
        t["measurement_proof"]="cohorte.json"
        lesson=evaluate("apprentissage",reg)["resultat"]["propositions"][0]
        self.assertIn(t["action"],lesson["proposition_brief"])
        self.assertEqual(lesson["preuves"],["recette.csv","cohorte.json"])
        self.assertIn("client",lesson["portee"])

    def test_empty_registry_retains_actionable_failure_contract(self):
        r={"month":"2024-02","analysis":{"pages":[]},"decisions":{}}
        for name in CONTRACTS:
            result=evaluate(name,r)
            self.assertTrue(result["contrat"]["en_cas_d_echec"])
        self.assertIn("Aucun trait",evaluate("patterns",r)["resultat"]["conclusion"])


if __name__ == "__main__":
    unittest.main()
