#!/usr/bin/env python3
"""Sauvegarde du coffre élève hors de l'ordinateur : archive ZIP contrôlée, rotation, restauration."""
import argparse, os, sqlite3, sys, tempfile, time, zipfile
from contextlib import closing
from datetime import datetime
from pathlib import Path

# Réservé à l'utilisateur du poste : le suivi des sites, le registre des équipes, puis les mesures de la Team Performance.
PRIVES = ['.seokb/suivi', '.seokb/teams', '.seokb/performance']
# Le manifeste permet à l'installateur de reconnaître les fichiers restaurés d'une version antérieure.
INCLURE = ['raw', 'wiki', '.claude', '.git', 'CLAUDE.md', 'AGENTS.md', *PRIVES, 'config/editorial.yaml', '.seokb/manifest.json']
EXCLURE = {'_backups', 'node_modules', '__pycache__', '.DS_Store'}


def fichiers(root):
    for nom in INCLURE:
        p = root / nom
        if p.is_file():
            yield p
        elif p.is_dir():
            for f in sorted(p.rglob('*')):
                rel = f.relative_to(root).parts
                if f.is_symlink() or not f.is_file() or EXCLURE & set(rel) or f.name.startswith('.env'):
                    continue
                yield f


def est_sqlite(f):
    with open(f, 'rb') as flux:
        return flux.read(16) == b'SQLite format 3\0'


def copier_base(f, vers, attente=30):
    """Copie cohérente d'une base, même ouverte par le dashboard. La base d'origine est lue, jamais modifiée."""
    limite = time.monotonic() + attente

    def suivre(etat, reste, total):
        if etat not in (sqlite3.SQLITE_OK, sqlite3.SQLITE_DONE) and time.monotonic() > limite:
            raise ValueError('Base occupée, sauvegarde arrêtée. Fermer le programme qui l\'utilise puis relancer : ' + str(f))

    with closing(sqlite3.connect(f.resolve().as_uri() + '?mode=ro', uri=True, timeout=1)) as source, \
            closing(sqlite3.connect(vers)) as copie:
        source.backup(copie, progress=suivre)


def archiver(z, root, liste):
    """Ajoute les fichiers à l'archive. Rend les noms écrits et les bases copiées telles quelles."""
    ecrits, brutes, annexes = [], [], set()
    with tempfile.TemporaryDirectory(prefix='seokb2-sauvegarde-') as temp:
        # Les fichiers -wal, -shm et -journal d'une base passent après elle.
        for f in sorted(liste, key=lambda x: x.name.endswith(('-wal', '-shm', '-journal'))):
            nom = f.relative_to(root).as_posix()
            if f in annexes:
                continue
            try:
                origine = f
                if est_sqlite(f):
                    copie = Path(temp) / 'copie.sqlite'
                    copie.unlink(missing_ok=True)
                    try:
                        copier_base(f, copie)
                        origine = copie
                        annexes |= {f.with_name(f.name + fin) for fin in ('-wal', '-shm', '-journal')}
                    except sqlite3.Error:  # base illisible : la garder avec ses fichiers annexes et le signaler
                        brutes.append(nom)
                z.write(origine, nom)
                ecrits.append(nom)
            except FileNotFoundError:  # fichier temporaire disparu entre l'inventaire et la copie
                if f.exists():
                    raise
    return ecrits, brutes


def sauvegarder(root, destination, garder=7):
    root = root.resolve(); destination = destination.expanduser().resolve()
    if destination == root or destination.is_relative_to(root):
        raise ValueError('La destination doit être hors du coffre.')
    destination.mkdir(parents=True, exist_ok=True)
    nom = root.name + '-' + datetime.now().strftime('%Y-%m-%d-%H%M%S') + '.zip'
    final = destination / nom; tmp = destination / (nom + '.partiel')
    liste = list(fichiers(root))
    try:
        with open(tmp, 'wb', opener=lambda p, mode: os.open(p, mode, 0o600)) as flux, \
                zipfile.ZipFile(flux, 'w', zipfile.ZIP_DEFLATED) as z:
            ecrits, brutes = archiver(z, root, liste)
        with zipfile.ZipFile(tmp) as z:
            mauvais = z.testzip()
            if mauvais or z.namelist() != ecrits:
                raise ValueError('Archive incomplète ou corrompue : ' + str(mauvais))
        tmp.replace(final)
    finally:
        tmp.unlink(missing_ok=True)
    anciennes = sorted(destination.glob(root.name + '-*.zip'))
    for vieille in anciennes[:-garder] if garder > 0 else []:
        vieille.unlink()
    bilan = {'archive': str(final), 'fichiers': len(ecrits), 'taille_mo': round(final.stat().st_size / 1e6, 1)}
    if brutes:
        bilan['bases_illisibles_copiees_telles_quelles'] = brutes
    return bilan


def proteger(vers):
    """Rend les données privées à leur seul propriétaire, comme avant la sauvegarde."""
    for nom in PRIVES:
        dossier = vers / nom
        if dossier.is_dir():
            for p in [dossier, *dossier.rglob('*')]:
                p.chmod(0o700 if p.is_dir() else 0o600)


def restaurer(archive, vers):
    vers = vers.expanduser().resolve()
    if vers.exists() and any(vers.iterdir()):
        raise ValueError('Restaurer dans un dossier vide.')
    vers.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as z:
        for n in z.namelist():
            p = Path(n)
            if p.is_absolute() or '..' in p.parts:
                raise ValueError('Chemin interdit dans l\'archive : ' + n)
        for nom in PRIVES:  # fermés avant l'écriture de leur contenu
            if any(n.startswith(nom + '/') for n in z.namelist()):
                (vers / nom).mkdir(parents=True)
                (vers / nom).chmod(0o700)
        z.extractall(vers)
    proteger(vers)
    return {'restauré': str(vers)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--coffre', type=Path, default=Path(__file__).resolve().parents[2])
    ap.add_argument('--destination', type=Path)
    ap.add_argument('--garder', type=int, default=7)
    ap.add_argument('--restaurer', type=Path)
    ap.add_argument('--vers', type=Path)
    a = ap.parse_args()
    try:
        if a.restaurer:
            if not a.vers: raise ValueError('--vers est obligatoire avec --restaurer.')
            print(restaurer(a.restaurer, a.vers))
        elif a.destination:
            print(sauvegarder(a.coffre, a.destination, a.garder))
        else:
            raise ValueError('Indiquer --destination (dossier synchronisé ou disque externe).')
    except (ValueError, OSError, sqlite3.Error, zipfile.BadZipFile) as e:
        print(str(e), file=sys.stderr); sys.exit(1)


if __name__ == '__main__':
    main()
