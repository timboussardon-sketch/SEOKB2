
def _business_defaut(ici):
    """Module business commun : bibliothèque du coffre (.seokb/base) ou dépôt SEOKB2 (wiki/)."""
    from pathlib import Path as _P
    for parent in _P(ici).resolve().parents:
        for rel in ('.seokb/base/wiki/methodes/opportunites-business', 'wiki/methodes/opportunites-business'):
            if (parent / rel / 'valider.py').is_file():
                return str(parent / rel)
    raise RuntimeError('Module opportunites-business introuvable : définir SEO_BUSINESS_ROOT.')

import re, html, pathlib, sys, importlib
# usage : python3 assemble.py <slug-site> <module-vues> <sortie.html> [--remplace]
# le module de vues expose SITE, DATE, SOUS_TITRE, GSC (bool), V[0..7], V[9] (Stratégie GEO, obligatoire)
# et V[8] (Analyse, mode engagé seulement). Contrat business (05/11/2026, placement du 11/11/2026) :
# BUSINESS_CONTRACT = 'business-v1', BUSINESS_INPUT (chemin du JSON), GEO_CONTRACT = 'geo-business-v1',
# GEO_STATE = 'pending' (audit entrant) | 'complete' (audit engagé).
# --remplace : réassembler un dashboard de travail déjà écrit (jamais un livrable publié).
_ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
_REMPLACE = "--remplace" in sys.argv
if len(_ARGS) < 3:
    raise SystemExit("usage : assemble.py <slug-site> <module-vues> <sortie.html> [--remplace]")
S = pathlib.Path(__file__).parent
sys.path.insert(0, str(S)); sys.path.insert(0, str(pathlib.Path(_ARGS[1]).parent))
VV = importlib.import_module(pathlib.Path(_ARGS[1]).stem)
SITE, DATE, SOUS = VV.SITE, VV.DATE, getattr(VV, "SOUS_TITRE", "")
out = pathlib.Path(_ARGS[2])

_BUSINESS = getattr(VV, "BUSINESS_CONTRACT", None)
_GEO_STATE = getattr(VV, "GEO_STATE", None)
if _GEO_STATE not in (None, "pending", "complete"):
    raise ValueError("GEO_STATE inconnu : 'pending' (audit entrant) ou 'complete' (audit engagé).")
if _GEO_STATE is not None and _BUSINESS is None:
    raise ValueError("GEO_STATE demande le contrat business : BUSINESS_CONTRACT, BUSINESS_INPUT, GEO_CONTRACT.")
_bundle = None
if _BUSINESS is not None:
    if _BUSINESS != "business-v1":
        raise ValueError("Contrat business inconnu.")
    if getattr(VV, "GEO_CONTRACT", None) != "geo-business-v1":
        raise ValueError("Contrat GEO attendu : geo-business-v1.")
    if _GEO_STATE is None:
        raise ValueError("GEO_STATE requis avec le contrat business : 'pending' ou 'complete'.")
    # Shared business module; override is only for staged integration tests.
    import os as _business_os
    from pathlib import Path as _BusinessPath
    _business_root = _BusinessPath(_business_os.environ.get("SEO_BUSINESS_ROOT") or _business_defaut(__file__)).resolve()
    sys.path.insert(0, str(_business_root))
    import integration as _business
    if _BusinessPath(_business.__file__).resolve().parent != _business_root:
        raise RuntimeError("Module business inattendu : " + str(_business.__file__))
    _input = pathlib.Path(VV.BUSINESS_INPUT)
    if not _input.is_absolute():
        _input = pathlib.Path(VV.__file__).resolve().parent / _input
    _bundle = _business.load_bundle(_input)
    _out = out.resolve()
    _manifeste = pathlib.Path(str(_out) + ".business.json")
    if "raw" in _out.parts:
        raise ValueError("Pas de sortie dans raw/.")
    if (_out.exists() or _manifeste.exists()) and not _REMPLACE:
        raise ValueError("Sortie existante : choisir un nouveau chemin (ancien livrable conservé), "
                         "ou --remplace pour réassembler un dashboard de travail, jamais un livrable publié.")

