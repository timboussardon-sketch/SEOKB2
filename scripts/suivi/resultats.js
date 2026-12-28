const labels={clics:"Clics",impressions:"Impressions",ctr:"Taux de clics",position:"Position moyenne"};
const format=(u,n,k)=>n==null?"n.d.":u.fmt(n,["ctr","position"].includes(k)?2:0)+(k==="ctr"?" %":"");
const evolution=(u,z,k)=>z.avant?.[k]==null||z.actuel?.[k]==null?"n.d.":u.delta(z.actuel[k]-z.avant[k],["ctr","position"].includes(k)?2:0)+(k==="ctr"?" pt":"");
// Une position qui baisse est un gain. Le texte le dit, le signe seul se lirait à l’envers.
export const places=(u,gain,p)=>{const n=Math.abs(gain),s=n<2?"":"s";return u.fmt(n,p)+" place"+s+(gain>0?" gagnée":" perdue")+s;};
export const ecart=(u,z,k)=>{
 const a=z.actuel?.[k],b=z.avant?.[k];
 return a==null||b==null?"Comparaison indisponible":k==="position"?a===b?"Stable":places(u,b-a,2):"Écart "+evolution(u,z,k);
};
const preuve=(u,k,t)=>u.d.sources[k]?u.lien("preuve",k,t||u.d.sources[k].nom):"";
const chiffre=(u,nom,val,texte,type,id)=>`<button class="chiffre" data-open="${type}" data-id="${u.esc(id)}"><span>${u.esc(nom)}${u.icon("right",14)}</span><strong>${u.esc(val)}</strong><small>${u.esc(texte)}</small></button>`;
const csv=u=>u.bouton("Exporter en CSV","resultCsv","btn","download");
const sousTitre=(u)=>`<p class="source">${u.range(u.mesure.actuel.du,u.mesure.actuel.au,true)}${u.mesure.avant?" · Comparaison du "+u.range(u.mesure.avant.du,u.mesure.avant.au,true):""} · ${u.esc(u.d.perimetre)}</p>`;
const jours=(u,periode)=>periode?(periode.jours||u.d.serie.filter(x=>x.date>=periode.du&&x.date<=periode.au)):[];
const colonnes=["Clics","Impressions","CTR","Position"];
const metriques=(u,x)=>Object.keys(labels).map(k=>format(u,x?.[k],k));
const explications={
 clics:"Nombre de clics attribués au site par Google sur la période.",
 impressions:"Nombre d’affichages enregistrés dans les résultats de recherche Google.",
 ctr:"Clics divisés par impressions, sur les totaux de la sélection. La variation se lit en points de pourcentage.",
 position:"Moyenne pondérée par les impressions. Un nombre plus faible correspond à une meilleure position. Les nouvelles requêtes peuvent faire varier la moyenne."
};
function tableMesures(u,z){
 return u.table(["Mesure","Avant","Actuel","Écart"],Object.entries(labels).map(([k,t])=>[t,format(u,z.avant?.[k],k),format(u,z.actuel?.[k],k),evolution(u,z,k)]));
}
export function graphique(u,ia=false){
 const {s,d,mesure:m,fmt,date,range}=u;
 const metric=ia?"impressions":s.indic;
 const a=jours(u,m.actuel),v=jours(u,m.avant);
 if(!a.length)return "";
 const max=Math.max(1,...a.concat(v).map(p=>p[metric]||0)),haut=Math.ceil(max/4)*4;
 const x=(i,n)=>1000*i/Math.max(1,n-1);
 const y=n=>250-(250*n/haut);
 const courbe=(r,avant=false)=>{
  let path="",relier=false;
  r.forEach((b,i)=>{const z=b[metric];if(z==null){relier=false;return;}path+=(relier?" L":" M")+x(i,r.length).toFixed(2)+" "+y(z).toFixed(2);relier=true;});
  return `<path d="${path}" stroke="${avant?"#959fb2":d.couleur}" stroke-width="${avant?1.65:2.1}" ${avant?'stroke-dasharray="5,5"':""}/>`;
 };
 const graduation=[0,1,2,3,4],temps=[0,.25,.5,.75,1];
 return `<figure class="chart">
 <div class="plot" tabindex="0" role="button" data-graph="${ia?"googleIa":metric}" aria-label="${labels[metric]} par jour. Utilisez les flèches pour parcourir la série, Entrée pour le tableau.">
 <svg viewBox="0 0 1000 250" preserveAspectRatio="none" aria-hidden="true">
 ${graduation.map(i=>`<line x1="0" x2="1000" y1="${i*62.5}" y2="${i*62.5}" stroke="#e5e8ef" vector-effect="non-scaling-stroke"/>`).join("")}
 ${v.length?courbe(v,true):""}${courbe(a)}</svg>
 ${graduation.map(i=>`<span class="y-label" style="top:${i*25}%">${fmt(haut*(4-i)/4)}${metric==="ctr"?"%":""}</span>`).join("")}
 <div class="ticks">${temps.map(t=>`<span style="left:${100*t}%" class="${!t?"first":t===1?"last":""}">${date(a[Math.round(t*(a.length-1))].date)}</span>`).join("")}</div>
 <output hidden aria-live="polite"></output></div>
 <figcaption><span>${range(m.actuel.du,m.actuel.au)}</span>${m.avant?`<span>${range(m.avant.du,m.avant.au)}</span>`:""}</figcaption></figure>`;
}
export function focusPoint(u,g,clientX=null,offset=0){
 const ia=g.dataset.graph==="googleIa",m=ia?u.mesure.googleIa:u.mesure;
 const area=g.getBoundingClientRect(),k=ia?"impressions":g.dataset.graph,a=jours(u,m.actuel),v=jours(u,m.avant);
 const max=a.length-1;
 const i=Math.max(0,Math.min(max,clientX==null?Number(g.dataset.pos??max)+offset:Math.round(max*(clientX-area.left)/area.width)));
 if(!a[i])return;
 g.dataset.pos=String(i);const out=g.querySelector("output");
 const detail=x=>u.date(x.date)+"   "+format(u,x[k],k);
 out.textContent=labels[k]+"\n"+detail(a[i])+(v[i]?"\n"+detail(v[i]):"");out.hidden=false;
 const demi=out.offsetWidth/2;
 out.style.left=Math.max(demi,Math.min(area.width-demi,i*area.width/Math.max(1,max)))+"px";
}
const finReleve=d=>d.serie.length?d.serie.at(-1).date:d.business?.fin;
// Un contrôle dont la date est passée attend une mesure tant que le relevé s’arrête avant lui.
export const echus=(u,ops=u.d.interventions||[])=>ops.flatMap(op=>op.jalons.filter(j=>j.verdict==="à mesurer"&&j.date<=u.aujourdhui&&j.date>finReleve(u.d)).map(j=>({op,j}))).sort((a,b)=>a.j.date.localeCompare(b.j.date));
export function detailSeo(u,type,k){
 const {d,interne,s,mesure:m,esc,fmt,date,range,lien,table,go,id,champs}=u;
 const actuels=jours(u,m.actuel),anciens=jours(u,m.avant);
 return [labels[k]+" · Google",`<p>${esc(explications[k])}</p>${sousTitre(u)}
 ${tableMesures(u,m)}${d.fictif?`<p class="source">${esc(m.source)}</p>`:`${preuve(u,"gsc")}<h3>Valeurs par jour</h3>
 ${table(anciens.length?["Jour",labels[k],"Jour comparé","Valeur"]:["Jour",labels[k]],actuels.map((x,i)=>[date(x.date),format(u,x[k],k),...(anciens.length?[date(anciens[i].date),format(u,anciens[i][k],k)]:[])]).reverse())}
 <p class="source">Les jours sans impression n’ont ni taux de clics ni position moyenne.</p>${go("reporting","Voir le trafic Google")}`}`];
}
