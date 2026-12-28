#!/usr/bin/env python3
"""Copie Chrono dans un dossier visible, que Chrome peut charger. Garde le programme du jour."""
import argparse, json, shutil, sys
from pathlib import Path

APP = Path(__file__).resolve().parents[1] / 'app'
NOMS = ('Chrono', 'Temps Web')  # Temps Web : nom de l'extension jusqu'à la version 2.4.1


def version(dossier):
    """Version de Chrono présente dans ce dossier, ou None si le dossier contient autre chose."""
    try:
        manifeste = json.loads((dossier / 'manifest.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    return manifeste.get('version') if manifeste.get('name') in NOMS else None


def installer(dossier):
    ancienne = version(dossier)
    if dossier.is_symlink() or (dossier.exists() and not ancienne and any(dossier.iterdir())):
        raise ValueError(f'{dossier} contient déjà autre chose. Rien n’a été modifié. Choisir un autre dossier avec --dossier.')
    programme = dossier / 'taches.json'
    a_garder = programme.read_bytes() if programme.exists() else None
    shutil.copytree(APP, dossier, dirs_exist_ok=True)
    if a_garder is not None:
        programme.write_bytes(a_garder)
    return ancienne, version(dossier)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--dossier', type=Path, default=Path.home() / 'temps-web')
    dossier = ap.parse_args().dossier.expanduser().absolute()
    try:
        ancienne, nouvelle = installer(dossier)
    except (ValueError, OSError) as e:
        print(e, file=sys.stderr)
        sys.exit(1)
    print(f'Chrono {nouvelle} est dans {dossier}')
    if ancienne:
        print('Ouvrir l’extension dans Chrome : elle prend la nouvelle version toute seule.')
    else:
        print('Dans Chrome :\n'
              '1. Ouvrir chrome://extensions et activer « Mode développeur ».\n'
              f'2. Cliquer sur « Charger l’extension non empaquetée » et choisir {dossier}\n'
              '3. Cliquer sur l’icône Extensions, puis sur « Épingler » à côté de Chrono.')


if __name__ == '__main__':
    main()
