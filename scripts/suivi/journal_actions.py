"""Journal privé des actions vérifiées dans les conversations du projet."""
import argparse
import json
import re
import sqlite3
from contextlib import closing
from datetime import date
from html import escape
from urllib.parse import urlsplit


from stockage import PRIVE
from projets import domaine, identite
from pathlib import Path

STATUTS = ("À faire", "En cours", "Bloqué", "Réalisé")


def enregistrer(base, site, jour, cle, titre, statut, conversation, preuve, bilan="", suite="", liens=()):
    if jour > date.today() or not re.fullmatch(r"[\w-]{1,100}", cle):
        raise ValueError("Vérifier la date et la clé de l’action.")
    if statut not in STATUTS or not all(x.strip() for x in (titre, conversation, preuve)):
        raise ValueError("Le statut, la conversation et la preuve sont obligatoires.")
    for libelle, url in liens:
        adresse = urlsplit(url)
        if not libelle.strip() or adresse.scheme != "https" or not adresse.hostname or adresse.username:
            raise ValueError("Chaque lien doit avoir un libellé et une adresse HTTPS.")
    base.touch(mode=0o600, exist_ok=True)
    with closing(sqlite3.connect(base, timeout=10)) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS actions (
            site TEXT, jour TEXT, cle TEXT, titre TEXT, statut TEXT, conversation TEXT, preuve TEXT,
            PRIMARY KEY(site, jour, cle))""")
        db.execute("""CREATE TABLE IF NOT EXISTS details_actions (
            site TEXT, jour TEXT, cle TEXT, statut TEXT, bilan TEXT, suite TEXT, liens TEXT,
            PRIMARY KEY(site, jour, cle))""")
        if bilan or suite or liens:
            db.execute("""INSERT OR REPLACE INTO details_actions VALUES(?,?,?,?,?,?,?)""",
                       (site, jour.isoformat(), cle, statut, bilan, suite, json.dumps(liens)))
        db.execute("""INSERT INTO actions VALUES(?,?,?,?,?,?,?)
            ON CONFLICT(site, jour, cle) DO UPDATE SET titre=excluded.titre, statut=excluded.statut,
            conversation=excluded.conversation, preuve=excluded.preuve""",
                   (site, jour.isoformat(), cle, titre, statut, conversation, preuve))


def rendu(base, site, jour):
    lignes = []
    dates = ""
    details = {}
    if base.is_file():
        with closing(sqlite3.connect(f"{base.as_uri()}?mode=ro", uri=True)) as db:
            dates = " ".join(ligne[0] for ligne in db.execute(
                "SELECT DISTINCT jour FROM actions WHERE site=? ORDER BY jour DESC", (site,)))
            params = (site, jour.isoformat())
            lignes = db.execute("""SELECT cle,titre,statut FROM actions
                WHERE site=? AND jour=? ORDER BY rowid""", params).fetchall()
            if db.execute("SELECT 1 FROM sqlite_master WHERE name='details_actions'").fetchone():
                for cle, statut, bilan, suite, liens in db.execute(
                        "SELECT cle,statut,bilan,suite,liens FROM details_actions WHERE site=? AND jour=?", params):
                    details[cle, statut] = (bilan, suite, json.loads(liens))
    colonnes = {statut: [] for statut in STATUTS}
    for cle, titre, statut in lignes:
        contenu = []
        bilan, suite, liens = details.get((cle, statut), ("", "", []))
        if bilan:
            contenu.append(f"<p>{escape(bilan)}</p>")
        if suite:
            contenu.append(f"<p><strong>Prochaine étape</strong><br>{escape(suite)}</p>")
        for libelle, url in liens:
            if urlsplit(url).scheme == "https":
                contenu.append(f'<a href="{escape(url)}" target="_blank" rel="noopener noreferrer">{escape(libelle)}</a>')
        if contenu:
            carte = (f'<details data-cle="{escape(cle)}"><summary>{escape(titre)}</summary>'
                     f'<div class="detail-action">{"".join(contenu)}</div></details>')
        else:
            carte = f'<div class="action-simple">{escape(titre)}</div>'
        colonnes[statut].append(f"<li>{carte}</li>")
    sections = []
    for statut, cartes in colonnes.items():
        contenu = "<ul>" + "".join(cartes) + "</ul>" if cartes else "<p>Aucune action</p>"
        sections.append(f'<section class="colonne-actions"><h2>{statut} <small>{len(cartes)}</small></h2>'
                        f'{contenu}</section>')
    return f'<div class="colonnes-actions" data-jours="{escape(dates)}" tabindex="0" aria-label="Actions par statut">' + "".join(sections) + "</div>"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--domaine", required=True)
    p.add_argument("--lister", action="store_true", help="Afficher les clés et statuts du jour")
    for champ in ("cle", "titre", "conversation", "preuve"):
        p.add_argument("--" + champ)
    p.add_argument("--bilan", default="", help="Résultat ou constat concret à afficher")
    p.add_argument("--suite", default="", help="Prochaine étape vérifiée")
    p.add_argument("--lien", nargs=2, action="append", default=[], metavar=("LIBELLÉ", "URL"))
    p.add_argument("--statut", choices=STATUTS)
    p.add_argument("--date", type=date.fromisoformat, default=date.today())
    p.add_argument("--stockage", type=Path, default=PRIVE)
    args = p.parse_args()
    stockage = args.stockage.resolve()
    site = domaine(args.domaine)
    fiche = stockage / "projets" / identite(site) / "site.json"
    if not fiche.is_file() or json.loads(fiche.read_text())["domaine"] != site:
        p.error("Ouvrir d’abord le dashboard de ce projet.")
    base = stockage / "journal-actions.sqlite"
    if args.lister:
        print("Carte : préciser --bilan avec le résultat concret, --suite si nécessaire et --lien LIBELLÉ URL pour chaque livrable. Les références techniques restent privées.")
        if base.is_file():
            with closing(sqlite3.connect(f"{base.as_uri()}?mode=ro", uri=True)) as db:
                for ligne in db.execute("SELECT cle, statut, titre FROM actions WHERE site=? AND jour=? ORDER BY rowid",
                                       (site, args.date.isoformat())):
                    print(" · ".join(ligne))
        return
    if not all((args.cle, args.titre, args.conversation, args.preuve, args.statut)):
        p.error("Indiquer la clé, le titre, la conversation, la preuve et le statut.")
    enregistrer(base, site, args.date, args.cle, args.titre,
                args.statut, args.conversation, args.preuve, args.bilan, args.suite, args.lien)


if __name__ == "__main__":
    main()
