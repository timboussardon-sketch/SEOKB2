from pathlib import Path
import sys

SCRIPTS = Path(__file__).resolve().parents[2] / "distribution/skills/team-redaction/scripts/couverture"
sys.path.insert(0, str(SCRIPTS))

from couverture import verifier,charger
import datetime as dt,unittest

class Controle(unittest.TestCase):
    def setUp(self):
        self.d=Path(__file__).parent/'demo'
        self.r=charger(self.d/'regles.json')
        self.m=charger(self.d/'mission.json')
    def statuses(self,date='2026-12-14'):
        return {e['id']:e['statut'] for e in verifier(self.r,self.m,self.d,dt.date.fromisoformat(date))}
    def test_traces(self):
        self.assertEqual(set(self.statuses().values()),{'TRACE_PRESENTE'})
    def test_oubli(self):
        del self.m['preuves']['adhesion']
        self.assertEqual(self.statuses()['adhesion'],'TRACE_MANQUANTE')
    def test_renvoi_inexact(self):
        self.m['preuves']['prix']['texte']='45 unités'
        self.assertEqual(self.statuses()['prix'],'TRACE_MANQUANTE')
    def test_perimetre(self):
        self.m['profil']['adherent']='oui'
        del self.m['preuves']['adhesion']
        self.assertEqual(self.statuses()['adhesion'],'HORS_PERIMETRE')
    def test_inconnu(self):
        self.m['profil'].clear()
        self.assertEqual(self.statuses()['adhesion'],'A_INSTRUIRE')
    def test_perime(self):
        # Adapté le 14/12/2026 : la démonstration expirait le 31/12/2026, elle expire désormais en 2036.
        self.assertEqual(set(self.statuses('2037-01-01').values()),{'A_INSTRUIRE'})
    def test_revision(self):
        self.r['regles'][0]['source']['sha256']='0'*64
        self.assertEqual(self.statuses()['prix'],'A_INSTRUIRE')
    def test_nouvelle_action(self):
        self.m['actions'].append('remboursement')
        self.assertEqual(self.statuses()['remboursement'],'A_INSTRUIRE')
    def test_autre_client(self):
        self.m['coffre']='autre'
        with self.assertRaises(ValueError):self.statuses()
    def test_pas_d_auto_preuve(self):
        self.r['regles'][0]['source']['fichier']='texte.md'
        with self.assertRaises(ValueError):self.statuses()
if __name__=='__main__':
    unittest.main(verbosity=2)
