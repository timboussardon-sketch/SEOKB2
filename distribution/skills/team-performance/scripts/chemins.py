"""Emplacements dans le coffre. SEOKB_VAULT remplace la racine pour un essai."""
import os
import sys
from pathlib import Path

ICI = Path(__file__).resolve()


def coffre():
    """Racine du coffre : celle qui contient `.seokb`. Dans le dépôt SEOKB2, la racine du dépôt."""
    if os.environ.get("SEOKB_VAULT"):
        return Path(os.environ["SEOKB_VAULT"]).expanduser().resolve()
    return next((p for p in ICI.parents if (p / ".seokb/runtime").is_dir()), ICI.parents[4])


def runtime():
    """Outils communs installés avec le skill, ou leur source dans le dépôt SEOKB2."""
    installe = next((p / ".seokb/runtime" for p in ICI.parents if (p / ".seokb/runtime").is_dir()), None)
    return installe or ICI.parents[4] / "scripts"


def preparer():
    """Rend `geo_observations` importable."""
    if str(runtime()) not in sys.path:
        sys.path.append(str(runtime()))
