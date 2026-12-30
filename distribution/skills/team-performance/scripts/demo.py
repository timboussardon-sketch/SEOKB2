"""Deux fins de mois civiles avec imports fictifs, horloge injectée et preuves locales."""
import calendar
import json
from html import escape
from pathlib import Path
import subprocess
import sys
import tempfile

CLIENT = "atelier-balise-fictif"
DOMAIN = "atelier-balise.example.test"
BASE = f"https://{DOMAIN}"
CLI = Path(__file__).with_name("performance.py")
GUIDE = BASE + "/guide-lumiere"
STUDIO = BASE + "/location-studio"
SCENE = BASE + "/location-scene"
FORM = BASE + "/devis"
COMPARE = BASE + "/comparatif"
QUIET = BASE + "/reserve"
OLD = BASE + "/location-2023"
REDIRECT = BASE + "/ancienne-scene"
NEW = BASE + "/duree-location"


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def command(root, *args):
    result = subprocess.run([sys.executable, str(CLI), "--root", str(root), *args],
                            capture_output=True, text=True, timeout=60)
    if result.returncode:
        raise RuntimeError(f"{' '.join(args)}\n{result.stderr}\n{result.stdout}")
    return result.stdout


def page(url, role, version, title, body, next_action):
    target = FORM if role in {"commercial", "comparatif", "formulaire"} else SCENE
    price = "<p>Location studio, 48 € par jour, pied compris.</p>" if url == STUDIO else ""
    cta = (f"<form><label>Durée de location <input name='jours'></label><button>{escape(next_action)}</button></form>"
           if role == "formulaire" else f'<a href="{target}">{escape(next_action)}</a>')
    details = {
        GUIDE: "<table><tr><th>Hauteur</th><th>Montage</th></tr><tr><td>3 m</td><td>Accroche courte</td></tr></table>",
        SCENE: "<table><tr><th>Puissance</th><td>200 W</td></tr><tr><th>Délai de retrait</th><td>48 h</td></tr></table>",
        COMPARE: "<table><tr><th>Studio</th><td>120 W</td></tr><tr><th>Scène</th><td>200 W</td></tr></table>",
    }.get(url, "")
    if url == COMPARE and version.endswith("-bis"):
        details += '<span>Référence studio L120</span>'
    content = f"<h1>{escape(title)}</h1><p>{escape(body, quote=False)}</p>{details}{price}{cta}"
    return {
        "url": url, "role": role, "offer": "Location de projecteurs", "audience": "Régisseurs",
        "intent": title, "next_action": next_action, "version": version, "measured_version": version,
        "title": title, "content": content, "status": 200,
        "age_band": "plus de 6 mois", "context": "France, catalogue studio et scène",
        "goal": {"metric": "onward", "target": 5} if role == "guide" else {},
        "goal_origin": "Brief initial fictif du catalogue" if role == "guide" else "inconnu",
        "traits": {"prix_avant_cta": url == STUDIO},
        "editorial_review": {"version": version, "evidence": body, "preserve": body,
                             "assessment": f"Le passage cité précise l’usage. L’action « {next_action} » suit cette explication.",
                             "proof": body, "mobile": "Rendu mobile hors périmètre de cet export HTML.",
                             "cta": next_action, "objection": "Disponibilité du matériel après la réservation.",
                             "limit": "Les mesures du parcours déterminent si un test est justifié."},
    }