if 9 not in VV.V:
    raise SystemExit("audit incomplet : pas d'onglet Stratégie GEO (V[9]) dans le module de vues. "
                     "Règle de Tim du 26/10/2026 : l'onglet est sur tout audit complet "
                     "(en attente plus citations IA pour un audit entrant, treize parties pour un audit engagé).")

# ── sans Search Console, le dire en clair dans le Résumé (Tim, 29/09/2026) ────
# Un audit mené sans accès à la Search Console est moins précis : l'indexation
# réelle, les recherches, les clics et les conversions ne sont pas observés.
# Le bloc est dans l'assembleur plutôt que dans chaque vues.py, pour qu'il
# descende dans tous les audits au réassemblage. Depuis le 11/11/2026 il se place
# là où le rédacteur met `<!-- sans-gsc -->` (sous le bloc 4 du Résumé) ; sans
# marqueur, en fin de Résumé avec le contrat business, en tête pour les anciens dossiers.
_SANS_GSC = ("""<div class="sansgsc">"""
  """<b>Cet audit est moins précis qu'il pourrait l'être : je n'ai pas eu accès à votre Search Console.</b>"""
  """<p>Sans elle, je ne vois pas l’indexation, ni les recherches sur lesquelles vous apparaissez, """
  """ni les clics, ni les pages qui amènent des clients. Je mesure ce que le site donne à voir, pas ce qu'il obtient.</p>"""
  """<p>Un accès en lecture à la propriété, ou un export sur 3 à 6 mois avec toutes les requêtes et toutes les pages, """
  """fait monter la précision de cet audit et permet de trancher ce qui reste ouvert.</p>"""
  """</div>""")
_MARQUEUR_GSC = "<!-- sans-gsc -->"
if not getattr(VV, "GSC", False):
    if _MARQUEUR_GSC in VV.V[1]:
        VV.V[1] = VV.V[1].replace(_MARQUEUR_GSC, _SANS_GSC, 1)
    elif _BUSINESS is not None:
        VV.V[1] = VV.V[1] + _SANS_GSC
    else:
        VV.V[1] = _SANS_GSC + VV.V[1]
else:
    VV.V[1] = VV.V[1].replace(_MARQUEUR_GSC, "", 1)

# ── placement du contrat business (Tim, 11/11/2026 : le Résumé en quatre blocs reste celui du rédacteur) ──
# contexte et périmètre en fin de Fiche (V[0]) ; contexte et synthèse des opportunités repliés en fin de
# Résumé (V[1]) ; synthèse à la place de <!-- business-opportunities --> dans Mots-clés business (V[7]) ;
# moyens et suivi en tête d'Analyse (V[8]) quand l'onglet existe ; V[9] selon GEO_STATE.
_GEO_ATTENTE = ('<div class="geo-attente"><h2>Stratégie GEO : en attente</h2>'
  '<p>La stratégie GEO complète se construit avec le client, à partir de ses offres validées, '
  'de ses données propriétaires et d’un panel de questions accordé. Elle n’est pas dans cet audit.</p></div>')
if _bundle is not None:
    _CSS = _business.CSS
    _contexte = _business.context(_bundle)
    _synthese = _business.summary(_bundle)
    VV.V[0] = VV.V.get(0, "") + _CSS + _contexte
    VV.V[1] = (VV.V.get(1, "") + _CSS + '<details class="repli"><summary>Dossier business : sources, mesures et décisions proposées</summary>'
               + _contexte + _synthese + '</details>')
    _marqueur_7 = "<!-- business-opportunities -->"
    if _marqueur_7 in VV.V.get(7, ""):
        VV.V[7] = VV.V[7].replace(_marqueur_7, _CSS + _synthese, 1)
    if 8 in VV.V:
        VV.V[8] = _CSS + _business.resources(_bundle) + VV.V[8]
    if _GEO_STATE == "pending":
        VV.V[9] = _CSS + _GEO_ATTENTE + VV.V[9]
    else:
        VV.V[9] = _CSS + _business.validate_geo(VV.V[9], "complete", _bundle)

base = (S / "base-reference.html").read_text(encoding="utf-8")

