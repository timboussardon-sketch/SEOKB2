"""Accès direct au suivi. Le menu des projets est réservé au consultant."""
from datetime import date
import journal_actions
import json
import re
import secrets
import sqlite3
import threading
from contextlib import ExitStack
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs, urlencode
import notes
from stockage import VUES
import atelier
import commerce_ia
import icones
import projets
import reponses

ICI=Path(__file__).resolve().parent
FICHIERS={'/':ICI/'portail.html',
          **{'/'+f:ICI/f for f in ('app.js','portail.css','suivi.css','etats.js','pilotage.js','resultats.js','production.js','projet.js','commerce.js','ensemble.js','ensemble.css')}}
TYPES={'.css':'text/css','.js':'text/javascript','.svg':'image/svg+xml','.html':'text/html',
       '.json':'application/json','.txt':'text/plain',
       '.md':'text/markdown','.csv':'text/csv'}
BINAIRES={'.pdf':'application/pdf','.png':'image/png','.webp':'image/webp','.jpg':'image/jpeg',
          '.gif':'image/gif','.ico':'image/x-icon'}


class EcranProjet(ThreadingHTTPServer):
    """Une paire d'adresses stables, sans route vers les pièces d'un autre projet."""
    daemon_threads = True
    icones = None
    reponses = None
    commerce = None

    def __init__(self, site, role, recette, port):
        self.mandat = site["id"]
        self.role = role
        self.prive = role == "consultant"
        self.recette = recette
        self.jeton = secrets.token_urlsafe(32)
        super().__init__(("127.0.0.1", port), Apercu)

    def preparer(self, edition, portefeuille, client, repertoire):
        contenu = dict(edition)
        if self.prive:
            self.portefeuille = portefeuille
            contenu.update(portClient=client, registre=str(repertoire / self.mandat / "suivi.json"))
        donnees = json.dumps(contenu, ensure_ascii=False, allow_nan=False).encode()
        self.vues = {"courant": (None, contenu, donnees)}


def lancer(serveur):
    threading.Thread(target=serveur.serve_forever, kwargs={"poll_interval": .1}, daemon=True).start()


class Portefeuille(ThreadingHTTPServer):
    """Le registre n'est lu que par l'origine privée, jamais depuis une vue client."""
    prive=True
    mandat=None
    daemon_threads=True
    def __init__(self,recette=False,port=0,repertoire=None,racine=None,principal=None,chercher=None):
        self.recette=recette
        self.principal = principal
        self.racine = racine
        self.repertoire = repertoire
        self.icones = repertoire.parent / "icones" if repertoire is not None else None
        self.reponses = repertoire.parent / "reponses.sqlite" if repertoire is not None else None
        self.commerce = repertoire.parent / "commerce-ia" if repertoire is not None else None
        self.chercher = chercher
        self.jeton = secrets.token_urlsafe(32)
        self.verrou = threading.RLock()
        self.sites = {}
        self.ecrans = []
        self.erreurs = {}
        super().__init__(('127.0.0.1',port),Apercu)
        if repertoire is not None:
            try:
                for site in projets.dossiers(repertoire):
                    try:
                        self.ouvrir(site)
                    except (ValueError, TypeError, KeyError, OSError, AttributeError, OverflowError):
                        self.erreurs[site["id"]] = site
            except Exception:
                self.server_close()
                raise
            self.chercher_icones([s["domaine"] for s in self.projets() if not s.get("fictif")])

    def chercher_icones(self, domaines, attente=0):
        """Compléter les icônes manquantes à part. Un site lent ne retarde ni le démarrage ni une réponse."""
        manquants = [d for d in domaines if icones.a_chercher(self.icones, d)] if self.chercher else []
        if manquants:
            fil = threading.Thread(target=lambda: [self.chercher(self.icones, d) for d in manquants], daemon=True)
            fil.start()
            fil.join(attente)

    def ouvrir(self, site, nouveau=False):
        with self.verrou, ExitStack() as pile:
            if site["id"] in self.sites or site["id"] in self.erreurs:
                raise ValueError("Ce site figure déjà dans le suivi.")
            relevé = None if nouveau else projets.lire_releve(site, self.repertoire)
            editions = [projets.edition(site, role, relevé) for role in VUES]
            ecrans = []
            for role, port in zip(VUES, site.get("ports", (0, 0)), strict=True):
                ecran = EcranProjet(site, role, self.recette, port)
                pile.callback(ecran.server_close)
                ecrans.append(ecran)
            ports = [e.server_port for e in ecrans]
            if any(p < 20000 or any(p in s["ports"] for s in self.erreurs.values()) for p in ports):
                raise OSError("Port indisponible")
            site = dict(site, ports=ports)
            for ecran, edition in zip(ecrans, editions, strict=True):
                ecran.preparer(edition, self, ports[1], self.repertoire)
                ecran.icones, ecran.reponses, ecran.commerce = self.icones, self.reponses, self.commerce
                lancer(ecran)
                pile.callback(ecran.shutdown)
            if nouveau:
                projets.enregistrer(site, self.repertoire)
            self.sites[site["id"]] = site
            self.ecrans.extend(ecrans)
            pile.pop_all()
            return ports[0]

    def projets(self):
        with self.verrou:
            sites = [dict(s, port=s["ports"][0]) for s in self.sites.values()]
            sites.extend(self.erreurs.values())
            return sorted(sites, key=lambda s: s["nom"].casefold())

    def tableau(self, ecran):
        actif = ecran.vues["courant"][1]
        liste = atelier.choix(self.projets(), ecran.mandat)
        page = FICHIERS["/"].read_text()
        if ecran.mandat == self.principal:
            page = page.replace('<div class="side-foot">', '<div class="side-foot"><a href="/?section=wiki">Notes du coffre</a>')
        return (page.replace('<!--style-projets-->', '<link rel="stylesheet" href="/sites.css">')
                .replace('<!--ajout-site-->', atelier.formulaire(self.jeton))
                .replace('<!--choix-site-->', atelier.selecteur(actif, liste))).encode()

    def server_close(self):
        with self.verrou:
            for ecran in self.ecrans:
                ecran.shutdown()
                ecran.server_close()
            self.ecrans.clear()
        super().server_close()

