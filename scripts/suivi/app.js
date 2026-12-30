const icons = {
  home: '<path d="M3 10 12 3l9 7v10H3z M9 20v-7h6v7"/>',
  report: '<path d="M3 3v17h18M6 14l5-5 4 3 6-7"/>',
  folder: '<path d="M3 6a2 2 0 0 1 2-2h5l2 3h7a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2zM3 10h18"/>',
  notes: '<rect x="5" y="3" width="15" height="18" rx="2"/><path d="M3 7h4m-4 5h4m-4 5h4m4-9h5m-5 4h5m-5 4h3"/>',
  search: '<circle cx="10" cy="10" r="6.8"/><path d="m15 15 6 6"/>',
  person: '<circle cx="12" cy="7" r="3.6"/><path d="M4 21v-1a8 7 0 0 1 16 0v1"/>',
  case: '<rect x="2" y="7" width="20" height="14" rx="2"/><path d="M8 7V4h8v3m-14 6h20M12 11v4"/>',
  sidebar: '<rect x="2.5" y="4" width="19" height="16" rx="2"/><path d="M9 4v16"/>',
  menu: '<path d="M3 5h18M3 12h18M3 19h18"/>',
  right: '<path d="m9 5 7 7-7 7"/>',
  close: '<path d="m6 6 12 12M6 18 18 6"/>',
  arrow: '<path d="M3 12h17m-6-6 6 6-6 6"/>',
  back: '<path d="M21 12H4m6 6-6-6 6-6"/>',
  undo: '<path d="M3 4v6h6M3 10a9 9 0 1 1 2 8"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5m0-9v.4"/>',
  document: '<path d="M14 3H5v18h14V8l-5-5Zm0 0v6h5m-11 4h8m-8 4h6"/>',
  check: '<circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 5-6"/>',
  spark: '<path d="m10 4 2.4 6.6L19 13l-6.6 2.4L10 22l-2.4-6.6L1 13l6.6-2.4zM19 2v6m-3-3h6"/>',
  web: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c-5 4-5 14 0 18 5-4 5-14 0-18Z"/>',
  list: '<path d="M8 6h13M8 12h13M8 18h13M3 6h1m-1 6h1m-1 6h1"/>',
  board: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M9 4v16m6-16v16"/>',
  download: '<path d="M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5"/>',
  lock: '<rect x="5" y="10" width="14" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3m-4 5v2"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  hausse: '<path d="M6 18 18 6M9 6h9v9"/>',
  baisse: '<path d="M6 6l12 12M9 18h9V9"/>',
  empty: '<circle cx="12" cy="12" r="8" stroke-dasharray="3 3"/>',
  review: '<path d="M20 12a8 8 0 0 1-11 7.4L4 21l1.4-5A8 8 0 1 1 20 12ZM9 10h6m-6 4h4"/>'
};
const icon = (name, size = 18) => `<svg aria-hidden="true" viewBox="0 0 24 24" width="${size}" height="${size}" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round">${icons[name]}</svg>`;
const $ = selector => document.querySelector(selector);
const $$ = selector => [...document.querySelectorAll(selector)];
const page = $("#page");
const panel = $("#panel");
const menu = $("#sidebar");
const mobile = matchMedia("(max-width: 820px)");