def inventory(march):
    pages = [
        page(GUIDE, "guide", "guide-v1", "Choisir la puissance selon la salle",
             "Une salle basse demande une accroche adaptée à la hauteur disponible.", "Voir les projecteurs de scène"),
        page(STUDIO, "commercial", "studio-v1", "Louer un projecteur de studio",
             "Le forfait comprend le pied et le contrôle au retrait.", "Demander un devis studio"),
        page(SCENE, "commercial", "scene-v2" if march else "scene-v1", "Louer un projecteur de scène",
             "Le dossier décrit la puissance, le poids et le délai de retrait.", "Vérifier la disponibilité" if march else "Demander un devis scène"),
        page(FORM, "formulaire", "devis-v2" if march else "devis-v1", "Obtenir un devis",
             "Le régisseur reçoit une confirmation après la demande.", "Valider la demande"),
        page(COMPARE, "comparatif", "comparatif-v2-bis" if march else "comparatif-v1", "Comparer studio et scène",
             "Le tableau compare les deux montages pour une même surface.", "Consulter les disponibilités"),
        page(QUIET, "commercial", "reserve-v1", "Réserver le stock de secours",
             "La réserve contient des projecteurs de remplacement.", "Demander la disponibilité"),
        {"url": REDIRECT, "status": 301, "target_url": SCENE, "version": "redirection-v1"},
    ]
    if march:
        pages.append(page(NEW, "guide", "duree-v1", "Calculer la durée de location",
                          "Le retrait et le retour sont comptés sur le calendrier de réservation.",
                          "Consulter les délais de retrait"))
        pages[-1]["age_band"] = "moins d'un mois"
    else:
        pages.append(page(OLD, "commercial", "archive-v1", "Ancien catalogue de location",
                          "Les modèles de 2023 sont disponibles jusqu'à épuisement.", "Consulter le catalogue"))
    return pages


def finding(key, url, title, fact, action, acceptance, effort, owner, kind, expected, metric, baseline, target, direction, preserve):
    return {
        "key": key, "urls": [url], "title": title, "fact": fact,
        "proof": f"preuves/2024-02/{key}.json", "action": action, "preserve": preserve,
        "owner": owner, "hours": effort, "kind": kind, "component": key, "acceptance": acceptance,
        "rollback": "Restaurer la version de février si la réception ou le garde-fou échoue.",
        "objective": {"metric": metric, "baseline": baseline, "target": target, "direction": direction},
        "next_check": "2024-03-28", "expected_version": expected, "confirmed": True,
    }


