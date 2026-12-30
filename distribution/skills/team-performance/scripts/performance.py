#!/usr/bin/env python3
"""Pilote de session et tâches civiles de la Team Performance."""
import argparse
import json
import os
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit
from chemins import coffre
from storage import current, deadline, digest, load, locked, month_start, months, next_month, now_in, project_dir, revisions, save

ROOT = coffre() / ".seokb/performance"
SUIVI = coffre() / ".seokb/suivi/commerce-ia"
EXAMPLE = Path(__file__).resolve().parents[1] / "references/config.json"


def show(obj):
    print(json.dumps(obj, ensure_ascii=False, indent=2) if isinstance(obj, (dict, list)) else obj)


def initialize(root, client, domain):
    p = project_dir(root, client)
    if not domain or urlsplit("https://" + domain).hostname != domain:
        raise ValueError("Indiquer le domaine seul, en minuscules")
    p.mkdir(parents=True, exist_ok=True)
    if not (root / ".gitignore").exists():
        (root / ".gitignore").write_text("*\n", encoding="utf-8")  # Données privées du client, hors du dépôt.
    with locked(p):
        if (p / "config.json").exists():
            raise ValueError("Projet déjà initialisé")
        (p / "inputs").mkdir(exist_ok=True)
        cfg = load(EXAMPLE)
        cfg["domain"] = domain
        save(p / "config.json", cfg)
    return p


def config(p):
    cfg = load(p / "config.json")
    if not cfg or not cfg.get("domain"):
        raise ValueError("Projet inconnu ou domaine manquant")
    if not isinstance(cfg["qualification_days"], int) or cfg["qualification_days"] < 0:
        raise ValueError("Délai CRM invalide")
    deadline(cfg, "2024-02")
    return cfg


def due(cfg, month):
    return any(i["start"] <= month and (not i.get("end") or month <= i["end"])
               for i in cfg.get("activation_history", []))


def scheduler(root, at):
    from engine import run, code_id, milestone, source_signature
    from preuves import stamp
    errors, deliveries = {}, []
    for path in sorted(root.glob("*/config.json")):
        p = path.parent
        try:
            project_dir(root, p.name)
            with locked(p):
                cfg = config(p)
                if not cfg.get("active"):
                    continue
                now = now_in(cfg, at)
                m = cfg["activation_history"][0]["start"]
                previous = None
                cache = load(p / ".scheduler.json", {})
                while m <= now.strftime("%Y-%m"):
                    files = revisions(p, m)
                    if due(cfg, m) and deadline(cfg, m).timestamp() <= now.timestamp():
                        entry = cache.get(m, {})
                        checkpoints = entry.get("checkpoints", [])
                        def signature_for(dates, refs):
                            crossed = [day for day in dates if day <= now.date().isoformat()]
                            return digest([source_signature(p, cfg, m), cfg, code_id(), milestone(cfg, m, now), previous, crossed, stamp(p, refs)])
                        # Le connecteur distant retente une fois par jour jusqu’au dernier jour vérifié.
                        if cfg.get("gsc_api", {}).get("enabled"):
                            from connecteur import refresh
                            refresh(p, cfg, m, now)
                        signature = signature_for(checkpoints, entry.get("preuves", []))
                        if not files or entry.get("edition") != [signature, files[-1].parent.name]:
                            try:
                                published = run(p, cfg, m, now)
                                doc = load(published)
                                checkpoints, refs = doc["checkpoints"], doc["preuve_refs"]
                                cache[m] = {"edition": [signature_for(checkpoints, refs), published.parent.name], "checkpoints": checkpoints, "preuves":refs}
                                save(p / ".scheduler.json", cache)
                                if not files or published != files[-1]:
                                    deliveries.append(str(published))
                                files = [published]
                            except (ValueError, TypeError, KeyError, OSError) as exc:
                                errors[f"{p.name}/{m}"] = str(exc)
                    if files:
                        previous = [m, files[-1].parent.name]
                    m = next_month(m)
        except (OSError, ValueError, TypeError, KeyError) as exc:
            errors[p.name] = str(exc)
    if root.is_dir() and (errors or (root / ".incidents.json").exists()):
        save(root / ".incidents.json", errors)
    if errors:
        print(json.dumps(errors, ensure_ascii=False), file=sys.stderr)
    show(dict(editions=deliveries, erreurs=errors))
    return 1 if errors else 0


def next_due(cfg, now):
    if not cfg.get("active"):
        return None
    m = now.strftime("%Y-%m")
    if deadline(cfg, m).timestamp() <= now.timestamp():
        m = next_month(m)
    return deadline(cfg, m).isoformat()


