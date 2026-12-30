"""Arbitrages d'un cycle Performance. Les événements importés sont des attestations.

findings : constats du pilote, chaque constat nomme les URL, l'intervention et sa preuve.
events : décisions privées rattachées à l'empreinte « scope » de cette intervention.
completed_checks : [{key, urls, month, evidence, conclusion}]. La pièce locale doit
être archivée. Une portée partielle laisse les URL restantes à vérifier. Une
hypothèse de finding peut rester en veille avec decision_timing='conditional'
et decision_condition. La proposer à nouveau en 'immediate' si la condition est remplie.
decide est pur. render écrit exclusivement dans l'instantané fourni par l'appelant.
"""
from collections import Counter, defaultdict
from copy import deepcopy
import csv
from datetime import date, datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re

from storage import last_day, next_month
from portefeuille import DIMS, LABELS, action_family, business_rank, transversal
from resultats_pages import (build_results, sample_rows, result_summary, role_summary, click_reading, change_reading,
                             page_link, quantity, work_reference, METRICS)


RULES = {
    "incident": ("Technique", 0, "correction"),
    "mesure": ("Mesure", 1, "fiabilité des données"),
    "optimisation": ("Consultant", 2, "optimisation"),
    "maillage": ("Maillage", 2, "optimisation"),
    "redaction": ("Rédaction", 2, "optimisation"),
    "distribution": ("Distribution", 2, "amplification"),
    "acquisition": ("Acquisition", 2, "acquisition"),
    "experience": ("Performance", 2, "expérimentation"),
    "production": ("Stratégie de contenu", 2, "nouvelle page"),
}
HANDOFF = {
    "Technique": ["composant", "reproduction", "comportement attendu", "test de réception"],
    "Mesure": ["événements", "écart observé", "période affectée", "contrôle"],
    "Maillage": ["source", "emplacement", "ancre", "destination", "contrôle"],
    "Rédaction": ["extrait", "objection", "preuve attendue", "passages à préserver", "profil éditorial"],
    "Stratégie de contenu": ["intention", "offre", "preuve de demande", "doublons vérifiés", "brief"],
    "Distribution": ["public", "canal", "résultat attendu"],
}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def ticket_id(key, urls, component=None):
    """Un défaut commun confirmé garde son ID si d'autres URL sont découvertes."""
    target = ["composant", component] if component else ["pages", sorted(set(urls))]
    return "P-" + digest([key, target])[:12]


def number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def iso_date(value):
    return date.fromisoformat(str(value)[:10])


def as_list(value):
    return value if isinstance(value, list) else ([value] if value is not None else [])


def join(values):
    return " · ".join(str(v) for v in values if v is not None and v != "")


def portfolio_findings(config, analysis, manual, month):
    pages = analysis.get("pages", [])
    if not pages:
        return
    horizon = last_day(next_month(month)).isoformat()
    active = [p["url"] for p in pages if p.get("inventory_scope") == "portefeuille actif"]
    urls = active or [p["url"] for p in pages]
    missed = defaultdict(list)
    for page in pages:
        metric = page.get("role_result") or {}
        if not number(metric.get("target")) or not number(metric.get("value")) or not metric.get("evidence"):
            continue
        direction = metric.get("direction","min")
        below = metric["value"]<metric["target"] if direction=="min" else metric["value"]>metric["target"]
        if below and not any(page["url"] in f.get("urls",[]) and f.get("followup_kpi")==metric["metric"] for f in manual):
            group = tuple(metric[k] for k in ("role","metric","unit","target","source","scope","from","through")) + (direction,)
            missed[group].append((page["url"],metric))
    for group, observations in missed.items():
        role,metric,unit,target,source,scope,start,end,direction=group
        boundary="minimum" if direction=="min" else "maximum"
        proof=list(dict.fromkeys(o["evidence"] for _,o in observations))
        yield {"key":"objectif-role-"+digest(group[:6]+(direction,))[:12],"urls":[u for u,_ in observations],
               "shared_action":True,"kind":"mesure","title":f"Examiner l’écart sur {metric}",
               "fact":f"{source} · {scope} · du {start} au {end}. Cible : {target:g} {unit} ({boundary}). "
                      + " ".join(f"{u} : {o['value']:g} {unit}." for u,o in observations),
               "action":f"Vérifier la collecte de « {metric} » sur les pages concernées puis localiser l’étape en écart.",
               "followup_kpi":metric,"proof":proof,"owner":"Consultant Performance","next_check":horizon,"hours":0.5,
               "acceptance":"Documenter l’écart par URL sur la même population et vérifier la fiabilité du relevé.",
               "correction_condition":"Si la collecte est valide et que le point de rupture est reproduit, soumettre une correction ciblée.",
               "preserve":"Conserver le parcours pendant le diagnostic.",
               "missing":["Charge estimée pour le diagnostic initial. Chiffrer la correction après vérification."]}
    unavailable = {s for s in config.get("expected_sources",[]) if analysis.get("sources",{}).get(s,{}).get("status") == "absent"}
    qualification = any(action_family(t.get("title"),t.get("action"),t.get("key"))=="qualification" for t in manual)
    if {"crm", "analytics"}.issubset(unavailable) and not qualification:
        yield {"key":"donnees-conversion","work_group":"qualification","urls":urls,"component":"collecte-conversion","confirmed":True,
               "kind":"mesure","owner":"Mesure et responsable commercial","hours":0.5,
               "title":"Raccorder les entrées, les demandes et leur qualification",
               "fact":f"Les exports Analytics et CRM sont absents sur {len(urls)} URL du périmètre.",
               "proof":["registre.json · sources.analytics","registre.json · sources.crm"],
               "action":"Définir une cohorte commune puis rapprocher les demandes reçues et les prospects qualifiés.",
               "acceptance":"Documenter les dates, les formulaires, les identifiants et les écarts restants.",
               "next_check":horizon}
    for source in config.get("expected_sources", []):
        if source in ("crm","analytics") and {"crm","analytics"}.issubset(unavailable):
            continue
        manifest = analysis.get("sources", {}).get(source, {})
        if not manifest or manifest.get("status") != "absent":
            continue
        yield {"key": f"import-{source}", "urls": urls, "component": f"collecte-{source}", "confirmed": True,
               "kind": "mesure", "title": f"Rétablir la couverture {source}",
               "fact": f"Aucun export {source} utilisable pour {len(urls)} pages au {analysis.get('asof', month)}.",
               "proof": f"registre.json · analysis.sources.{source}",
               "action": f"Identifier le dernier export {source} valide, corriger l'import et relancer ce cycle.",
               "acceptance": f"Le manifeste {source} précise période, portée et limites après réimport.",
               "next_check": horizon, "hours": 0.5, "confidence": "haute",
               "missing": ["Charge estimative de diagnostic. La réparation éventuelle reste à chiffrer."]}
    routed = {u for f in manual if action_family(f.get("title"),f.get("action"),f.get("key")) == "sitemap" for u in f.get("urls",[])}
    for p in pages:
        redirect = p.get("redirect_check") or {}
        if not redirect or p["url"] in routed or (redirect["verified"] and not redirect["in_sitemap"]):
            continue
        sitemap = redirect["in_sitemap"]
        yield {"key":"redirection-sitemap" if sitemap else "reception-redirection","kind":"optimisation" if redirect["verified"] else "mesure",
               "title":"Corriger la redirection dans le sitemap" if sitemap else "Contrôler la chaîne HTTP",
               "confirmed":True,"urls":[p["url"]],"owner":"Technique","route_to":"Technique","hours":0.5,
               "action":p["next_check"] if not p["next_check"].startswith("Voir le dossier") else
                        "Vérifier la chaîne HTTP, corriger l’inventaire le cas échéant et contrôler sa réception.",
               "fact":redirect["status"],"proof":redirect["evidence"],"next_check":horizon}
    falling = [p for p in pages if any(r.startswith("perte de clics comparable") for r in
               p.get("priority_reasons", []) + p.get("historical_acquisition_reasons",[]))]
    if falling:
        deltas = {r["url"]:r for r in analysis.get("portfolio_comparison",{}).get("pages",[])}
        observations = []
        for p in falling:
            row = deltas.get(p["url"],{})
            old, now = row.get("before"), row.get("after")
            change = f"de {old} à {now} clics" if number(old) and number(now) else "perte de clics sur fenêtres comparables"
            observations.append(f"{p['url']} : {change}.")
        yield {"key":"recul-acquisition", "work_group":"analyse-acquisition","component":"revue des pertes d’acquisition",
               "urls":[p["url"] for p in falling], "kind":"acquisition", "title":"Examiner les principales pertes de clics",
               "fact":" ".join(observations),
               "proof":["registre.json · portfolio_comparison.pages"], "confirmed":True, "hours":1, "owner":"Consultant SEO",
               "action":"Comparer requêtes, impressions et position sur les mêmes fenêtres pour les pages en recul. Choisir ensuite les interventions justifiées.",
               "preserve":"Conserver les passages et liens utiles tant que la cause de la baisse reste ouverte.",
               "acceptance":"Rendre, pour chaque perte, une hypothèse sourcée et le contrôle qui la départage.",
               "next_check":horizon}
    zero_click = [p for p in pages if p.get("offer_visibility")]
    if zero_click:
        yield {"key":"offres-visibles-sans-clic","kind":"acquisition","component":"revue des offres sans clic",
               "work_group":"opportunite-offres","shared_action":True,"confirmed":False,
               "urls":[p["url"] for p in zero_click], "title":"Examiner les offres visibles sans clic",
               "fact":" ".join(f"{p['url']} : {p['offer_visibility']['impressions']} impressions, aucun clic."
                               for p in zero_click),
               "proof":[f"registre.json · {p['url']} · offer_visibility et sources GSC" for p in zero_click],
               "action":"Comparer les requêtes visibles à la promesse de chaque offre, puis vérifier la position et l’appareil avant toute intervention.",
               "preserve":"Conserver l’offre et le contenu tant que les observations ne départagent pas les explications.",
               "acceptance":"Documenter pour chaque URL l’intention, la position, les limites du volume et la prochaine vérification.",
               "hours":1,"next_check":horizon,"owner":"Consultant SEO"}
    for pattern in analysis.get("patterns", []):
        experiment = pattern.get("experiment") or {}
        if pattern.get("status") != "hypothèse à tester" or not experiment:
            continue
        context = pattern["context"]
        candidates = [p["url"] for p in pages if all(p.get(k) == v for k, v in context.items())
                      and p["url"] not in pattern.get("exclusions", {})]
        if not candidates:
            continue
        trait = pattern["trait"]
        yield {"key": "experience-" + digest([trait, context])[:10], "kind": "experience", "urls": candidates,
               "component": "plan expérimental " + trait + " " + digest(context)[:8], "confirmed": True,
               "fact": f"{trait} · taux observés par état : {display(pattern['groups'])}",
               "title": f"Préparer le protocole expérimental sur le trait « {trait} »",
               "hypothesis": pattern["conclusion"], "alternatives": ["Audience, saison ou configuration du parcours."],
               "proof": f"registre.json · analysis.patterns · {trait} · {context}",
               "action": "Sélectionner une cohorte indépendante et convenir du témoin et du gain minimal avant déploiement.",
               "preserve": "Garder les versions témoins inchangées.",
               "acceptance": experiment["success"], "rollback": experiment["stop"], "hours": 1,
               "handoff": experiment, "confidence": "moyenne", "next_check": horizon,
               "missing": ["Charge estimée pour la préparation du protocole. Recette et exécution à chiffrer."]}
    discrepancies = []
    for p in pages:
        differences = [s for s in p.get("limits", []) if s.startswith(("Dénominateur Analytics", "Changement de collecte Analytics",
                                                                      "Écart entre les événements formulaire"))]
        if differences and not any(f.get("kind")=="mesure" and p["url"] in f.get("urls",[]) for f in manual):
            m = p["metrics"]
            discrepancies.append({"url":p["url"], "signaux":differences, "événements":m.get("events"), "demandes":m.get("leads")})
    if discrepancies:
        yield {"key":"reconciliation-mesure", "work_group":"qualification", "shared_action":True, "component":"cohorte-formulaires",
               "kind":"mesure", "urls":[x["url"] for x in discrepancies], "confirmed":False, "owner":"Mesure",
               "fact":f"{len(discrepancies)} URL présentent un écart à instruire sur le parcours formulaire.",
               "title":"Rapprocher les événements formulaire et les prospects distincts",
               "proof":[f"registre.json · {x['url']} · analytics, crm et limites" for x in discrepancies],
               "action":"Distinguer formulaires répétés, consentement et fenêtres différentes par URL, dans un rapprochement de cohorte.",
               "acceptance":"Documenter chaque écart et sa preuve avant de valider le taux.",
               "hours":0.5, "confidence":"moyenne", "next_check":horizon,
               "handoff":{"observations par URL":discrepancies,"période":month},
               "missing":["Premier contrôle chiffré. Une cause commune reste à établir."]}
    for p in pages:
        if not (p.get("verdict") == "objectif observé atteint" and p.get("comparable")
                and p.get("version") and p.get("measured_version") == p["version"] and p.get("audience")
                and not p.get("limits") and number(p.get("metrics", {}).get("qualified"))
                and p["metrics"]["qualified"] > 0):
            continue
        if any(f.get("kind") == "distribution" and p["url"] in f.get("urls", []) for f in manual):
            continue
        channel = (p.get("distribution") or {}).get("channel") if isinstance(p.get("distribution"), dict) else None
        goal = p.get("goal") or {}
        yield {"key": "pilote-distribution", "kind": "distribution", "urls": [p["url"]],
               "title": "Préparer une diffusion pilote sur une audience comparable",
               "fact": f"{p['metrics']['qualified']} demandes qualifiées pour {p['metrics'].get('eligible')} entrées éligibles.",
               "proof": [f"registre.json · {p['url']} · {p['version']} · analytics et crm"],
               "action": f"Préparer un lot de diffusion pour {p['audience']} et définir la cohorte de comparaison.",
               "preserve": f"Conserver le contenu dans sa version {p['version']}.",
               "hours": 1, "impact": "moyen", "confidence": "moyenne", "confirmed": False,
               "acceptance": "Valider l'audience, le canal, le marquage et le garde-fou avant toute diffusion.",
               "handoff": {"public": p["audience"], "canal": channel or "à valider", "résultat attendu": goal},
               "next_check": horizon, "missing": ["Estimation de préparation uniquement. Valider le canal et la cohorte."]}


