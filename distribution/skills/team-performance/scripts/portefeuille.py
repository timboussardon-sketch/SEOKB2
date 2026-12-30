"""Lecture indépendante des quatre dimensions d'une page et contrôle du portefeuille.

Entrées facultatives au niveau de l'import mensuel :
  portfolio_comparison : pages [{url, statut, before, after, delta}], reference, periode.
  page_observations : [{url, dimension (seo/parcours/commercial/contenu), fact, evidence,
                       action?, version?, period?, role?, source_kind?}].
  business_summary : {periode, mesures:[{indicateur,valeur,unite,perimetre,preuve,limite}], conclusion}.
  change_reviews : [{action,objectif,reference,version,fenetre,resultat,decision,preuve}].
Sans ces entrées, le calcul s'appuie sur les exports et conserve les inconnues.
Le champ review_scope='complete' distingue la lecture intégrale attestée d'un extrait.
"""
from collections import Counter, defaultdict
from math import isfinite
from statistics import median
from hashlib import sha256
import re
import unicodedata
from urllib.parse import urljoin, urldefrag


DIMS = ("seo", "parcours", "commercial", "contenu")
LABELS = ("Acquisition", "Parcours", "Conversion", "Rôle et contenu")


def normalized(text):
    text = unicodedata.normalize("NFKD", str(text).lower())
    return " ".join(re.findall(r"[a-z0-9]+", "".join(c for c in text if not unicodedata.combining(c))))


def real(value):
    return type(value) in (int, float) and isfinite(value)


def direct_business(indicator):
    words = normalized(indicator).split()
    return any(w.startswith(("qualifi", "vente", "signat", "signe", "encais", "opportunit", "devis", "contrat", "revenue")) or w in {"ca","revenu","revenus","vendus","affaires"} for w in words)


def proxy_business(source_kind, proof):
    # Le type explicite exprime la nature de la preuve, même si le nom du fichier est neutre.
    kind = normalized(source_kind)
    if kind in {"deployed", "deployment", "publication", "deploiement", "recette de production", "html", "mise en ligne"}:
        return True
    words = normalized(proof).split()
    return any(word in words for word in ("gsc", "pageclic", "impression", "impressions", "commit", "deploiement", "netlifydeploy", "publication")) or any(
        term in " ".join(words) for term in ("search console", "clic cta", "recette de production", "mise en ligne"))


def validate_business(raw):
    result, issues = [], []
    for i, item in enumerate(raw.get("mesures", [])):
        m = dict(item)
        value = m.get("valeur")
        proof = m.get("preuve")
        proxy = proxy_business(m.get("source_kind"), proof)
        if value is not None and (not proof or not real(value) or value < 0 or (direct_business(m.get("indicateur")) and proxy)):
            issues.append(f"Résultat business à vérifier, mesure {i + 1} ({m.get('indicateur')}).")
            m.update(valeur=None, limite="Pièce insuffisante pour établir cette mesure.")
        result.append(m)
    return dict(raw, mesures=result, conclusion=raw.get("conclusion") if not issues else None), issues


def review_level(page, month):
    if page["review"] == "inaccessible":
        return "inaccessible"
    note = (page.get("qualitative") or {}).get("review_evidence") or {}
    if page["review"] == "empreinte inchangée":
        same_version = note.get("version")==page.get("version") or bool(page.get("content_fingerprint") and
                       (page.get("qualitative") or {}).get("reused_content_fingerprint")==page["content_fingerprint"])
        documented = note.get("review_scope") in {"complete","complète"} and same_version and note.get("reviewer") and note.get("reviewed_month")
        return "version réutilisée" if documented else "lecture partielle"
    if note and page["review"] == "relue":
        if (note.get("review_scope") in {"complete", "complète"} and note.get("reviewed_month") == month
                and note.get("reviewer") and note.get("version") == page.get("version")):
            return "lecture complète"
        return "lecture partielle"
    return "observation automatisée"


def refs(page, names):
    return [r for k in names for r in (page.get("source_refs") or {}).get(k, [])]


