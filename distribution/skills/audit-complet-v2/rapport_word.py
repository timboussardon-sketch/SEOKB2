"""Rapport Word de l'audit SEO et GEO : génération, vérification, remise.

Le rédacteur écrit <dossier>/rapport.json (texte et tableaux en données). Ce script en fait
audit-seo-geo-<domaine>-<date>.docx avec gabarit-rapport.docx, et un manifeste avec l'empreinte.

  python3 rapport_word.py generer  <dossier>/rapport.json [--remplace]
  python3 rapport_word.py verifier <dossier>/audit-seo-geo-….docx
  python3 rapport_word.py remettre <dossier>/audit-seo-geo-….docx --a "Tim" [--note "…"]

FORMAT DE rapport.json
{
  "site": "exemple.fr", "mode": "entrant" | "engage", "marche": "France", "periode": "…",
  "date": "AAAA-MM-JJ", "version": 1, "demonstration": false,
  "parties": [ {"id": "synthese", "titre": "Synthèse", "blocs": [ … ]}, … ]
}
Parties obligatoires, dans cet ordre : synthese, offre-acquisition, diagnostic-seo, diagnostic-geo,
plan-action, annexes. En mode engage, « suivi » se place avant « annexes ».
Blocs :
  {"type": "titre", "niveau": 2 | 3, "texte": "…"}
  {"type": "p", "texte": "…", "attaque": "Objectif commercial."}      (attaque facultative, en gras)
  {"type": "liste", "ordonnee": true, "items": ["…"]}
  {"type": "tableau", "colonnes": ["…"], "lignes": [["…"]], "largeurs": [30, 70], "source": "…"}
  {"type": "source", "texte": "…"}
Un tableau a cinq colonnes au plus dans le corps, sept en annexe. Une cellule vide reste vide.
generer refuse d'écraser un fichier existant sans --remplace, et refuse toujours d'écraser une
version remise (remises.json) : augmenter "version" dans rapport.json.
"""
import argparse
import datetime as dt
import hashlib
import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ICI = Path(__file__).parent
GABARIT = ICI / 'gabarit-rapport.docx'
OBLIGATOIRES = ['synthese', 'offre-acquisition', 'diagnostic-seo', 'diagnostic-geo', 'plan-action', 'annexes']
LARGEUR_TEXTE = 11906 - 2 * 1134      # A4 moins les marges du gabarit, en twips
INTERDITS = [', mais ', 'point de mesure', 'laboratoire', 'Score SEO', 'écart de contenu', 'impact non démontré',
             'correction certaine', 'depuis les États-Unis', 'Note /10']


def e(t):
    return html.escape(typo(str(t)), quote=False)


INSEC = '\u00a0'


def typo(t):
    """Espaces insécables du français, pour qu'un signe ou un pourcentage ne parte pas seul à la ligne."""
    t = re.sub(r' ([?!:;%»])', INSEC + r'\1', t)
    t = t.replace('« ', '«' + INSEC)
    return re.sub(r'(\d+/\d+) \((\d+)', r'\1' + INSEC + r'(\2', t)


def ajuster(colonnes, lignes, largeurs):
    """Élargit les colonnes trop étroites pour leur mot le plus long, en prenant sur les plus larges."""
    def mot(t):
        return max((len(m) for m in re.split(r'[ \-]', typo(str(t))) if m), default=0)
    mini = []
    for i, c in enumerate(colonnes):
        besoin = max(mot(c) * 130, max((mot(l[i]) * 118 for l in lignes), default=0)) + 380
        mini.append(min(40.0, besoin * 100 / LARGEUR_TEXTE))
    w = [float(x) for x in largeurs]
    for _ in range(8):
        manque = [max(0.0, mini[i] - w[i]) for i in range(len(w))]
        dispo = [max(0.0, w[i] - mini[i]) for i in range(len(w))]
        if sum(manque) < 0.05 or sum(dispo) <= 0:
            break
        k = min(1.0, sum(manque) / sum(dispo))
        w = [w[i] + manque[i] - dispo[i] * k for i in range(len(w))]
    return [round(x, 2) for x in w]


