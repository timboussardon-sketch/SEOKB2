import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'distribution/skills/team-performance'/"scripts"))
from strategie import suivi

class StrategieTest(unittest.TestCase):
    def test_roadmap_mensuelle_et_portee(self):
        plan = dict(id="S1", action="Publier", critere="Tarif validé", source="roadmap §4", version="v1", validation="2024-02-10", echeance="2024-02-25")
        second = dict(plan,id="S2",ticket="P2",scope="lot")
        updates = [plan,second,dict(second,version="v2",validation="2024-03-04",scope="lot-revise")]
        tickets = [dict(id="P2",scope="lot",deployed_on="2024-02-26",deployment_proof="preuves/page.json",state="objectif atteint",measurement_proof="preuves/mesure.json")]
        feb = suivi(updates,tickets,"2024-02","2024-03-10")
        self.assertEqual(["Mise en œuvre à vérifier","Déploiement vérifié"],[x["execution"] for x in feb])
        self.assertTrue(feb[0]["echu"])
        self.assertEqual("objectif atteint",feb[1]["resultat"])
        mar = suivi(updates,tickets,"2024-03","2024-04-02")
        self.assertEqual(2,len(mar))
        self.assertEqual("Lien au dossier à réconcilier",mar[1]["execution"])
