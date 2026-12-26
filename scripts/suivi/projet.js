// Les sites ajoutés au portefeuille utilisent la navigation et les fiches du modèle commun.
import {graphique} from "./resultats.js";
import {resumeProduction} from "./production.js";

const manques = {
  business: "Les demandes et les ventes attribuables restent à documenter.",
  geo: "Aucun panel de questions et de réponses n’est disponible pour ce site.",
  indexation: "Aucune inspection d’adresse dans cette édition.",
  interventions: "Les mesures avant et après commenceront avec le premier déploiement documenté.",
  plan: "Aucune recommandation documentée pour cette période.",
  engagements: "Les accords, les responsables et les échéances restent à relever.",
  journal: "Aucun compte rendu dans cette sélection.",
  livrables: "Aucune remise documentée pour cette période.",
  travail: "Les articles et les pages apparaîtront ici avec leurs dates et leurs justificatifs.",
  historique: "Les étapes documentées apparaîtront ici, avec leur statut et leur source."
};
const periodes = {7:"7 jours",28:"28 jours",91:"91 jours",tout:"Depuis le premier relevé"};
const statistiques = {clics:"Clics",impressions:"Impressions",ctr:"Taux de clics",position:"Position moyenne"};
const jours = u => u.d.serie.filter(x=>u.mesure.actuel && x.date >= u.mesure.actuel.du && x.date <= u.mesure.actuel.au);
const selection = (u, rubrique) => u.d.points.filter(x=>x.rubrique === rubrique && u.inclut(x.date));
const complet = (u, x) => x ? u.date(x, true) + " " + x.slice(0,4) : "À confirmer";
const portee = u => u.d.renseigne ? "Historique incomplet. Chaque chiffre porte sur les pièces disponibles pour cette vue." :
  "Le suivi de ce site n’a pas encore de relevé disponible. Une mesure absente reste inconnue.";
