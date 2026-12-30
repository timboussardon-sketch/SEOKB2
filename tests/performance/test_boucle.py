"""Boucle d'apprentissage sur données fictives : cycles successifs, trous, changements de panel, doublons."""
import json
import os
import re
import sys
import tempfile
import unittest
import warnings
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[2]/'distribution/skills/team-performance'
sys.path[:0] = [str(SOURCE / "scripts"), str(Path(__file__).resolve().parent)]
import boucle
import engine
import enseignements
import performance
from storage import last_day, load, now_in, revisions, save

SITE = "https://atelier.test"
OFFRE, GUIDE = SITE + "/offre", SITE + "/guide"
M1, M2, M3 = "2026-08", "2026-09", "2026-10"
RIEN, NOTRE = "Plusieurs ateliers existent.", "Atelier Nord répare les cadres."


def reponses(mois, question, cites, total=30, jour=15, autres=("annuaire.test",), **k):
    """`cites` réponses sur `total` citent la page /offre."""
    sorties = []
    for n in range(total):
        oui = n < cites
        liens = [{"url": f"https://{d}/page"} for d in autres] + ([{"url": OFFRE}] if oui else [])
        sorties.append(dict({"schema": "geo-observation/1", "date": f"{mois}-{jour:02}T10:{n:02}:00+02:00", "prompt": question, "intention": None, "situation_achat": None,
                             "url_releve": None, "moteur": "chatgpt", "modele": "modele-a", "surface": "interface", "pays": "FR", "langue": "fr", "recherche_web": "activee",
                             "personnalisation": "aucune", "memoire": "aucune", "contexte_conversationnel": "aucun", "tour": 1, "reglages": {}, "statut": "ok",
                             "texte": NOTRE if oui else RIEN, "passage": n, "releve": mois, "citations": liens, "panneau": []}, **k))
    return sorties


