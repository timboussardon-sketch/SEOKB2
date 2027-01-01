"""Régressions des profils éditoriaux, sans accès externe ni article réel."""
import json
import sys
import shutil
import unittest
from uuid import uuid4
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2] / "distribution/skills/team-redaction"
sys.path.insert(0, str(ROOT / "scripts"))
import editorial as e


class ProfileTest(unittest.TestCase):
    def setUp(self):
        t = TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.p = Path(t.name).resolve() / "projet test"
        self.config = self.p / e.CONFIG
        self.config.parent.mkdir(parents=True)
        self.log = self.p / ".editorial/missions/test/journal.jsonl"
        for name in ["data","texte","original","avis","trace","rendu","sources"]:
            (self.p / name).write_text(name if name != "avis" else "CONFORME", encoding="utf8")
        self.set_profile("ymyl_juridique")

    def set_profile(self, name):
        self.config.write_text("version: 1\nprofile: " + name + "\n")

    def call(self, action, **options):
        return e.run(self.p, "test", action, **options)

    def start(self, op="creation", **kw):
        return self.call("start", operation=op, **kw)

    def author(self):
        return self.call("assign", role="redacteur", agent="Auteur")

    def test_articles_recours_remis_au_redacteur(self):
        self.start()
        articles = self.author()["articles_reference"]
        self.assertEqual(len(articles), 5)
        for name, content in articles.items():
            self.assertEqual(content, (ROOT / "references/profiles/ymyl_juridique" / name).read_text())
        task = self.reader()
        self.assertNotIn("articles_reference", task)
        self.assertNotIn("regle_phrases_completes", task)

    def audit(self, **kw):
        return self.call("assign", role="auditeur-omissions", agent="O", stage="omissions",
                         file="texte", sources="sources", **{"render": "rendu", **kw})

    def audit_data(self, agent="O", **kw):
        return self.call("assign", role="auditeur-omissions", agent=agent, stage="omissions-donnees",
                         file="data", sources="sources", **kw)

    def ask(self, phase="data", **kw):
        if phase == "final":
            self.answer(self.audit(**kw))
        else:
            self.answer(self.audit_data(**kw))
        return self.call("assign", role="verificateur", agent="V", stage=phase,
                         file="data" if phase=="data" else "texte", sources="sources",
                         **({"render": "rendu", **kw} if phase == "final" else kw))

    def answer(self, task, verdict="CONFORME"):
        (self.p/"avis").write_text(verdict, encoding="utf8")
        if task["phase"] == e.COMPREHENSION:
            first = verdict.splitlines()[0]
            passage = (self.p/task["files"]["rendu"]["path"]).read_text()
            evidence = self.reading_evidence(passage)
            if first != "CONFORME":
                evidence["introduction"] = {"verdict": first, "motif": "Difficulté établie"}
            (self.p/"trace").write_text(json.dumps(evidence), encoding="utf8")
        return self.call("review", stage=task["phase"], agent=task["agent"], token=task["token"],
                         answer="avis",trace="trace")

    def reading_evidence(self, passage="rendu"):
        answers = {
            key: {"question": "Question utile " + key, "reponse": "Réponse expliquée " + key, "passage": passage}
            for key in ("compris", "verification", "condition", "limite")
        }
        return {phase: {"verdict": "CONFORME", "reponses": answers} for phase in ("introduction", "page")}

    def reader(self, agent=None, **kw):
        agent = agent or str(uuid4())
        return self.call("assign", role=e.READER, stage=e.COMPREHENSION, agent=agent,
                         file="texte", **{"render": "rendu", **kw})

    def rewrite(self, **kw):
        return self.call("rewrite", agent="Auteur", file="texte", render="rendu", trace="trace", **kw)

    def check(self, phase="final"):
        return self.call("validate", stage=phase, file="data" if phase=="data" else "texte",
                         render="rendu" if phase=="final" else None)

    def prepare(self):
        self.start()
        self.author()
        self.answer(self.ask())
        self.check("data")
        self.rewrite(original="original")

    def test_standard(self):
        self.set_profile("standard")
        self.assertEqual(self.start()["specifications"],{})
        packet = self.author()
        self.assertFalse(packet["controles_requis"])
        self.assertIn("Aucun sous-entendu", packet["regle_phrases_completes"])
        self.check("data")
        self.check()

    def test_config_refused(self):
        for s in [None,"", "profile: standard", "version: 1\nprofile: extra", "version: 1\nprofile: []",
                  "version: 2\nprofile: standard", "version: 1\nprofile: standard\nprofile: standard",
                  "version: 1\nprofile: standard\nfoo: bar"]:
            if s is None:
                self.config.unlink()
            else:
                self.config.write_text(s)
            with self.subTest(s=s), self.assertRaises(ValueError):
                self.start()
        self.assertTrue(all(json.loads(x)["etat"]=="BLOQUÉ" for x in self.log.read_text().splitlines()))

    def test_juridique_exige_des_avis_independants_sur_la_meme_version(self):
        self.prepare()
        final = self.call("assign", role="verificateur", agent="V", stage="final", file="texte", sources="sources", render="rendu")
        self.answer(final)
        with self.assertRaises(ValueError):
            self.check()
        with self.assertRaises(ValueError):
            self.call("assign", role="auditeur-omissions", agent="V", stage="omissions", file="texte", sources="sources")
        self.answer(self.audit(), "CRITIQUE\nDestinataire absent dans le passage.")
        with self.assertRaises(ValueError):
            self.check()
        self.answer(self.audit())
        with self.assertRaisesRegex(ValueError, e.COMPREHENSION):
            self.check()
        self.answer(self.reader())
        self.check()

    def test_no_start(self):
        with self.assertRaises(ValueError):
            self.author()
        with self.assertRaises(ValueError):
            self.check()

    def test_configuration_drift(self):
        self.prepare()
        self.answer(self.ask("final"))
        self.set_profile("standard")
        for call in [self.author,self.check]:
            with self.assertRaises(ValueError):
                call()

    def test_spec_drift(self):
        tmp = self.p/"copie"
        shutil.copytree(e.HOME/"references", tmp/"references")
        with patch.object(e,"HOME",tmp):
            self.start()
            doc = next(tmp.glob("references/profiles/ymyl_juridique/*.md"))
            doc.write_text("substitution")
            with self.assertRaises(ValueError):
                self.author()
            doc.unlink()
            with self.assertRaises(ValueError):
                self.author()

    def test_roles_and_operations(self):
        for op in e.OPERATIONS:
            m = e.run(self.p, op,"start",operation=op,original="original")
            self.assertEqual(len(m["specifications"]),3)
            for i,role in enumerate(e.ROLES[1:]):
                msg=e.run(self.p,op,"assign",role=role,agent=str(i))
                self.assertEqual(msg["specifications"],m["specifications"])
                self.assertTrue(msg["consigne"])
                self.assertIn("Aucun sous-entendu", msg["regle_phrases_completes"])
        self.assertEqual(self.call_other("creation")["operation"],"creation")

    def call_other(self,m):
        return e.run(self.p,m,"resume")

    def test_existing_page_original(self):
        with self.assertRaises(ValueError):
            self.start("reecriture")
        self.assertIn("non vérifiable",self.start("mise-a-jour",original_absent="non conservé")["limite"])

    def test_original_preserved(self):
        a=self.start("optimisation",original="original")
        (self.p/"original").write_text("changement")
        self.assertEqual((self.p/a["original"]["path"]).read_text(),"original")

    def test_independence(self):
        self.start()
        self.author()
        with self.assertRaises(ValueError):
            self.call("assign",role="verificateur",agent="Auteur",stage="data",file="data",sources="sources")

    def test_blockers(self):
        self.start()
        self.author()
        for phase in e.GATES:
            with self.assertRaises(ValueError):
                self.check(phase)
            for v in e.VERDICTS[1:]:
                self.answer(self.ask(phase),v+"\nMotif documenté")
                with self.assertRaises(ValueError):
                    self.check(phase)
            self.answer(self.ask(phase))
            if phase == "final":
                self.answer(self.reader())
            self.check(phase)
            if phase=="data":
                self.rewrite(original="original")
        events=[json.loads(x) for x in self.log.read_text().splitlines()]
        self.assertEqual(len([x for x in events if x["action"]=="review" and x.get("phase") in e.GATES]),8)
        self.assertTrue(all(x["profil"]=="ymyl_juridique" for x in events))

    def test_no_silent_approval(self):
        self.prepare()
        ticket=self.ask("final")
        for v in ["VALIDÉ","CONFORME\nCRITIQUE","CONFORME."]:
            with self.assertRaises(ValueError):
                self.answer(ticket,v)
        with self.assertRaises(ValueError):
            self.check()
        self.answer(ticket)
        self.answer(self.reader())
        self.check()
        with self.assertRaises(ValueError):
            self.answer(ticket)
        self.ask("final")
        with self.assertRaises(ValueError):
            self.check()

    def test_late_edit(self):
        self.prepare()
        self.answer(self.ask("final"))
        (self.p/"texte").write_text("retouche")
        with self.assertRaises(ValueError):
            self.check()
        self.rewrite()
        with self.assertRaises(ValueError):
            self.check()
        self.answer(self.ask("final"))
        self.answer(self.reader())
        self.check()
        (self.p/"data").write_text("autre donnée")
        with self.assertRaises(ValueError):
            self.check()

    def test_render_and_sources(self):
        self.prepare()
        self.answer(self.ask("final",render="rendu"))
        self.answer(self.reader())
        self.check()
        for f in ["rendu","sources"]:
            (self.p/f).write_text("différent")
            with self.assertRaises(ValueError):
                self.check()
            (self.p/f).write_text(f)

    def test_pending_drift(self):
        self.start()
        ticket=self.ask()
        (self.p/"data").write_text("correction")
        with self.assertRaises(ValueError):
            self.answer(ticket)
        with self.assertRaises(ValueError):
            self.check("data")

    def test_outside_project(self):
        self.start()
        with self.assertRaises(ValueError):
            self.call("assign",stage="data",file="../ailleurs",role="verificateur",agent="V",sources="sources")
        with self.assertRaises(ValueError):
            e.run(self.p,"../ailleurs","start",operation="creation")

    def test_complete_text_can_stay_identical(self):
        self.start("reecriture",original="texte")
        self.author()
        self.answer(self.ask())
        self.check("data")
        self.rewrite()
        self.answer(self.ask("final"))
        self.answer(self.reader())
        self.check()
        self.assertEqual((self.p/"texte").read_text(),"texte")

    def test_donnees_exigent_l_auditeur(self):
        self.start()
        self.author()
        self.answer(self.call("assign", role="verificateur", agent="V", stage="data", file="data", sources="sources"))
        with self.assertRaises(ValueError):
            self.check("data")
        self.answer(self.audit_data(), "CRITIQUE\nCondition applicable absente des données.")
        with self.assertRaises(ValueError):
            self.check("data")
        self.answer(self.audit_data())
        self.check("data")
        events = [json.loads(x) for x in self.log.read_text().splitlines()]
        self.assertTrue(any(x.get("controle_omissions_donnees") for x in events if x["action"] == "validate"))

    def test_auditeur_donnees_independant(self):
        self.start()
        self.author()
        self.answer(self.call("assign", role="verificateur", agent="V", stage="data", file="data", sources="sources"))
        for agent in ("V", "Auteur"):
            with self.subTest(agent=agent), self.assertRaises(ValueError):
                self.audit_data(agent=agent)
        with self.assertRaises(ValueError):
            self.call("assign", role="verificateur", agent="V2", stage="omissions-donnees", file="data", sources="sources")

    def test_donnees_corrigees_recontrolees(self):
        self.start()
        self.author()
        self.answer(self.ask())
        self.check("data")
        (self.p/"data").write_text("donnée corrigée", encoding="utf8")
        self.answer(self.call("assign", role="verificateur", agent="V", stage="data", file="data", sources="sources"))
        with self.assertRaises(ValueError):
            self.check("data")
        self.answer(self.audit_data())
        self.check("data")

    def test_mission_ouverte_avant_le_controle_des_donnees(self):
        self.start()
        etat = self.p/".editorial/missions/test/etat.json"
        state = json.loads(etat.read_text())
        state.pop("omissions_donnees")
        etat.write_text(json.dumps(state))
        self.author()
        self.answer(self.call("assign", role="verificateur", agent="V", stage="data", file="data", sources="sources"))
        self.check("data")
        self.rewrite(original="original")
        self.answer(self.ask("final"))
        self.answer(self.reader())
        self.check()

    def test_portes_annoncees(self):
        portes = self.start()["portes"]
        self.assertIn("auditeur-omissions (omissions-donnees)", portes["data"])
        self.assertIn("auditeur-omissions (omissions)", portes["final"])
        self.assertIn(e.READER, portes["final"])

    def test_modeles_du_juge_premier_avis_et_reprise(self):
        for profil in ("standard", "ymyl_juridique"):
            with self.subTest(profil=profil):
                self.set_profile(profil)
                e.run(self.p, profil, "start", operation="creation")
                auteur = e.run(self.p, profil, "assign", role="redacteur", agent="auteur")
                self.assertNotIn("lancement", auteur)
                with self.assertRaisesRegex(ValueError, "Juge contenu"):
                    e.run(self.p, profil, "assign", role="juge-contenu", agent="auteur")
                for session in ("juge-initial", "juge-apres-correction"):
                    e.run(self.p, profil, "resume")
                    mandat = e.run(self.p, profil, "assign", role="juge-contenu", agent=session)
                    lancement = mandat["lancement"]
                    self.assertEqual(lancement["claude"], {"subagent_type": "juge-contenu", "model": "sonnet"})
                    self.assertEqual(lancement["codex"], {
                        "agent_type": "juge-contenu", "model": "gpt-6.1-sol",
                        "model_reasoning_effort": "low", "fork_turns": "none"})
                    self.assertIn("sans changer de modèle", lancement["si_indisponible"])
                    log = self.p / ".editorial/missions" / profil / "journal.jsonl"
                    trace = json.loads(log.read_text(encoding="utf8").splitlines()[-1])
                    self.assertEqual(trace["lancement"], lancement)
                    self.assertEqual(trace["agent"], session)
                with self.assertRaisesRegex(ValueError, "Juge contenu"):
                    e.run(self.p, profil, "assign", role="verificateur", agent="juge-initial")
                controle = e.run(self.p, profil, "assign", role="verificateur", agent="verification")
                self.assertNotIn("lancement", controle)

    def test_lecture_aveugle_et_independante(self):
        self.start()
        self.author()
        with self.assertRaisesRegex(ValueError, "indépendamment"):
            self.reader(agent="Auteur")
        with self.assertRaisesRegex(ValueError, "seulement"):
            self.reader(sources="sources")
        task = self.reader()
        self.assertEqual(set(task["paquet_lecteur"]), {"consigne", "rendu", "introduction"})
        self.assertNotIn("sources", task["files"])
        with self.assertRaisesRegex(ValueError, "Nouvelle session"):
            self.reader(agent=task["agent"])
        with self.assertRaisesRegex(ValueError, "déjà affectée"):
            self.call("assign", role="juge-contenu", agent=task["agent"])
        self.answer(task)

    def test_reformulation_tardive_rouvre_la_lecture(self):
        self.prepare()
        self.answer(self.ask("final"))
        self.answer(self.reader(), "À CORRIGER\nLe lecteur comprend que la facture est mensuelle.")
        with self.assertRaisesRegex(ValueError, e.COMPREHENSION):
            self.check()
        self.answer(self.reader())
        self.check()
        self.rewrite()
        self.answer(self.ask("final"))
        with self.assertRaisesRegex(ValueError, e.COMPREHENSION):
            self.check()

    def test_rewrite_exige_la_trace_de_francais_sur_le_rendu(self):
        self.prepare()
        with self.assertRaisesRegex(ValueError, "Chemin requis"):
            self.call("rewrite", agent="Auteur", file="texte", render="rendu")
        with self.assertRaisesRegex(ValueError, "Séparer la trace"):
            self.call("rewrite", agent="Auteur", file="texte", render="rendu", trace="rendu")

    def test_une_introduction_incomprise_bloque_la_lecture(self):
        self.prepare()
        reader = self.reader()
        (self.p/"avis").write_text("CONFORME", encoding="utf8")
        evidence = self.reading_evidence()
        evidence["introduction"] = {"verdict": "À CORRIGER", "motif": "Condition qui change la réponse incomprise"}
        (self.p/"trace").write_text(json.dumps(evidence), encoding="utf8")
        with self.assertRaisesRegex(ValueError, "incompatible"):
            self.call("review", stage=e.COMPREHENSION, token=reader["token"], agent=reader["agent"],
                      answer="avis", trace="trace")

    def test_comprehension_rejette_un_verdict_nu_ou_un_passage_invente(self):
        self.prepare()
        reader = self.reader()
        (self.p/"avis").write_text("CONFORME", encoding="utf8")
        for trace, message in (
            ("CONFORME", "Trace de compréhension JSON"),
            ('{"page":{"verdict":"CONFORME"}}', "Deux lectures distinctes"),
            ('{"introduction":{"verdict":"CONFORME"},"page":{"verdict":"CONFORME"}}', "Quatre réponses"),
            (json.dumps(self.reading_evidence("citation inventée")), "Passage non retrouvé"),
        ):
            (self.p/"trace").write_text(trace, encoding="utf8")
            with self.assertRaisesRegex(ValueError, message):
                self.call("review", stage=e.COMPREHENSION, token=reader["token"], agent=reader["agent"],
                          answer="avis", trace="trace")
        self.answer(reader)

    def test_reopened_data_requires_a_new_final_review(self):
        self.prepare()
        self.answer(self.ask("final"))
        self.answer(self.reader())
        self.check("final")

        reopened = self.audit_data()
        with self.assertRaisesRegex(ValueError, "Contrôle des données manquant"):
            self.check("final")
        self.answer(reopened, "CRITIQUE")
        with self.assertRaisesRegex(ValueError, "Avis conforme manquant : omissions-donnees"):
            self.check("data")

        self.answer(self.audit_data())
        self.check("data")
        with self.assertRaisesRegex(ValueError, "Nouvelle réécriture à vérifier"):
            self.check("final")

    def test_lecture_refuse_la_session_ou_le_jeton_d_un_autre_controle(self):
        self.prepare()
        verification = self.ask("final")
        self.answer(verification)
        reader = self.reader()
        for credentials in (
            {"agent": verification["agent"], "token": reader["token"]},
            {"agent": reader["agent"], "token": verification["token"]},
        ):
            with self.subTest(agent=credentials["agent"]), self.assertRaisesRegex(ValueError, "Mission indépendante"):
                self.call("review", stage=e.COMPREHENSION, answer="avis", trace="trace", **credentials)
        self.answer(reader)
        self.check()

    def test_rendu_different_ne_vaut_pas_avis(self):
        self.prepare()
        self.answer(self.ask("final"))
        (self.p/"autre-rendu").write_text("Rendu différent", encoding="utf8")
        self.answer(self.reader(render="autre-rendu"))
        with self.assertRaisesRegex(ValueError, "Rendu différent"):
            self.check()
        self.answer(self.reader())
        self.check()


if __name__=="__main__":
    unittest.main()