def findings(config, inputs, analysis, month):
    """Un signal partagé sans reproduction commune reste local à chaque URL."""
    records = []
    for row in analysis.get("issues", []):
        kind = row.get("kind", "incident" if row.get("confirmed") else "mesure")
        if not row.get("action") and row.get("hours") is None:
            row = dict(row, hours=0.5, action=f"Reproduire {row['code']} sur le composant ou l'URL, puis chiffrer la correction.",
                       missing=["Estimation du triage initial. Chiffrer la correction après reproduction."])
        records.append(dict(row, kind=kind, key=row.get("key", row["code"]),
                            proof=row.get("proof") or row.get("evidence"),
                            fact=row.get("fact") or row.get("title") or row["code"]))
    manual = inputs.get("findings", [])
    records.extend(portfolio_findings(config, analysis, manual, month))
    records.extend(manual)
    for row in records:
        urls = sorted(set(row.get("urls", [])))
        if not urls or not row.get("key") or not (row.get("proof") or row.get("evidence")):
            raise ValueError("Constat sans clé, URL ou preuve documentaire")
        if action_family(row.get("title"),row.get("action"),row.get("key")) == "sitemap":
            row = dict(row, route_to="Technique", work_group="sitemap")
        if row.get("confirmed") is not True and not row.get("shared_action") and len(urls) > 1:
            for url in urls:
                yield dict(row, urls=[url], component=None)
        else:
            yield dict(row, urls=urls)


def proposal(row, month):
    kind = row.get("kind", "optimisation")
    if kind not in RULES:
        raise ValueError(f"Catégorie de travail inconnue : {kind}")
    confirmed = row.get("confirmed") is True
    if kind == "incident" and not confirmed:
        kind = "mesure"
    urls = row["urls"]
    component = row.get("component") if confirmed or row.get("shared_action") else None
    hours = row.get("hours")
    if hours is not None and (not number(hours) or hours < 0):
        raise ValueError("Charge négative ou non numérique")
    objective = row.get("objective") or {}
    if objective and not isinstance(objective, dict):
        raise ValueError("Objectif structuré attendu")
    check = row.get("next_check")
    if check:
        iso_date(check)
    proof = as_list(row.get("proof") or row.get("evidence"))
    action = row.get("action") or row.get("verification") or (
        f"Reproduire le constat « {row['key']} » sur {urls[0]} et consigner le résultat."
    )
    ticket = {
        "id": ticket_id(row["key"], urls, component),
        "key": row["key"], "work_group":row.get("work_group"), "route_to":row.get("route_to"), "component": component, "urls": urls,
        "title": row.get("title") or row["key"], "kind": kind, "confirmed": confirmed,
        "fact": row.get("fact") or join(proof), "proof": proof, "action": action,
        "preserve": row.get("preserve") or "Limiter l’intervention au périmètre indiqué.",
        "owner": row.get("owner") or RULES[kind][0], "hours": hours,
        "dependencies": sorted(set(row.get("dependencies", []))),
        "acceptance": row.get("acceptance") or row.get("attendu") or "Vérifier le constat sur chaque URL et archiver la preuve.",
        "rollback": row.get("rollback") or "Suspendre le déploiement si le contrôle de réception échoue.",
        "expected_version": row.get("expected_version"), "objective": objective,
        "next_check": check, "hypothesis": row.get("hypothesis"),
        "alternatives": as_list(row.get("alternatives")), "missing": as_list(row.get("missing")),
        "confidence": row.get("confidence", "à vérifier"),
        "discriminating_check": row.get("discriminating_check") or row.get("verification"),
        "impact": row.get("impact"), "regression_risk": row.get("regression_risk"),
        "handoff": row.get("handoff", {}), "first_seen": month, "last_seen": month,
        "events": [], "history": [], "observation": "nouveau",
    }
    if row.get("decision_timing") not in (None, "immediate", "conditional"):
        raise ValueError("Échéance de décision inconnue, utiliser immediate ou conditional")
    ticket["decision_timing"] = row.get("decision_timing") or "immediate"
    ticket["decision_condition"] = row.get("decision_condition")
    for key in ("followup_kpi", "correction_condition"):
        if key in row:
            if not isinstance(row[key],str) or not row[key].strip():
                raise ValueError(f"Le champ {key} attend une consigne non vide.")
            ticket[key] = row[key].strip()
    if "steps" in row:
        steps = row["steps"]
        if not isinstance(steps, list) or not steps or not all(isinstance(s, str) and s.strip() for s in steps):
            raise ValueError("Les étapes doivent former une liste de consignes non vides.")
        ticket["steps"] = [s.strip() for s in steps]
    return ticket


def stamp(ticket):
    # Les preuves supplémentaires d'une action identique n'annulent pas son accord.
    contract = ("key", "urls", "component", "action", "owner", "hours", "dependencies", "acceptance",
                "expected_version", "objective", "rollback", "preserve", "handoff", "next_check")
    mandate = {k: ticket[k] for k in contract}
    if ticket.get("steps"):
        mandate["steps"] = ticket["steps"]
    for key in ("followup_kpi", "correction_condition"):
        if ticket.get(key):
            mandate[key] = ticket[key]
    return digest(mandate)


