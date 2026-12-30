"""Tests sans réseau ni appel payant."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from geo_observations import lecteurs
from geo_observations.__main__ import rendre
from geo_observations.metriques import differences, metrique, regrouper
from geo_observations.modele import CONDITIONS, DIMENSIONS, SCHEMA, valider_import
from geo_observations.signaux import analyser, listes_ordonnees

MARQUE = {"noms": ["Atelier Nord"], "domaines": ["atelier-nord.example"]}
TEXTE = "1. Autre Maison\n2. **Atelier Nord** pour les petites séries\n"


def ligne(**k):
    base = {"schema": SCHEMA, "date": "2026-12-30T09:00:00Z", "prompt": "Quel atelier choisir ?", "intention": "comparer",
            "situation_achat": "premier achat", "pays": "FR", "langue": "fr", "moteur": "chatgpt", "modele": "modele-a",
            "surface": "interface", "recherche_web": "activee", "personnalisation": "aucune", "memoire": "aucune",
            "contexte_conversationnel": "aucun", "tour": 1, "reglages": {}, "url_releve": None,
            "statut": "ok", "texte": TEXTE, "citations": [], "panneau": []}
    base.update(k)
    return base


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dossier = Path(self.tmp.name)

    def importer(self, *lignes, nom="releve.jsonl"):
        f = self.dossier / nom
        f.write_text("".join(json.dumps(l, ensure_ascii=False) + "\n" for l in lignes), encoding="utf-8")
        return lecteurs.lire(f)

    def series(self, *lignes, **k):
        return regrouper(self.importer(*lignes), MARQUE, **k)

    def signaux(self, marque=MARQUE, pages=None, relecture=None, **k):
        return analyser(self.importer(ligne(**k))[0], marque, pages, relecture)


class Series(Base):
    def test_reponses_identiques_personnalisations_differentes(self):
        s = self.series(ligne(), ligne(personnalisation={"etat": "active", "profil": "dirigeant de PME"}))
        self.assertEqual(len(s), 2)
        self.assertNotEqual(s[0]["serie"], s[1]["serie"])
        self.assertEqual(differences(*s), ["personnalisation"])
        self.assertEqual({o["texte_empreinte"] for x in s for o in x["observations"]}, {s[0]["observations"][0]["texte_empreinte"]})
        for x in s:
            self.assertEqual((x["ensemble"]["mention"]["numerateur"], x["ensemble"]["mention"]["denominateur"]), (1, 1))

    def test_deux_profils_actifs_differents(self):
        s = self.series(ligne(personnalisation={"etat": "active", "profil": "A"}), ligne(personnalisation={"etat": "active", "profil": "B"}))
        self.assertEqual(len(s), 2)

    def test_meme_configuration_une_serie_sans_dedoublonnage(self):
        s = self.series(ligne(), ligne())
        self.assertEqual(len(s), 1)
        self.assertEqual(s[0]["ensemble"]["mention"]["denominateur"], 2)

    def test_chaque_condition_separe(self):
        autres = {"moteur": "gemini", "modele": "modele-b", "surface": "api", "pays": "BE", "langue": "en", "recherche_web": "desactivee",
                  "personnalisation": "active", "memoire": "active", "contexte_conversationnel": "question précédente", "tour": 2,
                  "reglages": {"raisonnement": "low"}}
        self.assertEqual(set(autres), set(CONDITIONS))
        for c, v in autres.items():
            depart = ligne(contexte_conversationnel="x") if c == "tour" else ligne()
            s = self.series(depart, dict(depart, **{c: v}))
            self.assertEqual(len(s), 2, c)
            self.assertEqual(differences(*s), [c])

    def test_dimensions_descriptives_ne_separent_pas(self):
        s = self.series(ligne(), ligne(date="2027-01-02T00:00:00Z", intention="acheter", situation_achat=None, url_releve="https://exemple.example/p"))
        self.assertEqual(len(s), 1)
        self.assertEqual(s[0]["intentions"], ["acheter", "comparer"])

    def test_inconnu_ni_fusionne_ni_cumule(self):
        a = self.importer(ligne(personnalisation=None), nom="a.jsonl")
        b = self.importer(ligne(personnalisation=None), nom="b.jsonl")
        c = self.importer(ligne(), nom="c.jsonl")
        s = regrouper(a + b + c, MARQUE)
        self.assertEqual(len(s), 2)
        inconnue = next(x for x in s if x["conditions_inconnues"])
        self.assertFalse(inconnue["releves_comparables"])
        self.assertIsNone(inconnue["ensemble"])
        self.assertIn("personnalisation", inconnue["raison"])
        self.assertEqual(len(inconnue["releves"]), 2)
        self.assertIn("Relevés non comparables", rendre("t", s))

    def test_marque_differente_autre_serie(self):
        obs = self.importer(ligne())
        self.assertNotEqual(regrouper(obs, MARQUE)[0]["serie"], regrouper(obs, {"noms": ["Autre Maison"], "domaines": []})[0]["serie"])


class Metriques(Base):
    def test_numerateur_denominateur_couverture_bornes(self):
        m = metrique(["oui", "non", "inconnu", "sans_objet"], prevues=5)
        self.assertEqual((m["numerateur"], m["denominateur"], m["taux"]), (1, 2, None))
        self.assertEqual(m["bornes"], [33.3, 66.7])
        self.assertEqual(m["couverture"], {"determinees": 2, "sans_objet": 1, "inconnues": 1, "non_exploitables": 0, "observees": 4, "prevues": 5, "taux": 60.0})
        self.assertEqual(metrique(["oui", "non"], 2)["taux"], 50.0)

    def test_denominateur_nul_sans_taux(self):
        self.assertIsNone(metrique(["inconnu"], 1)["taux"])
        self.assertIsNone(metrique([], 0)["bornes"])

    def test_erreur_reste_inconnue(self):
        s = self.series(ligne(), ligne(statut="erreur", texte=None))
        m = s[0]["ensemble"]["mention"]
        self.assertEqual((m["numerateur"], m["denominateur"], m["couverture"]["non_exploitables"], m["taux"]), (1, 1, 1, 100.0))

    def test_marque_nommee_non_relue_ne_donne_pas_zero_pour_cent(self):
        m = self.series(ligne(), ligne(texte="Aucune marque."))[0]["ensemble"]["recommandation"]
        self.assertEqual((m["numerateur"], m["denominateur"], m["taux"], m["bornes"]), (0, 1, None, [0.0, 50.0]))

    def test_toutes_les_metriques_sont_completes(self):
        for m in self.series(ligne())[0]["ensemble"].values():
            self.assertTrue({"numerateur", "denominateur", "taux", "couverture"} <= set(m))


class Signaux(Base):
    def etat(self, signal, **k):
        return self.signaux(**k)[signal]["etat"]

    def test_mention_hors_adresse(self):
        self.assertEqual(self.etat("mention"), "oui")
        self.assertEqual(self.etat("mention", texte="Voir https://atelier-nord.example/offre"), "non")
        self.assertEqual(self.etat("mention", texte="Les Ateliers Nordiques"), "non")
        self.assertEqual(self.etat("mention", texte="Rien ici", statut="tronquee"), "inconnu")

    def test_mention_ne_vaut_pas_recommandation(self):
        self.assertEqual(self.etat("recommandation"), "inconnu")
        self.assertEqual(self.etat("recommandation", texte="Aucune marque."), "non")

    def test_recommandation_explicite(self):
        cas = {"Je vous recommande Atelier Nord.": "oui",
               "Je ne recommande pas Atelier Nord.": "non",
               "Je recommande Autre Maison plutôt que Atelier Nord.": "inconnu",
               "Je recommande de comparer Atelier Nord et Autre Maison.": "inconnu",
               "Faut-il que je recommande Atelier Nord ?": "inconnu",
               "Atelier Nord est cité dans la presse.": "inconnu"}
        for t, attendu in cas.items():
            self.assertEqual(self.etat("recommandation", texte=t), attendu, t)

    def test_relecture_prime(self):
        r = self.signaux(relecture={"etat": "oui", "extrait": "Atelier Nord en premier"})["recommandation"]
        self.assertEqual((r["etat"], r["preuve"]), ("oui", "relecture"))

    def test_citation_panneau_et_url_sont_distincts(self):
        url = "https://www.atelier-nord.example/offre"
        s = self.signaux(texte="Une réponse.", citations=[{"url": url}])
        self.assertEqual([s[k]["etat"] for k in ("citation_integree", "panneau_sources", "url_texte", "mention")], ["oui", "non", "non", "non"])
        s = self.signaux(texte="Une réponse.", panneau=[{"url": url}])
        self.assertEqual([s[k]["etat"] for k in ("citation_integree", "panneau_sources", "url_texte")], ["non", "oui", "non"])
        s = self.signaux(texte="Voir %s pour la suite." % url)
        self.assertEqual([s[k]["etat"] for k in ("citation_integree", "panneau_sources", "url_texte")], ["non", "non", "oui"])

    def test_inaccessible_reste_inconnu(self):
        s = self.signaux(citations=None, panneau=None)
        self.assertEqual([s[k]["etat"] for k in ("citation_integree", "panneau_sources", "citation_tierce")], ["inconnu"] * 3)

    def test_api_sans_panneau(self):
        self.assertEqual(self.etat("panneau_sources", surface="api", panneau=None), "inconnu")

    def test_citation_non_resolue(self):
        self.assertEqual(self.etat("citation_integree", non_resolues=1), "inconnu")
        self.assertEqual(self.etat("citation_integree", citations=[{"url": "https://vertexaisearch.cloud.google.com/x"}]), "inconnu")

    def test_position_liste(self):
        s = self.signaux()["liste_ordonnee"]
        self.assertEqual((s["etat"], s["position"], s["taille"]), ("oui", 2, 2))
        self.assertEqual(self.etat("liste_ordonnee", texte="1. A\n2. B"), "non")
        self.assertEqual(self.etat("liste_ordonnee", texte="- Atelier Nord\n- B"), "sans_objet")

    def test_listes_markdown(self):
        self.assertEqual(listes_ordonnees("1. A\n   - x\n\n1. B\n1. C"), [["A", "B", "C"]])
        self.assertEqual(listes_ordonnees("1. A\n2. B\n\nTexte\n\n1. C\n2. D"), [["A", "B"], ["C", "D"]])
        self.assertEqual(listes_ordonnees("Fondé en\n2026. Ensuite"), [])

    def test_citation_tierce(self):
        p = "https://presse.example/article"
        self.assertEqual(self.etat("citation_tierce", citations=[{"url": p}]), "inconnu")
        self.assertEqual(self.etat("citation_tierce", citations=[{"url": p, "titre": "Atelier Nord, reportage"}]), "oui")
        self.assertEqual(self.etat("citation_tierce", citations=[{"url": "https://presse.example/atelier-nord-avis"}]), "oui")
        self.assertEqual(self.etat("citation_tierce", citations=[{"url": p}], pages={p: {"documente": True, "verifie_le": "2026-12-30"}}), "oui")
        self.assertEqual(self.etat("citation_tierce", citations=[{"url": p}], pages={p: {"documente": False}}), "non")
        self.assertEqual(self.etat("citation_tierce", citations=[{"url": "https://atelier-nord.example/"}]), "non")

    def test_erreur_tout_inconnu(self):
        self.assertEqual({v["etat"] for v in self.signaux(statut="erreur", texte=None).values()}, {"inconnu"})


class Import(Base):
    def test_exemple_livre_valide(self):
        f = Path(lecteurs.__file__).parent / "exemples" / "interface.jsonl"
        lignes = [json.loads(l) for l in f.read_text(encoding="utf-8").split("\n") if l.strip()]
        self.assertEqual([valider_import(l) for l in lignes], [[]] * len(lignes))
        self.assertEqual(len(regrouper(lecteurs.lire(f), MARQUE)), 2)

    def test_schema_json_aligne(self):
        s = json.loads((Path(lecteurs.__file__).parent / "observation.schema.json").read_text(encoding="utf-8"))
        self.assertTrue(set(DIMENSIONS) <= set(s["required"]))

    def test_dimension_oubliee_refusee(self):
        for d in DIMENSIONS:
            l = ligne()
            del l[d]
            self.assertTrue(any(d in e for e in valider_import(l)), d)

    def test_valeurs_refusees(self):
        for k in ({"surface": "web"}, {"tour": 0}, {"tour": True}, {"tour": 2}, {"recherche_web": "peut-être"}, {"citations": [{"url": "x"}]},
                  {"statut": "bon"}, {"texte": ""}, {"surprise": 1}, {"memoire": ""}):
            self.assertTrue(valider_import(ligne(**k)), k)
        with self.assertRaises(ValueError):
            self.importer(ligne(tour=0))


class Historiques(Base):
    def releve(self, resultats, date="2026-12-07T08-00-00", **k):
        f = self.dossier / (date + ".json")
        f.write_text(json.dumps(dict({"date": date, "site": "inexistant", "mode": "production", "runsPerQuestion": 2, "results": resultats}, **k)), encoding="utf-8")
        return f

    def test_schema_1(self):
        f = self.releve([{"question": "Q", "engine": "openai", "run": 1, "model": "m", "text": TEXTE, "citedSources": [{"domain": "atelier-nord.example", "url": "https://atelier-nord.example/a", "anchored": True}]},
                         {"question": "Q", "engine": "openai", "run": 2, "error": "429"}])
        avant = f.read_bytes()
        s = regrouper(lecteurs.lire(f), MARQUE)
        self.assertEqual(f.read_bytes(), avant)
        self.assertEqual(len(s), 1)  # l'erreur rejoint le seul modèle servi
        self.assertEqual(s[0]["ensemble"]["citation_integree"]["numerateur"], 1)
        self.assertEqual(s[0]["conditions"]["personnalisation"], "aucune")
        self.assertEqual(s[0]["observations"][0]["provenance"]["personnalisation"], "code_collecteur")
        self.assertIsNone(s[0]["observations"][0]["intention"])

    def test_erreur_ambigue_reste_inconnue(self):
        r = [{"question": "Q", "engine": "openai", "run": i, "model": m, "text": "x", "citedSources": []} for i, m in ((1, "a"), (2, "b"))]
        s = regrouper(lecteurs.lire(self.releve(r + [{"question": "Q", "engine": "openai", "run": 3, "error": "x"}])), MARQUE)
        self.assertEqual({x["conditions"]["modele"] for x in s}, {"a", "b", None})

    def test_source_listee_sans_passage(self):
        f = self.releve([{"question": "Q", "engine": "openai", "run": 1, "model": "m", "text": "x", "citedSources": [{"domain": "atelier-nord.example", "url": "https://atelier-nord.example/", "anchored": False}]}])
        self.assertEqual(regrouper(lecteurs.lire(f), MARQUE)[0]["ensemble"]["citation_integree"]["numerateur"], 0)

    def test_avant_code_versionne_inconnu(self):
        o = lecteurs.lire(self.releve([{"question": "Q", "engine": "openai", "run": 1, "model": "m", "text": "x"}], date="2026-06-20T08-00-00"))[0]
        self.assertIsNone(o["personnalisation"])
        self.assertIsNone(o["citations"])

    def test_changement_limite_gemini(self):
        r = [{"question": "Q", "engine": "gemini", "run": 1, "model": "m", "text": "x", "citedSources": []}]
        o = lecteurs.lire(self.releve(r, date="2026-10-20T08-00-00")) + lecteurs.lire(self.releve(r, date="2026-10-27T08-00-00"))
        self.assertEqual(differences(*regrouper(o, MARQUE)), ["reglages"])

    def test_nouveau_releve_prolonge_l_ancien(self):
        """Les conditions écrites par lib/conditions.mjs valent celles déduites du code pour l'historique."""
        for moteur in ("openai", "gemini", "perplexity", "claude"):
            ancien = {"question": "Q", "engine": moteur, "run": 1, "model": "m", "text": "x", "citedSources": []}
            attendu = lecteurs._requete_geo_citations(moteur, "2026-12-07T08:00:00")
            neuf = dict(ancien, conditions=copy.deepcopy(attendu), nativeCitations=[])
            o = lecteurs.lire(self.releve([ancien])) + lecteurs.lire(self.releve([neuf], date="2027-01-04T08-00-00"))
            s = regrouper(o, MARQUE)
            self.assertEqual(len(s), 1, moteur)
            self.assertTrue(s[0]["releves_comparables"])

    def test_schema_2(self):
        f = self.releve([{"question": "Q", "questionId": "q1", "engine": "openai", "run": 1, "model": "m", "text": TEXTE, "status": "ok", "at": "2026-12-07T08:01:00Z",
                          "sources": [{"status": "cited", "url": "https://atelier-nord.example/a"}, {"status": "listed", "url": "https://b.example/"}]}],
                        schema=2, config={"questions": [{"id": "q1", "intent": "comparer", "situation": "devis"}]},
                        protocol={"detail": {"language": "fr", "engines": {"openai": {"provider": "openai", "model": "m", "location": {"country": "FR"}, "search": {"mode": "imposee"}}}}})
        o = lecteurs.lire(f)[0]
        self.assertEqual((o["pays"], o["langue"], o["recherche_web"], o["intention"], o["situation_achat"], o["statut"]), ("FR", "fr", "imposee", "comparer", "devis", "ok"))
        self.assertEqual([c["url"] for c in o["citations"]], ["https://atelier-nord.example/a"])

    def test_separateur_unicode_dans_jsonl(self):
        f = self.dossier / "releve.jsonl"
        f.write_text(json.dumps({"question": "Q", "model": "gpt", "reponse": "a\u2028b", "statut": "ok", "liens": []}, ensure_ascii=False) + "\n", encoding="utf-8")
        self.assertEqual(len(lecteurs.lire(f)), 1)

    def test_domaines_seuls(self):
        o = self.importer({"question": "Q", "model": "gpt", "reponse": "x", "statut": "ok", "domaines_cites": ["atelier-nord.example"]})
        self.assertEqual(regrouper(o, MARQUE)[0]["ensemble"]["citation_integree"]["numerateur"], 1)


if __name__ == "__main__":
    unittest.main()
