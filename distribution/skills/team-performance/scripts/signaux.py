"""Signaux descriptifs hors CRM. Le rôle, le contexte et la fenêtre restent explicites.

Les quantités d'acquisition, d'intention et de parcours ont des dénominateurs
différents. Les observations de contenu décrivent uniquement la version capturée.
Aucun de ces signaux ne démontre un gain commercial ou ne modifie un brief.
"""
from collections import Counter, defaultdict
from math import isfinite
from statistics import median


def number(value):
    return type(value) in (int,float) and isfinite(value)


def period(source):
    a, b = source.get("effective_from"), source.get("effective_through")
    return f"{a} au {b}" if a and b else None


def item(dimension, trait, context, dates, rows, groups, conclusion, alt, test, contrary, excluded, sources, status="signal exploratoire"):
    return dict(dimension=dimension, trait=trait, context=context, periode=dates, cohort_urls=[p["url"] for p in rows],
                groups=groups, status=status, conclusion=conclusion, alternative=alt, next_test=test,
                counterexamples=contrary, exclusions=excluded, preuves=sources,
                population={"admissibles":len(rows),"exclues":len(excluded)})


def ratio_groups(rows):
    ranking = sorted(rows,key=lambda x:(x[1]/x[2],x[0]["url"]))
    rates = [x[1]/x[2] for x in ranking]
    med = median(rates)
    totals = {"pages":len(rows), "numérateur":sum(x[1] for x in rows),"dénominateur":sum(x[2] for x in rows),
              "médiane des taux par page":med,"minimum":rates[0],"maximum":rates[-1]}
    # Une page sous la médiane est un cas contraire à une généralisation du meilleur résultat.
    contrary = [x[0]["url"] for x in ranking if x[1]/x[2] < med]
    return totals,contrary


def acquisition(pages, context, result):
    comp = result.get("portfolio_comparison",{})
    values = {r["url"]:r for r in comp.get("pages",[]) if number(r.get("delta")) and number(r.get("before")) and number(r.get("after"))}
    valid = [p for p in pages if p["url"] in values]
    if len(valid)>=2:
        deltas=[values[p["url"]]["delta"] for p in valid]
        nup,ndown=sum(n>0 for n in deltas),sum(n<0 for n in deltas)
        sign=1 if sum(deltas)>=0 else -1
        contrary=[p["url"] for p,v in zip(valid,deltas) if v*sign<=0]
        periods = [comp.get("reference"),comp.get("periode")]
        if all(periods):
            yield item("acquisition","Évolution des clics à périmètre comparable",context,periods,valid,
                       {"progression":nup,"recul":ndown,"stables":len(deltas)-nup-ndown,
                        "clics avant":sum(values[p["url"]]["before"] for p in valid),
                        "clics après":sum(values[p["url"]]["after"] for p in valid),"variation médiane":median(deltas)},
                       f"Sur {len(valid)} pages comparables, {ndown} perdent des clics, {nup} en gagnent et "
                       f"{len(deltas)-nup-ndown} restent stables. Variation cumulée : {sum(deltas):+g} clics.",
                       "La saison ou le mélange de requêtes peut expliquer une partie du mouvement.",
                       "Comparer requêtes, positions et appareils sur les pages en recul et celles qui progressent.",
                       contrary,[p["url"] for p in pages if p not in valid],["portfolio_comparison.pages"])
            return
    dates = period(result["sources"].get("gsc",{}))
    rows = [(p,p["metrics"].get("clicks"),p["metrics"].get("impressions")) for p in pages]
    rows = [(p,n,d) for p,n,d in rows if number(n) and number(d) and 0<=n<=d and d>0]
    if len(rows)>=2 and dates:
        stats,contrary=ratio_groups(rows)
        valid=[p for p,_,_ in rows]
        yield item("acquisition","Clics et impressions des pages du même rôle",context,dates,valid,stats,
                   f"{stats['numérateur']} clics pour {stats['dénominateur']} impressions sur {len(rows)} pages. "
                   f"CTR médian par page : {stats['médiane des taux par page']:.1%}.",
                   "La position et la part de recherches de marque peuvent expliquer les écarts.",
                   "Comparer les CTR à position, appareil et intention comparables au cycle suivant.",contrary,
                   [p["url"] for p in pages if p not in valid],["gsc#rows"])


def intentions(pages, context, result):
    dates=period(result["sources"].get("gsc",{}))
    counts={}
    all_tags=Counter()
    for p in pages:
        data=p.get("ventilations_gsc",{})
        rows=data.get("requetes") or []
        if not rows or data.get("ecart_grain") or any(not number(r.get("impressions")) for r in rows):
            continue
        total=sum(r["impressions"] for r in rows)
        if not total:
            continue
        by_tag=Counter()
        for r in rows:
            for tag in set(r.get("intentions",[]))-{"inconnu","inconnue"}:
                by_tag[tag]+=r["impressions"]
        counts[p["url"]]=total,by_tag
        all_tags.update(by_tag)
    if not dates or len(counts)<2:
        return
    for tag,_ in all_tags.most_common(3):
        rows=[(p,counts[p["url"]][1][tag],counts[p["url"]][0]) for p in pages if p["url"] in counts]
        stats,contrary=ratio_groups(rows)
        valid=[p for p,_,_ in rows]
        with_tag=sum(n>0 for _,n,_ in rows)
        yield item("intention",f"Requêtes visibles classées « {tag} »",context,dates,valid,stats,
                   f"Sur {len(rows)} pages, {with_tag} ont des impressions de requêtes visibles classées « {tag} ». "
                   f"{stats['numérateur']} des {stats['dénominateur']} impressions ventilées portent cette intention.",
                   "Le lexique peut manquer un sens et Search Console omet certaines requêtes. Une requête peut porter plusieurs intentions.",
                   "Relire les requêtes classées et inconnues, puis répéter la comparaison sur une nouvelle période.",
                   contrary,[p["url"] for p in pages if p not in valid],["gsc.breakdowns.requetes"])


