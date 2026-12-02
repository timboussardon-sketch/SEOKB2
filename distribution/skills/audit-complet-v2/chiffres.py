# -*- coding: utf-8 -*-
"""Recoupe les chiffres d'un dashboard d'audit avec les fichiers de la collecte.

    python3 chiffres.py <dossier de l'audit> [--dashboard <html ou md>] [--sources <autre dossier>] [--tout]

Chaque nombre du texte visible du dashboard est cherché dans les fichiers produits par la
collecte et par le relevé de citations IA (digest.md, synthèses, releve-business.json,
serp-fr/, citations-ia/, Keyword Planner). Un nombre retrouvé tel quel, arrondi, converti
(ms en s, part en %, pour un nombre à décimales), calculé à partir de deux nombres de la
même phrase ou posé par un calcul écrit qui tombe juste est tenu pour sourcé. Les autres sortent en liste,
avec leur phrase : chacun se recalcule depuis une synthèse, ou repart chez le rédacteur.
Un calcul écrit dans le dashboard (« 7 840 ÷ 85 = 92,2 ») est refait ; s'il ne tombe pas
juste, il sort à part.

Limite : au-dessous de 100, un nombre se retrouve presque toujours quelque part, le
recoupement n'y prouve rien. Le contrôle vaut pour les nombres à trois chiffres et plus,
et pour ceux restés d'un autre audit pris pour modèle. N'écrit aucun fichier.
"""
import argparse
import itertools
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

# Écrits par le rédacteur ou par l'assembleur : ils ne peuvent pas se sourcer eux-mêmes.
LIVRABLES = {'dashboard.html', 'dashboard.html.business.json', 'vues.py', 'email.json'}
DOSSIERS_LIVRABLES = {'data', 'v3', '.team', 'captures', '__pycache__'}
# Relevés bruts : tout nombre s'y retrouverait par hasard. Les synthèses en sont tirées.
DOSSIERS_BRUTS = {'lh', 'psi', 'maillage', 'html', 'dom', 'regard', 'arachnide'}
FICHIERS_BRUTS = {'crawl-initial.json', 'accueil.html'}
EXTENSIONS = {'.md', '.txt', '.json', '.csv', '.html'}
TAILLE_MAX = 3_000_000
# Au-delà, un JSON de fiches (Keyword Planner : 2 000 mots-clés) ne compte que pour les
# fiches dont un texte est cité dans le dashboard.
SEUIL_FICHES = 1000

BLOCS = {'p', 'div', 'li', 'td', 'th', 'tr', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'section', 'article',
         'br', 'table', 'ul', 'ol', 'summary', 'details', 'figcaption', 'caption', 'dt', 'dd', 'blockquote'}
MUETS = {'script', 'style', 'svg', 'template', 'noscript'}

ESPACES = '    '
# Entre deux éléments en ligne (pastilles, gras) : une espace que le regroupement des milliers
# ne traverse pas, sinon « en 200 » suivi de « 166 adresses » se lit 200 166.
JOINT = '​ '
NOMBRE = re.compile(
    r'(?<![\w/.,:\-])'                                  # pas collé à un mot, un chemin, une heure
    r'(\d{1,3}(?:[    ]\d{3})+(?:,\d+)?'  # 12 345 ou 12 345,6
    r'|\d+(?:[.,]\d+)?)'                                # 123 ou 12,5 ou 12.5
    r'(?![\w/\-]|[.,:]\d)',                             # pas suivi d'une lettre, d'un tiret, d'une décimale restante
)
UNITE_COLLEE = re.compile(r'(\d)(%|ms|s|ko|mo|go|px|€|k€)(?![\w\-])', re.I)   # pas « 3840px-St_Patrick.jpg »
RAPPORT = re.compile(r'(\d)\s*/\s*(?=\d)')              # 12/29, 92,2/100 : deux nombres
URL = re.compile(r'https?://\S+|\b[\w.-]+\.(?:fr|com|co|io|net|org|eu|be|ch)\b\S*', re.I)
CHEMIN = re.compile(r'(?<![\w\d])/[\w\-./]+')           # /blog/10-conseils
MOIS = 'janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre'
DATE = re.compile(
    r'\b\d{4}-\d{2}-\d{2}(?:T[\d:+.\-Z]+)?\b|\b\d{1,2}/\d{1,2}/\d{2,4}\b'
    rf'|\b\d{{1,2}}(?:er)?\s+(?:{MOIS})(?:\s+\d{{4}})?\b|\b(?:{MOIS})\s+\d{{4}}\b|\b\d{{1,2}}\s?h(?:\s?\d{{2}})?\b',
    re.I,
)
SIGNES = '+\\-−×*÷/'
EXPR_FIN = re.compile(rf'[\d\s   ,.(){SIGNES}]+$')
EXPR_DEBUT = re.compile(rf'^[\d\s   ,.(){SIGNES}]+')


