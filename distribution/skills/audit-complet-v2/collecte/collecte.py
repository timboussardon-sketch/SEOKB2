#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Collecte d'un audit : relevé du site, mesures de rendu et de vitesse. macOS, Windows, Linux.

  collecte.py releve <hôte> <dossier>     robots, sitemap, crawl des liens, relevé technique, 3 fausses URL
  collecte.py www <dossier>               normalise le www entre sitemap et crawl, refait pages-a-relever.txt
  collecte.py mesures <dossier>           pages5.txt : Accept-Language, DOM rendu par Chrome, PageSpeed Insights
  collecte.py lighthouse <dossier>        pages5.txt : Lighthouse mobile, une page après l'autre
  collecte.py psi-retry <dossier>         refait les relevés PageSpeed absents ou de moins de 5 Ko

Chaque commande écrit un journal dans le dossier et termine par un marqueur : FIN (log.txt),
FIN_RAPIDES (log-mesures.txt), FIN_LH (log-lh.txt), FIN_RETRY (log-mesures.txt).

Prérequis : curl ; Chrome ou Chromium pour `mesures` (variable CHROME_PATH si le navigateur n'est pas
trouvé) ; Lighthouse pour `lighthouse` (`npm install -g lighthouse`, ou npx) ; clé PAGESPEED_API_KEY
dans le .env.local du coffre pour PageSpeed (sans clé, l'API refuse le plus souvent l'appel : erreur 429).
Un outil absent arrête la commande avec un message : la mesure est alors « non disponible », jamais inventée.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ICI = Path(__file__).resolve().parent
UA = ('Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) '
      'Chrome/128.0 Safari/537.36')
NUL = os.devnull


def md5(u):
    return hashlib.md5(u.encode()).hexdigest()


def norm(u):
    return re.sub(r'^https?://(www\.)?', '', u or '').rstrip('/')


