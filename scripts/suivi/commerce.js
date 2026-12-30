// Des réponses IA aux clients. La Team Performance dépose l’historique, la page Résultats business l’affiche.
const noms=["Janvier","Février","Mars","Avril","Mai","Juin","Juillet","Août","Septembre","Octobre","Novembre","Décembre"];
const mois=m=>noms[Number(m.slice(5))-1]+" "+m.slice(0,4);
const mesures={"sessions-ia":"Sessions IA",demandes:"Demandes",qualifies:"Demandes qualifiées",clients:"Clients signés"};
const moteur=n=>({openai:"OpenAI",chatgpt:"ChatGPT",claude:"Claude",perplexity:"Perplexity",gemini:"Gemini"})[n]||n;
const attributions=["directe","assistee","declarative","non_attribuable"];
// Le script écrit des apostrophes droites, la page des courbes. Les adresses restent intactes.
const soigner=r=>r&&JSON.parse(JSON.stringify(r),(k,v)=>typeof v==="string"&&!v.startsWith("http")?v.replaceAll("'","’"):v);
const toutes="Toutes les situations";
const lisible=(u,t)=>t.replace(/\d{4}-\d\d-\d\d/g,j=>u.date(j,true)+" "+j.slice(0,4)).replace(/\b\d{4}-\d\d\b/g,m=>mois(m).toLowerCase());
// Une cohorte ouverte ou une source incomplète donne un minimum, jamais un total.
const compte=(u,n,ouvert)=>n==null?"Non mesuré":ouvert?n?"Au moins "+u.fmt(n):"0 à ce stade":u.fmt(n);
function argent(u,x,ouvert){
 if(x.ca==null)return "Non mesuré";
 const sommes=Object.entries(x.ca).map(([devise,v])=>(ouvert||x.ventes_a_verifier?"Au moins ":"")+u.fmt(v,Number.isInteger(v)?0:2)+" "+devise);
 if(x.ventes_a_verifier)sommes.push(x.ventes_a_verifier+(x.ventes_a_verifier>1?" montants":" montant")+" à vérifier");
 return sommes.join(", ")||"Aucune vente";
}
function taux(u,x){
 if(x.taux!=null)return u.fmt(x.taux,1)+" % ("+u.fmt(x.numerateur)+"\u00a0sur\u00a0"+u.fmt(x.denominateur)+")";
 const reste=x.couverture?.inconnues,[bas,haut]=x.bornes||[0,100];
 return !reste||bas===0&&haut===100?"Non mesuré":"Entre "+u.fmt(bas,1)+" et "+u.fmt(haut,1)+" %, "+u.fmt(reste)+" à déterminer";
}
function partage(u){
 const {commerce,icon,esc,date,bouton}=u;
 if(!u.interne)return "";
 return `<div class="partage"><p>${icon(commerce.partage?"person":"lock",16)}<span>${esc(commerce.partage?"Le client voit cet historique depuis le "+date(commerce.partage.slice(0,10),true)+".":"Vous seul voyez cet historique. Le partage montre au client les résultats, sans les concurrents suivis ni les contrôles.")}</span></p>
 ${bouton(commerce.partage?"Ne plus partager":"Partager avec le client","partagerCommerce","btn")}</div>`;
}
const series=r=>{
 const rang={},compteur={};
 for(const p of r.visibilite.protocoles){compteur[p.moteur]=(compteur[p.moteur]||0)+1;rang[p.id]=compteur[p.moteur];}
 return Object.fromEntries(r.visibilite.protocoles.map(p=>[p.id,moteur(p.moteur)+(compteur[p.moteur]>1?", série "+rang[p.id]:"")]));
};
function visibilite(u,r,garde){
 const {esc,table}=u,v=r.visibilite,nom=series(r);
 if(!v.protocoles.length)return `<h3>Présence dans les réponses des IA</h3>${u.vider("Non mesurée : "+v.raison+".")}`;
 const cases=v.protocoles.flatMap(p=>Object.entries(p.mois).filter(([m])=>garde(m)).map(([m,x])=>({p,m,x}))).sort((a,b)=>b.m.localeCompare(a.m));
 const situations=cases.flatMap(({p,m,x})=>Object.entries(x).filter(([s])=>s!==toutes).map(([s,b])=>[esc(mois(m)),esc(nom[p.id]),esc(s),u.fmt(b.exploitables),esc(taux(u,b.signaux.mention)),esc(b.part_de_voix.taux==null&&b.part_de_voix.raison?"Non mesurée":taux(u,b.part_de_voix))]));
 return `<h3>Présence dans les réponses des IA</h3>
 ${table(["Mois","Moteur","Réponses",...Object.values(r.signaux)],cases.map(({p,m,x})=>[esc(mois(m)),esc(nom[p.id]),u.fmt(x[toutes].exploitables),...Object.keys(r.signaux).map(k=>esc(taux(u,x[toutes].signaux[k])))]))}
 <p class="source">Tant qu’une réponse reste à déterminer, la page donne les deux limites du taux.</p>
 ${v.ruptures.map(x=>`<p class="source">${esc(moteur(x.moteur)+" : les conditions de mesure changent entre "+mois(x.de).toLowerCase()+" et "+mois(x.a).toLowerCase()+". Les deux séries ne se comparent pas.")}</p>`).join("")}
 <h3>Part de voix par situation d’achat</h3>
 ${table(["Mois","Moteur","Situation d’achat","Réponses","Mention","Part de voix"],situations)}
 <p class="source">${esc(r.regles["part-de-voix"])}</p>`;
}
// Un mois à la fois. Douze mois empilés rendraient le tableau illisible.
function evolutions(u,r,choisi){
 const {esc,table}=u,nom=series(r),garde=m=>m===choisi;
 const signal=k=>r.signaux[k.replace("taux-","").replaceAll("-","_")];
 const lignes=[...r.comparaisons,...r.visibilite.comparaisons].filter(x=>garde(x.a)&&(x.avant||x.apres||!x.comparable));
 const chiffre=(x,n)=>n==null?"n.d.":x.protocole?u.fmt(n,1)+" %":u.fmt(n);
 const lecture=x=>!x.comparable?"Non comparable : "+[...new Set(x.raisons)].map(t=>lisible(u,t)).join(", "):x.exploratoire?"Moins de 30 réponses, à confirmer":x.protocole?"Mêmes questions, mêmes conditions":"Même mesure";
 if(!lignes.length)return "";
 return `<h3>Évolutions en ${esc(mois(choisi).toLowerCase())}</h3>${table(["Mesure","Périmètre","Depuis","Avant","Après","Écart","Lecture"],lignes.map(x=>[esc(mesures[x.mesure]||signal(x.mesure)),esc(x.protocole?nom[x.protocole]:r.categories[x.attribution]||"Tout le site"),
  esc(mois(x.de)),chiffre(x,x.avant),chiffre(x,x.apres),x.comparable?u.delta(x.ecart,x.protocole?1:0)+(x.protocole?" pt":""):"n.d.",esc(lecture(x))]))}`;
}
export function sectionCommerce(u){
 const {commerce,interne,esc,ligne,table,s,options,bouton,vider}=u,r=soigner(commerce.releve);
 if(!commerce.version||!r&&!interne)return "";
 const titre=ligne("Des réponses IA aux clients",r?bouton("Exporter en CSV","commerceCsv","btn","download"):"");
 if(!r)return `<section>${titre}${vider("Aucun historique déposé par la Team Performance. Les demandes venues des IA restent inconnues.")}</section>`;
 const connus=r.cohortes.map(c=>c.mois),choisi=connus.includes(s.moisIa)?s.moisIa:"tous",garde=m=>choisi==="tous"||m===choisi;
 const cohortes=r.cohortes.filter(c=>garde(c.mois)).reverse(),sessions=r.acquisition.filter(a=>garde(a.mois)).reverse();
 const pages=sessions.flatMap(a=>a.pages.map(p=>[esc(mois(a.mois)),esc(p.url.replace(/^https?:\/\/[^/]+/,"")||"/"),esc(p.assistant),u.fmt(p.sessions)]));
 const ouvertes=cohortes.flatMap(c=>Object.entries(c.ouvert).filter(([,x])=>x.length).map(([k,x])=>mois(c.mois)+", "+mesures[k].toLowerCase()+" : "+x.map(t=>lisible(u,t)).join(", ")+"."));
 return `<section class="commerce">${titre}${partage(u)}
 <p>${esc(r.regles.limite)}</p>
 <div class="outils">${options("moisIa",{tous:"Tous les mois",...Object.fromEntries([...connus].reverse().map(m=>[m,mois(m)]))},"Mois de la demande")}</div>
 ${table(["Mois","Origine","Demandes","Qualifiées","Clients signés","Chiffre d’affaires vérifié"],cohortes.flatMap(c=>attributions.map(k=>{const x=c.lignes[k],o=c.ouvert;return [esc(mois(c.mois)),esc(r.categories[k]),compte(u,x.demandes,o.demandes.length),compte(u,x.qualifies,o.qualifies.length),compte(u,x.clients,o.clients.length),esc(k==="directe"||k==="assistee"?argent(u,x,o.clients.length):"Non relié à l’IA")];})))}
 <p class="source">Une demande et la vente qui la suit restent au mois de la première demande.</p>
 ${ouvertes.length?`<h3>Encore ouvert</h3><ul>${ouvertes.map(x=>`<li>${esc(x)}</li>`).join("")}</ul>`:""}
 <h3>Comment l’origine est établie</h3><ul>${attributions.map(k=>`<li><strong>${esc(r.categories[k])}.</strong> ${esc(r.regles[k])}</li>`).join("")}</ul>
 <h3>Sessions venues des IA</h3>
 ${table(["Mois","Sessions IA","Toutes les sessions","Sans provenance","Assistants"],sessions.map(a=>{const o=a.etat==="partiel";return [esc(mois(a.mois)),compte(u,a.ia,o),compte(u,a.total,o),compte(u,a.sans_provenance,o),esc(Object.entries(a.assistants).map(([k,n])=>k+" "+u.fmt(n)).join(", ")||(a.ia==null?"Non mesuré":"Aucun"))];}))}
 <p class="source">${esc(r.regles.sessions)}</p>
 ${pages.length?`<h3>Pages d’entrée</h3>${table(["Mois","Page","Assistant","Sessions"],pages.slice(0,s.taille))}${pages.length>s.taille?`<p>${bouton("Afficher la suite","suite","btn")}</p>`:""}`:""}
 ${visibilite(u,r,garde)}${evolutions(u,r,choisi==="tous"?connus.at(-1):choisi)}
 ${interne&&r.actions?.length?`<h3>Actions mises en ligne sur la période</h3>${table(["Date","Action"],r.actions.map(x=>[esc(lisible(u,x.date)),esc(x.titre)]))}<p class="source">Ces dates servent de repère. Elles ne prouvent aucun effet.</p>`:""}
 ${interne&&r.controles?.length?`<h3>Écarts relevés dans les exports</h3>${table(["Contrôle","Lignes"],r.controles.map(x=>[esc(x.controle),u.fmt(x.nombre)]))}`:""}</section>`;
}
export function csvCommerce(u){
 const r=u.commerce.releve;
 if(r)u.exporter("ia-clients",["Mois","Origine","Demandes","Qualifiées","En attente","Clients signés","Chiffre d’affaires vérifié","Reste ouvert"],
  r.cohortes.flatMap(c=>attributions.map(k=>{const x=c.lignes[k];return [c.mois,r.categories[k],x.demandes,x.qualifies,x.attente,x.clients,x.ca==null?"":Object.entries(x.ca).map(([d,v])=>v+" "+d).join(", "),Object.values(c.ouvert).flat().join(" ; ")];})));
}