# ── coque : nom du site, date, onglet 4, chip sources ─────────────────────────
h = base
from cartes import CSS_MINIS
h = h.replace("/* ── avert", CSS_MINIS + "\n.dashwrap ul.rm{margin:0;padding-left:0;list-style:none}\n.dashwrap ul.rm li{margin:0 0 8px}\n.dashwrap ul.rm small{display:block;color:var(--ink-3);font-size:12px}\n@media (max-width:600px){.dashwrap table.rm-table thead{display:none}.dashwrap table.rm-table,.dashwrap table.rm-table tbody,.dashwrap table.rm-table tr,.dashwrap table.rm-table td{display:block;width:100%;box-sizing:border-box}.dashwrap table.rm-table tr{border:1px solid var(--line);border-radius:12px;padding:10px 12px;margin:0 0 14px}.dashwrap table.rm-table td{border:0;padding:6px 0}.dashwrap table.rm-table td::before{content:attr(data-label);display:block;font-size:12px;color:var(--ink-3);margin-bottom:4px}.dashwrap table.rm-table td.num{font-weight:700;font-size:18px}}\n/* ── avert", 1)
h = h.replace("/* ── avert", ".dashwrap .profil .av.score{background:none;color:var(--c-top);font-size:56px;font-weight:700;letter-spacing:-.04em;width:auto;height:auto;border-radius:0;position:relative}\n.dashwrap .profil .av.score .aide{position:absolute;right:-22px;top:6px}\n/* ── avert", 1)
h = h.replace("/* ── avert", ".dashwrap details.repli{margin-top:28px;border:1px solid var(--line);border-radius:var(--r-md);padding:14px 18px;background:var(--paper)}\n.dashwrap details.repli summary{cursor:pointer;font-weight:600;color:var(--c-top);font-size:14.5px}\n.dashwrap details.repli[open] summary{margin-bottom:8px}\n.dashwrap .geo-attente{margin:0 0 26px;padding:18px 20px;border-radius:16px;border:1px solid #e3e9ff;background:#f7f9ff}\n.dashwrap .geo-attente h2{margin:0 0 8px;font-size:17px}\n.dashwrap .geo-attente p{margin:0;font-size:13.5px;line-height:1.65;color:var(--ink-2)}\n/* ── avert", 1)
h = h.replace("/* ── avert", """
/* ── retouche visuelle 28/09 : cartes sans soulignement, chiffres en gros, légendes courtes ── */
.dashwrap a.card,.dashwrap a.card *{text-decoration:none!important}
.dashwrap a.card{color:var(--ink)}
.dashwrap .card{border-radius:20px;border-color:#e6e8ee;box-shadow:0 1px 2px rgba(17,24,39,.03),0 14px 36px -26px rgba(33,55,157,.22)}
.dashwrap a.card:hover{border-color:#cdd8f8;box-shadow:0 18px 40px -22px rgba(33,55,157,.28)}
.dashwrap .kpi{min-height:186px;padding:22px 22px 20px}
.dashwrap .kpi .t{font-size:14px;font-weight:600;color:var(--ink);letter-spacing:-.01em;padding-right:52px;line-height:1.35}
.dashwrap .kpi .n{font-size:44px;margin-top:18px;letter-spacing:-.035em}
.dashwrap .kpi .n .aide{margin-left:8px;vertical-align:middle;position:relative;top:-14px}
.dashwrap .kpi .l{font-size:13.5px;color:var(--ink-2);margin-top:8px;font-weight:500}
.dashwrap .kpi .src{font-family:var(--sans);font-size:12.5px;color:var(--ink-3);margin-top:10px;line-height:1.5;letter-spacing:0}
.dashwrap .kpi .ico-rond{top:20px;right:20px;width:36px;height:36px;border-radius:12px}
.dashwrap .profil .card-head{width:100%;justify-content:center}
.dashwrap .profil .ring{margin-top:16px}
.dashwrap .profil .av.score{font-size:52px}
.dashwrap .profil b{font-size:21px;letter-spacing:-.02em}
.dashwrap .profil .role{font-size:12.5px;line-height:1.45;max-width:26ch}
.dashwrap .chips{gap:6px;margin-top:18px}
.dashwrap .chip{font-size:12px;padding:5px 11px;background:#fff;border-color:#e6e8ee;color:var(--ink-2);box-shadow:0 1px 2px rgba(17,24,39,.03)}
.dashwrap .chip b{color:var(--ink);font-weight:600;margin-right:2px}
.dashwrap .chip i{width:7px;height:7px}
.dashwrap .sources{padding:20px 22px;background:#f7f9ff;border-color:#e3e9ff}
.dashwrap .sources b{font-size:14px}
.dashwrap .sources span{font-size:12.5px;line-height:1.5}
.dashwrap .card-head h3{font-size:15.5px}
.dashwrap .card > .card-head + .note,.dashwrap .card .note{font-size:13.5px;line-height:1.6}
.dashwrap .barres .jauge i{background:linear-gradient(90deg,var(--c-top),var(--c-bottom))}
.dashwrap .barres .n{color:var(--ink);font-weight:600}
.dashwrap table{font-size:13.5px}
.dashwrap thead th{background:#f6f7fb}
.dashwrap .rangee > .col{align-content:start}
.dashwrap .sources{align-self:start}
.dashwrap .profil .chips{flex-direction:column;align-items:stretch;gap:8px;width:100%}
.dashwrap .profil .chip{display:flex;align-items:flex-start;justify-content:flex-start;gap:10px;text-align:left;border-radius:12px;padding:9px 12px;line-height:1.4}
.dashwrap .profil .chip i{margin-top:5px;flex:none}
.dashwrap .profil .chip span{min-width:0}
/* ── avert""", 1)
h = h.replace("<title>Audit fusionn.co</title>", f"<title>Audit {SITE}</title>")
h = h.replace('<span class="fs-site-avatar">f</span><div class="fs-site-identity"><small>Site audité</small><strong>fusionn.co</strong></div>',
              f'<span class="fs-site-avatar">{SITE[0]}</span><div class="fs-site-identity"><small>Site audité</small><strong>{SITE}</strong></div>')
