"""Résultats par URL sur les fenêtres documentées du registre, indépendants de la roadmap."""
from collections import Counter
from calendar import monthrange
from datetime import date
from math import isfinite
from urllib.parse import urlsplit


METRICS = {"rate":"Demandes qualifiées / entrées éligibles", "onward_rate":"Passages vers l’offre / visites",
           "completion_rate":"Formulaires terminés / commencés", "assists":"Demandes assistées",
           "clicks":"Clics Google", "impressions":"Impressions Google", "qualified":"Demandes qualifiées",
           "leads":"Demandes reçues", "onward":"Passages vers l’offre", "won":"Ventes attribuées",
           "visits":"Visites", "cta_clicks":"Clics sur l’appel à l’action"}
RATES = {"rate","onward_rate","completion_rate","ctr"}


def numeric(x):
    return type(x) in (int,float) and isfinite(x)


def import_role_results(analysis, inputs):
    """Une mesure de rôle indépendante garde son producteur, ses dates et son périmètre."""
    month=analysis["month"]
    pages={p["url"]:p for p in analysis["pages"]}
    supplemental={}
    seen=Counter(r.get("url") for r in inputs.get("page_role_results",[]) if isinstance(r,dict))
    for row in inputs.get("page_role_results",[]):
        try:
            url=row["url"]
            if seen[url]!=1 or not all(isinstance(row.get(k),str) and row[k].strip()
                    for k in ("url","role","metric","unit","status","source","scope","evidence")):
                raise ValueError("identité, source, portée ou preuve absente ou dupliquée")
            start,end=date.fromisoformat(row["from"]),date.fromisoformat(row["through"])
            if start>end or start.isoformat()[:7]!=month or end.isoformat()[:7]!=month or end.isoformat()>str(analysis["asof"])[:10]:
                raise ValueError("fenêtre incompatible avec la période ou la date d’édition")
            v=row["value"]
            if row["evidence"] in inputs.get("invalid_evidence",[]):
                raise ValueError("pièce locale absente ou invalide")
            if v is not None and not numeric(v):
                raise ValueError("valeur numérique ou null attendue")
            from portefeuille import direct_business,proxy_business
            if (v is not None and direct_business(row["metric"]) and not row["metric"].lower().startswith(("clic","vue","impression"))
                    and proxy_business(row["source"],row["source"]+" "+row["evidence"])):
                raise ValueError("preuve indirecte pour une mesure commerciale")
            normalized={k:row[k] for k in ("role","metric","unit","status","source","scope","evidence","from","through","value")}
            normalized["limit"]=row.get("limit") or ""
            if row.get("target") is not None:
                if not numeric(row["target"]) or row.get("direction","min") not in {"min","max"}:
                    raise ValueError("cible ou direction invalide")
                normalized.update(target=row["target"], direction=row.get("direction","min"))
            baseline=row.get("baseline") or {}
            if baseline and row.get("comparable") is True:
                prior_start,prior_end=date.fromisoformat(baseline["from"]),date.fromisoformat(baseline["through"])
                civil=start.day==prior_start.day==1 and end.day==monthrange(end.year,end.month)[1] and prior_end.day==monthrange(prior_end.year,prior_end.month)[1]
                adjacent=(start.year*12+start.month)-(prior_start.year*12+prior_start.month)==1
                if (prior_start<=prior_end<start and (prior_start.year,prior_start.month)==(prior_end.year,prior_end.month)
                        and adjacent and (civil or (prior_start.day,prior_end.day)==(start.day,end.day))
                        and baseline.get("source")==row["source"] and baseline.get("scope")==row["scope"]
                        and numeric(baseline.get("value"))):
                    normalized["baseline"]=dict(baseline)
            if url in pages:
                pages[url]["role_result"]=normalized
            else:
                supplemental[url]=normalized
        except (ValueError,KeyError,TypeError) as err:
            analysis.setdefault("validation_blockers",[]).append(f"Indicateur de rôle à vérifier : {err}.")
    analysis["supplemental_role_results"]=supplemental