def observation(fact, evidence, action=None):
    return {"fact":fact,"evidence":evidence,"action":action}


def aligned_comparison(previous, result, current_rows):
    """Compare exclusivement les mêmes jours calendaires de deux mois adjacents."""
    from datetime import date, timedelta
    from comparaison import comparer_portefeuille
    expected = (date.fromisoformat(result["month"] + "-01") - timedelta(days=1)).isoformat()[:7]
    if previous.get("month") != expected:
        return {}
    prior = previous.get("sources", {}).get("gsc", {})
    now = result["sources"]["gsc"]
    bounds = [s.get(k) for s in (prior,now) for k in ("effective_from","effective_through")]
    if not all(bounds) or any(prior.get(k) != now.get(k) for k in ("property","filters","timezone") if k in prior and k in now):
        return {}
    civil_months = prior.get("status")==now.get("status")=="complet"
    start_before,end_before,start_after,end_after = bounds
    if not civil_months:
        first = max(int(start_before[-2:]), int(start_after[-2:]))
        last = min(int(end_before[-2:]), int(end_after[-2:]))
        if first > last:
            return {}
        start_before,end_before = f"{expected}-{first:02d}",f"{expected}-{last:02d}"
        start_after,end_after = f"{result['month']}-{first:02d}",f"{result['month']}-{last:02d}"
    history = {}
    for page in previous.get("pages",[]):
        vals = [v for d,v in page.get("daily",{}).get("clicks",{}).items() if start_before<=d<=end_before]
        if vals and all(real(v) for v in vals):
            history[page["url"]]={"clicks":sum(vals)}
    current = defaultdict(list)
    for row in current_rows:
        if row.get("date") and start_after<=row["date"]<=end_after:
            current[row["url"]].append(row.get("clicks"))
    recent = {u:{"clicks":sum(values)} for u,values in current.items() if all(real(v) for v in values)}
    comparison = comparer_portefeuille(history,recent,set(history)|set(recent)|{p["url"] for p in result["pages"]})
    comparison.update(reference=f"{start_before} au {end_before}",periode=f"{start_after} au {end_after}",
                      label="Clics Google par URL, deux mois civils entiers" if civil_months else
                            "Clics Google par URL, mêmes jours des deux mois")
    return comparison


def compare_marks(rows):
    observed = [r for r in rows if real(r.get("delta")) and r.get("url")]
    marks = defaultdict(list)
    for vals, label in ((sorted((r for r in observed if r["delta"] < 0),key=lambda r:(r["delta"],r["url"])), "perte"),
                        (sorted((r for r in observed if r["delta"] > 0),key=lambda r:(-r["delta"],r["url"])), "gain")):
        for rank, r in enumerate(vals[:3], 1):
            marks[r["url"]].append(f"{label} de clics comparable, rang {rank}")
    return marks


