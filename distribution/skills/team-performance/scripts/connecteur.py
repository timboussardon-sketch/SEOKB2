"""Rafraîchit uniquement les propriétés GSC explicitement configurées et activées."""
from datetime import timedelta
import os
from storage import last_day, load, month_start, save


def refresh(project, cfg, month, now, session=None):
    from analyse import gsc_export
    spec = cfg.get("gsc_api", {})
    if not spec.get("enabled"):
        return
    relative = "gsc/{month}.json"
    if cfg.get("imports", {}).get("gsc", {}).get("path") != relative:
        raise ValueError("Configurer imports.gsc.path = gsc/{month}.json")
    path = project / "inputs" / relative.format(month=month)
    if not path.resolve().is_relative_to((project / "inputs").resolve()):
        raise ValueError("Chemin d’import GSC hors du projet")
    existing = load(path, {})
    details = existing.get("breakdowns", {})
    from comparaison import GRAINS, ventilations
    details_ok = all(n in details and not details[n].get("error") for n in GRAINS)
    if existing.get("fetched_day") == now.date().isoformat() or (existing.get("verified_end") and details_ok):
        return
    try:
        prop = spec["property"]
        if not (prop == "sc-domain:" + cfg["domain"] or prop in {"https://" + cfg["domain"] + "/", "http://" + cfg["domain"] + "/"}):
            raise ValueError("Propriété GSC étrangère au projet")
        if session is None:
            from google.auth.transport.requests import AuthorizedSession
            from google.oauth2.service_account import Credentials
            credentials = Credentials.from_service_account_file(spec["credential_file"], scopes=["https://www.googleapis.com/auth/webmasters.readonly"])
            session = AuthorizedSession(credentials)
        # Obtenir la borne de disponibilité effectivement observée dans les données finales.
        from gsc_lecture import fetch
        end = min(now.date(), last_day(month))
        window = fetch(session, prop, str(month_start(month)), end.isoformat(), ["date"])
        last = max((row["keys"][0] for row in window), default=None)
        if not last:
            raise ValueError("Aucun jour GSC observé")
        obj = gsc_export(session, prop, month, last)
        obj.update(property_daily=window, breakdowns=ventilations(session, fetch, prop, str(month_start(month)), last))
        obj.update(verified_end=last == last_day(month).isoformat(), fetched_at=now.isoformat(), limits="Dernier jour avec ligne agrégée finale. Requêtes anonymisées ou lignes omises possibles.")
    except Exception as exc:
        # Maintenir le dernier relevé réussi lors d'un quota ou d'une panne.
        obj = {**existing, "rows": existing.get("rows", []), "error": type(exc).__name__ + " : échec de la lecture GSC", "partial": True}
    save(path, dict(obj, fetched_day=now.date().isoformat()))