def quantity(value, metric=None):
    if not numeric(value):
        return "—"
    if metric in RATES:
        return f"{100*value:.2f}".rstrip('0').rstrip('.').replace('.',',')+" %"
    return f"{value:g}".replace('.',',')


def role_result(page):
    observed=page.get("role_result")
    if observed:
        value=observed["value"]
        baseline=observed.get("baseline")
        shown=quantity(value)
        if baseline:
            shown=f"{quantity(baseline['value'])} → {shown}"
        unit=observed["unit"]
        if value==1 and unit in {"clics","candidatures","questionnaires","dossiers","demandes","vues","formulaires","utilisations"}:
            unit=unit[:-1]
        result_text=f"{shown} {unit}" if numeric(value) else "valeur inconnue"
        reading=(f"{observed['metric']} : {result_text}. {observed['status']} · "
                 f"{observed['source']} · {observed['scope']}.")
        status = "Mesuré, sans cible" if numeric(value) else "Non mesuré"
        if numeric(value) and numeric(observed.get("target")):
            hit=value>=observed["target"] if observed["direction"]=="min" else value<=observed["target"]
            status="Cible atteinte" if hit else "Cible non atteinte"
            reading+=f" {status} (cible {quantity(observed['target'])} {observed['unit']})."
        return dict(metric=observed["metric"],label=observed["metric"],value=value,target=observed.get("target"),
                    status=status,reading=reading,
                    reported=observed)
    metrics = page.get("metrics") or {}
    kpi = page.get("kpi") or {}
    goal = page.get("goal") or {}
    metric = goal.get("metric") or kpi.get("metric")
    role = str(page.get("role") or "").casefold()
    if not goal.get("metric") and (not metric or (metric=="rate" and kpi.get("origin")=="reconstruit selon le rôle")):
        if role in ("orientation","guide","tutoriel","passerelle"):
            metric = "onward_rate"
        elif role in ("formulaire","candidature"):
            metric = "completion_rate"
        elif role=="comparatif":
            metric = "assists"
        elif role in ("offre","service","commercial","commerciale","produit","tarifs","devis"):
            metric = "rate"
        else:
            metric = None
    if not metric:
        return {"metric":None,"label":"Indicateur de rôle à préciser","status":"Indéterminé","reading":"Indicateur de rôle à préciser."}
    value = kpi.get("value") if kpi.get("metric")==metric else None
    if value is None:
        value = metrics.get(metric)
    label = METRICS.get(metric,metric)
    target = goal.get("target") if goal.get("metric")==metric else None
    status = "Non mesuré"
    if numeric(value):
        status = "Mesuré, sans cible"
        if numeric(target):
            direction = goal.get('direction','min')
            if direction not in ('min','max') or page.get('limits') or (page.get("measured_version") and page.get("version")!=page["measured_version"]):
                status = "Atteinte à vérifier"
            else:
                hit = value <= target if direction=='max' else value >= target
                status = "Cible atteinte" if hit else "Cible non atteinte"
    reading = f"{label} : {quantity(value,metric)}"
    if numeric(target):
        operator = {"min":"≥","max":"≤"}.get(goal.get("direction","min"),"")
        reading += f" (cible {operator} {quantity(target,metric)})"
    reading += f" · {status.lower()}."
    if not numeric(value):
        count_key = {"rate":"qualified","onward_rate":"onward","completion_rate":"completions"}.get(metric)
        if count_key and numeric(metrics.get(count_key)):
            count_label = {"qualified":"demandes qualifiées","onward":"passages","completions":"formulaires terminés"}[count_key]
            reading += f" Volume observé : {quantity(metrics[count_key])} {count_label}."
    activity = []
    for key,noun in (("pageviews","vues de page"),("cta_clicks","clics sur l’appel à l’action")):
        if key!=metric and numeric(metrics.get(key)):
            activity.append(f"{quantity(metrics[key])} {noun}")
    if activity:
        reading += " Activité mesurée : " + ", ".join(activity) + "."
    return {"metric":metric,"label":label,"value":value,"target":target,"status":status,"reading":reading,"activity":activity}


