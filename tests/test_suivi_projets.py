"""Suivi par projet : logo, journal, réponses du client et affichage, sur des pièces fictives."""
from copy import deepcopy
from contextlib import redirect_stdout
from datetime import date, timedelta
from http.client import HTTPConnection
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/suivi"))
import icones
import journal_actions
import projets
import reponses
from apercu import Portefeuille, lancer
from calculs import ajouter

AZUR = {"nom": "Atelier Azur", "domaine": "https://www.atelier-azur.example/",
        "objectif": "Obtenir des demandes de devis", "debut": "2025-01-02"}
ERABLE = {"nom": "Studio Érable", "domaine": "studio-erable.example"}


def releve(site):
    """Un article livré, un brouillon interne et une proposition sans déploiement."""
    return dict(mission=site["id"], domaine=site["domaine"], au="2025-02-02",
        contenus=[
            dict(id="un", genre="Article", titre="Quel atelier choisir ?", public=True,
                 url="https://www." + site["domaine"] + "/guide/", detail="REMARQUE INTERNE",
                 etapes=[
                     dict(type="brief", date="2025-01-10", source="BRIEF INTERNE"),
                     dict(type="redaction", date="2025-01-13", source="Version initiale", public=True),
                     dict(type="validation", date="2025-01-18", source="Accord daté", public=True),
                     dict(type="publication", date="2025-01-20", source="Journal de mise en ligne", public=True)]),
            dict(id="deux", genre="Article", titre="BROUILLON INTERNE",
                 etapes=[dict(type="redaction", date="2025-01-13", source="Pièce 2", public=True)])],
        travaux=[dict(id="audit", jour="2025-01-14", titre="Audit des pages", categorie="Audit",
                      detail="Vérification des titres", source="Rapport 1", public=True)],
        points=[
            dict(id="choix", rubrique="plan", date="2025-01-17", titre="Clarifier le devis",
                 statut="Proposé", detail="Attendre la validation", source="Compte rendu", public=True),
            dict(id="interne", rubrique="business", date="2025-01-20", titre="HYPOTHÈSE INTERNE",
                 statut="À vérifier", detail="À examiner", source="Note", public=True, confidentiel=True)],
        google=dict(public=True, source="Série fictive", jours=[
            dict(date=ajouter("2025-02-02", i-27), clics=2, impressions=20, position=4)
            for i in range(28)]))


def requete(port, chemin="/", corps=None, entetes=None):
    connexion = HTTPConnection("127.0.0.1", port, timeout=4)
    try:
        connexion.request("GET" if corps is None else "POST", chemin,
                          corps if corps is None or isinstance(corps, bytes) else json.dumps(corps), entetes or {})
        reponse = connexion.getresponse()
        contenu = reponse.read()
        if not reponse.getheader("Content-Type", "").startswith("image/png"):
            contenu = contenu.decode()
        return reponse.status, reponse.getheader("Location") or contenu
    finally:
        connexion.close()


