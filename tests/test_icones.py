"""Icônes des sites, sans réseau. Les réponses des sites sont fournies par chaque essai."""
import sys
from datetime import date
from email.message import Message
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from urllib.error import HTTPError, URLError
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts/suivi"))
import icones

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 40
SVG = b'<svg xmlns="http://www.w3.org/2000/svg"><rect fill="url(#a)"/></svg>'
SITE = "https://atelier.fr/"


def site(pages, lues=None):
    """Un site limité aux adresses fournies. Un entier vaut réponse d’erreur."""
    def lire(url, limite, tronquer=False):
        if lues is not None:
            lues.append(url)
        contenu = pages.get(url, 404)
        if contenu in (401, 403, 429):
            raise icones.Refus("Le site refuse la lecture automatique.")
        if isinstance(contenu, int):
            erreur = HTTPError(url, contenu, "", Message(), None)
            erreur.close()
            raise erreur
        return contenu, url
    return lire


class Recherche(unittest.TestCase):
    def test_choix_de_l_image(self):
        page = (b'<base href="/statique/"><link rel="apple-touch-icon" href="pomme.png">'
                b'<link rel="icon" href="a.png" sizes="16x16"><link rel="shortcut icon" href="b.svg?v=2" type="image/svg+xml">'
                b'<link rel="icon" media="(prefers-color-scheme: dark)" href="nuit.svg">')
        base = SITE + "statique/"
        for fichiers, attendu in [
            ({"b.svg?v=2": SVG, "pomme.png": PNG, "a.png": PNG, "nuit.svg": SVG}, base + "b.svg?v=2"),
            ({"pomme.png": PNG, "a.png": PNG, "nuit.svg": SVG}, base + "pomme.png"),
            ({"b.svg?v=2": b"<html>page d'erreur</html>", "a.png": PNG}, base + "a.png")]:
            pages = {SITE: page, **{base + nom: octets for nom, octets in fichiers.items()}}
            self.assertEqual(icones.recuperer("atelier.fr", site(pages))[1], attendu)
        self.assertEqual(icones.recuperer("atelier.fr", site({SITE: b"<p>", SITE + "favicon.ico": b"\x00\x00\x01\x00" + b"1"}))[1],
                         SITE + "favicon.ico")
        integree = b'<link rel="icon" href="data:image/svg+xml,%3Csvg%20xmlns=\'http://www.w3.org/2000/svg\'/%3E">'
        self.assertTrue(icones.recuperer("atelier.fr", site({SITE: integree}))[0].startswith(b"<svg"))

    def test_refus_du_site(self):
        icone = {SITE: b'<link rel="icon" href="/i.png">', SITE + "i.png": PNG}
        for pages in ({**icone, SITE + "robots.txt": b"User-agent: *\nDisallow: /"}, {**icone, SITE: 403},
                      {**icone, SITE + "robots.txt": 403}):
            lues = []
            with self.assertRaises(icones.Refus):
                icones.recuperer("atelier.fr", site(pages, lues))
            self.assertNotIn(SITE + "i.png", lues)
        partiel = {**icone, SITE + "robots.txt": b"User-agent: *\nDisallow: /i.png"}
        with self.assertRaises(ValueError):
            icones.recuperer("atelier.fr", site(partiel))

    def test_codes_de_refus(self):
        for code, attendu in [(404, HTTPError), *((c, icones.Refus) for c in (401, 402, 403, 407, 429, 451))]:
            erreur = HTTPError(SITE, code, "", Message(), None)
            erreur.close()
            with patch.object(icones, "_public"), patch.object(icones, "build_opener") as navigateur:
                navigateur.return_value.open.side_effect = erreur
                with self.assertRaises(attendu, msg=code):
                    icones.lire_adresse(SITE, 10)

    def test_adresses_du_poste_et_du_reseau(self):
        for url in ("http://127.0.0.1/", "http://localhost:8080/", "http://[::1]/", "http://169.254.169.254/",
                    "http://192.168.1.1/", "file:///etc/hosts", "https://a:b@example.com/"):
            with self.assertRaises(ValueError, msg=url):
                icones.lire_adresse(url, 10)
            with self.assertRaises(ValueError, msg=url):
                icones._Renvois().redirect_request(None, None, 302, "", {}, url)

    def test_images_acceptees(self):
        self.assertEqual([icones.format_image(x) for x in (PNG, SVG, b"\xef\xbb\xbf<?xml version='1.0'?>\n" + SVG)], [".png", ".svg", ".svg"])
        for corps in (b"<script>1</script>", b'<rect onload="x()"/>', b'<image href="https://a.fr/x.png"/>',
                      b'<a href="javascript:x"/>', b"<foreignObject/>", b"<style>@import 'x'</style>"):
            self.assertIsNone(icones.format_image(b'<svg xmlns="http://www.w3.org/2000/svg">' + corps + b"</svg>"), corps)
        self.assertIsNone(icones.format_image(b"<!doctype html><svg/>"))


