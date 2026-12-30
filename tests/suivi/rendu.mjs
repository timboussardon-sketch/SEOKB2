// Vérification des fonctions de rendu sur les éditions reçues en entrée, sans navigateur ni réseau.
import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { liste } from "../../scripts/suivi/production.js";
const suiviUrl=new URL("../../scripts/suivi/",import.meta.url);
const lire=f=>JSON.parse(readFileSync(f,"utf8"));
const props=new Map();
const el=selector=>{
 if(!props.has(selector))props.set(selector,{
   innerHTML:"",textContent:"",dataset:{},querySelectorAll(){return []},style:{setProperty(){}},classList:{contains(){return false},toggle(){},remove(){}},
   addEventListener(){},focus(){},setAttribute(){},getAttribute(){},showModal(){this.open=true},close(){this.open=false}
 });
 return props.get(selector);
};
globalThis.location=new URL("http://localhost/");
globalThis.window={setInterval(){},addEventListener(){},scrollTo(){}};
globalThis.history={pushState(){}};
globalThis.matchMedia=()=>({matches:false,addEventListener(){}});
globalThis.sessionStorage={getItem(){return null},setItem(){}};
const ecoutes={click:[],input:[],change:[],visibilitychange:[]};
globalThis.document={querySelector:el,querySelectorAll(){return []},addEventListener(type,action){ecoutes[type]?.push(action)},body:el("body"),documentElement:el("html")};
let d;
// Un état par statut du journal, avec une tâche oubliée et des caractères à échapper.
const jour=n=>{const x=new Date(Date.now()-86400000*n);return [x.getFullYear(),String(x.getMonth()+1).padStart(2,"0"),String(x.getDate()).padStart(2,"0")].join("-");};
const journal=[["bloque","Bloqué",3,"rouge"],["ancien","À faire",15,"rouge"],["cours","En cours",0,"gris"],["afaire","À faire",1,"gris"],["choix","À faire",1,"rouge",true],["fait","Réalisé",2,"vert"],["jadis","Réalisé",60,"vert"]].map(([cle,statut,n,col,decision=false])=>(
 {cle,statut,col,decision,age:n,jour:jour(n),titre:`JOURNAL <${cle}> & "suite"`,bilan:"Résultat <vérifié>",suite:"Étape suivante",liens:[["Pièce","https://exemple.fr/?a=1&b=2"]]}));
