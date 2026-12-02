"""Analyses par skill d'un audit : lesquelles sont attendues, et sont-elles là, entières.

  python3 analyses.py attendues <dossier>     # la liste des skills à appliquer pour ce dossier
  python3 analyses.py verifier  <dossier>     # code 1 si une analyse manque ou n'est pas conforme
  python3 analyses.py empreinte <skill>       # l'empreinte SHA-256 du SKILL.md, à reporter dans l'analyse

Chaque analyse est écrite par l'agent audit-analyse dans <dossier>/analyses/<skill>.md, à partir
du skill appliqué en entier. Ce script ne juge pas le fond : il vérifie que le fichier existe, qu'il
a été produit avec la version actuelle du SKILL.md, que ses quatre sections sont là et qu'aucune
étape n'est restée sans état. Le contrôle du fond est à audit-qualite (references/controles.md).
"""
import hashlib
import json
import re
import sys
from pathlib import Path

SKILLS = Path(__file__).resolve().parent.parent      # le dossier des skills, où qu'il soit installé
TOUJOURS = ['indexation-check', 'maillage-systeme', 'seo-contenu-pertinence', 'seo-structure-hn', 'seo-core-web-vitals']
AVEC_SEARCH_CONSOLE = ['maillage-interne-gsc', 'seo-quick-win', 'seo-cannibalisation']
# un skill qui s'appuie sur la sortie d'un autre se lance après lui
APRES = {'seo-structure-hn': 'seo-contenu-pertinence', 'maillage-interne-gsc': 'maillage-systeme'}
SECTIONS = ['## Étapes du skill', '## Sortie de pré-décision', '## Sortie obligatoire', '## Vérification finale']


def demande(dossier):
    f = Path(dossier) / 'demande.json'
    if not f.exists():
        sys.exit(f'demande.json absent : {f}')
    return json.loads(f.read_text(encoding='utf-8'))


def attendues(dossier):
    d = demande(dossier)
    gsc = bool(d.get('search_console'))
    return TOUJOURS + (AVEC_SEARCH_CONSOLE if gsc else []), gsc


def empreinte(skill):
    f = SKILLS / skill / 'SKILL.md'
    return hashlib.sha256(f.read_bytes()).hexdigest() if f.exists() else None


def cmd_attendues(dossier):
    liste, gsc = attendues(dossier)
    print(f"Search Console : {'oui' if gsc else 'non'} (champ search_console de demande.json)")
    for s in liste:
        e = empreinte(s)
        suite = f" · après {APRES[s]}" if s in APRES else ''
        print(f"{s:<26} {'SKILL ABSENT DU POSTE' if e is None else e[:12]}{suite}")
    if not gsc:
        print('non lancés sans Search Console : ' + ', '.join(AVEC_SEARCH_CONSOLE) + ' (le rapport dit « non mesuré »)')


def cmd_verifier(dossier):
    liste, _ = attendues(dossier)
    ok = True
    for s in liste:
        f = Path(dossier) / 'analyses' / f'{s}.md'
        pb = []
        actuelle = empreinte(s)
        if actuelle is None:
            pb.append('skill absent du poste')
        if not f.exists():
            pb.append('fichier absent')
        else:
            t = f.read_text(encoding='utf-8')
            if actuelle and actuelle not in t:
                pb.append('empreinte du SKILL.md absente ou périmée : analyse à refaire avec le skill actuel')
            pb += [f'section manquante : {x}' for x in SECTIONS if x not in t]
            etapes = re.search(r'## Étapes du skill(.*?)(?=\n## )', t, re.S)
            lignes = [l for l in (etapes.group(1).split('\n') if etapes else []) if l.startswith('|') and not re.match(r'^\|[\s:|-]+\|$', l)][1:]
            if not lignes:
                pb.append('aucune étape listée')
            sans_etat = [l for l in lignes if not re.search(r'exécutée|non exécutable', l)]
            if sans_etat:
                pb.append(f'{len(sans_etat)} étape(s) sans état')
            n_ko = sum(1 for l in lignes if 'non exécutable' in l)
            oblig = re.search(r'## Sortie obligatoire(.*?)(?=\n## Vérification finale)', t, re.S)
            if oblig and len(oblig.group(1).split()) < 80:
                pb.append('sortie obligatoire de moins de 80 mots : un skill appliqué en entier en produit davantage')
            if not pb:
                print(f'OK      {s} · {len(lignes)} étapes, {n_ko} non exécutable(s) · {len(t.split())} mots')
        if pb:
            ok = False
            print(f'ÉCHEC   {s} · ' + ' ; '.join(pb))
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] not in ('attendues', 'verifier', 'empreinte'):
        sys.exit(__doc__)
    if sys.argv[1] == 'empreinte':
        e = empreinte(sys.argv[2])
        sys.exit(f'skill absent : {sys.argv[2]}') if e is None else print(e)
        sys.exit(0)
    {'attendues': cmd_attendues, 'verifier': cmd_verifier}[sys.argv[1]](sys.argv[2])