def collect_tickets(config, inputs, analysis, previous, month):
    old = {t["id"]: t for t in previous.get("decisions", {}).get("tickets", [])}
    # L'édition précédente constitue la mémoire des constats déjà livrés ce mois.
    # Les attestations de M-1 peuvent s'enrichir lors d'une révision tardive.
    for prior in inputs.get("_previous_tickets", []):
        key = prior["id"]
        carry = deepcopy(prior)
        if key in old:
            carry["events"] = list({digest(e): e for e in old[key]["events"] + carry["events"]}.values())
            carry["history"] = [h for h in old[key]["history"] if h["month"] != month] + [
                h for h in carry["history"] if h["month"] == month]
        old[key] = carry
    current = {}
    for row in findings(config, inputs, analysis, month):
        t = proposal(row, month)
        existing = current.get(t["id"])
        if existing:
            # Une annotation du directeur peut enrichir le constat mécanique portant la même clé.
            t["urls"] = sorted(set(t["urls"] + existing["urls"]))
            t["proof"] = list(dict.fromkeys(t["proof"] + existing["proof"]))
        current[t["id"]] = t
    for key, t in current.items():
        t["scope"] = stamp(t)
        if key in old:
            prior = old[key]
            t.update(first_seen=prior["first_seen"], events=deepcopy(prior["events"]),
                     history=deepcopy(prior["history"]))
            t["observation"] = "aggravé" if set(t["urls"]) > set(prior["urls"]) else "connu"
            if prior["state"] == "objectif atteint" and prior["last_seen"] != month:
                observed = None
                # Une observation postérieure au bilan peut rouvrir le même dossier.
                for row in inputs.get("findings", []):
                    if row.get("key") == t["key"] and row.get("observed_on"):
                        row_date = iso_date(row["observed_on"])
                        observed = max(observed, row_date) if observed else row_date
                if prior.get("measured_on") and observed and observed > iso_date(prior["measured_on"]):
                    t["observation"] = "revenu"
                    t["reopened_on"] = observed.isoformat()
                elif prior.get("reopened_on"):
                    t["reopened_on"] = prior["reopened_on"]
            elif prior.get("reopened_on"):
                t["reopened_on"] = prior["reopened_on"]
    for key in old.keys() - current.keys():
        current[key] = dict(deepcopy(old[key]), observation="non recontrôlé")
    return current


def event_key(e):
    # sorted() préserve l'ordre du journal quand deux dates n'ont pas d'heure.
    stamp = e.get("at") or e["date"]
    if len(stamp) == 10:
        return iso_date(stamp), -1.0
    instant = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    if instant.tzinfo is None:
        instant = instant.replace(tzinfo=timezone.utc)
    return iso_date(e["date"]), instant.timestamp()


def record_events(current, events, asof):
    warnings = []
    for event in events:
        key = event.get("id")
        if key not in current:
            warnings.append(f"Événement ignoré pour le dossier inconnu {key}.")
            continue
        if event.get("type") not in {"deferred", "accepted", "deployed", "measured"}:
            warnings.append(f"{key} · type d’événement inconnu.")
            continue
        if not event.get("scope") or not event.get("evidence") or not event.get("date"):
            warnings.append(f"{key} · événement sans portée, date ou preuve.")
            continue
        day = iso_date(event["date"])
        if day > iso_date(asof):
            continue
        if event["type"] == "deferred":
            try:
                until = event["until"]
                if date.fromisoformat(until + "-01").isoformat()[:7] != until:
                    raise ValueError()
            except (TypeError, ValueError, KeyError):
                warnings.append(f"{key} · report sans mois de reprise valide.")
                continue
        if event["scope"] != current[key]["scope"]:
            warnings.append(f"{key} · événement conservé sur une autre portée.")
        if event not in current[key]["events"]:
            current[key]["events"].append(deepcopy(event))
    return warnings


def compare_current_versions(ticket, pages, version, kind):
    """Un SHA de contenu et un identifiant de déploiement décrivent des objets différents."""
    incomplete = False
    for url in ticket["urls"]:
        page = pages.get(url, {})
        current = page.get("version")
        if not current or page.get("version_kind") != kind:
            incomplete = True
        elif current != version:
            return "version différente de même type"
    return "maintien actuel à vérifier" if incomplete else "même version observée"


UNMEASURED = "déploiement vérifié · effet non mesuré"


def assess(ticket, pages, month, asof, invalid, verified):
    events = sorted((e for e in ticket["events"] if e["evidence"] not in invalid and
                    (e["type"] not in {"measured", "deployed"} or e["evidence"] in verified)), key=event_key)
    events = [e for e in events if e["scope"] == ticket["scope"] and
              (not ticket.get("reopened_on") or iso_date(e["date"]) >= iso_date(ticket["reopened_on"]))]
    ticket.update(state="proposé", decision="Arbitrer l’intervention.", accepted_on=None,
                  deployed_on=None, measured_on=None, observed_version=None, observed_value=None,
                  defer_until=None, deployment_proof=None, measurement_proof=None,
                  observed_version_kind=None, current_version_status=None)
    permission = None
    deployment = None
    mandate_at_deployment = None
    measure = None
    for e in events:
        if e["type"] in ("accepted", "deferred"):
            permission = e
        elif e["type"] == "deployed":
            deployment = e
            mandate_at_deployment = permission
            measure = None
        elif e["type"] == "measured" and deployment:
            measure = e
    if permission and permission["type"] == "deferred":
        ticket["defer_until"] = permission["until"]
        ticket["state"] = "à réexaminer" if permission["until"] <= month else "reporté"
        ticket["decision"] = f"Réexaminer en {permission['until']}."
    if permission and permission["type"] == "accepted":
        ticket.update(accepted_on=permission["date"], state="accepté, publication à vérifier",
                      decision="Obtenir la date, la version en ligne et sa preuve.")
    if not deployment:
        return
    version = deployment.get("version")
    kind = deployment.get("version_kind")
    ticket.update(deployed_on=deployment["date"], observed_version=version, observed_version_kind=kind,
                  deployment_proof=deployment["evidence"])
    if not mandate_at_deployment or mandate_at_deployment["type"] != "accepted":
        ticket.update(state="déploiement hors accord", decision="Faire arbitrer la portée déployée.")
        return
    if permission and permission["type"] == "deferred":
        # Le report d'une suite conserve la preuve de ce qui est déjà en ligne.
        return
    if not version or not ticket["expected_version"] or version != ticket["expected_version"]:
        ticket.update(state="version à réconcilier", decision="Comparer la version en ligne à la version acceptée.")
        return
    ticket["current_version_status"] = compare_current_versions(ticket, pages, version, kind)
    if ticket["current_version_status"] == "version différente de même type":
        ticket.update(state="version à réconcilier", decision="Vérifier la date des empreintes CMS et du déploiement.")
        return
    if measure and measure.get("version") == version and measure.get("guardrail_breached") is True:
        ticket.update(state="régression observée", decision=ticket["rollback"], measured_on=measure["date"],
                      measurement_proof=measure["evidence"], observed_value=measure.get("value"))
        return
    check = ticket["next_check"]
    goal = ticket["objective"]
    observed = measure and measure.get("version") == version and number(measure.get("value"))
    comparable = observed and measure.get("comparable") is True and not measure.get("confounders")
    if not check and not goal and not comparable:
        ticket.update(state=UNMEASURED, decision="Conserver la réception historique. Aucun bilan d’effet convenu.")
        return
    if check and iso_date(asof) < iso_date(check):
        ticket.update(state="test en cours", decision="Conserver la version jusqu’au contrôle convenu.")
        return
    ticket.update(state="bilan indécidable", decision="Rapprocher une cohorte comparable, sa fenêtre et sa preuve.")
    if not observed:
        return
    ticket.update(measured_on=measure["date"], measurement_proof=measure["evidence"], observed_value=measure["value"])
    if comparable and not goal:
        ticket.update(state="mesure observée sans objectif", decision="Conserver la mesure descriptive et sa référence.")
        return
    if not (comparable and (not check or iso_date(measure["date"]) >= iso_date(check))
            and goal.get("metric") and measure.get("metric", goal["metric"]) == goal["metric"]
            and number(goal.get("target")) and number(goal.get("baseline")) and number(measure.get("value"))
            and goal.get("direction") in ("min", "max")):
        return
    reached = measure["value"] >= goal["target"] if goal["direction"] == "min" else measure["value"] <= goal["target"]
    if reached:
        ticket.update(state="objectif atteint", decision="Maintenir la version. Conserver le bilan et ses limites.")
    else:
        ticket.update(state="objectif manqué", decision="Examiner le point de rupture avant un second changement.")


def priority(t):
    severity = RULES[t["kind"]][1]
    business = {"fort": 0, "moyen": 1, "faible": 2}.get(t.get("impact"), 3)
    confidence = {"haute": 0, "élevée": 0, "moyenne": 1, "faible": 2}.get(t.get("confidence"), 3)
    risk = {"faible": 0, "moyen": 1, "fort": 2}.get(t.get("regression_risk"), 3)
    effort = t["hours"] if t["hours"] is not None else math.inf
    return (severity, business, confidence, effort, risk, t["first_seen"], t["id"])


def classify_checks(tickets, inputs, month, warnings):
    """Une pièce documente une vérification sur des URL pendant un mois. L'accord reste un événement distinct."""
    verified = set(inputs.get("verified_evidence", [])) - set(inputs.get("invalid_evidence", []))
    by_key = defaultdict(list)
    for check in inputs.get("completed_checks", []):
        key, ref, urls, conclusion = (check.get(k) for k in ("key", "evidence", "urls", "conclusion"))
        if check.get("month") != month:
            warnings.append(f"{key} · contrôle hors période, écarté.")
            continue
        if not isinstance(ref, str) or not ref.startswith(("preuves/", "evidence/")) or ref not in verified:
            warnings.append(f"{key} · contrôle sans pièce locale vérifiée.")
            continue
        if (not isinstance(key, str) or not key or not isinstance(urls, list) or not urls or
                not all(isinstance(u, str) and u for u in urls) or not isinstance(conclusion, str) or not conclusion.strip() or
                inputs.get("proof_manifest", {}).get(ref, {}).get("bytes") == 0):
            warnings.append(f"{key} · contrôle sans périmètre, pièce exploitable ou conclusion.")
            continue
        by_key[key].append(dict(month=month, urls=sorted(set(urls)), evidence=ref, conclusion=conclusion.strip()))
    matched = set()
    for t in tickets:
        perimeter = set(t["urls"])
        checks = [dict(c, urls=sorted(perimeter.intersection(c["urls"]))) for c in by_key.get(t["key"], [])
                  if perimeter.intersection(c["urls"])]
        t["completed_checks"] = list({digest(c):c for c in checks}.values())
        if checks:
            matched.add(t["key"])
        t["remaining_check_urls"] = sorted(perimeter.difference(u for c in checks for u in c["urls"])) if checks else []
        t["decision_availability"] = "immédiate"
        if t["deployed_on"] or t["defer_until"]:
            continue
        if checks and not t["remaining_check_urls"]:
            t["decision_availability"] = "contrôle effectué"
        elif not t["accepted_on"] and t.get("decision_timing") == "conditional":
            t["decision_availability"] = "conditionnelle"
        elif checks:
            t["decision_availability"] = "contrôle partiel"
        if not t["accepted_on"]:
            if t["decision_availability"] == "contrôle effectué":
                t["decision"] = "Conserver le contrôle documenté pour cette période."
            elif t["decision_availability"] == "conditionnelle":
                t["decision"] = t.get("decision_condition") or "Réouvrir la décision lorsque la condition indiquée dans l’action est observée."
    for key in sorted(by_key.keys() - matched):
        warnings.append(f"{key} · aucune URL de ce contrôle ne correspond à un dossier de cette clé.")


