from pathlib import Path
import os
import tempfile
from calculs import exiger

DOSSIER = Path(__file__).resolve().parents[1]
RACINE = DOSSIER.parents[1] if DOSSIER.parent.name == ".seokb" else DOSSIER.parent
PRIVE = RACINE / ".seokb" / "suivi"
VUES = ("consultant", "client")

def ecrire_immutable(parent,fichier,valeur):
    parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    cible=parent/fichier
    if cible.exists():
        exiger(cible.read_bytes()==valeur,'Les fichiers d’une édition sont immuables. Nouvelle version nécessaire.')
        return
    with tempfile.NamedTemporaryFile(dir=parent,delete=False) as f:
        f.write(valeur)
        tmp=Path(f.name)
    try:
        os.link(tmp,cible)
    finally:
        tmp.unlink(missing_ok=True)
