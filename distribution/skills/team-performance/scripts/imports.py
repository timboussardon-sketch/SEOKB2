"""Adaptateurs de fichiers en lecture seule. Une panne reste locale à la source."""
import csv
import json
from urllib.parse import urlsplit
from storage import month_start, load


def check_scope(config, row):
    allowed = {config["domain"], *config.get("domains", [])}
    for key in ("url", "entry_url", "page", "urls", "assists"):
        values = row.get(key) or []
        if not isinstance(values, list):
            values = [values]
        for value in values:
            if isinstance(value, dict):
                value = value.get("url")
            if isinstance(value, str) and (key != "page" or "://" in value):
                address = urlsplit(value)
                if address.scheme not in {"https", "http"} or address.hostname not in allowed:
                    raise ValueError(f"URL hors périmètre ({key})")


PERSONNEL = {"email", "e-mail", "mail", "telephone", "téléphone", "phone", "tel", "nom", "prenom", "prénom", "name", "first_name", "last_name",
             "message", "adresse", "address", "ip"}


def check_pseudonyms(rows):
    """Le croisement IA travaille sur des pseudonymes. Une donnée personnelle fait refuser l'export."""
    for row in rows:
        champs = sorted(PERSONNEL & {k.strip().lower() for k in row})
        if champs:
            raise ValueError("Donnée personnelle dans l'export : " + ", ".join(champs))
        for k in ("lead_id", "visitor_id", "session_id", "submission_id", "account_id", "deal_id", "declared_source"):
            if "@" in str(row.get(k) or ""):
                raise ValueError(f"Adresse email dans {k}, pseudonyme attendu")


def source_file(path, spec, month):
    if path.suffix == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        for row in rows:
            for key, kind in spec.get("columns", {}).items():
                raw = row.get(key)
                row[key] = {"int": int, "float": float, "json": json.loads, "str": str}[kind](raw) if raw else None
        metadata = load(path.with_suffix(".meta.json"))
        if not isinstance(metadata, dict):
            raise ValueError("Métadonnées .meta.json absentes")
        return dict(metadata, rows=rows)
    obj = load(path)
    if spec.get("format") == "technique":
        day = obj["date"][:10]
        if not day.startswith(month):
            raise ValueError("Passage Technique hors mois")
        return {"from": day, "through": day, "limits": "Instantané HTML de Team Technique",
                "rows": [{"url": url, "status": (301 if row.get("final") else row.get("statut")), "target_url": row.get("final"),
                          "title": row.get("title"), "lang": row.get("lang")} for url, row in obj["pages"].items()]}
    return obj


def read_inputs(project, config, month, at):
    month_start(month)
    inputs_dir = project / "inputs"
    bundle = inputs_dir / (month + ".json")
    if not bundle.resolve().is_relative_to(project.resolve()):
        raise ValueError("Import privé hors du projet")
    raw = load(bundle, {})
    if not isinstance(raw, dict):
        raise ValueError("Objet JSON mensuel attendu")
    roadmap = inputs_dir / "strategie-validee.json"
    if not roadmap.resolve().is_relative_to(inputs_dir.resolve()):
        raise ValueError("Roadmap hors du projet")
    raw["engagements_strategiques"] = load(roadmap, [])
    sources = raw.setdefault("sources", {})
    errors = {}
    for name, spec in config.get("imports", {}).items():
        try:
            path = inputs_dir / spec["path"].replace("{month}", month)
            if not path.resolve().is_relative_to(inputs_dir.resolve()):
                raise ValueError("Fichier hors du dossier privé inputs")
            sources[name] = source_file(path, spec, month)
        except (OSError, ValueError, TypeError, KeyError) as exc:
            errors[name] = str(exc)
            sources.pop(name, None)
    for name, source in list(sources.items()):
        try:
            if not isinstance(source, dict) or not isinstance(source.get("rows"), list):
                raise ValueError("Liste rows attendue")
            for row in source["rows"]:
                if not isinstance(row, dict):
                    raise ValueError("Ligne invalide")
                check_scope(config, row)
            if name in ("sessions", "formulaires") or name == "crm" and config.get("ia"):
                check_pseudonyms(source["rows"])
        except (ValueError, TypeError) as exc:
            errors[name] = str(exc)
            del sources[name]
    for item in raw.get("findings", []) + raw.get("events", []) + raw.get("completed_checks", []) + raw.get("page_role_results", []):
        check_scope(config, item)
    notes = load(inputs_dir / "relectures" / (month + ".json"), [])
    if notes:
        by_page = {(r["url"], r["version"]): r for r in notes}
        for name in ("versions", "cms"):
            for row in sources.get(name, {}).get("rows", []):
                note = by_page.get((row.get("url"), row.get("version")))
                if note:
                    row["editorial_review"] = note
    raw["import_errors"] = errors
    return raw
