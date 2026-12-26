const legendes={
 redaction:"Première version complète d’un article. Les textes fournis et les changements de titre sont comptés à part.",
 page:"Première rédaction d’une page commerciale, y compris une première version remplacée plus tard.",
 reecriture:"Chaque contenu repris en profondeur compte une fois sur la période. Une version annulée reste identifiable.",
 optimisation:"Chaque page concernée par une amélioration vérifiée compte une fois sur la période.",
 validation:"Accord documenté sur une version précise du texte. La fiche indique la source de la validation.",
 publication:"Première publication connue, articles et pages commerciales réunis. La fiche précise si la date est celle annoncée par le site.",
 attente:"Stock en attente à la fin de chaque période. Un même contenu peut rester ouvert pendant plusieurs semaines.",
 brief:"Premier brief documenté pour le contenu. Les versions successives ne créent pas de brief supplémentaire.",
 reprise:"Contenu déjà rédigé au moment de la prise en charge. L’intégration et les corrections restent visibles.",
 preparation:"Une préparation arrêtée avant le premier texte complet est exclue des rédactions."
};
const principal=["redaction","page","reecriture","optimisation","validation","publication","attente","brief"];
const titreEtape={Publication:"Mise en ligne du site",redaction:"Rédaction",page:"Rédaction commerciale",reecriture:"Réécriture",optimisation:"Optimisation",validation:"Validation",publication:"Publication",attente:"Attente",brief:"Brief",reprise:"Reprise",preparation:"Préparation"};
const plural=(n,a,b)=>n+" "+(n===1?a:b);
const stats=(n,t)=>t==="redaction"?plural(n,"article rédigé","articles rédigés"):t==="publication"?plural(n,"publication","publications"):t==="brief"?plural(n,"brief","briefs"):plural(n,"contenu","contenus");
const dedupe=xs=>[...new Set(xs)];
const mois=x=>new Date(x+"T12:00:00Z").toLocaleDateString("fr-FR",{month:"long",timeZone:"UTC"});
const lundi=(t,add)=>add(t,-((new Date(t+"T12:00:00Z").getUTCDay()+6)%7));
function periodes(u,unite=u.s.unite){
 const {debut,fin,add,s,range}=u,dates=[];
 const mode=unite==="semaine",premier=mode?lundi(debut,add):debut.slice(0,7)+"-01";
 for(let d=premier;d<=fin;){
  const next=mode?add(d,7):add(d,32).slice(0,7)+"-01";
  const du=d<debut&&!["global","tout"].includes(s.duree)?debut:d;
  const au=next>fin?fin:add(next,-1);
  dates.unshift({du,au,label:mode?range(du,au,true):mois(du)+" · "+range(du,au),incomplet:add(au,1)<next});d=next;
 }
 return dates;
}
export function liste(u,cat=u.s.categorie,du=u.debut,au=u.fin,filtres=true){
 const {d,s,normal}=u;
 const valides=[];
 for(const c of d.contenus){
  if(filtres&&((s.genre!=="tous"&&s.genre!==c.genre)||(s.etat!=="tous"&&s.etat!==c.statut)||
     !normal([c.titre,c.mot,c.url].join(" ")).includes(normal(s.contenu.trim()))))continue;
  const dates=c.etapes.filter(e=>e.type===cat&&e.date<=au&&(cat==="attente"?(!c.finAttente||c.finAttente>au):e.date>=du));
  if(dates.length)valides.push({...c,quand:dates.at(-1).date,comptes:dates.length});
 }
 return valides.sort((a,b)=>b.quand.localeCompare(a.quand)||a.titre.localeCompare(b.titre,"fr"));
}
function lignes(u,contenus){
 const {esc,date,icon}=u;
 return contenus.map(c=>`<button class="work-line" data-open="contenu" data-id="${esc(c.id)}">
 <time datetime="${c.quand}">${date(c.quand)}</time><span>${esc(c.titre)}</span>
 <small class="${c.statut==="Publié"?"gain":c.statut.includes("Annulé")?"loss":"muted"}">${esc(c.statut)}</small>${icon("right",15)}</button>`).join("");
}
export function resumeProduction(u){
 const {s,date,ligne,go,icon,esc}=u;
 const groupes=periodes(u,"semaine");
 return `<section class="recent">${ligne("Production éditoriale",go("travail","Toutes les semaines"))}
 <div class="recent-work">${groupes.slice(0,2).map(p=>{
  const travaux=liste(u,"redaction",p.du,p.au,false);
  return `<div><span class="date">${esc(p.label)}</span><h3>${stats(travaux.length,"redaction")}</h3>
  <button data-prod="redaction" data-week="${p.du}" class="latest-title">${esc(travaux.length===1?travaux[0].titre:"Voir les titres")}${icon("right",15)}</button></div>`;
 }).join("")}<div><span class="date">${u.range(u.debut,u.fin)}</span><h3>${stats(liste(u,"publication",u.debut,u.fin,false).length,"publication")}</h3>
 <button data-prod="publication" class="text-link">Articles et pages ${icon("right",15)}</button></div></div></section>`;
}
export function production(u){
 const {d,s,esc,date,range,ligne,titre,bouton,options,filtre,valeurs,lien,icon,interne}=u;
 const cat=s.categorie;
 const groupes=periodes(u).map(p=>({...p,lignes:liste(u,cat,p.du,p.au)}));
 const maximum=Math.max(...groupes.map(p=>p.lignes.length),1);
 const total=liste(u);
 const statuts=Object.fromEntries(dedupe(d.contenus.map(c=>c.statut)).map(k=>[k,k]));
 const genres=Object.fromEntries(dedupe(d.contenus.map(c=>c.genre)).map(k=>[k,k==="Article"?"Articles":k==="Page commerciale"?"Pages commerciales":k]));
 const compteur=t=>liste(u,t).length;
 const extras=["reprise","preparation"];
 const detail=cat==="redaction"?Object.keys(statuts).map(x=>[x,total.filter(c=>c.statut===x).length]).filter(x=>x[1]).map(([a,n])=>n+" "+(n>1?({"Publié":"publiés","Non publié":"non publiés","Brouillon interne":"brouillons internes"}[a]||a.toLowerCase()):a.toLowerCase())).join(" · "):"";
 const actifs=groupes.filter(g=>g.lignes.length);
 const label=cat==="redaction"?"Articles rédigés":d.categories[cat];
 const tousReplies=actifs.length>0&&actifs.every(p=>s.fermes.includes(p.du));
 return `<div class="home-title work-head">${titre("Production éditoriale","Du "+range(groupes.at(-1).du,u.fin,true)+" "+u.fin.slice(0,4)+" · "+d.domaine)}
 ${bouton("Exporter en CSV","actCsv","btn","download")}</div>
 <div class="work-source work-scope"><span>${interne?"Vue consultant · Travaux internes inclus":"Vue client · Contenus publiés et non publiés"} · Décompte provisoire</span>${lien("couverture","","Historique incomplet")}</div>
 <div class="outils">${valeurs("unite",{semaine:"Semaine",mois:"Mois"},"Regroupement")}
 ${options("genre",{tous:"Tous les formats",...genres},"Format")}${options("etat",{tous:"Tous les statuts",...statuts},"Statut actuel")}
 ${filtre("contenu","Chercher un titre…")}</div>
 <div class="work-types compteurs">${principal.map(k=>`<button data-set="categorie" data-value="${k}" aria-pressed="${cat===k}"><span>${esc(d.categories[k])}</span><strong>${compteur(k)}</strong></button>`).join("")}</div>
 <div class="suivi-bar">${extras.map(t=>`<button data-set="categorie" data-value="${t}" aria-pressed="${cat===t}">${esc(d.categories[t])} · ${compteur(t)}</button>`).join("")}${lien("methode","","Règles de comptage")}</div>
 <div class="production-intro"><h2>${esc(label)} <span>${total.length}</span></h2><p>${esc(legendes[cat])}</p>
 ${detail?`<small>${esc(detail)}</small>`:""}</div>
 <div class="weekly-plot" style="grid-template-columns:repeat(${groupes.length},minmax(0,1fr))" role="group" aria-label="Ouvrir le détail d’une période">
 ${[...groupes].reverse().map(p=>{
  const n=p.lignes.length;
  const a=p.label+" · "+stats(n,cat);
  return `<button data-week="${p.du}" aria-label="${esc(a)}" title="${esc(a)}" class="${p.incomplet?"partial":""}">
   <span class="bar-stack"><b>${n}</b><span class="week-bar ${n?"":"zero"}" style="height:${Math.max(2,100*n/maximum)}%"></span></span>
   <span class="week-label">${s.unite==="semaine"?`<span>${Number(p.du.slice(-2))}</span> <span>${date(p.du).split(" ").at(-1)}</span>`:mois(p.du)}</span>
  </button>`;
 }).join("")}</div>
 <section class="work-list">${ligne(s.unite==="semaine"?"Semaine par semaine":"Mois par mois",actifs.length?bouton(tousReplies?"Tout déplier":"Tout replier","accordion"):bouton("Effacer les filtres","resetProd"))}
 ${groupes.map(p=>{
  const n=p.lignes.length;
  const texte=`<span>${esc(p.label)}${p.incomplet?'<small class="now">En cours</small>':""}</span>`;
  if(!n)return `<div class="week empty-week" tabindex="-1" data-period="${p.du}">${texte}<span>Aucun élément confirmé</span></div>`;
  return `<details data-period="${p.du}" class="week" ${s.fermes.includes(p.du)?"":"open"}><summary>${icon("right",16)}${texte}<span>${stats(n,cat)}</span></summary>
     <div class="work-items">${lignes(u,p.lignes)}</div></details>`;
 }).join("")}</section>
 <p class="source">Le relevé porte sur les pièces retrouvées. Les lignes sans preuve de travail ne comptent pas. Une valeur nulle ne garantit pas qu’il n’y a eu aucune activité.</p>
 ${interne&&d.anciens?.length?`<section>${ligne("Ancien blog",lien("ancien","","Voir les "+d.anciens.length+" titres"))}<p class="reading">Les textes retirés en septembre figurent séparément. La date affichée dans l’ancien blog ne suffit pas à dater leur rédaction.</p></section>`:""}`;
}
export function refInterne(u,t){
 if(!u.interne||!t)return "";
 const {date,esc,icon}=u;
 const lignes=[];
 if(t.session){
  lignes.push(`<b>${esc(t.nature)} · ${esc(t.systeme)}</b>${date(t.heure.slice(0,10),true)} à ${t.heure.slice(11,16).replace(":"," h ")}<code>${esc(t.session)}</code>${esc(t.repere)}`);
 }
 if(t.version)lignes.push(`Version du dépôt <code>${esc(t.version)}</code>`);
 if(t.fichier)lignes.push(`Pièce du dossier <code>${esc(t.fichier)}</code>`);
 if(t.empreinte)lignes.push(`Empreinte SHA-256 <code>${esc(t.empreinte)}</code>`);
 return lignes.length?`<div class="receipt">${icon("lock",15)}<div>${lignes.map(x=>`<p>${x}</p>`).join("")}</div></div>`:"";
}
function traces(u,c){
 const {lien,esc,interne}=u;
 return interne?`${c.pieces?.map(k=>lien("preuve",k,u.d.sources[k]?.nom||k,"related")).join("")||""}
 ${refInterne(u,c.trace)}${c.trace?.session?lien("session",c.trace.session,"Vérifier la session d’origine"):""}${refInterne(u,c.traceFin)}${c.noteInterne?`<p class="source">${esc(c.noteInterne)}</p>`:""}`:"";
}
function explication(u){
 const {d,esc,interne,fmt,ligne,lien,champs,go}=u;
 const c=d.couverture;
 if(d.projet)return "<p>Les compteurs portent sur les étapes documentées pour ce site. Un même contenu ne compte qu’une fois par catégorie et par période.</p>";
 if(d.fictif)return "<p>Exercice sur données fictives. Aucune donnée de client réel n’entre dans ce dossier.</p>";
 return `<p>La mission n’a pas de date de début contractuelle confirmée. L’historique du travail reste incomplet. Les compteurs sont provisoires.</p>
 <h3>Périmètre</h3><p>Le relevé éditorial couvre le blog actuel et les pages documentées du ${u.range(d.debutActivite,d.au,true)}. Un texte absent des pièces contrôlées ne compte pas.</p>
 ${interne?`${champs([["Sessions candidates",fmt(c.sessions)],["Archives parcourues",fmt(c.archives)],["Demandes seules",fmt(c.demandes)],["Sous-agents inclus",fmt(c.sousAgents)],["Messages traités",fmt(c.messages)],["Fichiers lus",fmt(c.fichiersLus)],["Erreurs de lecture",fmt(c.erreurs)]])}
 ${c.raisons.map(r=>`<p class="source">${esc(r)}</p>`).join("")}${go("sources","Voir le registre de couverture")}`:"<p>Certaines conversations sont incomplètes. Les dates de suivi Google, IA et formulaires figurent à côté de leurs résultats.</p>"}`;
}

