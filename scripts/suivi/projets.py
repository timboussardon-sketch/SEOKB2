"""Registre privé des sites. Une fiche par domaine, sans chargement de coffre implicite."""
from datetime import date, timedelta
from urllib.parse import urlsplit
import ipaddress
import json
import re

from calculs import (CATEGORIES, empreinte, evenements, exiger, fenetre, jour,
                     serie, valider_contenus)
from stockage import PRIVE, VUES, ecrire_immutable
from isolation import verifier_mandat, visible

REPERTOIRE = PRIVE / "projets"
CHAMPS = {"nom", "domaine", "objectif", "debut", "couleur"}
COULEURS = ("#2f4fe0", "#176956", "#82521a", "#6941b7", "#b33259", "#12618f")
RUBRIQUES = {"business": "Résultats business", "geo": "Citations IA", "indexation": "Indexation",
             "interventions": "Interventions", "plan": "Plan d’action", "engagements": "Engagements",
             "journal": "Rendez-vous", "livrables": "Livrables"}


def identite(hote):
    return "site-" + empreinte(hote)[:16]


def chaine(valeur, limite=128, obligatoire=True):
    exiger(isinstance(valeur, str) and len(valeur) <= limite
           and valeur.replace('\u00a0',' ').replace('\u202f',' ').isprintable(),
           "Texte invalide ou trop long.")
    exiger(not obligatoire or valeur.strip(), "Un champ obligatoire est vide.")
    return valeur.strip()


def domaine(valeur):
    message = "Indiquez le domaine du site, sans chemin, identifiant ni numéro de port."
    brut = chaine(valeur, 300).lower()
    try:
        adresse = urlsplit(brut if "://" in brut else "https://" + brut)
        hote = adresse.netloc.encode("idna").decode().removesuffix(".").removeprefix("www.")
        exiger(adresse.scheme in ("http", "https") and adresse.path in ("", "/")
               and not any(c in brut for c in "?#@\\") and len(hote) <= 253
               and len(hote.split(".")) >= 2 and not hote.rsplit(".", 1)[1].isdigit()
               and all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", mot)
                       for mot in hote.split(".")), message)
    except (ValueError, UnicodeError):
        raise ValueError(message) from None
    try:
        ipaddress.ip_address(hote)
    except ValueError:
        return hote
    raise ValueError(message)


def fiche(saisie):
    exiger(type(saisie) is dict and set(saisie) <= CHAMPS, "Champs du projet invalides.")
    nom = chaine(saisie.get("nom", ""), 85)
    hote = domaine(saisie.get("domaine", ""))
    obj = chaine(saisie.get("objectif", ""), 340, False)
    debut = chaine(saisie.get("debut", ""), 10, False)
    if debut:
        try:
            jour(debut)
        except (TypeError, ValueError):
            raise ValueError("Vérifiez la date de début.") from None
    couleur = saisie.get("couleur", COULEURS[0])
    exiger(couleur in COULEURS, "Couleur inconnue.")
    return dict(nom=nom, domaine=hote, id=identite(hote), objectif=obj, debut=debut, couleur=couleur)


def dossiers(repertoire=REPERTOIRE):
    """Vérifier les identités enregistrées et les affectations avant de servir un seul site."""
    reservations = set()
    projets = []
    for chemin in sorted(repertoire.glob("site-*/site.json")):
        exiger(chemin.resolve() == chemin, "Registre inaccessible par lien symbolique.")
        record = json.loads(chemin.read_bytes())
        projet = fiche({cle: record[cle] for cle in CHAMPS})
        ports = record["ports"]
        exiger(record == dict(**projet, ports=ports) and projet["id"] == chemin.parent.name,
               "Identité de site incohérente.")
        exiger(type(ports) is list and len(ports) == 2 and len(set(ports)) == 2 and
               all(type(p) is int and 20000 <= p <= 65535 and p not in reservations for p in ports),
               "Deux sites utilisent la même adresse locale ou un port invalide.")
        reservations.update(ports)
        projets.append(record)
    return projets


def enregistrer(site, repertoire):
    parent = repertoire / site["id"]
    exiger(parent.resolve() == parent and not parent.exists(), "Ce site existe déjà.")
    parent.mkdir(parents=True, mode=0o700, exist_ok=False)
    try:
        ecrire_immutable(parent, "site.json", json.dumps(site, ensure_ascii=False, sort_keys=True).encode())
    except Exception:
        if not any(parent.iterdir()):
            parent.rmdir()
        raise