import { production, detailContenu, historique, sourcesPage, suiviControle, activiteCsv, refInterne, remis } from "./production.js";
import { detailSeo, focusPoint } from "./resultats.js";
import {aPreciser} from "./etats.js";
import {vueProjet,panneauProjet,csvProjet} from "./projet.js";
import {ensemble,journee,panneauSuivi} from "./ensemble.js";
import {csvCommerce} from "./commerce.js";
const esc = s => String(s ?? "").replace(/[&<>"']/g, c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"})[c]);
const normal = s => String(s).normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();
// La couleur d’un statut suit la même règle dans toutes les pages : rouge demande une action, vert est acquis, gris suit son cours.
// Un participe clôt le point : « Publié », « Erreur corrigée ». « À publier », « Non validé », « Bientôt publié » et « Mise en ligne prévue » restent ouverts.
const urgent = /\bbloqu|retard|baisse|recul|relanc|erreur|refus|manqu|sans preuve|attente de validation|negatif|\b(?:reponse|avis|decision|validation|accord) (?:est )?attendue?\b|\ba (?:valider|decider|traiter|corriger|verifier)\b/;
const ouvert = /^(?:non|pas|bientot|presque)\b|\ben attente\b|\bprevue?s?\b|\bsera\b|partiel|\ba [a-z]+(?:er|ir|re)\b/;
const clos = /\b(?:realise|termine|acheve|publie|livre|valide|corrige|resolu|traite|cloture|accepte|decide|obtenu|tenu|remis|acquis|deploye|signe|fait|fini|clos)e?s?\b|en ligne/;
const ton = statut => {
 const mot=normal(statut),alarme=urgent.test(mot);
 return clos.test(mot)&&!ouvert.test(mot)||/hausse|progress|positif/.test(mot)&&!alarme?"vert":alarme?"rouge":"gris";
};
// Chez le client, le rouge est réservé à ce qu’il doit faire et aux chiffres en baisse.
const tonClient = statut => {const t=ton(statut);return t==="rouge"&&!/^votre |baisse|recul/.test(normal(statut))?"gris":t;};
// Un point ouvert reste affiché quelle que soit la période.
const enCours = x => ton(x.statut)!=="vert"&&!/annul|abandon|sans suite/.test(normal(x.statut));
const fmt = (n,precision=0) => n==null ? "n.d." : n.toLocaleString("fr-FR",{minimumFractionDigits:precision,maximumFractionDigits:precision});
const delta = (n,prec=0) => n==null?"n.d.":(n>0?"+":"")+fmt(n,prec);
const date = (s,long=false) => !s?"Non daté":new Date(s+"T12:00:00Z").toLocaleDateString("fr-FR",{day:"numeric",month:long?"long":"short",timeZone:"UTC"}).replace(/^1 /,"1er ");
const add = (s,n) => new Date(Date.parse(s+"T12:00:00Z")+86400000*n).toISOString().slice(0,10);
const range = (a,b,long=false) => a===b?date(a,long):((a.slice(0,7)===b.slice(0,7)?date(a,long).split(" ")[0]:date(a,long))+" au "+date(b,long));
const titre = (nom,sous="") => `<div class="intro"><h1>${esc(nom)}</h1>${sous?`<p>${esc(sous)}</p>`:""}</div>`;
const ligne = (nom,action="") => `<div class="section-title"><h2>${esc(nom)}</h2>${action}</div>`;
const bouton = (label,act,css="text-link",ico="") => `<button class="${css}" data-act="${act}">${ico?icon(ico,16):""}${esc(label)}</button>`;
const go = (target,label) => `<button class="text-link" data-view="${target}">${esc(label)}${icon("arrow",15)}</button>`;
const lien = (type,id,label,css="text-link")=>`<button class="${css}" data-open="${type}" data-id="${esc(id)}">${esc(label)}${icon("right",15)}</button>`;
const vider = label => `<p class="vide">${esc(label)}</p>`;
const champs = rows=>`<dl class="work-meta">${rows.filter(row=>row && row[1]!=null).map(([nom,v])=>`<div><dt>${esc(nom)}</dt><dd>${esc(v)}</dd></div>`).join("")}</dl>`;
const table=(colonnes,lignes)=>lignes.length?`<div class="matrice" tabindex="0"><table><thead><tr>${colonnes.map(x=>`<th scope="col">${esc(x)}</th>`).join("")}</tr></thead><tbody>${lignes.map(row=>`<tr>${row.map((x,i)=>`<td${i?` data-col="${esc(colonnes[i])}"`:""}>${x}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`:vider("Aucune ligne documentée pour cette sélection.");
const valeurs=(champ,options,label)=>`<div class="switch" role="group" aria-label="${esc(label)}">${Object.entries(options).map(([k,v])=>`<button data-set="${champ}" data-value="${k}" aria-pressed="${s[champ]===k}">${esc(v)}</button>`).join("")}</div>`;
const options = (champ,choix,label) => `<select aria-label="${esc(label)}" data-champ="${champ}">${Object.entries(choix).map(([k,v])=>`<option value="${esc(k)}"${String(s[champ])===k?" selected":""}>${esc(v)}</option>`).join("")}</select>`;
// La période choisie vaut pour toutes les pages. Une page qu’elle ne change pas n’affiche aucun choix.
function periodeUtile(){
 if(vue==="accueil")return !d.projet||[d.serie,d.travaux,d.points,d.contenus.filter(c=>c.etapes.some(e=>e.type==="publication"))].some(x=>x.length)||recentes.actions.some(x=>x.statut==="Réalisé");
 if(vue==="reporting")return !d.projet||d.serie.length>0;
 if(d.projet)return (vue==="travail"?d.contenus:vue==="historique"?d.evenements:d.points.filter(x=>x.rubrique===vue&&!enCours(x))).length>0;
 return vue==="journal"||(d.fictif?vue==="business":["travail","historique","livrables"].includes(vue));
}
const periode=()=>`<div class="switch" role="group" aria-label="Période">${Object.keys(d.fenetres).map(k=>{
 const nom=k==="tout"?"Tout":k+" jours";
 return `<button data-set="resultat" data-value="${k}" aria-pressed="${s.resultat===k}" aria-label="${nom}">${nom.replace("ours","<span>ours</span>")}</button>`;
}).join("")}</div>`;
const filtre = (champ,placeholder) => `<input type="search" data-filter="${champ}" value="${esc(s[champ]||"")}" aria-label="${esc(placeholder)}" placeholder="${esc(placeholder)}">`;
const id = (rows,k)=>rows.find(x=>x.id===k);
const params=new URLSearchParams(location.search);
const noms={accueil:["Vue d’ensemble","home"],actions:["Actions du jour","board"],travail:["Production","document"],historique:["Historique","clock"],business:["Résultats business","case"],
  reporting:["Trafic Google","report"],geo:["Citations IA","spark"],indexation:["Indexation","web"],interventions:["Interventions","check"],
  plan:["Plan d’action","list"],engagements:["Engagements","review"],journal:["Rendez-vous","person"],livrables:["Livrables","folder"],sources:["Sources et contrôles","lock"]};
const config={resultat:"28",moisIa:"tous",unite:"semaine",groupe:"semaine",categorie:"redaction",genre:"tous",contenu:"",etat:"tous",
  filtre:"tous",type:"tous",mot:"",tableau:"liste",chantier:"tous",surface:"pages",classe:"toutes",motGoogle:"",indic:"clics",direction:"tous",
  test:"tous",relance:"tous",lettre:"",controle:"tous",motControle:"",index:"tous",pageIndex:"",vueIa:"toutes",brouillons:{},prive:"",fermes:[],recherche:"",archive:"actions",
  datation:"tous",mesure:"",modele:"",colonne:"",moteur:"tous",etatOps:"tous",prodMode:"detail",taille:60,archivesLimite:60,ordre:"recent"};
let d,s,interne,nav,vue,cle,toast,retour,planche=[],modePanne=false,recentes={actions:[],pages:{}},duJour=[],reponses={avis:{},etats:{}},commerce={},envoi=false,arrive=false;
const adresse=()=>d.domaine.endsWith(".localhost")?"Projet interne":d.domaine;
const sauvegarder = ()=>{try{sessionStorage.setItem(cle,JSON.stringify(s));}catch{message("État conservé en mémoire dans cette page.");}};
function message(t){clearTimeout(toast);$("#message").textContent=t;toast=setTimeout(()=>$("#message").textContent="",3500);}
function exporter(nom,cols,lignes){
 const proteger=x=>'"'+String(x??"").replace(/^\s*[=+\-@]/,t=>"'"+t).replaceAll('"','""')+'"';
 const prefixe=[d.domaine,d.identifiant,d.role,d.fictif?"Simulation":"Partielle"];
 const rows=[["Site","Édition","Audience","Couverture",...cols],...lignes.map(row=>[...prefixe,...row])];
 enregistrer(nom+".csv","\ufeff"+rows.map(row=>row.map(proteger).join(";")).join("\r\n")+"\r\n","text/csv;charset=utf-8");
}
function enregistrer(nom,contenu,mime){
 const href=URL.createObjectURL(new Blob([contenu],{type:mime}));const a=document.createElement("a");
 a.href=href;a.download=d.id+"-"+d.role+"-"+nom;a.click();setTimeout(()=>URL.revokeObjectURL(href),3000);
}
function contexte(){
 const fin=d.au;
 const premier=add(d.debutActivite,-((new Date(d.debutActivite+"T12:00:00Z").getUTCDay()+6)%7));
 const debut=s.resultat==="tout"?premier:add(fin,1-Number(s.resultat));
 const mesure=d.fenetres[s.resultat];
 const inclut=x=>d.fictif||x>=debut&&x<=fin;
 // Une action du journal plus récente que le dossier prime sur l’attente qu’il indique.
 const repris=c=>{const e=c.etapes.at(-1),jour=recentes.pages[c.url||c.cible];return e?.type==="attente"&&jour>=e.date?jour:"";};
 return {d,s,interne,nav,vue,reponses,commerce,fin,debut,inclut,enCours,repris,mesure,aujourdhui:d.fictif?d.au:dateLocale(),adresse:adresse(),esc,normal,ton:interne?ton:tonClient,fmt,delta,date,add,range,titre,ligne,bouton,go,lien,vider,champs,table,valeurs,options,filtre,id,icon,exporter,enregistrer,chemin,ouvrir,message};
}
const chemin=fic=>`/${modePanne?"panne/":""}exports/${s.resultat}/${fic}`;
const vueActuelle=()=>{const k=new URLSearchParams(location.search).get("vue");return Object.hasOwn(nav,k)?k:"accueil";};
function syncMenu(){
 const visible=mobile.matches?document.body.classList.contains("nav-open"):!document.body.classList.contains("collapsed");
 $("#toggle").setAttribute("aria-expanded",String(visible));menu.inert=!visible;
 document.querySelector(".workspace").inert=mobile.matches&&visible;
}
function basculerMenu(){
 const ouverture=document.body.classList.toggle(mobile.matches?"nav-open":"collapsed");syncMenu();
 if(mobile.matches&&ouverture)$("aside .mobile").focus();else $("#toggle").focus();
}
function fermerMenu(){document.body.classList.remove("nav-open");syncMenu();}
function changer(v){
 if(!Object.hasOwn(nav,v))return;
 if(panel.open)panel.close();fermerMenu();
 const url=new URL(location.href);url.searchParams.set("vue",v);url.searchParams.delete("mode");url.searchParams.delete("semaine");url.searchParams.delete("fiche");
 if(v!==vue)history.pushState({},"",url);
 vue=v;rendu();window.scrollTo(0,0);page.focus({preventScroll:true});
 actualiserPage();
}
function alerte(){
 return `<button class="qualite" data-open="couverture"><span></span>${d.fictif?"Simulation":d.projet&&!d.renseigne?"À renseigner":"Historique incomplet"}${icon("right",14)}</button>`;
}
function dateLocale(){
 const maintenant = new Date();
 return [maintenant.getFullYear(), String(maintenant.getMonth()+1).padStart(2,"0"), String(maintenant.getDate()).padStart(2,"0")].join("-");
}
function proposerDates(champ, archives){
 const aujourdHui=dateLocale();
 const jours=new Set(Array.from({length:7},(_,i)=>add(aujourdHui,-i)));
 for(const jour of [...archives.split(" "),s.jourActions]){
  if(/^\d{4}-\d{2}-\d{2}$/.test(jour) && jour<=aujourdHui) jours.add(jour);
 }
 const format=new Intl.DateTimeFormat("fr-FR",{day:"numeric",month:"long",year:"numeric"});
 champ.value=jours.has(s.jourActions)?s.jourActions:aujourdHui;
 $("#dates-actions").innerHTML=[...jours].sort().reverse().map(jour=>{
  const libelle=format.format(new Date(jour+"T12:00:00")).replace(/^1 /,"1er ");
  const texte=jour===aujourdHui?"Aujourd’hui · "+libelle:libelle;
  if(jour===champ.value) champ.textContent=texte;
  return `<button type="button" value="${jour}" aria-pressed="${jour===champ.value}">${texte}</button>`;
 }).join("");
 champ.dataset.aujourdhui=aujourdHui;
}
function ouvrirDates(ouvert){
 const champ=$("#jour-actions");
 const volet=$("#dates-actions");
 champ.setAttribute("aria-expanded",String(ouvert));
 volet.hidden=!ouvert;
 if(ouvert){
  const espace=window.innerHeight-champ.getBoundingClientRect().bottom-18;
  volet.style.maxHeight=Math.max(120,Math.min(320,espace))+"px";
  volet.scrollTop=0;
  const actif=volet.querySelector('[aria-pressed="true"]');
  actif.focus({preventScroll:true});
  if(actif.offsetTop+actif.offsetHeight>volet.clientHeight) volet.scrollTop=actif.offsetTop;
 }
}
document.addEventListener("click",event=>{
 if($("#jour-actions")?.getAttribute("aria-expanded")==="true" && !event.target.closest(".choix-date")) ouvrirDates(false);
});
function initialiserDates(){
 const champ=$("#jour-actions");
 const volet=$("#dates-actions");
 proposerDates(champ,"");
 champ.addEventListener("click",()=>ouvrirDates(volet.hidden));
 volet.addEventListener("click",event=>{
  const option=event.target.closest("button");
  if(!option) return;
  s.jourActions=option.value===dateLocale()?"":option.value;
  sauvegarder();
  ouvrirDates(false);
  proposerDates(champ,champ.dataset.archives || "");
  champ.focus({preventScroll:true});
  chargerActions();
 });
 const groupe=$(".choix-date");
 groupe.addEventListener("focusout",event=>{
  if(event.relatedTarget && !groupe.contains(event.relatedTarget)) ouvrirDates(false);
 });
 groupe.addEventListener("keydown",event=>{
  if(event.key==="Escape"){
   ouvrirDates(false);
   champ.focus({preventScroll:true});
  }else if(["ArrowDown","ArrowUp","Home","End"].includes(event.key)){
   event.preventDefault();
   if(volet.hidden) return ouvrirDates(true);
   const options=[...volet.children];
   const index=options.indexOf(event.target);
   const suivant={ArrowDown:index+1,ArrowUp:index-1,Home:0,End:options.length-1};
   options[suivant[event.key]]?.focus();
  }
 });
}
async function chargerActions(){
 const champ=$("#jour-actions"),liste=$("#liste-actions");
 if(!champ||!liste||document.hidden||panel.open)return;
 if(champ.dataset.aujourdhui!==dateLocale())proposerDates(champ,champ.dataset.archives||"");
 const jour=champ.value;
 try{
  const reponse=await fetch("/actions-recentes?date="+encodeURIComponent(jour));
  if(!reponse.ok)throw Error();
  const texte=await reponse.text();
  if(champ.value!==jour||liste.dataset.journal===texte)return;
  const recu=JSON.parse(texte),archives=recu.jours.join(" ");
  duJour=recu.actions;liste.innerHTML=journee(contexte(),duJour,jour);
  if(archives!==champ.dataset.archives){champ.dataset.archives=archives;proposerDates(champ,archives);}
  liste.dataset.journal=texte;
 }catch{
  if(champ.value===jour){delete liste.dataset.journal;liste.textContent="Le journal est momentanément indisponible.";}
 }
}
// Dernières actions du journal. Renvoie vrai quand l’affichage doit changer.
async function lireJournal(){
 if(!interne||d.fictif||!$("#site-actif"))return false;
 let lues;
 try{
  const reponse=await fetch("/actions-recentes");
  if(!reponse.ok)throw Error();
  lues=await reponse.json();
 }catch{lues={...recentes,panne:true};}
 if(JSON.stringify(lues)===JSON.stringify(recentes))return false;
 recentes=lues;return true;
}
// Réponses du client et états du plan, gardés par le serveur. Renvoie vrai quand l’affichage doit changer.
async function lireReponses(){
 let lues;
 try{
  const reponse=await fetch("/reponses/"+d.identifiant);
  if(!reponse.ok)throw Error();
  lues=await reponse.json();
 }catch{lues={...reponses,panne:true};}
 if(JSON.stringify(lues)===JSON.stringify(reponses))return false;
 reponses=lues;return true;
}
// Historique de la Team Performance. Même règle.
async function lireCommerce(){
 if(d.fictif||d.domaine.endsWith(".localhost"))return false;
 try{
  const reponse=await fetch("/commerce-ia?vu="+(commerce.version||""));
  if(!reponse.ok||reponse.status===204)return false;
  commerce=await reponse.json();
 }catch{return false;}
 return true;
}
async function actualiserPage(){
 if(!d||!["accueil","plan","engagements","business"].includes(vue)||document.hidden||panel.open||envoi)return;
 arrive=(await Promise.all([lireJournal(),lireReponses(),lireCommerce()])).some(Boolean)||arrive;
 // Une saisie en cours passe avant l’actualisation des cartes.
 if(!arrive||panel.open||document.activeElement?.matches?.("input,select,textarea"))return;
 arrive=false;rendu();
}
for(const actualiser of [chargerActions,actualiserPage]){
 document.addEventListener("visibilitychange",actualiser);
 window.setInterval(actualiser,30000);
}
function rendu(){
 const u=contexte();
 document.title=d.nom+" · "+nav[vue][0];
 document.documentElement.style.setProperty("--blue",d.couleur);
 $("#company").innerHTML=esc(d.nom)+`<small>${interne&&$("#site-actif")?"Consultant":d.fictif?"Exemple fictif":esc(adresse())}</small>`;
 $("#client").textContent=d.nom;$("#current").textContent=nav[vue][0];
 $("#navigation").innerHTML=Object.entries(nav).map(([k,[label,ic]])=>`<button data-view="${k}" ${k===vue?'aria-current="page"':""}>${icon(ic)}${esc(label)}</button>`).join("");
 const dates=periodeUtile();
 $("#dates").innerHTML=dates?periode():"";
 $("#audience").innerHTML=interne?`<button class="btn" data-act="ouvrirClient">${icon("person",16)}<span>Vue client</span></button>`:`<span class="ident">${icon("person",16)}Client</span>`;
 const vues={travail:production,historique};
 const journal=vue==="actions";
 let contenu;
 if(journal){
  contenu='<div class="home-title">'+titre("Actions du jour",d.nom)+'</div><div class="journal-actions"><div class="ligne-date"><label for="jour-actions">Date du suivi</label><div class="choix-date"><button type="button" id="jour-actions" aria-controls="dates-actions" aria-expanded="false"></button><div id="dates-actions" hidden></div></div></div><div id="liste-actions"></div></div>';
 }else if(vue==="accueil"){
  contenu=ensemble(u,recentes,dates);
 }else{
  contenu=vueProjet(u,nav[vue][0],vues[vue]);
 }
 const stamp=d.projet&&!d.renseigne?"Relevé en attente":date(d.au)+" "+d.au.slice(0,4);
 page.innerHTML=`${d.fictif?`<div class="demo">${esc(d.nom)} · Données fictives ${interne?bouton(modePanne?"Rétablir le CRM":"Simuler une panne CRM","crm","btn"):""}</div>`:""}${contenu}
  <footer><span>${esc(d.nom)} · ${interne?"Consultant":"Client"} · ${stamp}</span>${alerte()}${bouton("Exporter le bilan","edition","text-link","download")}</footer>`;
 if(journal){
  initialiserDates();
  chargerActions();
 }
 page.setAttribute("aria-busy","false");
 syncMenu();
}

function recherche(terme){
 const donnees=[...d.contenus.map(c=>["contenu",c.id,c.titre,c.genre]),
  ...(d.points||[]).map(x=>["point",x.id,x.titre,d.rubriques[x.rubrique]]),
  ...d.actions.map(a=>["action",a.id,a.titre,"Plan d’action"]),
  ...d.travaux.map(a=>["activite",a.id,a.titre,a.categorie]),
  ...d.appels.map(a=>["call",a.id,a.titre,"Rendez-vous"]),
  ...d.engagements.map(a=>["engagement",a.id,a.titre,"Engagement"]),
  ...remis({d}).filter(a=>a.open==="document").map(a=>["document",a.id,a.titre,"Livrable"]),
  ...(d.geo?.groupes||[]).map(q=>["question",q.id,q.question,"Citations IA"]),
  ...recentes.actions.map(x=>["suivi",x.cle,x.titre,"Actions du jour · "+x.statut])];
 const selection=donnees.filter(item=>normal(item.slice(2).join(" ")).includes(normal(terme.trim())));
 return selection.map(([type,k,nom,quoi])=>`<button class="related" data-open="${type}" data-id="${esc(k)}"><span>${esc(nom)}<small>${esc(quoi)}</small></span>${icon("right",15)}</button>`).join("")||vider("Aucun résultat dans cette édition.");
}
// Le module réservé au consultant applique le choix et actualise les images.
const choixIcone=()=>!interne||!$("#site-actif")?"":`<h3>Logo</h3><div class="choix-icone"><img src="/icone" width="48" height="48" alt="Logo actuel de ${esc(d.nom)}"><div>
 ${d.fictif||d.domaine.endsWith(".localhost")?"":'<button class="btn" data-icone="actualiser">Logo du site</button>'}
 <button class="btn" data-icone="degrade">Carré bleu</button><button class="btn" data-icone="image">Choisir une image</button></div></div><p id="etat-icone" class="source" role="status"></p>`;
function panneau(type,k){
 const u=contexte();
 if(type==="suivi")return panneauSuivi(u,[...(vue==="actions"?duJour:[]),...recentes.actions],k);
 if(d.projet){
  const fiche=panneauProjet(u,type,k);
  if(fiche)return fiche;
 }
 if(type==="recherche")return ["Rechercher",`<input type="search" id="query" aria-label="Rechercher dans le dossier" placeholder="Titre, tâche, question, engagement…" value="${esc(s.recherche)}"><div id="findings">${recherche(s.recherche)}</div>`];
 if(type==="reset")return ["Réinitialiser cet onglet ?",`<p>Cette action efface les filtres et les ${interne?"notes":"saisies en cours"} de cet onglet. ${d.projet?"Le projet et les réponses enregistrées":interne?"Les réponses du client et les états du plan":"Vos réponses enregistrées"} restent.</p><div class="actions">${bouton("Annuler","close","btn")}${bouton("Réinitialiser","confirmer","btn primary")}</div>`];
 if(type==="preuve"){
  const q=d.sources[k];if(!q)return ["Source absente",vider("La pièce demandée n’est pas dans cette édition.")];
  return [q.nom,`<p>${esc(q.description)}</p>${champs([["Arrêt de la source",date(q.fin,true)+" "+q.fin.slice(0,4)],["Domaine",d.domaine],["Référence",k]])}
    ${interne?refInterne(u,{fichier:q.fichier,empreinte:q.sha256}):""}
    ${interne&&q.fichier?`<a class="btn" download href="/preuve/${esc(k)}.txt">Référence de la pièce</a>`:""}`];
 }
 if(["contenu","liste","ancien","methode","activite","couverture","revision","sessions","session"].includes(type))return detailContenu(u,type,k);
 if(type==="seo")return detailSeo(u,type,k);
 return ["Indisponible",vider("Aucune pièce pour cette sélection.")];
}
function ouvrir(type,k="",ajouter=true){
 if(!panel.open)retour=document.activeElement;
 if(ajouter)planche.push([type,k]);
 const [nom,corps]=panneau(type,k);
 panel.innerHTML=`<div class="panel-bar">${planche.length>1?bouton("Retour","back","back","back"):`<span>${esc(d.nom)}</span>`}
 <button class="icon" data-act="close" aria-label="Fermer">${icon("close",21)}</button></div><div class="panel-body">
 <h2 id="panelTitle" tabindex="-1">${esc(nom)}</h2>${corps}${type==="mission"?choixIcone():""}</div>`;
 if(!panel.open)panel.showModal();panel.scrollTop=0;
 (type==="recherche"?$("#query"):$("#panelTitle")).focus({preventScroll:true});
}
function mettreAJour(champ,valeur){
 if(!Object.hasOwn(config,champ))return;
 if(new URLSearchParams(location.search).has("semaine")){
  const propre=new URL(location.href);propre.searchParams.delete("semaine");history.replaceState({},"",propre);
 }
 s[champ]=valeur;
 if(["resultat","groupe","type","archive","datation","motControle","ordre"].includes(champ))s.taille=60;
 if(["resultat","genre","categorie","unite","etat"].includes(champ))s.fermes=[];
 sauvegarder();rendu();
}
function standard(){
 const depart={...config,brouillons:{},fermes:[],resultat:d.defaut};
 try{return {...depart,...JSON.parse(sessionStorage.getItem(cle)||"{}")};}catch{return depart;}
}
async function charger(){
 const courante=new URLSearchParams(location.search);
 modePanne=courante.get("crm")==="indisponible";
 const reponse=await fetch(modePanne?"/panne/dossier.json":"/dossier.json");
 if(!reponse.ok&&modePanne){const url=new URL(location.href);url.searchParams.delete("crm");history.replaceState({},"",url);return charger();}
 if(!reponse.ok)throw Error("Dossier manquant");
 d=await reponse.json();interne=d.role==="consultant";
 if(!d.evenements.every(e=>e.mission===d.id))throw Error("Dossier non concordant");
 cle=`suivi-v8:${d.id}:${d.role}`;
 recentes={actions:[],pages:{}};reponses={avis:{},etats:{}};commerce={};
 s=standard();
 // Les éditions archivées et les filtres mémorisés utilisent encore l’ancien libellé.
 for(const contenu of d.contenus){
  if(contenu.statut==="Remis") contenu.statut="Non publié";
 }
 if(s.etat==="Remis") s.etat="Non publié";
 if(!d.fenetres[s.resultat])s.resultat=d.defaut;
 nav=Object.fromEntries(Object.entries(noms).filter(([k])=>(k!=="actions"||(interne&&!d.fictif&&$("#site-actif")))&&(k!=="sources"||interne)&&(d.projet||((k!=="travail"||d.contenus.length)&&(k!=="indexation"||d.indexation)))));
 if(d.projet){
  document.querySelector('[data-act="preview"]').hidden=true;
 }
 vue=vueActuelle();
 await Promise.all([lireJournal(),lireReponses(),lireCommerce()]);
 const semaine=courante.get("semaine");
 const selection=vue==="travail"&&semaine&&/^\d{4}-\d\d-\d\d$/.test(semaine)&&semaine<=d.au&&semaine>=add(d.debutActivite,-6);
 if(selection)Object.assign(s,{resultat:"tout",categorie:"redaction",unite:"semaine",genre:"tous",etat:"tous",contenu:"",fermes:[]});
 rendu();
 const fiche=courante.get("fiche");
 if(vue==="accueil"&&(fiche==="mission"||fiche==="edition"))ouvrir(fiche,"");
 if(selection){
  const bloc=$(`[data-period="${semaine}"]`);
  if(bloc){
   bloc.scrollIntoView({block:"start"});
   (bloc.querySelector("summary")||bloc).focus({preventScroll:true});
  }
 }
}
function ouvrirClient(){
 if(!interne||!d.portClient)return;
 const target=new URL(location.href);target.port=d.portClient;
 target.searchParams.delete("mode");target.searchParams.delete("crm");
 if(vue==="sources"||vue==="actions")target.searchParams.set("vue","accueil");
 window.open(target.href,"_blank","noopener,noreferrer");
}
function modifierVue(mode){
 const url=new URL(location.href);
 if(mode)url.searchParams.set("crm","indisponible");else url.searchParams.delete("crm");
 location.assign(url.href);
}
// Enregistrer une réponse ou un état. Renvoie le motif d’un échec, sinon une chaîne vide.
const enregistrerReponse=(sujet,valeur,remarque="")=>envoyer("/reponses/"+d.identifiant,{sujet,valeur,remarque},lu=>{reponses=lu;});
async function envoyer(adresse,corps,ranger){
 const poster=()=>fetch(adresse,{method:"POST",headers:{"Content-Type":"application/json","X-Projet":reponses.cle||""},body:JSON.stringify(corps)});
 envoi=true;
 try{
  let recu=await poster();
  // Le service a redémarré depuis l’ouverture de la page : la clé d’écriture a changé.
  if(recu.status===403){await lireReponses();recu=await poster();}
  if(!recu.ok)return await recu.text()||"L’enregistrement a échoué. Rechargez la page, puis réessayez.";
  ranger(await recu.json());return "";
 }catch{return "Le suivi ne répond pas. L’enregistrement n’est pas confirmé.";}
 finally{envoi=false;}
}
async function partagerCommerce(){
 if(envoi)return;
 const oui=!commerce.partage;
 const souci=await envoyer("/commerce-ia",{partage:oui},lu=>{commerce=lu;});
 rendu();$('[data-act="partagerCommerce"]')?.focus({preventScroll:true});
 message(souci||(oui?"Le client voit maintenant cet historique.":"Cet historique n’est plus dans la vue client."));
}
async function repondre(sujet,valeur){
 if(envoi)return;
 const remarque=(s.brouillons[sujet]||"").trim();
 if(aPreciser.includes(valeur)&&!remarque){
  $("#commentError").textContent=valeur==="question"?"Écrivez votre question.":"Indiquez la modification souhaitée.";$("#avis").focus();return;
 }
 const souci=await enregistrerReponse(sujet,valeur,remarque);
 if(souci){$("#commentError").textContent=souci;return;}
 if(valeur)delete s.brouillons[sujet];
 sauvegarder();panel.close();rendu();
 message(interne?"Le client peut répondre de nouveau.":valeur?"Réponse enregistrée. Votre consultant la voit dans son suivi.":"Réponse retirée.");
}
async function noterEtat(id,valeur){
 if(envoi)return;
 const souci=await enregistrerReponse("action:"+id,valeur);
 rendu();ouvrir("action",id,false);$("#etatAction")?.focus();
 if(souci)$("#commentError").textContent=souci;else message("État enregistré.");
}
const commandes={
 menu:basculerMenu,close:()=>panel.close(),back:()=>{planche.pop();ouvrir(...planche.at(-1),false);},
 search:()=>ouvrir("recherche"),reset:()=>ouvrir("reset"),edition:()=>ouvrir("edition"),preview:()=>ouvrir("preview"),
 confirmer:()=>{try{sessionStorage.removeItem(cle);}catch{}s=standard();if(modePanne)modifierVue(false);else changer("accueil");},
 ouvrirClient,partagerCommerce,commerceCsv:()=>csvCommerce(contexte()),crm:()=>modifierVue(!modePanne),
 siteCsv:()=>csvProjet(contexte()),siteHistorique:()=>csvProjet(contexte(),"historique"),siteGoogle:()=>csvProjet(contexte(),"reporting"),
 suite:()=>{s.taille+=100;sauvegarder();rendu();},actCsv:()=>activiteCsv(contexte()),sessionsCsv:()=>activiteCsv(contexte(),true),
 print:()=>{panel.close();window.print();},
 accordion:()=>{const groupes=$$("details.week");s.fermes=groupes.some(x=>x.open)?groupes.map(x=>x.dataset.period):[];sauvegarder();rendu();},
 call:()=>ouvrir("preparation"),choix:()=>ouvrir("decision"),
 resetProd:()=>{Object.assign(s,{genre:"tous",etat:"tous",contenu:"",categorie:"redaction",fermes:[]});sauvegarder();rendu();},
};
document.addEventListener("click",event=>{
 const b=event.target.closest("button");if(!b)return;
 const a=b.dataset;
 if(mobile.matches&&b.closest("aside")&&!b.closest("#choix-site")&&a.act!=="menu")fermerMenu();
 if(a.act&&commandes[a.act])return commandes[a.act]();
 if(a.view)return changer(a.view);
 if(a.open)return ouvrir(a.open,a.id);
 if(a.set){
  mettreAJour(a.set,a.set==="colonne"&&s.colonne===a.value?"":a.value);
  $(`button[data-set="${a.set}"][data-value="${a.value}"]`)?.focus({preventScroll:true});return;
 }
 if(a.prod){
  s.categorie=a.prod;s.genre="tous";s.etat="tous";s.contenu="";s.fermes=[];s.unite="semaine";sauvegarder();changer("travail");
 }
 if(a.week){
  const bloc=$(`[data-period="${a.week}"]`);if(!bloc)return;
  if(bloc.tagName==="DETAILS")bloc.open=true;
  bloc.scrollIntoView({block:"start"});(bloc.querySelector("summary")||bloc).focus({preventScroll:true});return;
 }
 if(a.sujet)return repondre(a.sujet,a.reponse);
});
document.addEventListener("change",event=>{
 const b=event.target;
 if(b.dataset.champ)return mettreAJour(b.dataset.champ,b.value);
 if(b.id==="etatAction")return noterEtat(planche.at(-1)[1],b.value);
});
document.addEventListener("input",event=>{
 const {id,value,dataset}=event.target;
 if(id==="query"){s.recherche=value;$("#findings").innerHTML=recherche(value);}
 if(id==="avis"){s.brouillons[dataset.sujet]=value;$("#commentError").textContent="";}
 if(id==="prive"&&interne)s.prive=value;
 if(dataset.filter){
  const caret=event.target.selectionStart,k=dataset.filter;
  s[k]=value;s.taille=60;rendu();const cible=$(`[data-filter="${k}"]`);cible?.focus({preventScroll:true});cible?.setSelectionRange(caret,caret);
 }
 sauvegarder();
});
page.addEventListener("toggle",ev=>{
 if(!ev.target.matches("details.week")||!ev.target.isConnected)return;
 const blocs=$$("details.week");s.fermes=blocs.filter(x=>!x.open).map(x=>x.dataset.period);
 const b=$('[data-act="accordion"]');if(b)b.textContent=blocs.some(x=>x.open)?"Tout replier":"Tout déplier";sauvegarder();
},true);
panel.addEventListener("close",()=>{planche=[];if(retour?.isConnected)retour.focus({preventScroll:true});else page.focus({preventScroll:true});});
panel.addEventListener("click",e=>{if(e.target===panel&&e.clientX<panel.getBoundingClientRect().left)panel.close();});
document.addEventListener("keydown",e=>{
 if($("#creation")?.open||(e.key==="Escape"&&$("#site-actif")?.getAttribute("aria-expanded")==="true"))return;
 if(e.key==="Escape"&&!panel.open&&document.body.classList.contains("nav-open"))basculerMenu();
 if(panel.open)return;
 if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==="k"){e.preventDefault();fermerMenu();ouvrir("recherche");}
 const g=e.target.closest("[data-graph]");if(!g)return;
 if(["ArrowLeft","ArrowRight"].includes(e.key)){e.preventDefault();focusPoint(contexte(),g,null,e.key==="ArrowLeft"?-1:1);}
 if(e.key==="Enter"){e.preventDefault();ouvrir("seo",g.dataset.graph);}
 if(e.key==="Escape")g.querySelector("output").hidden=true;
});
document.addEventListener("pointermove",e=>{const g=e.target.closest("[data-graph]");if(g)focusPoint(contexte(),g,e.clientX);});
document.addEventListener("click",e=>{const g=e.target.closest("[data-graph]");if(g)ouvrir("seo",g.dataset.graph);});
for(const ev of ["pointerout","focusout"])document.addEventListener(ev,e=>{const g=e.target.closest("[data-graph]");if(g&&!g.contains(e.relatedTarget))g.querySelector("output").hidden=true;});
document.addEventListener("focusin",e=>{if(e.target.matches("[data-graph]"))focusPoint(contexte(),e.target);});
mobile.addEventListener("change",()=>{fermerMenu();if(d&&s&&nav)rendu();});
window.addEventListener("popstate",()=>{if(panel.open)panel.close();vue=vueActuelle();rendu();});
$$("[data-icon]").forEach(n=>n.innerHTML=icon(n.dataset.icon));
try{await charger();}
catch(error){page.setAttribute("aria-busy","false");page.innerHTML='<p role="alert">Cette édition ne peut pas être lue. Vérifiez les sources du dossier.</p>';console.error(error);}
