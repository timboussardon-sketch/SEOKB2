"""Même transaction pour le passage manuel et la clôture de calendrier."""
import copy
from functools import lru_cache
import os
import runpy
import tempfile
from datetime import timedelta
from pathlib import Path
from analyse import analyse
import boucle
import croisement_ia
from decisions import decide, render, validate_decisions
from imports import read_inputs
from preuves import inspect
from chemins import runtime
from storage import digest, last_day, load, month_start, months, next_month, revisions, save

SKILL = Path(__file__).resolve().parents[1]


def prior(project, month):
    older = [m for m in months(project) if m < month]
    return load(revisions(project, older[-1])[-1]) if older else {}


def dated_controls(raw, previous, old, month):
    dates = {next_month(month) + "-01"}
    for source in raw["sources"].values():
        for item in [source, *source["rows"]]:
            for k in ("date", "entry_date", "qualified_at", "updated_at", "through"):
                if isinstance(item.get(k), str):
                    dates.add(item[k][:10])
    for event in raw.get("events", []):
        dates.add(event["date"][:10])
    tickets = [*previous.get("decisions", {}).get("tickets", []), *old.get("decisions", {}).get("tickets", [])]
    dates.update(t["next_check"] for t in tickets if t.get("next_check") and t.get("deployed_on") and not t.get("measured_on"))
    dates.update(f["next_check"] for f in raw.get("findings", []) if f.get("next_check") and raw.get("events"))
    return sorted(dates)


def review_status(cfg, analysis, month, now, certified, errors):
    sources = analysis["sources"]
    reasons = list(analysis.get("validation_blockers", []))
    if not analysis["pages"]:
        return "bloqué", ["Aucune page inventoriée. Vérifier CMS, sitemap et historique."]
    missing = [s for s in cfg["expected_sources"] if sources.get(s, {}).get("status") != "complet"]
    if missing:
        reasons.append("Sources à compléter : " + ", ".join(missing))
    if errors:
        reasons.extend(f"{s} : {msg}" for s, msg in errors.items())
    if analysis.get("review_queue"):
        reasons.append(f"{len(analysis['review_queue'])} relectures de page en attente.")
    outstanding = [p["url"] for p in analysis["pages"] if p["review"] == "inaccessible"
                   and not (p.get("redirect_check") or {}).get("verified")]
    if outstanding:
        reasons.append(f"{len(outstanding)} page(s) inaccessibles dont le devenir reste à vérifier.")
    if not certified:
        reasons.append("Avis du contradicteur en attente.")
    if now.date() <= last_day(month):
        return "provisoire", ["Mois civil en cours.", *reasons]
    if "crm" in cfg["expected_sources"] and analysis["commercial"]["status"] != "mature":
        reasons.append("Qualification commerciale en attente ou inconnue.")
    return ("partiel" if reasons else "finalisé"), reasons


def source_signature(project, cfg, month):
    paths = [project / "inputs/strategie-validee.json", project / "inputs" / (month + ".json"), project / "decisions" / (month + ".json"),
             project / "contradiction" / (month + ".json"), project / "enseignements/decisions.json", project / "inputs/relectures" / (month + ".json")]
    for spec in cfg.get("imports", {}).values():
        path = project / "inputs" / spec["path"].replace("{month}", month)
        if path.resolve().is_relative_to((project / "inputs").resolve()):
            paths.extend([path, path.with_suffix(".meta.json")])
    croisees = [croisement_ia.signature(project, cfg, month)] if cfg.get("ia") else []
    return croisees + [[str(p.relative_to(project)), p.stat().st_mtime_ns, p.stat().st_size] if p.is_file()
            else [str(p.relative_to(project)), None] for p in paths]


def milestone(cfg, month, now):
    end = last_day(month)
    return [now.date() > end, now.date() >= end + timedelta(days=cfg["qualification_days"])]


def state_file(out, registry):
    # État natif lisible via teams/etat.py status, pièces portables dans l'archive.
    common = Path(os.environ.get("SEOKB_TEAMS_ETAT", runtime() / "teams/etat.py"))
    phases = load(SKILL / "phases.json")["phases"]
    attachments = ["entrees.json", "registre.json", "plan.md", "controle.json", "decisions.md"]
    for phase, name in zip(phases, attachments):
        pending = phase["id"] == "contradiction" and not registry["certification"]
        phase.update(statut="attente" if pending else "livre", fichiers=[name],
                     empreinte=digest((out / name).read_text(encoding="utf-8")))
    state = dict(team="performance", nom=registry["project"], site=registry["domain"], phases=phases,
                 journal=[dict(date=registry["asof"], action="edition", phase="rapport", message=registry["status"])])
    if common.is_file():
        runpy.run_path(str(common))["ecrire"](out, state)
    else:
        save(out / ".team/etat.json", state)