def build_results(analysis):
    pages = {p['url']:p for p in analysis.get('pages',[])}
    comparison = analysis.get("portfolio_comparison") or {}
    rows = {r["url"]:r for r in comparison.get("pages",[])}
    supplemental=analysis.get("supplemental_role_results") or {}
    results = {}
    for url in sorted(set(pages)|set(rows)|set(supplemental)):
        page = pages.get(url,{"role_result":supplemental.get(url)})
        row = rows.get(url,{})
        old, new = row.get("before"), row.get("after")
        old = old if numeric(old) and old >= 0 else None
        new = new if numeric(new) and new >= 0 else None
        status = row.get("statut")
        delta = None
        if not rows:
            new = (page.get("metrics") or {}).get("clicks")
            group = "Non comparable"
        elif not row:
            group = "Hors comparaison"
        elif status=="comparable" and numeric(old) and numeric(new):
            delta = new-old
            group = "Gain" if delta>0 else "Perte" if delta<0 else "Stable"
        else:
            group = {"entrante":"Entrante","sortante":"Sortante","sans ligne":"Sans ligne"}.get(status,"Non comparable")
        role=(page.get("role_result") or {}).get("role") or page.get("role") or "à préciser"
        results[url] = dict(url=url,registry_page=url in pages,role=role,old=old,new=new,delta=delta,
                            group=group,kpi=role_result(page),scope=page.get("inventory_scope"))
    return results


def click_reading(row):
    return f"{quantity(row['old'])} → {quantity(row['new'])}"


def change_reading(row):
    if numeric(row["delta"]):
        return f"{row['delta']:+g}" if row["delta"] else "0"
    return row["group"]


def sample_rows(results, priority_urls=()):
    selected = []
    for status in ("Cible non atteinte","Cible atteinte"):
        selected += [r for r in results.values() if r["kpi"]["status"]==status][:1]
    imported = [r for r in results.values() if r["kpi"].get("reported")]
    selected += [r for r in imported if r["url"] in priority_urls][:2]
    moves = [r for r in imported if r["kpi"]["reported"].get("baseline") and numeric(r["kpi"]["value"]) and
             r["kpi"]["value"]!=r["kpi"]["reported"]["baseline"]["value"]]
    # Les changements du résultat métier doivent rester lisibles à côté des variations de clics.
    outcomes = {"ventes","demandes","dossiers","candidatures","questionnaires","prospects","achats","inscriptions"}
    moves.sort(key=lambda r:r["kpi"]["reported"]["unit"].casefold() not in outcomes)
    selected += moves[:1]
    cohorts = {}
    for r in imported:
        o=r["kpi"]["reported"]
        if numeric(o["value"]) and o["value"]>0:
            cohorts.setdefault(tuple(o[k] for k in ("metric","unit","source","scope","from","through")),[]).append(r)
    if cohorts:
        cohort=max(cohorts.values(),key=len)
        selected.append(max(cohort,key=lambda r:r["kpi"]["value"]))
    for group,limit in (("Perte",2),("Gain",2),("Stable",1),("Entrante",1),("Sortante",1),("Sans ligne",1),("Non comparable",2)):
        rows = [r for r in results.values() if r["group"]==group]
        rows.sort(key=lambda r:(-abs(r["delta"] or 0),-(r["new"] or 0),r["url"]))
        selected += rows[:limit]
    return list({r["url"]:r for r in selected}.values())


def page_link(url):
    address=urlsplit(url)
    path=address.path or "/"
    if address.query:
        path+="?"+address.query
    label=(address.netloc+path).replace("[","\\[").replace("]","\\]")
    return f"[{label}](<{url}>)" if address.scheme in ("http","https") else label