def page_dimensions(p, comp, month):
    m = p["metrics"]
    acq, path, conv, content = [], [], [], []
    if real(m.get("clicks")) or real(m.get("impressions")):
        acq.append(observation(f"Google : {m.get('clicks') if m.get('clicks') is not None else 'inconnu'} clics, "
                               f"{m.get('impressions') if m.get('impressions') is not None else 'inconnu'} impressions.",
                               refs(p, ("gsc",))))
    details = p.get("ventilations_gsc") or {}
    if details.get("requetes"):
        top = details["requetes"][0]
        acq.append(observation(f"Première requête visible : « {top['requete']} », {top['clicks']} clics, "
                               f"{top['impressions']} impressions.", ["gsc.breakdowns.requetes · "+p["url"]]))
    if details.get("clics_non_ventiles") is not None:
        acq.append(observation(f"{details['clics_non_ventiles']} clics sans requête visible dans la ventilation.",
                               ["gsc.breakdowns.requetes · "+p["url"]]))
    if comp:
        old, now, delta = comp.get("before"), comp.get("after"), comp.get("delta")
        # Le comparateur peut exposer les deux volumes ou les lignes complètes.
        old = old.get("clicks") if isinstance(old,dict) else old
        now = now.get("clicks") if isinstance(now,dict) else now
        if real(delta):
            label = f"De {old} à {now} clics ({delta:+g}) sur fenêtres comparables."
        else:
            label = f"Ligne de comparaison : {comp.get('statut','inconnu')}. Valeur absente laissée inconnue."
        acq.append(observation(label, ["comparaison des périodes · " + p["url"]]))
    for key, text in (("pageviews", "vues de page enregistrées"), ("onward", "passages vers l’offre"), ("cta_clicks", "clics CTA enregistrés"),
                      ("cta_views","expositions au CTA"),("form_starts","débuts de formulaire"),("completions","formulaires finalisés"),
                      ("errors","erreurs observées"),("abandons","abandons observés")):
        if real(m.get(key)):
            path.append(observation(f"{m[key]} {text}.",refs(p, ("behavior","analytics"))))
    for key, label in (("leads","demandes attribuées"),("qualified","demandes qualifiées attribuées"),
                       ("pending","en attente de qualification"),("assists","prospects assistés"),("won","ventes attribuées")):
        if real(m.get(key)):
            conv.append(observation(f"{m[key]} {label}.",refs(p, ("crm",)) or ["manifeste CRM de la cohorte exhaustive"]))
    if p.get("title"):
        content.append(observation(f"Titre observé : {p['title']}.", refs(p, ("cms","versions"))))
    if p.get("role") not in (None, "inconnu"):
        content.append(observation(f"Rôle documenté : {p['role']}.",p.get("role_evidence") or refs(p, ("cms","strategy","versions"))))
    note = (p.get("qualitative") or {}).get("review_evidence") or {}
    if note.get("assessment"):
        content.append(observation(note["assessment"], [note.get("evidence")],note.get("action")))
    return {"seo":acq, "parcours":path, "commercial":conv, "contenu":content}


def business_role(role, config):
    names = config.get("business_roles") or []
    value = normalized(role or "")
    return value in {normalized(x) for x in names} or bool(set(value.split()) & {
        "offre","offres","commercial","commerciale","services","service","produit","tarif","tarifs",
        "formulaire","devis","reservation","transactionnel","transactionnelle","sales","product","pricing"})


REDIRECT = {"301","302","303","307","308"}


def redirect_checks(data, manifests):
    """Suit les en-têtes observés. Un 200 antérieur à la redirection ne prouve pas sa destination."""
    observed = {}
    for name in ("versions","cms"):
        meta = manifests.get(name,{})
        for row in data.get(name,[]):
            if not row.get("url") or row.get("status") is None:
                continue
            day = row.get("date") or (meta.get("through") if meta.get("through")==meta.get("from") else "")
            day = str(day or "")[:10]
            if row["url"] not in observed or day >= observed[row["url"]][0]:
                observed[row["url"]] = (day,row)
    result = {}
    for source,(day,row) in observed.items():
        if str(row["status"]) not in REDIRECT:
            continue
        current, chain, proof = source, [], []
        reason = "destination sans réponse HTTP datée"
        while current in observed and current not in chain:
            stamp, item = observed[current]
            chain.append(current)
            proof.append(item.get("_source"))
            if not day or not stamp or stamp < day:
                reason = "contrôle HTTP absent ou antérieur à la redirection"
                break
            code = str(item["status"])
            if code == "200":
                reason = "destination HTTP 200 vérifiée"
                break
            if code not in REDIRECT or not item.get("target_url"):
                reason = "destination absente ou en erreur"
                break
            day = stamp
            current = urldefrag(urljoin(current,str(item["target_url"])))[0]
            if current in chain:
                reason = "boucle de redirection"
                break
        result[source] = dict(verified=reason=="destination HTTP 200 vérifiée",status=reason,chain=chain,
                              target=current,evidence=[r for r in proof if r])
    return result