function fiche(u){
 const {d,esc,champs} = u;
 return '<p>' + esc(d.nom) + ' · ' + esc(d.domaine) + '</p>' +
   champs([["Objectif",d.objectif || "À définir"],["Début de mission",complet(u,d.debutMission)],
    ["Dernier relevé",d.renseigne ? complet(u,d.au) : "En attente"],
    ["Google",d.serie.length ? complet(u,d.serie.at(-1).date) : "En attente"]]) +
   '<p class="source">' + portee(u) + '</p>';
}
function liens(u, points){
 return points.map(x=>u.lien("point", x.id, x.statut + " · " + x.titre, "related")).join("");
}
function accueil(u){
 const {d,esc,titre,ligne,lien,go,interne,mesure,fmt,range} = u;
 let t = '<div class="home-title">' + titre(d.nom, d.domaine + " · Suivi SEO et GEO") +
   lien("mission","","Fiche de mission") + '</div>';
 const priorite = selection(u,"plan")[0];
 const chiffre = selection(u,"business")[0];
 t += '<div class="accroche"><h2>' + esc(chiffre?.titre || d.objectif || "Objectif à définir") + '</h2><p>' +
   esc(chiffre?.detail || portee(u)) + '</p>' + (chiffre ? lien("point",chiffre.id,"Consulter la source") : "") + '</div>';
 t += '<section class="decision"><div><h2>' + esc(priorite?.titre || (interne ? "Préparer le prochain point" : "Où en est la mission ?")) +
   '</h2><p>' + esc(priorite?.statut || (interne ? "Vérifier les pièces et le périmètre du suivi." : "Retrouvez l’objectif et les dates connues.")) +
   '</p></div>' + (priorite ? lien("point",priorite.id,"Voir la priorité","btn inverse") :
   lien("couverture","",interne?"Vérifier les sources":"Voir la fiche","btn inverse")) + '</section>';
 if(d.contenus.length)t+=resumeProduction(u);
 if(mesure.actuel){
  const a = mesure.actuel;
  t+='<section>'+ligne("Résultats Google",go("reporting","Voir le détail"))+'<div class="overview-data"><div class="summary"><div class="value"><strong>'+
     fmt(a.clics)+'</strong>clics</div><p>Du '+range(a.du,a.au,true)+'</p>'+lien("seo","clics","Détail par jour")+'</div>'+graphique(u,true)+'</div></section>';
 }
 const faits = d.evenements.filter(e=>u.inclut(e.date)).slice(0,5);
 t+='<section>'+ligne("Dernières activités",go("historique","Ouvrir l’historique"))+
   (faits.map(e=>lien(e.lien,e.cible,u.date(e.date)+" · "+e.titre,"related")).join("") || u.vider("Aucune activité documentée dans cette sélection."))+'</section>';
 if(interne)t+='<section class="private"><label for="prive">Notes privées</label><textarea id="prive" rows="3" placeholder="Question à préparer, décision à vérifier…">'+esc(u.s.prive)+'</textarea><small>Ces notes restent dans cet onglet, pour ce site uniquement.</small></section>';
 return t;
}
function google(u){
 const {mesure:m,d,titre,bouton,fmt,esc,delta,valeurs} = u;
 let t = '<div class="home-title">'+titre("Trafic Google","Google Search Console · "+d.domaine)+(m.actuel?bouton("Exporter en CSV","siteCsv","btn","download"):"")+'</div>';
 if(!d.serie.length)return t+u.vider("Aucun relevé Search Console disponible.");
 t+=valeurs("resultat",periodes,"Période des résultats");
 if(!m.actuel)return t+u.vider("La série ne couvre pas tous les jours de cette période. Essaie une période plus courte.")+
    '<p class="source">'+esc(d.sourceGoogle)+'</p>';
 t+='<p class="source">'+complet(u,m.actuel.du)+' au '+complet(u,m.actuel.au)+' · '+esc(d.sourceGoogle)+'</p><div class="bande">';
 for(const [k,nom] of Object.entries(statistiques)){
   const n=m.actuel[k],avant=m.avant?.[k],p=["ctr","position"].includes(k)?2:0;
   const ecart=avant!=null && n!=null? "Écart "+delta(n-avant,p)+(k==="ctr"?" pt":""):"Comparaison indisponible";
   t+='<button class="chiffre" data-open="seo" data-id="'+k+'"><span>'+nom+'</span><strong>'+fmt(n,p)+(k==="ctr"&&n!=null?" %":"")+'</strong><small>'+ecart+'</small></button>';
 }
 return t+'</div><div class="outils">'+valeurs("indic",statistiques,"Mesure du graphique")+
   u.lien("seo",u.s.indic,"Tableau par jour")+'</div>'+graphique(u);
}
export function vueProjet(u, nom, render){
 const {d,vue,titre,esc,go,ligne,bouton,interne}=u;
 if(vue==="accueil")return accueil(u);
 if(vue==="reporting")return google(u);
 if(vue==="travail"&&d.contenus.length || vue==="historique"&&d.evenements.length)return render(u);
 if(vue==="sources"&&interne){
  const refs=new Set(d.evenements.map(e=>e.source));
  if(d.sourceGoogle)refs.add(d.sourceGoogle);
  return titre("Sources et contrôles",portee(u))+
    '<section>'+ligne("Pièces du projet")+(refs.size?'<ul>'+[...refs].map(x=>'<li>'+esc(x)+'</li>').join("")+'</ul>':u.vider("Aucune source rattachée."))+
    '<p class="source">La lecture des conversations et des fichiers reste à vérifier séparément.</p></section>'+
    '<section>'+ligne("Registre local")+'<p>Le fichier de suivi de ce site est réservé au consultant. Seules les entrées explicitement autorisées sont reprises dans la vue client.</p><p class="source"><code>'+esc(d.registre)+'</code></p><div class="actions"><a class="btn" href="/modele.json" download>Télécharger la structure du relevé</a></div></section>';
 }
 const rows=selection(u,vue);
 return '<div class="home-title">'+titre(nom, d.domaine)+(rows.length?bouton("Exporter en CSV","siteCsv","btn","download"):"")+'</div>'+
   (liens(u,rows)||u.vider(manques[vue]))+'<div class="actions">'+(interne?go("sources","Sources et contrôles"):go("accueil","Vue d’ensemble"))+'</div>';
}
export function panneauProjet(u,type,k){
 const {d,esc,interne,go,bouton,champs}=u;
 if(type==="mission"||type==="preview"||type==="couverture")return ["Fiche de mission",fiche(u)+(interne?go("sources","Voir les sources du projet"):"")];
 if(type==="point"){
  const x=u.id(d.points,k);
  if(!x)return ["Élément indisponible",u.vider("Cette pièce ne fait pas partie du relevé.")];
  return [x.titre,'<p>'+esc(x.detail)+'</p>'+champs([["Date",complet(u,x.date)],["Statut",x.statut],
    ...(x.controles||[]).map((v,i)=>["J+"+[7,28,56,91][i],complet(u,v)]),["Responsable",x.responsable||null],["Source",x.source]])+go(x.rubrique,d.rubriques[x.rubrique])];
 }
 if(type==="edition")return ["Éditions et exports",fiche(u)+'<div class="actions">'+bouton("Imprimer ou enregistrer en PDF","print","btn primary")+
   (d.evenements.length?bouton("Historique CSV","siteHistorique","btn"):"")+
   (u.mesure.actuel?bouton("Google CSV","siteGoogle","btn"):"")+'</div><p class="source">L’impression reprend la vue et les filtres en cours. Les notes personnelles restent privées.</p>'];
 return null;
}
export function csvProjet(u,vue=u.vue){
 if(vue==="reporting")return u.exporter("google",["Jour","Clics","Impressions","CTR (%)","Position","Source"],
   jours(u).map(j=>[j.date,j.clics,j.impressions,j.ctr,j.position,u.d.sourceGoogle]));
 const lignes=vue==="historique"?u.d.evenements.filter(e=>u.inclut(e.date)):selection(u,vue);
 u.exporter(vue,["Date","Titre","Statut","Détail","Origine"],lignes.map(x=>[x.date,x.titre,x.statut,x.detail,x.source]));
}