class Boucle(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore", ResourceWarning)  # registre.py ouvre ses fichiers sans les fermer.
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.racine = Path(t.name).resolve()
        self.p = performance.initialize(self.racine, "atelier", "atelier.test")
        self.cfg = load(self.p / "config.json")
        self.cfg.update(timezone="Europe/Paris", expected_sources=["cms"], qualification_days=0, capacity_hours=20,
                        ia={"marque": {"noms": ["Atelier Nord"], "domaines": ["atelier.test"]}, "pages_par_question": {"q1": OFFRE, "q2": OFFRE},
                            "concurrents": [{"nom": "Maison Sud", "noms": ["Maison Sud"], "domaines": ["maison-sud.test"]}]})
        save(self.p / "config.json", self.cfg)
        (self.p / "preuves").mkdir()
        (self.p / "preuves/recette.txt").write_text("Recette fictive")
        self.vault = self.racine / "vault"
        (self.vault / "wiki/preuves").mkdir(parents=True)
        (self.vault / "wiki/hypotheses.md").write_text("| ID | H |\n|---|---|\n| H-001 | Fictive |\n")
        ancien = os.environ.get("SEOKB_VAULT")
        os.environ["SEOKB_VAULT"] = str(self.vault)
        self.addCleanup(lambda: os.environ.pop("SEOKB_VAULT") if ancien is None else os.environ.update(SEOKB_VAULT=ancien))

    def entrees(self, mois, version="v1", gsc=None, **k):
        sources = {"cms": {"from": mois + "-01", "through": str(last_day(mois)), "rows": [
            {"url": u, "status": 200, "version": version, "role": "commercial", "content": "Devis en ligne."} for u in (OFFRE, GUIDE)]}}
        if gsc is not None:
            sources["gsc"] = {"from": mois + "-01", "through": str(last_day(mois)), "rows": gsc}
        save(self.p / "inputs" / (mois + ".json"), dict({"sources": sources}, **k))

    def releve(self, nom, *lots):
        f = self.p / "inputs/ia/visibilite" / (nom + ".jsonl")
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("\n".join(json.dumps(o, ensure_ascii=False) for lot in lots for o in lot))

    def passer(self, mois, le=None):
        self.fichier = engine.run(self.p, self.cfg, mois, now_in(self.cfg, le or str(last_day(mois)) + "T20:00:00"))
        self.doc = load(self.fichier)
        return self.doc["boucle"]

    def dossier(self, cle=boucle.CLE):
        return next(t for t in self.doc["decisions"]["tickets"] if t["key"] == cle)

    def fiche(self, b, ident):
        return next(f for f in b["actions"] if f["id"] == ident)

    def statuts(self, b):
        return {p["question"]: p["statut"] for p in b["problemes"]["problemes"].values()}

    def evenement(self, t, genre, jour, **k):
        return dict({"id": t["id"], "scope": t["scope"], "type": genre, "date": jour, "evidence": "preuves/recette.txt"}, **k)

    def manuel(self, t, **k):
        """Le mandat complété par le consultant : même clé, même page, version attendue et échéance."""
        champs = {c: t[c] for c in ("key", "urls", "kind", "action", "owner", "hours", "acceptance", "objective", "title", "work_group")}
        return dict(champs, proof=["lecture des sources"], hypothesis="Un tarif daté sur la page obtient une citation.", expected_version="v2", next_check="2026-09-20", **k)

    def premier_cycle(self, total=30, **k):
        self.entrees(M1)
        self.releve(M1, reponses(M1, "q1", 0, total), reponses(M1, "q2", 0, total))
        self.passer(M1)
        self.constat = self.manuel(self.dossier(), **k)
        self.entrees(M1, findings=[self.constat])
        self.passer(M1)
        t = self.dossier()
        self.accord, self.ligne = self.evenement(t, "accepted", "2026-08-31"), self.evenement(t, "deployed", "2026-09-02", version="v2")
        self.entrees(M1, findings=[self.constat], events=[self.accord])
        return self.passer(M1), t["id"]

    # ── ordre et effet dans le même mois ────────────────────────────────────────────────
    def test_releve_du_mois_change_les_decisions_du_mois(self):
        self.entrees(M1)
        b = self.passer(M1)
        self.assertEqual([e["n"] for e in b["etapes"]], list(range(1, 13)))
        self.assertEqual(b["etapes"][2]["etat"], "non mesuré")
        self.assertFalse([t for t in self.doc["decisions"]["tickets"] if t["key"].startswith(boucle.CLE)])
        self.releve(M1, reponses(M1, "q1", 0), reponses(M1, "q2", 3))
        b = self.passer(M1)
        t = self.dossier()
        self.assertEqual(self.fichier.parent.name, "r002")
        self.assertIn(t["id"], [r["id"] for r in self.doc["decisions"]["plan"]["rows"]])
        self.assertIn(t["id"], self.doc["decisions"]["arbitrages"])
        self.assertIn("q1", t["fact"])
        self.assertNotIn("q2", t["fact"])
        self.assertTrue(any(r["action"] == t["id"] and r["observe_ce_mois"] for r in b["revisions"]))
        self.assertTrue(load(self.fichier.parent / "transmissions/team-strategie.json")["actions"])

    def test_priorite_d_un_engagement_revue_le_meme_mois(self):
        self.entrees(M1)
        self.releve(M1, reponses(M1, "q1", 0))
        save(self.p / "inputs/strategie-validee.json", [dict(id="S1", action="Refondre l'offre", critere="Tarif en ligne", source="roadmap", version="v1", validation="2026-08-02", target=OFFRE)])
        b = self.passer(M1)
        r = next(r for r in b["revisions"] if r["engagement"] == "S1")
        self.assertEqual((r["etat"], r["observe_ce_mois"]), ("à valider", True))
        self.assertEqual(load(self.p / "inputs/strategie-validee.json")[0]["version"], "v1")
        self.assertTrue(any("deux fois" in a for a in b["alertes"]))

    # ── deux cycles ─────────────────────────────────────────────────────────────────────
    def test_deux_cycles_valident_une_hypothese(self):
        b, ident = self.premier_cycle()
        f = self.fiche(b, ident)
        self.assertEqual(f["verdict"]["verdict"], "non testée")
        self.assertEqual(f["manquants"], [])
        paquet = load(self.fichier.parent / "transmissions/team-redaction.json")["actions"]
        self.assertEqual([(x["id"], x["nouveau"]) for x in paquet], [(ident, True)])
        self.assertTrue(all(paquet[0][k] for k in boucle.REQUIS))

        self.entrees(M2, "v2", events=[self.accord, self.ligne])
        self.releve(M2, reponses(M2, "q1", 9, jour=25), reponses(M2, "q2", 0, jour=25))
        b = self.passer(M2)
        f = self.fiche(b, ident)
        self.assertEqual((f["deploye_le"], f["hypothese"], f["verification_le"]), ("2026-09-02", self.constat["hypothesis"], "2026-09-20"))
        self.assertEqual((f["verdict"]["verdict"], f["verdict"]["mesure"]), ("validée", 1))
        self.assertEqual([v["verdict"] for v in f["verdicts"]], ["non testée", "validée"])
        self.assertEqual(self.statuts(b), {"q1": "corrigé", "q2": "connu"})
        gain = next(x for x in b["evolutions"]["ia"] if x["question"] == "q1")
        self.assertEqual((gain["sens"], gain["rapprochement"]["actions"]), ("gain", [ident]))
        e = b["enseignements"][0]
        self.assertEqual((e["portee"], e["etat"], e["verdict"]), ("client", "à valider", "validée"))

        self.entrees(M3, "v2")  # Aucun relevé : le bilan rendu reste, rien n'est déclaré corrigé ni perdu.
        b = self.passer(M3)
        self.assertEqual(self.fiche(b, ident)["verdict"], f["verdict"])
        self.assertEqual(self.statuts(b), {"q1": "corrigé", "q2": "non recontrôlé"})
        self.assertEqual(len(b["enseignements"]), 1)

    def test_hypothese_invalidee_et_priorite_revue(self):
        _, ident = self.premier_cycle()
        self.entrees(M2, "v2", events=[self.accord, self.ligne])
        self.releve(M2, reponses(M2, "q1", 0, jour=25), reponses(M2, "q2", 0, jour=25))
        b = self.passer(M2)
        self.assertEqual(self.fiche(b, ident)["verdict"]["verdict"], "invalidée")
        self.assertTrue(next(r for r in b["revisions"] if r["action"] == ident)["proposition"].startswith("Revoir l'hypothèse"))

    def test_attente_figee_a_la_mise_en_ligne(self):
        _, ident = self.premier_cycle()
        for hypothese in (None, "Réécrite après coup."):
            constat = dict(self.constat, hypothesis=hypothese or self.constat["hypothesis"])
            self.entrees(M2, "v2", events=[self.accord, self.ligne], findings=[constat])
            b = self.passer(M2)
        f = self.fiche(b, ident)
        self.assertEqual(f["hypothese"], self.constat["hypothesis"])
        self.assertTrue(f["ecarts"])

    # ── résultats indécidables ──────────────────────────────────────────────────────────
    def indecidable(self, *lots, total=30, **k):
        _, ident = self.premier_cycle(total)
        self.entrees(M2, "v2", **{"events": [self.accord, self.ligne], **k})
        if lots:
            self.releve(M2, *lots)
        b = self.passer(M2, "2026-10-02T09:00:00")
        v = self.fiche(b, ident)["verdict"]
        self.assertEqual(v["verdict"], "indécidable", v)
        self.assertEqual(b["enseignements"][0]["etat"], "indécidable, à remesurer")
        with self.assertRaisesRegex(ValueError, "indécidable"):
            enseignements.decider(self.p, self.cfg, self.doc, b["enseignements"][0]["id"], "retenir", None, "ok", None, None, "2026-10-02")
        self.assertIn(v["raison"], (self.fichier.parent / "boucle.md").read_text(encoding="utf-8"))
        return v["raison"], b

    def test_sans_releve(self):
        raison, b = self.indecidable()
        self.assertIn("Aucun relevé", raison)
        self.assertEqual(set(self.statuts(b).values()), {"non recontrôlé"})

    def test_echantillon_reduit(self):
        self.assertIn("Moins de 30", self.indecidable(reponses(M2, "q1", 2, 5, 25), reponses(M2, "q2", 1, 5, 25), total=5)[0])

    def test_citation_isolee(self):
        """1 citation sur 30 après 0 sur 30 : le hasard suffit à l'expliquer. 5 sur 30 : non."""
        self.assertIn("variation", self.indecidable(reponses(M2, "q1", 1, jour=25), reponses(M2, "q2", 0, jour=25))[0])
        self.assertAlmostEqual(boucle.hasard(0, 30, 1, 30), 0.5)
        self.assertGreater(boucle.hasard(0, 30, 4, 30), 0.05)
        self.assertLess(boucle.hasard(0, 30, 5, 30), 0.05)

    def test_releve_en_panne(self):
        """Un crédit épuisé rend des erreurs : ni absence, ni changement de questionnaire."""
        raison, b = self.indecidable(*(reponses(M2, q, 0, jour=25, statut="erreur", texte=None, modele=None, citations=None) for q in ("q1", "q2")))
        self.assertIn("Aucun relevé", raison)
        self.assertEqual((b["geo"]["etat"], b["etapes"][2]["etat"]), ("non mesuré", "non mesuré"))
        self.assertEqual({r for x in b["evolutions"]["ia"] for r in x["raisons"]}, {"aucune réponse exploitable"})
        self.assertEqual((b["panel"]["chatgpt"]["etat"], set(self.statuts(b).values())), ("non mesuré ce mois", {"non recontrôlé"}))

    def test_releve_plus_gros(self):
        """2 réponses sur 30 après un relevé de 5 : la taille du relevé suffit à expliquer ce domaine."""
        self.entrees(M1)
        self.releve(M1, reponses(M1, "q1", 0, 5))
        self.passer(M1)
        self.entrees(M2)
        self.releve(M2, reponses(M2, "q1", 0, 28), reponses(M2, "q1", 0, 2, 16, autres=("rare.test",)))
        b = self.passer(M2)
        self.assertEqual([(s["domaine"], s["net"]) for s in b["nouvelles_sources"]], [("rare.test", False)])

    def test_question_retiree(self):
        raison, b = self.indecidable(reponses(M2, "q1", 9, jour=25))
        self.assertIn("retirées", raison)
        self.assertEqual(self.statuts(b)["q2"], "non recontrôlé")
        self.assertEqual(b["panel"]["chatgpt"]["retirees"], ["q2"])

    def test_modele_change(self):
        raison, b = self.indecidable(*(reponses(M2, q, 9, jour=25, modele="modele-b") for q in ("q1", "q2")))
        self.assertIn("conditions de mesure changées", raison)
        self.assertEqual(set(self.statuts(b).values()), {"non recontrôlé"})
        self.assertTrue(b["panel"]["chatgpt"]["conditions_changees"])
        self.assertEqual({x["sens"] for x in b["evolutions"]["ia"]}, {"non comparable"})
        self.assertEqual(b["nouvelles_sources"], [])

    def test_deux_modifications_sur_la_page(self):
        _, ident = self.premier_cycle()
        autre = dict(key="titre", urls=[OFFRE], proof=["note"], action="Changer le titre", hours=1, expected_version="v2")
        self.entrees(M2, "v2", events=[self.accord, self.ligne], findings=[autre])
        self.passer(M2)
        t = self.dossier("titre")
        self.entrees(M2, "v2", findings=[autre], events=[self.accord, self.ligne, self.evenement(t, "accepted", "2026-09-03"), self.evenement(t, "deployed", "2026-09-04", version="v2")])
        self.releve(M2, reponses(M2, "q1", 9, jour=25), reponses(M2, "q2", 9, jour=25))
        b = self.passer(M2)
        v = self.fiche(b, ident)["verdict"]
        self.assertEqual((v["verdict"], v["mesure"]), ("indécidable", 2))
        self.assertIn(t["id"], v["raison"])

    def test_garde_fous_du_verdict(self):
        """Une seule condition change à chaque cas. Sans elle, l'hypothèse serait validée."""
        q = dict(moteur="chatgpt", question="q1", protocole="p", reponses=30)
        fiche = dict(id="A", deploye_le="2026-09-02", hypothese="H", verification_le="2026-09-20", metrique_cible=dict(metrique=boucle.METRIQUE, cible=1), questions=[q], urls=[OFFRE])
        t = dict(id="A", urls=[OFFRE], state="à mesurer", decision="attendre", observed_value=None, measured_on=None)
        x = dict(q, du="2026-09-25", au="2026-09-25", etat="citée", citees=9, exploratoire=False, conditions_inconnues=[])
        def lire(f={}, d={}, o={}, asof="2026-10-01"):
            dossier = dict(t, **d)
            v = boucle.juger(dict(fiche, **f), dossier, [dict(x, **o)], [dossier], M2, asof)
            return v["verdict"], v["raison"]
        self.assertEqual(lire()[0], "validée")
        for verdict, mot, k in (("en cours", "2026-09-20", dict(asof="2026-09-19")), ("indécidable", "échéance", dict(o=dict(du="2026-09-10", au="2026-09-15"))),
                                ("indécidable", "cheval", dict(o=dict(du="2026-09-01"))), ("indécidable", "inconnues", dict(o=dict(conditions_inconnues=["memoire"]))),
                                ("indécidable", "Aucune hypothèse", dict(f=dict(hypothese=None))), ("invalidée", "Régression", dict(d=dict(state="régression observée")))):
            vu = lire(**k)
            self.assertEqual(vu[0], verdict, k)
            self.assertIn(mot, vu[1])

    def test_reference_saute_un_mois_en_panne(self):
        for mois, lot in ((M1, reponses(M1, "q1", 0)), (M2, reponses(M2, "q1", 0, statut="erreur", texte=None, citations=None)), (M3, reponses(M3, "q1", 9))):
            self.entrees(mois)
            self.releve(mois, lot)
            b = self.passer(mois)
        self.assertEqual([(x["sens"], x["de"]) for x in b["evolutions"]["ia"]], [("gain", M1)])

    def test_rien_ne_part_sans_accord(self):
        self.entrees(M1)
        self.releve(M1, reponses(M1, "q1", 0))
        self.passer(M1)
        self.entrees(M1, findings=[self.manuel(self.dossier())])
        b = self.passer(M1)
        self.assertEqual(self.fiche(b, self.dossier()["id"])["manquants"], [])
        self.assertEqual(set(b["transmissions"]), {"team-strategie"})
        self.assertTrue(all(x["etat"] == "à valider" for x in b["transmissions"]["team-strategie"]))

    def test_verdict_change_garde_l_historique(self):
        f = dict(id="A", fige=True, portee="s", deploye_le="2026-09-02", titre="T", urls=[OFFRE], hypothese="H", hypothese_ref=None, etat_initial=None, metrique_cible=None, preuve=["p"],
                 verdict=dict(verdict="validée", raison="r1", mesure=1))
        un = boucle.enseignements("atelier", [f], [], M2, [])
        accord = [dict(id=un[0]["id"], decision="retenu", verdict="validée", portee="client")]
        self.assertEqual(boucle.enseignements("atelier", [f], accord, M2, un)[0]["etat"], "retenu")
        deux = boucle.enseignements("atelier", [dict(f, verdict=dict(verdict="invalidée", raison="r2", mesure=0))], accord, M3, un)
        self.assertEqual([(h["mois"], h["verdict"]) for h in deux[0]["historique"]], [(M2, "validée")])
        self.assertEqual((len(deux), deux[0]["etat"]), (1, "à revoir, le verdict a changé"))

    # ── résultats commerciaux ───────────────────────────────────────────────────────────
    def test_vente_signee_apres_le_mois_de_la_demande(self):
        import jeu_ia
        cfg = jeu_ia.installer(self.p, load(self.p / "config.json"))
        def passer(mois, le):
            fichier = engine.run(self.p, cfg, mois, now_in(cfg, le + "T12:00:00"))
            return load(fichier)["boucle"], (fichier.parent / "boucle.md").read_text(encoding="utf-8")
        aout, _ = passer(M1, "2026-09-05")
        self.assertEqual((aout["commercial"]["cohortes"][0]["lignes"]["directe"]["clients"], aout["commercial"]["cohortes"][0]["ecarts"]), (0, {}))
        sept, texte = passer(M2, "2026-10-05")
        c = sept["commercial"]["cohortes"][0]
        self.assertEqual((c["mois"], c["close"], c["ecarts"]["directe"], c["lignes"]["directe"]["ca"]), (M1, False, {"clients": 1}, {"EUR": 1200}))
        self.assertIn("mois antérieurs ayant évolué : 2026-08", sept["etapes"][7]["resume"])
        self.assertIn("clients +1", texte)
        self.assertEqual([x["premiere_lecture"] for x in sept["commercial"]["cohortes"]], [False, True])
        octobre, _ = passer(M3, "2026-12-15")
        c = octobre["commercial"]["cohortes"][0]
        self.assertEqual((c["close"], c["nouvellement_close"], c["ecarts"]), (True, True, {}))

    def test_sans_crm(self):
        self.entrees(M1)
        b = self.passer(M1)
        self.assertEqual((b["commercial"]["cohortes"], b["etapes"][7]["etat"]), ([], "non mesuré"))

    # ── panel, questions, sources ───────────────────────────────────────────────────────
    def test_nouvelles_questions_et_sources(self):
        self.entrees(M1, gsc=[{"url": OFFRE, "date": "2026-08-03", "query": "comment réparer un cadre", "clicks": 0, "impressions": 4}])
        self.releve(M1, reponses(M1, "q1", 1))
        b = self.passer(M1)
        self.assertEqual((b["nouvelles_questions"], b["nouvelles_sources"]), ([], []))  # Premier relevé : une base.
        self.entrees(M2, gsc=[{"url": OFFRE, "date": "2026-09-03", "query": q, "clicks": 0, "impressions": n} for q, n in
                              (("comment réparer un cadre", 5), ("quel prix pour un cadre", 7), ("atelier cadre", 9))])
        self.releve(M2, reponses(M2, "q1", 1, autres=("annuaire.test", "journal.test", "maison-sud.test")), reponses(M2, "q3", 1, autres=("revue.test",)))
        b = self.passer(M2)
        self.assertEqual({(q["question"], q["origine"]) for q in b["nouvelles_questions"]}, {("q3", "questionnaire"), ("quel prix pour un cadre", "Search Console")})
        self.assertEqual({s["domaine"]: s["nature"] for s in b["nouvelles_sources"]}, {"journal.test": "tierce", "maison-sud.test": "concurrent"})
        self.assertTrue(all(s["net"] for s in b["nouvelles_sources"]))

    def test_probleme_revenu(self):
        for mois, cites in ((M1, 0), (M2, 4), (M3, 0)):
            self.entrees(mois)
            self.releve(mois, reponses(mois, "q1", cites))
            b = self.passer(mois)
        self.assertEqual(self.statuts(b), {"q1": "revenu"})
        self.assertEqual(b["evolutions"]["ia"][0]["sens"], "perte")

    def test_reponse_non_determinee(self):
        """Des citations non enregistrées ne valent pas une absence."""
        self.entrees(M1)
        self.releve(M1, reponses(M1, "q1", 0, citations=None))
        b = self.passer(M1)
        self.assertEqual(b["geo"]["questions"][0]["etat"], "inconnu")
        self.assertEqual((b["constats"], self.statuts(b)), ([], {}))

    # ── doublons ────────────────────────────────────────────────────────────────────────
    def test_rejouer_ne_duplique_rien(self):
        _, ident = self.premier_cycle()
        n = len(revisions(self.p, M1))
        avant = self.fichier.read_bytes()
        self.passer(M1)
        self.assertEqual((len(revisions(self.p, M1)), self.fichier.read_bytes()), (n, avant))
        self.releve("copie", reponses(M1, "q1", 0), reponses(M1, "q2", 0))  # Le même relevé déposé deux fois.
        b = self.passer(M1)
        self.assertEqual({x["question"]: x["reponses"] for x in b["geo"]["questions"]}, {"q1": 30, "q2": 30})
        self.assertEqual(sum(f["id"] == ident for f in b["actions"]), 1)
        self.assertEqual(len([t for t in self.doc["decisions"]["tickets"] if t["key"] == boucle.CLE]), 1)
        self.entrees(M2)
        b = self.passer(M2)
        self.assertEqual([x["nouveau"] for x in b["transmissions"]["team-redaction"]], [False])
        self.assertEqual(len(b["problemes"]["passages"]), 2)

    def test_engagement_rapproche_compte_une_fois(self):
        _, ident = self.premier_cycle()
        t = self.dossier()
        save(self.p / "inputs/strategie-validee.json", [dict(id="S1", action="Refondre l'offre", critere="Tarif en ligne", source="roadmap", version="v1", validation="2026-08-02", target=OFFRE, ticket=ident, scope=t["scope"])])
        b = self.passer(M1)
        self.assertEqual([f["id"] for f in b["actions"] if f["engagement"] == "S1"], [ident])

    def test_consultation_garde_les_constats(self):
        self.entrees(M1)
        self.releve(M1, reponses(M1, "q1", 0))
        self.passer(M1)
        plan = performance.consult(self.p, self.cfg, M1, now_in(self.cfg, "2026-08-31T21:00:00"), "plan").read_text(encoding="utf-8")
        self.assertIn("Lire les sources citées", plan)

    def test_fiche_incomplete_retenue(self):
        self.entrees(M1, findings=[dict(key="note", urls=[GUIDE], proof=["note"], action="Changer", hours=1)])
        self.passer(M1)
        t = self.dossier("note")
        self.entrees(M1, findings=[dict(key="note", urls=[GUIDE], proof=["note"], action="Changer", hours=1)], events=[self.evenement(t, "accepted", "2026-08-31")])
        b = self.passer(M1)
        self.assertEqual(b["bloquees"], [dict(action=t["id"], manquants=["etat_initial", "hypothese", "metrique_cible", "verification_le"])])
        self.assertNotIn("team-redaction", b["transmissions"])

    def test_registre_technique_absent(self):
        self.premier_cycle()
        os.environ["SEOKB_REGISTRE_TECHNIQUE"] = str(self.racine / "absent.py")
        self.addCleanup(os.environ.pop, "SEOKB_REGISTRE_TECHNIQUE", None)
        self.entrees(M2)
        b = self.passer(M2)
        self.assertEqual(set(self.statuts(b).values()), {"non recontrôlé"})
        self.assertTrue(any("introuvable" in a for a in b["alertes"]))

    # ── enseignements ───────────────────────────────────────────────────────────────────
    def valide(self):
        self.premier_cycle()
        self.entrees(M2, "v2", events=[self.accord, self.ligne])
        self.releve(M2, reponses(M2, "q1", 9, jour=25), reponses(M2, "q2", 9, jour=25))
        return self.passer(M2)["enseignements"][0]["id"]

    def test_portee_client(self):
        ident = self.valide()
        coffre = self.racine / "coffre"
        (coffre / "wiki").mkdir(parents=True)
        cfg = dict(self.cfg, coffre=str(coffre))
        args = (self.p, cfg, self.doc, ident, "retenir", None, "oui, on garde", None, None, "2026-10-01")
        f = enseignements.decider(*args)
        self.assertEqual(f, enseignements.decider(*args[:-1], "2026-10-05"))  # Le même accord ne crée pas deux fiches.
        self.assertTrue(f.is_relative_to(coffre))
        self.assertEqual(len(load(self.p / "enseignements/decisions.json")), 1)
        self.assertEqual(list((self.vault / "wiki/preuves").iterdir()), [])
        e = self.passer(M2)["enseignements"][0]
        self.assertEqual((e["etat"], e["portee"]), ("retenu", "client"))

    def test_portee_generalisable(self):
        ident = self.valide()
        base = (self.p, self.cfg, self.doc, ident, "retenir", "généralisable", "oui")
        for hypothese, enonce in ((None, "Un tarif daté aide."), ("H-999", "Un tarif daté aide."), ("H-001", None), ("H-001", "Chez Atelier Nord, un tarif aide."), ("H-001", "Voir atelier.test.")):
            with self.assertRaises(ValueError):
                enseignements.decider(*base, hypothese, enonce, "2026-10-01")
        self.assertFalse((self.p / "enseignements").exists())
        avant = (self.vault / "wiki/hypotheses.md").read_bytes()
        texte = enseignements.decider(*base, "H-001", "Un tarif daté obtient plus de citations.", "2026-10-01").read_text(encoding="utf-8")
        self.assertEqual(avant, (self.vault / "wiki/hypotheses.md").read_bytes())
        self.assertIsNone(re.search(r"atelier", texte, re.I))
        self.assertIn("État : candidat", texte)
        self.assertEqual(enseignements.appuis("H-001", "autre-projet", "validée"), {"validée": 2, "invalidée": 0})

    def test_commande(self):
        ident = self.valide()
        for args in (["boucle"], ["enseignement", ident, "rejeter", "--message", "non"]):
            self.assertEqual(performance.main(["--root", str(self.racine), "atelier", *args, "--month", M2, "--at", "2026-10-01T09:00:00"]), 0)
        self.assertEqual(load(revisions(self.p, M2)[-1])["boucle"]["enseignements"][0]["etat"], "rejeté")


if __name__ == "__main__":
    unittest.main()