def schedule(tickets, config, month, asof):
    capacity = config.get("capacity_hours")
    reserved = config.get("reserved_hours", 0)
    if (capacity is not None and (not number(capacity) or capacity < 0)) or not number(reserved) or reserved < 0:
        raise ValueError("Capacité et charge réservée doivent être des heures positives ou nulles")
    due = next_month(month)
    open_week = min(4, 1 + (iso_date(asof).day - 1) // 7) if str(asof)[:7] == due else 1
    ordered = sorted((t for t in tickets if t.get("decision_availability") not in {"contrôle effectué","conditionnelle"}), key=priority)
    plan, accepted, planned, deferred = [], [], {}, []
    for t in ordered:
        state = t["state"]
        if state in ("objectif atteint", UNMEASURED, "mesure observée sans objectif"):
            continue
        if state == "proposé" and t["observation"] == "non recontrôlé":
            deferred.append({"id": t["id"], "reason": "Preuve à réactualiser sur le périmètre courant avant intervention."})
            continue
        if state == "reporté" and t["defer_until"] > due:
            deferred.append({"id": t["id"], "reason": t["decision"]})
            continue
        if t["deployed_on"]:
            check = t["next_check"]
            overdue = check and iso_date(check) < iso_date(asof)
            due_label = f"À reprogrammer (échéance du {check})" if overdue else check
            plan.append({"id": t["id"], "week": None, "hours": None, "task": t["decision"],
                         "reason": f"{state}. Contrôle à chiffrer.", "track": "contrôle", "due": due_label})
            continue
        if t["hours"] is None:
            deferred.append({"id": t["id"], "reason": "Charge à estimer avant affectation."})
            continue
        if t["accepted_on"]:
            accepted.append(t)
    # Les engagements consomment leur place avant les nouvelles propositions.
    committed = sum(t["hours"] for t in accepted)
    booked = reserved + committed
    awaiting = [t for t in ordered if t["hours"] is not None and not t["deployed_on"] and
                not any(r["id"] == t["id"] for r in deferred)]
    fulfilled = {t["id"] for t in tickets if t["state"] == "objectif atteint" or t.get("decision_availability") == "contrôle effectué"}
    counts = Counter(t["key"] for t in tickets)
    key_ids = {t["key"]: t["id"] for t in tickets if counts[t["key"]] == 1}
    elapsed = reserved
    while awaiting:
        progressed = False
        for t in list(awaiting):
            deps = [key_ids.get(dep, dep) for dep in t["dependencies"]]
            if any(dep not in planned and dep not in fulfilled for dep in deps):
                continue
            awaiting.remove(t)
            progressed = True
            urgent = t["kind"] == "incident" and t["confirmed"]
            if not t["accepted_on"] and capacity is not None and booked + t["hours"] > capacity and not urgent:
                deferred.append({"id": t["id"], "reason": "Capacité disponible épuisée."})
                continue
            if not t["accepted_on"]:
                booked += t["hours"]
            week = None if capacity is None else min(4, open_week + int(elapsed / max(capacity / (5 - open_week), 0.01)))
            if week:
                week = max([week] + [planned[d] for d in deps if d in planned])
            reason = "Engagement accepté." if t["accepted_on"] else RULES[t["kind"]][2].capitalize() + "."
            if urgent and capacity is not None and booked > capacity:
                reason += " Urgence en dépassement de capacité."
            if t.get("defer_until") == due:
                reason += " Échéance du report."
            check = t["next_check"]
            if check and iso_date(check) < iso_date(asof):
                reason += f" Contrôle du {check} à reprogrammer après mise en ligne."
                check = "À reconvenir après la mise en ligne"
            task = t["action"]
            if t.get("decision_availability") == "contrôle partiel":
                task += " Limiter la vérification aux URL restantes : " + ", ".join(t["remaining_check_urls"]) + "."
            plan.append({"id": t["id"], "week": week, "hours": t["hours"], "task": task,
                         "reason": reason, "track": "travail", "due": check})
            planned[t["id"]] = week
            elapsed += t["hours"]
        if not progressed:
            deferred.extend({"id": t["id"], "reason": "Dépendance à résoudre : " + join(t["dependencies"])} for t in awaiting)
            break
    return {"month": due, "capacity_hours": capacity, "reserved_hours": reserved, "committed_hours": committed,
            "booked_hours": booked, "overrun_hours": max(0, booked - capacity) if capacity is not None else None,
            "rows": plan, "deferred": deferred,
            "scenarios": [] if capacity is not None else [
                {"label": "engagements déjà pris", "hours": reserved + committed},
                {"label": "lot ordonné complet, hors travaux à chiffrer", "hours": booked}]}


def decide(config, inputs, analysis, previous, month, asof):
    previous = previous or {}
    current = collect_tickets(config, inputs, analysis, previous, month)
    warnings = record_events(current, inputs.get("events", []), asof)
    pages = {p["url"]: p for p in analysis.get("pages", [])}
    invalid = set(inputs.get("invalid_evidence", []))
    verified = set(inputs.get("verified_evidence", []))
    for t in current.values():
        for e in t["events"]:
            if e["evidence"] in invalid:
                warnings.append(f"{t['id']} · pièce manquante ou modifiée, attestation écartée : {e['evidence']}.")
            elif e["type"] in {"deployed", "measured"} and e["evidence"] not in verified:
                warnings.append(f"{t['id']} · attestation de {e['type']} sans pièce vérifiée, à contrôler.")
        assess(t, pages, month, asof, invalid, verified)
    classify_checks(current.values(), inputs, month, warnings)
    for t in current.values():
        point = {k: t.get(k) for k in ("scope", "state", "observation", "observed_version", "observed_version_kind", "current_version_status", "observed_value",
                                       "decision_availability", "completed_checks", "remaining_check_urls", "decision_condition")}
        t["history"] = [h for h in t["history"] if h["month"] != month] + [dict(point, month=month)]
    tickets = sorted(current.values(), key=priority)
    plan = schedule(tickets, config, month, asof)
    planned = {r["id"] for r in plan["rows"]}
    needs_arbitrage = {"régression observée": 0, "déploiement hors accord": 1, "version à réconcilier": 2,
                      "objectif manqué": 3}
    by_action = sorted(tickets, key=lambda t: (0 if t["kind"] == "incident" and t["confirmed"] else
                       needs_arbitrage.get(t["state"], 4), business_rank(t), priority(t)))
    candidates = [t for t in by_action if t["id"] in planned and business_rank(t)<9 and (t["state"] in
           {"proposé", "à réexaminer", "régression observée", "version à réconcilier", "objectif manqué", "déploiement hors accord"}
           or (t["state"] == "reporté" and t["defer_until"] == plan["month"]))]
    unique = {}
    for t in candidates:
        family = t.get("work_group") or action_family(t.get("title"),t.get("action"),t.get("key")) or t["action"].casefold()
        unique.setdefault(family,t["id"])
    top = list(unique.values())[:3]
    groups, duplicate_alerts = transversal(list(pages.values()),tickets)
    index_groups = {g["id"]:g for g in groups}
    if "qualification" in index_groups and any(
            analysis.get("sources",{}).get(s,{}).get("status")=="absent" for s in ("crm","analytics")):
        group = index_groups["qualification"]
        group["urls"] = sorted(set(group["urls"]) | {p["url"] for p in pages.values() if p.get("inventory_scope")=="portefeuille actif"})
    for task in analysis.get("shared_page_actions",[]):
        ident = task["id"]
        if ident in index_groups:
            group = index_groups[ident]
            group["urls"] = sorted(set(group["urls"] + task["urls"]))
        else:
            group = dict(task,ticket_ids=[],observations=[])
            groups.append(group)
            index_groups[ident] = group
        group["action"] = task["action"]
        duplicate_alerts.append(f"Instruction de page consolidée dans {ident} pour {len(task['urls'])} URL.")
    for group in groups:
        group["active_urls"] = [u for u in group["urls"] if pages.get(u,{}).get("inventory_scope")=="portefeuille actif"]
        group["other_urls"] = sorted(set(group["urls"])-set(group["active_urls"]))
    history = deepcopy(previous.get("decisions", {}).get("page_history", {}))
    for u, page in pages.items():
        h = history.get(u, [])
        point = {k: page.get(k) for k in ("version", "version_kind", "content_fingerprint", "content_fingerprint_kind", "content_change", "status", "review", "metrics", "verdict")}
        point["tickets"] = [t["id"] for t in tickets if u in t["urls"]]
        history[u] = [item for item in h if item["month"] != month] + [dict(point, month=month)]
    result = {"tickets": tickets, "arbitrages": top, "plan": plan, "warnings": warnings,
              "page_history": history, "outcomes": dict(Counter(t["state"] for t in tickets)), "transversal_groups":groups,
              "duplicate_alerts":duplicate_alerts,"validation_blockers":[]}
    from strategie import suivi
    result["strategie"] = suivi(inputs.get("engagements_strategiques", []), tickets, month, asof)
    validate_decisions(result)
    return result


def validate_decisions(d):
    tickets = {t["id"]: t for t in d["tickets"]}
    if len(tickets) != len(d["tickets"]) or any(stamp(t) != t["scope"] for t in tickets.values()):
        raise ValueError("Identifiant dupliqué ou mandat modifié")
    top = d["arbitrages"]
    plan = d["plan"]
    affected = [r["id"] for r in plan["rows"] + plan["deferred"]]
    refs = affected + top + [i for h in d["page_history"].values() for item in h for i in item["tickets"]]
    if not set(refs).issubset(tickets) or len(set(affected)) != len(affected):
        raise ValueError("Référence de dossier inconnue ou doublon dans le plan")
    if len(set(top)) != len(top) or len(top) > 3:
        raise ValueError("Arbitrages dupliqués ou trop nombreux")
    if any(tickets[key].get("decision_availability") in {"contrôle effectué","conditionnelle"} for key in top + [r["id"] for r in plan["rows"]]):
        raise ValueError("Un contrôle effectué ou une suite conditionnelle figure au plan immédiat")
    if any(r["hours"] is not None and (not number(r["hours"]) or r["hours"] < 0) for r in plan["rows"]):
        raise ValueError("Charge invalide")
    assigned = plan["reserved_hours"] + sum(r["hours"] or 0 for r in plan["rows"])
    assigned += sum(tickets[r["id"]]["hours"] or 0 for r in plan["deferred"] if tickets[r["id"]]["accepted_on"])
    if not math.isclose(plan["booked_hours"], assigned):
        raise ValueError("Charge affectée incohérente")



def display(value):
    if value is None or value == "":
        return "non renseigné"
    if isinstance(value, bool):
        return "oui" if value else "non"
    if isinstance(value, list):
        return join(display(x) for x in value) if value else "aucun"
    if isinstance(value, dict):
        return " · ".join(f"{k} = {display(v)}" for k, v in value.items()) or "non renseigné"
    if isinstance(value, float):
        return f"{value:.4f}".rstrip("0").rstrip(".").replace(".", ",")
    return str(value)


def cell(value):
    return display(value).replace("|", "\\|").replace("\n", " ").replace("\r", " ")


def csv_text(value):
    s = display(value)
    if s.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + s
    return s


def table(headers, rows):
    return ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|",
            *["| " + " | ".join(cell(v) for v in row) + " |" for row in rows], ""]