class Projets(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.racine = Path(self.temp.name).resolve() / "projets"
        self.ouvrir()
        self.addCleanup(self.fermer)

    def ouvrir(self):
        self.serveur = Portefeuille(port=0, repertoire=self.racine, racine=self.racine)
        lancer(self.serveur)
        self.port = self.serveur.server_port
        self.entetes = {"Origin": f"http://127.0.0.1:{self.port}", "Content-Type": "application/json",
                        "X-Projet": self.serveur.jeton, "Sec-Fetch-Site": "same-origin"}

    def fermer(self):
        self.serveur.shutdown()
        self.serveur.server_close()

    def ajouter(self, saisie, attendu=201):
        statut, texte = requete(self.port, "/sites", saisie, self.entetes)
        self.assertEqual(statut, attendu, texte)
        if statut == 201:
            return json.loads(texte)["port"]

    def test_icone_propre_a_chaque_site(self):
        png = b"\x89PNG\r\n\x1a\n" + b"0" * 30
        demandes = []

        def chercher(dossier, domaine):
            demandes.append(domaine)
            return icones.ranger(dossier, domaine, png, "trouvée", f"https://{domaine}/i.png")
        self.serveur.chercher = chercher
        azur, erable = self.ajouter(dict(AZUR, domaine="atelier-azur.fr")), self.ajouter(ERABLE)
        self.assertEqual(demandes, ["atelier-azur.fr"])
        sites = {s["nom"]: s for s in projets.dossiers(self.racine)}
        client, autre = sites["Atelier Azur"]["ports"][1], sites["Studio Érable"]["ports"][1]
        for port in (azur, client):
            self.assertEqual(requete(port, "/icone?v=2"), (200, png))
        for port in (erable, autre):
            self.assertEqual(requete(port, "/icone"), (200, icones.CARRE.decode()))
        self.assertEqual(requete(erable, "/icone/" + sites["Atelier Azur"]["id"]), (200, png))
        self.assertEqual(requete(erable, "/icone/inconnu")[0], 404)
        for port in (self.port, azur, client):
            page = requete(port)[1]
            self.assertNotRegex(page, "(?i)organikk")
            self.assertEqual(requete(port, "/favicon.svg"), (200, icones.CARRE.decode()))
            if port != self.port:
                self.assertIn('<link rel="icon" href="/favicon.svg">', page)

        entetes = {**self.entetes, "Origin": f"http://127.0.0.1:{azur}"}
        self.assertEqual(requete(azur, "/icone/degrade", b"", entetes)[0], 204)
        self.assertEqual(requete(client, "/icone"), (200, icones.CARRE.decode()))
        self.assertEqual(requete(azur, "/icone", b"du texte", entetes)[0], 422)
        self.assertEqual(requete(azur, "/icone", png, entetes)[0], 204)
        self.assertEqual(requete(client, "/icone"), (200, png))
        self.assertEqual(requete(azur, "/icone/actualiser", b"", entetes)[0], 204)
        self.assertEqual(demandes, ["atelier-azur.fr"] * 2)
        for port, attendu, change in [(azur, 403, {"X-Projet": "autre"}), (azur, 403, {"Origin": "http://localhost:1"}),
                                      (client, 404, {"Origin": f"http://127.0.0.1:{client}"}),
                                      (self.port, 404, {"Origin": self.entetes["Origin"]})]:
            for chemin in ("/icone", "/icone/degrade", "/icone/actualiser"):
                self.assertEqual(requete(port, chemin, png, {**entetes, **change})[0], attendu)
        self.assertEqual(requete(client, "/icone"), (200, png))

    def test_actions_recentes_du_consultant(self):
        azur, erable = self.ajouter(AZUR), self.ajouter(ERABLE)
        self.assertEqual(json.loads(requete(azur, "/actions-recentes")[1]), {"actions": [], "jours": [], "pages": {}})
        base = self.racine.parent / "journal-actions.sqlite"
        aujourdhui = date.today()

        def noter(cle, age, statut, **details):
            jour = aujourdhui - timedelta(days=age)
            journal_actions.enregistrer(base, "atelier-azur.example", jour, cle, cle.title(), statut, "SESSION INTERNE",
                                        details.pop("preuve", "PIÈCE INTERNE"), **details)
        noter("devis", 3, "En cours")
        noter("devis", 1, "Réalisé", bilan="Formulaire testé.")
        noter("relance", 40, "À faire")
        noter("ancien", 28, "Réalisé", preuve="v2 · https://atelier-azur.example/guide/, https://autre.fr/x")
        noter("oublie", 91, "Bloqué")
        noter("origine", 400, "Réalisé")
        statut, texte = requete(azur, "/actions-recentes")
        self.assertEqual(statut, 200)
        self.assertNotIn("INTERNE", texte)
        recu = json.loads(texte)
        self.assertEqual([(x["cle"], x["statut"], x["bilan"]) for x in recu["actions"]],
                         [("devis", "Réalisé", "Formulaire testé."), ("ancien", "Réalisé", ""), ("relance", "À faire", ""),
                          ("oublie", "Bloqué", ""), ("origine", "Réalisé", "")])
        self.assertEqual(recu["pages"], {"https://atelier-azur.example/guide/": (aujourdhui - timedelta(days=28)).isoformat()})
        self.assertEqual(json.loads(requete(erable, "/actions-recentes")[1])["actions"], [])
        # À une date passée, chaque action reprend son état de ce jour-là.
        avant = json.loads(requete(azur, f"/actions-recentes?date={aujourdhui - timedelta(days=2)}")[1])
        self.assertEqual([(x["cle"], x["statut"]) for x in avant["actions"][:2]], [("devis", "En cours"), ("ancien", "Réalisé")])
        self.assertEqual(len(avant["jours"]), 6)

    def test_une_action_garde_sa_cle_les_jours_suivants(self):
        self.ajouter(AZUR)
        base, hier = self.racine.parent / "journal-actions.sqlite", date.today() - timedelta(days=1)

        def commande(*options):
            sortie = io.StringIO()
            with patch("sys.argv", ["journal_actions.py", "--stockage", str(self.racine.parent), "--domaine", "atelier-azur.example", *options]), \
                    redirect_stdout(sortie):
                journal_actions.main()
            return sortie.getvalue()

        def noter(cle, statut, jour, *options):
            return commande("--date", jour.isoformat(), "--cle", cle, "--titre", cle.title(), "--statut", statut,
                            "--conversation", "SESSION", "--preuve", "PIÈCE", *options)

        def carte(cle):
            return next(x for x in journal_actions.recentes(base, "atelier-azur.example", date.today())["actions"] if x["cle"] == cle)
        self.assertEqual(noter("devis", "En cours", hier, "--suite", "Relire l’offre"), "")
        self.assertEqual(noter("relance", "Réalisé", hier, "--bilan", "Client rappelé"), "")
        self.assertFalse(carte("devis")["decision"])
        # Une prochaine étape qui attend un choix se signale, et ne se perd pas sur une carte close.
        for suite, attend in [("Choix du titre par le client", True), ("Validation, puis mise en ligne", True), ("Le client tranche le lot", True),
                              ("Dire s’il faut un second envoi", True), ("Mise en ligne après accord", True),
                              ("Vérifier le formulaire validé", False), ("Appliquer la décision du client", False), ("Vérifier et valider le rendu", False)]:
            noter("devis", "En cours", hier, "--suite", suite)
            self.assertEqual(carte("devis")["decision"], attend, suite)
        self.assertIn("propre clé", noter("relance", "Réalisé", hier, "--bilan", "Client rappelé", "--suite", "Décider du lot"))
        self.assertFalse(carte("relance")["decision"])
        noter("devis", "En cours", hier, "--suite", "Relire l’offre")
        self.assertIn(f"devis · En cours · Devis · {hier}", commande("--lister"))
        self.assertNotIn("relance", commande("--lister"))
        # Une nouvelle clé rappelle les actions ouvertes. La même clé clôt l’action et ne laisse aucune carte derrière elle.
        self.assertIn("devis · En cours", noter("devis-suite", "À faire", date.today()))
        noter("devis", "En cours", date.today())
        self.assertEqual((carte("devis")["jour"], carte("devis")["suite"]), (date.today().isoformat(), "Relire l’offre"))
        self.assertIn("--bilan", noter("devis", "Réalisé", date.today()))
        self.assertEqual(carte("devis")["suite"], "")
        self.assertEqual(noter("devis", "Réalisé", date.today(), "--bilan", "Offre envoyée"), "")
        self.assertIn("portait « Devis » (Réalisé", commande("--cle", "devis", "--titre", "Autre devis", "--statut", "À faire",
                                                             "--conversation", "SESSION", "--preuve", "PIÈCE"))
        noter("devis", "Réalisé", date.today(), "--bilan", "Offre envoyée")
        self.assertEqual(journal_actions.ouvertes(base, "atelier-azur.example", date.today()), [])
        self.assertEqual([(x["cle"], x["statut"]) for x in journal_actions.recentes(base, "atelier-azur.example", date.today())["actions"]
                          if x["cle"] == "devis"], [("devis", "Réalisé")])

    def test_le_client_repond_depuis_sa_vue(self):
        for saisie in (AZUR, ERABLE):
            self.ajouter(saisie)
        azur, erable = (next(s for s in projets.dossiers(self.racine) if s["nom"] == x["nom"]) for x in (AZUR, ERABLE))
        base, sujet = self.racine.parent / "reponses.sqlite", "point:point-photos"

        def relancer(**champs):
            self.fermer()
            for site in (azur, erable):
                point = dict(id="photos", rubrique="plan", date="2025-01-19", titre="Envoyer les photos", statut="En attente",
                             detail="Dix vues", source="Compte rendu", public=True, responsable="Client")
                lot = releve(site)
                lot["points"].append(dict(point, **champs))
                (self.racine / site["id"] / "suivi.json").write_text(json.dumps(lot))
            self.ouvrir()

        def lire(port, attendu=200):
            chemin = "/reponses/" + json.loads(requete(port, "/dossier.json")[1])["identifiant"]
            statut, corps = requete(port, chemin)
            self.assertEqual(statut, attendu, corps)
            return chemin, json.loads(corps) if statut == 200 else None

        def envoyer(port, demande, attendu=200, chemin=None, **autres):
            adresse, recu = lire(port)
            entetes = {"Origin": f"http://127.0.0.1:{port}", "Content-Type": "application/json", "X-Projet": recu["cle"],
                       "Sec-Fetch-Site": "same-origin", **{k.replace("_", "-"): v for k, v in autres.items()}}
            statut, corps = requete(port, chemin or adresse, demande, entetes)
            self.assertEqual(statut, attendu, corps)
            return json.loads(corps) if statut == 200 else corps

        relancer()
        (prive, client), (voisin, _) = azur["ports"], erable["ports"]
        fait = dict(sujet=sujet, valeur="fait", remarque="Envoyées ce matin")
        cles = [lire(p)[1]["cle"] for p in azur["ports"] + erable["ports"]]
        self.assertEqual(len({*cles, self.serveur.jeton}), 5)
        # Seule la page du client peut répondre en son nom.
        for entete, valeur in [("Origin", f"http://127.0.0.1:{prive}"), ("Origin", f"http://localhost:{client}"), ("Host", "exemple.fr"),
                               ("Sec_Fetch_Site", "same-site"), ("X_Projet", cles[0]), ("X_Projet", self.serveur.jeton), ("X_Projet", "é")]:
            envoyer(client, fait, 403, **{entete: valeur})
        envoyer(client, fait, 403, Host="exemple.fr", Origin="http://exemple.fr")
        envoyer(client, b"{", 400)
        envoyer(client, fait, 400, Content_Type="text/plain")
        envoyer(client, dict(fait, remarque="x" * 16384), 400)
        envoyer(client, fait, 409, chemin="/reponses/" + "0" * 16)
        envoyer(client, fait, 404, chemin="/reponses/autre")
        envoyer(client, dict(fait, sujet="point:point-choix"), 422)
        envoyer(prive, fait, 422)
        self.assertEqual(requete(self.port, lire(client)[0], fait, self.entetes)[0], 404)
        self.assertFalse(base.exists())
        # La réponse se lit dans les deux vues du site, et nulle part ailleurs.
        envoyer(client, fait)
        for port in (prive, client):
            actuelle = lire(port)[1]["avis"][sujet]["actuelle"]
            self.assertEqual((actuelle["valeur"], actuelle["remarque"]), ("fait", "Envoyées ce matin"))
        self.assertEqual(lire(voisin)[1]["avis"], {})
        # Elle reste après un redémarrage. La clé d’écriture change.
        relancer()
        self.assertEqual(lire(prive)[1]["avis"][sujet]["actuelle"]["valeur"], "fait")
        self.assertNotIn(lire(client)[1]["cle"], cles)
        # Un blocage reste au consultant, et la réponse du client garde sa valeur.
        relancer(statut="Bloqué par l’hébergeur")
        self.assertEqual([next(x["statut"] for x in json.loads(requete(p, "/dossier.json")[1])["points"] if x["id"] == "point-photos")
                          for p in (prive, client)], ["Bloqué par l’hébergeur", "En cours"])
        for port in (prive, client):
            self.assertEqual(lire(port)[1]["avis"][sujet]["actuelle"]["valeur"], "fait")
        # Le consultant redemande une réponse. Le client garde la trace de la première.
        envoyer(prive, dict(sujet=sujet, valeur="", remarque=""))
        self.assertIsNone(lire(client)[1]["avis"][sujet]["actuelle"])
        self.assertEqual(lire(client)[1]["avis"][sujet]["avant"][0]["valeur"], "fait")
        # Un point retiré de la vue client emporte ses réponses.
        relancer(public=False)
        self.assertEqual(lire(client)[1]["avis"], {})
        self.assertEqual(len(lire(prive)[1]["avis"][sujet]["avant"]), 1)
        # Un registre illisible ne bloque pas la page.
        base.write_bytes(b"illisible" * 200)
        for port in (prive, client):
            chemin, _ = lire(port, 503)
            entetes = {"Origin": f"http://127.0.0.1:{port}", "Content-Type": "application/json", "Sec-Fetch-Site": "same-origin",
                       "X-Projet": next(e.jeton for e in self.serveur.ecrans if e.server_port == port)}
            self.assertEqual(requete(port, chemin, dict(sujet=sujet, valeur="", remarque=""), entetes)[0], 503 if port == prive else 422)
            self.assertEqual(requete(port, "/dossier.json")[0], 200)


class Reponses(unittest.TestCase):
    """Un dossier réduit, le même pour les deux rôles."""
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name) / "reponses.sqlite"
        action = dict(responsable="Studio", delai="Janvier", livrable="Relevé des demandes")
        promesse = dict(suite="Date à convenir", etat="Ouvert", echeance=None)
        d = dict(domaine="atelier-azur.example", nom="Atelier Âzur", decision="Commencer par le relevé ?",
                 actions=[dict(action, id="a1", titre="Relever les demandes"), dict(action, id="a2", titre="Revoir les prix")],
                 engagements=[dict(promesse, id="e1", titre="Envoyer les photos", responsable="ATELIER AZUR"),
                              dict(promesse, id="e2", titre="Donner les accès", responsable="Client", etat="Tenu"),
                              dict(promesse, id="e3", titre="Corriger la page", responsable="Studio")])
        self.consultant, self.client = (dict(deepcopy(d), role=r) for r in ("consultant", "client"))

    def noter(self, d, sujet, valeur, remarque=""):
        reponses.enregistrer(self.base, d, dict(sujet=sujet, valeur=valeur, remarque=remarque))

    def valeurs(self, d, sujet="decision"):
        fiche = reponses.lire(self.base, d)["avis"].get(sujet, dict(actuelle=None, avant=[]))
        return (fiche["actuelle"] or {}).get("valeur"), [x["valeur"] for x in fiche["avant"]]

    def test_reponse_lue_dans_les_deux_vues(self):
        self.assertEqual(reponses.lire(self.base, self.client), dict(avis={}, etats={}))
        self.noter(self.client, "decision", "question", "  Combien\r\nde\x00 demandes ?\n")
        self.noter(self.client, "engagement:e1", "delai")
        self.assertEqual(self.base.stat().st_mode & 0o077, 0)
        for d in (self.consultant, self.client):
            avis = reponses.lire(self.base, d)["avis"]
            self.assertEqual(avis["decision"]["actuelle"]["remarque"], "Combien\nde demandes ?")
            self.assertEqual(avis["engagement:e1"]["actuelle"]["quand"][:10], date.today().isoformat())
        # Le consultant a répondu à la question : le client peut se prononcer.
        self.noter(self.consultant, "decision", "")
        self.assertEqual(self.valeurs(self.client), (None, ["question"]))
        self.noter(self.client, "decision", "accord", "")
        for d in (self.consultant, self.client):
            self.assertEqual(self.valeurs(d), ("accord", ["question"]))
        self.noter(self.client, "decision", "")
        self.assertEqual(self.valeurs(self.consultant), (None, ["accord", "question"]))
        self.assertEqual(reponses.lire(self.base, dict(self.consultant, domaine="studio-erable.example"))["avis"], {})

    def test_etats_reserves_au_consultant(self):
        for valeur in ("En cours", "Terminé"):
            self.noter(self.consultant, "action:a2", valeur, "REMARQUE INTERNE")
        lus = reponses.lire(self.base, self.consultant)
        self.assertEqual({k: x["valeur"] for k, x in lus["etats"].items()}, {"a2": "Terminé"})
        self.assertNotIn("INTERNE", self.base.read_bytes().decode("utf-8", "replace"))
        self.assertEqual(reponses.lire(self.base, self.client), dict(avis={}, etats={}))
        self.noter(self.consultant, "action:a2", "")
        self.assertEqual(reponses.lire(self.base, self.consultant)["etats"], {})

    def test_texte_modifie(self):
        self.noter(self.client, "decision", "accord")
        self.noter(self.consultant, "action:a1", "Terminé")
        for d in (self.consultant, self.client):
            for champ, valeur in (("decision", "Commencer par les prix ?"), ("actions", [dict(d["actions"][0], delai="Mars")])):
                autre = dict(d, **{champ: valeur})
                self.assertEqual(self.valeurs(autre), (None, ["accord"]), champ)
                self.assertEqual(reponses.lire(self.base, autre)["avis"]["decision"]["avant"][0]["titre"], "Commencer par le relevé ?")
            self.assertEqual(self.valeurs(d), ("accord", []))
        renommee = dict(self.consultant, actions=[dict(self.consultant["actions"][0], titre="Autre travail")])
        self.assertEqual(reponses.lire(self.base, renommee)["etats"], {})

    def test_reponses_refusees(self):
        for d, sujet, valeur, remarque in [
                (self.client, "action:a1", "Terminé", ""), (self.client, "decision", "fait", ""), (self.client, "decision", "question", " \x00 "),
                (self.client, "decision", "modification", ""), (self.client, "decision", "accord", "x" * 2001), (self.client, "autre", "accord", ""),
                (self.client, "engagement:e2", "fait", ""), (self.client, "engagement:e3", "fait", ""), (self.client, "engagement:e1", "accord", ""),
                (self.consultant, "decision", "accord", ""), (self.consultant, "action:a1", "accord", ""), (self.consultant, "action:a9", "Terminé", "")]:
            with self.subTest(sujet=sujet, valeur=valeur), self.assertRaises(ValueError):
                self.noter(d, sujet, valeur, remarque)
        for demande in ([], {}, dict(sujet="decision", valeur="accord"), dict(sujet="decision", valeur="accord", remarque=None),
                        dict(sujet="decision", valeur="accord", remarque="", site="studio-erable.example")):
            with self.assertRaises(ValueError):
                reponses.enregistrer(self.base, self.client, demande)
        self.assertFalse(self.base.exists())

    def test_la_page_propose_ce_que_le_serveur_accepte(self):
        source = (ROOT / "scripts/suivi/etats.js").read_text()
        lire = lambda nom: json.loads(re.sub(r"(\w+):", r'"\1":', re.search(rf"export const {nom}=(.+?);\n", source, re.S)[1]))
        self.assertEqual({k: tuple(x) for k, x in lire("proposes").items()}, reponses.CHOIX)
        self.assertEqual(tuple(lire("aPreciser")), reponses.A_PRECISER)
        self.assertEqual(tuple(lire("etats")), reponses.ETATS)
        self.assertEqual(set(lire("choix")), {v for x in reponses.CHOIX.values() for v in x})


