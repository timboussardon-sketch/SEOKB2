"""Registre des conditions et contrôle de couverture.

Le script trace : il dit quelles conditions connues s'appliquent aux actions qu'une page
explique, et si leur trace figure dans les données puis dans le texte. Le sens, la portée et
l'applicabilité restent au vérificateur. Aucun code de sortie ne vaut autorisation de publier.

  couverture.py actions    <coffre>
  couverture.py conditions <coffre> --action ID [--action ID] [--profil cle=valeur]
  couverture.py controle   <dossier-article> [--coffre <coffre>] [--phase data|texte]
  couverture.py registre   <coffre>
  couverture.py empreinte  <coffre> <fichier-source>

Le registre vit dans <coffre>/wiki/conditions/, une fiche Markdown par condition
(modele-condition.md). Un dossier portant regles.json et mission.json (format du pilote)
reste accepté : couverture.py <dossier>.

Codes de sortie du contrôle : 0 traces présentes, 1 trace manquante, 2 point à instruire.
"""
from pathlib import Path
import argparse, datetime as dt, hashlib, json, re, sys, unicodedata

sys.path.insert(0, str(Path(__file__).resolve().parent))
from recherche import collect  # noqa: E402

DOSSIER_REGISTRE = 'wiki/conditions'
STATUTS = ('propose', 'valide', 'a-revoir', 'remplace')
LECTURES = {
    'TRACE_PRESENTE': "Extraits présents. Le sens et la portée restent à contrôler par le vérificateur.",
    'TRACE_MANQUANTE': "Condition connue et applicable, absente des données ou du texte. Rouvrir la phase concernée.",
    'HORS_PERIMETRE': "Une caractéristique connue du lecteur exclut la condition.",
    'A_INSTRUIRE': "Information manquante ou condition à revoir. Recherche ou validation requise.",
    'ECARTEE': "Condition écartée par la rédaction sans accord enregistré. Le vérificateur ou le consultant tranche.",
    'ECARTEE_VALIDEE': "Condition écartée avec un accord enregistré.",
}


def charger(file):
    return json.loads(Path(file).read_text(encoding='utf-8'))


def norm(text):
    """Comparaison des extraits : espaces (insécables compris) et apostrophes unifiés."""
    text = unicodedata.normalize('NFC', text).replace('’', "'").replace('‘', "'")
    return ' '.join(text.split())


