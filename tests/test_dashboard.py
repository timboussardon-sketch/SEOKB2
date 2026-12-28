"""Suivi portable sur pièces fictives et ports locaux éphémères."""
import json
import re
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
            self.assertIn('<link rel="icon" href="/favicon.svg">', self.get(p,"/?q=texte")[1])
            bandeau = re.search(r"header{[^}]*}nav a{[^}]*}", self.get(p,"/?section=wiki")[1])[0]
            couleurs = re.findall(r"#[0-9a-f]{3,6}|gradient|white", bandeau)
            self.assertEqual(couleurs, ["white", "#e6e8ed", "#1c1e24", "#606571"])
            for port in (p,q):
                attente, vus = ["app.js"], set()
                while attente:
                    nom = attente.pop()
                    statut, texte = self.get(port,"/"+nom)
                    self.assertEqual(200,statut,nom)
                    vus.add(nom)
                    attente += set(re.findall(r'from "\./([\w.]+)"',texte))-vus
            self.assertEqual(403, self.get(p,"/dossier.json",Origin=f"http://localhost:{q}")[0])
            for path in ("/note?path=wiki/test.md","/actions-recentes","/choix-projets","/modele.json","/sites.js","/icone/"+s.principal):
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

    def test_consignes_du_dashboard(self):
        """Les trois consignes décrivent le suivi actuel : relevé, journal et page Notes."""
        depot = Path(__file__).resolve().parents[1]
        lire = lambda nom: (depot/"distribution/skills"/nom/"SKILL.md").read_text(encoding="utf-8")
        tableau, contenu, brief = map(lire, ("tableau-de-bord-projet", "team-strategie-contenu", "brief-matin"))
        for ancien in ("reste la source du suivi", "Il lit `wiki/`", "Le dashboard lit les fichiers du coffre",
                       "en tête de sa page d'accueil"):
            self.assertNotIn(ancien, tableau + contenu + brief)
        self.assertIn("`suivi.json`", tableau)
        self.assertIn("`suivi.json`", contenu)
        self.assertIn("journal_actions.py", tableau)
        self.assertIn("« Notes du coffre »", brief)
        (self.root/"wiki/pilotage/brief-matin").mkdir(parents=True)
        (self.root/"wiki/pilotage/brief-matin/2025-01-02.md").write_text("DÉCISION DU JOUR", encoding="utf-8")
        with Portefeuille(repertoire=self.reg) as s:
            s.racine, s.principal = self.root, self.site["id"]
            p = s.ouvrir(self.site, True)
            self.assertIn("DÉCISION DU JOUR", self.get(p,"/?section=wiki")[1])
            self.assertNotIn("DÉCISION DU JOUR", self.get(p,"/")[1])
            # Le lien cité par les consignes existe dans la vue consultant et manque chez le client.
            self.assertIn("Notes du coffre", self.get(p,"/")[1])
            self.assertNotIn("Notes du coffre", self.get(s.sites[s.principal]["ports"][1],"/")[1])

    def test_journal(self):
        base = self.root/"journal.sqlite"
        def noter(i, statut="En cours", jour=None):
            journal_actions.enregistrer(base,"exemple.test",jour or self.au,str(i),"Tâche "+str(i),statut,"session","référence",bilan="Bilan")
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(noter,[1,2]))
        noter(1,"Réalisé")
        hier = self.au-timedelta(days=15)
        noter(3,jour=hier)
        lu = journal_actions.recentes(base,"exemple.test",self.au)
        cartes = {x["cle"]:x for x in lu["actions"]}
        self.assertEqual(3,len(lu["actions"]))
        self.assertEqual(("Réalisé","Bilan"),(cartes["1"]["statut"],cartes["1"]["bilan"]))
        # Une action ouverte reste affichée les jours suivants, à la date de sa dernière étape.
        self.assertEqual(("En cours",hier.isoformat()),(cartes["3"]["statut"],cartes["3"]["jour"]))
        self.assertEqual([self.au.isoformat(),hier.isoformat()],lu["jours"])
        self.assertEqual([],journal_actions.recentes(base,"exemple.test",hier-timedelta(days=1))["actions"])
        self.assertNotIn("session",json.dumps(lu,ensure_ascii=False))
        self.assertNotIn("référence",json.dumps(lu,ensure_ascii=False))
        # Reprendre la clé clôt l’action et ne laisse aucune carte ouverte derrière elle.
        noter(3,"Réalisé")
        reste = journal_actions.recentes(base,"exemple.test",self.au)["actions"]
        self.assertEqual([("3","Réalisé",self.au.isoformat())],[(x["cle"],x["statut"],x["jour"]) for x in reste if x["cle"]=="3"])
        self.assertEqual([],journal_actions.ouvertes(base,"exemple.test",self.au))
        self.assertEqual(dict(actions=[],jours=[],pages={}),journal_actions.recentes(base,"autre.test",self.au))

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
        self.lot["points"] = [dict(id=cle,rubrique="interventions",titre="Titres corrigés",statut=statut,date=self.au.isoformat(),
                                   detail="Dix pages",source="Pièce",public=True) for cle,statut in (("faite","Publié"),("retiree","Annulé"))]
        points = {x["id"]:x.get("controles") for x in projets.edition(self.site,"client",self.lot)["points"]}
        self.assertEqual({"point-faite":[(self.au+timedelta(days=n)).isoformat() for n in (7,28,56,91)],"point-retiree":None},points)
        self.lot["mission"]="autre"
        with self.assertRaises(ValueError):
            projets.edition(self.site,"consultant",self.lot)


if __name__ == "__main__":
    unittest.main()