def findings():
    items = [
        finding("devis-retour", FORM, "Rétablir la confirmation du devis sur mobile",
                "Le parcours de recette fictif reproduit l'écran vide dans 5 essais sur 5.",
                "Afficher la confirmation après réception du devis dans le banc de recette mobile.",
                "Les cinq parcours de recette se terminent sur la confirmation.", 2, "Technique", "incident",
                "devis-v2", "confirmations_sur_5_essais", 0, 5, "min", "Le formulaire et ses champs de qualification."),
        finding("scene-action", SCENE, "Tester le bouton de disponibilité sur l’offre scène",
                "Sur les 40 entrées éligibles de février, 4 atteignent l’étape devis.",
                "Tester le libellé « Vérifier la disponibilité » sur le seul bouton de la page.",
                "Le nouveau libellé est visible, le lien conserve sa destination, suivre 40 entrées.", 1, "Conversion",
                "experience", "scene-v2", "passages_devis_sur_40", 4, 8, "min", "Le tableau de puissance et les délais."),
        finding("comparatif-preuve", COMPARE, "Relier les chiffres du comparatif à la fiche matériel",
                "Deux caractéristiques du tableau sont dépourvues de renvoi à la fiche du projecteur.",
                "Ajouter les deux références des fiches matériel au tableau comparatif.",
                "Chaque caractéristique renvoie à la fiche de la bonne version.", 1, "Rédaction", "optimisation",
                "comparatif-v2", "references_verifiees_sur_2", 0, 2, "min", "Le tableau par surface."),
        finding("studio-diffusion", STUDIO, "Préparer la diffusion de la page studio aux régisseurs",
                "Six prospects qualifiés distincts pour 18 entrées studio dans l’export CRM final de février.",
                "Préparer un test de diffusion auprès des régisseurs habitués au studio.",
                "Contrôler la provenance de la campagne et renseigner les demandes qualifiées.", 2, "Distribution",
                "distribution", "studio-campagne-v2", "demandes_qualifiees_campagne", 0, 2, "min", "La page studio dans sa version actuelle."),
        finding("guide-maillage", GUIDE, "Rendre le lien scène visible après le tableau des hauteurs",
                "Six lecteurs sur 50 poursuivent vers l’offre. Deux prospects du studio ont aussi consulté le guide.",
                "Tester un seul lien vers l’offre scène après le tableau des hauteurs.",
                "Le lien pointe vers /location-scene et les clics ont un identifiant propre.", 1, "Maillage",
                "optimisation", "guide-v2", "passages_offre_sur_50", 6, 9, "min", "Le tableau des hauteurs et ses exemples."),
    ]
    handoffs = {
        "devis-retour": {"composant": "Confirmation du formulaire devis", "reproduction": "Sur le banc de recette mobile, terminer le devis avec un identifiant de test. Le CRM de recette accuse réception et l’écran reste vide.",
                          "comportement attendu": "Afficher le message de confirmation une seule fois.", "test de réception": "Rejouer les cinq scénarios mobiles sans envoyer de demande au CRM client."},
        "scene-action": {"référence": "4 passages sur 40 entrées", "variable isolée": "Libellé du premier bouton devis",
                          "version de référence": "scene-v1", "garde-fou": "Le lien et les conditions de location restent identiques.",
                          "condition de réussite": "Au moins 8 passages vers le devis sur 40 entrées éligibles après publication.",
                          "limite": "Mesure avant / après ; aucune attribution causale sans témoin."},
        "comparatif-preuve": {"extrait": "Le tableau compare les deux montages pour une même surface.",
                              "objection": "Comment vérifier les puissances de 120 W et 200 W ?",
                              "preuve attendue": "Relier chaque puissance à la fiche constructeur du modèle réellement proposé.",
                              "passages à préserver": "Les deux lignes du tableau par usage.", "profil éditorial": "Suivre le workflow du coffre avant réécriture."},
        "studio-diffusion": {"public": "Régisseurs de studio déjà intéressés par une location de courte durée.",
                              "canal": "Proposition de campagne partenaire soumise à accord, sans envoi.",
                              "résultat attendu": "Rapprocher deux demandes qualifiées distinctes de la campagne avant reconduction."},
        "guide-maillage": {"source": GUIDE, "emplacement": "Sous le tableau Hauteur / Montage.", "ancre": "Voir les projecteurs de scène",
                            "destination": SCENE, "contrôle": "Vérifier la destination et l’événement dédié avant de suivre le passage à l’offre."},
    }
    hypotheses = {
        "devis-retour": ("Le rafraîchissement du composant de confirmation échoue sur le banc mobile.", "Différence de configuration du banc et du site."),
        "scene-action": ("Le terme de disponibilité pourrait rendre le bouton plus explicite.", "La composition de la cohorte peut différer entre février et mars."),
        "comparatif-preuve": ("L’absence de sources empêche de vérifier deux caractéristiques.", "Une fiche peut exister en dehors du parcours observé."),
        "studio-diffusion": ("Une audience proche de la cohorte studio pourrait produire des demandes qualifiées.", "Les premiers régisseurs peuvent avoir bénéficié de recommandations préalables."),
        "guide-maillage": ("Déplacer le point de passage vers l’offre peut aider après la lecture du tableau.", "Les lecteurs peuvent encore être en repérage ou utiliser la navigation générale."),
    }
    for item in items:
        key = item["key"]
        item["handoff"] = handoffs[key]
        item["hypothesis"], rival = hypotheses[key]
        item["alternatives"] = [rival]
        item["confidence"] = "élevée" if key == "devis-retour" else "moyenne"
        item["discriminating_check"] = item["acceptance"]
    return items