def sha(chemin):
    return hashlib.sha256(Path(chemin).read_bytes()).hexdigest()


def nom_fichier(r):
    base = f"audit-seo-geo-{re.sub(r'[^a-z0-9]+', '-', r['site'].lower()).strip('-')}-{r['date']}"
    return base + ('.docx' if int(r.get('version', 1)) == 1 else f"-v{int(r['version'])}.docx")


def controle_structure(r):
    err = []
    for k in ('site', 'mode', 'marche', 'periode', 'date', 'parties'):
        if not r.get(k):
            err.append(f'champ manquant : {k}')
    if r.get('mode') not in ('entrant', 'engage'):
        err.append("mode : 'entrant' ou 'engage'")
    ids = [p.get('id') for p in r.get('parties', [])]
    attendus = OBLIGATOIRES[:-1] + (['suivi'] if r.get('mode') == 'engage' else []) + ['annexes']
    if [i for i in ids if i in attendus] != attendus:
        err.append(f'parties attendues dans cet ordre : {", ".join(attendus)} ; reçues : {", ".join(map(str, ids))}')
    for p in r.get('parties', []):
        maxi = 7 if p.get('id') == 'annexes' else 5
        for n, b in enumerate(p.get('blocs', []), 1):
            ou = f"{p.get('id')}, bloc {n}"
            t = b.get('type')
            if t == 'tableau':
                c, l, w = b.get('colonnes', []), b.get('lignes', []), b.get('largeurs', [])
                if not c or not l:
                    err.append(f'{ou} : tableau sans colonnes ou sans lignes')
                if len(c) > maxi:
                    err.append(f'{ou} : {len(c)} colonnes, {maxi} au plus')
                if any(len(x) != len(c) for x in l):
                    err.append(f'{ou} : une ligne n’a pas {len(c)} cellules')
                if w and (len(w) != len(c) or abs(sum(w) - 100) > 1):
                    err.append(f'{ou} : largeurs à donner pour chaque colonne, total 100')
            elif t in ('p', 'source', 'titre'):
                if not str(b.get('texte', '')).strip():
                    err.append(f'{ou} : texte vide')
            elif t == 'liste':
                if not b.get('items'):
                    err.append(f'{ou} : liste vide')
            else:
                err.append(f'{ou} : type inconnu « {t} »')
    syn = next((p for p in r.get('parties', []) if p.get('id') == 'synthese'), None)
    if syn and sum(1 for b in syn.get('blocs', []) if b.get('type') == 'titre' and b.get('niveau') == 2) < 4:
        err.append('synthese : quatre blocs attendus (ce que le site vend, les angles, ce qui bloque, l’ordre de production)')
    return err


