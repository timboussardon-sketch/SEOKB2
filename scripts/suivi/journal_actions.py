"""Journal privé des actions vérifiées dans les conversations du projet."""
import argparse
import json
import re
import sqlite3
from contextlib import closing
from datetime import date
from urllib.parse import urlsplit


from stockage import PRIVE
from projets import domaine, identite
from pathlib import Path

STATUTS = ("À faire", "En cours", "Bloqué", "Réalisé")
# « Choix du titre », « Le client tranche », « Publier après accord » : l’action attend une décision.
DECISION = re.compile(r"""^(?:(?:attendre|obtenir|demander)\ )?(?:l[ea]\ |l[’'])?(?:choix|accord|validation|décision)\b
    |^(?:(?:l[ea]\ |l[’'])?\S+\ )?(?:choisi[rt]|valider?|décider?|trancher?|arbitrer?)(?!\w)|^dire\ s[i’']
    |\b(?:après|sur)\ (?:l[’'])?accord\b""", re.I | re.X)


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


def recentes(base, site, jour):
    """État de chaque action à une date, jours du journal et pages du site traitées."""
    if not base.is_file():
        return dict(actions=[], jours=[], pages={})
    etats, pages = {}, {}
    with closing(sqlite3.connect(f"{base.as_uri()}?mode=ro", uri=True)) as db:
        jours = [ligne[0] for ligne in db.execute("SELECT DISTINCT jour FROM actions WHERE site=? ORDER BY jour DESC", (site,))]
        params = (site, jour.isoformat())
        textes = {}
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='details_actions'").fetchone():
            for cle, quand, statut, bilan, suite, liens in db.execute("""SELECT cle,jour,statut,bilan,suite,liens
                    FROM details_actions WHERE site=? AND jour<=?""", params):
                textes[cle, quand, statut] = dict(bilan=bilan, suite=suite,
                                                  liens=[x for x in json.loads(liens) if urlsplit(x[1]).scheme == "https"])
        for cle, quand, titre, statut in db.execute("""SELECT cle,jour,titre,statut FROM actions
                WHERE site=? AND jour<=? ORDER BY jour,rowid""", params):
            # Reprise un autre jour sans nouveau texte, la carte garde le précédent tant que le statut ne change pas.
            avant = etats.pop(cle, None)
            ancien = {x: avant[x] for x in ("bilan", "suite", "liens")} if avant and avant["statut"] == statut else {}
            detail = textes.get((cle, quand, statut)) or ancien or dict(bilan="", suite="", liens=[])
            etats[cle] = dict(cle=cle, jour=quand, titre=titre, statut=statut, **detail,
                              decision=statut != "Réalisé" and bool(DECISION.search(detail["suite"])))
        # Une page citée par une action réalisée n’attend plus, même si le dossier arrêté avant le dit encore.
        for quand, preuve in db.execute("""SELECT jour,preuve FROM actions WHERE site=? AND jour<=?
                AND statut='Réalisé' ORDER BY jour""", params):
            for url in re.findall(r"https://[^\s·,;|()«»\"']+", preuve):
                if urlsplit(url).hostname in (site, "www." + site):
                    pages[url.rstrip(".")] = quand
    return dict(actions=list(reversed(etats.values())), jours=jours, pages=pages)


def ouvertes(base, site, jour):
    """Actions laissées ouvertes un autre jour. Chacune garde sa clé jusqu’à sa clôture."""
    return [f"{x['cle']} · {x['statut']} · {x['titre']} · {x['jour']}" for x in reversed(recentes(base, site, jour)["actions"])
            if x["statut"] != "Réalisé" and x["jour"] < jour.isoformat()]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--domaine", required=True)
    p.add_argument("--lister", action="store_true", help="Afficher les clés du jour et les actions encore ouvertes")
    for champ in ("cle", "titre", "conversation", "preuve"):
        p.add_argument("--" + champ)
    p.add_argument("--bilan", default="", help="Résultat ou constat concret à afficher")
    p.add_argument("--suite", default="", help="Prochaine étape vérifiée. Commencer par « Choix », « Accord », « Validation » ou « Décision » quand l’action en attend une")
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
        for x in reversed(recentes(base, site, args.date)["actions"]):
            if x["jour"] == args.date.isoformat():
                print(" · ".join((x["cle"], x["statut"], x["titre"])))
        reste = ouvertes(base, site, args.date)
        if reste:
            print("Encore ouvertes d’un autre jour. Pour les faire avancer, reprendre leur clé avec la date du jour :", *reste, sep="\n")
        return
    if not all((args.cle, args.titre, args.conversation, args.preuve, args.statut)):
        p.error("Indiquer la clé, le titre, la conversation, la preuve et le statut.")
    avant = next((x for x in recentes(base, site, args.date)["actions"] if x["cle"] == args.cle), None)
    enregistrer(base, site, args.date, args.cle, args.titre,
                args.statut, args.conversation, args.preuve, args.bilan, args.suite, args.lien)
    if avant and avant["titre"] != args.titre:
        print(f"Cette clé portait « {avant['titre']} » ({avant['statut']}, {avant['jour']}). Pour une action différente, choisir une autre clé.")
    if args.statut == "Réalisé" and not args.bilan:
        print("Carte sans résultat. Relancer la même commande avec --bilan.")
    if args.statut == "Réalisé" and DECISION.search(args.suite):
        print("Cette carte est close et sa décision reste ouverte. L’enregistrer comme une action « À faire », avec sa propre clé.")
    reste = [] if avant else ouvertes(base, site, args.date)
    if reste:
        print("Nouvelle action enregistrée. Si elle prolonge l’une de celles-ci, reprendre plutôt sa clé :", *reste, sep="\n")


if __name__ == "__main__":
    main()
