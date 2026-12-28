// L’état affiché d’une action, d’un engagement, d’un point ou de la décision. Une seule règle pour toutes les pages.
export const attendu="Votre réponse est attendue";
export const etats=["À examiner","En cours","À valider","Terminé"];
// Réponses du client : son bouton, l’état affiché chez lui, l’état affiché chez le consultant.
// Une demande attend le consultant : elle passe en rouge chez lui et en gris chez le client.
export const choix={
 accord:["Je valide","Accord donné","Accord du client"],
 fait:["C’est fait","Fait, en attente de contrôle","Fait selon le client, à vérifier"],
 delai:["Il me faut un autre délai","Autre délai demandé","Demande de délai à traiter"],
 modification:["Je souhaite une modification","Modification demandée","Modification à traiter"],
 question:["J’ai une question","Question posée","Question à traiter"]
};
export const proposes={decision:["accord","modification","question"],engagement:["fait","delai","question"],point:["accord","fait","delai","question"]};
export const aPreciser=["modification","question"];
export const estClient=(u,nom)=>["client",u.normal(u.d.nom)].includes(u.normal(nom||""));
export const attendClient=(u,x)=>!u.interne&&estClient(u,x.responsable);

// L’avancement noté par le consultant prime sur l’état du dossier.
export const note=(u,cle)=>u.reponses.etats[cle];
export const priorite=(u,x)=>note(u,x.id)?.valeur||(u.d.engagements.some(e=>e.action===x.id&&e.retard>0)?"En retard":"Proposé");
// Les actions à terminer d’abord, quand le plan en prévoit.
export const restantes=(u,x)=>x.bloque.filter(k=>note(u,k)?.valeur!=="Terminé");
export const precedente=(u,x)=>restantes(u,x).map(k=>u.id(u.d.actions,k)?.titre).find(Boolean);

// La réponse du client en vigueur, avec son jour et l’état à afficher dans cette vue.
export const reponse=(u,sujet)=>{const a=u.reponses.avis[sujet]?.actuelle;return a&&{...a,jour:a.quand.slice(0,10),etat:choix[a.valeur][u.interne?2:1]};};
export const etatPromesse=(u,a)=>a.etat!=="Tenu"&&reponse(u,"engagement:"+a.id)?.etat||a.etat;
export const etatPoint=(u,x)=>u.enCours(x)&&(reponse(u,"point:"+x.id)?.etat||attendClient(u,x)&&attendu)||x.statut;
// La décision en tête du plan : la demande du client d’abord, puis l’avancement noté, puis son accord.
export function etatDecision(u){
 const r=reponse(u,"decision"),n=note(u,u.d.actions[0].id);
 if(r&&(r.valeur!=="accord"||!["En cours","Terminé"].includes(n?.valeur)))return {...r,ton:u.ton(r.etat)};
 if(n)return {etat:n.valeur,quand:n.quand,jour:n.quand.slice(0,10),ton:u.ton(n.valeur),note:true};
 return {etat:u.interne?"Décision proposée":"Votre avis est attendu",ton:"rouge"};
}