h = h.replace("<span>Structure des titres</span>", "<span>Contenu et pertinence</span>").replace("<span>Maillage interne</span>", "<span>Liens internes</span>")
h = h.replace('<strong>Audit du 26/09/2026 · Claude</strong><small>fusionn.co</small>', f'<strong>Audit du {DATE} · Claude</strong><small>{SITE}{SOUS}</small>')
h = h.replace('<span class="kchat-project-name" title="fusionn.co">fusionn.co</span>', f'<span class="kchat-project-name">{SITE}</span>')  # sans title : la coque met cursor:help sur [title], un « ? » au survol du nom
if not getattr(VV, "GSC", False):
    h = h.replace('<div class="kchat-sources" title="Search Console vérifiée, 6 mois de données"><span>Avec Search Console</span></div>', '<div class="kchat-sources" title="Aucun accès à la Search Console : je ne vois ni l’indexation, ni les recherches, ni les clics"><span>Sans Search Console</span></div>')
    # sans Search Console, l'indexation réelle n'est pas observée : l'onglet mesure l'indexabilité
    h = h.replace('<span>Indexation</span><i class="num">2</i>', '<span>Indexabilité</span><i class="num">2</i>')
    h = h.replace("/* ── avert", """.dashwrap .sansgsc{margin:0 0 30px;padding:18px 20px;border-radius:16px;border:1px solid #e3e9ff;background:#f7f9ff}
.dashwrap .sansgsc b{display:block;font-size:14.5px;line-height:1.5;color:var(--c-top);margin-bottom:10px}
.dashwrap .sansgsc p{margin-top:12px!important;font-size:13.5px;line-height:1.65;color:var(--ink-2)}
/* ── avert""", 1)


def view(n, inner):
    """remplace le contenu d'une vue data-view=n en gardant l'enveloppe kchat-msg/dashwrap ou markdown"""
    global h
    pat = re.compile(r'(<div class="kchat-msg(?: home on)?" data-view="%d"><div class="(?:markdown|dashwrap)">)(.*?)(</div></div>\n\n<!-- ═══|</div></div>\n\n\n        </div>)' % n, re.S)
    m = pat.search(h); assert m, n
    h = h[:m.start(2)] + inner + h[m.end(2):]


for n in range(8):
    view(n, VV.V[n])

