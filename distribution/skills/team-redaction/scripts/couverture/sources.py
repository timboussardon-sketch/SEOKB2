"""Comparer les sources d'une mission à la version de référence et à l'index.

Lecture seule sur les sources. Ne contacte aucun serveur : pour une référence distante,
lancer `git fetch` avant. Seule écriture possible : le manifeste demandé par
--ecrire-manifeste, au chemin choisi par l'appelant.

Codes de sortie : 0 concordance sur les contrôles demandés, 1 écart, 2 contrôle incomplet.
"""
from pathlib import Path
import argparse, datetime as dt, hashlib, json, os, re, subprocess, sys, tempfile, time

IGNORES = {'.git', 'node_modules', '.venv', '.next', 'out', '__pycache__'}
FRAICHEUR_H = 24  # au-delà, une référence distante non rafraîchie n'est plus tenue pour à jour
TEXTES = ('.md', '.txt')  # hors Git, l'inventaire se limite aux sources texte que lit un index


def git(root, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    env.update(GIT_NO_LAZY_FETCH='1', GIT_TERMINAL_PROMPT='0', GIT_OPTIONAL_LOCKS='0')
    run = subprocess.run(['git', '--no-optional-locks', '--literal-pathspecs', '-C', str(root), *args],
                         capture_output=True, env=env, timeout=120)
    if run.returncode != 0:
        raise ValueError(f"Git {args[0]} indisponible ou référence absente")
    return run.stdout


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def _relatif(root, item):
    rel = Path(item)
    if rel.is_absolute() or '..' in rel.parts or rel.as_posix() != item or '.git' in rel.parts:
        raise ValueError('Utiliser un chemin relatif au format POSIX sans traversée')
    return root / rel


def _noms_z(raw):
    return [os.fsdecode(n) for n in raw.split(b'\0') if n]


def _inventaire_local(root, dossiers, avec_git, extensions=TEXTES):
    """Fichiers présents sous les dossiers demandés. Avec Git : suivis et non suivis, sans les ignorés."""
    names = []
    for d in dossiers:
        base = _relatif(root, d)
        if not base.is_dir():
            raise ValueError(f"Dossier attendu : {d}")
        if avec_git:
            names += _noms_z(git(root, 'ls-files', '-z', '-co', '--exclude-standard', '--', d))
            continue
        for cur, dirs, files in os.walk(base):
            dirs[:] = sorted(x for x in dirs if x not in IGNORES and not x.startswith('.'))
            for f in sorted(files):
                p = Path(cur) / f
                if not f.startswith('.') and not p.is_symlink() and p.suffix.lower() in extensions:
                    names.append(p.relative_to(root).as_posix())
    return names


def analyse(base, names, reference=None, expected=None, manifest=None, compiler=None, dossiers=None, extensions=TEXTES):
    root = Path(base).resolve(strict=True)
    names, dossiers = list(names or []), list(dossiers or [])
    demandes = list(names)
    if len(set(names)) != len(names) or not (names or dossiers):
        raise ValueError("Indiquer une liste de fichiers uniques ou un dossier")
    if dossiers:
        for n in _inventaire_local(root, dossiers, bool(reference), extensions):
            if n not in names:
                names.append(n)
    files = {}
    for item in names:
        path = _relatif(root, item)
        if path.resolve() != path or not path.resolve().is_relative_to(root) or path.is_symlink():
            raise ValueError("Les liens symboliques sont exclus")
        if path.exists() and not path.is_file():
            raise ValueError(f"Fichier attendu : {item}")
        files[item] = digest(path) if path.is_file() else None
    out = {'sha256': files, 'absents': [n for n, h in files.items() if h is None],
           'git': 'non demandé', 'index': 'non demandé', 'lecture': []}
    if reference:
        if Path(os.fsdecode(git(root, 'rev-parse', '--show-toplevel').strip())).resolve() != root:
            raise ValueError("Utiliser la racine du dépôt")
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._/-]*', reference):
            raise ValueError("Référence invalide")

        def commit(name):
            return git(root, 'rev-parse', '--verify', '--end-of-options', name + '^{commit}').decode().strip()
        head, ref = commit('HEAD'), commit(reference)
        if git(root, 'rev-parse', '--is-shallow-repository').strip() == b'true':
            raise ValueError("Historique Git incomplet")
        left, right = map(int, git(root, 'rev-list', '--left-right', '--count', head + '...' + ref).split())
        divergence = ('divergent' if left and right else 'en retard' if right else
                      'en avance' if left else 'identique')
        seulement_reference = []
        for d in dossiers:
            for n in _noms_z(git(root, 'ls-tree', '-r', '-z', '--name-only', '--full-tree', ref, '--', d)):
                if n not in files:
                    seulement_reference.append(n)
        differents, seulement_local = [], []
        for n in files:
            entry = git(root, 'ls-tree', '-z', '--full-tree', ref, '--', n)
            if not entry:
                seulement_local.append(n)
                continue
            if files[n] is None:
                seulement_reference.append(n)
                continue
            meta = entry.split(b'\t', 1)[0].split()
            if meta[0] not in (b'100644', b'100755') or git(root, 'hash-object', '--no-filters', '--', n).strip() != meta[2]:
                differents.append(n)
        diffs = [n for n in files if n in differents or n in seulement_local or n in seulement_reference]
        diffs += [n for n in seulement_reference if n not in files]
        # Un écart ne présente un risque que si la référence a bougé depuis l'ancêtre commun : la copie
        # de travail ignore alors une version publiée. Un fichier modifié seulement ici est une version
        # locale plus récente, que la référence ne contredit pas.
        try:
            ancetre = git(root, 'merge-base', head, ref).decode().strip()
        except Exception:
            ancetre = ''
        if ancetre:
            cibles = dossiers + demandes  # git() force déjà --literal-pathspecs
            bouge = set(_noms_z(git(root, 'diff', '--name-only', '-z', '--no-renames', ancetre, ref, '--', *cibles)))
        else:
            bouge = set(diffs)
        a_lire = [n for n in diffs if n in bouge and n not in seulement_local]
        retires = [n for n in seulement_local if n in bouge]
        locales = [n for n in diffs if n not in bouge]
        en_attente = len(_noms_z(git(root, 'status', '--porcelain', '-z', '-uall')))
        # Sans réseau, la seule trace de fraîcheur d'une référence distante est la date du dernier fetch.
        dernier_fetch, rafraichie = 'sans objet', False
        try:
            nom_complet = git(root, 'rev-parse', '--symbolic-full-name', reference).decode().strip()
        except ValueError:
            nom_complet = ''
        if nom_complet.startswith('refs/remotes/'):
            # Dans une copie liée (worktree), le fetch fait depuis le dépôt principal écrit son FETCH_HEAD
            # dans le dossier commun : les deux emplacements comptent, le plus récent l'emporte.
            traces = {Path(os.fsdecode(git(root, 'rev-parse', '--path-format=absolute', '--git-path', 'FETCH_HEAD').strip())),
                      Path(os.fsdecode(git(root, 'rev-parse', '--path-format=absolute', '--git-common-dir').strip())) / 'FETCH_HEAD'}
            dates = [t.stat().st_mtime for t in traces if t.is_file()]
            if dates:
                age_h = (time.time() - max(dates)) / 3600
                dernier_fetch = time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime(max(dates)))
                rafraichie = age_h <= FRAICHEUR_H
            else:
                dernier_fetch = 'aucun'
        if commit('HEAD') != head or commit(reference) != ref:
            raise ValueError('La référence a changé pendant le contrôle')
        out['git'] = {'etat': divergence, 'head': head, 'reference': ref,
                      'date_head': git(root, 'show', '-s', '--format=%cI', head).decode().strip(),
                      'date_reference': git(root, 'show', '-s', '--format=%cI', ref).decode().strip(),
                      'commits_locaux_seuls': left, 'commits_reference_seuls': right,
                      'changements_non_committes': en_attente,
                      'ecarts_fichiers': diffs,
                      'ancetre_commun': ancetre or 'aucun',
                      'a_lire_dans_la_reference': a_lire,
                      'retires_de_la_reference': retires,
                      'versions_locales': locales,
                      'detail': {'differents': differents, 'absents_de_la_reference': seulement_local,
                                 'absents_localement': seulement_reference},
                      'dernier_fetch': dernier_fetch, 'reference_rafraichie': rafraichie,
                      'revision_attendue': ('inconnue' if expected is None else
                                            'identique' if expected == ref else 'differente')}
        accord = {'divergent': 'divergente', 'en retard': 'en retard', 'en avance': 'en avance'}
        if divergence != 'identique':
            out['lecture'].append(
                f"Copie de travail {accord[divergence]} par rapport à {reference} : {right} commit(s) de la référence "
                f"absents ici, {left} commit(s) locaux absents de la référence, {en_attente} changement(s) non committé(s).")
        if expected is None and not rafraichie:
            out['lecture'].append(
                f"La fraîcheur de {reference} n'est pas attestée (dernier fetch : {dernier_fetch}). Lancer git fetch, "
                "ou passer --attendu avec le commit publié, avant de conclure qu'il n'y a pas d'écart.")
        if a_lire:
            out['lecture'].append(
                f"{len(a_lire)} fichier(s) du périmètre ont dans {reference} une version que la copie de travail "
                f"n'a pas (liste : a_lire_dans_la_reference). Les lire dans leur version de référence "
                f"(git show {reference}:chemin) ou travailler dans une copie isolée issue de la référence. "
                "Ne rien fusionner ni réinitialiser sans accord.")
        if retires:
            out['lecture'].append(
                f"{len(retires)} fichier(s) du périmètre ont été retirés de {reference} et existent encore ici "
                "(liste : retires_de_la_reference). Ne pas s'y fier sans savoir pourquoi ils ont été retirés.")
        if locales:
            out['lecture'].append(
                f"{len(locales)} fichier(s) du périmètre n'existent sous cette forme que dans la copie de travail "
                f"(liste : versions_locales). Ce sont des versions locales, absentes de {reference} : elles ne "
                "présentent pas de risque de version, mais ne sont pas la version publiée.")
    elif expected:
        raise ValueError('Référence requise pour comparer la révision attendue')
    if manifest is not None:
        m = manifest['sha256']
        perimetre = [n for n in m if n not in files and any(n == d or n.startswith(d.rstrip('/') + '/') for d in dossiers)]
        ecarts = [n for n, h in files.items() if not h or m.get(n) != h] + perimetre
        out['index'] = {'ecarts_fichiers': ecarts,
                        'detail': {'modifies_ou_nouveaux': [n for n, h in files.items() if h and m.get(n) != h],
                                   'disparus': perimetre + [n for n, h in files.items() if not h]},
                        'cree_le': manifest.get('cree_le', 'inconnu'),
                        'compilateur': ('inconnu' if not compiler or not manifest.get('compilateur') else
                                        'identique' if manifest['compilateur'] == compiler else 'different')}
        if ecarts:
            out['lecture'].append(
                f"{len(ecarts)} fichier(s) du périmètre ont changé depuis la construction de l'index "
                f"({out['index']['cree_le']}). Lire les sources directement ou reconstruire l'index avant de s'y fier.")
    elif compiler:
        raise ValueError("Fournir le manifeste pour vérifier le compilateur")
    for n, h in files.items():
        path = root / n
        if (digest(path) if path.is_file() else None) != h:
            raise ValueError('Source modifiée pendant le contrôle')
    return out


