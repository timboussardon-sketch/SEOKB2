"""Observation GEO : dimensions, états et clé de série. Aucun réseau, aucun modèle.

Une observation = une réponse d'un moteur à un prompt, dans des conditions données, relue pour une marque.

Trois règles portent tout le module :
- une dimension inaccessible vaut None (« inconnu »), jamais une valeur supposée ;
- toute condition de mesure différente ouvre une autre série ;
- deux relevés dont une condition est inconnue ne sont pas déclarés comparables.
"""
from __future__ import annotations

import hashlib
import json
from typing import List, Optional

SCHEMA = "geo-observation/1"

# États d'un signal.
OUI, NON, INCONNU, SANS_OBJET = "oui", "non", "inconnu", "sans_objet"
ETATS = (OUI, NON, INCONNU, SANS_OBJET)

SIGNAUX = {
    "mention": "Mention de marque",
    "recommandation": "Recommandation explicite",
    "citation_integree": "Citation intégrée dans la réponse",
    "panneau_sources": "Présence dans le panneau Sources",
    "url_texte": "Simple URL dans le texte",
    "liste_ordonnee": "Position dans une liste ordonnée",
    "citation_tierce": "Citation tierce documentant la marque",
}

# Conditions de mesure : elles forment la clé de série avec la marque et le prompt.
CONDITIONS = ("moteur", "modele", "surface", "pays", "langue", "recherche_web", "personnalisation",
              "memoire", "contexte_conversationnel", "tour", "reglages")
# Dimensions descriptives : gardées sur chaque observation, elles ne séparent pas deux séries.
DESCRIPTIVES = ("date", "prompt", "intention", "situation_achat", "url_releve")
DIMENSIONS = DESCRIPTIVES + CONDITIONS

SURFACES = ("interface", "api")
RECHERCHE = ("imposee", "laissee_au_modele", "integree", "activee", "desactivee")
STATUTS = ("ok", "tronquee", "vide", "refus", "erreur", "non_exploitable")

# Valeur d'un réglage que la requête ne comporte pas (Gemini n'a pas de pays dans geo-citations).
# C'est un fait connu, à ne pas confondre avec une dimension inconnue.
NON_PARAMETRE = "non_parametre"
# Une requête API envoyée sans consigne système, sans historique et sans identifiant de conversation.
APPEL_ISOLE = {"surface": "api", "personnalisation": "aucune", "memoire": "aucune",
               "contexte_conversationnel": "aucun", "tour": 1}


def canonique(valeur) -> str:
    return json.dumps(valeur, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def empreinte(valeur, longueur: int = 12) -> str:
    return hashlib.sha256(canonique(valeur).encode("utf-8")).hexdigest()[:longueur]


def cle_serie(obs: dict, marque: dict, modele: Optional[str] = None) -> dict:
    """Ce qui définit une série. `modele` remplace celui d'un appel en erreur quand le relevé permet
    de l'attribuer (metriques.regrouper)."""
    cle = {c: obs.get(c) for c in CONDITIONS}
    if cle["modele"] is None and modele is not None:
        cle["modele"] = modele
    cle["prompt"] = obs["prompt"]
    cle["marque"] = {"noms": sorted(marque["noms"]), "domaines": sorted(marque["domaines"])}
    return cle


def conditions_inconnues(cle: dict) -> List[str]:
    return [c for c in CONDITIONS if cle.get(c) is None]


def _liens(valeur, champ: str, erreurs: List[str]) -> None:
    if valeur is None:
        return
    if not isinstance(valeur, list):
        erreurs.append("%s : liste ou null attendu" % champ)
        return
    for i, lien in enumerate(valeur):
        if not isinstance(lien, dict) or not str(lien.get("url") or "").startswith(("http://", "https://")):
            erreurs.append("%s[%d] : objet avec une url http(s) attendu" % (champ, i))
        elif set(lien) - {"url", "titre", "debut", "fin"}:
            erreurs.append("%s[%d] : champ inconnu %s" % (champ, i, sorted(set(lien) - {"url", "titre", "debut", "fin"})))


CHAMPS_IMPORT = set(DIMENSIONS) | {"schema", "id", "passage", "statut", "texte", "citations", "panneau", "non_resolues",
                                   "recherche_executee", "releve", "note"}


def valider_import(ligne: dict) -> List[str]:
    """Contrôle d'une ligne saisie ou importée (interface ou API). Rend la liste des erreurs.

    Chaque dimension doit être écrite : null dit « inaccessible ». Une dimension oubliée est une erreur,
    sinon un oubli de saisie passerait pour une donnée inaccessible.
    """
    if not isinstance(ligne, dict):
        return ["objet JSON attendu"]
    e = []
    if ligne.get("schema") != SCHEMA:
        e.append("schema : %s attendu" % SCHEMA)
    absents = [d for d in DIMENSIONS if d not in ligne]
    if absents:
        e.append("dimensions absentes, écrire null si inaccessible : %s" % ", ".join(absents))
    inconnus = sorted(set(ligne) - CHAMPS_IMPORT)
    if inconnus:
        e.append("champs inconnus : %s" % ", ".join(inconnus))
    for champ in ("date", "prompt", "moteur"):
        if not (isinstance(ligne.get(champ), str) and ligne[champ].strip()):
            e.append("%s : texte requis" % champ)
    if ligne.get("surface") not in SURFACES:
        e.append("surface : %s" % " ou ".join(SURFACES))
    if ligne.get("recherche_web") is not None and ligne["recherche_web"] not in RECHERCHE:
        e.append("recherche_web : %s ou null" % ", ".join(RECHERCHE))
    if ligne.get("statut") not in STATUTS:
        e.append("statut : %s" % ", ".join(STATUTS))
    if ligne.get("statut") in ("ok", "tronquee") and not (isinstance(ligne.get("texte"), str) and ligne["texte"].strip()):
        e.append("texte : requis quand une réponse a été obtenue")
    tour = ligne.get("tour")
    if tour is not None and (type(tour) is not int or tour < 1):
        e.append("tour : entier à partir de 1, ou null")
    for champ in ("personnalisation", "memoire", "contexte_conversationnel"):
        v = ligne.get(champ)
        if v is not None and not (isinstance(v, str) and v.strip()) and not (isinstance(v, dict) and v):
            e.append("%s : texte, objet descriptif ou null" % champ)
    if tour is not None and tour > 1 and ligne.get("contexte_conversationnel") == "aucun":
        e.append("contexte_conversationnel : « aucun » est impossible à partir du tour 2")
    if ligne.get("reglages") is not None and not isinstance(ligne["reglages"], dict):
        e.append("reglages : objet ou null")
    n = ligne.get("non_resolues", 0)
    if type(n) is not int or n < 0:
        e.append("non_resolues : entier positif ou nul")
    _liens(ligne.get("citations"), "citations", e)
    _liens(ligne.get("panneau"), "panneau", e)
    return e