def activation(p, cfg, command, now):
    on = command == "activer"
    if cfg.get("active") != on:
        history = cfg.setdefault("activation_history", [])
        if on:
            history.append({"start": now.strftime("%Y-%m")})
        elif history:
            m = now.strftime("%Y-%m")
            if now < deadline(cfg, m):
                from datetime import timedelta
                m = (month_start(m) - timedelta(days=1)).strftime("%Y-%m")
            history[-1]["end"] = m
        cfg["active"] = on
        save(p / "config.json", cfg)
    return {"active": on, "timezone": cfg["timezone"], "prochaine_cloture": next_due(cfg, now)}


def single_page(p, cfg, month, now, url):
    from engine import prior
    from analyse import analyse
    from imports import check_scope, read_inputs
    check_scope(cfg, {"url": url})
    raw = read_inputs(p, cfg, month, now)
    before = prior(p, month).get("analysis", {})
    result = analyse(cfg, raw, before, month, now.date().isoformat(), only_url=url)
    pages = [r for r in result["pages"] if r["url"] == url]
    if not pages:
        raise ValueError("URL absente de l’inventaire et des sources de ce mois")
    history = []
    for m in months(p):
        if m <= month:
            for r in current(p, m)["analysis"]["pages"]:
                if r["url"] == url:
                    history.append({"month": m, "version": r.get("version"), "verdict": r.get("verdict")})
    payload = {"month": month, "asof": now.isoformat(), "page": pages[0], "history": history}
    out = p / "pages" / digest(url)[:20] / (digest(payload) + ".json")
    save(out, payload)
    return out


def consult(p, cfg, month, now, mode):
    """Actualiser le bilan ou le plan sur la dernière mesure sans republier le portefeuille."""
    from decisions import decide, render
    from engine import prior
    from imports import read_inputs
    snapshot = current(p, month)
    if not snapshot:
        raise ValueError(f"Aucune mesure pour {month}. Lancer {p.name} mois {month}.")
    if mode == "patterns":
        return snapshot["analysis"]["patterns"]
    raw = read_inputs(p, cfg, month, now)
    raw.setdefault("events", []).extend(load(p / "decisions" / (month + ".json"), []))
    from preuves import inspect
    manifest, _, invalid = inspect(p, raw, prior(p, month), snapshot)
    raw.update(verified_evidence=[ref for ref in manifest if ref not in invalid], invalid_evidence=invalid)
    raw["_previous_tickets"] = snapshot["decisions"]["tickets"]
    raw["findings"] = [*snapshot.get("boucle", {}).get("constats", []), *raw.get("findings", [])]
    snapshot["decisions"] = decide(cfg, raw, snapshot["analysis"], prior(p, month), month, now.date().isoformat())
    snapshot["status"] = "consultation ciblée sur les mesures du " + snapshot["asof"][:10]
    snapshot["asof"] = now.isoformat()
    out = p / "consultations" / month / digest(snapshot)[:20]
    out.mkdir(exist_ok=True, parents=True)
    render(snapshot, out)
    return out / ("plan.md" if mode == "plan" else "decisions.md")


def record(p, cfg, cli, month, now):
    from engine import run
    files = revisions(p, month)
    if not files:
        raise ValueError("Ouvrir le cycle avant de statuer")
    reg = load(run(p, cfg, month, now))
    if cli.action == "certifier":
        if load(revisions(p, month)[-1].parent / "entrees.json").get("invalid_evidence"):
            raise ValueError("Pièce manquante ou contradictoire à réconcilier")
        proof = load(Path(cli.file))
        if not isinstance(proof, dict) or proof.get("scope") != reg["scope"] or proof.get("verdict") != "validé" or not proof.get("reviewer") or not proof.get("observations"):
            raise ValueError("La pièce indépendante doit viser la portée exacte, identifier son auteur, son verdict et ses observations")
        save(p / "contradiction" / (month + ".json"), proof)
    else:
        ticket = next((t for t in reg["decisions"]["tickets"] if t["id"] == cli.items[0]), None)
        if not ticket or ticket["scope"] != cli.version:
            raise ValueError("Dossier ou empreinte de l’intervention périmé")
        kind = {"accepter":"accepted", "reporter":"deferred"}[cli.items[1]]
        event = dict(id=ticket["id"], scope=cli.version, type=kind, date=now.date().isoformat(), at=now.isoformat(), evidence=cli.message)
        if not cli.message:
            raise ValueError("Consigner les mots du décideur avec --message")
        if kind == "deferred":
            month_start(cli.until or "")
            if cli.until <= month:
                raise ValueError("Échéance de report ultérieure requise")
            event["until"] = cli.until
        ledger = p / "decisions" / (month + ".json")
        rows = load(ledger, [])
        if event not in rows:
            save(ledger, rows + [event])
    return run(p, cfg, month, now)