def curl(*args, timeout=140):
    exe = shutil.which('curl')
    if not exe:
        sys.exit('curl introuvable : l\'installer avant de lancer la collecte.')
    try:
        return subprocess.run([exe, *args], capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(args, 28, b'', b'delai depasse')


def texte(octets):
    return octets.decode('utf-8', errors='ignore')


def journal(dossier, nom, ligne):
    with open(dossier / nom, 'a', encoding='utf-8') as f:
        f.write(ligne.rstrip('\n') + '\n')


def lignes(chemin):
    if not chemin.is_file():
        sys.exit(f'Fichier attendu : {chemin}')
    return [l.strip() for l in chemin.read_text(encoding='utf-8').splitlines() if l.strip()]


def env_local(depart):
    """Lit le .env.local le plus proche en remontant depuis le dossier de l'audit."""
    for parent in [depart, *depart.parents]:
        p = parent / '.env.local'
        if p.is_file():
            out = {}
            for l in p.read_text(encoding='utf-8', errors='ignore').splitlines():
                l = l.strip()
                if l and not l.startswith('#') and '=' in l:
                    k, v = l.split('=', 1)
                    out[k.strip().removeprefix('export ').strip()] = v.strip().strip('"').strip("'")
            return out
    return {}


def locs(xml):
    return [re.sub(r'<[^>]*>', '', m).strip() for m in re.findall(r'<loc>[^<]*</loc>', xml)]


def pages_du_crawl(dossier):
    idx = json.loads((dossier / 'maillage' / 'index.json').read_text(encoding='utf-8'))
    ps = idx if isinstance(idx, list) else idx.get('pages', [])
    return [(p.get('url') or p.get('u')) for p in ps if (p.get('url') or p.get('u'))]


def ignorer_les_releves(dossier):
    """Les relevés bruts pèsent des dizaines de Mo : ils ne se committent pas avec le coffre."""
    g = dossier / '.gitignore'
    if not g.exists():
        g.write_text('# relevés bruts de la collecte (plusieurs dizaines de Mo)\nlh/\npsi/\nmaillage/\ndom/\nhtml/\n'
                     'arachnide/\nregard/captures/\ncrawl-initial.json\nsm.tmp\n', encoding='utf-8')


def releve(hote, dossier):
    dossier.mkdir(parents=True, exist_ok=True)
    ignorer_les_releves(dossier)
    base = 'https://' + hote
    robots = texte(curl('-sL', '-A', UA, '-m', '20', base + '/robots.txt').stdout)
    (dossier / 'robots.txt').write_text(robots, encoding='utf-8')
    sitemaps = [re.sub(r'(?i)^sitemap:\s*', '', l).strip() for l in robots.splitlines()
                if re.match(r'(?i)^sitemap:', l)][:3]
    if not sitemaps:
        sitemaps = [base + '/sitemap.xml', base + '/sitemap_index.xml']
    urls = set()
    for s in sitemaps:
        xml = texte(curl('-sL', '-A', UA, '-m', '30', s).stdout)
        if '<sitemapindex' in xml:
            for enfant in locs(xml):
                urls.update(locs(texte(curl('-sL', '-A', UA, '-m', '30', enfant).stdout)))
        else:
            urls.update(locs(xml))
    urls = sorted(u for u in urls if u)
    (dossier / 'sitemap-urls.txt').write_text('\n'.join(urls) + ('\n' if urls else ''), encoding='utf-8')
    (dossier / 'log.txt').write_text(f"sitemaps: {' '.join(sitemaps)} ; urls: {len(urls)}\n", encoding='utf-8')

    # crawl des liens (skill maillage-systeme), base = accueil pour découvrir aussi les pages hors sitemap
    crawler = ICI.parents[1] / 'maillage-systeme' / 'scripts' / 'crawl_graph.py'
    if not crawler.is_file():
        sys.exit(f'Crawler de liens introuvable : {crawler}')
    with open(dossier / 'log-crawl-graph.txt', 'w', encoding='utf-8') as log:
        subprocess.run([sys.executable, str(crawler), base + '/', '--limit', '400', '--delay', '0.3',
                        '-o', 'maillage'], cwd=dossier, stdout=log, stderr=subprocess.STDOUT)

    # relevé technique : sitemap ∪ pages crawlées (200 au plus)
    s = set(urls)
    try:
        c = set(pages_du_crawl(dossier))
    except Exception as e:  # le crawl a pu échouer : le journal le dit, le relevé continue sur le sitemap
        c = set()
        journal(dossier, 'log.txt', f'index.json: {e}')
    union = sorted(s | c)
    (dossier / 'hors-sitemap.txt').write_text('\n'.join(sorted(c - s)), encoding='utf-8')
    (dossier / 'pages-a-relever.txt').write_text('\n'.join(union[:200]), encoding='utf-8')
    journal(dossier, 'log.txt', f'sitemap {len(s)} crawl {len(c)} union {len(union)} hors-sitemap {len(c - s)}')
    with open(dossier / 'log-crawl-initial.txt', 'w', encoding='utf-8') as log:
        subprocess.run([sys.executable, str(ICI / 'crawl_initial.py'), 'pages-a-relever.txt', 'crawl-initial.json'],
                       cwd=dossier, stderr=log)

    out = []
    for u in (base + '/page-qui-nexiste-pas-12345', base + '/blog/inexistant-999', base + '/xyzabc'):
        r = curl('-sL', '-A', UA, '-m', '20', '-o', NUL, '-w', '%{http_code}|%{url_effective}|%{size_download}', u)
        out.append(u + '|' + texte(r.stdout))
    (dossier / 'soft404.txt').write_text('\n'.join(out) + '\n', encoding='utf-8')
    journal(dossier, 'log.txt', 'FIN')


def www(dossier):
    sm = lignes(dossier / 'sitemap-urls.txt') if (dossier / 'sitemap-urls.txt').is_file() else []
    avec_www = '://www.' in (sm[0] if sm else '')
    c = pages_du_crawl(dossier)

    def canon(u):
        n = norm(u)
        slash = u.endswith('/') or (n.count('/') == 0 and any(x.endswith('/') for x in sm[:3]))
        return ('https://www.' if avec_www else 'https://') + n + ('/' if slash else '')

    smn = {norm(u): u for u in sm}
    cn = {norm(u): u for u in c}
    hors = [canon(cn[n]) for n in cn if n not in smn]
    tout = list(sm) + hors
    avant = (dossier / 'pages-a-relever.txt').read_text(encoding='utf-8') if (dossier / 'pages-a-relever.txt').is_file() else ''
    (dossier / 'hors-sitemap.txt').write_text('\n'.join(sorted(hors)), encoding='utf-8')
    (dossier / 'pages-a-relever.txt').write_text('\n'.join(tout[:200]), encoding='utf-8')
    journal(dossier, 'log.txt', f'CORRIGÉ www : sitemap {len(sm)} crawl {len(cn)} union {len(tout)} '
                                f'hors-sitemap {len(hors)} non-crawlées-du-sitemap {len(set(smn) - set(cn))}')
    print((dossier / 'log.txt').read_text(encoding='utf-8'))
    if '\n'.join(tout[:200]) != avant:
        print('La liste des pages a changé : relancer crawl_initial.py sur pages-a-relever.txt.')


def chrome():
    candidats = [os.environ.get('CHROME_PATH'),
                 '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
                 '/Applications/Chromium.app/Contents/MacOS/Chromium',
                 shutil.which('google-chrome'), shutil.which('google-chrome-stable'),
                 shutil.which('chromium'), shutil.which('chromium-browser'), shutil.which('chrome'),
                 r'C:\Program Files\Google\Chrome\Application\chrome.exe',
                 r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe']
    for c in candidats:
        if c and Path(c).is_file():
            return c
    return None


def psi(u, strategie, cle, sortie):
    url = ('https://www.googleapis.com/pagespeedonline/v5/runPagespeed?url=' + u + '&strategy=' + strategie
           + '&category=performance' + ('&key=' + cle if cle else ''))
    curl('-s', '--max-time', '120', '-o', str(sortie), url)
    return sortie.stat().st_size if sortie.is_file() else 0


def mesures(dossier):
    pages = lignes(dossier / 'pages5.txt')
    (dossier / 'dom').mkdir(exist_ok=True)
    (dossier / 'psi').mkdir(exist_ok=True)
    ignorer_les_releves(dossier)
    cle = os.environ.get('PAGESPEED_API_KEY') or env_local(dossier).get('PAGESPEED_API_KEY', '')
    nav = chrome()
    if not cle:
        journal(dossier, 'log-mesures.txt', 'PAGESPEED_API_KEY absente du .env.local : appels sans clé, refus 429 probable')
    if not nav:
        journal(dossier, 'log-mesures.txt', 'Chrome introuvable (CHROME_PATH) : DOM rendu non relevé')
    langues = []
    for u in pages:
        h = md5(u)
        for l in ('fr-FR', 'en-US'):
            r = curl('-s', '-A', UA, '-H', 'Accept-Language: ' + l, '-o', NUL, '-m', '20',
                     '-w', '%{http_code}|%{redirect_url}', u)
            langues.append(f'{u}|{l}|{texte(r.stdout)}')
        if nav:
            profil = tempfile.mkdtemp(prefix='chrome-dom-')
            try:
                r = subprocess.run([nav, '--headless=new', '--disable-gpu', '--no-sandbox', '--user-data-dir=' + profil,
                                    '--virtual-time-budget=8000', '--dump-dom', u], capture_output=True, timeout=60)
                (dossier / 'dom' / (h + '.html')).write_bytes(r.stdout)
            except subprocess.TimeoutExpired:
                (dossier / 'dom' / (h + '.html')).write_bytes(b'')
            finally:
                shutil.rmtree(profil, ignore_errors=True)
            journal(dossier, 'log-mesures.txt', f"dom {u} {(dossier / 'dom' / (h + '.html')).stat().st_size}")
        for s in ('mobile', 'desktop'):
            taille = psi(u, s, cle, dossier / 'psi' / f'{h}-{s}.json')
            journal(dossier, 'log-mesures.txt', f'psi {s} {u} {taille}')
            time.sleep(2)
    (dossier / 'accept-language.txt').write_text('\n'.join(langues) + '\n', encoding='utf-8')
    journal(dossier, 'log-mesures.txt', 'FIN_RAPIDES')


def psi_retry(dossier):
    cle = os.environ.get('PAGESPEED_API_KEY') or env_local(dossier).get('PAGESPEED_API_KEY', '')
    (dossier / 'psi').mkdir(exist_ok=True)
    for u in lignes(dossier / 'pages5.txt'):
        h = md5(u)
        for s in ('mobile', 'desktop'):
            f = dossier / 'psi' / f'{h}-{s}.json'
            if not f.is_file() or f.stat().st_size < 5000:
                taille = psi(u, s, cle, f)
                journal(dossier, 'log-mesures.txt', f'retry psi {s} {u} {taille}')
                time.sleep(25)
    journal(dossier, 'log-mesures.txt', 'FIN_RETRY')


def lighthouse(dossier):
    if shutil.which('lighthouse'):
        base = [shutil.which('lighthouse')]
    elif shutil.which('npx'):
        base = [shutil.which('npx'), '--yes', 'lighthouse']
    else:
        sys.exit('Lighthouse introuvable : `npm install -g lighthouse` (Node 18+). Mesure non disponible.')
    (dossier / 'lh').mkdir(exist_ok=True)
    ignorer_les_releves(dossier)
    env = dict(os.environ)
    if chrome() and not env.get('CHROME_PATH'):
        env['CHROME_PATH'] = chrome()
    for u in lignes(dossier / 'pages5.txt'):
        sortie = dossier / 'lh' / (md5(u) + '.json')
        with open(dossier / 'lh' / 'stderr.txt', 'a', encoding='utf-8') as err:
            r = subprocess.run([*base, u, '--output=json', '--output-path=' + str(sortie), '--only-categories=performance',
                                '--form-factor=mobile', '--screenEmulation.mobile=true',
                                '--chrome-flags=--headless=new --no-sandbox', '--quiet'], stderr=err, env=env)
        if r.returncode != 0:
            journal(dossier, 'lh/errors.txt', 'FAIL ' + u)
        journal(dossier, 'log-lh.txt', f"lh {u} {sortie.stat().st_size if sortie.is_file() else ''}")
    journal(dossier, 'log-lh.txt', 'FIN_LH')


def main():
    a = sys.argv[1:]
    if len(a) == 3 and a[0] == 'releve':
        releve(a[1], Path(a[2]).resolve())
    elif len(a) == 2 and a[0] in ('www', 'mesures', 'lighthouse', 'psi-retry'):
        d = Path(a[1]).resolve()
        if not d.is_dir():
            sys.exit(f'Dossier introuvable : {d}')
        {'www': www, 'mesures': mesures, 'lighthouse': lighthouse, 'psi-retry': psi_retry}[a[0]](d)
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main()