def lire_releve(site, repertoire):
    """Uniquement le registre préparé pour le site. Aucune sélection de fichier depuis une URL."""
    chemin = repertoire / site["id"] / "suivi.json"
    exiger(chemin.resolve() == chemin, "Source indirecte interdite.")
    if not chemin.exists():
        return None
    exiger(chemin.is_file() and chemin.stat().st_size <= 32_000_000, "Registre illisible ou trop volumineux.")
    lot = json.loads(chemin.read_bytes())
    exiger(type(lot) is dict and lot, "Registre vide.")
    return lot


def _texte(obj, cle, obligatoire=True):
    return chaine(obj.get(cle, ""), 2400, obligatoire)


def _jour(obj, cle, fin):
    d = _texte(obj, cle)
    exiger(jour(d) <= jour(fin), "Activité postérieure au relevé.")
    return d


def _identifiant(obj):
    code = _texte(obj, "id")
    exiger(re.fullmatch(r"[a-z0-9-]{1,90}", code), "Identifiant de ligne invalide.")
    return code


def _retenir(ligne, prive):
    # Le marqueur d'ouverture doit être explicite à chaque niveau, y compris sur les étapes.
    return prive or (ligne.get("public") is True and visible(ligne))


def _contenus(lot, site, au, prive):
    resultat = []
    for c in lot.get("contenus", []):
        if not _retenir(c, prive):
            continue
        etapes = sorted((dict(type=_texte(e, "type"), date=_jour(e, "date", au), source=_texte(e, "source"))
                         for e in c["etapes"] if _retenir(e, prive) and not e.get("annule")), key=lambda x: x["date"])
        if not etapes:
            continue
        exiger(len({(e["type"], e["date"]) for e in etapes}) == len(etapes), "Étape dupliquée.")
        exiger(sum(e["type"] == "brief" for e in etapes) <= 1, "Premier brief dupliqué.")
        etats = {"remis": "Non publié", "remise": "Non publié", "publication": "Publié", "validation": "Validé", "attente": "En attente",
                 "page": "Rédigée", "redaction": "Rédigé", "brief": "Brief",
                 "reecriture": "Réécrit", "optimisation": "Optimisé"}
        types = [e["type"] for e in etapes]
        statut = "Publié" if "publication" in types else etats.get(types[-1], "Documenté")
        if "attente" in types and not c.get("finAttente"):
            statut = "En attente"
        elif statut == "En attente":
            statut = "Attente levée"
        adresse = _texte(c, "url", False)
        if adresse:
            exiger(urlsplit(adresse).scheme == "https" and urlsplit(adresse).netloc in (site["domaine"], "www." + site["domaine"]),
                   "URL en dehors du projet.")
        ligne = dict(id=_identifiant(c), titre=_texte(c, "titre"), etapes=etapes, statut=statut,
                     detail=_texte(c, "detail", False) if prive else "", url=adresse,
                     genre=_texte(c, "genre"), mot=_texte(c, "mot", False),
                     intention=_texte(c, "intention", False))
        if "attente" in types and c.get("finAttente"):
            ligne["finAttente"] = _jour(c, "finAttente", au)
            exiger(ligne["finAttente"] > max(e["date"] for e in etapes if e["type"] == "attente"),
                   "Fin d’attente incohérente.")
        resultat.append(ligne)
    # Normalisation réservée au contrôle des doublons. Conserver l'URL originale à l'écran.
    def canonique(url):
        if not url:
            return ""
        adresse = urlsplit(url)
        return adresse._replace(netloc=site["domaine"], path=adresse.path.rstrip("/")).geturl()
    valider_contenus([{**c, "url": canonique(c["url"])} for c in resultat], site["domaine"], au)
    return resultat


def _mesures(lot, au, prive):
    gsc = lot.get("google")
    if not gsc or not _retenir(gsc, prive):
        return [], {}, ""
    source = _texte(gsc, "source")
    lignes = []
    for ligne in gsc["jours"]:
        if not _retenir(ligne, prive):
            return [], {}, ""
        exiger(type(ligne["position"]) in (float, int), "Position invalide.")
        lignes.append(dict(keys=[_jour(ligne, "date", au)], clicks=ligne["clics"],
                           impressions=ligne["impressions"], position=ligne["position"]))
    if not lignes:
        return [], {}, ""
    jours = serie(lignes)
    fin = jours[-1]["date"]
    periodes = {str(t): fenetre(lignes, fin, t) for t in (7, 28, 91)}
    n = (jour(fin) - jour(jours[0]["date"])).days + 1
    exiger(n <= 7320, "Période de mesure trop longue.")
    periodes["tout"] = fenetre(lignes, fin, n)
    return jours, periodes, source