class Texte(HTMLParser):
    """Le texte visible, découpé en phrases de bloc (paragraphe, cellule, titre)."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.segments, self.courant, self.muet = [], [], 0

    def coupe(self):
        s = re.sub(r'\s+', ' ', ''.join(self.courant)).strip()
        if s:
            self.segments.append(s)
        self.courant = []

    def handle_starttag(self, tag, attrs):
        if tag in MUETS:
            self.muet += 1
        if tag in BLOCS:
            self.coupe()
        else:
            self.courant.append(JOINT)

    def handle_endtag(self, tag):
        if tag in MUETS and self.muet:
            self.muet -= 1
        if tag in BLOCS:
            self.coupe()
        else:
            self.courant.append(JOINT)

    def handle_data(self, data):
        if not self.muet:
            self.courant.append(data)


def segments_html(brut):
    p = Texte()
    p.feed(brut)
    p.coupe()
    return p.segments


def segments_md(brut):
    """Un rapport Markdown : une phrase par ligne, une par cellule de tableau, sans le frontmatter."""
    brut = re.sub(r'\A---\n.*?\n---\n', '', brut, flags=re.S)
    cellules = (c.strip(' *_`#>-') for ligne in brut.splitlines() for c in ligne.split('|'))
    return [c for c in cellules if c]


def valeur(brut):
    """'12 345,60' -> (12345.6, 2) : la valeur et le nombre de décimales écrites."""
    s = brut
    for e in ESPACES:
        s = s.replace(e, '')
    s = s.replace(',', '.')
    return float(s), (len(s.split('.')[1]) if '.' in s else 0)


def nettoie(texte):
    t = URL.sub(' ', texte)
    t = DATE.sub(' ', t)
    t = CHEMIN.sub(' ', t)
    t = UNITE_COLLEE.sub(r'\1 \2', t)
    return RAPPORT.sub(r'\1 / ', t)


def nombres(texte):
    """Les nombres d'un texte, sans les dates, les URL ni les identifiants (H2, v3, gpt-5)."""
    return [valeur(m.group(1)) + (m.group(1),) for m in NOMBRE.finditer(nettoie(texte))]


def fichiers_sources(dossier):
    for f in sorted(dossier.rglob('*')):
        if not f.is_file() or f.suffix.lower() not in EXTENSIONS:
            continue
        rel = f.relative_to(dossier)
        if rel.parts[0] in DOSSIERS_LIVRABLES | DOSSIERS_BRUTS or f.name in LIVRABLES | FICHIERS_BRUTS:
            continue
        if f.name.startswith('rapport') or f.stat().st_size > TAILLE_MAX:
            continue
        yield f


def nombres_json(objet, sortie, cite=None):
    """Les nombres d'un JSON. Avec cite : une fiche (dictionnaire de valeurs simples) ne
    compte que si son texte le plus long est cité dans le dashboard."""
    if isinstance(objet, bool) or objet is None:
        return
    if isinstance(objet, (int, float)):
        sortie.append(float(objet))
    elif isinstance(objet, str):
        sortie.extend(v for v, _, _ in nombres(objet))
    elif isinstance(objet, list):
        for x in objet:
            nombres_json(x, sortie, cite)
    elif isinstance(objet, dict):
        valeurs = list(objet.values())
        fiche = cite is not None and not any(isinstance(v, (dict, list)) for v in valeurs)
        if fiche:
            # Le texte le plus long nomme la fiche (le mot-clé). « Moyenne » ou « EUR » sont partout.
            textes = [v for v in valeurs if isinstance(v, str) and len(v) >= 4]
            if textes and not cite(max(textes, key=len)):
                return
        for x in valeurs:
            nombres_json(x, sortie, cite)


