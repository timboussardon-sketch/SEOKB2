"""Décisions mensuelles indépendantes de toute source client."""
import csv
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'distribution/skills/team-performance' / "scripts"))
from decisions import decide, render, validate_decisions


URL = "https://demo.invalid/devis"
FEB = "2024-02"
MAR = "2024-03"


def finding(key="formulaire", **extra):
    return dict({"key": key, "urls": [URL], "title": "Finaliser le devis", "confirmed": True,
                 "component": "formulaire", "kind": "incident", "fact": "Cinq erreurs sur cinq essais.",
                 "proof": "recette.csv", "action": "Restaurer la confirmation sur mobile.",
                 "expected_version": "v2", "objective": {"metric": "confirmations", "baseline": 0, "target": 5, "direction": "min"},
                 "acceptance": "5 confirmations sur 5 essais.", "next_check": "2024-03-20", "hours": 2}, **extra)


def analysis(version="v2"):
    return {"pages": [{"url": URL, "version": version, "role": "formulaire", "status": "200", "metrics": {"visits": 30},
                       "limits": [], "verdict": "incident", "sources": ["cms"], "next_check": "Recette mobile."}]}


def cycle(inputs=None, a=None, prev=None, month=FEB, now="2024-02-29", config=None):
    return decide(config or {}, {"verified_evidence": ["journal.json"], **(inputs or {})}, a or analysis(), prev or {}, month, now)


def event(t, typ, day, **kwargs):
    return dict({"type": typ, "id": t["id"], "scope": t["scope"], "date": day, "evidence": "journal.json"}, **kwargs)