def make_inputs(month, through, updated, events=()):
    march = month == "2024-03"
    catalog = inventory(march)
    for p in catalog:
        if p.get("editorial_review"):
            p["editorial_review"]["reviewed_month"] = month
    last = calendar.monthrange(2024, 3 if march else 2)[1]
    end = f"{month}-{last}"
    start = month + "-01"
    day = month + ("-20" if march else "-10")
    def source(rows, coverage=None, **meta):
        return {"from": start, "through": coverage or through, "updated_at": updated,
                "freshness": updated, "access": "export fictif local", "scope": DOMAIN,
                "timezone": "Europe/Paris", "filters": "France, hors trafic interne",
                "limits": "Jeu de recette synthétique, volumes limités à la cohorte décrite.",
                "rows": rows, **meta}
    pages = [p for p in catalog if p.get("status") == 200]
    volume = {GUIDE:50, STUDIO:18, SCENE:40, FORM:20, COMPARE:15, QUIET:0, OLD:12, NEW:10}
    def onward(url):
        if url == SCENE:
            return 3 if march else 4
        return 6 if url == GUIDE else 0
    analytics = [{"url": p["url"], "date": day, "eligible": volume[p["url"]], "visits": volume[p["url"]],
                  "onward": onward(p["url"]), "segment": "organique FR", "events": 0} for p in pages]
    gsc = [{"url": p["url"], "date": day, "clicks": volume[p["url"]] // 2,
            "impressions": volume[p["url"]] * 7, "query": "location de projecteur", "device": "mobile",
            "country": "FRA", "brand": "hors marque", "position": 8.2} for p in pages if p["url"] != QUIET]
    if through == end:
        gsc.append({"url": GUIDE, "date": end, "clicks": 3, "impressions": 27, "position": 8,
                    "query": "hauteur projecteur", "country":"FRA","device":"mobile","brand":"hors marque"})
    leads = []
    for i in range(10):
        known = i < 2 or updated >= ("2024-04-08" if march else "2024-03-08")
        status = ("qualified" if i < 6 else "rejected") if known else "pending"
        row = {"lead_id": f"{month}-studio-{i}", "entry_url": STUDIO, "entry_date": day,
               "form_id": "devis-studio", "status": status, "segment": "organique FR",
               "assists": [GUIDE] if i < 2 else []}
        if known:
            row["qualified_at"] = day if i < 2 else ("2024-04-08" if march else "2024-03-08")
        leads.append(row)
    leads.append(dict(leads[0], form_id="rappel-studio", assists=[GUIDE, COMPARE]))
    for row in analytics:
        if row["url"] == STUDIO:
            row["events"] = 11
    data = {
        "cms": source(catalog), "sitemap": source([{"url": p["url"]} for p in pages]),
        "gsc": source(gsc), "analytics": source(analytics),
        "crm": source(leads, exhaustive=True), "behavior": source([
            {"url": FORM, "date": day, "cta_views": 20, "cta_clicks": 10, "errors": 0 if march else 5},
            {"url": SCENE, "date": day, "cta_views": 40, "cta_clicks": onward(SCENE), "errors": 0},
        ]),
    }
    for name in ("analytics", "crm"):
        data[name]["cohort"] = "France, visiteurs éligibles dédupliqués par page d’entrée"
    units = {"cms": "versions de page", "sitemap": "URL déclarées", "gsc": "clics, impressions et position",
             "analytics": "entrées éligibles, visites et événements", "crm": "prospects distincts et qualifications",
             "behavior": "expositions, clics et erreurs"}
    for name, item in data.items():
        item["units"] = units[name]
    # Les diagnostics ne sont importés qu'après la disponibilité de leurs preuves.
    available = []
    if not march:
        available = [f for f in findings() if f["key"] != "studio-diffusion" or updated >= "2024-03-08"]
    return {"fictional": True, "sources": data, "findings": available, "events": list(events)}


def latest(project, month):
    path = sorted((project / "cycles" / month).glob("r*/registre.json"))[-1]
    return json.loads(path.read_text(encoding="utf-8"))