def main(argv=None):
    os.umask(0o077)
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=Path(os.environ.get("SEOKB_PERFORMANCE_ROOT", ROOT)))
    ap.add_argument("client")
    ap.add_argument("action", nargs="?")
    ap.add_argument("items", nargs="*")
    for name in ["at", "domain", "month", "version", "message", "until", "file", "portee", "hypothese", "enonce"]:
        ap.add_argument("--" + name)
    cli = ap.parse_args(argv)
    root = cli.root.expanduser().resolve()
    if cli.client == "init":
        if not cli.action:
            ap.error("init CLIENT --domain DOMAINE")
        show(initialize(root, cli.action, cli.domain))
        return 0
    if cli.client == "tick":
        return scheduler(root, cli.at)
    if cli.client == "demo":
        from demo import run
        show(run(root / "demonstrations"))
        return 0
    p = project_dir(root, cli.client)
    if not p.is_dir():
        raise ValueError("Initialiser le projet via init CLIENT --domain DOMAINE")
    with locked(p):
        cfg = config(p)
        now = now_in(cfg, cli.at)
        history = months(p)
        m = cli.month or (history[-1] if history else now.strftime("%Y-%m"))
        action = cli.action
        if action == "statut":
            latest = current(p, m)
            show({"projet": p.name, "mois": m, "auto": cfg["active"], "fuseau": cfg["timezone"],
                  "prochaine_cloture": next_due(cfg, now), "statut": latest.get("status", "à ouvrir"),
                  "causes": latest.get("reasons"), "résultats": latest.get("analysis", {}).get("business"),
                  "couverture": latest.get("analysis", {}).get("coverage"), "éditions": [str(f.parent) for f in revisions(p, m)]})
        elif action == "ia" and cli.items in ([], ["dashboard"]):
            files = revisions(p, m)
            if not files or not (files[-1].parent / "ia.md").is_file():
                raise ValueError(f"Aucun croisement IA pour {m}. Renseigner le bloc ia de config.json, puis lancer {p.name} mois {m}.")
            if cli.items:
                from croisement_ia import transmettre
                show(str(transmettre(files[-1], os.environ.get("SEOKB_SUIVI_COMMERCE", SUIVI))))
            else:
                show(str(files[-1].parent / "ia.md"))
        elif action == "boucle" and not cli.items:
            files = revisions(p, m)
            if not files or not (files[-1].parent / "boucle.md").is_file():
                raise ValueError(f"Aucune boucle pour {m}. Lancer {p.name} mois {m}.")
            show(str(files[-1].parent / "boucle.md"))
        elif action == "enseignement" and len(cli.items) == 2 and cli.items[1] in ("retenir", "rejeter"):
            from engine import run
            from enseignements import decider
            fiche = decider(p, cfg, current(p, m), *cli.items, cli.portee, cli.message, cli.hypothese, cli.enonce, now.date().isoformat())
            show({"fiche": str(fiche) if fiche else None, "edition": str(run(p, cfg, m, now))})
        elif action == "auto" and cli.items in (["activer"], ["desactiver"]):
            show(activation(p, cfg, cli.items[0], now))
        elif action == "page" and len(cli.items) == 1:
            show(single_page(p, cfg, m, now, cli.items[0]))
        elif action in {"decision", "certifier"}:
            if action == "certifier":
                m = cli.items[0]
            show(record(p, cfg, cli, m, now))
        elif action == "competence" and 1 <= len(cli.items) <= 2:
            from competences import evaluate
            reg = current(p, m)
            if not reg:
                raise ValueError("Une édition du cycle est requise")
            show(evaluate(cli.items[0], reg, cli.items[1] if len(cli.items) == 2 else None))
        elif action in {"bilan", "patterns", "plan"}:
            show(consult(p, cfg, m, now, action))
        elif action is None or (action == "mois" and len(cli.items) == 1):
            from engine import run
            if action:
                m = cli.items[0]
            elif not cli.month and (not history or current(p, m).get("status") == "finalisé"):
                m = now.strftime("%Y-%m")
            show(run(p, cfg, m, now))
        else:
            ap.error("Sous-commande ou arguments inconnus")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, KeyError, OSError, TypeError, IndexError) as exc:
        sys.exit(f"Team Performance : {exc}")