def lire_sources(dossier, cite):
    valeurs, lus = [], []
    for f in fichiers_sources(dossier):
        brut = f.read_text(encoding='utf-8', errors='replace')
        trouves, note = [], ''
        if f.suffix.lower() == '.json':
            try:
                objet = json.loads(brut)
                nombres_json(objet, trouves)
                if len(trouves) > SEUIL_FICHES:
                    tout = len(trouves)
                    trouves = []
                    nombres_json(objet, trouves, cite)
                    note = f' (fiches citées dans le dashboard, sur {tout} nombres)'
            except ValueError:
                trouves = [v for v, _, _ in nombres(brut)]
        elif f.suffix.lower() == '.html':
            for s in segments_html(brut):
                trouves.extend(v for v, _, _ in nombres(s))
        else:
            trouves = [v for v, _, _ in nombres(brut)]
        valeurs.extend(trouves)
        lus.append((str(f.relative_to(dossier)), len(trouves), note))
    return valeurs, lus


# Conversions admises pour un nombre écrit avec des décimales : 2 534 ms → 2,5 s, 0,712 → 71,2 %.
# Sur un entier, elles retrouvaient n'importe quoi (essai du 30/11/2026 : « 400 mots » passait
# pour 4 × 100) ; un entier se retrouve tel quel ou sort sans source.
CONVERSIONS = (('tel quel', 1.0), ('÷ 1000', 1 / 1000), ('× 100', 100.0))


def index(valeurs):
    """Pour chaque conversion et chaque nombre de décimales, l'ensemble des valeurs arrondies."""
    return {(nom, dec): {round(v * k, dec) for v in valeurs} for nom, k in CONVERSIONS for dec in range(4)}


def provenance(v, dec, idx, exacts):
    dec = min(dec, 3)
    if v in exacts:
        return 'tel quel'
    if round(v, dec) in idx[('tel quel', dec)]:
        return 'arrondi'
    if dec:
        for nom, _ in CONVERSIONS[1:]:
            if round(v, dec) in idx[(nom, dec)]:
                return 'converti'
    return None


def calcule_dans_la_phrase(v, dec, autres):
    """v se déduit-il de deux autres nombres de la même phrase ? (part, somme, écart, produit)"""
    dec = min(dec, 3)
    for a, b in itertools.permutations(autres, 2):
        candidats = [a + b, a - b, a * b]
        if b:
            candidats += [a / b, a / b * 100, (a - b) / b * 100]
        if any(round(c, dec) == round(v, dec) for c in candidats):
            return True
    return False


def evalue(expr):
    """La valeur d'une expression écrite (« (100 × 30 + 88 × 20) ÷ 85 »), ou None."""
    e = NOMBRE.sub(lambda m: repr(valeur(m.group(1))[0]), expr)
    e = e.replace('×', '*').replace('÷', '/').replace('−', '-')
    for s in ESPACES:
        e = e.replace(s, '')
    if not e or not re.fullmatch(r'[\d.+\-*/()]+', e):
        return None
    try:
        return float(eval(e, {'__builtins__': {}}, {}))  # chiffres, opérateurs et parenthèses seulement
    except Exception:
        return None


def calculs_ecrits(segment):
    """Les égalités écrites dans une phrase : (expression de gauche, membre de droite, juste ?)."""
    if '=' not in segment:
        return []
    parties = nettoie(segment).replace(' / ', ' ÷ ').split('=')
    sortie = []
    for gauche, droite in zip(parties, parties[1:]):
        g = EXPR_FIN.search(gauche.rstrip())
        d = EXPR_DEBUT.search(droite)
        if not g or not d:
            continue
        g = re.sub(r'^[^\d(]+', '', g.group(0)).strip()
        d = d.group(0).strip().rstrip('.,').strip()
        if not g or not d or not re.search(rf'[{SIGNES}]', g):
            continue                                   # « LCP = 2,5 s » n'est pas un calcul
        vg, vd = evalue(g), evalue(d)
        if vg is None or vd is None:
            continue
        simple = NOMBRE.fullmatch(d)
        dec = min(valeur(d)[1], 3) if simple else 6
        juste = any(round(x, dec) == round(vd, dec) for x in (vg, vg * 100))
        sortie.append((g, d, juste, [v for v, _, _ in nombres(d)] if juste else []))
    return sortie


