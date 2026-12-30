"""Des réponses IA aux clients : l’historique de la Team Performance, lu par les deux vues.

Le dossier `.seokb/suivi/commerce-ia/` contient un fichier par site, déposé par la commande `ia dashboard` de la
Team Performance. Ce module ne lit ni CRM ni Analytics. Le client voit l’historique seulement après le partage.
"""
from datetime import datetime
import json

from calculs import empreinte, exiger

GARDES = ("site", "du", "au", "arrete_le", "statut", "categories", "signaux", "regles", "acquisition", "cohortes", "comparaisons")


def _json(fichier):
    try:
        contenu = json.loads(fichier.read_bytes())
    except (OSError, ValueError):
        return None
    return contenu if isinstance(contenu, dict) else None


def _marque(fichier):
    try:
        etat = fichier.stat()
    except OSError:
        return None
    return [etat.st_mtime_ns, etat.st_size]


def _fichiers(dossier, d):
    site = d["domaine"].removeprefix("www.")
    return dossier / (site + ".json"), dossier / (site + ".partage")


def suivi(dossier, d):
    """Un site réel, sur un poste qui tient un registre."""
    return bool(dossier) and not d.get("fictif") and not d["domaine"].endswith(".localhost")


def partager(dossier, d, oui):
    """L’accord vaut pour les historiques suivants, jusqu’à ce que le consultant y mette fin."""
    releve, accord = _fichiers(dossier, d)
    if not oui:
        return accord.unlink(missing_ok=True)
    exiger(_json(releve), "Aucun historique IA à partager pour ce site.")
    if not accord.exists():
        accord.touch(mode=0o600)
        accord.write_text(datetime.now().astimezone().isoformat(timespec="minutes"), encoding="utf-8")


def pour_client(r):
    """Les résultats. Les contrôles, les concurrents suivis et les conditions de mesure restent au consultant."""
    voix = lambda x: {k: v for k, v in x.items() if k != "concurrents"}
    bloc = lambda b: dict(b, part_de_voix=voix(b["part_de_voix"]))
    v = r["visibilite"]
    protocoles = [dict(id=p["id"], moteur=p["moteur"], mois={m: {s: bloc(b) for s, b in x.items()} for m, x in p["mois"].items()}) for p in v["protocoles"]]
    return dict({k: r[k] for k in GARDES if k in r},
                visibilite=dict(etat=v["etat"], raison=v["raison"], protocoles=protocoles, comparaisons=v["comparaisons"], ruptures=v["ruptures"]))


def lire(dossier, d, vu=""):
    """L’historique et son partage, ou rien si la page affiche déjà cette version."""
    releve, accord = _fichiers(dossier, d)
    consultant = d["role"] == "consultant"
    partage = accord.read_text(encoding="utf-8") if accord.is_file() else None
    ouvert = consultant or partage is not None
    version = empreinte([_marque(releve) if ouvert else None, partage])[:16]
    if vu == version:
        return None
    contenu = _json(releve) if ouvert else None
    if not consultant:
        return dict(version=version, releve=contenu and pour_client(contenu))
    return dict(version=version, releve=contenu, partage=partage)
