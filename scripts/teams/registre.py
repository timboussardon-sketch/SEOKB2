#!/usr/bin/env python3
"""Registre des problèmes d'un site : la mémoire d'un passage à l'autre.

  registre.py compare <dossier-technique> <dossier-passage>   # lit constats/*.json, écrit ecarts.json dans le passage. Ne touche pas au registre.
  registre.py applique <dossier-technique> <dossier-passage>  # après l'accord sur le rapport : met à jour registre.json et registre.md
  registre.py etat <dossier-technique>                        # ce que le registre contient

Statuts d'un problème : nouveau, connu, aggravé, corrigé, revenu, non recontrôlé.
Un problème ne passe « corrigé » que si ce passage a refait le contrôle de son type et ne le retrouve plus.
Un contrôle non refait, ou une adresse absente de la collecte, laisse le problème « non recontrôlé » : l'absence de constat n'est pas une correction.
Un fichier de constats peut porter « cibles_controlees » ({type: [cibles]}) : pour ces types, seule une cible de la liste peut passer « corrigé ».
Un constat sans preuve est refusé.
"""
import hashlib, json, sys
from pathlib import Path

ORDRE = {'bloquant': 0, 'important': 1, 'mineur': 2}
CHAMPS = ('type', 'cible', 'gravite', 'constat', 'preuve', 'attendu', 'verification')


def ident(c):
    return 'T-' + hashlib.sha256(f"{c['type']}|{c['cible']}".encode()).hexdigest()[:8]


def lit_constats(passage):
    constats, controles, non_controle, cibles = {}, set(), [], {}
    fichiers = sorted((Path(passage) / 'constats').glob('*.json'))
    if not fichiers:
        sys.exit(f'aucun fichier dans {passage}/constats/')
    for f in fichiers:
        d = json.loads(Path(f).read_text(encoding='utf-8'))
        controles |= set(d.get('controles') or [])
        non_controle += [f'{f.stem} : {x}' for x in d.get('non_controle') or []]
        for t, lot in (d.get('cibles_controlees') or {}).items():
            cibles.setdefault(t, set()).update(lot)
        for c in d.get('constats') or []:
            manque = [k for k in CHAMPS if not c.get(k)]
            if manque:
                sys.exit(f'{f.name} : constat refusé, champ(s) vide(s) {manque} : {json.dumps(c, ensure_ascii=False)[:200]}')
            if c['gravite'] not in ORDRE:
                sys.exit(f'{f.name} : gravité inconnue « {c["gravite"]} »')
            if c['type'] not in controles:
                sys.exit(f'{f.name} : le type « {c["type"]} » n\'est pas dans la liste des contrôles du fichier')
            c['source'] = c.get('source') or f.stem
            i = ident(c)
            if i in constats and ORDRE[constats[i]['gravite']] <= ORDRE[c['gravite']]:
                continue
            constats[i] = c
    return constats, controles, non_controle, cibles


def charge(technique):
    f = Path(technique) / 'registre.json'
    return json.loads(Path(f).read_text(encoding='utf-8')) if f.exists() else {'passages': [], 'problemes': {}}


