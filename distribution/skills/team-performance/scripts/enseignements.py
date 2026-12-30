"""Dépôt des enseignements après l'accord du consultant.

Portée client : une fiche dans le coffre du client (`coffre` de config.json), sinon dans le dossier privé du projet.
Portée généralisable : une fiche preuve anonyme dans wiki/preuves du coffre, rattachée à une hypothèse existante.
Le statut de l'hypothèse n'est jamais modifié ici : la revue mensuelle et le consultant le tranchent.
"""
import re
from pathlib import Path

from chemins import coffre
from storage import digest, load, save

vault = coffre


def champ(texte, nom):
    m = re.search(rf"^{nom}: (.+)$", texte, re.M)
    return m[1].strip() if m else None


def appuis(hypothese, projet=None, verdict=None):
    """Projets distincts par verdict pour une hypothèse. Dix fiches d'un même client comptent pour un projet."""
    vus = {"validée": set(), "invalidée": set()}
    for f in (vault() / "wiki/preuves").glob("*-ens-*.md"):
        t = f.read_text(encoding="utf-8")
        if champ(t, "hypothese") == hypothese and champ(t, "verdict") in vus:
            vus[champ(t, "verdict")].add(champ(t, "projet_empreinte"))
    if projet:
        vus[verdict].add(projet)
    return {k: len(v) for k, v in vus.items()}


def controler_anonymat(texte, projet, cfg):
    marque = (cfg.get("ia") or {}).get("marque") or {}
    hotes = [cfg["domain"], *cfg.get("domains", []), *marque.get("domaines", [])]
    interdits = {projet.name, *marque.get("noms", []), *hotes, *(h.removeprefix("www.").split(".")[0] for h in hotes)}
    trouves = sorted(x for x in interdits if len(x) > 2 and re.search(rf"(?<!\w){re.escape(x)}(?!\w)", texte, re.I))
    if trouves or re.search(r"https?://|\b[\w-]+\.(?:fr|com|co|org|net|io)\b", texte, re.I):
        raise ValueError("L'énoncé général nomme le client ou une adresse. Le formuler sans élément identifiant.")


def fiche_client(e, d, cfg):
    initial, cible = e["etat_initial"] or {}, e["metrique_cible"] or {}
    return "\n".join([f"# {e['titre']}", "", f"Verdict : {e['verdict']}. {e['raison']}", "", f"- Hypothèse : {e['hypothese']}", f"- Pages : {', '.join(e['urls'])}",
                      f"- En ligne le : {e['deploye_le']}", f"- État initial : {initial.get('valeur')} ({initial.get('metrique')})", f"- Cible : {cible.get('cible')} ({cible.get('metrique')})",
                      f"- Mesure : {e['mesure']}", f"- Preuves : {' ; '.join(e['preuve'])}", f"- Accord du {d['date']} : {d['message']}", "",
                      f"Portée : {cfg['domain']} uniquement. Ce résultat ne vaut pas pour un autre site.", ""])


def deposer(projet, cfg, e, d):
    entete = ["---"]
    if d["portee"] == "client":
        base = Path(cfg["coffre"]).expanduser() / "wiki/apprentissage/enseignements" if cfg.get("coffre") else projet / "enseignements/fiches"
        if cfg.get("coffre") and not (Path(cfg["coffre"]).expanduser() / "wiki").is_dir():
            raise ValueError("Coffre du client introuvable ou sans dossier wiki")
        chemin = base / f"{e['id'].lower()}.md"
        entete += ["type: proof", f"title: \"{e['id']}, enseignement client\"", "tags: [preuve, apprentissage]", f"created: {d['date']}", f"updated: {d['date']}", "sources: 1",
                   "confidence: low", "status: stable", "portee: client", f"verdict: {e['verdict']}", "---", ""]
        corps = fiche_client(e, d, cfg)
    else:
        projet_ = digest(cfg["domain"])[:12]
        n = appuis(d["hypothese"], projet_, e["verdict"])
        etat = "contradictoire" if all(n.values()) else "candidat" if n[e["verdict"]] < 2 else "appuyé par plusieurs projets"
        chemin = vault() / "wiki/preuves" / f"{d['date']}-{e['id'].lower()}.md"
        entete += ["type: proof", f"title: \"Preuve, {e['id']}\"", "tags: [preuve, terrain, apprentissage]", f"created: {d['date']}", f"updated: {d['date']}", "sources: 1", "confidence: low",
                   "status: en-cours", f"hypothese: {d['hypothese']}", "portee: généralisable", f"verdict: {e['verdict']}", f"projet_empreinte: {projet_}", "---", ""]
        corps = "\n".join([f"# {d['enonce']}", "", f"Hypothèse liée : [[hypotheses]], {d['hypothese']}. Son statut n'a pas changé.", "", f"Verdict sur ce projet : {e['verdict']}. Mise en ligne le {e['deploye_le']}, bilan du mois {e['mois']}.", "",
                           f"Au {d['date']}, {n['validée']} projet(s) valident cette hypothèse et {n['invalidée']} l'invalident. État : {etat}.", "",
                           "Limites : un contexte par projet, aucune preuve de causalité. Le détail reste dans le registre privé du projet.", "", "Pages liées : [[preuves/index]] · [[hypotheses]]", ""])
    texte = "\n".join(entete) + corps
    if chemin.exists():
        if chemin.read_text(encoding="utf-8") == texte:
            return chemin
        raise ValueError(f"Fiche déjà déposée, à relire avant toute modification : {chemin}")
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(texte, encoding="utf-8")
    return chemin


def decider(projet, cfg, registre, ident, choix, portee, message, hypothese, enonce, jour):
    e = next((x for x in registre.get("boucle", {}).get("enseignements", []) if x["id"] == ident), None)
    if not e:
        raise ValueError("Enseignement inconnu dans la dernière édition de ce mois")
    if not message:
        raise ValueError("Consigner les mots du consultant avec --message")
    portee = portee or "client"
    if portee not in ("client", "généralisable"):
        raise ValueError("Portée attendue : client ou généralisable")
    d = dict(id=ident, decision={"retenir": "retenu", "rejeter": "rejeté"}[choix], portee=portee, verdict=e["verdict"], message=message, date=jour)
    if choix == "retenir":
        if e["verdict"] == "indécidable":
            raise ValueError("Un résultat indécidable reste au registre. Il ne devient pas un enseignement.")
        if portee == "généralisable":
            table = vault() / "wiki/hypotheses.md"
            if not re.fullmatch(r"H-\d{3}", hypothese or "") or not table.is_file() or not re.search(rf"^\| {hypothese} \|", table.read_text(encoding="utf-8"), re.M):
                raise ValueError("Une portée généralisable demande --hypothese H-NNN, présente dans wiki/hypotheses.md")
            if not enonce:
                raise ValueError("Une portée généralisable demande --enonce, sans élément identifiant")
            controler_anonymat(enonce, projet, cfg)
            d.update(hypothese=hypothese, enonce=enonce)
    ledger = projet / "enseignements/decisions.json"
    lignes = load(ledger, [])
    meme = next((x for x in lignes if {k: v for k, v in x.items() if k != "date"} == {k: v for k, v in d.items() if k != "date"}), None)
    chemin = deposer(projet, cfg, e, meme or d) if choix == "retenir" else None
    if not meme:
        save(ledger, [*lignes, d])
    return chemin