def parcours(pages, context, result):
    available=False
    for src,numerator,denominator,label in (
            ("analytics","onward","visits","Passages vers l’offre par visite"),
            ("analytics","completions","form_starts","Finalisations par début de formulaire"),
            ("behavior","cta_clicks","cta_views","Événements de clic par exposition au CTA")):
        dates=period(result["sources"].get(src,{}))
        rows=[(p,p["metrics"].get(numerator),p["metrics"].get(denominator)) for p in pages]
        rows=[(p,n,d) for p,n,d in rows if number(n) and number(d) and d>0 and n>=0]
        if len(rows)<2 or not dates:
            continue
        available=True
        stats,contrary=ratio_groups(rows)
        valid=[p for p,_,_ in rows]
        yield item("parcours",label,context,dates,valid,stats,
                   f"{stats['numérateur']} événements pour {stats['dénominateur']} unités d’entrée sur {len(rows)} pages. "
                   f"Rapport médian par page : {stats['médiane des taux par page']:.1%}.",
                   "Les emplacements, répétitions d’événement, sources de trafic ou règles de consentement peuvent différer.",
                   "Vérifier les définitions d’événements et instrumenter un même emplacement sur une cohorte comparable.",
                   contrary,[p["url"] for p in pages if p not in valid],[f"{src}#rows"])
    observed=[p for p in pages if number(p["metrics"].get("pageviews"))]
    dates=period(result["sources"].get("behavior",{}))
    if not available and len(observed)>=2 and dates:
        views=sum(p["metrics"]["pageviews"] for p in observed)
        yield item("parcours","Suite de visite à instrumenter",context,dates,observed,{"pages":len(observed),"vues":views},
                   f"{views} vues sont mesurées sur {len(observed)} pages. Le passage à l’étape suivante reste inconnu.",
                   "Un visiteur peut voir une même page plusieurs fois.",
                   "Mesurer une transition définie, avec son exposition et sa destination, sur les pages de cette cohorte.",
                   [],[p["url"] for p in pages if p not in observed],["behavior#rows"],status="indécidable")


def contenu(pages, context, result):
    # Une présence et une absence doivent toutes deux provenir d'une version effectivement inspectée.
    labels=sorted({k for p in pages for k,v in p.get("content_snapshot",{}).get("traits",{}).items() if type(v) is bool})
    traits=[(label,lambda p,k=label:p.get("content_snapshot",{}).get("traits",{}).get(k)) for label in labels]
    if not traits:
        traits=[("Titre formulé en question",lambda p:("?" in p["content_snapshot"]["title"]) if p.get("content_snapshot",{}).get("title") else None)]
    for label,getter in traits:
        observations=defaultdict(list)
        for p in pages:
            if p.get("version") and p.get("status")=="200" and p.get("content_snapshot",{}).get("date") and type(getter(p)) is bool:
                observations[p["content_snapshot"]["date"]].append((p,getter(p)))
        for captured,rows in sorted(observations.items()):
            if len(rows)<2:
                continue
            valid=[p for p,v in rows]; count=sum(v for p,v in rows)
            yield item("contenu",label,context,captured,valid,{"présent":count,"absent":len(rows)-count},
                       f"Le trait « {label} » est présent sur {count} des {len(rows)} versions observées ensemble.",
                       "Le choix éditorial peut répondre à des publics ou à des sujets différents.",
                       "Si ce trait répond à une hypothèse métier, conserver un témoin et ne modifier que ce trait sur une autre cohorte.",
                       [p["url"] for p,v in rows if not v],[p["url"] for p in pages if p not in valid],["cms/versions · versions datées"])


def enrichir_signaux(analysis):
    groups=defaultdict(list)
    unknown=[]
    for p in analysis["pages"]:
        role=p.get("role")
        if not role or role in ("inconnu","inconnue") or str(p.get("status")) in ("404","410"):
            unknown.append(p["url"])
            continue
        ctx=tuple((k,str(p[k])) for k in ("role","offer","audience","language","age_band","context") if p.get(k))
        groups[ctx].append(p)
    families={"acquisition":acquisition,"intention":intentions,"parcours":parcours,"contenu":contenu}
    produced=Counter()
    for key,pages in groups.items():
        if len(pages)<2:
            continue
        for name,func in families.items():
            for pattern in func(pages,dict(key),analysis):
                analysis["patterns"].append(pattern)
                produced[name]+=1
    analysis["pattern_limits"]={"url_hors_cohortes_de_role":sorted(unknown),"familles":{name:produced[name] for name in families},
            "controle":"Même rôle, même fenêtre et mêmes contextes documentés. Les caractéristiques non renseignées restent des limites."}