class Releves(unittest.TestCase):
    def setUp(self):
        self.site = projets.fiche(AZUR)
        self.lot = releve(self.site)

    @unittest.skipUnless(shutil.which("node"), "Node absent")
    def test_affichage_des_deux_vues_avec_et_sans_releve(self):
        # D’anciennes pages publiées, sans autre travail : la période doit rester proposée.
        etape = lambda nom, jour: dict(type=nom, date=jour, source="Pièce", public=True)
        pages = [dict(id=cle, genre="Article", titre=cle.title(), public=True, etapes=etapes, **url) for cle, etapes, url in (
            ("ancien", [etape("publication", "2024-12-19")], {"url": "https://atelier-azur.example/ancien/"}),
            ("jadis", [etape("publication", "2024-09-15")], {"url": "https://atelier-azur.example/jadis/"}))]
        self.lot["points"].append(dict(id="titres", rubrique="interventions", date="2025-01-21", titre="Titres corrigés",
                                       statut="Publié", detail="Dix pages", source="Journal de mise en ligne", public=True))
        donnees = []
        for lot in (None, self.lot, dict(self.lot, contenus=pages, travaux=[], points=[], google=None)):
            for role in projets.VUES:
                d = projets.edition(self.site, role, lot)
                if role == "consultant":
                    d.update(registre="dossier-prive/suivi.json", portClient=30001)
                donnees.append(d)
        subprocess.run(["node", str(ROOT / "tests/suivi/rendu.mjs")],
                       input=json.dumps(donnees), text=True, check=True, timeout=45)


if __name__ == "__main__":
    unittest.main()
