"""Icône du site suivi. Lue sur sa page d’accueil, contrôlée, puis servie depuis ce poste."""
from datetime import date, timedelta
from html.parser import HTMLParser
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.parse import urljoin, urlsplit
from urllib.request import DataHandler, HTTPRedirectHandler, Request, build_opener
from urllib.robotparser import RobotFileParser
import ipaddress
import json
import os
import re
import socket
import tempfile

from projets import identite

AGENT = "SuiviProjet/1.0"
DELAI = 6
LIMITE = 512 * 1024
PAGE = 2 * 1024 * 1024
EXTENSIONS = (".svg", ".png", ".webp", ".jpg", ".gif", ".ico")
SANS_SITE = {"localhost", "local", "internal", "test", "example", "invalid"}
REFUS = {401, 402, 403, 407, 429, 451}
# Carré plat : quatre bleus en aplat, du plus profond au plus clair, en arcs de cercle.
# C’est l’icône d’onglet de tous les projets et le logo de ceux qui n’en ont pas.
CARRE = (b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48">'
         b'<path fill="#79d9ff" d="M0 0h48v48H0z"/>'
         b'<path fill="#1eabf5" d="M0 12a36 36 0 0 1 36 36H0z"/>'
         b'<path fill="#0076ea" d="M0 24a24 24 0 0 1 24 24H0z"/>'
         b'<path fill="#1630d9" d="M0 36a12 12 0 0 1 12 12H0z"/></svg>')


class Refus(Exception):
    """Le site n’autorise pas la lecture automatique. Aucun autre essai, aucun détour."""


def format_image(octets):
    """Le contenu décide du format. L’extension et le type annoncés ne suffisent pas."""
    for debut, extension in ((b"\x89PNG\r\n\x1a\n", ".png"), (b"GIF8", ".gif"), (b"\xff\xd8\xff", ".jpg"),
                             (b"\x00\x00\x01\x00", ".ico")):
        if octets.startswith(debut):
            return extension
    if octets[:4] == b"RIFF" and octets[8:12] == b"WEBP":
        return ".webp"
    try:
        texte = octets.decode("utf-8-sig")
    except UnicodeDecodeError:
        return None
    if not re.match(r"\s*(?:<\?xml[^>]*>\s*)?(?:<!--.*?-->\s*|<!DOCTYPE svg[^>\[]*>\s*)*<svg[\s>]", texte, re.S):
        return None
    actif = (r"<\s*(?:script|foreignObject|iframe)|<!ENTITY|\son\w+\s*=|javascript:|@import"
             r"|href\s*=\s*[\"'](?!#|data:image/)|url\(\s*[\"']?(?!#|data:)")
    return None if re.search(actif, texte, re.I) else ".svg"


def _public(url):
    """Une page ne doit pas pouvoir faire lire une adresse de ce poste ou de son réseau."""
    adresse = urlsplit(url)
    if adresse.scheme not in ("http", "https") or not adresse.hostname or adresse.username:
        raise ValueError("Adresse refusée.")
    port = adresse.port or (443 if adresse.scheme == "https" else 80)
    for *_, cible in socket.getaddrinfo(adresse.hostname, port, type=socket.SOCK_STREAM):
        if not ipaddress.ip_address(cible[0].split("%")[0]).is_global:
            raise ValueError("Adresse refusée.")


