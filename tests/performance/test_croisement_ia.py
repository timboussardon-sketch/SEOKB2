"""Croisement IA sur données fictives. Les valeurs attendues viennent de jeu_ia.py, posées à la main."""
import csv
import inspect
import json
import sys
import tempfile
import unittest
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[2]/'distribution/skills/team-performance'
sys.path[:0] = [str(SOURCE / "scripts"), str(Path(__file__).resolve().parent)]
import croisement_ia as c
import engine
import jeu_ia as jeu
import performance
from storage import load, now_in, revisions, save

M = ("2026-08", "2026-09", "2026-10")


class Croisement(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.racine = Path(t.name).resolve()
        self.p = performance.initialize(self.racine, "atelier", "atelier.test")
        self.cfg = jeu.installer(self.p, load(self.p / "config.json"))

    def doc(self, mois="2026-10", le="2026-12-15T12:00:00"):
        return c.construire(self.p, self.cfg, mois, now_in(self.cfg, le))

    def ligne(self, d, mois, cat):
        return next(x for x in d["cohortes"] if x["mois"] == mois)["lignes"][cat]

    def controle(self, d, nom):
        return next((x["nombre"] for x in d["controles"] if x["controle"] == nom), 0)

    def categories(self, d):
        return {x["id"]: (x["categorie"], x["assistant"]) for x in d["dossiers"]}

    def test_attribution(self):
        d = self.doc()
        self.assertEqual(self.categories(d), {
            "P1": ("directe", "ChatGPT"), "P2": ("assistee", "Perplexity"), "P3": ("declarative", "ChatGPT"), "P4": ("non_attribuable", None),
            "P5": ("non_attribuable", None), "P6": ("directe", "ChatGPT"), "P7": ("non_attribuable", None), "P8": ("non_attribuable", None),
            "P9": ("non_attribuable", None), "P10": ("directe", "ChatGPT"), "P11": ("assistee", "Gemini"), "P12": ("non_attribuable", None)})
        raisons = {x["id"]: x["raison"] for x in d["dossiers"]}
        self.assertEqual((raisons["P4"], raisons["P7"], raisons["P8"], raisons["P5"]),
                         ("autre provenance mesurée", "traces contradictoires", "visite IA de plus de 30 jours", "aucune trace de provenance"))
        self.assertTrue(all(x["traces"] for x in d["dossiers"] if x["categorie"] != "non_attribuable"))
        self.assertEqual(self.controle(d, "attribution écrite dans le CRM, ignorée sans trace"), 1)
        self.assertEqual(self.controle(d, "déclaration en texte libre à relire"), 1)

    def test_traces_insuffisantes(self):
        """Une session datée après l'envoi et une source saisie dans le CRM ne prouvent rien."""
        jeu.modifier(self.p, "2026-08", "sessions", lambda s: dict(s, rows=[jeu.session("s1", "2026-08-05T10:40:00+02:00", jeu.GPT)]))
        jeu.modifier(self.p, "2026-10", "crm", lambda s: dict(s, rows=[*s["rows"], jeu.fiche("P13", "2026-10-08", "qualified", "2026-10-09", source="chatgpt.com")]))
        vus = self.categories(self.doc())
        self.assertEqual((vus["P1"], vus["P13"]), (("non_attribuable", None), ("non_attribuable", None)))

    def test_cohortes_et_chiffre_affaires(self):
        d = self.doc()
        self.assertEqual({x["id"]: x["ca"] for x in d["dossiers"] if x["ca"]}, {"P1": 1200, "P3": 900, "P4": 5000, "P11": 3000})
        val = lambda m, cat: tuple(self.ligne(d, m, cat)[k] for k in ("demandes", "qualifies", "clients", "ca"))
        self.assertEqual([val("2026-08", k) for k in c.CATEGORIES], [(1, 1, 1, {"EUR": 1200}), (1, 1, 0, {}), (1, 1, 1, None), (2, 1, 1, None)])
        self.assertEqual([val("2026-09", k) for k in c.CATEGORIES], [(1, 1, 1, {}), (0, 0, 0, {}), (0, 0, 0, None), (3, 1, 0, None)])
        # P11 et P12 : un compte, une vente. Le client et le montant vont à la première demande.
        self.assertEqual([val("2026-10", k) for k in c.CATEGORIES], [(1, 0, 0, {}), (1, 1, 1, {"USD": 3000}), (0, 0, 0, None), (1, 1, 0, None)])
        self.assertEqual(self.ligne(d, "2026-09", "directe")["ventes_a_verifier"], 1)
        ouvert = {x["mois"]: x["ouvert"] for x in d["cohortes"]}
        self.assertEqual(ouvert["2026-08"], dict(demandes=[], qualifies=[], clients=[]))
        self.assertEqual(ouvert["2026-09"]["qualifies"], ["1 dossier en attente"])
        jeune = self.doc(le="2026-11-20T12:00:00")
        self.assertIn("cohorte ouverte jusqu'au 2026-11-30", next(x for x in jeune["cohortes"] if x["mois"] == "2026-10")["ouvert"]["qualifies"])

    def test_doublons(self):
        d = self.doc()
        for nom in ("session en double", "envoi en double", "nouvel envoi d'un prospect déjà compté", "envoi d'essai", "formulaire non commercial", "réponse IA en double",
                    "plusieurs prospects signés pour un même compte, un client compté"):
            self.assertEqual(self.controle(d, nom), 1, nom)
        self.assertEqual(len({f["id"] for f in d["faits"]}), len(d["faits"]))
        jeu.modifier(self.p, "2026-09", "crm", lambda s: dict(s, rows=s["rows"] + [jeu.CRM["2026-08"][1]]))  # P1 exporté deux mois de suite
        e = self.doc()
        self.assertEqual(e["cohortes"], d["cohortes"])
        self.assertEqual(self.controle(e, "fiche CRM en double"), 1)

    def test_sessions(self):
        a = {x["mois"]: x for x in self.doc()["acquisition"]}
        self.assertEqual([(a[m]["total"], a[m]["ia"], a[m]["sans_provenance"], a[m]["contradictoires"]) for m in M], [(6, 3, 1, 0), (3, 1, 0, 1), (3, 2, 1, 0)])
        self.assertEqual(a["2026-08"]["assistants"], {"ChatGPT": 2, "Perplexity": 1})
        self.assertEqual({(x["url"], x["assistant"], x["sessions"]) for x in a["2026-08"]["pages"]},
                         {(jeu.SITE + "/offre", "ChatGPT", 1), (jeu.SITE + "/guide", "ChatGPT", 1), (jeu.SITE + "/guide", "Perplexity", 1)})

    def test_sessions_agregees(self):
        ligne = lambda source, n, **k: dict(date="2026-08-05", source=source, entry_url=jeu.SITE + "/offre", sessions=n, **k)
        pose = lambda *rows: jeu.modifier(self.p, "2026-08", "sessions", lambda s: dict(s, rows=list(rows)))
        pose(ligne("chatgpt.com", 7), ligne("chatgpt.com", 7), ligne("google", 40), ligne("(direct)", 5))
        d = self.doc()
        self.assertEqual((d["acquisition"][0]["ia"], d["acquisition"][0]["total"], d["acquisition"][0]["sans_provenance"]), (7, 52, 5))
        self.assertEqual(self.controle(d, "ligne de sessions en double"), 1)
        pose(ligne("chatgpt.com", 7), ligne("chatgpt.com", 9))
        self.assertEqual((self.doc()["acquisition"][0]["ia"], self.doc()["acquisition"][0]["etat"]), (0, "partiel"))
        pose(ligne("chatgpt.com", 7), ligne("chatgpt.com", 3, device="mobile"))  # total et détail ensemble
        self.assertEqual((self.doc()["acquisition"][0]["ia"], self.doc()["acquisition"][0]["etat"]), (None, "incomparable"))

    def test_visibilite(self):
        v = self.doc()["visibilite"]
        a, b = sorted(v["protocoles"], key=lambda x: min(x["mois"]))
        aout = a["mois"]["2026-08"]
        t = lambda bloc, k: (bloc["signaux"][k]["numerateur"], bloc["signaux"][k]["denominateur"], bloc["signaux"][k]["couverture"]["inconnues"])
        self.assertEqual(t(aout[c.TOUTES], "mention"), (2, 4, 0))
        self.assertEqual(t(aout[c.TOUTES], "recommandation"), (1, 3, 1))  # nommée sans formule : à relire
        self.assertEqual((aout[c.TOUTES]["signaux"]["recommandation"]["taux"], aout[c.TOUTES]["signaux"]["recommandation"]["bornes"]), (None, [25.0, 50.0]))
        reco = next(x for x in v["comparaisons"] if x["mesure"] == "taux-recommandation")
        self.assertEqual((reco["comparable"], reco["ecart"], reco["raisons"]), (False, None, ["1 réponse à déterminer"]))
        self.assertEqual(t(aout[c.TOUTES], "citation_integree"), (1, 4, 0))
        self.assertEqual(t(aout[c.TOUTES], "panneau_sources"), (2, 4, 0))
        voix = lambda s, m="2026-08": (a["mois"][m][s]["part_de_voix"]["numerateur"], a["mois"][m][s]["part_de_voix"]["denominateur"])
        self.assertEqual((voix(c.TOUTES), voix("Premier achat"), voix("Changement de fournisseur")), ((2, 4), (1, 3), (1, 1)))
        self.assertEqual(voix(c.SANS_SITUATION, "2026-09"), (1, 1))
        ecart = next(x for x in v["comparaisons"] if x["mesure"] == "taux-mention")
        # q1 passe de 1/2 à 2/2, q2 de 1/2 à 0/2. q3 est nouvelle et n'entre pas.
        self.assertEqual((ecart["questions_communes"], ecart["avant"], ecart["apres"], ecart["ecart"], ecart["exploratoire"]), (2, 50.0, 50.0, 0.0, True))
        self.assertEqual([x["conditions"] for x in v["ruptures"]], [["modele"]])
        self.assertFalse([x for x in v["comparaisons"] if x["a"] == "2026-10"])

    def test_erreur_du_moteur(self):
        """Une erreur est comptée à part : elle ne vaut ni un non, ni une réponse à déterminer."""
        f = self.p / "inputs/ia/visibilite/releve.jsonl"
        lignes = [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines()]
        panne = dict(next(x for x in lignes if x["releve"] == "2026-08"), passage=99, statut="erreur", texte=None, citations=None, panneau=None)
        f.write_text("\n".join(json.dumps(x) for x in [*lignes, panne]))
        v = self.doc()["visibilite"]
        bloc = next(x["mois"]["2026-08"] for x in v["protocoles"] if "2026-08" in x["mois"])[c.TOUTES]
        self.assertEqual((bloc["reponses"], bloc["exploitables"], bloc["signaux"]["mention"]["taux"]), (5, 4, 50.0))
        self.assertTrue(next(x for x in v["comparaisons"] if x["mesure"] == "taux-mention")["comparable"])

    def test_conditions_inconnues(self):
        f = self.p / "inputs/ia/visibilite/releve.jsonl"
        f.write_text("\n".join(json.dumps(dict(json.loads(l), memoire=None)) for l in f.read_text(encoding="utf-8").splitlines()))
        for x in self.doc()["visibilite"]["comparaisons"]:
            self.assertEqual((x["comparable"], x["ecart"]), (False, None))

    def test_citation_sans_effet_sur_les_ventes(self):
        d = self.doc()
        f = self.p / "inputs/ia/visibilite/releve.jsonl"
        f.write_text("\n".join(json.dumps(jeu.observation(m, "q1", n, jeu.ENSEMBLE)) for m in M for n in range(1, 9)))
        plein = self.doc()
        f.unlink()
        vide = self.doc()
        for e in (plein, vide):
            self.assertEqual((e["cohortes"], e["dossiers"], e["acquisition"]), (d["cohortes"], d["dossiers"], d["acquisition"]))
        self.assertEqual((vide["visibilite"]["etat"], vide["visibilite"]["protocoles"]), ("absent", []))
        self.assertNotIn("visibilite", " ".join(inspect.signature(c.classer).parameters))

    def test_donnees_absentes(self):
        jeu.modifier(self.p, "2026-08", "sessions", lambda s: dict(s, through="2026-08-20"))
        jeu.modifier(self.p, "2026-09", "crm", lambda s: None)
        d = self.doc()
        self.assertEqual(d["acquisition"][0]["etat"], "partiel")
        sept = self.ligne(d, "2026-09", "directe")
        self.assertEqual((sept["demandes"], sept["qualifies"], sept["clients"], sept["ca"], sept["attente"]), (1, None, None, None, None))
        self.assertIn("CRM à compléter", next(x for x in d["cohortes"] if x["mois"] == "2026-09")["ouvert"]["demandes"])
        (self.p / "inputs/2026-09.json").unlink()
        d = self.doc()
        self.assertEqual([x["mois"] for x in d["cohortes"]], list(M))  # le mois manquant reste dans l'historique
        self.assertEqual((d["acquisition"][1]["ia"], self.ligne(d, "2026-09", "directe")["demandes"]), (None, None))

    def test_series_commerciales(self):
        lire = lambda d, de, mesure="sessions-ia": next(x for x in d["comparaisons"] if x["mesure"] == mesure and x["de"] == de)
        d = self.doc()
        self.assertEqual((lire(d, "2026-08")["comparable"], lire(d, "2026-08")["ecart"]), (True, -2))
        jeu.modifier(self.p, "2026-09", "sessions", lambda s: dict(s, tracking_version="mesure 2", consent_change="2026-09-10"))
        x = lire(self.doc(), "2026-08")
        self.assertEqual((x["comparable"], x["ecart"]), (False, None))
        self.assertIn("version de mesure différent", x["raisons"])
        jeu.modifier(self.p, "2026-10", "crm", lambda s: dict(s, qualification_rule="règle 2"))
        self.assertFalse(lire(self.doc(), "2026-09", "qualifies")["comparable"])

    def test_donnees_personnelles_refusees(self):
        for change in (lambda r: dict(r, email="a@b.test"), lambda r: dict(r, lead_id="a@b.test")):
            jeu.modifier(self.p, "2026-08", "formulaires", lambda s: dict(s, rows=[change(s["rows"][0])]))
            d = self.doc()
            self.assertEqual(d["couverture"]["2026-08"]["formulaires"]["etat"], "absent")
            self.assertNotIn("a@b.test", json.dumps(d))

    def test_statuts(self):
        def crm(*rows):
            jeu.modifier(self.p, "2026-08", "crm", lambda s: dict(s, rows=list(rows)))
            return {x["id"]: x["statut"] for x in self.doc()["dossiers"]}
        self.assertEqual(crm(jeu.fiche("P1", "2026-08-05", "won", "2026-08-09"), jeu.fiche("P1", "2026-08-05", "lost", "2026-08-09"))["P1"], "pending")
        self.assertEqual(crm(jeu.fiche("P1", "2026-08-05", "won", "2026-08-01"))["P1"], "pending")  # signé avant la demande
        self.assertEqual(crm(jeu.fiche("P1", "2026-08-05", "qualified", "2026-08-09"), jeu.fiche("P1", "2026-08-05", "won", "2027-01-09"))["P1"], "qualified")
        fusion = crm(jeu.fiche("P5", "2026-08-25", "qualified", "2026-08-28", merged_into="P1"), jeu.fiche("P1", "2026-08-05", "pending", "2026-08-06"))
        self.assertNotIn("P5", fusion)
        self.assertEqual(fusion["P1"], "qualified")

    def test_configuration(self):
        for ia in ({}, dict(jeu.CONFIG_IA, concurrents=[dict(nom="X", noms=["atelier nord"])]), dict(jeu.CONFIG_IA, signature_days="45")):
            with self.assertRaises(ValueError):
                c.parametres(dict(self.cfg, ia=ia))
        self.cfg = dict(self.cfg, ia=dict(jeu.CONFIG_IA, concurrents=[], signature_days=None))
        d = self.doc()
        self.assertEqual(d["visibilite"]["protocoles"][0]["mois"]["2026-08"][c.TOUTES]["part_de_voix"]["raison"], "aucun concurrent déclaré")
        self.assertEqual(d["cohortes"][0]["ouvert"]["clients"], ["délai de signature non défini"])

    def test_edition_mensuelle(self):
        now = now_in(self.cfg, "2026-12-15T12:00:00")
        f = engine.run(self.p, self.cfg, "2026-10", now)
        self.assertEqual(engine.run(self.p, self.cfg, "2026-10", now), f)  # rien de neuf, pas de nouvelle édition
        reg, complet = load(f), load(f.parent / "ia/historique.json")
        self.assertEqual(reg["ia"]["cohortes"], complet["cohortes"])
        self.assertEqual({p["url"] for p in reg["analysis"]["pages"]}, {jeu.SITE + "/offre"})
        texte = json.dumps(reg["ia"], ensure_ascii=False)
        for mot in ('"P1"', "v-s1", '"s1"', '"f1"', "preuves/"):
            self.assertNotIn(mot, texte)
        with (f.parent / "ia/historique.csv").open(encoding="utf-8-sig") as g:
            self.assertEqual(len(list(csv.DictReader(g))), len(complet["faits"]))
        self.assertTrue(all(x["preuves"] for x in complet["faits"] if x["valeur"]))
        self.assertTrue(all(len(x["sha256"]) == 64 for x in complet["pieces"]))
        self.assertIn("(ia.md)", (f.parent / "decisions.md").read_text(encoding="utf-8"))
        rapport = (f.parent / "ia.md").read_text(encoding="utf-8")
        for mot in ("1 200 EUR", "3 000 USD", "non comparable", "rupture entre 2026-09 et 2026-10", "1 vente au montant à vérifier", "Non attribuable"):
            self.assertIn(mot, rapport)
        avant = engine.source_signature(self.p, self.cfg, "2026-10")
        jeu.modifier(self.p, "2026-08", "crm", lambda s: dict(s, rows=s["rows"][:-1]))  # une correction ancienne rouvre l'édition
        self.assertNotEqual(engine.source_signature(self.p, self.cfg, "2026-10"), avant)
        self.assertNotEqual(engine.run(self.p, self.cfg, "2026-10", now), f)

    def test_projet_sans_bloc_ia(self):
        cfg = {k: v for k, v in self.cfg.items() if k != "ia"}
        f = engine.run(self.p, cfg, "2026-10", now_in(cfg, "2026-12-15"))
        self.assertNotIn("ia", load(f))
        self.assertFalse((f.parent / "ia.md").exists())

    def test_transmission(self):
        f = engine.run(self.p, self.cfg, "2026-10", now_in(self.cfg, "2026-12-15T12:00:00"))
        depot = self.racine / "depot"
        cible = c.transmettre(f, depot)
        self.assertEqual((cible.name, load(cible)["edition"]), ("atelier.test.json", "r001"))
        save(cible, dict(load(cible), au="2026-11"))
        with self.assertRaises(ValueError):
            c.transmettre(f, depot)
        save(f, dict(load(f), synthetic=True))
        cible.unlink()
        with self.assertRaises(ValueError):
            c.transmettre(f, depot)


if __name__ == "__main__":
    unittest.main()
