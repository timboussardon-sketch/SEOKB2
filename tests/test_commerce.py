"""Historique de la Team Performance dans les deux vues, produit par le vrai script sur des données fictives."""
import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts/suivi"), str(ROOT / "tests")]
import commerce_ia
import projets
from test_suivi_projets import AZUR, requete
from apercu import Portefeuille, lancer

DOMAINE = "atelier-azur.example"
FABRIQUE = """
import sys
from pathlib import Path
racine, dossier, vide = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3] == "sans"
sys.path[:0] = [str(racine / "distribution/skills/team-performance/scripts"), str(racine / "tests/performance")]
import croisement_ia, engine, jeu_ia, performance
from storage import load, now_in
p = performance.initialize(dossier, "atelier", "atelier.test")
cfg = jeu_ia.installer(p, load(p / "config.json"))
if vide:
    for mois in jeu_ia.FIN:
        for nom in ("sessions", "formulaires", "crm"):
            jeu_ia.modifier(p, mois, nom, lambda s: None)
    (p / "inputs/ia/visibilite/releve.jsonl").unlink()
print(croisement_ia.transmettre(engine.run(p, cfg, "2026-10", now_in(cfg, "2026-12-15T12:00:00")), dossier / "depot").read_text(encoding="utf-8"))
"""
_faits = {}


def fabriquer(nom):
    if nom not in _faits:
        with TemporaryDirectory() as t:
            sortie = subprocess.run([sys.executable, "-B", "-X", "utf8", "-c", FABRIQUE, str(ROOT), str(Path(t).resolve()), nom], check=True, capture_output=True, encoding="utf-8")
        _faits[nom] = json.loads(sortie.stdout)
    return _faits[nom]


class Commerce(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        racine = Path(temp.name).resolve() / "projets"
        self.serveur = Portefeuille(port=0, repertoire=racine, racine=racine)
        self.addCleanup(self.serveur.server_close)
        lancer(self.serveur)
        self.addCleanup(self.serveur.shutdown)
        self.consultant = self.serveur.ouvrir(projets.fiche(AZUR), nouveau=True)
        self.client = json.loads(requete(self.consultant, "/dossier.json")[1])["portClient"]
        self.dossier = racine.with_name("commerce-ia")

    def lire(self, port, vu=""):
        statut, texte = requete(port, "/commerce-ia" + ("?vu=" + vu if vu else ""))
        return statut, json.loads(texte) if statut == 200 else texte

    def partager(self, port, corps, **autres):
        d = json.loads(requete(port, "/dossier.json")[1])
        cle = json.loads(requete(port, "/reponses/" + d["identifiant"])[1])["cle"]
        return requete(port, "/commerce-ia", corps, {"Origin": f"http://127.0.0.1:{port}", "Content-Type": "application/json", "X-Projet": cle, "Sec-Fetch-Site": "same-origin", **autres})[0]

    def test_partage(self):
        self.assertIsNone(self.lire(self.consultant)[1]["releve"])
        self.assertEqual(self.partager(self.consultant, {"partage": True}), 422)
        self.dossier.mkdir()
        r = fabriquer("plein")
        (self.dossier / f"{DOMAINE}.json").write_text(json.dumps(r, ensure_ascii=False), encoding="utf-8")
        self.assertEqual(self.lire(self.consultant)[1]["releve"], r)
        self.assertIsNone(self.lire(self.client)[1]["releve"])
        self.assertEqual(self.partager(self.client, {"partage": True}), 404)
        self.assertEqual(self.partager(self.consultant, {"partage": True}, **{"X-Projet": "faux"}), 403)
        self.assertEqual(self.partager(self.consultant, {"partage": "oui"}), 400)
        self.assertEqual(self.partager(self.consultant, {"partage": True}), 200)
        vu = self.lire(self.client)[1]
        self.assertEqual(vu["releve"]["cohortes"], r["cohortes"])
        texte = json.dumps(vu, ensure_ascii=False)
        for mot in ("Maison Sud", "controles", "parametres", "conditions_inconnues", "edition", "partage"):
            self.assertNotIn(mot, texte)
        self.assertEqual(self.lire(self.client, vu["version"])[0], 204)
        self.assertEqual(self.partager(self.consultant, {"partage": False}), 200)
        self.assertIsNone(self.lire(self.client)[1]["releve"])

    def test_sans_identifiant(self):
        texte = json.dumps(fabriquer("plein"), ensure_ascii=False)
        for mot in ('"P1"', '"s1"', '"f1"', "v-s1", "preuves/", "facture"):
            self.assertNotIn(mot, texte)

    def test_portefeuille(self):
        self.assertEqual(requete(self.serveur.server_port, "/commerce-ia")[0], 404)
        self.assertEqual(requete(self.consultant, "/commerce.js")[0], 200)

    @unittest.skipUnless(shutil.which("node"), "Node absent")
    def test_rendu(self):
        site, dossiers = projets.fiche(AZUR), []
        for role in projets.VUES:
            d = projets.edition(site, role, None)
            if role == "consultant":
                d.update(registre="dossier-prive/suivi.json", portClient=30001)
            vue = (lambda r: dict(releve=r, partage=None)) if role == "consultant" else (lambda r: dict(releve=commerce_ia.pour_client(r)))
            d["essaiCommerce"] = {nom: dict(vue(fabriquer(nom)), version=nom) for nom in ("plein", "sans")}
            dossiers.append(d)
        subprocess.run(["node", "--no-warnings", str(ROOT / "tests/suivi/rendu.mjs")], input=json.dumps(dossiers), text=True, check=True, timeout=90)


if __name__ == "__main__":
    unittest.main()