class DecisionsTest(unittest.TestCase):
    def setUp(self):
        self.first = cycle({"findings": [finding()]})
        self.t = self.first["tickets"][0]
        self.accept = event(self.t, "accepted", "2024-03-01")
        self.deploy = event(self.t, "deployed", "2024-03-02", version="v2")
        self.measure = event(self.t, "measured", "2024-03-20", version="v2", value=5, comparable=True)

    def later(self, events, **options):
        return cycle({"events": events}, prev={"decisions": self.first}, month=MAR, now="2024-03-31", **options)

    def test_proof_required(self):
        with self.assertRaises(ValueError):
            cycle({"findings": [finding(proof=None)]})

    def test_shared_component_40_urls_and_unconfirmed_not_merged(self):
        rows = [finding(urls=[URL + str(i)], proof=f"tech-{i}.json") for i in range(40)]
        results = cycle({"findings": rows})
        self.assertEqual(len(results["tickets"]), 1)
        self.assertEqual(len(results["tickets"][0]["urls"]), 40)
        self.assertEqual(len(results["tickets"][0]["proof"]), 40)
        for r in rows:
            r.update(confirmed=False)
        self.assertEqual(len(cycle({"findings": rows})["tickets"]), 40)

    def test_accepted_absent_signal_and_wrong_version(self):
        result = self.later([self.accept])["tickets"][0]
        self.assertEqual(result["state"], "accepté, publication à vérifier")
        self.assertEqual(result["observation"], "non recontrôlé")
        result = self.later([self.accept, self.deploy], a=analysis("v7"))["tickets"][0]
        self.assertEqual(result["state"], "version à réconcilier")
        self.assertEqual(result["deployed_on"], "2024-03-02")
        self.assertEqual(self.later([self.deploy])["tickets"][0]["state"], "déploiement hors accord")

    def test_scope_change_invalidates_acceptance_but_keeps_evidence(self):
        result = cycle({"_previous_tickets": self.first["tickets"], "findings": [finding(action="Changer les champs aussi.")],
                        "events": [self.accept]}, month=MAR, now="2024-03-20")
        self.assertEqual(result["tickets"][0]["state"], "proposé")
        self.assertNotEqual(result["tickets"][0]["scope"], self.t["scope"])
        self.assertTrue(result["warnings"])
        self.assertEqual(len(result["tickets"][0]["events"]), 1)

    def test_same_cycle_revision_keeps_delivered_ticket(self):
        result = cycle({"_previous_tickets": self.first["tickets"]})
        self.assertEqual(result["tickets"][0]["scope"], self.t["scope"])
        self.assertEqual(len(result["tickets"][0]["history"]), 1)

    def test_in_progress_measure_unrelated_uncertain_regression_and_result(self):
        tests = [
            (dict(self.measure, value=5), "objectif atteint"),
            (dict(self.measure, value=3), "objectif manqué"),
            (dict(self.measure, confounders=["Modification CRM"]), "bilan indécidable"),
            (dict(self.measure, comparable=False), "bilan indécidable"),
            (dict(self.measure, metric="clics"), "bilan indécidable"),
            (dict(self.measure, date="2024-03-10"), "bilan indécidable"),
            (dict(self.measure, guardrail_breached=True), "régression observée"),
        ]
        for evidence, state in tests:
            with self.subTest(state=state, evidence=evidence):
                self.assertEqual(self.later([self.accept, self.deploy, evidence])["tickets"][0]["state"], state)
        observed = cycle({"events": [self.accept, self.deploy, self.measure]}, prev={"decisions": self.first},
                         month=MAR, now="2024-03-11")["tickets"][0]
        self.assertEqual(observed["state"], "test en cours")
        self.assertIsNone(observed["observed_value"])
        regression = cycle({"events": [self.accept, self.deploy, dict(self.measure, date="2024-03-09", guardrail_breached=True)]},
                           prev={"decisions": self.first}, month=MAR, now="2024-03-11")
        self.assertEqual(regression["tickets"][0]["state"], "régression observée")

    def test_defer_and_resume_same_id(self):
        e = event(self.t, "deferred", "2024-03-03", until="2024-05")
        r = self.later([e, e])
        self.assertEqual(len(r["tickets"][0]["events"]), 1)
        self.assertEqual(len(r["plan"]["rows"]), 0)
        result = cycle(prev={"decisions": r}, month="2024-04", now="2024-04-30")
        self.assertEqual(result["plan"]["rows"][0]["id"], self.t["id"])
        self.assertIn("Échéance du report", result["plan"]["rows"][0]["reason"])

    def test_same_day_events_keep_chronology_and_source_order(self):
        later = dict(self.accept, type="deferred", until="2024-06")
        self.assertEqual(self.later([self.accept, later])["tickets"][0]["state"], "reporté")
        self.assertEqual(self.later([later, self.accept])["tickets"][0]["state"], "accepté, publication à vérifier")
        self.assertEqual(self.later([dict(later, at="2024-03-01T15:00:00+01:00"),
                                     dict(self.accept, at="2024-03-01T09:00:00+01:00")])["tickets"][0]["state"], "reporté")
        self.assertEqual(self.later([dict(self.deploy, date=self.accept["date"]), self.accept])["tickets"][0]["state"], "déploiement hors accord")

    def test_invalid_and_unverified_evidence_does_not_attest_online_version(self):
        accepted = dict(self.accept, evidence="accord personnel reçu")
        initial = self.later([accepted, self.deploy, self.measure])
        disputed = cycle({"events":[], "verified_evidence":[], "_previous_tickets": initial["tickets"]},
                         month=MAR, now="2024-03-31")
        self.assertIsNone(disputed["tickets"][0]["deployed_on"])
        self.assertTrue(disputed["warnings"])
        refused = cycle({"events":[], "invalid_evidence":["accord personnel reçu"], "_previous_tickets": initial["tickets"]},
                        month=MAR, now="2024-03-31")
        self.assertEqual(refused["tickets"][0]["state"], "déploiement hors accord")
        self.assertEqual(len(refused["tickets"][0]["events"]), 3)

    def test_comparable_deployment_refs_and_unmeasured_effect(self):
        first = cycle({"findings":[finding(next_check=None, objective={})]})
        t = first["tickets"][0]
        accept = event(t, "accepted", "2024-03-01")
        deploy = event(t, "deployed", "2024-03-02", version="v2", version_kind="netlify_deploy_id")
        for page_kind, page_version, maintenance, state in [
            ("html_sha256", "aaa", "maintien actuel à vérifier", "déploiement vérifié · effet non mesuré"),
            (None, "aaa", "maintien actuel à vérifier", "déploiement vérifié · effet non mesuré"),
            ("html_sha256", "v2", "maintien actuel à vérifier", "déploiement vérifié · effet non mesuré"),
            ("netlify_deploy_id", "v2", "même version observée", "déploiement vérifié · effet non mesuré"),
            ("netlify_deploy_id", "v3", "version différente de même type", "version à réconcilier")
        ]:
            with self.subTest(page_kind=page_kind, page_version=page_version):
                a=analysis(page_version)
                a["pages"][0]["version_kind"]=page_kind
                inputs={"events":[accept,deploy],"engagements_strategiques":[dict(id="S1", action="Formulaire",
                        critere="Recette", source="Plan", version="1", validation="2024-02-01", ticket=t["id"], scope=t["scope"])]}
                result=cycle(inputs, a=a, prev={"decisions":first}, month=MAR, now="2024-03-31")
                ticket=result["tickets"][0]
                self.assertEqual(ticket["state"], state)
                self.assertEqual(ticket["current_version_status"], maintenance)
                self.assertEqual(ticket["deployment_proof"], deploy["evidence"])
                self.assertEqual(result["strategie"][0]["maintien"], maintenance)
                if state.startswith("déploiement vérifié"):
                    self.assertFalse(result["plan"]["rows"])
                    self.assertEqual(result["strategie"][0]["execution"], "Déploiement vérifié")
                    self.assertEqual(result["strategie"][0]["resultat"], "Non mesuré")
                with tempfile.TemporaryDirectory() as tmp:
                    render(dict(month=MAR,analysis=a,decisions=result),tmp)
                    summary=(Path(tmp)/"decisions.md").read_text(encoding="utf-8")
                    self.assertNotIn(maintenance,summary)
                    detail=(Path(tmp)/"annexe-interne.md").read_text(encoding="utf-8")
                    self.assertIn(maintenance,detail)
                    self.assertIn(state,detail)

    def test_observation_without_retroactive_objective(self):
        first=cycle({"findings":[finding(next_check=None,objective={})]})
        t=first["tickets"][0]
        events=[event(t,"accepted","2024-03-01"), event(t,"deployed","2024-03-02",version="v2"),
                event(t,"measured","2024-03-10",version="v2",comparable=True,value=3)]
        def assess_now():
            return cycle({"events":events},prev={"decisions":first},month=MAR,now="2024-03-11")["tickets"][0]
        self.assertEqual(assess_now()["state"],"mesure observée sans objectif")
        events[-1]["comparable"]=False
        self.assertEqual(assess_now()["state"],"déploiement vérifié · effet non mesuré")
        events[-1]["guardrail_breached"]=True
        self.assertEqual(assess_now()["state"],"régression observée")

    def test_budget_overrun_reserves_dependencies_and_unknown_capacity(self):
        rows = [finding(), finding("b", kind="optimisation", hours=2), finding("c", kind="experience", hours=1, dependencies=["b"])]
        first = cycle({"findings": rows})
        known = {t["key"]: t for t in first["tickets"]}
        result = cycle({"findings": rows, "events": [event(known["b"], "accepted", "2024-03-01")]},
                       prev={"decisions": first}, month=MAR, now="2024-03-31", config={"capacity_hours": 3, "reserved_hours": 1})
        self.assertEqual(result["plan"]["booked_hours"], 5)
        self.assertEqual(result["plan"]["committed_hours"], 2)
        self.assertEqual(result["plan"]["overrun_hours"], 2)
        self.assertEqual(len(result["plan"]["deferred"]), 1)
        self.assertEqual(len(first["plan"]["scenarios"]), 2)
        self.assertFalse(cycle()["tickets"])

    def test_new_month_and_rendered_views_use_current_fact_and_cost(self):
        result = self.later([self.accept, self.deploy, dict(self.measure, value=3)])
        reg = {"month":MAR, "project":"projet-demo", "asof":"2024-03-31", "status":"partiel",
               "reasons":["Qualification à reprendre"], "analysis":analysis(), "decisions":result}
        with tempfile.TemporaryDirectory() as folder:
            render(reg, folder)
            root = Path(folder)
            with (root / "pages.csv").open(encoding="utf-8-sig") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(rows[0]["URL"], URL)
            self.assertIn(self.t["id"], rows[0]["Dossiers"])
            summary = (root / "decisions.md").read_text(encoding="utf-8")
            detail=(root/"annexe-interne.md").read_text(encoding="utf-8")
            self.assertIn("confirmations",detail)
            self.assertEqual(result["tickets"][0]["observed_value"],3)
            self.assertIn("Contrôle à chiffrer",summary)
            self.assertIn("Qualification à reprendre",detail)
            self.assertNotIn("Qualification à reprendre",summary)
            self.assertIn("À reprogrammer", (root / "plan.md").read_text(encoding="utf-8"))
            self.assertTrue((root / "dossiers" / (self.t["id"] + ".md")).is_file())

    def test_first_screen_has_compact_result_and_archives_technical_traces(self):
        a=analysis()
        a["business_summary"]={"periode":"mars", "conclusion":"La provenance des ventes reste inconnue.",
            "mesures":[{"indicateur":f"Mesure {i}","valeur":i,"unite":"nombre","perimetre":"tous canaux",
                        "preuve":f"/Users/prive/archive/{i}.json","limite":"Limite du registre."} for i in range(13)]}
        d=self.later([self.accept,self.deploy,self.measure])
        d["strategie"]=[dict(id=f"REF-{i}",action="Publier",critere="Test",source="archive",version="v1",
                           execution="Déployé",preuve="rapport",resultat="Mesuré") for i in range(10)]
        a["change_reviews"]=[dict(action=f"Travail archivé {i}",version="v54",preuve="preuve.pdf") for i in range(20)]
        reg=dict(project="essai",month=MAR,asof="2024-03-31",status="partiel",analysis=a,decisions=d)
        with tempfile.TemporaryDirectory() as tmp:
            render(reg,tmp)
            summary=(Path(tmp)/"decisions.md").read_text(encoding="utf-8")
            synthese=summary.split("## Résultat business")[1].split("## Ce qui explique le mois")[0]
            self.assertLess(len(synthese.split()),100)
            self.assertLessEqual(synthese.count("Mesure "),4)
            self.assertEqual(summary.count("La provenance des ventes reste inconnue."),1)
            self.assertNotIn("non renseigné",synthese)
            self.assertNotIn("REF-",summary)
            self.assertNotIn("Travail archivé",summary)
            self.assertNotIn("/Users/",summary)
            detail=(Path(tmp)/"annexe-interne.md").read_text(encoding="utf-8")
            self.assertIn("Mesure 12", detail)
            self.assertIn("REF-9",detail)
            self.assertIn("Travail archivé 19",detail)
            self.assertIn("v54",detail)

    def test_controls_require_verified_evidence_complete_scope_and_period(self):
        from preuves import inspect
        urls=[URL,URL+"-2"]
        proposal=finding("controle-requetes",kind="acquisition",urls=urls,action="Comparer les requêtes.")
        ref="preuves/lecture.md"
        record=dict(key="controle-requetes",urls=urls,month=FEB,evidence=ref,conclusion="L’intention des requêtes reste stable.")
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"preuves").mkdir()
            inp=dict(findings=[proposal],completed_checks=[record])
            man,payloads,invalid=inspect(root,inp,{}, {})
            self.assertIn(ref,invalid)
            missing=cycle(dict(inp,invalid_evidence=invalid,verified_evidence=[]))
            self.assertEqual(len(missing["arbitrages"]),1)
            (root/ref).write_text("Vérification requêtes sur les deux adresses.")
            man,payloads,invalid=inspect(root,inp,{}, {})
            self.assertIn(ref,payloads)
            inp.update(verified_evidence=list(man),invalid_evidence=invalid,proof_manifest=man)
            for amended in (dict(month=MAR),dict(evidence="affirmation sans pièce"),dict(conclusion=" ")):
                bad=cycle(dict(inp,completed_checks=[dict(record,**amended)]))
                self.assertTrue(bad["warnings"])
                self.assertEqual(len(bad["arbitrages"]),1)
            partial=cycle(dict(inp,completed_checks=[dict(record,urls=urls[:1])]))
            self.assertEqual(partial["tickets"][0]["remaining_check_urls"],urls[1:])
            self.assertIn(urls[1],partial["plan"]["rows"][0]["task"])
            self.assertEqual(len(partial["arbitrages"]),1)
            complete=cycle(inp)
            t=complete["tickets"][0]
            self.assertFalse(complete["arbitrages"])
            self.assertFalse(complete["plan"]["rows"])
            self.assertEqual(t["decision_availability"],"contrôle effectué")
            self.assertIsNone(t["accepted_on"])
            self.assertIsNone(t["deployed_on"])
            self.assertEqual(t["history"][-1]["completed_checks"][0]["urls"],urls)
            render(dict(project="test",month=FEB,asof="2024-02-29",status="partiel",
                        analysis=analysis(),decisions=complete),tmp)
            self.assertIn(record["conclusion"],(root/"annexe-interne.md").read_text(encoding="utf-8"))
            self.assertNotIn(record["conclusion"],(root/"decisions.md").read_text(encoding="utf-8"))

    def test_numbered_actions_use_the_mandate_and_schedule(self):
        steps=["Reproduire le problème sur téléphone.","Rétablir la confirmation puis contrôler le parcours."]
        result=cycle(dict(findings=[finding(steps=steps),finding("controle-paiement",kind="mesure",component="paiement",
            title="Contrôler le paiement",dependencies=["formulaire"],next_check=None)]),config={"capacity_hours":8})
        t=next(t for t in result["tickets"] if t["key"]=="formulaire")
        self.assertNotEqual(t["scope"],self.t["scope"])
        with self.assertRaises(ValueError):
            cycle(dict(findings=[finding(steps="Une chaîne ne forme pas un déroulé.")]))
        reg=dict(project="projet",month=FEB,asof="2024-02-29",status="partiel",analysis=analysis(),decisions=result)
        with tempfile.TemporaryDirectory() as folder:
            render(reg,folder)
            root=Path(folder)
            public=(root/"decisions.md").read_text(encoding="utf-8").split("## Résultat business")[0]
            plan=(root/"plan.md").read_text(encoding="utf-8")
            for text in (public,plan):
                for want in ("### 1. [Finaliser le devis]","Cinq erreurs sur cinq essais.","1. "+steps[0],"2. "+steps[1],
                             "Responsable","2 h","2024-03-20","5 confirmations sur 5 essais."):
                    self.assertIn(want,text)
            self.assertLess(plan.index("### 1. [Finaliser le devis]"),plan.index("### 2. [Contrôler le paiement]"))
            self.assertIn("Prérequis · Finaliser le devis",plan)
            self.assertIn("échéance à convenir",plan)
            self.assertIn(steps[0],(root/"dossiers"/(t["id"]+".md")).read_text(encoding="utf-8"))

    def test_follow_up_uses_recent_measure_and_retains_doubt(self):
        result=self.later([self.accept,self.deploy,dict(self.measure,value=3)])
        with tempfile.TemporaryDirectory() as folder:
            render(dict(project="essai",month=MAR,asof="2024-03-31",status="partiel",analysis=analysis(),decisions=result),folder)
            first=(Path(folder)/"decisions.md").read_text(encoding="utf-8").split("## Résultat business")[0]
            self.assertIn("3 confirmations",first)
            self.assertIn("À reprogrammer",first)
            self.assertIn("Critère du nouveau contrôle à convenir",first)
            self.assertNotIn("5 confirmations sur 5 essais",first)

    def test_conditional_work_keeps_scope_and_prior_approval(self):
        condition=finding(decision_timing="conditional",decision_condition="Si le volume redevient comparable.")
        hold=cycle(dict(findings=[condition]))
        t=hold["tickets"][0]
        self.assertEqual(t["scope"],self.t["scope"])
        self.assertFalse(hold["arbitrages"])
        self.assertFalse(hold["plan"]["rows"])
        self.assertFalse(hold["plan"]["deferred"])
        self.assertIsNone(t["defer_until"])
        accepted=cycle(
            dict(findings=[condition],events=[self.accept]),prev={"decisions":self.first},month=MAR,now="2024-03-31")
        self.assertEqual(accepted["tickets"][0]["accepted_on"],self.accept["date"])
        self.assertEqual(accepted["plan"]["committed_hours"],2)

    def test_broken_contract_detection(self):
        for mutate in (lambda d: d["plan"]["rows"][0].update(id="inconnu"),
                       lambda d: d["tickets"][0].update(action="autre"),
                       lambda d: d["plan"].update(booked_hours=888)):
            damaged = deepcopy(self.first)
            mutate(damaged)
            with self.assertRaises(ValueError):
                validate_decisions(damaged)

    def test_real_opportunity_without_prepared_ticket(self):
        a = analysis()
        p = a["pages"][0]
        p.update(verdict="objectif observé atteint", comparable=True, audience="acheteurs",
                 measured_version="v2", metrics={"qualified": 12, "eligible": 48})
        opportunity = cycle(a=a)["tickets"][0]
        self.assertEqual(opportunity["kind"], "distribution")
        self.assertIn("Conserver le contenu", opportunity["preserve"])
        p["measured_version"] = "v1"
        self.assertFalse(cycle(a=a)["tickets"])

    def test_missing_measure_and_supported_experiment_generate_actions(self):
        a = analysis()
        a["sources"] = {"analytics": {"status":"absent"}}
        a["patterns"] = [{"trait":"preuve locale", "context":{"role":"formulaire"}, "status":"hypothèse à tester",
                          "groups":{"present":{"rate":0.2}, "absent":{"rate":0.1}}, "conclusion":"Tester sur une autre cohorte.",
                          "experiment":{"success":"Seuil à convenir avant mesure.", "stop":"Régression du garde-fou"}}]
        a["pages"][0]["limits"] = ["Écart entre les événements formulaire et les demandes dédupliquées."]
        result = cycle(a=a, config={"expected_sources":["analytics"]})
        self.assertEqual({t["kind"] for t in result["tickets"]}, {"experience","mesure"})
        self.assertEqual(len(result["tickets"]), 3)
        a["patterns"][0]["status"] = "inversion par segment"
        self.assertNotIn("experience", {t["kind"] for t in cycle(a=a)["tickets"]})


if __name__ == "__main__":
    unittest.main()