def make_events(previous):
    tickets = {t["key"]: t for t in previous["decisions"]["tickets"]}
    events = []
    def event(key, kind, day, **fields):
        ticket = tickets[key]
        events.append({"id": ticket["id"], "scope": ticket["scope"], "type": kind, "date": day,
                       "evidence": f"preuves/2024-03/{key}-{kind}.json", **fields})
    for key, version, value in [("devis-retour","devis-v2",5), ("scene-action","scene-v2",3)]:
        event(key, "accepted", "2024-03-09")
        event(key, "deployed", "2024-03-12", version=version)
        event(key, "measured", "2024-03-29", version=version, comparable=True,
              metric=tickets[key]["objective"]["metric"], value=value)
    event("comparatif-preuve", "accepted", "2024-03-09")
    event("comparatif-preuve", "deployed", "2024-03-15", version="comparatif-v2-bis")
    event("guide-maillage", "accepted", "2024-03-09")
    event("studio-diffusion", "deferred", "2024-03-09", until="2024-05")
    return events


def event_piece(event):
    piece = {"fictif": True, "journal_de_recette": event}
    kind = event["type"]
    if kind == "deployed":
        piece["capture"] = {"code_http": 200, "version_observee": event["version"], "date": event["date"],
                            "extrait": {"devis-v2": "confirmation affichée", "scene-v2": "Vérifier la disponibilité",
                                        "comparatif-v2-bis": "Référence studio L120"}[event["version"]]}
    elif kind == "measured" and event["version"] == "devis-v2":
        piece["recette"] = [{"scenario": i, "confirmation_affichee": True, "envoi_externe": False} for i in range(1, 6)]
    elif kind == "measured" and event["version"] == "scene-v2":
        piece["observations"] = [{"cohorte_entree": "mars, après déploiement", "entrees_eligibles": 40,
                                  "passages_etape_devis": 3, "version_du_bouton": "scene-v2"}]
    elif kind in ("accepted", "deferred"):
        piece["decision_consultant"] = ("J'accepte l'intervention correspondant à cette empreinte." if kind == "accepted"
                                         else f"Je reporte la décision à {event['until']}.")
    return piece


def challenge(reg, project):
    """Les observations certifiées sont vérifiées sur le registre et les pièces fictives."""
    month = reg["month"]
    pages = reg["analysis"]["pages"]
    expected = {p["url"] for p in inventory(month == "2024-03")} | {OLD}
    if {p["url"] for p in pages} != expected or len(pages) != len(expected):
        raise ValueError("Le catalogue de démonstration ne se réconcilie pas avec la revue.")
    decisions = reg["decisions"]
    tickets = {t["key"]: t for t in decisions["tickets"]}
    if not all(f["key"] in tickets for f in findings()) or len(decisions["arbitrages"]) > 3:
        raise ValueError("Les dossiers attendus ou la limite des arbitrages ne sont pas respectés.")
    metrics = {p["url"]: p["metrics"] for p in pages}
    studio = metrics[STUDIO]
    if (studio["qualified"], studio["leads"], studio["eligible"]) != (6, 10, 18) or metrics[GUIDE]["assists"] != 2:
        raise ValueError("Dédoublonnage, population éligible ou assistances commerciales incohérents.")
    if metrics[SCENE]["leads"] != 0 or metrics[SCENE]["eligible"] != 40:
        raise ValueError("Cohorte témoin de l’offre scène incohérente.")
    observations = [
        "Dix prospects studio distincts après rapprochement de deux formulaires pour un même prospect. Six qualifiés. Deux ont lu le guide.",
        f"{len(expected)} URL uniques réconciliées avec le catalogue de recette et l'historique.",
        f"{len(decisions['arbitrages'])} arbitrages proposés au consultant.",
    ]
    if month == "2024-03":
        for key, state in {"devis-retour": "objectif atteint", "scene-action": "objectif manqué",
                           "guide-maillage": "accepté, publication à vérifier", "studio-diffusion": "reporté",
                           "comparatif-preuve": "version à réconcilier"}.items():
            ticket = tickets[key]
            if ticket["state"] != state:
                raise ValueError(f"{key} : bilan obtenu {ticket['state']}, attendu {state}.")
            if not all((project / e["evidence"]).is_file() for e in ticket["events"]):
                raise ValueError(f"Pièce fictive manquante pour {key}")
        form_tests = json.loads((project / tickets["devis-retour"]["measurement_proof"]).read_text(encoding="utf-8"))["recette"]
        confirmation = sum(test["confirmation_affichee"] for test in form_tests)
        scene = json.loads((project / tickets["scene-action"]["measurement_proof"]).read_text(encoding="utf-8"))["observations"][0]
        if len(form_tests) != 5 or confirmation != tickets["devis-retour"]["observed_value"]:
            raise ValueError("Le résultat annoncé ne correspond pas aux cinq essais du formulaire.")
        if scene["passages_etape_devis"] != tickets["scene-action"]["observed_value"] or scene["entrees_eligibles"] != 40:
            raise ValueError("Les volumes du bilan ne correspondent pas à la cohorte du bouton scène.")
        observations.extend([
            "Le formulaire atteint 5 confirmations sur 5 essais ; le bouton scène obtient 3 passages sur 40 pour une cible de 8.",
            "Le comparatif observé est en version v2-bis. Les pièces confirment le report de la diffusion et l’accord encore sans déploiement sur le guide.",
        ])
    return {"scope": reg["scope"], "reviewer": "Contradicteur de recette (données fictives)",
            "verdict": "validé", "observations": observations}