# ── onglet « Analyse » (Tim, 21/10/2026) : page de suivi consultant, réservé aux clients engagés depuis le 11/11/2026
# (references/analyse-suivi.md). Le module le porte en V[8] ; le bouton s'affiche juste sous Résumé, et les numéros
# visibles des onglets suivants décalent d'un cran (2 → 3 … 7 → 8). data-view garde ses valeurs : les vues.py existants ne bougent pas.
if 8 in VV.V:
    for k in range(7, 1, -1):
        h = re.sub(r'(<button class="fs-nav-item" data-view="%d">.*?<i class="num">)%d(</i>)' % (k, k), lambda m, k=k: m[1] + str(k + 1) + m[2], h, count=1, flags=re.S)
    _btn8 = ('\n        <button class="fs-nav-item" data-view="8"><span class="ico-rond"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
             '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/></svg></span><span>Analyse</span><i class="num">2</i></button>')
    h = re.sub(r'(<button class="fs-nav-item[^"]*" data-view="1".*?</button>)', lambda m: m[1] + _btn8, h, count=1, flags=re.S)
    m7 = re.search(r'<div class="kchat-msg" data-view="7"><div class="dashwrap">.*?</div></div>\n', h, re.S)
    assert m7, "vue 7 introuvable"
    h = h[:m7.end()] + '\n<!-- ═══ ANALYSE (V[8]) ═══ -->\n<div class="kchat-msg" data-view="8"><div class="dashwrap">' + VV.V[8] + '</div></div>\n' + h[m7.end():]

# ── onglet « Stratégie GEO » (Tim, 26/10/2026 : « mets stratégie GEO dans un onglet de chaque audit complet, c'est une règle ») ──
# Deux niveaux depuis le 11/11/2026 (references/livrables.md § 11) : audit entrant, GEO_STATE 'pending', en-tête fixe
# puis citations IA ; audit engagé, GEO_STATE 'complete', les treize parties du contrat (integration.validate_geo).
# Anciens dossiers sans contrat : les quatorze parties du skill strategie-geo (section 22), dans l'ordre.
GEO_PARTIES = ["Synthèse exécutive", "Cartographie des offres", "Mots-clés business", "Groupes de visibilité",
               "Micro-intentions", "Questions IA", "Cartographie des URLs", "Matrice des preuves",
               "Plan d'optimisation", "Distribution externe", "Dashboard", "Roadmap 90 jours",
               "Décisions à prendre", "Prochaines actions"]
if _bundle is None:
    _txt9 = html.unescape(re.sub(r'<[^>]+>', ' ', VV.V[9])).replace('’', "'")
    _pos, _manque = 0, []
    for _p in GEO_PARTIES:
        _i = _txt9.find(_p, _pos)
        if _i < 0:
            _manque.append(_p)
        else:
            _pos = _i + len(_p)
    if _manque:
        raise SystemExit("onglet Stratégie GEO non conforme au skill strategie-geo (section 22) : parties absentes ou hors ordre : " + ", ".join(_manque))
_n9 = 9 if 8 in VV.V else 8
_btn9 = ('\n        <button class="fs-nav-item" data-view="9"><span class="ico-rond"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
         '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.6 3.8 5.6 3.8 9s-1.3 6.4-3.8 9c-2.5-2.6-3.8-5.6-3.8-9s1.3-6.4 3.8-9z"/></svg></span>'
         '<span>Stratégie GEO</span><i class="num">%d</i></button>') % _n9
h = re.sub(r'(<button class="fs-nav-item" data-view="7">.*?</button>)', lambda m: m[1] + _btn9, h, count=1, flags=re.S)
m7 = re.search(r'<div class="kchat-msg" data-view="7"><div class="dashwrap">.*?</div></div>\n', h, re.S)
assert m7, "vue 7 introuvable"
h = h[:m7.end()] + '\n<!-- ═══ STRATÉGIE GEO (V[9]) ═══ -->\n<div class="kchat-msg" data-view="9"><div class="dashwrap">' + VV.V[9] + '</div></div>\n' + h[m7.end():]