def offer_opportunities(data, extras, inventory, previous, config, redirects=()):
    """Rang relatif des offres à zéro clic dans leur rôle. L'absence de ligne reste inconnue."""
    roles = {p["url"]:p.get("role") for p in previous.get("pages",[])}
    versions = {}
    for name in ("strategy","versions","cms"):
        for r in sorted(data.get(name,[]),key=lambda r:r.get("date","")):
            if r.get("role"):
                roles[r["url"]]=r["role"]
            if r.get("version"):
                versions[r["url"]]=r["version"]
    for u,items in extras.items():
        seen = {o["role"] for o in items if o.get("role") and (not o.get("version") or versions.get(u)==o["version"])}
        if len(seen)==1 and roles.get(u) in (None,"inconnu","inconnue"):
            roles[u] = next(iter(seen))
    sums = defaultdict(lambda: [0,0])
    unknown = set()
    for r in data.get("gsc",[]):
        u=r["url"]
        if u in redirects or not business_role(roles.get(u),config) or (inventory and u not in inventory):
            continue
        if real(r.get("impressions")) and real(r.get("clicks")):
            sums[u][0]+=r["impressions"]
            sums[u][1]+=r["clicks"]
        else:
            unknown.add(u)
    cohorts=defaultdict(list)
    for u,(impressions,clicks) in sums.items():
        if u not in unknown and impressions>0:
            cohorts[normalized(roles[u])].append((u,impressions,clicks))
    selected={}
    for role,group in cohorts.items():
        if len(group)<2:
            continue
        mid=median(row[1] for row in group)
        missing_clicks = sorted((r for r in group if r[2]==0 and r[1]>=mid),key=lambda r:(-r[1],r[0]))
        for rank,(u,impressions,_) in enumerate(missing_clicks[:3],1):
            selected[u]=dict(role=role,impressions=impressions,clicks=0,role_median=mid,
                             role_pages=len(group),rank_among_zero_click_offers=rank)
    return selected


