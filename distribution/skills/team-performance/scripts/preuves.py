"""Archive les pièces locales citées par le consultant et atteste leurs empreintes."""
import hashlib
import json


def is_local(ref):
    return isinstance(ref,str) and ref.startswith(("preuves/", "evidence/"))


def private_path(project, ref):
    p = project / ref
    base = project / ref.split("/",1)[0]
    if not base.resolve().is_relative_to(project.resolve()) or not p.resolve().is_relative_to(base.resolve()):
        raise ValueError("Pièce hors dossier de preuves")
    return p


def inspect(project, raw, previous, old):
    refs = {}
    for item in raw.get("page_role_results", []):
        if is_local(item.get("evidence")):
            refs.setdefault(item["evidence"],[])
    for check in raw.get("completed_checks", []):
        ref = check.get("evidence")
        if is_local(ref):
            refs.setdefault(ref, [])
    for f in raw.get("findings", []):
        values = f.get("proof", [])
        for ref in values if isinstance(values, list) else [values]:
            if is_local(ref):
                refs.setdefault(ref, [])
    inherited = [t for registry in (previous,old) for t in registry.get("decisions",{}).get("tickets",[])]
    events = raw.get("events", []) + [e for t in inherited for e in t.get("events",[])]
    for t in inherited:
        for ref in t["proof"]:
            if is_local(ref):
                refs.setdefault(ref, [])
    for e in events:
        ref = e.get("evidence")
        if is_local(ref):
            refs.setdefault(ref, []).append(e)
    manifest, payloads, invalid = {}, {}, []
    for ref, observations in sorted(refs.items()):
        try:
            path = private_path(project, ref)
            if path.stat().st_size > 24 * 1024 * 1024:
                raise ValueError("Pièce supérieure à 24 Mio, déposer un extrait vérifiable")
            data = path.read_bytes()
            manifest[ref] = {"sha256":hashlib.sha256(data).hexdigest(),"bytes":len(data)}
            payloads[ref] = data
            if path.suffix == ".json":
                obj = json.loads(data)
                if isinstance(obj,dict):
                    record = obj.get("journal_de_recette", obj.get("event", obj))
                    if isinstance(record,dict):
                        for e in observations:
                            for key in ("id","scope","type","version","date","metric","value","comparable","until"):
                                if key in record and key in e and record[key] != e[key]:
                                    raise ValueError(f"Pièce contradictoire sur {key}")
        except (OSError, ValueError, TypeError) as err:
            invalid.append(ref)
            manifest.setdefault(ref,{})["error"] = str(err)
    return manifest,payloads,invalid


def stamp(project, refs):
    result = []
    for ref in refs:
        try:
            path = private_path(project,ref)
            stat = path.stat()
            result.append([ref,stat.st_size,stat.st_mtime_ns,stat.st_ctime_ns])
        except (ValueError,OSError):
            result.append([ref,None])
    return result
