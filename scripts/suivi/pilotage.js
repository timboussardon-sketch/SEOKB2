// Fiche de réponse d’un point confié au client. Les pages du plan de la version complète n’ont pas d’objet pour un site ajouté.
import {attendu,choix,proposes,reponse} from "./etats.js";
// Adaptations préparées dont la diffusion reste à confirmer.
export const adaptations=u=>u.interne?u.d.contenus.filter(x=>x.adaptations?.length&&u.d.travaux.some(t=>t.contenu===x.id&&t.categorie==="Adaptation")):[];
// Un état issu d’une réponse du client porte la même icône dans les deux vues.
const dits=new Set(Object.values(choix).flatMap(x=>x.slice(1)));
const moment=(u,q)=>u.date(q.slice(0,10),true)+" à "+q.slice(11,13)+" h "+q.slice(14,16);
const icone=e=>dits.has(e)?"review":({"Terminé":"check","Tenu":"check","En retard":"clock","À relancer":"clock",[attendu]:"clock","À valider":"review","En cours":"undo"}[e]||"empty");
const statut=(u,e)=>`<span class="status ${u.ton(e)}">${u.icon(icone(e),15)}${u.esc(e)}</span>`;
const citer=(u,x)=>x.remarque?`<p class="reading remarque">« ${u.esc(x.remarque)} »</p>`:"";
// Fiche d’un élément qui attend le client : ses choix chez lui, sa réponse chez le consultant.
export function blocReponse(u,sujet,ouvert){
 const {d,esc,interne,s}=u,[genre,k]=sujet.split(":"),r=reponse(u,sujet),avant=u.reponses.avis[sujet]?.avant||[];
 if(!ouvert&&!r&&!avant.length)return "";
 const titre=genre==="decision"?d.decision:u.id(genre==="point"?d.points:d.engagements,k)?.titre;
 const bouton=(valeur,label,css)=>`<button class="${css}" data-sujet="${esc(sujet)}" data-reponse="${valeur}">${esc(label)}</button>`;
 const saisie=`<label for="avis">Votre remarque</label><textarea id="avis" data-sujet="${esc(sujet)}" rows="3" maxlength="2000" placeholder="${genre==="decision"?"Facultative pour un accord. Écrivez ici votre question ou votre demande.":"Facultative. Écrivez ici votre question, ou la date qui vous convient."}">${esc(s.brouillons[sujet]||"")}</textarea>
  <div class="actions">${proposes[genre].map((v,i)=>bouton(v,choix[v][0],i?"btn":"btn primary")).join("")}</div>`;
 const suite=!ouvert?"":interne?r&&r.valeur!=="accord"?`<div class="actions">${bouton("","Redemander une réponse","btn")}</div><p class="source">À utiliser une fois la demande traitée. Le client voit alors que sa réponse est de nouveau attendue.</p>`:"":
  r?`<details class="changer"><summary>Changer ma réponse</summary>${saisie}${bouton("","Retirer ma réponse","text-link")}</details>`:saisie;
 return `<div class="review"><h3>${interne?"Réponse du client":"Votre réponse"}</h3>
  ${r?`<p>${statut(u,r.etat)} · Le ${moment(u,r.quand)}</p>${citer(u,r)}`:interne&&ouvert?`<p>${avant.length?"Nouvelle réponse attendue.":"Aucune réponse enregistrée."}</p>`:""}
  ${suite}<p id="commentError" role="alert"></p>
  ${interne||r||!ouvert?"":`<p class="source">${avant.length?"Une nouvelle réponse est attendue. ":""}Votre réponse est enregistrée avec sa date. Votre consultant la voit dans son suivi.</p>`}
  ${avant.length?`<details class="anciennes"><summary>Réponses précédentes (${avant.length})</summary>${avant.map(x=>`<p>${moment(u,x.quand)} · ${esc(choix[x.valeur][0])}${x.titre===titre?"":" · Au sujet de « "+esc(x.titre)+" »"}</p>${citer(u,x)}`).join("")}</details>`:""}</div>`;
}
