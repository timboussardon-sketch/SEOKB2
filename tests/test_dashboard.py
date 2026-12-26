"""Suivi portable sur pièces fictives et ports locaux éphémères."""
import json
import socket
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from http.client import HTTPConnection
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts/suivi'))
import projets
import journal_actions
from apercu import Portefeuille


class Suivi(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.reg = self.root / "projets"
        self.site = projets.fiche(dict(nom="Site", domaine="www.exemple.test"))
        self.au = date.today()
        self.lot = dict(mission=self.site["id"], domaine="exemple.test", au=self.au.isoformat())

    def get(self, port, chemin, **headers):
        conn = HTTPConnection("127.0.0.1", port, timeout=3)
        self.addCleanup(conn.close)
        conn.request("GET", chemin, headers=headers)
        response = conn.getresponse()
        return response.status, response.read().decode()

    def test_isolation_et_reprise(self):
        (self.root/"wiki").mkdir()
        (self.root/"wiki/test.md").write_text("Texte du coffre")
        with Portefeuille(repertoire=self.reg) as s:
            s.racine = self.root
            s.principal = self.site["id"]
            p = s.ouvrir(self.site, True)
            q = s.sites[s.principal]["ports"][1]
            self.assertIn("Texte du coffre", self.get(p,"/note?path=wiki/test.md")[1])
            self.assertIn("test.md", self.get(p,"/?q=texte")[1])
            self.assertEqual(403, self.get(p,"/dossier.json",Origin=f"http://localhost:{q}")[0])
            for path in ("/note?path=wiki/test.md","/actions-jour","/choix-projets","/modele.json","/sites.js"):
                self.assertEqual(404,self.get(q,path)[0])
            self.assertNotIn("registre",json.loads(self.get(q,"/dossier.json")[1]))
            with self.assertRaises(ValueError):
                s.ouvrir(self.site, True)
            b = s.ouvrir(projets.fiche(dict(nom="Autre",domaine="autre.test")),True)
            self.assertEqual(404,self.get(b,"/?section=wiki")[0])
        with Portefeuille(repertoire=self.reg) as s:
            self.assertEqual([p,q],s.sites[self.site["id"]]["ports"])
        with socket.socket() as busy:
            busy.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
            busy.bind(("127.0.0.1",p))
            busy.listen()
            with Portefeuille(repertoire=self.reg) as s:
                self.assertIn(self.site["id"],s.erreurs)
                self.assertEqual(1,len(s.sites))

    def test_journal(self):
        base = self.root/"journal.sqlite"
        def noter(i, statut="En cours", jour=None):
            journal_actions.enregistrer(base,"exemple.test",jour or self.au,str(i),"Tâche "+str(i),statut,"session","référence",bilan="Bilan")
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(noter,[1,2]))
        noter(1,"Réalisé")
        hier = self.au-timedelta(days=15)
        noter(3,jour=hier)
        contenu = journal_actions.rendu(base,"exemple.test",self.au)
        self.assertEqual(1,contenu.count("Tâche 1"))
        self.assertIn("Réalisé <small>1",contenu)
        self.assertIn(hier.isoformat(),contenu)
        self.assertNotIn("Tâche 3",contenu)
        self.assertNotIn("session",contenu)
        self.assertNotIn("référence",contenu)
        self.assertNotIn("Tâche",journal_actions.rendu(base,"autre.test",self.au))

    def test_mesures(self):
        jours = [dict(date=(self.au-timedelta(days=i)).isoformat(),clics=3,impressions=10,position=2,public=True) for i in range(14)]
        self.lot["google"] = dict(source="Rapport",jours=jours,public=True)
        d = projets.edition(self.site,"client",self.lot)
        self.assertEqual(21,d["fenetres"]["7"]["actuel"]["clics"])
        self.assertEqual(70,d["fenetres"]["7"]["avant"]["impressions"])
        self.assertIsNone(d["fenetres"]["28"]["actuel"])
        del jours[0]["public"]
        self.assertFalse(projets.edition(self.site,"client",self.lot)["serie"])
        self.assertEqual(14,len(projets.edition(self.site,"consultant",self.lot)["serie"]))

    def test_production(self):
        etapes = [dict(type=t,date=self.au.isoformat(),public=True,source="Pièce") for t in ("redaction","remis","publication")]
        etapes[-1]["annule"] = True
        self.lot["contenus"] = [dict(id="article",titre="Article",genre="guide",public=True,etapes=etapes)]
        d = projets.edition(self.site,"client",self.lot)
        self.assertEqual("Non publié",d["contenus"][0]["statut"])
        self.assertEqual(2,len(d["evenements"]))
        self.lot["mission"]="autre"
        with self.assertRaises(ValueError):
            projets.edition(self.site,"consultant",self.lot)


if __name__ == "__main__":
    unittest.main()