def enrich(result, inputs, data, config, previous):
    """Complète les faits natifs. N'écrit ni source ni registre."""
    pages, month = result["pages"], result["month"]
    comparison = inputs.get("portfolio_comparison") or aligned_comparison(previous,result,data.get("gsc",[]))
    rows = comparison.get("pages",[])
    result["portfolio_comparison"] = comparison
    marks = compare_marks(rows)
    for source,key,label in (("gsc","clicks","contribution à l’acquisition"),("behavior","cta_clicks","engagement CTA mesuré")):
        volumes = Counter()
        for row in data.get(source,[]):
            if real(row.get(key)) and row[key]>0:
                volumes[row["url"]] += row[key]
        for rank,(url,_) in enumerate(sorted(volumes.items(),key=lambda item:(-item[1],item[0]))[:3],1):
            marks[url].append(f"{label}, rang {rank}")
    # Une relecture prioritaire requiert une preuve datée, même si le contenu est stable.
    by_url = {r["url"]:r for r in rows}
    extras = defaultdict(list)
    for o in inputs.get("page_observations", []):
        if o.get("url") and o.get("dimension") in DIMS and o.get("fact") and o.get("evidence"):
            extras[o["url"]].append(o)
    sm = result["sources"].get("sitemap", {})
    as_of_snapshot = sm.get("through") if sm.get("through") == sm.get("from") else ""
    snapshots = [(str(r.get("date") or as_of_snapshot or "")[:10],r["url"]) for r in data.get("sitemap", [])]
    latest = max((when for when,_ in snapshots), default="")
    inventory = {u for when,u in snapshots if when == latest}
    result["inventory_source"] = {"source":"sitemap" if inventory else "CMS disponible","date":latest or None}
    prev = {p["url"]:p for p in previous.get("pages",[])}
    redirects = redirect_checks(data,result["sources"])
    opportunities = offer_opportunities(data,extras,inventory,previous,config,redirects)
    queue = {r["url"]:r for r in result["review_queue"]}
    blockers = []
    summary = inputs.get("business_summary") or {}
    result["business_summary"], issues = validate_business(summary)
    blockers.extend(issues)
    result["change_reviews"] = []
    for review in inputs.get("change_reviews", []):
        item = dict(review)
        if item.get("resultat") and not item.get("preuve"):
            item["resultat"] = "Résultat à vérifier."
            blockers.append("Modification assortie d’un résultat sans preuve.")
        result["change_reviews"].append(item)
    for p in pages:
        u, m = p["url"], p["metrics"]
        p["inventory_scope"] = ("portefeuille actif" if u in inventory or
                                (not inventory and p.get("version") and str(p.get("status"))=="200") else
                                "historique ou hors inventaire actif")
        if p["inventory_scope"] == "portefeuille actif" and str(p.get("status","")).startswith(("4","5")):
            p["inventory_scope"] = "URL en erreur dans l’inventaire courant"
        p["review_level"] = review_level(p, month)
        roles = {o["role"] for o in extras[u] if o.get("role") and
                 (not o.get("version") or o["version"] == p.get("version"))}
        if p.get("role") in (None,"inconnu","inconnue") and len(roles)==1:
            p["role"] = next(iter(roles))
            p["role_evidence"] = [o["evidence"] for o in extras[u] if o.get("role")==p["role"] and
                                  (not o.get("version") or o["version"] == p.get("version"))]
        dims = page_dimensions(p,by_url.get(u),month)
        redirect = redirects.get(u)
        p["redirect_check"] = dict(redirect, in_sitemap=u in inventory) if redirect else None
        for o in extras[u]:
            if o.get("version") and o["version"] != p.get("version"):
                continue
            if o["dimension"]=="commercial" and direct_business(o["fact"]) and proxy_business(o.get("source_kind"), o["evidence"]):
                blockers.append(f"{u} : preuve d’acquisition ou de parcours utilisée pour une qualification ou une vente.")
                continue
            dims[o["dimension"]].append(observation(o["fact"],o["evidence"],o.get("action")))
        p["dimensions"] = dims
        selected = list(marks[u])
        if p["verdict"] == "incident confirmé":
            selected.append("incident vérifié")
        if u in config.get("priority_urls", []):
            selected.append("page prioritaire du projet")
        if (m.get("qualified") or 0)>0:
            selected.append("contribution à des demandes qualifiées")
        if p.get("content_change") == "modification du contenu établie":
            selected.append("modification éditoriale établie")
        if p.get("publication") and business_role(p.get("role"),config):
            selected.append("nouvelle publication business documentée")
        if p.get("test_due"):
            selected.append("test arrivé à échéance")
        p["offer_visibility"] = opportunities.get(u)
        if p["offer_visibility"]:
            op = p["offer_visibility"]
            selected.append(f"offre sans clic : {op['impressions']} impressions, médiane {op['role_median']:g} sur {op['role_pages']} pages du même rôle")
            dims["seo"].append(observation(f"{op['impressions']} impressions et 0 clic sur cette offre ; médiane des impressions du rôle : {op['role_median']:g}.",
                                           refs(p,("gsc",))))
        if redirect:
            p["historical_acquisition_reasons"] = list(marks[u])
            dims["seo"].append(observation(f"Adresse redirigée : {redirect['status']}. Les mesures de l’ancienne adresse restent distinctes.",
                                           redirect["evidence"]))
            selected = [r for r in selected if r in {"incident vérifié","test arrivé à échéance"}]
            if not redirect["verified"]:
                selected.append("destination de redirection à vérifier")
            else:
                p["review_level"] = "redirection contrôlée"
        p["priority_reasons"] = selected
        old_verdict = p["verdict"]
        local_actions = [o["action"] for dim in DIMS for o in dims[dim] if o.get("action")]
        delta = by_url.get(u,{}).get("delta")
        if local_actions:
            p["next_check"] = " ".join(dict.fromkeys(local_actions))
            if old_verdict == "mesure incomplète" and dims["seo"]:
                p["verdict"] = "observation de page documentée"
        elif old_verdict not in {"incident confirmé","redirection","disparition à vérifier","objectif observé atteint","objectif observé non atteint","contribution au parcours"}:
            if real(delta) and delta != 0:
                p["verdict"] = "recul d’acquisition" if delta < 0 else "progression d’acquisition"
                p["next_check"] = ("Contrôler les requêtes et les versions sur les deux fenêtres." if delta < 0 else
                                   "Préserver la version observée et vérifier la contribution au parcours.")
            elif p["offer_visibility"]:
                p["verdict"] = "offre visible sans clic"
                p["next_check"] = "Vérifier l’intention des requêtes, les positions, les appareils et la promesse affichée."
            elif p["inventory_scope"] != "portefeuille actif" and not p.get("measured_directly"):
                p["verdict"], p["next_check"] = "historique", "Aucune intervention de page retenue."
            elif dims["parcours"]:
                p["verdict"],p["next_check"] = "parcours observé","Aucune intervention de page retenue."
            else:
                p["verdict"],p["next_check"] = "acquisition observée" if dims["seo"] else "observation limitée","Aucune intervention de page retenue."
        if redirect:
            if not redirect["verified"]:
                p["next_check"] = "Technique : vérifier les réponses HTTP de la redirection et de sa destination."
            elif u in inventory:
                p["next_check"] = "Technique : retirer l’ancienne adresse du sitemap et conserver la destination vérifiée."
            else:
                p["next_check"] = "Conserver la destination HTTP vérifiée et suivre les signaux d’acquisition de l’ancienne adresse."
        prior_page = prev.get(u,{})
        signals = ("clicks","impressions","qualified","leads","pending","won","onward","cta_clicks","errors","pageviews")
        p["reuse_valid"] = (p["review_level"]=="version réutilisée" and p.get("review_key")==prior_page.get("review_key")
                            and (p["version"]==prior_page.get("version") or (p.get("content_fingerprint") and
                                p["content_fingerprint"]==prior_page.get("content_fingerprint") and
                                p.get("content_fingerprint_kind")==prior_page.get("content_fingerprint_kind"))) and not p["review_reasons"]
                            and not set(selected)-set(prior_page.get("priority_reasons", []))
                            and not (real(delta) and delta != 0)
                            and all(m.get(k)==prior_page.get("metrics",{}).get(k) for k in signals)
                            and not extras[u])
        required = bool(selected) and p["review_level"] != "lecture complète" and not p["reuse_valid"]
        p["priority_review_pending"] = required
        if redirect:
            queue.pop(u,None)
            if required:
                blockers.append(f"{u} : contrôle technique ouvert ({', '.join(selected)}).")
        elif required:
            tasks = queue.setdefault(u,dict(url=u,version=p["version"],review_key=p["review_key"],
                                            evidence=p.get("source_refs"),next_check="Relire la version et les signaux prioritaires.",
                                            reasons=list(p["review_reasons"])))
            tasks["reasons"] = list(dict.fromkeys(tasks["reasons"] + selected))
        if dims["seo"] and ("cohorte d entree crm" in normalized(p["next_check"]) or
                           (local_actions and action_family("",p["next_check"]) == "qualification" and
                            p["verdict"] == "mesure incomplète")):
            blockers.append(f"{u} : l’absence CRM masquerait une observation d’acquisition.")
    # Conserver les motifs et les faits propres à chaque page. Porter une instruction
    # transversale une seule fois dans le plan, sans lui attribuer une cause commune.
    actions = defaultdict(list)
    for p in pages:
        p["group_refs"] = []
        action = p["next_check"]
        if not action or action in {"Aucune intervention de page retenue.","Conserver la version et contrôler au prochain cycle."}:
            continue
        family = action_family("",action)
        signature = family or normalized(action)
        actions[signature].append(p)
    shared = []
    for signature, lot in actions.items():
        if len(lot)<2:
            continue
        name = action_family("",lot[0]["next_check"])
        ident = name or "controle-" + sha256(signature.encode()).hexdigest()[:10]
        action = lot[0]["next_check"]
        shared.append({"id":ident,"title":action,"owner":"Technique" if name=="sitemap" else "Consultant",
                       "action":action,"urls":[p["url"] for p in lot]})
        for p in lot:
            p["group_refs"].append(ident)
            p["next_check"] = "Voir le dossier transversal " + ident + "."
    result["shared_page_actions"] = shared
    misses = [p["url"] for p in pages if p["priority_review_pending"]]
    if misses:
        blockers.append(f"{len(misses)} relecture(s) ou contrôle(s) prioritaire(s) à terminer. Consulter le périmètre et les motifs dans la revue.")
    # Une version réutilisée ne vaut couverture complète que si la lecture de référence était complète.
    cov = result["coverage"]
    cov["review_levels"] = dict(Counter(p["review_level"] for p in pages))
    cov["by_scope"] = {}
    for scope in ("portefeuille actif","historique ou hors inventaire actif","URL en erreur dans l’inventaire courant"):
        group = [p for p in pages if p["inventory_scope"]==scope]
        cov["by_scope"][scope] = {"total":len(group),"priority":sum(bool(p["priority_reasons"]) for p in group),
                                  "priority_pending":sum(p["priority_review_pending"] for p in group),
                                  "readings":dict(Counter(p["review_level"] for p in group))}
    result["review_queue"] = sorted(queue.values(),key=lambda r:(not bool(marks[r["url"]]), r["url"]))
    result["validation_blockers"] = list(dict.fromkeys(blockers))


