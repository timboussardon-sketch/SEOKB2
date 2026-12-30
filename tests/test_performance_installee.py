"""La Team Performance telle que l'élève la reçoit : installée dans un coffre, puis mise à jour."""
import importlib.util
import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
LOT = [ROOT / "distribution/skills/team-performance", ROOT / "scripts/geo_observations", *sorted((ROOT / "distribution/agents").glob("performance-*.md"))]


def module(nom, chemin):
    spec = importlib.util.spec_from_file_location(nom, chemin)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class Installee(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.coffre = Path(cls.temp.name).resolve() / "coffre élève"
        cls.coffre.mkdir()
        cls.installeur = module("installeur_perf", ROOT / "scripts/install.py")
        cls.installeur.install(ROOT, cls.coffre)

    def lancer(self, script, *args, **env):
        propre = {k: v for k, v in os.environ.items() if not k.startswith("SEOKB")}
        return subprocess.run([sys.executable, "-B", *([] if env else ["-X", "utf8"]), str(self.coffre / script), *args], capture_output=True, encoding="utf-8",
                              errors="replace", cwd=self.coffre, env={**propre, **env})

    def performance(self, *args, **env):
        return self.lancer(".claude/skills/team-performance/scripts/performance.py", *args, **env)

    def test_cycle_dans_le_coffre_et_mise_a_jour(self):
        r = self.performance("init", "atelier", "--domain", "atelier.test")
        self.assertEqual(r.returncode, 0, r.stderr)
        p = self.coffre / ".seokb/performance/atelier"
        self.assertTrue((p / "config.json").is_file())
        self.assertEqual((p.parent / ".gitignore").read_text(encoding="utf-8"), "*\n")
        r = self.performance("atelier", "mois", "2026-10", "--at", "2026-11-02")
        self.assertEqual(r.returncode, 0, r.stderr)
        edition = Path(r.stdout.strip())
        self.assertTrue(edition.is_relative_to(p))
        self.assertTrue((edition.parent / ".team/etat.json").is_file())
        avant = {f: f.read_bytes() for f in p.rglob("*") if f.is_file()}
        self.assertEqual(self.installeur.install(ROOT, self.coffre)["changes"], 0)
        self.assertEqual(avant, {f: f.read_bytes() for f in p.rglob("*") if f.is_file()})
        self.assertEqual(self.performance("atelier", "mois", "2026-10", "--at", "2026-11-02").stdout.strip(), str(edition))
        diagnostic = json.loads(self.lancer(".seokb/runtime/doctor.py").stdout)
        self.assertEqual(diagnostic["modified_or_missing"], [])
        sauvegarde = module("sauvegarde_perf", ROOT / "scripts/sauvegarde.py")
        self.assertIn(p / "config.json", list(sauvegarde.fichiers(self.coffre)))

    def test_exemple_sans_mode_utf8(self):
        r = self.performance("demo", PYTHONUTF8="0", PYTHONCOERCECLOCALE="0", LC_ALL="en_US.ISO8859-1")
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])

    def test_observations(self):
        exemple = str(self.coffre / ".seokb/runtime/geo_observations/exemples/interface.jsonl")
        r = self.lancer(".seokb/runtime/geo_obs.py", "--valider", exemple)
        self.assertEqual((r.returncode, r.stdout.strip()), (0, "import valide"), r.stderr)
        r = self.lancer(".seokb/runtime/geo_obs.py", "--fichiers", exemple, "--nom", "Atelier Nord")
        self.assertEqual(r.returncode, 0, r.stderr)
        rapports = list((self.coffre / "wiki/geo-observations").glob("*.md"))
        self.assertEqual(len(rapports), 1)
        self.assertTrue(rapports[0].read_text(encoding="utf-8").startswith("---\ntype: source\n"))

    def test_lecture_search_console(self):
        """Fausse session : pages de 25 000 lignes, puis refus d'accès."""
        sys.path.insert(0, str(ROOT / "distribution/skills/team-performance/scripts"))
        import gsc_lecture

        class Session:
            def __init__(self, lots, code=200):
                self.lots, self.code, self.departs = lots, code, []

            def post(self, url, json, timeout):
                self.departs.append(json.get("startRow"))
                lot = self.lots[len(self.departs) - 1]
                return type("Reponse", (), dict(status_code=self.code, raise_for_status=lambda s: None, json=lambda s: {"rows": lot}))()

        session = Session([[{}] * 25_000, [{}] * 3])
        self.assertEqual(len(gsc_lecture.fetch(session, "sc-domain:atelier.test", "2026-10-01", "2026-10-31", ["page"])), 25_003)
        self.assertEqual(session.departs, [0, 25_000])
        with self.assertRaises(PermissionError):
            gsc_lecture.fetch(Session([[]], 403), "sc-domain:atelier.test", "2026-10-01", "2026-10-31", ["page"])

    def test_fuseau_absent_explique(self):
        sys.path.insert(0, str(ROOT / "distribution/skills/team-performance/scripts"))
        import storage
        with self.assertRaisesRegex(ValueError, "tzdata"):
            storage.fuseau({"timezone": "Europe/Inconnue"})

    def test_verrou_windows(self):
        """Deux passages simultanés avec un faux msvcrt : le second attend la libération."""
        code = """
import builtins, sys, types, threading, time
from pathlib import Path
occupe, vrai = threading.Lock(), builtins.__import__
def locking(fd, mode, n):
    if mode == 2: occupe.release()
    elif not occupe.acquire(blocking=False): raise OSError("occupé")
sys.modules["msvcrt"] = types.SimpleNamespace(LK_NBLCK=1, LK_UNLCK=2, locking=locking)
def importer(nom, *a, **k):
    if nom == "fcntl": raise ImportError(nom)
    return vrai(nom, *a, **k)
builtins.__import__ = importer
sys.path.insert(0, sys.argv[1])
import storage
assert storage.fcntl is None
ordre = []
def passage(n):
    with storage.locked(Path(sys.argv[2])):
        ordre.append(n); time.sleep(.2); ordre.append(n)
fils = [threading.Thread(target=passage, args=(n,)) for n in (1, 2)]
[f.start() for f in fils]; [f.join() for f in fils]
assert ordre in ([1, 1, 2, 2], [2, 2, 1, 1]), ordre
"""
        with TemporaryDirectory() as t:
            r = subprocess.run([sys.executable, "-c", code, str(ROOT / "distribution/skills/team-performance/scripts"), t], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_rien_de_personnel(self):
        interdits = re.compile(r"/Users/(?!prive|client)\w|~/Code|~/\.local|~/\.claude|\bTim\b|LaunchAgent|launchctl|local_ai|swift", re.I)
        fichiers = [f for x in LOT for f in ([x] if x.is_file() else sorted(x.rglob("*"))) if f.is_file() and "__pycache__" not in f.parts]
        fichiers += [ROOT / "scripts" / n for n in ("geo_obs.py", "teams/registre.py", "suivi/commerce_ia.py", "suivi/commerce.js")]
        fichiers += sorted((ROOT / "tests/performance").rglob("*.*")) + sorted((ROOT / "tests/geo_observations").glob("*.py"))
        trouves = [(f.name, m[0]) for f in fichiers if f.suffix != ".pyc" for m in interdits.finditer(f.read_text(encoding="utf-8"))]
        self.assertEqual(trouves, [])

    def test_encodage_toujours_nomme(self):
        code = [f for f in (ROOT / "distribution/skills/team-performance/scripts").glob("*.py")] + list((ROOT / "scripts/geo_observations").glob("*.py")) + [ROOT / "scripts/teams/registre.py"]
        fautes = [(f.name, l.strip()[:90]) for f in code for l in f.read_text(encoding="utf-8").split("\n")
                  if re.search(r"\.read_text\(\)|\.write_text\(|\.open\(|\bopen\(", l) and "encoding" not in l and '"a+b"' not in l]
        self.assertEqual(fautes, [])


if __name__ == "__main__":
    unittest.main()
