"""Recette indépendante via les commandes consultant, avec exports et preuves de deux cycles."""
import csv
import json
from pathlib import Path
import sys
import shutil
from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'distribution/skills/team-performance' / "scripts"))
import demo


class ConsultantAcceptance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.private = TemporaryDirectory()
        cls.addClassCleanup(cls.private.cleanup)
        cls.project = demo.run(Path(cls.private.name))
        cls.root = cls.project.parent

    def editions(self, month):
        return sorted((self.project / "cycles" / month).glob("r*/registre.json"))

    def test_closed_months_revised(self):
        for month in ("2024-02", "2024-03"):
            paths = self.editions(month)
            self.assertGreaterEqual(len(paths), 4)
            first = json.loads(paths[0].read_text(encoding="utf-8"))
            final = json.loads(paths[-1].read_text(encoding="utf-8"))
            self.assertEqual("provisoire", first["status"])
            self.assertLess(first["analysis"]["sources"]["gsc"]["days"], final["analysis"]["sources"]["gsc"]["days"])
            self.assertEqual("validé", final["certification"]["verdict"])
            self.assertEqual(final["scope"], final["certification"]["scope"])
            self.assertEqual("mature", final["analysis"]["commercial"]["status"])
            self.assertEqual(8 if month == "2024-02" else 9, len(final["analysis"]["pages"]))
            self.assertTrue((paths[-1].parent / "entrees.json").is_file())
            with (paths[-1].parent / "pages.csv").open(encoding="utf-8-sig", newline="") as fp:
                rows = list(csv.reader(fp))
            self.assertEqual(len(rows) - 1, len(final["analysis"]["pages"]))
            for name in ("decisions.md", "revue.md", "plan.md"):
                text = (paths[-1].parent / name).read_text(encoding="utf-8")
                self.assertGreater(len(text), 150)
            demo.challenge(final, self.project)

    def test_same_tickets_new_states(self):
        feb = demo.latest(self.project, "2024-02")["decisions"]
        mar = demo.latest(self.project, "2024-03")["decisions"]
        feb_ids = {t["key"]: t["id"] for t in feb["tickets"]}
        mar_ids = {t["key"]: t["id"] for t in mar["tickets"]}
        for finding in demo.findings():
            self.assertEqual(feb_ids[finding["key"]], mar_ids[finding["key"]])
        self.assertNotEqual(feb["plan"], mar["plan"])
        self.assertEqual(len(set(mar_ids.values())), len(mar["tickets"]))
        self.assertLessEqual(len(mar["arbitrages"]), 3)

    def test_offline_reads_and_identical_retry(self):
        paths = self.editions("2024-03")
        before = paths[-1].read_bytes()
        for mode in ("bilan", "patterns", "plan", "statut"):
            demo.command(self.root, demo.CLIENT, mode, "--at", "2024-04-09T11:30:00+02:00")
        demo.command(self.root, demo.CLIENT, "page", demo.STUDIO, "--at", "2024-04-09T11:30:00+02:00")
        demo.command(self.root, demo.CLIENT, "mois", "2024-03", "--at", "2024-04-09T11:30:00+02:00")
        self.assertEqual(paths, self.editions("2024-03"))
        self.assertEqual(before, paths[-1].read_bytes())

    def test_concurrent_retour_et_reprise_de_decision(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            project = root / demo.CLIENT
            shutil.copytree(self.project, project)
            first = demo.latest(project, "2024-02")
            ticket = next(t for t in first["decisions"]["tickets"] if t["key"] == "studio-diffusion")
            args = [demo.CLIENT, "decision", ticket["id"], "reporter", "--until", "2024-06",
                    "--month", "2024-02", "--at", "2024-03-10T10:00:00+01:00",
                    "--message", "Recette fictive : report en juin de la campagne studio.", "--version"]
            with self.assertRaises(RuntimeError):
                demo.command(root, *args, "ancienne-empreinte")
            base = set((project / "cycles" / "2024-02").glob("r*/registre.json"))
            with ThreadPoolExecutor(max_workers=2) as pool:
                jobs = [pool.submit(demo.command, root, *args, ticket["scope"]) for _ in range(2)]
                for job in jobs:
                    job.result()
            self.assertEqual(len(base) + 1, len(list((project / "cycles" / "2024-02").glob("r*/registre.json"))))
            result = demo.latest(project, "2024-02")
            updated = next(t for t in result["decisions"]["tickets"] if t["id"] == ticket["id"])
            self.assertEqual("reporté", updated["state"])
            self.assertEqual("2024-06", updated["defer_until"])
            self.assertEqual(1, len([e for e in updated["events"] if e["type"] == "deferred"]))
            self.assertFalse(result["certification"])

    def test_derniere_decision_du_consultant_dans_la_journee(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            project = root / demo.CLIENT
            shutil.copytree(self.project, project)
            ticket = next(t for t in demo.latest(project, "2024-02")["decisions"]["tickets"] if t["key"] == "studio-diffusion")
            for action, hour, extra in [("accepter", "09:00", []), ("reporter", "15:00", ["--until", "2024-05"])]:
                demo.command(root, demo.CLIENT, "decision", ticket["id"], action, "--month", "2024-02",
                             "--version", ticket["scope"], "--at", f"2024-03-10T{hour}:00+01:00",
                             "--message", f"Recette fictive, décision de {hour}.", *extra)
            final = next(t for t in demo.latest(project, "2024-02")["decisions"]["tickets"] if t["id"] == ticket["id"])
            self.assertEqual("reporté", final["state"])
            self.assertEqual("2024-05", final["defer_until"])

    def test_zoom_page_conserve_gsc_dimensions_et_assistances_datees(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            demo.command(root, "init", "essai", "--domain", demo.DOMAIN)
            project = root / "essai"
            cfg = json.loads((project / "config.json").read_text(encoding="utf-8"))
            demo.write(project / "config.json", dict(cfg))
            sources = demo.make_inputs("2024-03", "2024-03-31", "2024-04-09")
            for row in sources["sources"]["crm"]["rows"]:
                row["assists"] = [{"url": url, "date": row["entry_date"]} for url in row["assists"]]
            for row in sources["sources"]["gsc"]["rows"]:
                row["keys"] = [row.pop("url"), row.pop("date")]
            sources["sources"]["gsc"]["dimensions"] = ["page", "date"]
            demo.write(project / "inputs/2024-03.json", sources)
            at = "2024-04-09T10:00:00+02:00"
            demo.command(root, "essai", "mois", "2024-03", "--at", at)
            monthly = next(p for p in demo.latest(project, "2024-03")["analysis"]["pages"] if p["url"] == demo.GUIDE)
            focused = json.loads(Path(demo.command(root, "essai", "page", demo.GUIDE, "--at", at).strip()).read_text(encoding="utf-8"))["page"]
            for key, expected in [("clicks", 28), ("assists", 2)]:
                self.assertEqual(expected, monthly["metrics"][key])
                self.assertEqual(expected, focused["metrics"][key])

    def test_correction_piece_archivee_invalide_le_bilan(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            project = root / demo.CLIENT
            shutil.copytree(self.project, project)
            latest = sorted((project / "cycles/2024-03").glob("r*/registre.json"))[-1]
            before = json.loads(latest.read_text(encoding="utf-8"))
            rel = Path("preuves/2024-03/scene-action-measured.json")
            archived = (latest.parent / rel).read_bytes()
            proof = json.loads((project / rel).read_text(encoding="utf-8"))
            proof["journal_de_recette"]["value"] = 28
            demo.write(project / rel, proof)
            demo.command(root, demo.CLIENT, "mois", "2024-03", "--at", "2024-04-10T10:00:00+02:00")
            after = demo.latest(project, "2024-03")
            self.assertNotEqual(before["scope"], after["scope"])
            self.assertFalse(after["certification"])
            changed = next(t for t in after["decisions"]["tickets"] if t["key"] == "scene-action")
            self.assertEqual("bilan indécidable", changed["state"])
            self.assertEqual(archived, (latest.parent / rel).read_bytes())

    def test_no_real_project_activation(self):
        cfg = json.loads((self.project / "config.json").read_text(encoding="utf-8"))
        self.assertEqual(demo.DOMAIN, cfg["domain"])
        self.assertFalse(cfg["active"])
        self.assertEqual(["2024-02", "2024-03"], sorted(p.name for p in (self.project / "cycles").iterdir()))


if __name__ == "__main__":
    unittest.main()