def empreinte(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


# ---------------------------------------------------------------- fiches du registre

def _decoupe(inner):
    parts, cur, quote = [], '', ''
    for ch in inner:
        if quote:
            cur += ch
            quote = '' if ch == quote else quote
        elif ch in '"\'' and not cur.strip():  # une apostrophe dans un mot n'ouvre pas de guillemet
            quote, cur = ch, cur + ch
        elif ch == ',':
            parts.append(cur)
            cur = ''
        else:
            cur += ch
    return [p for p in parts + [cur] if p.strip()]


def _sans_commentaire(value):
    quote = ''
    for i, ch in enumerate(value):
        if quote:
            quote = '' if ch == quote else quote
        elif ch in '"\'' and (i == 0 or value[i - 1] in ' [{,:'):
            quote = ch
        elif ch == '#' and (i == 0 or value[i - 1] in ' \t'):
            return value[:i]
    return value


def _scalaire(value):
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in '"\'':
        return value[1:-1]
    return value


def _valeur(value):
    value = value.strip()
    if value.startswith('[') and value.endswith(']'):
        return [_scalaire(x) for x in _decoupe(value[1:-1])]
    if value.startswith('{') and value.endswith('}'):
        out = {}
        for part in _decoupe(value[1:-1]):
            key, sep, val = part.partition(':')
            if not sep:
                raise ValueError("couple clé: valeur attendu")
            out[_scalaire(key)] = _scalaire(val)
        return out
    return _scalaire(value)


def lire_fiche(path, nom):
    """Lit une fiche. Rend None si le fichier n'est pas une fiche de condition."""
    text = path.read_text(encoding='utf-8-sig')
    found = re.match(r'---\n(.*?)\n---\n?(.*)', text, re.S)
    if not found:
        return None
    meta = {}
    for n, line in enumerate(found[1].splitlines(), 2):
        if not line.strip() or line.startswith('#'):
            continue
        key, sep, value = line.partition(':')
        if line[0] in ' \t-' or not sep:
            raise ValueError(f"{nom} l.{n} : une clé par ligne, listes et tables sur la même ligne ([a, b] ou {{k: v}})")
        try:
            meta[key.strip()] = _valeur(_sans_commentaire(value))
        except ValueError as e:
            raise ValueError(f"{nom} l.{n} : {e}")
    if meta.get('type') != 'condition':
        return None
    body = found[2]
    titre = re.search(r'(?m)^# +(.+)$', body)
    sections = {}
    parts = re.split(r'(?m)^## +(.+)$', body)
    for head, content in zip(parts[1::2], parts[2::2]):
        sections[norm(head).casefold()] = content.strip()
    quote = re.search(r'(?m)(^>.*(?:\n>.*)*)', sections.get('preuve', ''))
    passage = norm(' '.join(l.lstrip('>').strip() for l in quote[1].splitlines())) if quote else ''
    quand = meta.get('quand') or {}
    if not isinstance(quand, dict):
        raise ValueError(f"{nom} : quand attend une table sur une ligne, par ex. {{profil: valeur}}")
    for champ in ('id', 'coffre', 'action', 'statut'):
        if not isinstance(meta.get(champ), str) or not meta[champ]:
            raise ValueError(f"{nom} : champ {champ} requis")
    if meta['statut'] not in STATUTS:
        raise ValueError(f"{nom} : statut inconnu ({meta['statut']}). Attendu : {', '.join(STATUTS)}")
    synonymes = meta.get('synonymes') or []
    return {'id': meta['id'], 'coffre': meta['coffre'], 'action': meta['action'],
            'titre': titre[1].strip() if titre else meta['id'], 'enjeu': meta.get('enjeu', ''),
            'synonymes': synonymes if isinstance(synonymes, list) else [synonymes],
            'quand': quand, 'statut': meta['statut'], 'depuis': meta.get('depuis', ''),
            'revoir_le': meta.get('revoir_le', ''), 'valide_par': meta.get('valide_par', ''),
            'source': {'fichier': meta.get('source_fichier', ''), 'sha256': meta.get('source_sha256', ''),
                       'passage': passage},
            'condition': sections.get('condition', ''), 'consequence': sections.get('conséquence pour le lecteur', ''),
            'perimetre': sections.get('périmètre et exceptions', ''), 'fiche': nom}


def charger_registre(coffre, dossier=DOSSIER_REGISTRE):
    """Charge les fiches de <coffre>/wiki/conditions. Rend le format lu par verifier()."""
    root = Path(coffre).resolve(strict=True)
    base = root / dossier
    regles = []
    if base.is_dir():
        for path in sorted(base.rglob('*.md')):
            if path.is_symlink() or any(p.startswith('.') for p in path.relative_to(root).parts):
                continue
            rule = lire_fiche(path, path.relative_to(root).as_posix())
            if rule:
                regles.append(rule)
    coffres = {r['coffre'] for r in regles}
    if len(coffres) > 1:
        raise ValueError(f"Le registre mélange plusieurs coffres : {', '.join(sorted(coffres))}")
    ids = [r['id'] for r in regles]
    if len(set(ids)) != len(ids):
        raise ValueError("Identifiant de condition dupliqué : " + ', '.join(sorted({i for i in ids if ids.count(i) > 1})))
    return {'coffre': coffres.pop() if coffres else '', 'regles': regles}


# ---------------------------------------------------------------- contrôle

def _etat_regle(rule, profil, date):
    """Rend (statut, raison) si la condition est hors périmètre ou reste à instruire, sinon None.
    Une condition à instruire garde son contrôle de trace : voir verifier()."""
    cond = rule.get('quand', {})
    if any(profil.get(k) is not None and profil[k] != v for k, v in cond.items()):
        return 'HORS_PERIMETRE', 'Contexte explicitement différent'
    if any(profil.get(k) is None for k in cond):
        return 'A_INSTRUIRE', 'Contexte à établir ou à traiter au conditionnel : ' + ', '.join(
            k for k in cond if profil.get(k) is None)
    if rule['statut'] == 'propose':
        return 'A_INSTRUIRE', 'Condition proposée, pas encore validée : preuve primaire et périmètre à valider'
    try:
        en_vigueur = dt.date.fromisoformat(rule['depuis']) <= date <= dt.date.fromisoformat(rule['revoir_le'])
    except (ValueError, TypeError):
        en_vigueur = False
    if rule['statut'] != 'valide' or not en_vigueur:
        return 'A_INSTRUIRE', 'Validation, date ou actualisation à confirmer'
    return None


def _etat_preuve(rule, racine, interdits=()):
    ref = rule['source']
    if ref['fichier'] in interdits:
        raise ValueError('Source circulaire')
    try:
        doc = collect(racine, [ref['fichier']])[ref['fichier']]
    except (FileNotFoundError, ValueError):
        return 'Document source indisponible'
    texte = norm(re.sub(r'(?m)^[ \t]*>[ \t]?', '', doc))  # une source peut citer son texte en blockquote
    if empreinte(doc) != ref['sha256'] or not ref['passage'].strip() or norm(ref['passage']) not in texte:
        return 'Version ou passage source différent'
    return None


def verifier(reg, mission, base, date, phase='texte', racine=None):
    """Conditions applicables -> données -> texte. base : dossier de l'article. racine : coffre des sources."""
    if not mission.get('coffre') or (reg['regles'] and reg['coffre'] != mission['coffre']):
        raise ValueError('Coffre différent ou absent')
    if not isinstance(mission['actions'], list) or not mission['actions']:
        raise ValueError("Inventaire des actions requis. Un simple texte descriptif se traite à part.")
    if not isinstance(mission['profil'], dict):
        raise ValueError("Profil invalide")
    if phase not in ('data', 'texte'):
        raise ValueError("Phase inconnue")
    racine = base if racine is None else racine
    index = {}
    for rule in reg['regles']:
        if rule['id'] in index or not rule['id']:
            raise ValueError('Identifiant vide ou dupliqué')
        index[rule['id']] = rule
    events = []

    def signal(ident, statut, raison):
        events.append(dict(id=ident, statut=statut, raison=raison))
    steps = ('data',) if phase == 'data' else ('data', 'texte')
    outputs = {}
    for step in steps:
        name = mission[step]
        outputs[step] = norm(collect(base, [name])[name])
    preuves = mission.get('preuves', {})

    def trace_de(ident):
        """('ECARTEE' ou 'ECARTEE_VALIDEE', raison), ('TRACE_MANQUANTE', étape), ou None si les extraits sont présents."""
        trace = preuves.get(ident) or {}
        if not isinstance(trace, dict):
            raise ValueError(f'Preuve mal formée : {ident}')
        if str(trace.get('ecartee', '')).strip():
            accord = str(trace.get('accord', '')).strip()
            return ('ECARTEE_VALIDEE' if accord else 'ECARTEE',
                    trace['ecartee'].strip() + (' · accord : ' + accord if accord else ''))
        for step in steps:
            passage = norm(trace.get(step, ''))
            if not passage or passage not in outputs[step]:
                return 'TRACE_MANQUANTE', step
        return None

    def signaler(ident, etat, resultat):
        # Une condition à instruire (proposée, à revoir, profil inconnu, propre à l'article) reste applicable :
        # son absence des données ou du texte se signale avant sa validation, pas après.
        if resultat and resultat[0] == 'TRACE_MANQUANTE':
            signal(ident, 'TRACE_MANQUANTE', resultat[1] + (' · ' + etat[1] if etat else ''))
        elif etat:
            signal(ident, 'A_INSTRUIRE', etat[1] + ' · ' + ('trace présente' if not resultat else 'écartée : ' + resultat[1]))
        elif resultat:
            signal(ident, *resultat)
        else:
            signal(ident, 'TRACE_PRESENTE', 'Sens et limites à contrôler indépendamment')

    for action in sorted(set(mission['actions'])):
        if not any(r['action'] == action and r['statut'] != 'remplace' for r in index.values()):
            signal(action, 'A_INSTRUIRE', 'Action sans règle référencée. Recherche indépendante requise.')
    for ident, r in index.items():
        if r['action'] not in mission['actions'] or r['statut'] == 'remplace':
            continue
        etat = _etat_regle(r, mission['profil'], date)
        if etat and etat[0] == 'HORS_PERIMETRE':
            signal(ident, *etat)
            continue
        if not etat:
            defaut = _etat_preuve(r, racine, (mission['data'], mission.get('texte')))
            etat = ('A_INSTRUIRE', defaut) if defaut else None
        signaler(ident, etat, trace_de(ident))
    # Conditions trouvées par la recherche de l'article et absentes du registre : même contrôle.
    for ident in sorted(set(preuves) - set(index)):
        signaler(ident, ('A_INSTRUIRE', "Condition propre à l'article, absente du registre : à y inscrire au statut propose"),
                 trace_de(ident))
    return events


def code_sortie(results):
    statuts = [x['statut'] for x in results]
    if 'TRACE_MANQUANTE' in statuts:
        return 1
    if not statuts or 'A_INSTRUIRE' in statuts or 'ECARTEE' in statuts:
        return 2
    return 0


# ---------------------------------------------------------------- commandes

def _profil(pairs):
    out = {}
    for pair in pairs or []:
        key, sep, value = pair.partition('=')
        if not sep or not key:
            raise ValueError(f"Profil attendu sous la forme cle=valeur : {pair}")
        out[key] = value
    return out


def cmd_actions(a):
    reg = charger_registre(a.coffre)
    actions = {}
    for r in reg['regles']:
        entry = actions.setdefault(r['action'], {'synonymes': [], 'statuts': {}})
        entry['synonymes'] += [s for s in r['synonymes'] if s not in entry['synonymes']]
        entry['statuts'][r['statut']] = entry['statuts'].get(r['statut'], 0) + 1
    if not actions:
        print(f"Registre vide ou absent ({a.coffre}/{DOSSIER_REGISTRE}). Recherche indépendante par action requise.")
        return 2
    print(f"Actions connues du registre · coffre {reg['coffre']}\n")
    for name, entry in sorted(actions.items()):
        counts = ', '.join(f"{n} {s}" for s, n in sorted(entry['statuts'].items()))
        print(f"- {name} · {counts}")
        if entry['synonymes']:
            print(f"  autres formulations : {', '.join(entry['synonymes'])}")
    return 0


def cmd_conditions(a):
    reg = charger_registre(a.coffre)
    profil, code = _profil(a.profil), 0
    print(f"Conditions déjà connues · coffre {reg['coffre'] or Path(a.coffre).resolve().name} · {a.date.isoformat()}")
    print("Le registre liste ce qui est déjà établi. Il ne remplace pas la recherche indépendante par action.\n")
    for action in a.action:
        rules = [r for r in reg['regles'] if r['action'] == action and r['statut'] != 'remplace']
        print(f"## Action : {action}\n")
        if not rules:
            print("Aucune condition enregistrée. Recherche indépendante obligatoire sur cette action.\n")
            code = 2
            continue
        for r in rules:
            etat = _etat_regle(r, profil, a.date)
            defaut = None if etat else _etat_preuve(r, a.coffre)
            if etat:
                marque, note = etat
            elif defaut:
                marque, note = 'A_INSTRUIRE', defaut
            else:
                marque, note = 'APPLICABLE', 'à traiter dans les données, ou à écarter avec sa raison'
            if marque == 'A_INSTRUIRE':
                code = 2
            print(f"### {r['id']} · {marque}\n")
            print(f"{r['titre']} ({note})\n")
            for label, key in (('Condition', 'condition'), ('Conséquence pour le lecteur', 'consequence'),
                               ('Périmètre et exceptions', 'perimetre')):
                if r[key]:
                    print(f"{label} : {' '.join(r[key].split())}\n")
            if r['quand']:
                print("S'applique si : " + ', '.join(f"{k} = {v}" for k, v in r['quand'].items()) + "\n")
            print(f"Preuve : {r['source']['fichier']} · « {r['source']['passage']} »")
            print(f"Fiche : {r['fiche']} · statut {r['statut']} · à revoir le {r['revoir_le'] or 'non renseigné'}\n")
    return code


def cmd_controle(a):
    root = Path(a.dossier)
    if (root / 'regles.json').is_file() and not a.coffre:  # format du pilote
        reg, mission, racine = charger(root / 'regles.json'), charger(root / 'mission.json'), None
    else:
        mission = charger(root / 'couverture.json')
        coffre = a.coffre or mission.get('registre')
        if not coffre:
            raise ValueError("Indiquer le coffre : --coffre, ou la clé registre de couverture.json")
        racine = (root / coffre).resolve() if not Path(coffre).is_absolute() else Path(coffre)
        reg = charger_registre(racine)
    results = verifier(reg, mission, root, a.date, a.phase, racine)
    for r in results:
        r['lecture'] = LECTURES[r['statut']]
    out = {'coffre': mission['coffre'], 'phase': a.phase, 'date': a.date.isoformat(),
           'actions': sorted(set(mission['actions'])), 'renvois': mission.get('renvois', {}),
           'resultats': results}
    code = code_sortie(results)
    out['verdict'] = ['traces présentes, sens à contrôler', 'trace manquante', 'point à instruire'][code]
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return code


def cmd_registre(a):
    reg = charger_registre(a.coffre)
    if not reg['regles']:
        print(f"Registre vide ou absent ({a.coffre}/{DOSSIER_REGISTRE}).")
        return 2
    code, lignes = 0, []
    for r in reg['regles']:
        notes = []
        if r['statut'] == 'valide':
            defaut = _etat_preuve(r, a.coffre)
            if defaut:
                notes.append(defaut)
                code = 1
            try:
                if dt.date.fromisoformat(r['revoir_le']) < a.date:
                    notes.append(f"date de révision dépassée ({r['revoir_le']})")
                    code = code or 2
                dt.date.fromisoformat(r['depuis'])
            except (ValueError, TypeError):
                notes.append("dates depuis et revoir_le requises au format AAAA-MM-JJ")
                code = 1
            for champ in ('condition', 'consequence'):
                if not r[champ]:
                    notes.append(f"section {champ} vide")
                    code = 1
        elif r['statut'] in ('propose', 'a-revoir'):
            notes.append("en attente de validation" if r['statut'] == 'propose' else "à revoir")
            code = code or 2
        lignes.append(f"- {r['id']} · {r['action']} · {r['statut']}" + (' · ' + ' ; '.join(notes) if notes else ''))
    print(f"Registre du coffre {reg['coffre']} · {len(reg['regles'])} condition(s) · {a.date.isoformat()}\n")
    print('\n'.join(lignes))
    return code


def cmd_empreinte(a):
    doc = collect(a.coffre, [a.fichier])[a.fichier]
    print(empreinte(doc))
    return 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    commandes = ('actions', 'conditions', 'controle', 'registre', 'empreinte')
    if argv and argv[0] not in commandes and not argv[0].startswith('-'):
        argv = ['controle'] + argv  # appel du pilote : couverture.py <dossier>
    jour = dict(type=dt.date.fromisoformat, default=dt.date.today(), help='Date du contrôle, AAAA-MM-JJ')
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest='commande', required=True)
    s = sub.add_parser('actions')
    s.add_argument('coffre')
    s.set_defaults(run=cmd_actions)
    s = sub.add_parser('conditions')
    s.add_argument('coffre')
    s.add_argument('--action', action='append', required=True)
    s.add_argument('--profil', action='append')
    s.add_argument('--date', **jour)
    s.set_defaults(run=cmd_conditions)
    s = sub.add_parser('controle')
    s.add_argument('dossier')
    s.add_argument('--coffre')
    s.add_argument('--phase', choices=('data', 'texte'), default='texte')
    s.add_argument('--date', **jour)
    s.set_defaults(run=cmd_controle)
    s = sub.add_parser('registre')
    s.add_argument('coffre')
    s.add_argument('--date', **jour)
    s.set_defaults(run=cmd_registre)
    s = sub.add_parser('empreinte')
    s.add_argument('coffre')
    s.add_argument('fichier')
    s.set_defaults(run=cmd_empreinte)
    a = p.parse_args(argv)
    try:
        return a.run(a)
    except (KeyError, ValueError, TypeError, AttributeError, OSError) as e:
        print(f'Contrôle non effectué : {e}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