def compare(technique, passage):
    reg = charge(technique)
    constats, controles, non_controle, cibles = lit_constats(passage)
    date = Path(passage).name
    ecarts = {'passage': date, 'premier_passage': not reg['passages'], 'controles': sorted(controles), 'non_controle': non_controle, 'problemes': {}}
    for i, c in constats.items():
        ancien = reg['problemes'].get(i)
        if not ancien:
            statut = 'nouveau'
        elif ancien['statut'] == 'corrigé':
            statut = 'revenu'
        elif ORDRE[c['gravite']] < ORDRE[ancien['gravite']] or (c.get('nb_urls') or 0) > (ancien.get('nb_urls') or 0):
            statut = 'aggravé'
        else:
            statut = 'connu'
        ecarts['problemes'][i] = dict(c, id=i, statut=statut, vu_le=(ancien or {}).get('vu_le', date), dernier_constat=date,
                                      avant=({'gravite': ancien['gravite'], 'nb_urls': ancien.get('nb_urls'), 'statut': ancien['statut']} if ancien else None))
    col = Path(passage) / 'collecte.json'
    relevees = set(json.loads(Path(col).read_text(encoding='utf-8')).get('pages') or {}) if col.exists() else None
    for i, a in reg['problemes'].items():
        if i in constats:
            continue
        if a['statut'] == 'corrigé':
            ecarts['problemes'][i] = dict(a)
        elif a['type'] in cibles and a['cible'] not in cibles[a['type']]:
            ecarts['problemes'][i] = dict(a, statut='non recontrôlé')
        elif a['type'] in controles and (relevees is None or not a['cible'].startswith('http') or a['cible'] in relevees):
            ecarts['problemes'][i] = dict(a, statut='corrigé', corrige_le=date, avant={'gravite': a['gravite'], 'nb_urls': a.get('nb_urls'), 'statut': a['statut']})
        else:
            ecarts['problemes'][i] = dict(a, statut='non recontrôlé')
    json.dump(ecarts, open(Path(passage) / 'ecarts.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    resume(ecarts)
    return ecarts


def resume(e):
    n = {}
    for p in e['problemes'].values():
        if p['statut'] == 'corrigé' and p.get('corrige_le') != e['passage']:
            continue
        n.setdefault(p['statut'], {}).setdefault(p['gravite'], 0)
        n[p['statut']][p['gravite']] += 1
    print(f"passage {e['passage']}" + (' (premier passage)' if e['premier_passage'] else ''))
    for s in ('nouveau', 'revenu', 'aggravé', 'connu', 'corrigé', 'non recontrôlé'):
        if s in n:
            print(f'  {s} : ' + ', '.join(f'{k} {v}' for k, v in sorted(n[s].items(), key=lambda x: ORDRE[x[0]])))
    for x in e['non_controle']:
        print(f'  non contrôlé : {x}')


def applique(technique, passage):
    f = Path(passage) / 'ecarts.json'
    if not f.exists():
        sys.exit('ecarts.json absent : lancer compare d\'abord')
    e = json.loads(Path(f).read_text(encoding='utf-8'))
    reg = charge(technique)
    if e['passage'] in reg['passages']:
        sys.exit(f"le passage {e['passage']} est déjà au registre")
    reg['passages'].append(e['passage'])
    reg['problemes'] = {i: {k: v for k, v in p.items() if k != 'avant'} for i, p in e['problemes'].items()}
    Path(technique).mkdir(parents=True, exist_ok=True)
    json.dump(reg, open(Path(technique) / 'registre.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    L = ['# Registre des problèmes techniques', '', f"Dernier passage : {e['passage']}. Passages : {', '.join(reg['passages'])}.", '']
    ouverts = [p for p in reg['problemes'].values() if p['statut'] != 'corrigé']
    for g in ('bloquant', 'important', 'mineur'):
        lot = sorted((p for p in ouverts if p['gravite'] == g), key=lambda p: (p['type'], p['cible']))
        if lot:
            L += [f'## {g.capitalize()} ({len(lot)})', '', '| Id | Problème | Cible | Statut | Vu le |', '|---|---|---|---|---|']
            L += [f"| {p['id']} | {p['type']} | {p['cible'][:90]} | {p['statut']} | {p['vu_le']} |" for p in lot] + ['']
    clos = sorted((p for p in reg['problemes'].values() if p['statut'] == 'corrigé'), key=lambda p: p.get('corrige_le', ''), reverse=True)
    if clos:
        L += [f'## Corrigé ({len(clos)})', '', '| Id | Problème | Cible | Corrigé le |', '|---|---|---|---|']
        L += [f"| {p['id']} | {p['type']} | {p['cible'][:90]} | {p.get('corrige_le')} |" for p in clos] + ['']
    open(Path(technique) / 'registre.md', 'w', encoding='utf-8').write('\n'.join(L))
    print(f"registre mis à jour : {len(ouverts)} problème(s) ouvert(s), {len(clos)} corrigé(s)")


if __name__ == '__main__':
    if len(sys.argv) >= 4 and sys.argv[1] == 'compare':
        compare(sys.argv[2], sys.argv[3])
    elif len(sys.argv) >= 4 and sys.argv[1] == 'applique':
        applique(sys.argv[2], sys.argv[3])
    elif len(sys.argv) >= 3 and sys.argv[1] == 'etat':
        r = charge(sys.argv[2])
        print(f"{len(r['passages'])} passage(s) : {', '.join(r['passages']) or 'aucun'}")
        for s in ('nouveau', 'revenu', 'aggravé', 'connu', 'non recontrôlé', 'corrigé'):
            k = [p for p in r['problemes'].values() if p['statut'] == s]
            if k:
                print(f'  {s} : {len(k)}')
    else:
        sys.exit(__doc__)
