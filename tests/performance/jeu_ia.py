"""Jeu fictif du croisement IA : un atelier inventé, trois mois, un cas par piège. Aucun client réel.

Demandes attendues, écrites à la main avant tout calcul :
  août       P1 directe et signée (1 200 EUR, facture), P2 assistée et qualifiée, P3 déclarative et signée,
             P4 autre provenance et signée, P5 sans trace et refusée
  septembre  P6 directe et signée sans pièce, P7 traces contradictoires, P8 visite IA trop ancienne,
             P9 texte libre « Claude Martin », en attente
  octobre    P10 directe (provenance du formulaire), P11 et P12 un seul compte et une seule vente en USD, P11 assistée
"""
import json
from pathlib import Path

SITE = "https://atelier.test"
FIN = {"2026-08": "2026-08-31", "2026-09": "2026-09-30", "2026-10": "2026-10-31"}
CONFIG_IA = {"marque": {"noms": ["Atelier Nord"], "domaines": ["atelier.test"]},
             "concurrents": [{"nom": "Maison Sud", "noms": ["Maison Sud"], "domaines": ["maison-sud.test"]}],
             "signature_days": 45, "formulaires_commerciaux": ["devis"]}


def session(ident, quand, source, page="/offre", visiteur=None, **k):
    return dict({"session_id": ident, "visitor_id": visiteur or "v-" + ident, "started_at": quand, "referrer": source, "entry_url": SITE + page}, **k)


def envoi(ident, quand, sess=None, visiteur=None, prospect=None, **k):
    return dict({"submission_id": ident, "submitted_at": quand, "form_id": "devis", "entry_url": SITE + "/offre", "session_id": sess,
                 "visitor_id": visiteur, "lead_id": prospect}, **k)


def fiche(ident, demande, statut, le, **k):
    return dict({"lead_id": ident, "entry_url": SITE + "/offre", "entry_date": demande, "submitted_at": demande, "status": statut, "status_at": le}, **k)


GPT, GOOGLE = "https://chatgpt.com/", "https://www.google.com/"
SESSIONS = {
    "2026-08": [
        session("s1", "2026-08-05T10:00:00+02:00", GPT),
        session("s1", "2026-08-05T10:00:00+02:00", GPT),  # double exact
        session("s2a", "2026-08-10T09:00:00+02:00", "https://www.perplexity.ai/search", "/guide", "v2"),
        session("s2b", "2026-08-20T09:00:00+02:00", GOOGLE, visiteur="v2"),
        session("s4", "2026-08-12T09:00:00+02:00", GOOGLE),
        session("s0", "2026-08-13T09:00:00+02:00", None),
        session("s8a", "2026-08-02T09:00:00+02:00", GPT, "/guide", "v8")],
    "2026-09": [
        session("s6", "2026-09-04T10:00:00+02:00", None, utm_source="chatgpt.com"),
        session("s7", "2026-09-08T10:00:00+02:00", GOOGLE, utm_source="chatgpt.com"),  # adresse balisée recopiée ailleurs
        session("s8b", "2026-09-20T10:00:00+02:00", GOOGLE, visiteur="v8")],
    "2026-10": [
        session("s11a", "2026-10-02T10:00:00+02:00", "https://gemini.google.com/", "/guide", "v11"),
        session("s11b", "2026-10-06T10:00:00+02:00", None, visiteur="v11"),
        session("s11c", "2026-10-09T10:00:00+02:00", GPT, visiteur="v11")]}  # après la demande
FORMULAIRES = {
    "2026-08": [
        envoi("f1", "2026-08-05T10:20:00+02:00", "s1", "v-s1", "P1"),
        envoi("f1", "2026-08-05T10:20:00+02:00", "s1", "v-s1", "P1"),  # double exact
        envoi("f1b", "2026-08-06T10:20:00+02:00", None, None, "P1"),  # le même prospect écrit encore
        envoi("f2", "2026-08-20T09:30:00+02:00", "s2b", "v2", "P2"),
        envoi("f3", "2026-08-21T09:30:00+02:00", None, None, "P3", declared_source="ChatGPT"),
        envoi("f4", "2026-08-12T09:30:00+02:00", "s4", "v-s4", "P4"),
        envoi("f5", "2026-08-25T09:30:00+02:00", None, None, "P5"),
        envoi("t1", "2026-08-25T11:30:00+02:00", "s1", None, None, test=True),
        envoi("n1", "2026-08-26T11:30:00+02:00", None, None, None, form_id="newsletter")],
    "2026-09": [
        envoi("f6", "2026-09-04T10:30:00+02:00", "s6", "v-s6", "P6"),
        envoi("f7", "2026-09-08T10:30:00+02:00", "s7", "v-s7", "P7"),
        envoi("f8", "2026-09-20T10:30:00+02:00", "s8b", "v8", "P8"),
        envoi("f9", "2026-09-22T10:30:00+02:00", None, None, "P9", declared_source="Claude Martin, un ancien collègue")],
    "2026-10": [
        envoi("f10", "2026-10-03T10:30:00+02:00", None, None, "P10", referrer=GPT),
        envoi("f11", "2026-10-06T10:30:00+02:00", "s11b", "v11", "P11"),
        envoi("f12", "2026-10-20T10:30:00+02:00", None, None, "P12")]}