class Apercu(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def portefeuille(self):
        if isinstance(self.server, Portefeuille):
            return self.server
        if self.server.prive:
            return getattr(self.server, "portefeuille", None)

    def edition(self, identifiant):
        return next((d for _, d, _ in self.server.vues.values() if d["identifiant"] == identifiant), None)

    def refuse(self, jeton):
        """Seule la page servie à cette adresse peut enregistrer."""
        port, host = self.server.server_port, self.headers.get("Host")
        return (host not in (f"localhost:{port}", f"127.0.0.1:{port}")
                or self.headers.get("Origin") != f"http://{host}"
                or self.headers.get("Sec-Fetch-Site", "same-origin") != "same-origin"
                or not secrets.compare_digest(self.headers.get("X-Projet", "").encode(), jeton.encode()))

    def lire_json(self, limite):
        """Corps de la demande, ou rien s’il est illisible ou trop long."""
        taille = self.headers.get("Content-Length", "")
        if (self.headers.get_content_type() != "application/json" or self.headers.get("Transfer-Encoding")
                or not re.fullmatch(r"[1-9][0-9]{0,4}", taille) or int(taille) > limite):
            return None
        self.connection.settimeout(5)
        try:
            return json.loads(self.rfile.read(int(taille)).decode("utf-8"))
        except (ValueError, RecursionError):
            return None

    def repondre(self, identifiant):
        """Réponse du client ou état du plan, selon la vue qui l’enregistre."""
        d, base = self.edition(identifiant), self.server.reponses
        if not d:
            return self.reponse(409, "Ce suivi a changé. Rechargez la page avant de répondre.".encode())
        try:
            demande = self.lire_json(16384)
            if demande is None:
                return self.reponse(400, "Réponse illisible.".encode())
            if base is None:
                raise OSError("Aucun registre")
            reponses.enregistrer(base, d, demande)
            return self.lire_reponses(d)
        except ValueError as err:
            return self.reponse(422, str(err).encode())
        except (OSError, sqlite3.Error):
            return self.reponse(503, "L’enregistrement a échoué sur ce poste. Réessayez.".encode())

    def lire_reponses(self, d):
        contenu = dict(reponses.lire(self.server.reponses, d), cle=self.server.jeton)
        return self.reponse(200, json.dumps(contenu, ensure_ascii=False).encode(), ".json")

    def lire_commerce(self, vu=""):
        """Historique de la Team Performance, ou 204 si la page affiche déjà cette version."""
        d, dossier = self.server.vues["courant"][1], self.server.commerce
        if not commerce_ia.suivi(dossier, d):
            return self.reponse(404)
        contenu = commerce_ia.lire(dossier, d, vu)
        return self.reponse(204) if contenu is None else self.reponse(200, json.dumps(contenu, ensure_ascii=False).encode(), ".json")

    def partager_commerce(self):
        """Montrer l’historique au client, ou le retirer de sa vue."""
        d, dossier = self.server.vues["courant"][1], self.server.commerce
        if not commerce_ia.suivi(dossier, d):
            return self.reponse(404)
        demande = self.lire_json(256)
        if not isinstance(demande, dict) or type(demande.get("partage")) is not bool:
            return self.reponse(400, "Demande illisible.".encode())
        try:
            commerce_ia.partager(dossier, d, demande["partage"])
        except ValueError as err:
            return self.reponse(422, str(err).encode())
        except OSError:
            return self.reponse(503, "Le partage n’a pas pu être enregistré sur ce poste.".encode())
        return self.lire_commerce()

    def do_POST(self):
        srv = self.server
        if self.path == "/commerce-ia" and srv.prive and not isinstance(srv, Portefeuille):
            return self.reponse(403) if self.refuse(srv.jeton) else self.partager_commerce()
        cible = re.fullmatch(r"/reponses/([0-9a-f]{16})", self.path)
        if cible and not isinstance(srv, Portefeuille):
            return self.reponse(403) if self.refuse(srv.jeton) else self.repondre(cible[1])
        registre = self.portefeuille()
        if (not registre or registre.repertoire is None or self.path not in ("/sites", "/icone", "/icone/actualiser", "/icone/degrade")
                or (self.path != "/sites" and isinstance(srv, Portefeuille))):
            return self.reponse(404)
        if self.refuse(registre.jeton):
            return self.reponse(403)
        if self.path != "/sites":
            return self.changer_icone(registre, self.headers.get("Content-Length", ""))
        try:
            demande = self.lire_json(8192)
            if demande is None:
                return self.reponse(400, "Données illisibles.".encode())
            site = projets.fiche(demande)
            port = registre.ouvrir(site, nouveau=True)
            registre.chercher_icones([site["domaine"]], attente=4)
        except ValueError as err:
            return self.reponse(422, str(err).encode())
        except FileExistsError:
            return self.reponse(409, "Ce site existe déjà sur ce poste.".encode())
        except OSError:
            return self.reponse(503, "Impossible de réserver les deux vues sur ce poste.".encode())
        return self.reponse(201, json.dumps({"port": port}).encode(), ".json")

    def changer_icone(self, registre, taille):
        """Favicon du site, carré bleu ou image choisie sur ce poste."""
        domaine = self.server.vues["courant"][1]["domaine"]
        try:
            if self.path == "/icone/actualiser":
                if not registre.chercher:
                    return self.reponse(503, "Lecture du site suspendue sur ce poste.".encode())
                resultat = registre.chercher(registre.icones, domaine)
                if resultat["etat"] != "trouvée":
                    return self.reponse(422, resultat["raison"].encode())
            elif self.path == "/icone/degrade":
                icones.degrader(registre.icones, domaine)
            else:
                if self.headers.get("Transfer-Encoding") or not re.fullmatch(r"[1-9][0-9]{0,6}", taille):
                    return self.reponse(400)
                if int(taille) > icones.LIMITE:
                    return self.reponse(422, "Choisissez une image de 512 Ko au plus.".encode())
                self.connection.settimeout(5)
                icones.ranger(registre.icones, domaine, self.rfile.read(int(taille)))
        except ValueError as err:
            return self.reponse(422, str(err).encode())
        except OSError:
            return self.reponse(503, "Le logo n’a pas pu être enregistré sur ce poste.".encode())
        return self.reponse(204)

    def image(self, dossier, site):
        """Le logo du site, ou le carré bleu quand aucune image n’est rangée."""
        return self.reponse(200, *(icones.lire(dossier, site["domaine"]) or (icones.CARRE, ".svg")))

    def do_HEAD(self):self.do_GET()
    def do_GET(self):
        host=self.headers.get('Host')
        srv=self.server
        if host not in ('localhost:'+str(srv.server_port),'127.0.0.1:'+str(srv.server_port)):
            return self.reponse(403)
        demande=urlsplit(self.path)
        if demande.netloc or demande.scheme or '%' in demande.path or '..' in demande.path or self.path.startswith('//'):
            return self.reponse(404)
        chemin=demande.path
        site=self.headers.get('Sec-Fetch-Site','none')
        if site not in ('none','same-origin'):
            # Safari ne renseigne pas toujours Sec-Fetch-User pour les liens entre ports locaux.
            # Seule la page d'entrée peut s'ouvrir comme document principal. Aucune lecture croisée.
            activation=self.headers.get('Sec-Fetch-User')
            if (chemin!='/' or self.headers.get('Sec-Fetch-Mode')!='navigate'
                or self.headers.get('Sec-Fetch-Dest')!='document'
                or not (activation=='?1' or (site=='same-site' and activation is None))):
                return self.reponse(403)
        if self.headers.get('Origin') not in (None,'http://'+host):return self.reponse(403)
        try:
            if chemin == '/favicon.svg':
                return self.reponse(200, icones.CARRE, '.svg')
            registre = self.portefeuille()
            if registre and chemin in ('/sites.css', '/sites.js'):
                fichier = ICI/chemin[1:]
                return self.reponse(200, fichier.read_bytes(), fichier.suffix)
            if registre and chemin.startswith('/icone/'):
                site = next((s for s in registre.projets() if s['id'] == chemin[7:]), None)
                return self.image(registre.icones, site) if site else self.reponse(404)
            if isinstance(srv, Portefeuille):
                if chemin in ('/', '/note') and hasattr(srv, 'actif'):
                    return self.reponse(302, lien=f'http://localhost:{srv.actif}{self.path}')
                return self.reponse(404)
            if registre and (chemin == '/note' or (chemin == '/' and {'section','q'} & parse_qs(demande.query, keep_blank_values=True).keys())):
                if srv.mandat != registre.principal:
                    return self.reponse(404)
                return notes.afficher(self, registre.racine)
            # Compatibilité avec les anciens favoris. Le sens inverse reste interdit.
            if chemin=='/' and srv.prive and parse_qs(demande.query).get('mode')==['client']:
                vue=parse_qs(demande.query).get('vue',['accueil'])[0]
                if not re.fullmatch('[a-z]{1,22}',vue) or vue=='sources':vue='accueil'
                return self.reponse(302,lien='http://localhost:'+str(srv.vues['courant'][1]['portClient'])+'/?'+urlencode({'vue':vue}))
            if registre and chemin=='/':
                return self.reponse(200,registre.tableau(srv),'.html')
            if registre and chemin=='/choix-projets':
                return self.reponse(200,atelier.choix(registre.projets(), srv.mandat).encode(),'.html')
            if chemin == "/actions-recentes" and srv.prive and registre and registre.repertoire:
                jour = date.fromisoformat(parse_qs(demande.query).get("date", [date.today().isoformat()])[0])
                lignes = journal_actions.recentes(registre.repertoire.parent / "journal-actions.sqlite",
                                                  srv.vues["courant"][1]["domaine"], jour)
                return self.reponse(200, json.dumps(lignes, ensure_ascii=False).encode(), ".json")
            if chemin == "/commerce-ia" and not isinstance(srv, Portefeuille):
                return self.lire_commerce(parse_qs(demande.query).get("vu", [""])[0])
            cible = re.fullmatch(r"/reponses/([0-9a-f]{16})", chemin)
            if cible:
                d = self.edition(cible[1])
                return self.lire_reponses(d) if d else self.reponse(409)
            if chemin in FICHIERS:
                fichier=FICHIERS[chemin]
                return self.reponse(200,fichier.read_bytes(),fichier.suffix)
            _,d,donnees_json=srv.vues["courant"]
            if chemin=='/dossier.json':return self.reponse(200,donnees_json,'.json')
            if chemin=='/icone':return self.image(srv.icones,d)
            if isinstance(srv,EcranProjet):
                if srv.prive and chemin=='/modele.json':
                    structure = dict(mission=d['id'], domaine=d['domaine'], au=d['au'],
                                     contenus=[], travaux=[], points=[])
                    return self.reponse(200,json.dumps(structure,indent=2).encode(),'.json',nom='suivi.json')
        except (OSError,ValueError,KeyError):
            return self.reponse(404)
        except sqlite3.Error:
            return self.reponse(503)
        return self.reponse(404)

    def reponse(self,code,octets=b'',extension='.txt',nom=None,lien=None,inline=False):
        self.send_response(code)
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Cross-Origin-Resource-Policy','same-origin')
        self.send_header('X-Robots-Tag','noindex, nofollow')
        frame="'self'" if self.server.recette else "'none'"
        self.send_header('Content-Security-Policy',"default-src 'none'; base-uri 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'none'; connect-src 'self'; form-action 'none'; frame-src "+frame+"; frame-ancestors "+frame)
        self.send_header('Content-Type',BINAIRES.get(extension) or TYPES[extension]+'; charset=utf-8')
        if nom:self.send_header('Content-Disposition',('inline' if inline else 'attachment')+'; filename="'+nom+'"')
        if lien:self.send_header('Location',lien)
        self.send_header('Content-Length',str(len(octets)))
        self.end_headers()
        if self.command!='HEAD' and octets:
            try:self.wfile.write(octets)
            except (BrokenPipeError,ConnectionResetError):pass
