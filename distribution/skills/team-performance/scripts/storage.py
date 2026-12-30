"""Stockage privé et calendrier civil du pilote."""
import calendar
import contextlib
import hashlib
import json
import os
import re
import tempfile
import time as horloge
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

try:
    import fcntl
except ImportError:  # Windows
    fcntl = None
    import msvcrt


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def load(path, default=None):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as fp:
        json.dump(value, fp, indent=2, ensure_ascii=False, allow_nan=False)
        fp.write("\n")
        fp.flush()
        os.fsync(fp.fileno())
    os.replace(fp.name, path)


@contextlib.contextmanager
def locked(project):
    with (project / ".lock").open("a+b") as fp:
        if fcntl:
            fcntl.flock(fp, fcntl.LOCK_EX)
            yield
            return
        while True:  # msvcrt abandonne après dix secondes, on reprend jusqu'à la libération.
            try:
                fp.seek(0)
                msvcrt.locking(fp.fileno(), msvcrt.LK_NBLCK, 1)
                break
            except OSError:
                horloge.sleep(0.1)
        try:
            yield
        finally:
            fp.seek(0)
            msvcrt.locking(fp.fileno(), msvcrt.LK_UNLCK, 1)


def fuseau(config):
    try:
        return ZoneInfo(config["timezone"])
    except ZoneInfoNotFoundError:
        raise ValueError(f"Fuseau introuvable : {config['timezone']}. Vérifier son nom ; sous Windows, lancer python -m pip install tzdata.") from None


def project_dir(root, name):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}", name) or name in {"tick", "init", "demo"}:
        raise ValueError("Identifiant de projet invalide")
    p = root / name
    if p.is_symlink():
        raise ValueError("Lien symbolique de projet refusé")
    return p


def month_start(month):
    d = date.fromisoformat(month + "-01")
    if d.strftime("%Y-%m") != month:
        raise ValueError("Mois attendu au format AAAA-MM")
    return d


def next_month(month):
    d = month_start(month)
    return (d.replace(day=calendar.monthrange(d.year, d.month)[1]) + timedelta(days=1)).strftime("%Y-%m")


def last_day(month):
    return month_start(next_month(month)) - timedelta(days=1)


def now_in(config, at):
    z = fuseau(config)
    if not at:
        return datetime.now(z)
    instant = datetime.fromisoformat(at.replace("Z", "+00:00"))
    return instant.astimezone(z) if instant.tzinfo else instant.replace(tzinfo=z)


def deadline(config, month):
    local = datetime.combine(last_day(month), time.fromisoformat(config["close_time"]), fuseau(config))
    # Heure inexistante au passage d'été : premier passage après le saut.
    return local.astimezone(timezone.utc).astimezone(local.tzinfo)


def revisions(p, month):
    month_start(month)
    entries = (f for f in (p / "cycles" / month).glob("r[0-9]*/registre.json") if f.parent.name[1:].isdigit())
    return sorted(entries, key=lambda f: int(f.parent.name[1:]))


def current(p, month):
    files = revisions(p, month)
    return load(files[-1]) if files else {}


def months(p):
    return sorted(d.name for d in (p / "cycles").glob("????-??") if revisions(p, d.name))