class _Renvois(HTTPRedirectHandler):
    max_redirections = 5

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _public(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def lire_adresse(url, limite, tronquer=False):
    _public(url)
    demande = Request(url, headers={"User-Agent": AGENT, "Accept": "*/*"})
    try:
        with build_opener(_Renvois).open(demande, timeout=DELAI) as reponse:
            octets = reponse.read(limite + 1)
            if len(octets) > limite and not tronquer:
                raise ValueError("Fichier trop lourd.")
            return octets[:limite], reponse.geturl()
    except HTTPError as erreur:
        if erreur.code in REFUS:
            raise Refus("Le site refuse la lecture automatique.") from None
        raise


class _Liens(HTMLParser):
    def __init__(self):
        super().__init__()
        self.base = ""
        self.icones = []

    def handle_starttag(self, tag, attrs):
        a = {cle: valeur or "" for cle, valeur in attrs}
        if tag == "base" and not self.base:
            self.base = a.get("href", "")
        rel = set(a.get("rel", "").lower().split())
        if tag == "link" and a.get("href") and rel & {"icon", "apple-touch-icon", "apple-touch-icon-precomposed"}:
            self.icones.append(a)


def _rang(a):
    """Le dessin vectoriel d’abord, puis l’image la plus proche de 192 pixels."""
    adresse = a["href"].lower()
    vectoriel = "svg" in a.get("type", "").lower() or urlsplit(adresse).path.endswith(".svg") or adresse.startswith("data:image/svg")
    tailles = [int(n) for n in re.findall(r"(\d+)x\d+", a.get("sizes", "").lower())]
    taille = max(tailles, default=180 if "apple" in a["rel"].lower() else 32)
    return "dark" in a.get("media", "").lower(), not vectoriel, abs(192 - taille)


def recuperer(domaine, lire=lire_adresse):
    """Rendre l’image et son adresse. Le robots.txt de chaque hôte est lu avant le reste."""
    regles = {}

    def autorise(url):
        racine = urljoin(url, "/")
        if racine not in regles:
            regle = regles[racine] = RobotFileParser()
            try:
                regle.parse(lire(urljoin(racine, "robots.txt"), LIMITE, True)[0].decode("utf-8", "replace").splitlines())
            except HTTPError as erreur:
                if erreur.code >= 500:
                    raise
                regle.allow_all = True
        return regles[racine].can_fetch(AGENT, url)

    for hote in (domaine, "www." + domaine):
        racine = f"https://{hote}/"
        try:
            if not autorise(racine):
                raise Refus("Le robots.txt du site écarte la lecture automatique.")
            page, adresse = lire(racine, PAGE, True)
            break
        except HTTPError:
            raise
        except OSError:
            if hote != domaine:
                raise
    liens = _Liens()
    liens.feed(page.decode("utf-8", "replace"))
    base = urljoin(adresse, liens.base)
    candidats = [urljoin(base, a["href"].strip()) for a in sorted(liens.icones, key=_rang)]
    for url in list(dict.fromkeys(candidats))[:6] + [urljoin(adresse, "/favicon.ico")]:
        try:
            if url.startswith("data:image/"):
                with DataHandler().data_open(Request(url)) as reponse:
                    octets, source = reponse.read(LIMITE), adresse
            elif autorise(url):
                octets, source = lire(url, LIMITE)
            else:
                continue
        except (OSError, ValueError, HTTPException, Refus):
            continue
        if format_image(octets):
            return octets, source
    raise ValueError("Aucun logo lisible sur la page d’accueil du site.")


def _ecrire(chemin, octets):
    chemin.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    descripteur, temporaire = tempfile.mkstemp(dir=chemin.parent, prefix=".icone-")
    try:
        with os.fdopen(descripteur, "wb") as sortie:
            sortie.write(octets)
        os.replace(temporaire, chemin)
    except BaseException:
        os.unlink(temporaire)
        raise


def lire(dossier, domaine):
    """L’image déjà rangée pour ce domaine, relue à chaque demande."""
    for extension in EXTENSIONS if dossier else ():
        chemin = dossier / (identite(domaine) + extension)
        if chemin.is_file() and not chemin.is_symlink():
            return chemin.read_bytes(), extension
    return None


def etat(dossier, domaine):
    chemin = dossier / (identite(domaine) + ".json")
    return json.loads(chemin.read_bytes()) if chemin.is_file() else {}


def _noter(dossier, domaine, **champs):
    fiche = dict(domaine=domaine, date=date.today().isoformat(), **champs)
    _ecrire(dossier / (identite(domaine) + ".json"), json.dumps(fiche, ensure_ascii=False).encode())
    return fiche


def _retirer(dossier, domaine, sauf=""):
    for extension in EXTENSIONS:
        if extension != sauf:
            (dossier / (identite(domaine) + extension)).unlink(missing_ok=True)


def degrader(dossier, domaine):
    """Choisir le carré bleu à la place du favicon. Ce choix reste jusqu’au suivant."""
    fiche = _noter(dossier, domaine, etat="dégradé")
    _retirer(dossier, domaine)
    return fiche


def ranger(dossier, domaine, octets, etat="fournie", source=""):
    extension = format_image(octets) if len(octets) <= LIMITE else None
    if not extension:
        raise ValueError("Choisissez une image SVG, PNG, WebP, JPG, GIF ou ICO de 512 Ko au plus.")
    _ecrire(dossier / (identite(domaine) + extension), octets)
    _retirer(dossier, domaine, extension)
    return _noter(dossier, domaine, etat=etat, source=source[:600])


def a_chercher(dossier, domaine, aujourdhui=None):
    """Un essai par site, puis un nouvel essai par semaine tant que l’icône manque. Jamais après un refus."""
    if domaine.rsplit(".", 1)[-1] in SANS_SITE or lire(dossier, domaine):
        return False
    dernier = etat(dossier, domaine)
    if not dernier:
        return True
    return dernier["etat"] == "absente" and date.fromisoformat(dernier["date"]) + timedelta(days=7) <= (aujourdhui or date.today())


def actualiser(dossier, domaine, lire=lire_adresse):
    if domaine.rsplit(".", 1)[-1] in SANS_SITE:
        return dict(etat="absente", raison="Ce projet n’a pas de site en ligne.")
    try:
        octets, source = recuperer(domaine, lire)
        return ranger(dossier, domaine, octets, "trouvée", source)
    except Refus as refus:
        return _noter(dossier, domaine, etat="refusée", raison=str(refus))
    except (OSError, ValueError, HTTPException) as erreur:
        raison = str(erreur) if type(erreur) is ValueError else "Le site n’a pas répondu."
        return _noter(dossier, domaine, etat="absente", raison=raison)