def tranche(v, dec):
    if dec or v >= 1000:
        return 'à décimales, ou 1 000 et plus'
    return 'de 100 à 999' if v >= 100 else 'de 10 à 99' if v >= 10 else 'de 0 à 9'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('dossier')
    ap.add_argument('--dashboard', help='défaut : <dossier>/dashboard.html ; un rapport .md se contrôle de la même façon')
    ap.add_argument('--sources', help="dossier des sources s'il diffère (essai croisé entre deux audits)")
    ap.add_argument('--tout', action='store_true', help='compter aussi les entiers de 0 à 9')
    args = ap.parse_args()

    dossier = Path(args.dossier).resolve()
    html = Path(args.dashboard).resolve() if args.dashboard else dossier / 'dashboard.html'
    if not html.is_file():
        sys.exit(f'Dashboard introuvable : {html}')
    brut = html.read_text(encoding='utf-8', errors='replace')
    segments = segments_md(brut) if html.suffix.lower() == '.md' else segments_html(brut)
    texte = ' '.join(segments).lower()
    src = Path(args.sources).resolve() if args.sources else dossier
    valeurs, lus = lire_sources(src, lambda t: t.strip().lower() in texte)
    if not valeurs:
        sys.exit(f'Aucun fichier de collecte lisible dans {src}.')
    idx, exacts = index(valeurs), set(valeurs)

    origines = ('tel quel', 'arrondi', 'converti', 'calculé dans la phrase', 'calcul écrit juste')
    compte, par_tranche, orphelins, faux = dict.fromkeys(origines, 0), {}, {}, []
    poses = set()   # un résultat posé par un calcul écrit juste vaut partout dans le dashboard
    for seg in segments:
        for g, d, juste, resultats in calculs_ecrits(seg):
            poses.update(resultats)
            if not juste:
                faux.append((g, d, seg))
    for seg in segments:
        trouves = nombres(seg)
        for v, dec, brut in trouves:
            if not args.tout and dec == 0 and v < 10:
                continue
            origine = provenance(v, dec, idx, exacts)
            if origine is None and v in poses:
                origine = 'calcul écrit juste'
            if origine is None and calcule_dans_la_phrase(v, dec, [x for x, _, b in trouves if b != brut][:12]):
                origine = 'calculé dans la phrase'
            t = par_tranche.setdefault(tranche(v, dec), [0, 0])
            t[0] += 1
            if origine is None:
                t[1] += 1
                o = orphelins.setdefault(v, {'ecrit': brut, 'phrases': []})
                o['phrases'].append((seg, brut))
            else:
                compte[origine] += 1

    total = sum(compte.values()) + sum(len(o['phrases']) for o in orphelins.values())
    print(f'Dashboard : {html}')
    print(f'Sources : {len(lus)} fichiers de {src}, {len(exacts)} valeurs distinctes')
    for nom, n, note in lus:
        if n:
            print(f'  {n:>6}  {nom}{note}')
    print(f'\nNombres contrôlés dans le texte visible : {total}' + ('' if args.tout else ' (entiers de 0 à 9 non comptés)'))
    for k in origines:
        print(f'  {compte[k]:>5}  {k}')
    print(f"  {sum(len(o['phrases']) for o in orphelins.values()):>5}  sans source dans la collecte")
    print('\nPar taille (sans source / contrôlés) :')
    for nom in ('de 0 à 9', 'de 10 à 99', 'de 100 à 999', 'à décimales, ou 1 000 et plus'):
        if nom in par_tranche:
            n, sans = par_tranche[nom]
            reserve = ' — un recoupement à cette taille ne prouve rien' if nom in ('de 0 à 9', 'de 10 à 99') else ''
            print(f'  {sans:>4} / {n:<5} {nom}{reserve}')
    if faux:
        print('\nCALCULS ÉCRITS QUI NE TOMBENT PAS JUSTE — à refaire :')
        for g, d, seg in faux:
            print(f'  {g} = {d}   (le calcul donne {evalue(g):g})')
            print(f'    « {seg[:260]}{"…" if len(seg) > 260 else ""} »')
    if orphelins:
        print('\nCHIFFRES SANS SOURCE — à recalculer depuis une synthèse, ou à renvoyer au rédacteur :')
        for v, o in sorted(orphelins.items(), key=lambda kv: (-len(kv[1]['phrases']), kv[0])):
            uniques = list(dict.fromkeys(o['phrases']))
            print(f"\n  {o['ecrit']}  ({len(o['phrases'])} fois)")
            for seg, brut in uniques[:3]:
                i = seg.find(brut)
                debut, fin = max(0, i - 110), min(len(seg), i + len(brut) + 110)
                print(f"    « {'…' if debut else ''}{seg[debut:fin]}{'…' if fin < len(seg) else ''} »")
            if len(uniques) > 3:
                print(f'    … et {len(uniques) - 3} autres phrases')
    print(f'\nCHIFFRES SANS SOURCE : {len(orphelins)} | CALCULS À REFAIRE : {len(faux)}')


if __name__ == '__main__':
    main()