def action_family(title, action, key=""):
    """Familles de travaux communs. Leur regroupement ne vaut jamais accord collectif."""
    words = normalized(" ".join([title or "",action or "",key or ""]))
    if "sitemap" in words:
        return "sitemap"
    if ("crm" in words or "commercial" in words or "qualification" in words) and any(
            s in words for s in ("rapproch","raccord","reli","reconcili","associ","appari","crois","qualifi","correspond")):
        return "qualification"
    if any(s in words for s in ("import crm","import analytics","qualification des demandes","qualifier les demandes",
                                "qualifier les prospects","suivi commercial","cohorte d entree crm",
                                "rapprocher les demandes","prospects distincts","donnees crm")):
        return "qualification"
    if "requet" in words and ("url" in words or "visibilite" in words or "fenetre" in words):
        return "analyse-acquisition"
    return None


def business_rank(t):
    family = action_family(t.get("title"),t.get("action"),t.get("key"))
    if family == "sitemap" or t.get("key","").startswith("import-"):
        return 9
    if family == "qualification" or t.get("kind") in {"acquisition","distribution","experience"}:
        return 1
    if t.get("kind") == "incident" and t.get("confirmed"):
        return 0
    return 3


def transversal(pages, tickets):
    groups, alerts = {}, []
    choices = defaultdict(list)
    domains = {
        "qualification": ("Relier les demandes aux entrées et à leur qualification","Mesure et responsable commercial"),
        "sitemap": ("Contrôler les URL techniques du sitemap","Technique"),
        "analyse-acquisition": ("Examiner les variations de visibilité par URL","Consultant SEO"),
    }
    def group(key, title, owner):
        return groups.setdefault(key, {"id":key,"title":title,"owner":owner,"urls":[],"ticket_ids":[],"observations":[]})
    for t in tickets:
        family = t.get("work_group") or action_family(t.get("title"),t.get("action"),t.get("key"))
        signature = normalized(t.get("action",""))
        if signature and not t.get("deployed_on"):
            choices[signature].append(t["id"])
        if not family:
            continue
        title, owner = domains.get(family,(family, t["owner"]))
        g = group(family,title,owner)
        g["urls"].extend(t["urls"])
        g["ticket_ids"].append(t["id"])
        g["observations"].append({"fact":t["fact"],"preuve":t["proof"]})
    for p in pages:
        family = action_family("",p.get("next_check",""))
        if family in domains:
            group(family,*domains[family])["urls"].append(p["url"])
    for ids in choices.values():
        if len(ids)>1:
            alerts.append("Même intervention proposée par plusieurs dossiers : " + ", ".join(ids))
    for g in groups.values():
        g["urls"] = sorted(set(g["urls"]))
        g["ticket_ids"] = sorted(set(g["ticket_ids"]))
        if len(g["ticket_ids"])>1:
            alerts.append(f"Travaux apparentés regroupés dans {g['id']} ({len(g['ticket_ids'])} dossiers).")
    return list(groups.values()), alerts