class Rangement(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dossier = Path(temp.name) / "icones"

    def test_un_essai_puis_une_fois_par_semaine(self):
        def suivant(jour):
            return icones.a_chercher(self.dossier, "atelier.fr", date(*jour))
        self.assertTrue(suivant((2026, 1, 1)))
        def coupure(url, limite, tronquer=False):
            raise URLError("coupure")
        self.assertEqual(icones.actualiser(self.dossier, "atelier.fr", coupure)["etat"], "absente")
        self.assertFalse(icones.a_chercher(self.dossier, "atelier.fr"))
        self.assertTrue(suivant((2099, 1, 1)))
        self.assertEqual(icones.actualiser(self.dossier, "atelier.fr", site({SITE: 403}))["etat"], "refusée")
        self.assertFalse(suivant((2099, 1, 1)))
        for interne in ("projet-a.localhost", "projet-b.example"):
            self.assertFalse(icones.a_chercher(self.dossier, interne))
            self.assertEqual(icones.actualiser(self.dossier, interne)["etat"], "absente")

    def test_choix_conserve(self):
        self.assertEqual(icones.actualiser(self.dossier, "atelier.fr", site({SITE: b'<link rel=icon href=/i.svg>', SITE + "i.svg": SVG}))["etat"], "trouvée")
        self.assertEqual(icones.lire(self.dossier, "atelier.fr"), (SVG, ".svg"))
        icones.ranger(self.dossier, "atelier.fr", PNG)
        self.assertEqual(icones.lire(self.dossier, "atelier.fr"), (PNG, ".png"))
        for refuse in (b"texte", PNG + b"0" * icones.LIMITE):
            with self.assertRaises(ValueError):
                icones.ranger(self.dossier, "atelier.fr", refuse)
        self.assertEqual(icones.lire(self.dossier, "atelier.fr"), (PNG, ".png"))
        icones.degrader(self.dossier, "atelier.fr")
        self.assertIsNone(icones.lire(self.dossier, "atelier.fr"))
        self.assertFalse(icones.a_chercher(self.dossier, "atelier.fr", date(2099, 1, 1)))
        self.assertIsNone(icones.lire(self.dossier, "autre.fr"))

    def test_carre_plat(self):
        """Un carré plein et quatre aplats de bleu, sans arrondi, reflet ni lettre."""
        dessin = icones.CARRE.decode()
        self.assertEqual(icones.format_image(icones.CARRE), ".svg")
        self.assertIn('d="M0 0h48v48H0z"', dessin)
        self.assertEqual(len(set(re.findall("fill=\"(#[0-9a-f]{6})\"", dessin))), 4)
        self.assertNotRegex(dessin, "rx=|Gradient|filter|opacity|<text|<circle")


if __name__ == "__main__":
    unittest.main()