def result_summary(results):
    scope = [r for r in results.values() if r["group"]!="Hors comparaison"]
    counts = Counter(r["group"] for r in scope)
    paired = [r for r in scope if numeric(r["delta"])]
    if paired:
        gains = sum(max(0,r["delta"]) for r in paired)
        losses = sum(min(0,r["delta"]) for r in paired)
        change = gains+losses
        first = (f"Sur {len(paired)} URL comparables : {counts['Gain']} en hausse (+{gains:g} clics), "
                 f"{counts['Perte']} en baisse ({losses:g} clics), {counts['Stable']} sans variation. "
                 f"Total comparable : {sum(r['old'] for r in paired):g} → {sum(r['new'] for r in paired):g} clics ({change:+g}).")
    else:
        first = "Aucune évolution de clics établie entre deux fenêtres comparables."
    details = [f"{counts[g]} {label}" for g,label in (("Entrante","avec une ligne seulement en M"),("Sortante","avec une ligne seulement en M−1"),
               ("Sans ligne","sans ligne sur les deux périodes"),("Non comparable","sans référence comparable")) if counts[g]]
    if details:
        first += f" {len(scope)-len(paired)} URL non comparables : "+", ".join(details)+"."
    outside = len(results)-len(scope)
    if outside:
        first += f" {outside} autres URL du registre sont hors du périmètre de cette comparaison."
    supplemental = sum(not r["registry_page"] for r in scope)
    if supplemental:
        first += f" La comparaison inclut {supplemental} URL sans fiche dans l’inventaire du mois."
    return first


def role_summary(results):
    scope = [r["kpi"] for r in results.values() if r["group"] != "Hors comparaison"]
    if not scope:
        return "Aucune page documentée dans ce périmètre."
    counts = Counter(r["status"] for r in scope)
    measured = sum(numeric(r.get("value")) for r in scope)
    if not measured:
        observed = sum(bool(r.get("activity")) for r in scope)
        return (f"Sur ces {len(scope)} URL, aucune valeur du principal indicateur de rôle n’est établie."
                + (f" Les vues de page ou clics sur l’appel à l’action sont disponibles pour {observed} URL." if observed else ""))
    if counts["Mesuré, sans cible"]==measured:
        return f"Indicateur de rôle mesuré sur {measured}/{len(scope)} URL. Aucune cible chiffrée documentée pour ces mesures."
    return (f"Indicateur de rôle mesuré sur {measured}/{len(scope)} URL. "
            f"Cible atteinte : {counts['Cible atteinte']}, non atteinte : {counts['Cible non atteinte']}, "
            f"atteinte à vérifier : {counts['Atteinte à vérifier']}, mesure sans cible : {counts['Mesuré, sans cible']}.")


def work_reference(ticket,results):
    urls=ticket.get("remaining_check_urls") or ticket["urls"]
    group=[results[u] for u in urls if u in results]
    goal=ticket.get("objective") or {}
    baseline = ""
    if goal.get("metric") and numeric(goal.get("baseline")):
        baseline = f"{METRICS.get(goal['metric'],goal['metric'])} · référence {quantity(goal['baseline'],goal['metric'])}. "
    if not group:
        return baseline.strip() or "Référence propre à la page à établir."
    if len(group)==1:
        r=group[0]
        reading=r["kpi"]["reading"]
        if numeric(r["old"]) or numeric(r["new"]):
            reading+=f" Clics M−1 → M : {click_reading(r)}."
        return baseline + reading
    measured=sum(numeric(r['kpi'].get("value")) for r in group)
    paired=[r for r in group if numeric(r["delta"])]
    result=f"Indicateur de rôle mesuré sur {measured}/{len(group)} URL."
    if paired:
        result+=f" Clics sur les {len(paired)} URL comparables : {sum(r['old'] for r in paired):g} → {sum(r['new'] for r in paired):g}."
    return baseline + result
