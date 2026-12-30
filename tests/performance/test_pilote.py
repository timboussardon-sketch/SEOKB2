"""Recette système hors comptes externes. Les projets et l'horloge sont isolés."""
import concurrent.futures
import contextlib
import csv
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[2]/'distribution/skills/team-performance'
sys.path.insert(0, str(SOURCE / "scripts"))
from storage import deadline, digest, load, now_in, revisions, save
import engine
import performance
import connecteur
from imports import read_inputs
from demo import command


class Pilote(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.p = performance.initialize(self.root, "banc", "banc.test")
        self.cfg = load(self.p / "config.json")
        self.cfg.update(expected_sources=["cms"], timezone="Europe/Paris", qualification_days=0)
        self.cfg["capacity_hours"] = 0
        save(self.p / "config.json", self.cfg)

    def inputs(self, month, *suffix):
        rows = [dict(url="https://banc.test/"+name, role="guide", version="v1", status=200,
                     content="Consultez le tarif avant de réserver.") for name in suffix]
        save(self.p / "inputs" / (month + ".json"), {"sources":{"cms":{"from":month+"-01",
             "through": str(engine.last_day(month)), "rows":rows}}})

    def run_month(self, month, at):
        return engine.run(self.p, self.cfg, month, now_in(self.cfg, at))

    def tick(self, at):
        with contextlib.redirect_stdout(io.StringIO()):
            return performance.scheduler(self.root, at)

    def test_concurrence_interruption_reprise(self):
        m = "2024-01"
        self.inputs(m, "un")
        with patch.object(engine, "render", side_effect=OSError("interruption injectée")), self.assertRaises(OSError):
            self.run_month(m, "2024-02-03")
        self.assertEqual([], revisions(self.p,m))
        def invoke(_):
            return command(self.root, "banc", "mois", m, "--at", "2024-02-03")
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            self.assertEqual(1,len(set(pool.map(invoke,range(4)))))
        out = revisions(self.p,m)[0]
        self.inputs(m,"deux")
        new = self.run_month(m, "2024-02-04")
        self.assertNotEqual(new, out)
        self.assertEqual({"https://banc.test/un","https://banc.test/deux"}, {p["url"] for p in load(new)["analysis"]["pages"]})
        self.assertEqual(1,len(load(out)["analysis"]["pages"]))

    def test_calendrier_reveil_et_inactivite(self):
        zone = self.cfg
        expected = {"2023-02":28,"2024-02":29,"2024-04":30,"2024-12":31}
        for m,day in expected.items():
            self.assertEqual(day, deadline(zone,m).day)
        self.assertEqual("2025-01",engine.next_month("2024-12"))
        dst = dict(zone,close_time="02:30")
        self.assertEqual(3,deadline(dst,"2024-03").hour)
        for m in ("2024-12","2025-01"):
            self.inputs(m,"page")
        self.tick("2025-02-01")
        self.assertFalse(revisions(self.p,"2024-12"))
        performance.activation(self.p,self.cfg,"activer",now_in(zone,"2024-12-01"))
        self.tick("2024-12-31T16:59:00Z")
        self.assertFalse(revisions(self.p,"2024-12"))
        self.tick("2025-02-01T00:10:00Z")
        self.assertTrue(revisions(self.p,"2024-12"))
        self.assertTrue(revisions(self.p,"2025-01"))
        with patch.object(engine,"run",side_effect=AssertionError("analyse superflue")):
            self.tick("2025-02-01T01:10:00Z")

    def test_isolation_csv_et_quota(self):
        m="2024-05"
        self.inputs(m,"a")
        self.cfg["imports"]={"crm":{"path":"../secret"},"analytics":{"path":"a.csv","columns":{"eligible":"int"}}}
        (self.p/"inputs/a.csv").write_text("date,url,eligible\n2024-05-02,https://banc.test/a,0\n")
        save(self.p/"inputs/a.meta.json",{"from":m+"-01","through":m+"-31"})
        raw=read_inputs(self.p,self.cfg,m,None)
        self.assertEqual(0,raw["sources"]["analytics"]["rows"][0]["eligible"])
        self.assertIn("crm",raw["import_errors"])
        self.cfg.update(gsc_api={"enabled":True,"property":"sc-domain:banc.test"})
        self.cfg["imports"]["gsc"]={"path":"gsc/{month}.json"}
        class Session:
            def post(self,*args,**kw):
                raise RuntimeError("quota")
        connecteur.refresh(self.p,self.cfg,m,now_in(self.cfg,"2024-06-03"),Session())
        self.assertTrue(load(self.p/"inputs/gsc/2024-05.json")["partial"])
        out=self.run_month(m,"2024-06-03")
        self.assertEqual(1,len(load(out)["analysis"]["pages"]))
        other=performance.initialize(self.root,"autre","autre.test")
        self.assertEqual([],revisions(other,m))

    def test_relecture_isolee_preserve_cycle(self):
        self.inputs("2024-04","a","b")
        path=self.run_month("2024-04","2024-05-02")
        before=path.read_bytes()
        result=performance.single_page(self.p,self.cfg,"2024-04",now_in(self.cfg,"2024-05-03"),"https://banc.test/a")
        self.assertEqual("https://banc.test/a",load(result)["page"]["url"])
        self.assertEqual(before,path.read_bytes())
        with self.assertRaises(ValueError):
            performance.single_page(self.p,self.cfg,"2024-04",now_in(self.cfg,None),"https://ailleurs.test/a")