def rendre(r):
    h, txt = [], []
    for p in r['parties']:
        h.append(f'<h1 id="{e(p["id"])}">{e(p["titre"])}</h1>')
        txt.append(f'# {p["titre"]}')
        for b in p.get('blocs', []):
            t = b['type']
            if t == 'titre':
                n = 3 if b.get('niveau') == 3 else 2
                h.append(f'<h{n}>{e(b["texte"])}</h{n}>')
                txt.append('#' * n + ' ' + b['texte'])
            elif t == 'p':
                a = f'<strong>{e(b["attaque"])}</strong> ' if b.get('attaque') else ''
                h.append(f'<p>{a}{e(b["texte"])}</p>')
                txt.append((b.get('attaque', '') + ' ' + b['texte']).strip())
            elif t == 'source':
                h.append(f'<div custom-style="Source"><p>{e(b["texte"])}</p></div>')
                txt.append(b['texte'])
            elif t == 'liste':
                bal = 'ol' if b.get('ordonnee') else 'ul'
                h.append(f'<{bal}>' + ''.join(f'<li>{e(i)}</li>' for i in b['items']) + f'</{bal}>')
                txt.extend(b['items'])
            elif t == 'tableau':
                c = b['colonnes']
                w = ajuster(c, b['lignes'], b.get('largeurs') or [100 / len(c)] * len(c))
                h.append('<table><colgroup>' + ''.join(f'<col style="width:{x}%">' for x in w) + '</colgroup><thead><tr>'
                         + ''.join(f'<th>{e(x)}</th>' for x in c) + '</tr></thead><tbody>'
                         + ''.join('<tr>' + ''.join(f'<td>{e(x)}</td>' for x in l) + '</tr>' for l in b['lignes'])
                         + '</tbody></table>')
                txt.append(' | '.join(c))
                txt.extend(' | '.join(map(str, l)) for l in b['lignes'])
                if b.get('source'):
                    h.append(f'<div custom-style="Source"><p>{e(b["source"])}</p></div>')
                    txt.append(b['source'])
    sommaire = ('<h2 id="sommaire">Sommaire</h2><ol>'
                + ''.join(f'<li><a href="#{e(p["id"])}">{e(p["titre"])}</a></li>' for p in r['parties']) + '</ol>')
    return sommaire + ''.join(h), '\n\n'.join(txt) + '\n'


BORD, ENTETE, OUTREMER = 'D3DCF5', 'DFE7FB', '1D44D4'


