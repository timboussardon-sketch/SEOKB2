"""Génère data/opportunites-business.json (contrat 0.1.0) à partir d'un relevé public.

Mode « données publiques » : un audit entrant gratuit (formulaire organikk.co/audit) n'a
ni offre confirmée, ni conversion, ni capacité, ni CRM. Le dossier produit porte ce que
l'audit sait lire sur le site et dans Google, rien de plus :

  - offres lues sur le site        → offers (status hypothesis, source = page lue)
  - pays, langues, segments        → scopes (un seul périmètre, scope-public)
  - volumes Keyword Planner        → metrics search_volume (estimated) + needs measured_search
  - requêtes sans volume           → metrics unavailable (null) + needs hypothesis
  - SERP relevées                  → actors serp_competitor / client + groups serp_overlap
  - angles business                → opportunities (investigate, ou retain si trois portes
                                     démontrées par des sources) + actions proposées
  - déclaration du formulaire      → source client_statement (offre désignée → observed)

Jamais : scénario économique, agrégat, panel, taux, coût, capacité, date, approbation.
Méthode : .seokb/base/wiki/methodes/opportunites-business.md (methode.md) et schema.json.

Usage :
  python3 -B business_public.py RELEVE.json --output DOSSIER/data/opportunites-business.json

Sans --output, le dossier est imprimé sur stdout. Le fichier de sortie n'est jamais écrasé
et rien n'est écrit dans raw/ (common.write_output). Le dossier est validé par valider.py
avant écriture.

FORMAT DU RELEVÉ (releve-business.json ; exemple complet : releve-business.exemple.json)
Les clés commençant par « _ » sont ignorées (commentaires). Dates au format AAAA-MM-JJ.
Identifiants : ^[a-z][a-z0-9-]*$ (imposé par le schéma, repris tels quels).

{
  "test": false,                       // true = jeu fictif → dataset_kind synthetic_test
  "site": "exemple.fr",                // hôte audité (www. et schéma retirés)
  "date_collecte": "2026-11-11",       // date de lecture des pages
  "projet": "audit-exemple-2026-11-11",
  "declare_par_le_client": {           // facultatif : les deux questions du formulaire
    "offre": "texte libre ou null", "offre_id": "o1 ou null", "type_de_demande": "texte ou null",
    "date": "2026-11-11 ou null", "origine": "Formulaire organikk.co/audit ou null"
  },
  "offres": [{"id": "o1", "nom": "…", "url": "https://…", "promesse": "extrait mot pour mot",
              "prix_affiche": null, "conversion_proposee": "formulaire de devis ou null"}],
  "marches": {"pays": ["FR"], "langues": ["fr"], "segments": ["…"],
              "source_url": "https://… ou null", "extrait": "extrait mot pour mot ou null"},
  "recherches": [{"id": "r1", "requete": "…", "volume_mensuel": 390, "source_id": "s-planner",
                  "date": "2026-11-11", "periode_moyenne": null | {"debut": "…", "fin": "…"},
                  "offre_id": "o1 ou null", "statut": "estimated", "localisateur": "… ou null",
                  "motif_absence": "… si volume null", "cle_comptage": "… ou null"}],
  "serp": [{"id": "serp-r1", "recherche_id": "r1", "source_id": "s-serp", "date": "…",
            "moteur": "google", "pays": "FR", "langue": "fr", "appareil": "desktop", "profondeur": 10,
            "resultats": [{"position": 1, "domaine": "… ou null", "url": "https://…", "titre": "…"}],
            "site_audite_position": null, "apercu_ia": false}],
  "angles": [{"id": "a1", "titre": "Segment : proposition", "offre_id": "o1", "segment": "…",
              "preuves": [{"url": "https://…", "extrait": "mot pour mot"}], "manque": "…",
              "action": {"type": "nouvelle_page|page_existante|preuve|conversion|distribution|offre|investigation|technique|suivi_commercial",
                         "titre": "…", "url": null},
              "pages_a_relier": ["https://…"], "recherche_ids": ["r1"], "mots_cles_hypothese": ["…"],
              "rang": 1, "raison_du_rang": "…",
              "portes": {                       // facultatif : une porte n'est « satisfied » que démontrée
                "intention_business": {"justification": "…", "sources": ["s-serp", "serp-r1", "https://…"]},
                "opportunite_demontree": {"justification": "…", "sources": ["…"]},
                "offre": {"justification": "…", "sources": ["…"]}
              }}],
  "sources": [{"id": "s-planner", "type": "keyword_planner|serp|page_site|declaration_client",
               "chemin_ou_url": "…", "date_collecte": "…", "date_document": null,
               "localisateur": "… ou null", "limites": ["…"]}]
}

Les pages citées (offres, preuves, marchés) deviennent des sources public_page créées
automatiquement, une par URL, sauf si une source page_site du relevé porte la même URL.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys
import unicodedata
from pathlib import Path
from urllib.parse import urldefrag, urlsplit

def _business_defaut(ici):
    """Module business commun : bibliothèque du coffre (.seokb/base) ou dépôt SEOKB2 (wiki/)."""
    for parent in Path(ici).resolve().parents:
        for rel in ('.seokb/base/wiki/methodes/opportunites-business', 'wiki/methodes/opportunites-business'):
            if (parent / rel / 'valider.py').is_file():
                return str(parent / rel)
    raise RuntimeError('Module opportunites-business introuvable : définir SEO_BUSINESS_ROOT.')


BUSINESS_ROOT = Path(os.environ.get('SEO_BUSINESS_ROOT') or _business_defaut(__file__)).resolve()
sys.path.insert(0, str(BUSINESS_ROOT))
from common import dump, write_output  # noqa: E402  (lecture seule du module commun)
from valider import validate  # noqa: E402

SCOPE = 'scope-public'
ID_PATTERN = re.compile(r'^[a-z][a-z0-9-]*$')
# schema.json $defs/source.kind : public_page, search_export, serp, client_statement.
SOURCE_KIND = {'keyword_planner': 'search_export', 'serp': 'serp', 'page_site': 'public_page',
               'declaration_client': 'client_statement'}
# schema.json $defs/action.kind ; methode.md ligne 68 (page existante, nouvelle page, preuve…).
ACTION_KIND = {'nouvelle_page': 'new_page', 'page_existante': 'existing_page', 'preuve': 'proof',
               'conversion': 'conversion', 'distribution': 'distribution', 'offre': 'offer',
               'investigation': 'investigation', 'technique': 'technical', 'suivi_commercial': 'sales_followup'}
GATE_KEY = {'offre': 'offer', 'intention_business': 'business_intent', 'opportunite_demontree': 'demonstrated_opportunity'}
# Limites structurelles de chaque type de source (methode.md ligne 37 : chaque source a ses limites).
SOURCE_LIMITS = {
    'keyword_planner': 'Volumes mensuels : estimations Keyword Planner arrondies par Google ; aucune donnée de clics ni de conversion.',
    'serp': 'Google France lu à une date donnée (lecture depuis la France) ; l’ordre peut différer selon le lieu, l’appareil et la personnalisation.',
    'page_site': 'Page publique lue à la date de collecte ; contenu susceptible de changer ; aucune donnée de conversion.',
    'declaration_client': 'Déclaration libre du formulaire d’audit, non vérifiée ; n’indique ni volume ni conversion.',
}
SOURCE_LOCATOR = {'keyword_planner': 'Export entier : colonne volume mensuel par requête exacte',
                  'serp': 'Relevé entier : requête, position, URL, titre',
                  'page_site': 'Page entière', 'declaration_client': 'Champs facultatifs du formulaire'}


def proposed():
    # methode.md ligne 153 : le statut approved seul est refusé ; ce générateur ne signe rien.
    return {'status': 'proposed', 'reviewer': None, 'date': None, 'message': None, 'content_sha256': None}


def slug(text):
    text = unicodedata.normalize('NFKD', str(text)).encode('ascii', 'ignore').decode()
    text = re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-')
    return text or 'vide'


def host(value):
    value = str(value).strip().lower()
    if '://' in value:
        value = urlsplit(value).netloc
    value = value.split('/')[0].split(':')[0]
    return value[4:] if value.startswith('www.') else value


def is_url(value):
    parts = urlsplit(str(value))
    return parts.scheme in ('http', 'https') and bool(parts.netloc)


def is_date(value):
    try:
        dt.date.fromisoformat(value)
        return True
    except (TypeError, ValueError):
        return False


def strip_comments(value):
    if isinstance(value, dict):
        return {k: strip_comments(v) for k, v in value.items() if not str(k).startswith('_')}
    if isinstance(value, list):
        return [strip_comments(v) for v in value]
    return value


def load_releve(path):
    def reject(value):
        raise ValueError('Valeur JSON non finie : ' + value)

    def unique(pairs):
        out = {}
        for key, value in pairs:
            if key in out:
                raise ValueError('Clé JSON dupliquée : ' + key)
            out[key] = value
        return out
    return strip_comments(json.loads(Path(path).read_text(encoding='utf-8'), parse_constant=reject, object_pairs_hook=unique))


def number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def as_list(value):
    if value is None:
        return []
    return [value] if isinstance(value, str) else list(value)


# ---------------------------------------------------------------- relecture du relevé

def check(releve):
    errors = []
    err = errors.append

    def ident(value, where):
        if not isinstance(value, str) or not ID_PATTERN.match(value):
            err(where + ' : identifiant invalide (attendu ^[a-z][a-z0-9-]*$) : ' + repr(value))

    def text(value, where):
        if not isinstance(value, str) or not value.strip():
            err(where + ' : texte requis')

    def date(value, where):
        if not is_date(value):
            err(where + ' : date AAAA-MM-JJ requise : ' + repr(value))

    def url(value, where):
        if not isinstance(value, str) or not is_url(value):
            err(where + ' : URL http(s) requise : ' + repr(value))

    def unique_ids(items, where):
        seen = set()
        for item in items:
            if isinstance(item, dict) and item.get('id') in seen:
                err(where + ' : identifiant dupliqué : ' + str(item.get('id')))
            if isinstance(item, dict):
                seen.add(item.get('id'))

    if not isinstance(releve, dict):
        return ['Le relevé doit être un objet JSON.']
    for key in ('site', 'date_collecte', 'projet', 'offres', 'marches'):
        if key not in releve:
            err('Clé obligatoire absente : ' + key)
    if errors:
        return errors
    text(releve['site'], 'site')
    date(releve['date_collecte'], 'date_collecte')
    ident(releve['projet'], 'projet')
    if 'test' in releve and not isinstance(releve['test'], bool):
        err('test : booléen attendu')

    sources = releve.get('sources') or []
    if not isinstance(sources, list):
        err('sources : liste attendue'); sources = []
    unique_ids(sources, 'sources')
    source_types = {}
    for i, s in enumerate(sources):
        where = 'sources[' + str(i) + ']'
        if not isinstance(s, dict):
            err(where + ' : objet attendu'); continue
        ident(s.get('id'), where + '.id')
        if s.get('type') not in SOURCE_KIND:
            err(where + '.type : attendu ' + '|'.join(SOURCE_KIND))
        text(s.get('chemin_ou_url'), where + '.chemin_ou_url')
        date(s.get('date_collecte'), where + '.date_collecte')
        if s.get('date_document') is not None:
            date(s.get('date_document'), where + '.date_document')
        for lim in as_list(s.get('limites')):
            text(lim, where + '.limites')
        source_types[s.get('id')] = s.get('type')

    offres = releve['offres']
    if not isinstance(offres, list) or not offres:
        err('offres : au moins une offre lue sur le site'); offres = []
    unique_ids(offres, 'offres')
    offer_ids = set()
    for i, o in enumerate(offres):
        where = 'offres[' + str(i) + ']'
        if not isinstance(o, dict):
            err(where + ' : objet attendu'); continue
        ident(o.get('id'), where + '.id'); offer_ids.add(o.get('id'))
        text(o.get('nom'), where + '.nom'); url(o.get('url'), where + '.url')
        text(o.get('promesse'), where + '.promesse (extrait mot pour mot de la page)')
        if o.get('prix_affiche') is not None and not isinstance(o['prix_affiche'], (str, int, float)):
            err(where + '.prix_affiche : texte, nombre ou null')
        if o.get('conversion_proposee') is not None:
            text(o['conversion_proposee'], where + '.conversion_proposee')

    m = releve['marches']
    if not isinstance(m, dict):
        err('marches : objet attendu'); m = {}
    for key in ('pays', 'langues', 'segments'):
        values = m.get(key)
        if not isinstance(values, list) or not values or not all(isinstance(v, str) and v.strip() for v in values):
            err('marches.' + key + ' : liste non vide de textes lus sur le site')
    if m.get('source_url') is not None:
        url(m['source_url'], 'marches.source_url')
    if m.get('extrait') is not None:
        text(m['extrait'], 'marches.extrait')

    decl = releve.get('declare_par_le_client') or {}
    if not isinstance(decl, dict):
        err('declare_par_le_client : objet attendu'); decl = {}
    for key in ('offre', 'type_de_demande', 'origine'):
        if decl.get(key) is not None:
            text(decl[key], 'declare_par_le_client.' + key)
    if decl.get('offre_id') is not None and decl['offre_id'] not in offer_ids:
        err('declare_par_le_client.offre_id : offre inconnue : ' + str(decl['offre_id']))
    if decl.get('offre_id') is not None and decl.get('offre') is None:
        err('declare_par_le_client.offre_id : le texte déclaré par le client (offre) est requis pour rapprocher une offre')
    if decl.get('date') is not None:
        date(decl['date'], 'declare_par_le_client.date')

    recherches = releve.get('recherches') or []
    if not isinstance(recherches, list):
        err('recherches : liste attendue'); recherches = []
    unique_ids(recherches, 'recherches')
    recherche_ids = set()
    for i, r in enumerate(recherches):
        where = 'recherches[' + str(i) + ']'
        if not isinstance(r, dict):
            err(where + ' : objet attendu'); continue
        ident(r.get('id'), where + '.id'); recherche_ids.add(r.get('id'))
        text(r.get('requete'), where + '.requete')
        vol = r.get('volume_mensuel')
        if vol is not None and (number(vol) is None or number(vol) < 0):
            err(where + '.volume_mensuel : nombre ≥ 0 ou null (jamais zéro à la place d’une inconnue)')
        if source_types.get(r.get('source_id')) != 'keyword_planner':
            err(where + '.source_id : source de type keyword_planner requise : ' + str(r.get('source_id')))
        date(r.get('date'), where + '.date')
        pm = r.get('periode_moyenne')
        if pm is not None:
            if not isinstance(pm, dict) or not is_date(pm.get('debut')) or not is_date(pm.get('fin')) or pm['fin'] < pm['debut']:
                err(where + '.periode_moyenne : {debut, fin} en dates ordonnées, ou null')
        if r.get('offre_id') is not None and r['offre_id'] not in offer_ids:
            err(where + '.offre_id : offre inconnue : ' + str(r['offre_id']))
        if r.get('statut', 'estimated') not in ('estimated', 'observed'):
            err(where + '.statut : estimated (défaut, estimation fournisseur) ou observed')
        for key in ('localisateur', 'motif_absence', 'cle_comptage'):
            if r.get(key) is not None:
                text(r[key], where + '.' + key)

    serps = releve.get('serp') or []
    if not isinstance(serps, list):
        err('serp : liste attendue'); serps = []
    unique_ids(serps, 'serp')
    serp_ids = set()
    site = host(releve['site']) if isinstance(releve['site'], str) else ''
    for i, s in enumerate(serps):
        where = 'serp[' + str(i) + ']'
        if not isinstance(s, dict):
            err(where + ' : objet attendu'); continue
        ident(s.get('id'), where + '.id'); serp_ids.add(s.get('id'))
        if s.get('recherche_id') not in recherche_ids:
            err(where + '.recherche_id : recherche inconnue : ' + str(s.get('recherche_id')))
        if source_types.get(s.get('source_id')) != 'serp':
            err(where + '.source_id : source de type serp requise : ' + str(s.get('source_id')))
        date(s.get('date'), where + '.date')
        for key in ('moteur', 'pays', 'langue', 'appareil'):
            text(s.get(key), where + '.' + key)
        depth = s.get('profondeur')
        if not isinstance(depth, int) or isinstance(depth, bool) or depth < 1:
            err(where + '.profondeur : entier ≥ 1 (nombre de résultats contrôlés)')
        results = s.get('resultats')
        if not isinstance(results, list) or not results:
            err(where + '.resultats : liste non vide'); results = []
        positions, urls = set(), set()
        for j, res in enumerate(results):
            rw = where + '.resultats[' + str(j) + ']'
            if not isinstance(res, dict):
                err(rw + ' : objet attendu'); continue
            pos = res.get('position')
            if not isinstance(pos, int) or isinstance(pos, bool) or pos < 1 or pos in positions:
                err(rw + '.position : entier ≥ 1, unique dans la SERP')
            positions.add(pos)
            url(res.get('url'), rw + '.url')
            if isinstance(res.get('url'), str):
                clean = urldefrag(res['url'])[0]
                if clean in urls:
                    err(rw + '.url : URL dupliquée dans la SERP')
                urls.add(clean)
            if res.get('domaine') is not None:
                text(res['domaine'], rw + '.domaine')
                if isinstance(res.get('url'), str) and is_url(res['url']) and isinstance(res['domaine'], str) and host(res['domaine']) != host(res['url']):
                    err(rw + '.domaine : ne correspond pas à l’hôte de l’URL (' + host(res['url']) + ')')
            if res.get('titre') is not None:
                text(res['titre'], rw + '.titre')
        if isinstance(depth, int) and len(results) > depth:
            err(where + ' : plus de résultats que la profondeur déclarée')
        sap = s.get('site_audite_position')
        if sap is not None:
            if not isinstance(sap, int) or isinstance(sap, bool):
                err(where + '.site_audite_position : entier ou null')
            elif not any(isinstance(res, dict) and res.get('position') == sap and host(res.get('domaine') or res.get('url') or '') == site for res in results):
                err(where + '.site_audite_position : aucun résultat du site audité à cette position')
        if s.get('apercu_ia') is not None and not isinstance(s['apercu_ia'], bool):
            err(where + '.apercu_ia : booléen ou null')

    angles = releve.get('angles') or []
    if not isinstance(angles, list):
        err('angles : liste attendue'); angles = []
    unique_ids(angles, 'angles')
    ranks = set()
    for i, a in enumerate(angles):
        where = 'angles[' + str(i) + ']'
        if not isinstance(a, dict):
            err(where + ' : objet attendu'); continue
        ident(a.get('id'), where + '.id'); text(a.get('titre'), where + '.titre')
        if a.get('offre_id') not in offer_ids:
            err(where + '.offre_id : offre inconnue : ' + str(a.get('offre_id')))
        if a.get('segment') is not None:
            text(a['segment'], where + '.segment')
        preuves = a.get('preuves')
        if not isinstance(preuves, list) or not preuves:
            err(where + '.preuves : au moins une preuve {url, extrait} lue sur le site'); preuves = []
        for j, p in enumerate(preuves):
            if not isinstance(p, dict):
                err(where + '.preuves[' + str(j) + '] : objet attendu'); continue
            url(p.get('url'), where + '.preuves[' + str(j) + '].url')
            text(p.get('extrait'), where + '.preuves[' + str(j) + '].extrait (mot pour mot)')
        text(a.get('manque'), where + '.manque')
        action = a.get('action')
        if not isinstance(action, dict):
            err(where + '.action : objet {type, titre, url}'); action = {}
        if action.get('type') not in ACTION_KIND:
            err(where + '.action.type : attendu ' + '|'.join(ACTION_KIND))
        text(action.get('titre'), where + '.action.titre')
        if action.get('url') is not None:
            url(action['url'], where + '.action.url')
        for j, u in enumerate(a.get('pages_a_relier') or []):
            url(u, where + '.pages_a_relier[' + str(j) + ']')
        rids = a.get('recherche_ids') or []
        mots = a.get('mots_cles_hypothese') or []
        for rid in rids:
            if rid not in recherche_ids:
                err(where + '.recherche_ids : recherche inconnue : ' + str(rid))
        for mot in mots:
            text(mot, where + '.mots_cles_hypothese')
        if not rids and not mots:
            err(where + ' : au moins une recherche mesurée ou un mot-clé en hypothèse (schema : opportunity.need_ids minItems 1)')
        rang = a.get('rang')
        if not isinstance(rang, int) or isinstance(rang, bool) or rang < 1 or rang in ranks:
            err(where + '.rang : entier ≥ 1, unique entre les angles')
        ranks.add(rang)
        text(a.get('raison_du_rang'), where + '.raison_du_rang')
        portes = a.get('portes') or {}
        if not isinstance(portes, dict):
            err(where + '.portes : objet attendu'); portes = {}
        for key, porte in portes.items():
            pw = where + '.portes.' + str(key)
            if key not in GATE_KEY:
                err(pw + ' : attendu ' + '|'.join(GATE_KEY)); continue
            if not isinstance(porte, dict):
                err(pw + ' : objet {justification, sources}'); continue
            text(porte.get('justification'), pw + '.justification')
            refs = porte.get('sources')
            if not isinstance(refs, list) or not refs:
                err(pw + '.sources : une porte démontrée cite au moins une source (valider.py : « Porte satisfaite sans preuve »)')
            else:
                for ref in refs:
                    if not (ref in source_types or ref in serp_ids or (isinstance(ref, str) and is_url(ref))):
                        err(pw + '.sources : référence inconnue (id de source, id de SERP ou URL) : ' + str(ref))
    return errors


# ---------------------------------------------------------------- construction du dossier

class Builder:
    def __init__(self, releve, releve_path):
        self.r = releve
        self.base = Path(releve_path).resolve().parent
        self.site = host(releve['site'])
        self.date = releve['date_collecte']
        self.test = bool(releve.get('test'))
        self.warnings = []
        self.sources = []
        self.source_ids = set()
        self.page_by_url = {}
        self.page_extracts = {}
        self.declared_pages = {}
        self.decl_source = None

    # -- sources ------------------------------------------------------------
    def add_source(self, source):
        if source['id'] in self.source_ids:
            raise ValueError('Identifiant de source dupliqué : ' + source['id'])
        self.source_ids.add(source['id'])
        self.sources.append(source)
        return source['id']

    def unique_id(self, candidate, taken):
        base, n = candidate, 2
        while candidate in taken:
            candidate = base + '-' + str(n); n += 1
        return candidate

    def local_file(self, path_or_url):
        """Fichier local existant (chemin relatif au relevé accepté) → (chemin absolu, sha256), sinon (origine telle quelle, None).

        methode.md ligne 37 : l’empreinte du fichier local est conservée lorsqu’elle existe."""
        if is_url(path_or_url):
            return path_or_url, None
        path = Path(path_or_url)
        if not path.is_absolute():
            path = self.base / path
        if not path.is_file():
            return path_or_url, None
        return str(path.resolve()), hashlib.sha256(path.read_bytes()).hexdigest()

    def declared_sources(self):
        for s in self.r.get('sources') or []:
            limits = as_list(s.get('limites')) + [SOURCE_LIMITS[s['type']]]
            origin, sha = self.local_file(s['chemin_ou_url'])
            self.add_source({'id': s['id'], 'kind': SOURCE_KIND[s['type']], 'origin': origin,
                             'collected_at': s['date_collecte'], 'document_date': s.get('date_document'),
                             'locator': s.get('localisateur') or SOURCE_LOCATOR[s['type']],
                             'sha256': sha, 'limitations': limits})
            if s['type'] == 'page_site' and is_url(s['chemin_ou_url']):
                self.declared_pages[urldefrag(s['chemin_ou_url'])[0]] = s['id']
            if s['type'] == 'declaration_client' and self.decl_source is None:
                self.decl_source = s['id']

    def page(self, url, extract=None):
        """Une source public_page par URL citée ; les extraits cités en deviennent le locator."""
        clean = urldefrag(url)[0]
        if clean in self.declared_pages:
            return self.declared_pages[clean]
        if clean not in self.page_by_url:
            path = urlsplit(clean).path.strip('/')
            candidate = self.unique_id('page-' + (slug(path) if path else 'accueil'), self.source_ids)
            self.page_by_url[clean] = candidate
            self.page_extracts[candidate] = []
            self.add_source({'id': candidate, 'kind': 'public_page', 'origin': clean, 'collected_at': self.date,
                             'document_date': None, 'locator': 'Page entière', 'sha256': None,
                             'limitations': [SOURCE_LIMITS['page_site']]})
        pid = self.page_by_url[clean]
        if extract and extract not in self.page_extracts[pid]:
            self.page_extracts[pid].append(extract)
        return pid

    def finish_pages(self):
        for source in self.sources:
            extracts = self.page_extracts.get(source['id'])
            if extracts:
                source['locator'] = 'Extraits mot pour mot : ' + ' ; '.join('« ' + e + ' »' for e in extracts)

    def declaration(self):
        decl = self.r.get('declare_par_le_client') or {}
        if decl.get('offre') is None and decl.get('type_de_demande') is None:
            return None
        if self.decl_source is None:
            fields = []
            if decl.get('offre') is not None:
                fields.append('« offre à développer » : « ' + decl['offre'] + ' »')
            if decl.get('type_de_demande') is not None:
                fields.append('« type de demande attendue » : « ' + decl['type_de_demande'] + ' »')
            self.decl_source = self.add_source({
                'id': self.unique_id('src-formulaire-audit', self.source_ids), 'kind': 'client_statement',
                'origin': decl.get('origine') or 'Formulaire organikk.co/audit, questions facultatives',
                'collected_at': decl.get('date') or self.date, 'document_date': decl.get('date'),
                'locator': ' ; '.join(fields), 'sha256': None, 'limitations': [SOURCE_LIMITS['declaration_client']]})
        return self.decl_source

    def resolve_refs(self, refs, serp_source):
        out = []
        for ref in refs:
            if ref in self.source_ids:
                sid = ref
            elif ref in serp_source:
                sid = serp_source[ref]
            else:
                sid = self.page(ref)
            if sid not in out:
                out.append(sid)
        return out

    # -- dossier ------------------------------------------------------------
    def build(self):
        r = self.r
        self.declared_sources()
        decl = r.get('declare_par_le_client') or {}
        decl_id = self.declaration()
        declared_offer = decl.get('offre_id')
        type_demande = decl.get('type_de_demande')

        # Offres : lues sur le site = hypothèse (methode.md ligne 29 : une priorité déduite du site
        # reste une hypothèse) ; désignée par le client dans le formulaire = observed, source client_statement.
        offers = []
        for o in r['offres']:
            pid = self.page(o['url'], o['promesse'])
            declared = declared_offer == o['id'] and decl_id is not None
            source_ids = [pid] + ([decl_id] if declared else [])
            prix = o.get('prix_affiche')
            constraints = ['Prix affiché sur la page : ' + str(prix) if prix is not None else 'Aucun prix affiché sur la page lue']
            constraints.append('Capacité de livraison et marge inconnues : aucune donnée client.')
            if not declared:
                constraints.append('Priorité commerciale non confirmée par le client.')
            objective = 'Objectif commercial à confirmer par le client'
            if type_demande is not None:
                objective += ' ; type de demande attendue, déclaré dans le formulaire d’audit : « ' + type_demande + ' »'
            conversion = ('Conversion proposée sur la page : ' + o['conversion_proposee']) if o.get('conversion_proposee') else 'Aucune conversion lue sur la page'
            offers.append({'id': o['id'], 'name': o['nom'],
                           'description': 'Offre lue sur ' + o['url'] + ' : « ' + o['promesse'] + ' ». '
                                          + ('Désignée par le client dans le formulaire d’audit comme offre à développer.' if declared
                                             else 'Hypothèse de l’audit : existence, périmètre et priorité non confirmés par le client.'),
                           'source_ids': source_ids, 'status': 'observed' if declared else 'hypothesis',
                           'commercial_objective': objective, 'conversion': conversion + ' ; aucune mesure de conversion disponible.',
                           'constraints': constraints})
        offer_name = {o['id']: o['name'] for o in offers}
        offer_page = {o['id']: o['source_ids'][0] for o in offers}
        offer_in = {o['id']: o for o in r['offres']}

        # Périmètre : ce que le site affiche (schema $defs/scope : segments, pays, langues ≥ 1).
        m = r['marches']
        if m.get('source_url'):
            self.page(m['source_url'], m.get('extrait'))
        segments = list(dict.fromkeys(list(m['segments']) + [a['segment'] for a in (r.get('angles') or []) if a.get('segment')]))
        limitations = ['Périmètre lu sur le site, non confirmé par le client.',
                       'Aucun accès Search Console, analytics ni CRM : audit public.']
        if decl_id is not None:
            limitations.append('Déclaration du formulaire d’audit : ' + ' ; '.join(
                [k + ' « ' + v + ' »' for k, v in (('offre à développer', decl.get('offre')), ('type de demande', type_demande)) if v])
                + ' ; non vérifiée.')
        scopes = [{'id': SCOPE, 'offer_ids': [o['id'] for o in offers], 'segments': segments,
                   'countries': list(m['pays']), 'languages': list(m['langues']),
                   'description': 'Périmètre lu sur ' + self.site + ' le ' + self.date
                                  + (' (' + m['source_url'] + ')' if m.get('source_url') else '')
                                  + ' : pays, langues et segments affichés sur les pages publiques ; aucune confirmation du client.',
                   'limitations': limitations}]

        # Recherches : volume Keyword Planner → metric search_volume (methode.md ligne 39 : quantité
        # explicite ; ligne 44 : estimation fournisseur = estimated ; valider.py lignes 85-101 : unité
        # searches/month et canal google_search imposés). Sans fenêtre de moyenne, période = date du relevé
        # et la limite est conservée (methode.md ligne 48). Volume absent → unavailable + null, jamais zéro
        # (methode.md ligne 46-48) ; le besoin devient une hypothèse car une recherche « mesurée » exige une
        # mesure disponible (methode.md ligne 54, valider.py lignes 105-108).
        metrics, needs = [], []
        need_by_rid, metric_by_rid, recherche = {}, {}, {}
        for q in r.get('recherches') or []:
            recherche[q['id']] = q
            vol = number(q.get('volume_mensuel')) if q.get('volume_mensuel') is not None else None
            pm = q.get('periode_moyenne')
            period = {'start': pm['debut'], 'end': pm['fin']} if pm else {'start': q['date'], 'end': q['date']}
            locator = q.get('localisateur') or '« ' + q['requete'] + ' » : colonne volume mensuel de l’export'
            mid = 'vol-' + q['id']
            if vol is None:
                metrics.append({'id': mid, 'value': None, 'status': 'unavailable', 'quantity': 'search_volume',
                                'unit': 'searches/month', 'currency': None, 'channel': 'google_search', 'scope_id': SCOPE,
                                'period': period, 'source_ids': [q['source_id']], 'locator': locator,
                                'rationale': q.get('motif_absence') or 'Aucun volume fourni par la source pour cette requête (absente de l’export ou sous le seuil d’affichage) ; inconnue conservée, jamais remplacée par zéro.',
                                'author': None, 'counting_key': None})
                kind = 'hypothesis'
            else:
                # methode.md ligne 126 : counting_key = unité de mesure fournisseur (ici une requête exacte de
                # l’export) ; aucun agrégat n’est produit, la clé sert à une déduplication ultérieure.
                metrics.append({'id': mid, 'value': vol, 'status': q.get('statut', 'estimated'), 'quantity': 'search_volume',
                                'unit': 'searches/month', 'currency': None, 'channel': 'google_search', 'scope_id': SCOPE,
                                'period': period, 'source_ids': [q['source_id']], 'locator': locator,
                                'rationale': 'Estimation mensuelle du fournisseur lue dans l’export daté du ' + q['date'] + ' ; '
                                             + ('fenêtre de moyenne : ' + pm['debut'] + ' → ' + pm['fin'] if pm
                                                else 'fenêtre de moyenne non documentée : période = date du relevé, pas une période économique')
                                             + '. Un volume ne donne ni clics, ni sessions, ni clients.',
                                'author': None, 'counting_key': q.get('cle_comptage') or 'planner-' + slug(q['requete'])})
                kind = 'measured_search'
            metric_by_rid[q['id']] = mid
            nid = 'need-' + q['id']
            need_by_rid[q['id']] = nid
            needs.append({'id': nid, 'text': q['requete'], 'kind': kind, 'scope_id': SCOPE, 'source_ids': [q['source_id']],
                          'locator': locator, 'metric_ids': [mid], 'date': q['date']})

        # SERP : acteurs = concurrents SERP, site audité = client (methode.md ligne 56 : rôles justifiés par
        # sources et URL ; la visibilité ne démontre ni ventes ni part de marché). Aucun panel (consigne).
        actors, actor_by_domain, serp_by_rid, serp_source = [], {}, {}, {}
        for s in r.get('serp') or []:
            serp_source[s['id']] = s['source_id']
            serp_by_rid.setdefault(s['recherche_id'], []).append(s)
            q = recherche[s['recherche_id']]
            where = s['moteur'] + ' ' + s['pays'] + '/' + s['langue'] + ', ' + s['appareil'] + ', ' + str(s['profondeur']) + ' résultats, ' + s['date']
            for res in s['resultats']:
                domain = host(res.get('domaine') or res['url'])
                role = 'client' if domain == self.site else 'serp_competitor'
                actor = actor_by_domain.get(domain)
                if actor is None:
                    actor = {'id': self.unique_id('actor-' + slug(domain), {a['id'] for a in actors}), 'name': domain, 'domain': domain,
                             'roles': [role], 'source_ids': [], 'urls': [], 'lines': []}
                    actor_by_domain[domain] = actor
                    actors.append(actor)
                if s['source_id'] not in actor['source_ids']:
                    actor['source_ids'].append(s['source_id'])
                if res['url'] not in actor['urls']:
                    actor['urls'].append(res['url'])
                actor['lines'].append('position ' + str(res['position']) + ' pour « ' + q['requete'] + ' » (' + where + ')')
        for actor in actors:
            prefix = 'Site audité, relevé en ' if 'client' in actor['roles'] else 'Relevé SERP : '
            actor['rationale'] = prefix + ' ; '.join(actor.pop('lines')) + '. Une présence dans une SERP ne démontre ni les ventes ni la part de marché.'

        # Angles → besoins en hypothèse, groupes SERP, actions, opportunités.
        angles = sorted(r.get('angles') or [], key=lambda a: a['rang'])
        need_h = {}
        for a in angles:
            page_ids = [self.page(p['url'], p['extrait']) for p in a['preuves']]
            for mot in a.get('mots_cles_hypothese') or []:
                nid = 'need-h-' + slug(mot)
                if nid not in need_h:
                    need_h[nid] = {'id': nid, 'text': mot, 'kind': 'hypothesis', 'scope_id': SCOPE, 'source_ids': [],
                                   'locator': 'Requête formulée par le rédacteur à la lecture de la page ; aucun volume relevé.',
                                   'metric_ids': [], 'date': self.date}
                    needs.append(need_h[nid])
                for pid in page_ids:
                    if pid not in need_h[nid]['source_ids']:
                        need_h[nid]['source_ids'].append(pid)

        groups = []
        for a in angles:
            serps = []
            for rid in a.get('recherche_ids') or []:
                if rid in serp_by_rid:
                    if len(serp_by_rid[rid]) > 1:
                        self.warnings.append('Plusieurs SERP pour ' + rid + ' : seule la première entre dans la comparaison.')
                    serps.append(serp_by_rid[rid][0])
            if len(serps) < 2:
                continue
            keys = {(s['moteur'], s['pays'], s['langue'], s['appareil'], s['profondeur'], s['date']) for s in serps}
            if len(keys) != 1:
                self.warnings.append('Angle ' + a['id'] + ' : SERP non comparables (moteur, pays, langue, appareil, profondeur ou date différents) ; aucun groupe créé.')
                continue
            first = serps[0]
            # methode.md lignes 58-60 : un regroupement SERP exige résultats, sources, date, moteur, pays, langue,
            # appareil, profondeur et règle ; le recouvrement ne valide pas une intention → overlap_status unresolved.
            groups.append({'id': 'group-serp-' + a['id'], 'need_ids': [need_by_rid[s['recherche_id']] for s in serps],
                           'method': 'serp_overlap',
                           'rationale': 'Comparaison des URL exactes relevées pour les requêtes de l’angle « ' + a['titre'] + ' » ; un recouvrement n’établit pas une intention commune.',
                           'serp_evidence': {'source_ids': list(dict.fromkeys(s['source_id'] for s in serps)), 'scope_id': SCOPE,
                                             'date': first['date'], 'depth': first['profondeur'],
                                             'overlap_rule': 'URL identiques après retrait du fragment ; lecture humaine du recouvrement avant toute proposition d’intention commune.',
                                             'country': first['pays'], 'language': first['langue'], 'engine': first['moteur'],
                                             'device': first['appareil'], 'normalization_rule': 'exact_urls_without_fragment',
                                             'results_by_need': [{'need_id': need_by_rid[s['recherche_id']], 'source_ids': [s['source_id']],
                                                                  'urls': [res['url'] for res in s['resultats']]} for s in serps]},
                           'overlap_status': 'unresolved', 'validation': proposed()})
        group_by_angle = {g['id'][len('group-serp-'):]: g['id'] for g in groups}

        # Actions (methode.md lignes 68-70) : responsable, charge, coût et date restent vides ; le calculateur
        # n’assigne aucune date et affiche capacity_unknown.
        actions = [{'id': 'act-confirmer-client',
                    'title': 'Confirmer avec le client l’offre à développer, la conversion attendue et la capacité de livraison',
                    'kind': 'investigation',
                    'source_ids': list(dict.fromkeys([offer_page[o['id']] for o in offers] + ([decl_id] if decl_id else []))),
                    'rationale': 'Offres, segments et conversions ont été lus sur le site ; aucune donnée client. Cette confirmation précède toute sélection : retenir exige trois portes étayées.',
                    'urls': [], 'status': 'proposed', 'owner': None, 'dependencies': [], 'effort_metric_id': None,
                    'cost_metric_id': None, 'planned_date': None, 'date_basis_source_ids': [], 'validation': proposed()}]
        opportunities = []
        for a in angles:
            page_ids = [self.page(p['url'], p['extrait']) for p in a['preuves']]
            rids = a.get('recherche_ids') or []
            planner_ids = list(dict.fromkeys(recherche[rid]['source_id'] for rid in rids))
            serps = [s for rid in rids for s in serp_by_rid.get(rid, [])]
            serp_ids = list(dict.fromkeys(s['source_id'] for s in serps))
            declared = declared_offer == a['offre_id'] and decl_id is not None
            action_id = 'act-' + a['id']
            actions.append({'id': action_id, 'title': a['action']['titre'], 'kind': ACTION_KIND[a['action']['type']],
                            'source_ids': list(dict.fromkeys(page_ids + planner_ids + serp_ids)),
                            'rationale': 'Manque relevé sur le site : ' + a['manque'],
                            'urls': [a['action']['url']] if a['action'].get('url') else [],
                            'status': 'proposed', 'owner': None, 'dependencies': [], 'effort_metric_id': None,
                            'cost_metric_id': None, 'planned_date': None, 'date_basis_source_ids': [], 'validation': proposed()})
            facts = []
            for rid in rids:
                q = recherche[rid]
                vol = q.get('volume_mensuel')
                facts.append('« ' + q['requete'] + ' » : ' + (str(number(vol)) + ' recherches/mois (estimation Keyword Planner, ' + q['date'] + ')'
                                                          if vol is not None else 'volume non fourni par Keyword Planner'))
            for mot in a.get('mots_cles_hypothese') or []:
                facts.append('« ' + mot + ' » : requête en hypothèse, non mesurée')
            for s in serps:
                q = recherche[s['recherche_id']]
                sap = s.get('site_audite_position')
                facts.append('SERP ' + s['moteur'] + ' ' + s['pays'] + ' du ' + s['date'] + ' pour « ' + q['requete'] + ' » (' + s['appareil'] + ', '
                             + str(s['profondeur']) + ' résultats) : site audité ' + ('en position ' + str(sap) if sap is not None
                                                                                       else 'non relevé dans ces ' + str(s['profondeur']) + ' résultats')
                             + ('' if s.get('apercu_ia') is None else ' ; aperçu IA affiché : ' + ('oui' if s['apercu_ia'] else 'non')))
            offer_src = offer_in[a['offre_id']]
            # Portes (methode.md lignes 64-66 ; valider.py lignes 165-168) : satisfied seulement avec des sources ;
            # retain seulement si les trois portes sont satisfaites, sinon investigate.
            gates = {
                'offer': ({'status': 'satisfied', 'source_ids': [decl_id] + [offer_page[a['offre_id']]],
                           'rationale': 'Offre « ' + offer_name[a['offre_id']] + ' » désignée par le client dans le formulaire d’audit (« ' + (decl.get('offre') or '') + ' ») et lue sur ' + offer_src['url'] + '.'}
                          if declared else
                          {'status': 'not_established', 'source_ids': [offer_page[a['offre_id']]],
                           'rationale': 'Offre « ' + offer_name[a['offre_id']] + ' » lue sur ' + offer_src['url'] + ' (« ' + offer_src['promesse'] + ' ») ; hypothèse non confirmée par le client comme offre à développer.'}),
                'business_intent': {'status': 'not_established', 'source_ids': [decl_id] if decl_id else [],
                                    'rationale': 'Aucune donnée de demande client (formulaire, appels, CRM) : l’intention d’achat derrière ces requêtes reste une lecture du rédacteur.'
                                                 + (' Type de demande déclaré par le client : « ' + type_demande + ' », sans lien démontré avec ces requêtes.' if type_demande else '')},
                'demonstrated_opportunity': {'status': 'not_established', 'source_ids': list(dict.fromkeys(planner_ids + serp_ids)),
                                             'rationale': ' ; '.join(facts) + '. Aucune donnée de clics, de trafic ni de conversion : opportunité non démontrée.'},
            }
            for key, porte in (a.get('portes') or {}).items():
                gates[GATE_KEY[key]] = {'status': 'satisfied', 'source_ids': self.resolve_refs(porte['sources'], serp_source),
                                       'rationale': porte['justification']}
            decision = 'retain' if all(g['status'] == 'satisfied' for g in gates.values()) else 'investigate'
            actor_ids = list(dict.fromkeys(actor_by_domain[host(res.get('domaine') or res['url'])]['id'] for s in serps for res in s['resultats']))
            urls = list(dict.fromkeys(([a['action']['url']] if a['action'].get('url') else []) + list(a.get('pages_a_relier') or [])))
            need_ids = [need_by_rid[rid] for rid in rids] + ['need-h-' + slug(mot) for mot in (a.get('mots_cles_hypothese') or [])]
            opportunities.append({
                'id': 'opp-' + a['id'], 'title': a['titre'], 'offer_id': a['offre_id'], 'scope_id': SCOPE,
                'need_ids': list(dict.fromkeys(need_ids)), 'group_ids': [group_by_angle[a['id']]] if a['id'] in group_by_angle else [],
                'actor_ids': actor_ids,
                'source_ids': list(dict.fromkeys(page_ids + planner_ids + serp_ids + ([decl_id] if declared else []) + [s for g in gates.values() for s in g['source_ids']])),
                'urls': urls, 'gates': gates, 'decision': decision,
                # methode.md ligne 66 : le rang est un ordre proposé expliqué, jamais une note calculée.
                'priority_reason': 'Rang proposé ' + str(a['rang']) + ' : ' + a['raison_du_rang'],
                'feasibility': 'Inconnue : moyens, coût et capacité du client à préciser ; aucune date proposée.',
                'action_ids': [action_id, 'act-confirmer-client'], 'scenario_ids': [],
                'measurement': {'indicator': 'Demandes qualifiées reçues via la page concernée',
                                'formula': 'À définir avec le client : demandes attribuées à la page sur une période définie, comparées à une baseline mesurée.',
                                'source_ids': [], 'baseline_metric_id': None, 'owner': None, 'review_date': None,
                                'attribution': 'Non mesurable sans accès analytics ou CRM.',
                                'continue_if': 'Offre, demande et capacité confirmées par le client.',
                                'revise_if': 'Le client contredit l’offre, le segment ou la conversion lus sur le site.',
                                'stop_if': 'Offre hors périmètre ou capacité absente confirmée.',
                                'limitations': ['Aucune donnée de conversion ni de vente dans un audit public.']},
                'validation': proposed()})
        retained = [o['id'] for o in opportunities if o['decision'] == 'retain']

        self.finish_pages()
        notice = ('Audit public de ' + self.site + ' (' + self.date + ') : données du site et de Google, aucune donnée client. '
                  'Offres, segments et angles sont des hypothèses lues sur le site ; les volumes sont des estimations Keyword Planner ; '
                  'aucune valeur économique n’est estimée.')
        if self.test:
            notice = 'DONNÉES FICTIVES DE TEST — ' + notice
        return {'schema_version': '0.1.0', 'method_version': '0.1.0', 'project_id': r['projet'],
                'dataset_kind': 'synthetic_test' if self.test else 'real', 'dataset_notice': notice,
                'scopes': scopes, 'offers': offers, 'sources': self.sources, 'metrics': metrics, 'needs': needs,
                'groups': groups, 'actors': [{k: v for k, v in a.items()} for a in actors], 'actions': actions,
                'opportunities': opportunities, 'scenarios': [], 'aggregates': [], 'panels': [],
                'explored_need_ids': [n['id'] for n in needs], 'retained_opportunity_ids': retained,
                'priority_order': retained, 'production_capacity_id': None, 'validation': proposed()}


def summary(data, warnings):
    gates = {}
    for o in data['opportunities']:
        for k, g in o['gates'].items():
            gates[k] = gates.get(k, 0) + (g['status'] == 'satisfied')
    measured = sum(n['kind'] == 'measured_search' for n in data['needs'])
    lines = ['business_public : ' + data['project_id'] + ' (' + data['dataset_kind'] + ')',
             '  offres ' + str(len(data['offers'])) + ' (' + str(sum(o['status'] == 'observed' for o in data['offers'])) + ' désignée(s) par le client), '
             + 'sources ' + str(len(data['sources'])) + ', besoins ' + str(len(data['needs'])) + ' (' + str(measured) + ' mesurés, '
             + str(len(data['needs']) - measured) + ' en hypothèse), acteurs ' + str(len(data['actors'])) + ', groupes SERP ' + str(len(data['groups'])),
             '  opportunités ' + str(len(data['opportunities'])) + ' : ' + ', '.join(o['id'] + '=' + o['decision'] for o in data['opportunities']),
             '  portes satisfaites : ' + ', '.join(k + ' ' + str(v) for k, v in gates.items()),
             '  scénarios 0, agrégats 0, panels 0, capacité null, validation proposed']
    for w in warnings:
        lines.append('  avertissement : ' + w)
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('releve', help='releve-business.json')
    parser.add_argument('--output', help='nouveau fichier data/opportunites-business.json (jamais écrasé, jamais dans raw/)')
    args = parser.parse_args()
    try:
        releve = load_releve(args.releve)
        errors = check(releve)
        if errors:
            print('Relevé refusé :', file=sys.stderr)
            for e in errors:
                print('  - ' + e, file=sys.stderr)
            return 2
        builder = Builder(releve, args.releve)
        data = builder.build()
        checked = validate(data)
        if not checked['valid']:
            print('Dossier généré invalide (bogue du générateur ou cas non prévu) :', file=sys.stderr)
            print(dump(checked), file=sys.stderr)
            return 2
        content = dump(data)
        if args.output:
            write_output(args.output, content, args.releve)
            print('Écrit : ' + args.output)
        else:
            print(content, end='')
        print(summary(data, builder.warnings), file=sys.stderr)
        return 0
    except (ValueError, OSError, KeyError) as error:
        print('Erreur : ' + str(error), file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