CRM = {
    "2026-08": [
        fiche("P1", "2026-08-05", "qualified", "2026-08-07"),
        fiche("P1", "2026-08-05", "won", "2026-09-10", revenue=1200, currency="EUR", revenue_proof="preuves/facture-1.txt"),
        fiche("P2", "2026-08-20", "qualified", "2026-08-25"),
        fiche("P3", "2026-08-21", "won", "2026-09-01", revenue=900, currency="EUR", revenue_proof="facture 2"),
        fiche("P4", "2026-08-12", "won", "2026-09-01", revenue=5000, currency="EUR", revenue_proof="facture 3", attribution="directe"),
        fiche("P5", "2026-08-25", "rejected", "2026-08-28")],
    "2026-09": [
        fiche("P6", "2026-09-04", "won", "2026-10-01", revenue=700, currency="EUR"),
        fiche("P7", "2026-09-08", "qualified", "2026-09-12"),
        fiche("P8", "2026-09-20", "rejected", "2026-09-25"),
        fiche("P9", "2026-09-22", "pending", "2026-09-25")],
    "2026-10": [
        fiche("P10", "2026-10-03", "rejected", "2026-10-10"),
        fiche("P11", "2026-10-06", "won", "2026-11-01", revenue=3000, currency="USD", revenue_proof="contrat 11", account_id="C1", deal_id="D1"),
        fiche("P12", "2026-10-20", "won", "2026-11-01", revenue=3000, currency="USD", revenue_proof="contrat 11", account_id="C1", deal_id="D1")]}
# (question, situation, réponses par mois). Septembre reprend les questions d'août, octobre change de modèle.
ENSEMBLE, SEULE, RIVALE, AUCUNE = "Je recommande Atelier Nord. Maison Sud existe aussi.", "On trouve Atelier Nord en ville.", "Maison Sud est connue.", "Plusieurs ateliers existent."
REPONSES = {"2026-08": {"q1": [ENSEMBLE, RIVALE], "q2": [AUCUNE, SEULE]}, "2026-09": {"q1": [ENSEMBLE, ENSEMBLE], "q2": [AUCUNE, AUCUNE], "q3": [SEULE]}, "2026-10": {"q1": [ENSEMBLE]}}
SITUATIONS = {"q1": "Premier achat", "q2": "Changement de fournisseur", "q3": None}


def observation(mois, question, n, texte, **k):
    cite = "Je recommande" in texte
    return dict({"schema": "geo-observation/1", "date": f"{mois}-15T10:0{n}:00+02:00", "prompt": question, "intention": None, "situation_achat": SITUATIONS[question],
                 "url_releve": None, "moteur": "chatgpt", "modele": "modele-b" if mois == "2026-10" else "modele-a", "surface": "interface", "pays": "FR",
                 "langue": "fr", "recherche_web": "activee", "personnalisation": "aucune", "memoire": "aucune", "contexte_conversationnel": "aucun", "tour": 1,
                 "reglages": {}, "statut": "ok", "texte": texte, "passage": n, "releve": mois, "citations": [{"url": SITE + "/offre"}] if cite else [],
                 "panneau": [{"url": SITE + "/offre"}] if texte in (ENSEMBLE, SEULE) else []}, **k)


def ecrire(chemin, valeur):
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(json.dumps(valeur, ensure_ascii=False))


def source(mois, lignes, **k):
    return dict({"from": mois + "-01", "through": FIN[mois], "updated_at": "2026-12-15", "scope": "site entier", "tracking_version": "mesure 1",
                 "qualification_rule": "règle 1", "exhaustive": True, "rows": lignes}, **k)


def installer(projet, config):
    """Écrit les entrées fictives et rend la configuration complétée."""
    config = dict(config, ia=CONFIG_IA, timezone="Europe/Paris", attribution_days=30, qualification_days=30, expected_sources=["cms"])
    ecrire(projet / "config.json", config)
    for mois in FIN:
        ecrire(projet / "inputs" / (mois + ".json"), {"sources": {
            "cms": {"from": mois + "-01", "through": FIN[mois], "rows": [{"url": SITE + "/offre", "status": 200, "version": "v1", "role": "commercial", "content": "Devis en ligne."}]},
            "sessions": source(mois, SESSIONS[mois]), "formulaires": source(mois, FORMULAIRES[mois]), "crm": source(mois, CRM[mois])}})
    lignes = [observation(m, q, n, t) for m, qs in REPONSES.items() for q, ts in qs.items() for n, t in enumerate(ts, 1)]
    f = projet / "inputs/ia/visibilite/releve.jsonl"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("\n".join(json.dumps(o, ensure_ascii=False) for o in [*lignes, lignes[0]]))  # la dernière est un double
    (projet / "preuves").mkdir(exist_ok=True)
    (projet / "preuves/facture-1.txt").write_text("Facture fictive")
    return config


def modifier(projet, mois, nom, change):
    f = projet / "inputs" / (mois + ".json")
    d = json.loads(f.read_text(encoding="utf-8"))
    d["sources"][nom] = change(d["sources"][nom])
    ecrire(f, d)