def field(label, value):
    return f"- **{label}** · {cell(value)}"


def goal_text(g):
    if not g or not g.get("metric"):
        return "Objectif à convenir avec le responsable."
    sign = {"min": "au moins", "max": "au plus"}.get(g.get("direction"), "cible")
    return f"{g['metric']} · référence {display(g.get('baseline'))}, {sign} {display(g.get('target'))}."


def filelink(t):
    return f"[{t['id']}](dossiers/{t['id']}.md)"


def data_line(analysis):
    b = analysis.get("business", {})
    cov = analysis.get("coverage", {})
    gsc = analysis.get("sources", {}).get("gsc", {})
    prop = b.get("gsc_property") or {}
    acquisition = [
        f"**Search Console · somme des lignes par URL** · {display(b.get('clicks'))} clics, "
        f"{display(b.get('impressions'))} impressions · du {display(gsc.get('effective_from'))} "
        f"au {display(gsc.get('effective_through'))}."
    ]
    if prop.get("status") in {"complet", "partiel"}:
        acquisition.append(f"**Search Console · total de la propriété** · {display(prop['clicks'])} clics, "
                           f"{display(prop['impressions'])} impressions · {prop['days']} jours documentés "
                           f"du {prop['from']} au {prop['through']} · {prop['status']}.")
    else:
        acquisition.append("**Search Console · total de la propriété indisponible** · "
                           + prop.get("limit", "Export journalier par propriété absent."))
    return [*acquisition, f"**Résultats commerciaux** · {display(b.get('qualified'))} demandes qualifiées, "
            f"{display(b.get('pending'))} en attente de qualification · "
            f"{display(b.get('leads'))} demandes dédupliquées. "
            f"Ventes attribuées : {display(b.get('won'))}.",
            f"**Portefeuille** · {display(cov.get('total'))} pages, {display(cov.get('measured'))} mesurées. "
            f"Relectures : {display(cov.get('reviewed'))}. Empreintes réutilisées : {display(cov.get('cached'))}. "
            f"Partielles : {display(cov.get('partial'))}. Inaccessibles : {display(cov.get('inaccessible'))}.",
            f"**Maturité commerciale** · {cell(analysis.get('commercial', {}).get('status'))}. "
            f"Date de contrôle : {cell(analysis.get('commercial', {}).get('mature_on'))}."]


def metrics_text(metrics):
    names = {"qualified": "qualifiées", "pending": "en attente", "assists": "assistances",
             "visits": "visites", "eligible": "éligibles", "onward": "passages vers offre",
             "clicks": "clics SEO", "impressions": "impressions", "rate": "taux"}
    return join(f"{names[k]} {display(v)}" for k, v in metrics.items() if k in names and v is not None) or "inconnus"


def write(path, lines):
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


# Les pièces internes gardent leurs libellés. Les deux synthèses portables
# conservent le texte des liens locaux sans rendre la destination cliquable.
PRIVATE_LOCATION = re.compile(
    r"(?i)(?:file://|https?://(?:localhost|127(?:\.\d+){3}|\[::1\])(?=[:/?#\s)]|$)"
    r"|(?<![\w/])(?:/Users/|/home/|/private/|/tmp/|~/|preuves/|evidence/|inputs/))[^\s|)]*"
)
CONTACT_ADDRESS = re.compile(r"(?i)(?:mailto:)?[\w.+%-]+@[\w.-]+\.[a-z]{2,}")


def consultant_text(line):
    def portable_link(match):
        label, target = match.groups()
        if PRIVATE_LOCATION.search(target) or CONTACT_ADDRESS.search(target):
            return label
        return match.group()
    line = re.sub(r"\[([^\]\n]+)\]\(([^)\n]+)\)", portable_link, line)
    line = PRIVATE_LOCATION.sub("pièce en annexe", line)
    return CONTACT_ADDRESS.sub("contact du dossier", line)


def business_overview(analysis):
    summary = analysis.get("business_summary") or {}
    measures = summary.get("mesures") or []
    if not measures:
        b = analysis.get("business", {})
        labels = (("leads","demandes"),("qualified","demandes qualifiées"),("pending","en attente"),("won","ventes attribuées"))
        observed = [f"{label} : {display(b[key])}" for key,label in labels if b.get(key) is not None]
        return [join(observed).capitalize() + "." if observed else "Les volumes commerciaux restent à établir."]
    def order(m):
        label = str(m.get("indicateur","")).casefold()
        words = ("revenu","signé","accord","qualifi","contact","démarrage","demande")
        return (m.get("valeur")==0, next((i for i,w in enumerate(words) if w in label),len(words)))
    known = sorted((m for m in measures if m.get("valeur") is not None), key=order)[:4]
    unknown = sorted((m for m in measures if m.get("valeur") is None), key=order)
    conclusion = summary.get("conclusion") or ""
    if "attribuable" in conclusion.casefold():
        unknown = [m for m in unknown if "attribuable" not in m["indicateur"].casefold()]
    result = []
    if known:
        facts = []
        for m in known:
            unit = m.get("unite")
            value = display(m["valeur"]) + (" " + str(unit) if unit not in (None,"","nombre","demandes") else "")
            facts.append(f"{cell(m['indicateur'])} : **{value}**")
        result.append(" · ".join(facts) + ".")
    if unknown:
        # Les mesures nulles ne deviennent jamais des résultats nuls.
        result.append("À établir : " + ", ".join(str(m["indicateur"]).lower() for m in unknown[:3]) + ".")
    if summary.get("conclusion"):
        result.append(cell(summary["conclusion"]))
    return result or ["Les volumes commerciaux restent à établir."]


def calendar_label(value):
    # Les libellés importés peuvent être des identifiants comme quinzaine-decembre.
    text = str(value or "").replace("quinzaine-", "quinzaine de ")
    for ascii_month, label in (("fevrier","février"),("aout","août"),("decembre","décembre")):
        text = text.replace(ascii_month,label)
    return text


def month_facts(analysis):
    facts = []
    comparison = analysis.get("portfolio_comparison") or {}
    common = comparison.get("comparable") or {}
    if common.get("urls") and number(common.get("before")) and number(common.get("after")):
        reference = calendar_label(comparison.get("reference"))
        period = calendar_label(comparison.get("periode"))
        dates = f" ({reference} / {period})" if reference and period else ""
        facts.append(f"Sur {common['urls']} URL comparables{dates}, les clics Google passent de "
                     f"{display(common['before'])} à {display(common['after'])}.")
        losses = sorted((r for r in comparison.get("pages",[]) if number(r.get("delta")) and r["delta"]<0),
                        key=lambda r:r["delta"])
        if losses:
            loss = losses[0]
            label = next((p.get("title") for p in analysis["pages"] if p["url"]==loss["url"]),None)
            label = label or loss["url"]
            facts.append(f"Plus forte baisse : {cell(label)} ({display(loss['before'])} puis {display(loss['after'])} clics).")
    business = analysis.get("business", {})
    source = analysis.get("sources", {}).get("gsc") or {}
    if not facts and number(business.get("clicks")) and source.get("effective_from") and source.get("effective_through"):
        facts.append(f"Les lignes Search Console par URL totalisent {display(business['clicks'])} clics "
                     f"du {source['effective_from']} au {source['effective_through']}.")
    prop = business.get("gsc_property") or {}
    if prop.get("status") in {"complet","partiel"}:
        facts.append(f"La propriété Search Console totalise {display(prop['clicks'])} clics et {display(prop['impressions'])} "
                     f"impressions du {prop['from']} au {prop['through']}.")
    return facts


def consultant_link(t, label):
    return f"[{cell(label)}](dossiers/{t['id']}.md)"


def action_title(ticket):
    title = ticket.get("title")
    if not title or title == ticket.get("key"):
        title = ticket.get("action") or "Examiner le dossier"
    words = title.split()
    return " ".join(words[:13]) + ("…" if len(words) > 13 else "")