def durcir(docx):
    """Écrit bordures, marges et en-tête teinté dans chaque tableau : Pages, Google Docs et les aperçus
    n'appliquent pas tous le style de tableau du gabarit."""
    import zipfile
    src = zipfile.ZipFile(docx)
    f = {n: src.read(n) for n in src.namelist()}
    ordre = src.namelist()
    src.close()
    d = f['word/document.xml'].decode('utf-8')
    cote = lambda c: f'<w:{c} w:val="single" w:sz="4" w:space="0" w:color="{BORD}"/>'
    bords = '<w:tblBorders>' + ''.join(cote(c) for c in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV')) + '</w:tblBorders>'
    separateur = ('<w:p><w:pPr><w:spacing w:before="0" w:after="0" w:line="60" w:lineRule="exact"/>'
                  '<w:rPr><w:sz w:val="2"/></w:rPr></w:pPr></w:p>')

    def tableau(m):
        t = m.group(0)
        cols = [int(x) for x in re.findall(r'<w:gridCol w:w="(\d+)"', t)]
        k = LARGEUR_TEXTE / sum(cols)
        cols = [round(c * k) for c in cols]
        t = re.sub(r'<w:tblGrid>.*?</w:tblGrid>', '<w:tblGrid>' + ''.join(f'<w:gridCol w:w="{c}"/>' for c in cols) + '</w:tblGrid>', t, flags=re.S)
        t = re.sub(r'<w:tblW [^>]*/>', f'<w:tblW w:w="{sum(cols)}" w:type="dxa"/>', t)
        # marges de cellule à zéro, retrait porté par le style Compact : sinon Pages coupe la dernière ligne de certaines cellules
        zero = ('<w:tblCellMar><w:top w:w="0" w:type="dxa"/><w:left w:w="0" w:type="dxa"/>'
                '<w:bottom w:w="0" w:type="dxa"/><w:right w:w="0" w:type="dxa"/></w:tblCellMar>')
        t = re.sub(r'(<w:tblLayout [^>]*/>)', lambda x: bords + x.group(1) + zero, t)

        def ligne(x):
            l = x.group(0)
            tete = '<w:tblHeader' in l
            n = iter(cols)

            def cellule(c):
                teinte = f'<w:shd w:val="clear" w:color="auto" w:fill="{ENTETE}"/><w:vAlign w:val="bottom"/>' if tete else ''
                return f'<w:tcPr><w:tcW w:w="{next(n)}" w:type="dxa"/>{teinte}</w:tcPr>'
            l = re.sub(r'<w:tcPr\s*/>', cellule, l)
            return l.replace('<w:r><w:t', f'<w:r><w:rPr><w:b/><w:color w:val="{OUTREMER}"/></w:rPr><w:t') if tete else l
        t = re.sub(r'<w:tr>.*?</w:tr>', ligne, t, flags=re.S)
        # un paragraphe minuscule après le tableau : sans lui, Pages lie le tableau au titre suivant et saute une page
        return t + separateur
    d = re.sub(r'<w:tbl>.*?</w:tbl>', tableau, d, flags=re.S)
    f['word/document.xml'] = d.encode('utf-8')
    with zipfile.ZipFile(docx, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in ordre:
            z.writestr(n, f[n])


def exiger_pandoc():
    if not shutil.which('pandoc'):
        sys.exit('pandoc est requis pour le rapport Word : installe-le (https://pandoc.org/installing.html), puis relance.')


def cmd_generer(a):
    exiger_pandoc()
    src = Path(a.rapport).resolve()
    r = json.loads(src.read_text(encoding='utf-8'))
    err = controle_structure(r)
    if err:
        sys.exit('rapport.json refusé :\n- ' + '\n- '.join(err))
    if not GABARIT.exists():
        sys.exit(f'gabarit absent : lancer python3 {ICI / "gabarit.py"}')
    dossier = src.parent
    if 'raw' in dossier.parts:
        sys.exit('pas de sortie dans raw/')
    sortie = dossier / nom_fichier(r)
    remises = dossier / 'remises.json'
    deja = json.loads(remises.read_text(encoding='utf-8')) if remises.exists() else []
    if any(x['fichier'] == sortie.name for x in deja):
        sys.exit(f'{sortie.name} a été remis : augmenter "version" dans rapport.json pour produire un nouveau fichier.')
    if sortie.exists() and not a.remplace:
        sys.exit(f'{sortie.name} existe : --remplace pour régénérer le fichier de travail.')
    corps, texte = rendre(r)
    trouves = [m for m in INTERDITS if m.lower() in texte.lower()]
    mode = 'audit prospect' if r['mode'] == 'entrant' else 'audit client'
    sous = f"{r['marche']} · {mode} · {r['periode']}"
    date = f"Version {int(r.get('version', 1))} du {dt.date.fromisoformat(r['date']).strftime('%d/%m/%Y')}"
    if r.get('demonstration'):
        date += ' · document de démonstration, site et chiffres inventés'
    page = ('<!doctype html><html lang="fr"><head><meta charset="utf-8"></head><body>' + corps + '</body></html>')
    cmd = ['pandoc', '-f', 'html', '-t', 'docx', '--reference-doc', str(GABARIT), '-M', f"title=Audit SEO et GEO de {r['site']}",
           '-M', f'subtitle={sous}', '-M', f'date={date}', '-M', 'lang=fr-FR', '-o', str(sortie)]
    res = subprocess.run(cmd, input=page.encode('utf-8'), capture_output=True)
    if res.returncode:
        sys.exit('pandoc a échoué : ' + res.stderr.decode('utf-8', 'replace')[:400])
    durcir(sortie)
    (dossier / 'rapport-texte.md').write_text(texte, encoding='utf-8')
    manifeste = {'fichier': sortie.name, 'sha256': sha(sortie), 'rapport_json_sha256': sha(src), 'gabarit_sha256': sha(GABARIT),
                 'site': r['site'], 'mode': r['mode'], 'version': int(r.get('version', 1)), 'date_rapport': r['date'],
                 'genere_le': dt.datetime.now().isoformat(timespec='seconds'),
                 'parties': [p['id'] for p in r['parties']],
                 'titres': [p['titre'] for p in r['parties']],
                 'tableaux': sum(1 for p in r['parties'] for b in p.get('blocs', []) if b['type'] == 'tableau'),
                 'mots': len(texte.split()), 'formulations_interdites': trouves}
    Path(str(sortie) + '.manifeste.json').write_text(json.dumps(manifeste, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f"écrit {sortie} · {sortie.stat().st_size} octets · {manifeste['tableaux']} tableaux · {manifeste['mots']} mots")
    print('empreinte', manifeste['sha256'])
    if trouves:
        print('À CORRIGER, formulations interdites dans le texte : ' + ' ; '.join(trouves))
        sys.exit(1)


def cmd_verifier(a):
    exiger_pandoc()
    f = Path(a.fichier).resolve()
    if not f.exists():
        sys.exit(f'fichier absent : {f}')
    man = Path(str(f) + '.manifeste.json')
    m = json.loads(man.read_text(encoding='utf-8')) if man.exists() else {}
    res = subprocess.run(['pandoc', '-f', 'docx', '-t', 'json', str(f)], capture_output=True)
    if res.returncode:
        sys.exit('le fichier ne se relit pas : ' + res.stderr.decode('utf-8', 'replace')[:300])
    blocs = json.loads(res.stdout)['blocks']
    h1 = [b for b in blocs if b['t'] == 'Header' and b['c'][0] == 1]
    tableaux = sum(1 for b in blocs if b['t'] == 'Table')
    def plat(inl):
        return ''.join(x['c'] if x['t'] == 'Str' else ' ' if x['t'] in ('Space', 'SoftBreak') else '' for x in inl)
    titres = [plat(b['c'][2]) for b in h1]
    ok = True

    def ligne(nom, bon, detail):
        nonlocal ok
        ok = ok and bon
        print(('OK      ' if bon else 'ÉCHEC   ') + nom + ' : ' + detail)
    ligne('ouverture', True, f'{f.name} relu, {len(blocs)} blocs')
    ligne('empreinte', bool(m) and m.get('sha256') == sha(f), sha(f) + ('' if m else ' (manifeste absent)'))
    attendus = m.get('titres', [])
    ligne('parties', bool(m.get('titres')) and titres == attendus, ' · '.join(titres))
    ligne('tableaux', not m or tableaux == m.get('tableaux'), f'{tableaux} dans le fichier, {m.get("tableaux", "?")} attendus')
    ligne('formulations interdites', not m.get('formulations_interdites'), ' ; '.join(m.get('formulations_interdites', [])) or 'aucune')
    sys.exit(0 if ok else 1)


def cmd_remettre(a):
    f = Path(a.fichier).resolve()
    man = Path(str(f) + '.manifeste.json')
    if not f.exists() or not man.exists():
        sys.exit('fichier ou manifeste absent : générer puis vérifier avant de remettre.')
    m = json.loads(man.read_text(encoding='utf-8'))
    if m['sha256'] != sha(f):
        sys.exit('le fichier ne correspond plus à son manifeste : régénérer et recontrôler.')
    if m.get('formulations_interdites'):
        sys.exit('formulations interdites non corrigées : pas de remise.')
    remises = f.parent / 'remises.json'
    deja = json.loads(remises.read_text(encoding='utf-8')) if remises.exists() else []
    deja.append({'fichier': f.name, 'sha256': m['sha256'], 'version': m['version'], 'remis_a': a.a,
                 'remis_le': dt.datetime.now().isoformat(timespec='seconds'), 'note': a.note or ''})
    remises.write_text(json.dumps(deja, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f"remise enregistrée : {f.name} · version {m['version']} · {m['sha256'][:12]} · à {a.a}")


def main():
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    s = p.add_subparsers(dest='cmd', required=True)
    g = s.add_parser('generer'); g.add_argument('rapport'); g.add_argument('--remplace', action='store_true')
    v = s.add_parser('verifier'); v.add_argument('fichier')
    m = s.add_parser('remettre'); m.add_argument('fichier'); m.add_argument('--a', required=True); m.add_argument('--note')
    a = p.parse_args()
    {'generer': cmd_generer, 'verifier': cmd_verifier, 'remettre': cmd_remettre}[a.cmd](a)


if __name__ == '__main__':
    main()