def validate(registry):
    pages = registry["analysis"]["pages"]
    urls = [p["url"] for p in pages]
    if len(set(urls)) != len(urls) or registry["analysis"]["coverage"]["total"] != len(urls):
        raise ValueError("Couverture non réconciliée")
    if not all(isinstance(p.get("metrics"), dict) and p.get("next_check") for p in pages):
        raise ValueError("Page sans métriques ou sans prochain contrôle")
    if registry.get("status") == "finalisé":
        analysis = registry["analysis"]
        if analysis.get("validation_blockers") or any(p.get("priority_review_pending") for p in pages):
            raise ValueError("Clôture incohérente : contrôle métier bloquant ou lecture prioritaire manquante.")
        if any(p.get("priority_reasons") and p.get("review_level") != "lecture complète" and not p.get("reuse_valid") for p in pages):
            raise ValueError("Clôture incohérente : une relecture prioritaire est incomplète.")
    validate_decisions(registry["decisions"])
    if not isinstance(registry["decisions"], dict):
        raise ValueError("Plan invalide")


def run(project, cfg, month, now):
    month_start(month)
    if month > now.strftime("%Y-%m"):
        raise ValueError("Mois futur")
    files = revisions(project, month)
    old = load(files[-1], {}) if files else {}
    if old and now.isoformat()[:10] < old["asof"][:10]:
        raise ValueError("Horloge antérieure à la dernière édition")
    previous = prior(project, month)
    from connecteur import refresh
    refresh(project, cfg, month, now)
    raw = read_inputs(project, cfg, month, now)
    raw.setdefault("events", []).extend(load(project / "decisions" / (month + ".json"), []))
    journal = load(project / "enseignements/decisions.json", [])
    if journal:
        raw["enseignements_decisions"] = journal
    context = {k: v for k, v in cfg.items() if k not in ("active", "start_month", "close_time", "activation_history")}
    manifest, payloads, invalid = inspect(project, raw, previous, old)
    raw.update(proof_manifest=manifest, invalid_evidence=invalid, verified_evidence=[ref for ref in manifest if ref not in invalid])
    dates = dated_controls(raw, previous, old, month)
    today = now.date().isoformat()
    croisement = None
    if cfg.get("ia"):
        # Les actions livrées sont celles déjà connues : elles situent les dates et n'entrent dans aucun calcul.
        connus = {t["id"]: t for reg in (previous, old) for t in reg.get("decisions", {}).get("tickets", [])}
        croisement = croisement_ia.construire(project, cfg, month, now, connus.values())
        dates = sorted({*dates, *croisement["echeances"]})
        raw["croisement_ia"] = digest(croisement)
    # Éviter une analyse sans changement, y compris entre deux échéances CRM.
    clock_key = [milestone(cfg, month, now), [d for d in dates if d <= today],
                 min(today, last_day(month).isoformat())]
    key = digest([context, raw, previous.get("fingerprint"), clock_key, code_id()])
    proof = load(project / "contradiction" / (month + ".json"), {})
    certification = proof if proof.get("scope") == key and not invalid else {}
    fingerprint = digest([key, certification])
    if old.get("fingerprint") == fingerprint:
        return files[-1]
    # Une URL relevée lors d’une première édition appartient toujours au périmètre du mois.
    if old:
        observed = {r.get("url") or r.get("entry_url") for source in raw["sources"].values() for r in source["rows"]}
        known = {p["url"] for p in previous.get("analysis", {}).get("pages", [])}
        historical = [p["url"] for p in old["analysis"]["pages"] if p["url"] not in observed | known]
        if historical:
            raw["sources"]["cycle_inventory"] = {"from": month + "-01", "through": month + "-01",
                "limits": "Adresses déjà relevées pendant ce cycle. Accès courant à vérifier.",
                "rows":[{"date": month + "-01", "url": u} for u in historical]}
    result = analyse(cfg, copy.deepcopy(raw), previous.get("analysis", {}), month, now.date().isoformat())
    # Étapes 1 à 6 avant les décisions : un relevé GEO du mois ouvre ou rouvre un dossier dans cette même édition.
    connus = {t["id"]: t for reg in (previous, old) for t in reg.get("decisions", {}).get("tickets", [])}
    raw_avant = load(revisions(project, previous["month"])[-1].parent / "entrees.json", {}) if previous else {}
    observation = boucle.observer(project, cfg, month, raw, result, croisement, previous.get("boucle"), raw_avant, connus)
    decision_inputs = dict(raw, findings=[*observation["constats"], *raw.get("findings", [])],
                           _previous_tickets=old.get("decisions", {}).get("tickets", []))
    plan = decide(cfg, decision_inputs, result, previous, month, now.date().isoformat())
    result.setdefault("validation_blockers", []).extend(plan.get("validation_blockers", []))
    apprentissage = boucle.conclure(project.name, observation, result, croisement, plan, previous.get("boucle"), old.get("boucle"), journal, now.date().isoformat())
    status, reasons = review_status(cfg, result, month, now, certification, raw["import_errors"])
    if invalid:
        reasons.extend(f"{ref} : {manifest[ref]['error']}" for ref in invalid)
        if status == "finalisé":
            status = "partiel"
    document = dict(schema=1, preuve_refs=list(manifest), project=project.name, domain=cfg["domain"], month=month, asof=now.isoformat(),
                    period=[month + "-01", next_month(month) + "-01"], timezone=cfg["timezone"],
                    synthetic=bool(cfg.get("synthetic")) or project.name.endswith("-fictif"),
                    checkpoints=dates, status=status, reasons=reasons, scope=key, fingerprint=fingerprint, certification=certification,
                    analysis=result, decisions=plan, prior_month=previous.get("month"), input_hash=digest(raw))
    document["boucle"] = apprentissage
    if croisement:
        document["ia"] = croisement_ia.resume(croisement)
    validate(document)
    folder = project / "cycles" / month
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"r{len(files)+1:03}"
    with tempfile.TemporaryDirectory(dir=folder, prefix=".pending-") as staging:
        out = Path(staging) / "edition"
        out.mkdir()
        save(out / "registre.json", document)
        save(out / "entrees.json", raw)
        for ref, data in payloads.items():
            dest = out / ref
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(data)
        save(out / "controle.json", {"scope": key, "certification": certification, "pending": reasons,
                                      "review_queue": result.get("review_queue", [])})
        render(document, out)
        boucle.ecrire(apprentissage, cfg["domain"], out)
        if croisement:
            save(out / "ia/historique.json", croisement)
            croisement_ia.ecrire_csv(croisement, out / "ia/historique.csv")
        # Le paquet permet de reprendre les tâches de session à la version livrée.
        packet = ["# Contrôle de la revue", "", f"Portée {key}", "",
                  f"Projet {project.name}, période {month}, état {status}.", "", *["- " + x for x in reasons],
                  "", "## Relectures de page", ""]
        for task in result.get("review_queue", []):
            packet.append(f"- {task['url']} · version {task['version']} · {task['next_check']}")
        packet.extend(["", "### MISSION", f"Contrôler les décisions pour {project.name} / {month}.",
                       "### LIVRABLES À CONTESTER", "decisions.md, revue.md, plan.md et dossiers/ de cette édition.",
                       "### CONTEXTE CLIENT", "entrees.json et config.json du projet. Vérifier les pièces citées.",
                       "### ANALYSES CONNEXES", "registre.json, revue du mois précédent si disponible.",
                       "### DOSSIER DE CONTRADICTION", str(project / "contradiction" / month / key[:16]),
                       "### HISTORIQUE", str(files[-1]) if files else "Premier cycle."])
        (out / "mission.md").write_text("\n".join(packet) + "\n", encoding="utf-8")
        for name in ["decisions.md", "annexe-interne.md", "revue.md", "plan.md", "pages.csv", "boucle.md"]:
            if not (out / name).is_file():
                raise ValueError("Livrable manquant : " + name)
        state_file(out, document)
        out.rename(target)
    return target / "registre.json"


@lru_cache(maxsize=1)
def code_id():
    return digest([(f.name, f.read_text(encoding="utf-8")) for f in sorted(f for f in (SKILL / "scripts").iterdir() if f.suffix == ".py")
                   if f.name != "demo.py"])
