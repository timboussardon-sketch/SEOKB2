#!/usr/bin/env python3
"""Lance le suivi local ou retrouve la vue consultant du même coffre."""
import argparse
import json
import sys
import webbrowser
from pathlib import Path
from http.client import HTTPConnection

sys.path.insert(0, str(Path(__file__).resolve().parent / "suivi"))
import icones
from apercu import Portefeuille
from projets import domaine, fiche, dossiers, identite
from stockage import RACINE, ecrire_immutable


def verifier(port, site, registre):
    http = HTTPConnection("127.0.0.1", port, timeout=2)
    try:
        http.request("GET", "/dossier.json")
        reponse = http.getresponse()
        if reponse.status != 200:
            return False
        d = json.loads(reponse.read())
        return (d["role"] == "consultant" and d["domaine"] == site["domaine"]
                and d["id"] == site["id"] and d["registre"] == str(registre / site["id"] / "suivi.json"))
    except (OSError, ValueError, KeyError, TypeError):
        return False
    finally:
        http.close()


def a_jour(port):
    http = HTTPConnection("127.0.0.1", port, timeout=2)
    try:
        http.request("GET", "/favicon.svg")
        return http.getresponse().status == 200
    except OSError:
        return False
    finally:
        http.close()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--target", type=Path, default=RACINE)
    p.add_argument("--stockage", type=Path)
    p.add_argument("--port", type=int, default=0, help="Port supplémentaire de redirection")
    p.add_argument("--ouvrir", action="store_true")
    p.add_argument("--domaine")
    p.add_argument("--nom")
    args = p.parse_args()
    racine = args.target.resolve(strict=True)
    stockage = (args.stockage or racine / ".seokb" / "suivi").resolve()
    registre = stockage / "projets"
    marque = stockage / "principal.txt"
    sites = {s["domaine"]: s for s in dossiers(registre)}
    principal = domaine(marque.read_text().strip()) if marque.exists() else None
    hote = domaine(args.domaine) if args.domaine else principal or identite(str(racine)) + ".localhost"
    site = sites.get(hote) or fiche({"domaine": hote, "nom": args.nom or (hote if args.domaine else racine.name)})
    if principal and principal not in sites:
        p.error("La fiche principale manque dans le registre.")
    def afficher(port):
        url = f"http://localhost:{port}/"
        print(url, flush=True)
        if args.ouvrir:
            webbrowser.open_new_tab(url)
    if hote in sites and verifier(site["ports"][0], site, registre):
        if not a_jour(site["ports"][0]):
            p.error("Le dashboard déjà ouvert date d’avant la mise à jour. L’arrêter, puis relancer la commande.")
        afficher(site["ports"][0])
        return
    if hote not in sites and principal and verifier(sites[principal]["ports"][0], sites[principal], registre):
        p.error("Service actif. Ajouter ce domaine depuis Site actif, puis relancer la commande.")
    if not (stockage / ".gitignore").exists():
        ecrire_immutable(stockage, ".gitignore", b"*\n")
    with Portefeuille(port=args.port, repertoire=registre, racine=racine,
                      principal=identite(principal or hote), chercher=icones.actualiser) as serveur:
        if site["id"] in serveur.erreurs:
            p.error("Projet suspendu. Vérifier les ports réservés et le relevé suivi.json.")
        port = site["ports"][0] if hote in sites else serveur.ouvrir(site, nouveau=True)
        if hote not in sites:
            serveur.chercher_icones([site["domaine"]], attente=4)
        if not verifier(port, site, registre):
            p.error("Identité de la vue consultant non confirmée.")
        if not principal:
            ecrire_immutable(stockage, marque.name, hote.encode())
        serveur.actif = port
        afficher(port)
        serveur.serve_forever()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except (ValueError, OSError) as exc:
        sys.exit(str(exc))