def run(root):
    """Exécute uniquement le moteur public sur un registre temporaire neuf sous root."""
    root = Path(root).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    sandbox = Path(tempfile.mkdtemp(prefix="demonstration-fictive-", dir=root))
    project = sandbox / CLIENT
    command(sandbox, "init", CLIENT, "--domain", DOMAIN)
    config_path = project / "config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config.update(timezone="Europe/Paris", close_time="18:00", qualification_days=8, capacity_hours=6,
                  offer="Location de projecteurs", country="FR", language="fr",
                  expected_sources=["cms", "sitemap", "gsc", "analytics", "behavior", "crm"])
    write(config_path, config)
    command(sandbox, CLIENT, "auto", "activer", "--at", "2024-02-01T09:00:00+01:00")
    stages = []
    for f in findings():
        write(project / f["proof"], {"fictif": True, "fait": f["fact"], "url": f["urls"],
                                     "extrait_recette": f["acceptance"], "objectif": f["objective"]})
    for month, dates in [
        ("2024-02", [("2024-02-27", "2024-02-29T18:00:00+01:00"),
                     ("2024-02-29", "2024-03-02T10:00:00+01:00"),
                     ("2024-02-29", "2024-03-09T10:00:00+01:00")]),
        ("2024-03", [("2024-03-29", "2024-03-31T18:00:00+02:00"),
                     ("2024-03-31", "2024-04-02T10:00:00+02:00"),
                     ("2024-03-31", "2024-04-09T10:00:00+02:00")]),
    ]:
        events = make_events(latest(project, "2024-02")) if month == "2024-03" else []
        for e in events:
            write(project / e["evidence"], event_piece(e))
        for through, at in dates:
            inputs = make_inputs(month, through, at[:10], events)
            write(project / "inputs" / f"{month}.json", inputs)
            # Préserver chaque import livré, y compris les premières éditions provisoires.
            write(project / "preuves" / month / f"import-{at[:10]}.json", inputs)
            command(sandbox, "tick", "--at", at)
            reg = latest(project, month)
            stages.append({"simulation": at, "cycle": month, "sources_jusque": through, "status": reg["status"]})
        proof_file = project / "preuves" / month / "contradiction.json"
        write(proof_file, challenge(reg, project))
        command(sandbox, CLIENT, "certifier", month, "--file", str(proof_file), "--at", dates[-1][1])
        cert = latest(project, month)
        stages.append({"simulation": dates[-1][1], "cycle": month, "certification": cert["certification"],
                       "status": cert["status"], "reserves": cert["reasons"]})
    command(sandbox, CLIENT, "auto", "desactiver", "--at", "2024-04-09T11:00:00+02:00")
    write(project / "demonstration.json", {"donnees": "Entièrement fictives", "fuseau": "Europe/Paris", "etapes": stages})
    return project