def status(out):
    g, i = out['git'], out['index']
    if out['absents'] or (isinstance(g, dict) and (g['a_lire_dans_la_reference'] or g['retires_de_la_reference']
                                                   or g['revision_attendue'] == 'differente')) or (
            isinstance(i, dict) and (i['ecarts_fichiers'] or i['compilateur'] == 'different')):
        return 1
    if (isinstance(g, dict) and g['revision_attendue'] == 'inconnue' and not g['reference_rafraichie']) or (
            isinstance(i, dict) and i['compilateur'] == 'inconnu') or not any(isinstance(x, dict) for x in (g, i)):
        return 2
    return 0


def ecrire_manifeste(base, dossiers, cible, compiler, extensions=TEXTES):
    """À appeler par l'indexeur, juste après une indexation réussie. Jamais pour valider un index ancien."""
    root = Path(base).resolve(strict=True)
    names = _inventaire_local(root, dossiers, False, extensions)
    data = {'cree_le': dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'),
            'compilateur': compiler or '', 'dossiers': dossiers, 'extensions': list(extensions),
            'sha256': {n: digest(root / n) for n in names}}
    try:
        data['git_head'] = git(root, 'rev-parse', 'HEAD').decode().strip()
    except (ValueError, OSError, subprocess.SubprocessError):
        data['git_head'] = None
    cible = Path(cible)
    cible.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile('w', dir=cible.parent, delete=False, encoding='utf-8') as tmp:
        json.dump(data, tmp, ensure_ascii=False, indent=1)
    os.replace(tmp.name, cible)
    return len(names)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('racine')
    p.add_argument('fichiers', nargs='*', help='Fichiers explicites, relatifs à la racine')
    p.add_argument('--dossier', action='append', default=[], help='Dossier à inventorier en entier (répétable)')
    p.add_argument('--reference', help='Référence Git locale à comparer, par ex. origin/main')
    p.add_argument('--attendu', help='SHA complet obtenu indépendamment pour la version de référence')
    p.add_argument('--index', help="Manifeste JSON écrit lors de la dernière indexation")
    p.add_argument('--compilateur', help='Version attendue du compilateur et des réglages')
    p.add_argument('--ecrire-manifeste', help="Écrire le manifeste des dossiers (réservé à l'indexeur)")
    p.add_argument('--extensions', default='md,txt', help='Hors Git : extensions inventoriées dans les dossiers (md,txt)')
    a = p.parse_args()
    ext = tuple('.' + e.strip().lstrip('.').lower() for e in a.extensions.split(',') if e.strip())
    try:
        if a.ecrire_manifeste:
            if not a.dossier or a.fichiers or a.reference or a.index:
                raise ValueError("--ecrire-manifeste s'emploie avec --dossier seulement")
            n = ecrire_manifeste(a.racine, a.dossier, a.ecrire_manifeste, a.compilateur, ext)
            print(f"Manifeste écrit : {n} fichier(s), {a.ecrire_manifeste}")
            return 0
        m = json.loads(Path(a.index).read_text(encoding='utf-8')) if a.index else None
        if m and m.get('extensions'):
            ext = tuple(m['extensions'])
        out = analyse(a.racine, a.fichiers, a.reference, a.attendu, m, a.compilateur, a.dossier, ext)
        code = status(out)
        out['comparaison'] = ['concordance sur les contrôles demandés', 'écart', 'incomplète'][code]
        if len(out['sha256']) > 40:
            out['sha256'] = f"{len(out['sha256'])} fichiers comparés (empreintes non affichées)"
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return code
    except (ValueError, AttributeError, KeyError, TypeError, OSError, subprocess.SubprocessError) as e:
        print(f"Contrôle indéterminé : {e}", file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