def action_steps(ticket, row):
    task = row.get("task") or ticket["action"]
    if ticket.get("steps") and not ticket.get("deployed_on"):
        if ticket.get("remaining_check_urls"):
            return ["Limiter la reprise aux URL restant à vérifier dans la fiche.", *ticket["steps"]]
        return ticket["steps"]
    # Une condition, une négation ou une alternative reste attachée à sa consigne.
    if re.search(r"\b(si|sauf|sans|pour|avant|après|ou|ne|pas|avec|comment|afin|qui|que)\b", task, re.I):
        return [task]
    parts = re.split(r"(?:, puis | puis | et )(?=(?:enregistrer|harmoniser|valider|vérifier|contrôler|archiver|documenter)\b)", task)
    return [part[:1].upper() + part[1:] for part in parts]


def action_block(ticket, row, number, results, tickets=None, plan_month=None):
    """Rend le même mandat dans la synthèse et le plan, depuis le registre de l'édition."""
    deployed = bool(ticket.get("deployed_on"))
    fact = str(ticket["fact"]).strip()
    if len(fact) > 380:
        # Garder un constat entier. Le lien du titre donne accès à la preuve et à sa portée intégrales.
        sentences = re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-Ü0-9]|https?://)", fact)
        fact = sentences[0] if len(sentences[0]) <= 380 else f"Le constat détaillé porte sur {len(ticket['urls'])} URL. Consulter la fiche."
    success = ticket.get("acceptance") or "Critère à convenir avec le responsable."
    if deployed:
        fact = f"{ticket['state'].capitalize()} après la mise en ligne du {ticket['deployed_on']}."
        if ticket.get("measured_on") and ticket.get("observed_value") is not None:
            fact += f" Mesure du {ticket['measured_on']} : {display(ticket['observed_value'])} {ticket['objective'].get('metric','')}."
        success = ticket.get("discriminating_check") or "Critère du nouveau contrôle à convenir."
    steps = action_steps(ticket, row)
    hours = row.get("hours")
    effort = f"{display(hours)} h" if hours is not None else "Contrôle à chiffrer"
    due = row.get("due") or ticket.get("next_check") or "échéance à convenir"
    if plan_month and re.fullmatch(r"\d{4}-\d{2}-\d{2}",due) and due[:7] < plan_month:
        due += " · antérieur au mois du plan. Vérifier si ce contrôle a déjà eu lieu."
    owner = ticket.get("route_to") or ticket["owner"]
    lines = [f"### {number}. {consultant_link(ticket,action_title(ticket))}", "", f"**Fait observé** · {cell(fact)}", "",
             *[f"{i}. {cell(s)}" for i,s in enumerate(steps,1)], "",
             f"**Responsable** · {cell(owner)} · {effort}  ", f"**Prochain contrôle** · {cell(due)}  ",
             f"**Critère de réussite** · {cell(success)}", ""]
    urls = ticket.get("remaining_check_urls") or ticket["urls"]
    scope = join(page_link(u) for u in urls) if len(urls) <= 3 else f"{len(urls)} URL listées dans la fiche."
    objective = ticket.get("objective") or {}
    metric = objective.get("metric")
    followup = ticket.get("followup_kpi") or METRICS.get(metric,metric)
    if not followup:
        labels = sorted({results[u]["kpi"]["label"] for u in urls if u in results and results[u]["kpi"]["metric"]})
        followup = ", ".join(labels[:3]) if labels else "Indicateur à convenir."
        if len(labels)>3:
            followup += " et indicateurs des autres rôles dans la revue."
    correction = ticket.get("correction_condition") or ticket.get("rollback") or "Condition à convenir avant modification."
    lines += [f"**Périmètre** · {scope}  ", f"**Référence** · {cell(work_reference(ticket,results))}  ",
              f"**Indicateur à suivre** · {cell(followup)}  ", f"**Condition de correction** · {cell(correction)}", ""]
    if tickets is not None:
        week = f"Semaine {row['week']}" if row.get("week") else "Semaine à convenir"
        status = "À soumettre au consultant." if ticket["state"] == "proposé" else cell(ticket["state"]) + "."
        category = RULES[ticket["kind"]][2]
        reason = row["reason"]
        if reason.casefold().startswith(category.casefold() + "."):
            reason = reason[len(category)+1:].strip()
        lines.extend([f"{week} · {cell(category)} · {status}" + (f" {cell(reason)}" if reason else ""), ""])
        if ticket.get("dependencies"):
            names = {key: action_title(t) for t in tickets.values() for key in (t["id"],t["key"])}
            lines.extend(["Prérequis · " + join(names.get(key,key) for key in ticket["dependencies"]), ""])
    return lines


def performance_table(rows, followup):
    return table(["URL et rôle","Clics M−1 → M","Écart en clics","Résultat selon le rôle","Suite"], [
        (page_link(r["url"])+" · "+str(r["role"]),click_reading(r),change_reading(r),r["kpi"]["reading"],
         join(followup.get(r["url"],[])) or "Aucun chantier affecté.") for r in rows])


def page_followup(tickets,plan):
    rows = {r["id"]:i for i,r in enumerate(plan["rows"],1)}
    followup = defaultdict(list)
    for t in tickets.values():
        label = None
        if t["id"] in rows:
            label = f"Travail {rows[t['id']]}" + (" du groupe" if len(t["urls"])>1 else "")
        elif t.get("decision_availability") == "conditionnelle":
            label = "Décision conditionnelle"
        elif t.get("decision_availability") == "contrôle effectué":
            label = "Contrôle effectué"
        if label:
            for u in t.get("remaining_check_urls") or t["urls"]:
                followup[u].append(consultant_link(t,label))
    return followup