// Le guide mis en ligne après l’arrêté du dossier ne doit plus attendre de validation.
const pages={"https://atelier-azur.example/guide-ancien/":"2026-12-26"};
let muet=false,sourd=false,commerce=null,recues={avis:{},etats:{},cle:"a"},cleServeur="a",envois=[];
const dit=(valeur,remarque="",avant=[])=>({actuelle:valeur?{titre:"Texte",valeur,remarque,quand:jour(0)+"T09:05+08:00"}:null,avant});
globalThis.fetch=async(url,options)=>{
 if(String(url).startsWith("/commerce-ia")){
  if(options)commerce={...commerce,version:"c"+Math.random(),partage:JSON.parse(options.body).partage?jour(0)+"T09:05+08:00":null};
  else if(commerce&&url==="/commerce-ia?vu="+commerce.version)return {ok:true,status:204};
  return commerce?{ok:true,status:200,json:async()=>structuredClone(commerce)}:{ok:false,status:404,text:async()=>""};
 }
 if(String(url).startsWith("/reponses/")){
  assert.equal(url,"/reponses/"+d.identifiant);
  if(sourd)return {ok:false,status:503,text:async()=>"L’enregistrement a échoué sur ce poste. Réessayez."};
  if(options){
   if(options.headers["X-Projet"]!==cleServeur)return {ok:false,status:403,text:async()=>""};
   const {sujet,valeur,remarque}=JSON.parse(options.body),[genre,k]=sujet.split(":");
   envois.push([sujet,valeur,remarque]);recues=structuredClone(recues);
   if(genre==="action")recues.etats[k]={valeur,quand:jour(0)+"T09:05+08:00"};else recues.avis[sujet]=dit(valeur,remarque);
  }
  recues.cle=cleServeur;
  return {ok:true,status:200,json:async()=>structuredClone(recues)};
 }
 const recentes=String(url).startsWith("/actions-recentes"),jusque=String(url).split("date=")[1]||jour(0);
 const recu=recentes?{actions:structuredClone(journal).filter(x=>x.jour<=jusque),jours:journal.map(x=>x.jour),pages}:d;
 return {ok:!recentes||!muet,json:async()=>recu,text:async()=>JSON.stringify(recu)};
};
const appUrl=new URL("app.js",suiviUrl);
const code=readFileSync(appUrl,"utf8").replaceAll(/from "\.\/([\w.]+)"/g,(_,f)=>"from "+JSON.stringify(new URL(f,appUrl).href))+"\nexport {contexte,charger,changer,panneau,mettreAJour,commandes,nav};\n//# sourceURL=app-test.mjs";
const chargeur="data:text/javascript;base64,"+Buffer.from(code).toString("base64");
const cliquer=dataset=>{for(const action of ecoutes.click)action({target:{closest:x=>x==="button"?{dataset,closest(){return null}}:null}})};
const saisir=(type,target)=>{for(const action of ecoutes[type])action({target:{dataset:{},...target}})};
const attendre=async()=>{for(let i=0;i<4;i++)await new Promise(setImmediate);};
let app,nv=0,nd=0,nt=0;
// Les messages qui n’apparaissent dans aucun rendu vouvoient aussi.
for(const f of readdirSync(suiviUrl).filter(x=>/\.(?:js|html)$/.test(x))){
 const t=readFileSync(new URL(f,suiviUrl),"utf8").match(/.{0,30}(?:Actualise|Ajoute|Choisis|Clique|Indique|Ouvre|Sélectionne|Vérifie) (?:la|le|les|un|une|ce|cette) .{0,20}/);
 assert(!t,f+" · "+t?.[0]);
}
// Statuts employés dans les dossiers et leur couleur attendue, la même dans toutes les pages.
const couleurs={
 vert:["Publié","Validée","Fait","Réalisé","Terminés","Tenu","Remis","Erreur corrigée","En ligne","Mis en ligne","Déployé","En hausse"],
 rouge:["Votre avis est attendu","Votre réponse est attendue","Bloqué","À valider","À décider","À relancer","En attente de validation","En retard","Sans preuve","Refusé","En baisse","À corriger","Question à traiter","Modification à traiter","Demande de délai à traiter","Fait selon le client, à vérifier"],
 gris:["Accord du client","Accord donné","Question posée","Modification demandée","Autre délai demandé","Fait, en attente de contrôle","À examiner","À faire","À publier","À réaliser","À livrer","À mettre en ligne","à mesurer","En cours","En cours de publication","Bientôt publié","Presque terminé","Mise en ligne prévue","Sera publié lundi","En attente","En attente de mise en ligne","Convenu","Proposé","Brouillon interne","Non validé","Non publié","Pas terminé","Partiellement réalisé","Débloqué","indécidable"]
};
// Chez le client, seuls sa réponse attendue et un chiffre en baisse passent en rouge.
const duClient=mot=>/^Votre |baisse|recul/.test(mot);
const decode=x=>x.replaceAll("&amp;","&").replaceAll("&#39;","'").replaceAll("&quot;",'"').replaceAll("&lt;","<").replaceAll("&gt;",">");
function verifier(texte,repere){
 for(const t of texte.matchAll(/<thead>(.*?)<\/thead><tbody>(.*?)<\/tbody>/gs)){
  const colonnes=[...t[1].matchAll(/<th[^>]*>(.*?)<\/th>/gs)].slice(1).map(x=>x[1]);
  for(const l of t[2].split("</tr>").slice(0,-1))assert.deepEqual([...l.matchAll(/<td data-col="([^"]*)"/g)].map(x=>x[1]),colonnes,repere+" titres de colonnes");
 }
 const erreur=texte.match(/.{0,35}(?:undefined|NaN|\[object Object\]|indisponible pour ce dossier|Fiche indisponible|Source absente|dossier ne peut pas|href="#|\b(?:Choisis|Ouvre|Clique|Vérifie) |[Vv]isibilité).{0,35}/);
 assert(!erreur,repere+" · "+erreur?.[0]);
 // Un même mot garde la même couleur dans toutes les pages.
 for(const [,teinte,mot] of texte.matchAll(/class="(?:status )?(rouge|vert|gris)">(?:<svg.*?<\/svg>)?([^<]+)</g))assert.equal(teinte,app.contexte().ton(decode(mot)),repere+" · "+mot);
 if(d.role==="client"){
  const fuite=texte.match(/.{0,20}(?:\/Users\/|\/documents\/|\/preuve\/|id="prive"|Brouillon interne|INTERNE|JOURNAL|actions-recentes|dossier-prive).{0,25}/);
  assert(!fuite,repere+" · "+fuite?.[0]);
  for(const [,mot] of texte.matchAll(/class="(?:status )?rouge">(?:<svg.*?<\/svg>)?([^<]+)</g))assert(duClient(decode(mot)),repere+" rouge · "+mot);
  assert(!texte.includes("alerte-bloc"),repere+" alerte");
 }
}
function approfondir(html,visites){
 for(const rep of html.matchAll(/<button [^>]*data-open="([^"]+)"([^>]*)>/g)){
  const id=decode(rep[2].match(/data-id="([^"]*)"/)?.[1]||"");
  const k=rep[1]+" "+id;
  if(visites.has(k))continue;
  visites.add(k);
  const fiche=app.panneau(rep[1],id);
  assert(fiche&&fiche[0]&&fiche[1],k);
  verifier(fiche.join("\n"),k);nd++;
  approfondir(fiche[1],visites);
 }
}
// Des réponses IA aux clients : quatre origines, des minimums signalés, et rien chez le client sans partage.
async function essayerCommerce(){
 const recu=d.essaiCommerce,moi=d.role==="consultant",nom=[d.id,d.role,"commerce"].join(" "),titre="Des réponses IA aux clients";
 const page=()=>decode(el("#page").innerHTML),voir=async x=>{commerce=x&&structuredClone(x);await app.charger();app.changer("business");verifier(el("#page").innerHTML,nom);nv++;return page();};
 assert(!(await voir(null)).includes(titre),nom+" absent");
 const vide=await voir({version:"c0",releve:null});
 assert.equal(vide.includes("restent inconnues"),moi,nom+" sans historique");
 const plein=await voir(recu.plein);
 for(const mot of [titre,"Directement attribuable","Assistée","Déclarative","Non attribuable","1 montant à vérifier","Non relié à l’IA","Au moins 1","0 à ce stade","Août 2026","/guide","Perplexity","ChatGPT, série 2","Premier achat","Non comparable","Panneau Sources","n’attribuent aucune vente"])assert(plein.includes(mot),nom+" "+mot);
 assert(/1.200 EUR/.test(plein)&&/3.000 USD/.test(plein),nom+" montants");
 for(const mot of ["Écarts relevés dans les exports","partagerCommerce"])assert.equal(plein.includes(mot),moi,nom+" "+mot);
 assert(!/\d{4}-\d\d-\d\d|undefined|NaN|\[object/.test(plein.replace(/<[^>]*>/g," ")),nom+" valeur brute");
 app.mettreAJour("moisIa","2026-10");verifier(el("#page").innerHTML,nom);
 const tableau=page().split("Chiffre d’affaires vérifié")[1].split("</tbody>")[0];
 assert(tableau.includes("Octobre 2026")&&!tableau.includes("Août 2026"),nom+" filtre");
 app.mettreAJour("moisIa","2026-09");
 assert(page().includes("Évolutions en septembre 2026")&&page().includes("Non comparable : 1 réponse à déterminer"),nom+" réponse à déterminer");
 app.mettreAJour("moisIa","tous");
 const sans=await voir(recu.sans);
 assert(sans.includes("Non mesuré")&&!sans.includes("EUR"),nom+" sources absentes");
 if(moi)for(const mot of ["Le client voit cet historique depuis le","Vous seul voyez cet historique"]){cliquer({act:"partagerCommerce"});await attendre();assert(page().includes(mot),nom+" "+mot);}
 commerce=null;
}
try{
for (d of lire(0)){
 const {id:nom,role,scenario}=d;
 if(!app)app=await import(chargeur);
 else await app.charger();
 assert.equal(app.contexte().interne,role==="consultant");
 if(d.essaiCommerce){await essayerCommerce();continue;}
 for(const [teinte,mots] of Object.entries({...couleurs,gris:[...couleurs.gris,"Annulé après rédaction"]}))for(const mot of mots)assert.equal(app.contexte().ton(mot),role==="client"&&teinte==="rouge"&&!duClient(mot)?"gris":teinte,mot);
 assert.equal(Object.hasOwn(app.nav,"sources"),role==="consultant");
 const fiche=app.panneau("mission","");
 assert.ok(fiche[1].includes(d.objectif));
 verifier(fiche.join("\n"),"Fiche de mission");
 // Une intervention garde ses contrôles à quatre échéances.
 for(const x of d.points)for(const n of x.rubrique==="interventions"?[7,28,56,91]:[])assert(app.panneau("point",x.id)[1].includes("J+"+n),x.id+" J+"+n);
 // Vue d’ensemble : chaque période, colonnes réduites puis ouvertes une à une.
 const suiviVisible=role==="consultant"&&!d.fictif;
 const periodes=Object.keys(d.fenetres);
 for(const k of periodes){
  app.mettreAJour("resultat",k);
  for(const colonne of ["","rouge","gris","vert"]){
   app.mettreAJour("colonne",colonne);
   const page=el("#page").innerHTML,repere=[nom,role,scenario,k,"ensemble",colonne].join(" ");
   verifier(page,repere);nv++;
   assert(page.includes("<h1>")&&page.includes('class="ensemble"'),repere);
   assert(!/<(?:strong|h1|span)><(?!\/)/.test(page.replace(/<strong><\/strong>/g,"")),repere);
   for(const x of page.matchAll(/data-view="([^"]+)"/g))assert(Object.hasOwn(app.nav,x[1]),repere+" lien "+x[1]);
   approfondir(page,new Set());
   // Un contrôle dont la date est passée sans relevé se signale au consultant, jamais au client.
   const reference=d.fictif?d.au:jour(0),dernier=d.serie.at(-1)?.date||d.business?.fin;
   const passes=(d.interventions||[]).flatMap(o=>o.jalons).filter(j=>j.verdict==="à mesurer"&&j.date>dernier&&j.date<=reference).length;
   if(role==="client"||!passes)assert(!page.includes('data-open="echeances"'),repere);
   else if(colonne==="rouge"){
    assert(page.includes("<strong>"+passes+" contrôle"),repere+" contrôles attendus "+passes);
    assert.equal(app.panneau("echeances","")[1].match(/data-open="intervention"/g).length,passes,repere);
   }
   for(const l of journal){
    if(suiviVisible&&l.col!==colonne&&l.cle!=="bloque")continue;
    const attendu=suiviVisible&&(l.statut!=="Réalisé"||k==="tout"||Number(k)>l.age);
    assert.equal(page.match(new RegExp('class="carte (\\w+)" data-open="suivi" data-id="'+l.cle+'"'))?.[1],attendu?l.col:undefined,repere+" "+l.cle);
   }
  }
 }
 // Le même bouton ouvre la colonne puis la referme.
 app.mettreAJour("colonne","");
 const suite=el("#page").innerHTML.match(/class="pile-suite" data-set="colonne" data-value="(\w+)" aria-expanded="false"/);
 if(suite){
  cliquer({set:"colonne",value:suite[1]});
  assert(el("#page").innerHTML.includes('data-value="'+suite[1]+'" aria-expanded="true"'));
  cliquer({set:"colonne",value:suite[1]});
  assert.equal(app.contexte().s.colonne,"");
 }
 // Actions du jour : les mêmes cartes, rangées par statut. Une action ouverte y reste, une action réalisée garde son jour.
 if(suiviVisible){
  const tons={"À faire":"gris","En cours":"gris","Bloqué":"rouge","Réalisé":"vert"};
  for(const [age,attendues] of [[0,["À faire ancien","À faire afaire","À faire choix","En cours cours","Bloqué bloque"]],[2,["À faire ancien","Bloqué bloque","Réalisé fait"]]]){
   app.contexte().s.jourActions=age?jour(age):"";app.changer("actions");await new Promise(setImmediate);
   const blocs=el("#liste-actions").innerHTML.split("<section").slice(1),vues=[];
   assert.deepEqual(blocs.map(x=>x.match(/<h2>([^<]+)/)[1]),Object.keys(tons));
   for(const bloc of blocs){
    const nom=bloc.match(/<h2>([^<]+)/)[1],cles=[...bloc.matchAll(/data-open="suivi" data-id="([^"]+)"/g)].map(x=>x[1]);
    assert(bloc.includes('class="colonne '+(cles.length?tons[nom]:"gris")+'"'),nom);
    assert(bloc.includes("<span>"+cles.length+"</span></h2>"),nom);
    vues.push(...cles.map(x=>nom+" "+x));
   }
   assert.deepEqual(vues.sort(),attendues.sort());
   assert.equal(el("#liste-actions").innerHTML.includes("Sans nouvelle depuis 15 jours"),!age);
   assert.equal(el("#liste-actions").innerHTML.includes("Décision attendue"),!age);
   if(age)assert(app.panneau("suivi","fait")[1].includes("Résultat &lt;vérifié&gt;"));
  }
  app.contexte().s.jourActions="";app.changer("accueil");
 }
 // Un journal muet se signale. La page n’annonce pas pour autant que rien n’est enregistré.
 muet=true;await app.charger();
 assert.equal(el("#page").innerHTML.includes("Le journal des actions ne répond pas"),suiviVisible);
 if(suiviVisible)assert(!el("#page").innerHTML.includes("Aucune action enregistrée"));
 muet=false;await app.charger();
 assert(!el("#page").innerHTML.includes("Le journal des actions ne répond pas"));
 // Réponses du client : un même état dans chaque page. Une demande attend le consultant, un accord n’attend plus personne.
 await attendre();
 const moi=role==="consultant",sansBalise=x=>decode(x.replace(/<[^>]+>/g,"")),remarque='Précision <"1"> & suite';
 const reponses={accord:["Accord du client","Accord donné"],modification:["Modification à traiter","Modification demandée"],question:["Question à traiter","Question posée"],
  fait:["Fait selon le client, à vérifier","Fait, en attente de contrôle"],delai:["Demande de délai à traiter","Autre délai demandé"]};
 const charge=async(avis,etats={})=>{recues={avis,etats:moi?etats:{},cle:cleServeur};await app.charger();app.mettreAJour("resultat",Object.keys(d.fenetres).at(-1));};
 // Couleur, état et texte d’une carte de la Vue d’ensemble, toutes colonnes ouvertes.
 const carteDe=(type,k)=>{
  app.changer("accueil");
  for(const col of ["rouge","gris","vert"]){
   app.mettreAJour("colonne",col);
   const m=el("#page").innerHTML.match(new RegExp(`class="carte (\\w+)" data-open="${type}" data-id="${k}">(.*?)</button>`,"s"));
   if(m){app.mettreAJour("colonne","");return [m[1],decode(m[2].match(/<b>([^<]*)/)[1]),sansBalise(m[2])];}
  }
  app.mettreAJour("colonne","");
 };
 const teinteDe=(valeur)=>moi&&valeur!=="accord"?"rouge":"gris";
 async function partout(sujet,type,k,valeurs,pages){
  for(const valeur of valeurs){
   await charge({[sujet]:dit(valeur,remarque,[{titre:"Ancien",valeur:"question",remarque:"Avant <b>",quand:"2026-12-01T08:00+08:00"}])});
   const etat=reponses[valeur][moi?0:1],repere=[nom,role,scenario,sujet,valeur].join(" "),[teinte,affiche,texte]=carteDe(type,k);
   assert.deepEqual([teinte,affiche],[teinteDe(valeur),etat],repere);
   assert(texte.includes(remarque)&&!el("#page").innerHTML.includes('<"1">'),repere);
   for(const vue of pages){app.changer(vue);const page=el("#page").innerHTML;verifier(page,repere+" "+vue);assert(decode(page).includes(etat),repere+" "+vue);}
   const fiche=app.panneau(type,k)[1];
   verifier(fiche,repere);
   for(const attendu of [etat,remarque,"à 09 h 05","1er décembre à 08 h 00 · J’ai une question · Au sujet de « Ancien »","Avant <b>"])assert(decode(fiche).includes(attendu),repere+" "+attendu);
   assert(!fiche.includes('<"1">')&&!fiche.includes("Avant <b>"),repere+" échappement");
   assert.equal(fiche.includes("Redemander une réponse"),moi&&valeur!=="accord",repere);
   assert.equal(fiche.includes('<textarea id="avis"'),!moi,repere);
  }
 }
 if(d.renseigne){
  const origine=d.points;
  d.points=[...origine,{id:"point-photos",titre:"Envoyer les photos",statut:"En attente",responsable:"Client",date:d.au,rubrique:"plan",detail:"Dix vues",source:"Compte rendu"}];
  await charge({});
  assert.deepEqual(carteDe("point","point-photos").slice(0,2),moi?["gris","En attente"]:["rouge","Votre réponse est attendue"]);
  app.changer("plan");assert.equal(el("#page").innerHTML.includes("Votre réponse est attendue · Envoyer les photos"),!moi);
  await partout("point:point-photos","point","point-photos",["accord","fait","delai","question"],["plan"]);
  d.points=[...origine,{...d.points.at(-1),statut:"Reçu et validé"}];
  await charge({"point:point-photos":dit("fait")});
  assert.deepEqual(carteDe("point","point-photos").slice(0,2),["vert","Reçu et validé"]);
  assert(!/<textarea id="avis"|Redemander/.test(app.panneau("point","point-photos")[1]));
  d.points=origine;
 }
 // Un clic enregistre. Une question sans texte, un registre muet ou une clé périmée ne perdent rien.
 await charge({});envois=[];
 const erreur=el("#commentError");
 if(d.renseigne){
  const origine=d.points,sujet="point:point-photos";
  d.points=[...origine,{id:"point-photos",titre:"Envoyer les photos",statut:"En attente",responsable:d.nom,date:d.au,rubrique:"plan",detail:"Dix vues",source:"Compte rendu"}];
  await charge({});envois=[];
  if(moi){
   // Le consultant ne répond pas à la place du client. Il peut seulement redemander une réponse.
   assert(!/data-reponse="(?!")/.test(app.panneau("point","point-photos")[1]));
   await charge({[sujet]:dit("question","Laquelle ?")});
   cliquer({open:"point",id:"point-photos"});cliquer({sujet,reponse:""});await attendre();
   assert.deepEqual(envois,[[sujet,"",""]]);
   assert.deepEqual(carteDe("point","point-photos").slice(0,2),["gris","En attente"]);
  }else{
   cliquer({open:"point",id:"point-photos"});cliquer({sujet,reponse:"question"});await attendre();
   assert.deepEqual([envois.length,erreur.textContent],[0,"Écrivez votre question."]);
   saisir("input",{id:"avis",value:" Lesquelles ? ",dataset:{sujet}});assert.equal(erreur.textContent,"");
   sourd=true;cliquer({sujet,reponse:"question"});await attendre();sourd=false;
   assert.deepEqual([envois.length,erreur.textContent,app.contexte().s.brouillons[sujet]],[0,"L’enregistrement a échoué sur ce poste. Réessayez."," Lesquelles ? "]);
   cleServeur=cleServeur==="b"?"c":"b";cliquer({sujet,reponse:"question"});await attendre();
   assert.deepEqual(envois,[[sujet,"question","Lesquelles ?"]]);
   assert.equal(app.contexte().s.brouillons[sujet],undefined);
   assert.deepEqual(carteDe("point","point-photos").slice(0,2),["gris","Question posée"]);
   cliquer({sujet,reponse:""});await attendre();
   assert.deepEqual(envois[1],[sujet,"",""]);
   assert.equal(carteDe("point","point-photos")[1],"Votre réponse est attendue");
  }
  // Une réponse arrivée pendant que la page est ouverte s’affiche à l’actualisation suivante.
  await charge({});el("#panel").open=false;recues={...recues,avis:{[sujet]:dit("accord")}};
  app.changer("accueil");await attendre();
  assert.equal(carteDe("point","point-photos")[1],reponses.accord[moi?0:1],nom+" actualisation");
  // Une saisie en cours retarde l’affichage. La réponse arrivée entre-temps n’est pas perdue.
  const revenir=async()=>{for(const action of ecoutes.visibilitychange)action();await attendre();},accord=reponses.accord[moi?0:1];
  recues={...recues,avis:{}};document.activeElement={matches:()=>true};
  await revenir();assert(el("#page").innerHTML.includes(accord),nom+" page changée pendant une saisie");
  delete document.activeElement;
  await revenir();assert(!el("#page").innerHTML.includes(accord),nom+" réponse arrivée pendant une saisie");
  d.points=origine;
 }
 sourd=true;await app.charger();
 assert(el("#page").innerHTML.includes("Les réponses enregistrées ne se lisent pas"));
 sourd=false;await charge({});await attendre();
 assert(!el("#page").innerHTML.includes("Les réponses enregistrées ne se lisent pas"));
 app.mettreAJour("resultat",d.defaut);
 // Statuts libres d’un projet : seul un point abouti passe en vert. Chez le client, seul ce qui l’attend passe en rouge.
 if(d.renseigne){
  const origine=d.points,noms={rouge:"À traiter",gris:"En cours",vert:"Acquis"};
  for(const responsable of ["Consultant","Client"]){
   d.points=[...Object.values(couleurs).flat(),"Annulé"].map(statut=>({id:statut,titre:statut,statut,responsable,date:d.au,rubrique:"plan",detail:"",source:"Essai"}));
   await app.charger();app.changer("accueil");
   const obtenu={};
   for(const [col,titre] of Object.entries(noms)){
    app.mettreAJour("colonne",col);
    const bloc=el("#page").innerHTML.split("<section").find(x=>x.includes("<h2>"+titre));
    obtenu[col]=[...bloc.matchAll(/data-open="point" data-id="([^"]+)"/g)].map(x=>decode(x[1])).sort();
   }
   const attendu=role==="consultant"?couleurs:responsable==="Client"?{vert:couleurs.vert,rouge:[...couleurs.rouge,...couleurs.gris],gris:[]}:{vert:couleurs.vert,rouge:couleurs.rouge.filter(duClient),gris:[...couleurs.rouge.filter(x=>!duClient(x)),...couleurs.gris]};
   for(const col in noms)assert.deepEqual(obtenu[col],[...attendu[col]].sort(),[nom,role,responsable,col].join(" "));
  }
  // Un point ouvert reste dans sa page quelle que soit la période. Un point clos la suit.
  const vieux=statut=>({id:statut,titre:statut,statut,responsable:"Consultant",date:"2025-06-01",rubrique:"plan",detail:"",source:"Essai"});
  d.points=["En retard","En cours","Publié","Annulé"].map(vieux);await app.charger();app.changer("plan");
  for(const [k,attendus] of [["7",["En retard","En cours"]],["tout",["En retard","En cours","Publié","Annulé"]]]){
   app.mettreAJour("resultat",k);
   const visibles=[...el("#page").innerHTML.matchAll(/data-open="point" data-id="([^"]+)"/g)].map(x=>decode(x[1]));
   assert.deepEqual(visibles,attendus.filter(x=>app.contexte().enCours(vieux(x))||app.contexte().inclut("2025-06-01")),k);
  }
  d.points=origine;app.mettreAJour("colonne","");app.mettreAJour("resultat",d.defaut);await app.charger();
 }
 // La période s’affiche seulement là où elle change la page, et jamais deux fois.
 const valeurs=Object.keys(d.fenetres);
 assert(document.title.startsWith(d.nom+" · "));
 for(const vue of Object.keys(app.nav)){
  app.changer(vue);
  const choix=[...el("#dates").innerHTML.matchAll(/data-set="resultat" data-value="(\w+)" aria-pressed="(\w+)"/g)];
  const repere=[nom,role,scenario,vue,choix.length].join(" ");
  if(choix.length){
   assert.deepEqual(choix.map(x=>x[1]),valeurs,repere);
   assert.deepEqual(choix.filter(x=>x[2]==="true").map(x=>x[1]),[app.contexte().s.resultat],repere);
  }
  assert(!/aria-label="Période/.test(el("#page").innerHTML),repere);
  if(vue==="accueil"&&choix.length)assert(!/Aucune action enregistrée|Le suivi commence/.test(el("#page").innerHTML),repere);
  const depart=app.contexte().s.resultat,rendus=new Set(valeurs.map(k=>{app.mettreAJour("resultat",k);return el("#page").innerHTML;}));
  app.mettreAJour("resultat",depart);
  assert(rendus.size===1||choix.length,repere+" filtre sans choix");
 }
 const u0=app.contexte();
 assert.deepEqual([u0.date("2026-12-01",true),u0.range("2026-12-01","2026-12-07",true),u0.range("2026-11-30","2026-12-01",true)],["1er décembre","1er au 7 décembre","30 novembre au 1er décembre"]);
 // La recherche retrouve les actions du journal, côté consultant seulement.
 u0.s.recherche="JOURNAL";
 assert.equal(app.panneau("recherche","")[1].includes('data-open="suivi"'),suiviVisible);
 u0.s.recherche="";
 for(const k of periodes){
  app.mettreAJour("resultat",k);
  // Une carte qui compte des pages ouvre exactement ces pages.
  app.changer("accueil");app.mettreAJour("colonne","vert");
  const carte=el("#page").innerHTML.match(/data-prod="(\w+)"[^>]*><strong>(\d+) /);
  if(carte){
   cliquer({prod:carte[1]});
   assert.equal(app.contexte().vue,"travail");
   assert.equal(app.contexte().s.resultat,k);
   assert.equal(liste(app.contexte()).length,Number(carte[2]),[nom,role,k,"pages publiées"].join(" "));
  }
  app.mettreAJour("colonne","");
  const vis=new Set();
  const u=app.contexte();
  const appel=vue=>nom+" "+role+" "+scenario+" "+k+" "+vue;
  assert.equal(u.s.resultat,k);
  for(const vue of Object.keys(app.nav)){
   app.changer(vue);
   let page=el("#page").innerHTML;
   verifier(page,appel(vue));nv++;
   if(vue!=="accueil")assert.equal(page.match(/<h1>([^<]*)/)?.[1],app.nav[vue][0],appel(vue));
   assert(!/Position moyenne(?:<svg.*?<\/svg>)?<\/span><strong>[^<]*<\/strong><small>Écart/.test(page),appel(vue)+" position");
   approfondir(page,vis);
   for(const x of page.matchAll(/<button[^>]*data-act="([^"]+)"/g))assert.equal(typeof app.commandes[x[1]],"function",x[1]);
   for(const x of page.matchAll(/data-view="([^"]+)"/g))assert(Object.hasOwn(app.nav,x[1]),appel(vue)+" lien "+x[1]);
   if(vue==="travail"){
    for(const periode of ["semaine","mois"]){
     app.mettreAJour("unite",periode);
     for(const categorie of Object.keys(d.categories)){
      app.mettreAJour("categorie",categorie);
      page=el("#page").innerHTML;verifier(page,appel(vue));
      const compte=liste(u);
      const rows=[...page.matchAll(/class="work-line" data-open="contenu" data-id="([^"]+)"/g)].map(x=>x[1]);
      if(categorie!=="attente")assert.deepEqual([...new Set(rows)].sort(),compte.map(x=>x.id).sort(),categorie);
      if(["redaction","page","publication","brief"].includes(categorie))assert.equal(rows.length,compte.length,categorie);
      if(k==="tout"&&categorie==="redaction"){
       const attendus=d.contenus.filter(c=>c.genre==="Article"&&c.etapes.some(e=>e.type==="redaction")).length;
       assert.equal(compte.length,attendus);
      }
      approfondir(page,vis);
      nt++;
     }
    }
    app.mettreAJour("categorie","redaction");
    app.mettreAJour("unite","semaine");
   }
   if(vue==="historique"){
    u.s.taille=10000;app.changer(vue);approfondir(el("#page").innerHTML,vis);
   }
  }
  const fiches=["edition","reset","recherche","mission"];
  for(const type of fiches){
   const [titre,corps]=app.panneau(type,"");
   verifier(titre+corps,appel(type));approfondir(corps,vis);
  }
 }
}
console.log(`${nv} rendus, ${nt} ventilations de production et ${nd} ouvertures de fiches contrôlés.`);
}catch(e){console.error(d?.id,d?.role,app?.contexte?.()?.vue,app?.contexte?.()?.s?.resultat,String(e).slice(0,320),e.stack.split("\n").filter(s=>s.includes(" at ")).slice(0,5).map(x=>x.slice(0,110)));process.exitCode=1}
