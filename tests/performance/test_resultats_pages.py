"""Le bilan commence par les résultats comparables et suit les objectifs propres aux pages."""
import csv
from pathlib import Path
import tempfile
import unittest

from test_decisions import cycle, finding, FEB
from comparaison import comparer_portefeuille
from decisions import render
from resultats_pages import build_results, import_role_results, role_result


class ResultatsPagesTest(unittest.TestCase):
    def test_sourced_role_results_scopes_dates_and_zeros(self):
        u="https://atelier.test/demander"
        entry=dict(url=u,role="Demande",metric="Dossiers reçus",unit="dossiers",value=1,status="Notifications observées",
                   source="Boîte de réception",scope="Tous canaux",evidence="preuves/receptions.csv",
                   through="2024-05-31",baseline={"value":2,"from":"2024-04-01","through":"2024-04-30",
                   "source":"Boîte de réception","scope":"Tous canaux"},comparable=True,target=2)
        entry["from"]="2024-05-01"
        def imported(row,invalid=()):
            a={"month":"2024-05","asof":"2024-06-01","pages":[{"url":u}]}
            import_role_results(a,{"page_role_results":[row],"invalid_evidence":invalid})
            return a
        a=imported(entry)
        role=build_results(a)[u]["kpi"]
        self.assertIn("2 → 1 dossier",role["reading"])
        self.assertIn("Tous canaux",role["reading"])
        self.assertEqual(role["status"],"Cible non atteinte")
        plan=cycle({},a=a)
        proposed=next(t for t in plan["tickets"] if t["key"].startswith("objectif-role-"))
        self.assertEqual(proposed["urls"],[u])
        self.assertEqual(proposed["followup_kpi"],entry["metric"])
        self.assertIn(proposed["id"],plan["arbitrages"])
        self.assertIsNone(proposed["accepted_on"])
        self.assertFalse(cycle({},a=imported(dict(entry,value=2)))["tickets"])
        for altered in (dict(scope="Une autre cohorte"),{"from":"2024-05-26"}):
            r=build_results(imported(dict(entry,value=0,**altered)))[u]["kpi"]
            self.assertEqual(r["value"],0)
            self.assertNotIn("→",r["reading"])
        self.assertEqual(build_results(imported(dict(entry,value=None)))[u]["kpi"]["status"],"Non mesuré")
        self.assertTrue(imported(entry,[entry["evidence"]])["validation_blockers"])
        self.assertTrue(imported(dict(entry,through="2024-06-01"))["validation_blockers"])

    def test_comparable_windows_role_and_result_to_roadmap(self):
        urls=["https://atelier.test/"+str(n) for n in range(7)]
        old={u:{"clicks":v} for u,v in zip(urls,[4,8,3,0])}
        now={u:{"clicks":v} for u,v in zip([*urls[:3],urls[4]],[8,0,3,0])}
        comparison=comparer_portefeuille(old,now,urls[:6])
        comparison.update(reference="1–15 janvier",periode="1–15 février")
        pages=[dict(url=u,role="guide",status="200",version="v1",metrics={},verdict="observation",next_check="Revoir les passages.",
                    goal={},limits=[],kpi={"metric":"onward_rate","value":None}) for u in urls]
        pages[0].update(goal={"metric":"onward_rate","target":.2},metrics={"onward_rate":.25,"onward":2})
        pages[1].update(role="commercial",goal={"metric":"rate","target":.05},
                        kpi={"metric":"rate","value":.01},metrics={"rate":.01})
        pages[2].update(role="formulaire",metrics={"completion_rate":0},
                        kpi={"metric":"completion_rate","value":0})
        a={"pages":pages,"portfolio_comparison":comparison}
        f=finding("parcours",urls=[urls[1]],fact="Une étape manque dans le formulaire.",
                  followup_kpi="Part des formulaires terminés",correction_condition="Corriger si le contrôle échoue sur mobile.")
        d=cycle({"findings":[f]},a=a)
        with tempfile.TemporaryDirectory() as folder:
            render(dict(project="atelier",month=FEB,asof="2024-02-29",status="partiel",analysis=a,decisions=d),folder)
            root=Path(folder)
            report=(root/"decisions.md").read_text(encoding="utf-8")
            first,roadmap=report.split("## Décisions à prendre")
            self.assertIn("## Revue par page et par groupe",first)
            for detail in ["1–15 janvier → 1–15 février","3 URL comparables","1 en hausse (+4 clics)","1 en baisse (-8 clics)",
                           "1 sans variation","3 URL non comparables","hors du périmètre","4 → 8","+4","8 → 0","-8",
                           "0 → —","— → 0","25 %","cible atteinte","cible non atteinte","Travail 1"]:
                self.assertIn(detail,first)
            self.assertNotIn("rétablir".capitalize(),first)
            for text in (roadmap,(root/"plan.md").read_text(encoding="utf-8")):
                for detail in ("Périmètre",urls[1],"Référence","8 → 0","Part des formulaires terminés",
                               "2024-03-20","Corriger si le contrôle échoue sur mobile."):
                    self.assertIn(detail,text)
            with (root/"pages.csv").open(encoding="utf-8-sig") as file:
                data={r["URL"]:r for r in csv.DictReader(file)}
            self.assertEqual(data[urls[1]]["Écart en clics"],"-8")
            self.assertEqual(data[urls[4]]["Clics M−1"],"")
            self.assertEqual(data[urls[4]]["Clics M"],"0")
            self.assertEqual(data[urls[6]]["Situation acquisition"],"Hors comparaison")
            self.assertEqual(data[urls[2]]["Statut de l’objectif"],"Mesuré, sans cible")

    def test_no_reference_unknown_role_and_non_commercial_path(self):
        u="https://atelier.test/"
        p=dict(url=u,role="inconnu",metrics={"clicks":0},kpi={"metric":"rate","value":None,"origin":"reconstruit selon le rôle"})
        r=build_results({"pages":[p]})[u]
        self.assertIsNone(r["old"])
        self.assertEqual(r["new"],0)
        self.assertIsNone(r["delta"])
        self.assertEqual(r["kpi"]["status"],"Indéterminé")
        p.update(role="orientation",metrics={"onward":4})
        self.assertIn("4 passages",role_result(p)["reading"])
        p.update(role="formulaire",goal={"metric":"errors","direction":"max","target":0},metrics={"errors":0})
        self.assertEqual(role_result(p)["status"],"Cible atteinte")
        p["limits"]=["Collecte interrompue"]
        self.assertEqual(role_result(p)["status"],"Atteinte à vérifier")

    def test_fixed_comparison_keeps_addresses_outside_monthly_inventory(self):
        u,v="https://atelier.test/","https://atelier.test/archive"
        comparison=comparer_portefeuille({v:{"clicks":3}},{u:{"clicks":0}},[u,v])
        a={"pages":[dict(url=u,role="guide",metrics={"pageviews":8,"cta_clicks":0})],"portfolio_comparison":comparison}
        d=cycle({},a=a)
        with tempfile.TemporaryDirectory() as folder:
            render(dict(project="atelier",month=FEB,asof="2024-02-29",status="partiel",analysis=a,decisions=d),folder)
            root=Path(folder)
            first=(root/"decisions.md").read_text(encoding="utf-8").split("## Décisions à prendre")[0]
            self.assertIn("8 vues de page",first)
            self.assertIn("0 clics sur l’appel à l’action",first)
            with (root/"pages.csv").open(encoding="utf-8-sig") as f:
                data={r["URL"]:r for r in csv.DictReader(f)}
            self.assertEqual(data[v]["Périmètre"],"comparaison fournie uniquement")
            self.assertEqual(data[v]["Clics M"],"")
