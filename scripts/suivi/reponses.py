"""Réponses du client et états du plan d’action, conservés sur ce poste avec leur date."""
import re
import sqlite3
import unicodedata
from contextlib import closing
from datetime import datetime

from calculs import empreinte, exiger

# Ce que le client peut répondre, selon ce qui l’attend. Les libellés sont dans etats.js.
CHOIX = {"decision": ("accord", "modification", "question"),
         "engagement": ("fait", "delai", "question"),
         "point": ("accord", "fait", "delai", "question")}
A_PRECISER = ("modification", "question")
ETATS = ("À examiner", "En cours", "À valider", "Terminé")
LIMITE = 2000


def du_client(d, nom):
    simple = lambda t: re.sub("[\u0300-\u036f]", "", unicodedata.normalize("NFD", t or "")).lower()
    return simple(nom) in ("client", simple(d["nom"]))


def sujets(d):
    """Ce qui peut recevoir une réponse ou un état, avec l’empreinte du texte montré, la même dans les deux vues."""
    textes = {"action:" + a["id"]: [a["titre"]] for a in d["actions"]}
    if d["actions"]:
        textes["decision"] = [d["decision"], *(d["actions"][0][k] for k in ("titre", "responsable", "delai", "livrable"))]
    for e in d["engagements"]:
        if e["etat"] != "Tenu" and du_client(d, e["responsable"]):
            textes["engagement:" + e["id"]] = [e.get(k) for k in ("titre", "suite", "echeance", "report")]
    for x in d.get("points", []):
        if du_client(d, x["responsable"]):
            textes["point:" + x["id"]] = [x[k] for k in ("titre", "detail")]
    return {cle: (texte[0], empreinte(texte)[:16]) for cle, texte in textes.items()}


def enregistrer(base, d, demande):
    """Ajouter une ligne datée. Rien n’est effacé : la dernière prévaut et les précédentes restent."""
    exiger(type(demande) is dict and set(demande) == {"sujet", "valeur", "remarque"}
           and all(isinstance(x, str) for x in demande.values()), "Réponse incomplète.")
    sujet, valeur, genre = demande["sujet"], demande["valeur"], demande["sujet"].partition(":")[0]
    client, connus = d["role"] == "client", sujets(d)
    # Le consultant note l’avancement d’une action. Pour le reste, il peut seulement redemander une réponse.
    permis = CHOIX.get(genre) if client else ETATS if genre == "action" else ()
    exiger(permis is not None and sujet in connus and valeur in ("", *permis), "Cet élément n’attend pas de réponse ici.")
    remarque = "".join(c for c in demande["remarque"].replace("\r\n", "\n")
                       if c == "\n" or unicodedata.category(c) not in ("Cc", "Cs")).strip() if client and valeur else ""
    exiger(len(remarque) <= LIMITE, "Raccourcissez votre remarque à 2 000 caractères.")
    exiger(remarque or valeur not in A_PRECISER, "Précisez votre demande dans la remarque.")
    base.touch(mode=0o600, exist_ok=True)
    with closing(sqlite3.connect(base, timeout=10)) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS reponses (site TEXT, role TEXT, sujet TEXT, titre TEXT,
            empreinte TEXT, valeur TEXT, remarque TEXT, quand TEXT)""")
        db.execute("INSERT INTO reponses VALUES(?,?,?,?,?,?,?,?)",
                   (d["domaine"], d["role"], sujet, *connus[sujet], valeur, remarque,
                    datetime.now().astimezone().isoformat(timespec="minutes")))


def lire(base, d):
    """La réponse en vigueur et les précédentes. Quand le texte a changé, une nouvelle réponse est attendue."""
    connus, avis, etats, lignes = sujets(d), {}, {}, []
    if base and base.is_file():
        with closing(sqlite3.connect(base.as_uri() + "?mode=ro", uri=True, timeout=10)) as db:
            lignes = db.execute("""SELECT sujet,titre,empreinte,valeur,remarque,quand FROM reponses
                WHERE site=? ORDER BY rowid""", (d["domaine"],)).fetchall()
    for sujet, titre, marque, valeur, remarque, quand in lignes:
        en_vigueur = sujet in connus and connus[sujet][1] == marque
        genre, _, cle = sujet.partition(":")
        if genre == "action":
            if en_vigueur:
                etats[cle] = dict(valeur=valeur, quand=quand)
            continue
        fiche = avis.setdefault(sujet, dict(actuelle=None, avant=[]))
        ligne = dict(titre=titre, valeur=valeur, remarque=remarque, quand=quand) if valeur else None
        if en_vigueur:
            ligne, fiche["actuelle"] = fiche["actuelle"], ligne
        if ligne:
            fiche["avant"].insert(0, ligne)
    if d["role"] == "client":
        # Les états du plan et les éléments retirés de sa vue restent au consultant.
        return dict(avis={cle: x for cle, x in avis.items() if cle in connus}, etats={})
    return dict(avis=avis, etats={cle: x for cle, x in etats.items() if x["valeur"]})