function resultatsPage(u,c){
 const {d,s,esc,range,date,champs,fmt,lien,mesure:m}=u;
 if(!c.url||!c.controle)return "";
 const p=c.depuis,x=c.controle,t=c.etapes.find(e=>e.type==="publication");
 const chemin=new URL(c.url).pathname;
 const observation=m.details?.pages.find(z=>z.cle===chemin);
 const idx=d.indexation?.find(z=>z.page===chemin);
 return `<h3>État de la page</h3>
 ${champs([["Contrôle du "+date(x.date),"HTTP "+x.http],["Plan de site",x.sitemap?"Présente":"Absente"],
  ["Inspection du "+date(d.sources.inspection.fin),idx?(idx.indexee?"Indexée":"Non indexée"):"Hors relevé"]])}
 <div class="actions">${lien("preuve","controlePages","Réponses HTTP")}${lien("preuve","sitemapActuel","Plan de site")}${idx?lien("index",chemin,"Inspection Google"):""}</div>
 <h3>Depuis la publication</h3>
 ${p?`<p>Du ${range(p.du,p.au,true)}, Google a relevé ${fmt(p.clics)} ${p.clics===1?"clic":"clics"} et ${fmt(p.impressions)} impressions sur cette adresse.</p>
 ${champs([["Taux de clics",fmt(p.ctr,2)+" %"],["Position moyenne",fmt(p.position,2)],["Jours avec une ligne",p.jours]])}
 <p class="source">${p.declaree?"Le départ est la date déclarée sur la page. ":""}${p.anteriorite?"Google connaissait déjà cette adresse. Les données antérieures sont exclues. ":""}La mesure agrège les lignes renvoyées pour cette adresse exacte, sans attribuer les clics à une version du texte.</p>
 ${lien("preuve","detailWeb","Source des chiffres par URL")}`:`<p>${!t?"La date de mise en ligne manque. Le cumul ne peut pas être calculé.":t.date>d.serie.at(-1)?.date?"La page est postérieure au dernier jour de mesure. En attente du prochain relevé.":"Aucune ligne Google sur la période documentée."}</p>`}
 ${observation?`<h3>Sur la période du rapport</h3><p>Du ${range(m.actuel.du,m.actuel.au,true)}, ${observation.actuel?fmt(observation.actuel.clics)+" clics et "+fmt(observation.actuel.impressions)+" impressions.":"aucune ligne observée."}</p>${lien("page",chemin,"Comparer les périodes")}`:""}`;
}
export function detailContenu(u,type,k){
 const {d,interne,date,range,esc,icon,lien,go,id,champs,table,fmt}=u;
 if(type==="sessions"&&interne){
  const limites=k==="demandes";
  const items=d.couverture.liees.filter(x=>!limites||x.etat==="demandes");
  return [limites?"Demandes sans conversation complète":"Sessions citées",`<p>${fmt(items.length)} sessions rattachées à une fiche. Une même session peut couvrir plusieurs travaux. La date indique sa dernière référence dans le dossier.</p>
   ${table(["Référence de travail","Source","Date"],items.map(x=>[lien("session",x.id,x.objets[0].titre+(x.objets.length>1?" et "+(x.objets.length-1)+" autre(s)":""),"in-cell"),esc(x.etat==="demandes"?"Demandes seules":x.origine),date(x.date)]))}`];
 }
 if(type==="session"&&interne){
  const r=id(d.couverture.liees,k);
  return [r.origine+" · "+(r.enfant?"Sous-agent":"Session"),`<p>${r.etat==="demandes"?"Seules les demandes sont conservées. La preuve du travail vient des pièces ou versions rattachées à chaque fiche.":"Les messages du support de référence ont été parcourus. Chaque réalisation se vérifie séparément."}</p>
   ${champs([["Messages traités",fmt(r.messages)],["Source",r.etat==="demandes"?"Historique des demandes":"Archive locale"],["Référence",r.id]])}
   <h3>Travaux reliés</h3>${r.objets.map(t=>`${lien(t.type,t.id,t.titre,"related")}<p class="source">${esc(t.nature)} · ${date(t.heure.slice(0,10),true)}${t.version?" · Version "+esc(t.version):""}${t.fichier?" · Pièce locale":""}</p>`).join("")}
   ${refInterne(u,{empreinte:r.empreinte})}`];
 }
 if(type==="methode")return ["Règles de comptage",`<p>Les semaines vont du lundi au dimanche. Les travaux éditoriaux gardent la date du dossier. Chaque numéro ouvre ses justificatifs.</p>${Object.entries(legendes).map(([cle,t])=>`<h3>${esc(d.categories[cle])}</h3><p>${esc(t)}</p>`).join("")}${explication(u)}`];
 if(type==="couverture")return ["Couverture de l’historique",explication(u)];
 if(type==="ancien"&&interne)return ["Les "+d.anciens.length+" textes retirés",`<p>Contenu conservé dans le site avant le retrait de cette première version du blog. Les dates ci-dessous sont celles de l’ancienne base. Elles n’entrent pas dans le décompte du blog actuel.</p>
 ${d.anciens.map(q=>`<details class="compact-detail"><summary>${date(q.declaree)} · ${esc(q.titre)}</summary>
 <p>${esc(q.chemin)}</p><p>${esc(q.source)}</p>${q.preuve?`<p>${esc(q.preuve)}</p>`:""}${refInterne(u,{empreinte:q.empreinte})}</details>`).join("")}`];
 if(type==="revision"&&interne){
  const v=d.revisions.find(x=>x[2]===k);
  return ["Version "+k,`${champs([["Dépôt",v[1]],["Date de l’auteur",v[0]],["Domaine",v[3]],["Fichiers",v[4]]])}<p>Il s’agit d’une modification du dépôt. La publication ou la remise se vérifie séparément.</p>${refInterne(u,{version:v[2]})}`];
 }
 if(type==="liste"){
  const resultats=liste(u,k,u.debut,u.fin,false);
  return [d.categories[k]+" · "+resultats.length,`<p>${esc(range(u.debut,u.fin,true))} · Décompte provisoire</p><div class="dans-fiche">${lignes(u,resultats)}</div>${go("travail","Revenir aux semaines")}`];
 }
 if(type==="activite"){
  const c=id(d.travaux,k);
  return [c.titre,`<p class="meta">${date(c.jour,true)} · ${esc(c.categorie)} · Réalisé</p><p>${esc(c.detail)}</p><h3>Justificatif</h3><p>${esc(c.source)}</p>
  ${c.contenu?lien("contenu",c.contenu,"Ouvrir l’article"):""}${d.sources[k]?lien("preuve",k,"Consulter la référence"):""}${traces(u,c)}`];
 }
 const c=id(d.contenus,k);
 if(!c)return ["Fiche indisponible","<p>Cette référence est absente de l’édition.</p>"];

 const ciblage=c.url||c.cible;
 return [c.titre,`<p class="meta">${esc(c.genre)} · ${esc(c.statut)}</p>
 ${interne||!c.url?`<p>${esc(c.detail)}</p>`:""}
 ${champs([["URL cible",ciblage||"Non établie"],["Mot-clé",c.mot||"Non attesté"],["Intention",c.intention||"Non renseignée"],
  !c.etapes.some(e=>["redaction","page"].includes(e.type))&&["Première rédaction","Non comptée"],
  !c.etapes.some(e=>e.type==="validation")&&["Validation du texte","Accord non retrouvé"],
  !c.etapes.some(e=>e.type==="publication")&&["Première publication",c.url?"Date à confirmer":"Non établie"]])}
 <div class="actions">${c.url?`<a class="btn primary" target="_blank" rel="noopener noreferrer" href="${esc(c.url)}">Ouvrir la page ${icon("arrow",16)}</a>`:""}
 ${interne&&c.livraison?`<a class="btn primary" target="_blank" rel="noopener noreferrer" href="/documents/${esc(c.livraison)}">Ouvrir le document privé ${icon("arrow",16)}</a>`:""}</div>
 <h3>Étapes documentées</h3><ol class="etapes">${c.etapes.map(e=>`<li><span>${date(e.date,true)} · ${titreEtape[e.type]}${e.annule?" · Annulée":""}</span><p>${esc(e.source)}</p></li>`).join("")}</ol>
 ${c.dateDeclaree&&c.etapes.find(e=>e.type==="publication")?.date!==c.dateDeclaree?`<p class="source">Le site affiche la date éditoriale du ${date(c.dateDeclaree,true)}.</p>`:""}
 ${resultatsPage(u,c)}
 ${c.adaptations?`<h3>Trois versions prêtes à diffuser</h3>${c.adaptations.map((v,i)=>lien("preuve",v,["Substack","LinkedIn","X"][i],"related")).join("")}`:""}
 ${traces(u,c)}${lien("methode","","Comment les contenus sont comptés")}`];
}
function classer(u){
 const {d,s,normal,inclut}=u;
 if(s.archive==="versions"&&u.interne){
  const t=d.revisions.filter(x=>(["global","tout"].includes(s.duree)||inclut(x[0]))&&normal(x.join(" ")).includes(normal(s.mot)));
  return s.ordre==="ancien"?t.reverse():t;
 }
 const filtre=d.evenements.filter(e=>(d.fictif||inclut(e.date))&&(s.type==="tous"||e.type===s.type)&&(s.datation==="tous"||e.statut===s.datation)&&normal([e.titre,e.detail,e.source].join(" ")).includes(normal(s.mot)));
 return s.ordre==="ancien"?filtre.reverse():filtre;
}
export function historique(u){
 const {d,s,interne,esc,titre,bouton,ligne,filtre,options,valeurs,fmt,table,lien,date,range,add,icon,vider}=u;
 const versions=s.archive==="versions"&&interne&&d.revisions?.length;
 const contenu=classer(u);
 const types=dedupe(d.evenements.map(e=>e.type)).sort();
 const formes=dedupe(d.evenements.map(e=>e.statut));
 const affichage=contenu.slice(0,s.taille);
 const groupes=new Map();
 for(const e of affichage){
  const jour=versions?e[0]:e.date;
  const debut=s.groupe==="semaine"?lundi(jour,add):jour;
  const label=s.groupe==="mois"?mois(jour)+" "+jour.slice(0,4):s.groupe==="semaine"?range(debut,add(debut,6),true):date(jour,true);
  if(!groupes.has(label))groupes.set(label,[]);
  groupes.get(label).push(e);
 }
 return `<div class="home-title work-head">${titre("Historique",versions?"Modifications des dépôts associés. Les versions locales ne prouvent aucune publication.":"Chaque ligne renvoie à une pièce, un texte ou une décision.")}${bouton("Exporter en CSV","actCsv","btn","download")}</div>
 ${interne&&d.revisions?.length?valeurs("archive",{actions:"Travaux et décisions",versions:"Versions du site et du coffre"},"Registre affiché"):""}
 <div class="outils histo">${valeurs("groupe",{jour:"Jour",semaine:"Semaine",mois:"Mois"},"Fréquence")}
 ${versions?"":options("type",{tous:"Tous les types",...Object.fromEntries(types.map(k=>[k,titreEtape[k]||k]))},"Type d’action")+options("datation",{tous:"Tous les états",...Object.fromEntries(formes.map(k=>[k,k]))},"État")}
 ${options("ordre",{recent:"Plus récent",ancien:"Plus ancien"},"Ordre")}${filtre("mot","Chercher dans le suivi…")}</div>
 <div class="work-source"><span>${fmt(contenu.length)} ${versions?"versions":"événements"} · ${d.fictif?"Simulation":"Historique incomplet"}</span>${lien("couverture","","Voir les limites")}</div>
 ${!versions&&!d.fictif?'<p class="source">Un contenu peut avoir plusieurs étapes. Pour compter les articles, utilisez la vue Production.</p>':""}
 ${[...groupes.entries()].map(([label,rows])=>`<section class="historique">${ligne(label)}
 ${versions?table(["Jour","Dépôt","Domaine","Fichiers","Version"],rows.map(r=>[date(r[0]),esc(r[1]),esc(r[3]),fmt(r[4]),lien("revision",r[2],r[2])])):
 rows.map(e=>`<button class="event" data-open="${esc(e.lien)}" data-id="${esc(e.cible)}"><span>${date(e.date)}</span><span><small>${esc(titreEtape[e.type]||e.type)}</small>${esc(e.titre)}</span>
 <span class="${e.statut==="Proposé"?"avis":e.statut==="Annulé"?"loss":"muted"}">${esc(e.statut)}</span>${icon("right",14)}</button>`).join("")}</section>`).join("")||vider("Aucun événement retrouvé pour cette sélection.")}
 ${contenu.length>s.taille?bouton("Afficher la suite · "+fmt(contenu.length-s.taille)+" restantes","suite","btn plus"):""}`;
}
export function suiviControle(u){
 const {s,d,normal}=u;return Object.entries(d.sources).filter(([k,x])=>normal(k+" "+x.nom+" "+x.description).includes(normal(s.motControle)));
}
export function sourcesPage(u){
 const {d,esc,s,fmt,interne,ligne,titre,table,lien,go,bouton,filtre}=u;
 const c=d.couverture;
 if(!interne)return "";
 const sources=suiviControle(u);
 return `<div class="home-title work-head">${titre("Sources et contrôles",d.fictif?"Exemple de recette sans données réelles.":"Les sessions sont des pistes à vérifier. Un message ne suffit pas à prouver un travail.")}${bouton("Exporter en CSV","actCsv","btn","download")}</div>
 ${d.fictif?"":`<div class="a-verifier"><h3>Historique incomplet</h3><p>${fmt(c.archives)} archives parcourues en entier sur ${fmt(c.sessions)} sessions candidates. Pour ${fmt(c.demandes)}, seules les demandes sont disponibles.</p><p>${c.raisons.map(esc).join(" ")}</p></div>
 <section>${ligne("Archives de conversation")}
 ${table(["Origine","Repérées","Avec archive","Sous-agents","Messages"],c.sessionsParSource.map(a=>[a.nom,fmt(a.candidats),fmt(a.archives),fmt(a.enfants),fmt(a.messages)]))}
 <p class="source">${fmt(c.messages)} messages traités sur un support de référence par session. Les copies Codex ont été parcourues séparément. Le compteur inclut ${fmt(c.messages-c.messagesArchives)} messages disponibles uniquement dans les historiques de demandes. Sur les ${fmt(c.avecPreuve)} sessions citées par une fiche, ${fmt(c.avecPreuve-c.demandesLiees)} disposent d’une archive et ${fmt(c.demandesLiees)} conservent seulement les demandes. Dans ce dernier cas, la fiche renvoie à une version ou à une pièce distincte.</p>
 <div class="actions">${lien("sessions","toutes","Voir les "+fmt(c.avecPreuve)+" sessions citées")}${lien("sessions","demandes","Contrôler les "+fmt(c.demandesLiees)+" demandes seules")}${bouton("Exporter ces références","sessionsCsv","btn","download")}</div></section>
 <section>${ligne("Fichiers et versions")}
 ${table(["Périmètre","Décompte"],[["Fichiers lus",fmt(c.fichiersLus)+" / "+fmt(c.fichiers)],["Fichiers texte distincts par empreinte",fmt(c.uniques)+" sur "+fmt(c.textes)],["Captures et PDF passés en reconnaissance de texte",fmt(c.ocr)],["Sans texte détecté",fmt(c.sansTexte)],["Sources locales indisponibles",fmt(c.indisponibles)],["Erreurs de lecture",fmt(c.erreurs+c.ocrErreurs)],["Versions avec modifications",fmt(d.revisions.length)]])}
 <p class="source">Les archives ZIP et les fichiers binaires ont une empreinte. La reconnaissance de caractères et la lecture des fichiers ne certifient pas chaque fait. Dernière lecture des sessions le ${new Date(c.date).toLocaleString("fr-FR",{})}.</p>
 ${go("historique","Ouvrir l’historique")}</section>`}
 <section>${ligne("Pièces de cette édition",filtre("motControle","Filtrer les pièces…"))}
 ${sources.map(([k,p])=>`<button class="file piece" data-open="preuve" data-id="${esc(k)}"><span>${esc(p.nom)}<small>${esc(p.description)}</small></span><time>${esc(p.fin)}</time>${u.icon("right",16)}</button>`).join("")||u.vider("Aucune pièce pour ce filtre.")}</section>`;
}
export function activiteCsv(u,sessions=false){
 const {d,s,vue,exporter}=u;
 if(sessions&&u.interne&&d.couverture.liees)return exporter("sessions-citees",["Session","Date de référence","Origine","Sous-agent","Source","Messages","Identifiant de l’objet","Titre","Nature de la trace","Version associée","Pièce locale","Empreinte du support"],d.couverture.liees.flatMap(q=>q.objets.map(x=>[q.id,q.date,q.origine,q.enfant?"Oui":"Non",q.etat==="demandes"?"Demandes seules":"Archive",q.messages,x.id,x.titre,x.nature,x.version,x.fichier?"Oui":"Non",q.empreinte])));
 if(vue==="sources")return exporter("pieces",["Référence","Nom","Date","Périmètre","Empreinte"],suiviControle(u).map(([k,p])=>[k,p.nom,p.fin,p.description,p.sha256]));
 if(vue==="historique"){
  const lignes=classer(u);
  if(s.archive==="versions"&&u.interne)return exporter("versions",["Date","Dépôt","Référence","Catégorie","Fichiers"],lignes);
  return exporter("evenements",["Identifiant","Jour","Type","Action","Statut","Détail","Résultat","Justificatif"],lignes.map(e=>[e.id,e.date,titreEtape[e.type]||e.type,e.titre,e.statut,e.detail,e.resultat,e.source]));
 }
 const lignes=periodes(u).flatMap(p=>{
  const l=liste(u,s.categorie,p.du,p.au);
  return (l.length?l:[null]).map(c=>[p.du,p.au,d.categories[s.categorie],l.length,c?.id,c?.titre,c?.quand,c?.statut,c?.url||c?.cible,c?.mot,c?.intention,
   ...['redaction','page','validation','publication'].map(type=>c?.etapes.filter(e=>e.type===type).map(e=>e.date).join(', ')),
   c?.controle?.date,c?.controle?.http,c?.controle?c.controle.sitemap?"Oui":"Non":"",c?.depuis?.du,c?.depuis?.au,c?.depuis?.clics,c?.depuis?.impressions,c?.depuis?.anteriorite?"Oui":"",
   c?.etapes.filter(e=>e.type===s.categorie).map(e=>e.date+" "+e.source).join("\n")]);
 });
 exporter("production-"+s.unite,["Du","Au","Étape","Total de la période","Identifiant","Titre","Date de l’étape","État actuel","Adresse","Mot-clé","Intention","Article rédigé","Page rédigée","Validation","Publication","Contrôle","HTTP","Sitemap","Du","Au","Clics depuis publication","Impressions depuis publication","Historique antérieur","Justificatifs"],lignes);
}
