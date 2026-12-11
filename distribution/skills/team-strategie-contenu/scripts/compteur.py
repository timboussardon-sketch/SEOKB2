#!/usr/bin/env python3
"""Pages d'un projet Team Stratégie Contenu : phase en cours, mots, total contrôlé face à l'objectif.

  compteur.py <dossier du projet> [--objectif 100000]

Lit <dossier>/pages/*/ et <dossier>/etudes/*/ qui portent un .team/etat.json
(projets contenu-page et contenu-etude). Les mots comptent quand la phase
controle est validée par l’utilisateur ; le texte compté est 05-page.md (à défaut, le
dernier fichier livré de la phase redaction).
"""
import argparse
import json
import re
from pathlib import Path


def mots(fichier):
    texte = fichier.read_text(encoding='utf-8')
    texte = re.sub(r'\A---\n.*?\n---\n', '', texte, flags=re.S)  # frontmatter
    return len(re.findall(r"\w+(?:[’'-]\w+)*", texte))


def texte_page(dossier, etat):
    page = dossier / '05-page.md'
    if page.is_file():
        return page
    for p in etat['phases']:
        if p['id'] == 'redaction' and p.get('fichiers'):
            f = Path(p['fichiers'][-1])
            if f.is_file():
                return f
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('dossier')
    ap.add_argument('--objectif', type=int, default=100000)
    args = ap.parse_args()
    racine = Path(args.dossier).resolve()

    lignes, controle, en_cours = [], 0, 0
    for sous in ('pages', 'etudes'):
        for etat_json in sorted((racine / sous).glob('*/.team/etat.json')):
            dossier = etat_json.parent.parent
            etat = json.loads(etat_json.read_text(encoding='utf-8'))
            phases = etat['phases']
            fini = next((p for p in phases if p['id'] == 'controle'), {}).get('statut') == 'valide'
            courante = next((p for p in phases if p['statut'] not in ('valide', 'sans-objet')), None)
            statut = 'contrôlée' if fini else f"{courante['id']} ({courante['statut']})" if courante else '?'
            f = texte_page(dossier, etat)
            n = mots(f) if f else 0
            if fini:
                controle += n
            else:
                en_cours += n
            lignes.append((f'{sous}/{dossier.name}', statut, n))

    if not lignes:
        print(f'Aucune page dans {racine}/pages ni {racine}/etudes.')
        return
    largeur = max(len(l[0]) for l in lignes)
    for nom, statut, n in lignes:
        print(f'{nom:<{largeur}}  {statut:<24} {n:>7} mots')
    part = 100 * controle / args.objectif if args.objectif else 0
    print(f'\nContrôlés : {controle} mots sur {args.objectif} ({part:.1f} %). '
          f'En cours, non comptés : {en_cours} mots. Pages : {len(lignes)}.')


if __name__ == '__main__':
    main()
