"""Rapproche les engagements datés de la roadmap et les dossiers de suivi."""
from datetime import date

from storage import last_day


def suivi(actions, tickets, month, asof):
    cutoff = min(asof[:10], last_day(month).isoformat())
    current = {}
    for item in actions:
        if not all(isinstance(item.get(k), str) and item[k].strip()
                   for k in ("id", "action", "source", "version", "validation", "critere")):
            raise ValueError("Engagement incomplet : id, action, source, version, validation et critere requis")
        validated = date.fromisoformat(item["validation"]).isoformat()
        if item.get("echeance"):
            date.fromisoformat(item["echeance"])
        if validated > cutoff:
            continue
        key = item["id"]
        previous = current.get(key)
        if previous and previous["validation"] == validated and previous != item:
            raise ValueError(f"Deux versions concurrentes le même jour pour {key}")
        if not previous or previous["validation"] < validated:
            current[key] = item
    dossiers = {t["id"]: t for t in tickets}
    results = []
    for key, item in sorted(current.items()):
        ticket = dossiers.get(item.get("ticket"))
        state, proof, outcome = "Mise en œuvre à vérifier", None, "Non mesuré"
        maintenance = None
        if ticket and item.get("scope") and item["scope"] == ticket["scope"]:
            if ticket.get("defer_until"):
                state = "Reporté à " + ticket["defer_until"]
            if ticket.get("deployed_on") and ticket["deployed_on"][:10] <= cutoff and ticket.get("deployment_proof"):
                proof = ticket["deployment_proof"]
                maintenance = ticket.get("current_version_status")
                state = "Déploiement vérifié"
                if ticket["state"] in ("version à réconcilier", "déploiement hors accord"):
                    state = "Déploiement à réconcilier"
                elif ticket.get("measurement_proof"):
                    outcome = ticket["state"]
            elif ticket.get("accepted_on") and not ticket.get("defer_until"):
                state = "Accepté, mise en œuvre à vérifier"
        elif item.get("ticket"):
            state = "Lien au dossier à réconcilier"
        results.append(dict(item, execution=state, maintien=maintenance, preuve=proof, resultat=outcome,
                            echu=bool(item.get("echeance") and item["echeance"] <= cutoff)))
    return results