# ── pied de barre latérale : une seule ligne, bouton Système SEO (organikk.co/systeme-seo/) + X + Substack (Tim, 06/10/2026 ; avant : Call vers Cal.com)
_PIED = ('<div class="fs-contact">'
  '<a class="rdv" href="https://organikk.co/systeme-seo/" target="_blank" rel="noreferrer">'
  '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3 3 8l9 5 9-5-9-5z"/><path d="m3 13 9 5 9-5"/><path d="m3 17.5 9 5 9-5"/></svg>'
  '<span><b>Système SEO</b></span></a>'
  '<a class="ic" href="https://x.com/Timseo_" target="_blank" rel="noreferrer" aria-label="X"><svg viewBox="0 0 24 24" width="15" height="15" fill="currentColor" aria-hidden="true"><path d="M18.24 2.25h3.31l-7.23 8.26 8.5 11.24h-6.66l-5.22-6.82-5.97 6.82H1.66l7.73-8.83L1.24 2.25h6.83l4.71 6.23 5.46-6.23zm-1.16 17.52h1.83L7.08 4.13H5.11l11.97 15.64z"/></svg></a>'
  '<a class="ic" href="https://algorithme.substack.com/" target="_blank" rel="noreferrer" aria-label="Substack"><svg viewBox="0 0 24 24" width="15" height="15" fill="currentColor" aria-hidden="true"><path d="M22.54 8.24H1.46V5.41h21.08v2.83zM1.46 10.81V24L12 18.11 22.54 24V10.81H1.46zM22.54 0H1.46v2.83h21.08V0z"/></svg></a>'
  '</div>')
h = re.sub(r'<div class="fs-suite">.*?</ul>', _PIED, h, count=1, flags=re.S)
# règle de Tim du 06/10/2026, « pour les prochains toujours le bouton Système SEO, toujours » : jamais de Call ni de Cal.com
# le contrôle porte sur les liens (href), pas sur le texte : l'onglet 8 peut citer en clair le lien Cal.com cassé d'un site audité
assert 'href="https://organikk.co/systeme-seo/"' in h and not re.search(r'href="[^"]*cal\.com', h, re.I), "pied de barre : bouton Système SEO manquant ou lien Cal.com présent"
h = h.replace("/* ── avert", """.fs-contact{display:flex;align-items:stretch;gap:8px;padding:0 0 14px}
.fs-contact a{cursor:pointer;position:relative;isolation:isolate;display:inline-flex;align-items:center;justify-content:center;border-radius:12px;background:#fff;border:1px solid rgba(47,79,224,.18);color:#2f4fe0;text-decoration:none;box-shadow:0 1px 2px -1px rgba(27,62,143,.1);transition:transform .22s cubic-bezier(.2,0,0,1),color .22s,border-color .22s,box-shadow .22s}
.fs-contact a::before{content:"";position:absolute;inset:0;z-index:-1;border-radius:inherit;background:linear-gradient(135deg,#2f4fe0 0%,#4f78ff 55%,#7fa0ff 100%);opacity:0;transition:opacity .22s cubic-bezier(.2,0,0,1)}
.fs-contact a:hover,.fs-contact a:focus-visible{color:#fff;border-color:transparent;box-shadow:0 14px 26px -14px rgba(47,79,224,.55)}
.fs-contact a:hover::before,.fs-contact a:focus-visible::before{opacity:1}
.fs-contact .rdv{flex:1;min-width:0;justify-content:flex-start;gap:9px;padding:9px 11px;font-size:11.5px;font-weight:500;line-height:1.3;text-align:left}
.fs-contact .rdv svg{flex:none}
.fs-contact .rdv span{display:flex;flex-direction:column;min-width:0}
.fs-contact .rdv b{font-weight:600;font-size:12px;white-space:nowrap}
.fs-contact .rdv small{font-size:10px;color:#6b7280;line-height:1.25}
.fs-contact .rdv:hover small{color:rgba(255,255,255,.85)}
.fs-contact .ic{width:38px;flex:none}
.fs-contact svg{display:block}
/* ── avert""", 1)

out.write_text(h, encoding="utf-8")
if _bundle is not None:
    if _REMPLACE and _manifeste.exists():
        _manifeste.unlink()  # le manifeste suit le dashboard de travail réassemblé
    _business.record_execution(_bundle, __file__, out, [VV.__file__, S / "cartes.py", S / "base-reference.html"])
print("écrit", out, len(h), "octets")