def edition(site, role, lot):
    """Créer indépendamment chaque audience avant d'agréger, y compris pour un site sans donnée."""
    exiger(role in VUES and site["id"] == identite(site["domaine"]), "Projet inconnu.")
    prive = role == "consultant"
    if lot is not None:
        exiger(type(lot) is dict and lot.get("mission") == site["id"] and lot.get("domaine") == site["domaine"],
               "Le relevé ne correspond pas au site.")
        verifier_mandat(lot, site["id"], site["domaine"])
        exiger(set(lot) <= {"mission", "domaine", "au", "contenus", "travaux", "google", "points"},
               "Le relevé contient des rubriques non prises en charge.")
        exiger(jour(lot["au"]) <= date.today(), "Date de relevé future.")
        for cle in ("contenus", "travaux", "points"):
            exiger(isinstance(lot.get(cle, []), list), "Liste attendue pour " + cle)
    lot = lot or {}
    au = lot.get("au") or date.today().isoformat()
    articles = _contenus(lot, site, au, prive)
    travaux = [dict(id=_identifiant(x), titre=_texte(x, "titre"), jour=_jour(x, "jour", au),
                    detail=_texte(x, "detail"), categorie=_texte(x, "categorie"), source=_texte(x, "source"))
               for x in lot.get("travaux", []) if _retenir(x, prive)]
    exiger(len({x["id"] for x in travaux}) == len(travaux), "Travail dupliqué.")
    even = evenements(articles, travaux, [], [], [], site["id"])
    points = []
    for x in lot.get("points", []):
        if not _retenir(x, prive):
            continue
        rubrique = _texte(x, "rubrique")
        exiger(rubrique in RUBRIQUES, "Rubrique inconnue.")
        statut = _texte(x, "statut")
        if not prive and re.search(r"\bbloqué|\bà relancer|\brelance à", statut, re.I):
            # Le blocage et la relance restent au consultant, comme pour un engagement.
            statut = "En cours"
        point = dict(id="point-" + _identifiant(x), titre=_texte(x, "titre"), rubrique=rubrique,
                     statut=statut, date=_jour(x, "date", au), source=_texte(x, "source"),
                     detail=_texte(x, "detail"), responsable=_texte(x, "responsable", False))
        if rubrique == "interventions" and point["statut"].casefold() not in ("annulé", "annulée"):
            point["controles"] = [(jour(point["date"]) + timedelta(days=n)).isoformat() for n in (7, 28, 56, 91)]
        points.append(point)
        even.append(dict(**point, mission=site["id"], type=RUBRIQUES[rubrique],
                         lien="point", cible=point["id"], resultat=None))
    exiger(len({e['id'] for e in even}) == len(even), "Identifiant de point dupliqué.")
    even.sort(key=lambda e: (e["date"], e["id"]), reverse=True)
    points.sort(key=lambda e: (e["date"], e["id"]), reverse=True)
    dates, periodes, source = _mesures(lot, au, prive)
    # Une période sans série complète reste inconnue, même si des jours voisins sont disponibles.
    etat = bool(even or dates)
    d = {k: site[k] for k in ("id", "nom", "couleur", "domaine", "objectif")}
    d.update(role=role, projet=True, fictif=False, renseigne=etat, au=au, debutMission=site["debut"] or None,
             debutActivite=min((e["date"] for e in even), default=au), defaut="28",
             categories=CATEGORIES, contenus=articles, travaux=travaux, evenements=even,
             engagements=[], interventions=[], appels=[], actions=[], livrables=[], sources={}, points=points,
             perimetre=source, rubriques=RUBRIQUES,
             fenetres={k: periodes.get(k, {"actuel": None, "avant": None}) for k in ("7", "28", "91", "tout")},
             serie=dates, sourceGoogle=source, couverture={"complet": False})
    d["identifiant"] = empreinte(d)[:16]
    return d