def render(registry, outdir):
    out = Path(outdir)
    dossiers = out / "dossiers"
    dossiers.mkdir(exist_ok=True, parents=True)
    month = registry["month"]
    a, d = registry["analysis"], registry["decisions"]
    tickets = {t["id"]: t for t in d["tickets"]}
    sources = a.get("sources", {})
    meta = f"{cell(registry.get('project'))} · période {month} · édition du {cell(registry.get('asof'))} · {cell(registry.get('status'))}."
    if registry.get("synthetic") or registry.get("demo") or "demo" in str(registry.get("project", "")).lower():
        meta += " Données fictives."
    lines = [f"# Annexe interne · {month}", "", meta, "", "[Retour au rapport](decisions.md)", "", "## Mesures commerciales et limites", ""]
    summary = a.get("business_summary") or {}
    if summary.get("mesures"):
        lines += [f"Période : {cell(summary.get('periode'))}", ""] + table(
            ["Indicateur", "Valeur", "Unité", "Périmètre", "Limite", "Pièce"],
            [(m.get("indicateur"),m.get("valeur"),m.get("unite"),m.get("perimetre"),m.get("limite"),m.get("preuve")) for m in summary["mesures"]])
        if summary.get("conclusion"):
            lines += [cell(summary["conclusion"]), ""]
    acquisition_urls, acquisition_property, business_detail, inventory_detail, maturity = data_line(a)
    lines += [business_detail, "", maturity, "", "## Ce qui explique le mois", "", acquisition_urls, "",
              acquisition_property, "", inventory_detail, ""]
    comp = a.get("portfolio_comparison", {})
    comparable = comp.get("comparable", {})
    if comparable:
        lines += [f"Portefeuille comparable · {cell(comp.get('reference'))} et {cell(comp.get('periode'))}. "
                  f"Clics : {cell(comparable.get('before'))} puis {cell(comparable.get('after'))}. "
                  f"Pertes {cell(comparable.get('losses'))}, gains {cell(comparable.get('gains'))}, "
                  f"variation nette {cell(comparable.get('net'))}.", ""]
    for item in a.get("change_reviews", []):
        lines += [f"- **{cell(item.get('action'))}** · {cell(item.get('objectif'))}. "
                  f"Référence {cell(item.get('reference'))}, version {cell(item.get('version'))}. "
                  f"Bilan sur {cell(item.get('fenetre'))} : {cell(item.get('resultat'))}. {cell(item.get('decision'))} "
                  f"Pièce : {cell(item.get('preuve'))}."]
    lines += ["", "### Mise en œuvre de la stratégie validée", ""]
    engagements = d.get("strategie", [])
    if engagements:
        lines += table(["Engagement et critère", "Référence validée", "Échéance", "Exécution", "Maintien actuel", "Dossier et preuve", "Résultat"], [
            (f"{e['id']} · {e['action']} · {e['critere']}", e["version"],
             e.get("echeance") or "à préciser", e["execution"], e.get("maintien"), join([e.get("ticket"),e.get("preuve"),e.get("source")]) or "à rapprocher",
             e["resultat"]) for e in engagements])
    else:
        lines += ["Aucun engagement de roadmap validée renseigné pour cette période. Exécution stratégique non évaluée.", ""]
    if registry.get("reasons"):
        lines += ["**Motifs du statut** · " + join(registry["reasons"]), ""]
    if a.get("quality"):
        lines += ["**Limites de mesure** · " + join(a["quality"][:3]), ""]
    changes = [t for t in tickets.values() if t["deployed_on"] and str(t["deployed_on"])[:7] == month]
    lines += ["### Mises en ligne et résultats", ""]
    lines += [f"- {filelink(t)} · {cell(t['title'])} · version {cell(t['observed_version'])}, "
              f"observée le {cell(t['deployed_on'])} · {cell(t['state'])}." for t in changes]
    if not changes:
        lines.append("Aucune mise en ligne établie par une preuve de déploiement pour ce mois.")
    changes_seen = []
    if registry.get("prior_month"):
        for page in a["pages"]:
            old = page.get("history", {}).get(registry["prior_month"], {})
            if page.get("version") and old.get("version") != page["version"] and (
                    not old.get("version") or old.get("version_kind") == page.get("version_kind")):
                changes_seen.append((page["url"], old.get("version", "première observation"), page["version"]))
    if changes_seen:
        lines += ["", f"{len(changes_seen)} nouvelle(s) empreinte(s) observée(s) dans le portefeuille. "
                  "Le journal de déploiement ci-dessus donne les dates établies.", ""]
        lines += table(["Page", "Référence", "Version observée"], changes_seen)
    prior = [t for t in tickets.values() if t["accepted_on"] or t["defer_until"] or t["deployed_on"]]
    lines += ["", "### Bilan des engagements", ""]
    if prior:
        lines += [" · ".join(f"{count} {state}" for state, count in Counter(t["state"] for t in prior).items()), ""]
        lines += table(["Dossier", "État", "Maintien actuel", "Objectif et référence", "Mesuré", "Suite"], [
            (filelink(t), t["state"], t.get("current_version_status"),
             "Aucun objectif de mesure convenu." if t["state"] == UNMEASURED else goal_text(t["objective"]),
             t["observed_value"], t["decision"]) for t in prior])
    else:
        lines += ["Aucun engagement antérieur documenté.", ""]
    lines += ["## Arbitrages et preuves", ""]
    for key in d["arbitrages"]:
        t = tickets[key]
        lines += [f"### {filelink(t)} · {cell(t['title'])}", "", field("Fait", t["fact"]), field("Pièces",t["proof"]),
                  field("Objectif",goal_text(t["objective"])),field("Mesuré",t["observed_value"]),
                  field("À préserver", t["preserve"]), field("Prochain contrôle", t["next_check"]),""]
    checks = [(t, h) for t in tickets.values() for h in t["history"] if h.get("completed_checks") or h.get("decision_availability") == "conditionnelle"]
    if checks:
        lines += ["## Contrôles effectués et décisions conditionnelles", ""]
        for t, h in checks:
            lines += [f"### {filelink(t)} · {cell(t['title'])} · {h['month']}", "", field("Suite",h["decision_availability"])]
            if h.get("decision_availability") == "conditionnelle":
                lines.append(field("Condition de réouverture",h.get("decision_condition") or t["action"]))
            for c in h.get("completed_checks", []):
                lines += [field("Portée vérifiée",c["urls"]),field("Verdict",c["conclusion"]),field("Pièce",c["evidence"])]
            if h.get("remaining_check_urls"):
                lines.append(field("URL restant à vérifier",h["remaining_check_urls"]))
            lines.append("")
    lines += ["[Revue de toutes les URL et dossiers d’exécution](revue.md)"]
    write(out / "annexe-interne.md",lines)

    status = str(registry.get("status") or "").split(" sur les mesures")[0]
    edition_date = str(registry.get("asof",""))[:10]
    subtitle = join([str(registry.get("project","")),edition_date,status])
    if registry.get("synthetic") or registry.get("demo") or "demo" in str(registry.get("project","")).lower():
        subtitle += " · Données fictives"
    period = str(summary.get("periode") or "").split(";")[0].strip()
    results = build_results(a)
    followup = page_followup(tickets,d["plan"])
    comparison = a.get("portfolio_comparison") or {}
    search = a.get("sources",{}).get("gsc") or {}
    dates = " → ".join(calendar_label(comparison.get(k)) for k in ("reference","periode") if comparison.get(k))
    if not dates and search.get("effective_from") and search.get("effective_through"):
        dates = f"{search['effective_from']} au {search['effective_through']}"
    window = dates or month
    lines = [f"# Résultats des pages · {month}","",subtitle,"","## Revue par page et par groupe","",
             f"**Périodes d’acquisition** · {cell(window)}", "", result_summary(results), "", role_summary(results), ""]
    if results:
        priority_urls={tickets[key]["urls"][0] for key in d["arbitrages"] if len(tickets[key]["urls"])==1}
        lines += performance_table(sample_rows(results,priority_urls),followup)
    lines += ["Une valeur absente est affichée par un tiret. Les clics décrivent l’acquisition. Le résultat du rôle dépend de son propre indicateur.", "",
              "[Résultats de toutes les URL](revue.md#résultats-par-url) · [Tableau filtrable](pages.csv)", "",
              "## Décisions à prendre",""]
    work_rows = {r["id"]:r for r in d["plan"]["rows"]}
    for idx, key in enumerate(d["arbitrages"],1):
        lines += action_block(tickets[key],work_rows[key],idx,results)
    if not d["arbitrages"]:
        lines += ["Aucun changement à arbitrer sur les preuves et la capacité disponibles.",""]
    lines += ["## Résultat business",""]
    if period:
        lines += [period,""]
    lines += [" ".join(business_overview(a)),""]
    if registry.get("ia"):
        from croisement_ia import rapport
        write(out / "ia.md", rapport(registry["ia"]))
        lines += ["[Des réponses IA aux clients](ia.md) : demandes, clients et chiffre d’affaires par origine prouvée.", ""]
    lines += ["## Ce qui explique le mois",""]
    facts = month_facts(a)
    lines += [f"- {f}" for f in facts[:3]] or ["La période ne permet pas encore d’établir une évolution comparable."]
    lines.append("")
    lines += ["### Couverture de la revue", ""]
    cov = a.get("coverage", {}).get("by_scope", {})
    if cov:
        lines += table(["Portefeuille", "URL", "Priorités à relire", "Lectures"], [
            (scope,c["total"],c["priority_pending"],c["readings"]) for scope,c in cov.items() if c["total"]])
    else:
        lines += [f"{len(a['pages'])} page(s) dans la revue de cette édition.", ""]
    lines += ["[Revue des pages et dossiers communs](revue.md) · [Mesures et historique des engagements](annexe-interne.md)",
              "", "## Prochain mois", ""]
    plan = d["plan"]
    capacity = f"Capacité : {cell(plan['capacity_hours'])} h." if plan.get("capacity_hours") is not None else "Capacité à confirmer."
    count = len(plan["deferred"])
    reports = "Aucun report." if not count else ("1 dossier reporté." if count == 1 else f"{count} dossiers reportés.")
    lines += [f"Charge chiffrée : {cell(plan['booked_hours'])} h. {capacity} {reports}", "", "[Travaux par semaine et dépendances](plan.md)",
              "", "## Apprentissages", ""]
    supported = [p for p in a.get("patterns",[]) if p.get("status") not in ("indécidable","signal exploratoire")]
    by_family = {}
    for signal in a.get("patterns",[]):
        if signal.get("dimension"):
            kind = signal["dimension"]
            if kind not in by_family or (by_family[kind]["status"]=="indécidable" and signal["status"]!="indécidable"):
                by_family[kind] = signal
    lines += [f"- **{cell(p['dimension'].capitalize())}** · {cell(p['status'])} · {cell(p['context'].get('role'))}. "
              f"{cell(p['conclusion'])} {cell(p['next_test'])}" for p in by_family.values()]
    lines += [f"- {cell(p.get('trait'))} · {cell(p.get('status'))}. {cell(p.get('conclusion'))}" for p in supported] or ([] if by_family else [
        "Aucune règle de production confirmée sur cette période. Conserver les contrôles proposés dans le plan."])
    # Les pièces détaillées restent dans la revue et les fiches, consultables par le consultant.
    write(out / "decisions.md", [consultant_text(line) for line in lines])

    lines = [f"# Revue exhaustive de {month}", "", meta, "", "[Ouvrir le tableau filtrable](pages.csv) · [Décisions](decisions.md)", "",
             "## Résultats par URL", "", f"Fenêtre d’acquisition · {cell(window)}", "",result_summary(results), ""]
    lines += performance_table(results.values(),followup) if results else ["Aucune URL documentée.",""]
    measured=[r for r in results.values() if r["kpi"].get("reported")]
    if measured:
        lines += ["## Provenance des indicateurs de rôle",""] + table(
            ["URL","Indicateur","Du","Au","Source","Portée","Limite","Pièce"],
            [(r["url"],o["metric"],o["from"],o["through"],o["source"],o["scope"],o["limit"],o["evidence"])
             for r in measured for o in [r["kpi"]["reported"]]])
    lines += ["## Couverture des sources", ""]
    lines += table(["Source", "Début", "Dernier jour couvert", "Statut", "Fraîcheur", "Limites"], [
        (k, s.get("effective_from", s.get("from")), s.get("effective_through", s.get("through")), s.get("status"), s.get("updated_at") or s.get("fetched_at") or s.get("freshness"), s.get("limits"))
        for k, s in sources.items()])
    if d.get("warnings") or a.get("quality"):
        lines += ["## Contrôles et limites", ""] + [f"- {cell(x)}" for x in a.get("quality", []) + d.get("warnings", [])] + [""]
    lines += ["## Dossiers transversaux", ""]
    for g in d.get("transversal_groups", []):
        lines += [f"### {cell(g['title'])}", "",field("Responsable",g["owner"]),field("Dossiers",g["ticket_ids"]),
                  field("URL actives",g.get("active_urls",g["urls"])),field("URL historiques ou hors inventaire actif",g.get("other_urls",[])),field("Preuves",g["observations"]),""]
    for issue in d.get("duplicate_alerts", []):
        lines.append(f"- {cell(issue)}")
    lines += ["", "## Pièces de la synthèse", ""]
    for m in a.get("business_summary", {}).get("mesures", []):
        lines.append(field(m.get("indicateur","Indicateur"),m.get("preuve")))
    for m in a.get("change_reviews", []):
        lines.append(field(m.get("action","Modification"),m.get("preuve")))
    lines += [""]
    fields = ["URL", "Statut", "Version", "Rôle", "Périmètre", "Relecture", "Motif de priorité", *LABELS, "Provenance des observations",
              "Sources", "Résultats", "Verdict", "KPI de rôle", "Objectif d’origine", "Limites", "Suite", "Groupe", "Dossiers",
              "Fenêtre acquisition","Situation acquisition","Clics M−1","Clics M","Écart en clics","Résultat de rôle","Statut de l’objectif","Chantiers proposés ou affectés",
              "Indicateur mesuré","Unité","Valeur de référence comparable","Valeur du rôle","Statut de la source","Producteur","Portée de la mesure","Début mesure du rôle","Fin mesure du rôle"]
    lines += ["## Portefeuille", ""]
    csv_rows, md_rows = [], []
    csv_pages = list(a["pages"])
    csv_pages.extend({"url":r["url"],"inventory_scope":"comparaison fournie uniquement","review":"aucune lecture du mois",
                      "sources":["portfolio_comparison.pages"],"limits":["URL présente uniquement dans la comparaison fournie."]}
                     for r in results.values() if not r["registry_page"])
    for p in csv_pages:
        u = p["url"]
        attached = [t for t in tickets.values() if u in t["urls"]]
        dimensions = p.get("dimensions",{})
        localized = [join(o["fact"] for o in dimensions.get(k,[])) or "non documenté" for k in DIMS]
        groups = [g["id"] for g in d.get("transversal_groups",[]) if u in g["urls"]]
        row = [u, p.get("status"), p.get("version"), p.get("role"),p.get("inventory_scope"),p.get("review_level",p.get("review")),
               p.get("priority_reasons"),*localized,{k:[o["evidence"] for o in observations] for k,observations in dimensions.items() if observations},
               p.get("source_refs") or p.get("sources"),
               metrics_text(p.get("metrics", {})), p.get("verdict"), p.get("kpi"), p.get("goal"), p.get("limits"), p.get("next_check"), groups]
        r=results[u]
        o=r["kpi"].get("reported") or {}
        based=[window,r["group"],quantity(r["old"]),quantity(r["new"]),quantity(r["delta"]),r["kpi"]["reading"],r["kpi"]["status"],
               join(action_title(t) for t in attached if t["id"] in work_rows) or "Aucun travail affecté",
               o.get("metric") or r["kpi"]["label"],o.get("unit"),(o.get("baseline") or {}).get("value"),r["kpi"].get("value"),
               o.get("status"),o.get("source"),o.get("scope"),o.get("from"),o.get("through")]
        # Les écarts négatifs et les zéros restent numériques dans le tableur.
        # Un champ de clics vide n'est pas imputé à zéro.
        csv_rows.append([csv_text(v) for v in row + [join(t["id"] for t in attached) or "aucun"] + based[:2]]
                        + [r["old"],r["new"],r["delta"]] + [csv_text(v) for v in based[5:10]]
                        + based[10:12] + [csv_text(v) for v in based[12:]])
        md_rows.append(row + [join(filelink(t) for t in attached) or "aucun"] + based)
    lines += table(fields, md_rows)
    with (out / "pages.csv").open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.writer(handle)
        writer.writerow(fields)
        writer.writerows(csv_rows)
    lines += ["## Références comparables", "",
              "Les demandes qualifiées sont attribuées à la page d’entrée. Les assistances se lisent par page et ne s’additionnent pas aux demandes.", ""]
    for page in a["pages"]:
        data = page.get("comparison", {})
        relevant = [(k, v) for k, v in data.items() if v.get("current") is not None and v.get("prior") is not None]
        if not relevant:
            continue
        lines += [f"### {cell(page['url'])}", ""]
        lines += table(["Mesure", "M", "M−1", "Évolution", "M/j", "M−1/j", "Jours communs"],
                       [(k, v.get("current"), v.get("prior"), v.get("delta"), v.get("daily_current"),
                         v.get("daily_prior"), v.get("equivalent")) for k, v in relevant])
    lines += ["## Historique par page", ""]
    for url, history in sorted(d["page_history"].items()):
        lines += [f"### {cell(url)}", ""] + table(["Mois", "Version", "Mesures", "Verdict", "Dossiers"], [
            (h["month"], h.get("version"), metrics_text(h.get("metrics") or {}), h.get("verdict"), h.get("tickets")) for h in history])
    write(out / "revue.md", lines)

    for t in tickets.values():
        lines = [f"# {t['id']} · {cell(t['title'])}", "", meta, "",
                 "[Revue mensuelle](../revue.md)", "",
                 field("État du constat", t["observation"]), field("Décision", t["state"]),
                 field("Responsable", t["owner"]), field("Périmètre", t["urls"]),
                 field("Empreinte du mandat", t["scope"]), field("Version attendue", t["expected_version"]),
                 "", "## Preuves et diagnostic", "", field("Fait observé", t["fact"]), field("Preuves", t["proof"]),
                 field("Objectif et référence avant intervention", goal_text(t["objective"])),
                 field("Hypothèse", t["hypothesis"]), field("Explications concurrentes", t["alternatives"]),
                 field("Confiance", t["confidence"]), field("Informations manquantes", t["missing"]),
                 field("Contrôle discriminant", t["discriminating_check"] or t["acceptance"]), "",
                 "## Intervention à soumettre", "", field("Action", t["action"]), field("À préserver", t["preserve"]),
                 field("Dépendances", t["dependencies"]), field("Effort estimé en heures", t["hours"]),
                 field("Réception", t["acceptance"]), field("Retour arrière", t["rollback"]), field("Date de bilan", t["next_check"])]
        if t["handoff"]:
            lines += ["", "### Transmission", ""] + [field(k, v) for k, v in t["handoff"].items()]
        else:
            lines += [field("À contrôler pour la transmission", HANDOFF.get(t["owner"], ["preuve", "périmètre", "réception"]))]
        if t.get("steps"):
            lines += ["", "### Étapes de l’intervention", ""] + [f"{i}. {cell(s)}" for i,s in enumerate(t["steps"],1)]
        if t.get("completed_checks") or t.get("decision_availability") == "conditionnelle":
            lines += ["", "## Contrôle du mois", "", field("Suite",t["decision_availability"])]
            if t.get("decision_availability") == "conditionnelle":
                lines.append(field("Condition de réouverture",t.get("decision_condition") or t["action"]))
            for c in t.get("completed_checks", []):
                lines += [field("Période",c["month"]),field("URL contrôlées",c["urls"]),field("Verdict",c["conclusion"]),field("Pièce",c["evidence"])]
            if t.get("remaining_check_urls"):
                lines.append(field("URL restant à vérifier",t["remaining_check_urls"]))
        lines += ["", "## Accord, déploiement et mesure", "", field("État", t["state"]), field("Suite", t["decision"]),
                  field("Accepté le", t["accepted_on"]), field("En ligne le", t["deployed_on"]), field("Version observée", t["observed_version"]),
                  field("Nature de la référence déployée", t.get("observed_version_kind")), field("Maintien actuel", t.get("current_version_status")),
                  field("Preuve de déploiement", t["deployment_proof"]), field("Résultat mesuré", t["observed_value"]),
                  field("Date du bilan", t["measured_on"]), field("Preuve de mesure", t["measurement_proof"]), ""]
        lines += table(["Mois", "Constat", "Suivi", "Version", "Résultat"], [(h["month"], h["observation"], h["state"], h["observed_version"], h["observed_value"]) for h in t["history"]])
        write(dossiers / (t["id"] + ".md"), lines)

    plan = d["plan"]
    result_text = (a.get("business_summary") or {}).get("conclusion") or data_line(a)[2]
    lines = [f"# Plan de travail de {plan['month']}", "", subtitle, "", "## Prochain mois", ""]
    for idx, row in enumerate(plan["rows"],1):
        lines += action_block(tickets[row["id"]],row,idx,results,tickets,plan["month"])
    if not plan["rows"]:
        lines += ["Aucun travail justifié ou planifiable à cette édition.", ""]
    lines += ["### Temps et capacité", "",
             field("Capacité annoncée (h)", plan["capacity_hours"]),
             field("Réservé hors dossiers listés (h)", plan["reserved_hours"]),
             field("Engagements chiffrés (h)", plan["committed_hours"]),
             field("Total chiffré, réservations incluses (h)", plan["booked_hours"]),
             field("Dépassement (h)", plan["overrun_hours"]), "",
             "Les engagements acceptés consomment leur capacité en premier. L’ordre des nouvelles interventions privilégie les incidents confirmés, puis les lacunes de mesure, puis l’enjeu métier, la confiance, l’effort et le risque.", ""]
    unpriced = [r for r in plan["rows"] if r["hours"] is None]
    if unpriced:
        lines += [f"{len(unpriced)} contrôle(s) restent à chiffrer en plus du total affecté.", ""]
    for scenario in plan["scenarios"]:
        lines += [f"- Scénario « {scenario['label']} » · {scenario['hours']} h."]
    if plan["scenarios"]:
        lines += ["", "La répartition par semaine attend la capacité effective.", ""]
    lines += ["### Travaux reportés", ""]
    lines += [f"- {consultant_link(tickets[r['id']],action_title(tickets[r['id']]))} · {cell(r['reason'])}" for r in plan["deferred"]] or ["Aucun dossier reporté."]
    lines += ["", "## Décisions à prendre", ""]
    lines += [f"{i}. {consultant_link(tickets[k],action_title(tickets[k]))}" for i,k in enumerate(d["arbitrages"],1)] or ["Aucun arbitrage à prendre sur les éléments disponibles."]
    lines += ["", "## Résultat business", "", cell(result_text), "", "## Ce qui explique le mois", "",
              *data_line(a)[:2], "", "## Revue par page et par groupe", "", "[Périmètres et observations par page](revue.md)", ""]
    lines += [f"- {cell(g['title'])} · {len(g['urls'])} URL · {cell(g['owner'])}" for g in d.get("transversal_groups",[])]
    lines += ["", "## Apprentissages", ""]
    if not a.get("patterns"):
        lines += ["Aucun pattern exploitable. Comparer des versions mesurées de même rôle, offre et audience, avec une cohorte témoin et les cas neutres ou en recul.", ""]
    for p in a.get("patterns", []):
        lines += [f"### {cell(p.get('trait'))} · {cell(p.get('status'))}", "", cell(p.get("conclusion")), ""]
        for k, label in (("context", "Contexte"), ("periode", "Fenêtre observée"), ("population","Population comparable"),
                         ("alternative","Autre explication"), ("next_test","Prochaine vérification"), ("groups", "Comparaison"), ("segments", "Segments"), ("exclusions", "Exclusions"),
                         ("without_dominant", "Sensibilité au retrait de la page dominante"), ("counterexamples", "Contre-exemples"), ("experiment", "Expérience"),
                         ("brief", "Modification de brief proposée")):
            if k in p:
                lines.append(field(label, p[k]))
        lines += [""]
    learning = [t for t in tickets.values() if t["kind"] in {"experience", "production", "acquisition"}]
    for t in learning:
        availability = t.get("decision_availability")
        text = t["action"] if availability in (None, "immédiate") else t["decision"]
        lines.append(f"- {filelink(t)} · {cell(text)} · {cell(availability or t['state'])}.")
    if not any(t["kind"] == "production" for t in learning):
        lines += ["Aucune nouvelle page retenue sur une preuve de demande dans cette édition."]
    write(out / "plan.md", [consultant_text(line) for line in lines])
