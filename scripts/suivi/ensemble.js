// Vue d’ensemble : des cartes rangées par urgence, tirées du dossier et du journal privé.
import {attendu,etatDecision,etatPoint,note,precedente,priorite,reponse} from "./etats.js";
import {adaptations} from "./pilotage.js";
import {liste,remis} from "./production.js";
import {echus,places} from "./resultats.js";

const OUBLI = 14;
const colonnes = {
  rouge: {nom:"À traiter", interne:"Attend une décision ou une action", client:"Votre avis, ou un chiffre en baisse", vide:"Rien à traiter.", visibles:6},
  gris: {nom:"En cours", interne:"Lancé, prévu ou proposé", client:"Lancé, prévu ou proposé", vide:"Rien en cours.", visibles:5},
  vert: {nom:"Acquis", interne:"Réalisé ou en hausse", client:"Réalisé ou en hausse", vide:"Rien d’acquis sur cette période.", visibles:5}
};
const statuts = ["À faire", "En cours", "Bloqué", "Réalisé"];
const pluriel = (n, un, autre) => n.toLocaleString("fr-FR") + " " + (Math.abs(n) < 2 ? un : autre);
const ecartJours = (a, b) => Math.round((Date.parse(b + "T12:00:00Z") - Date.parse(a + "T12:00:00Z")) / 86400000);
const duree = u => Number(u.s.resultat) || 0;
const depuis = (u, fin) => duree(u) ? u.add(fin, 1 - duree(u)) : "";

// Une variation compte à partir de 3 unités et de 5 %. En dessous, le chiffre reste gris.
function variation(actuel, avant){
  if(actuel == null || avant == null) return {etat:"gris", texte:"Sans comparaison"};
  const ecart = actuel - avant, part = avant ? Math.abs(ecart) / avant : 1;
  if(Math.abs(ecart) < 3 || part < .05) return {etat:"gris", texte:"Stable"};
  return {etat:ecart > 0 ? "vert" : "rouge", texte:avant ? Math.round(part * 100) + " % de " + (ecart > 0 ? "plus" : "moins") : "Aucun auparavant"};
}
function position(u, actuel, avant){
  if(actuel == null || avant == null) return {etat:"gris", texte:"Sans comparaison"};
  const gain = avant - actuel;
  if(Math.abs(gain) < .5) return {etat:"gris", texte:"Stable"};
  return {etat:gain > 0 ? "vert" : "rouge", texte:places(u, gain, 1)};
}
function chiffres(u){
  const {d, mesure:m, fmt} = u, a = m.actuel, p = m.avant, crm = m.crm?.actuel, tuiles = [];
  const ajouter = (nom, valeur, etat, open) => tuiles.push({nom, valeur, open, ...etat});
  if(crm?.qualifiees != null) ajouter(d.objectif, fmt(crm.qualifiees), variation(crm.qualifiees, m.crm.avant?.qualifiees), ["chiffres","objectif"]);
  else if(d.business?.panne) ajouter(d.objectif, "n.d.", {etat:"gris", texte:"Relevé commercial indisponible"}, ["chiffres","objectif"]);
  if(crm?.recues != null) ajouter("Demandes reçues", fmt(crm.recues), variation(crm.recues, m.crm.avant?.recues), ["chiffres","refus"]);
  if(a?.clics != null) ajouter("Clics Google", fmt(a.clics), variation(a.clics, p?.clics), ["seo","clics"]);
  if(a?.impressions != null) ajouter("Impressions Google", fmt(a.impressions), variation(a.impressions, p?.impressions), ["seo","impressions"]);
  if(a?.position != null) ajouter("Position moyenne", fmt(a.position, 1), position(u, a.position, p?.position), ["seo","position"]);
  if(d.geo?.valides) ajouter("Réponses IA qui citent le site", fmt(100 * d.geo.citations / d.geo.valides, 1) + " %",
    {etat:"gris", texte:d.geo.citations + " sur " + d.geo.valides}, ["citations","toutes"]);
  return tuiles.slice(0, 4);
}

function resultats(u){
  const {d, mesure:m, fmt, interne} = u, cartes = [];
  const bouger = (col, titre, texte, open) => cartes.push({col, rang:col === "rouge" ? 50 : 10, etat:col === "rouge" ? "En baisse" : "En hausse", titre, texte, open});
  const net = x => x.delta != null && Math.abs(x.delta) >= 3 && Math.abs(x.delta) >= .2 * (x.avant?.clics || 0);
  for(const [type, lignes] of [["page", m.details?.pages], ["requete", m.details?.requetes]]){
    for(const col of ["rouge", "vert"]){
      const x = (lignes || []).filter(l => net(l) && (l.delta > 0) === (col === "vert")).sort((a, b) => Math.abs(b.delta) - Math.abs(a.delta))[0];
      if(!x) continue;
      const nom = type === "requete" ? "La recherche « " + x.cle + " »" : x.cle === "/" ? "La page d’accueil" : "La page " + x.cle;
      bouger(col, nom + (col === "vert" ? " gagne " : " perd ") + pluriel(Math.abs(x.delta), "clic", "clics"),
        pluriel(x.actuel?.clics || 0, "clic", "clics") + " contre " + fmt(x.avant?.clics || 0) + " sur la période précédente.", [type, x.cle]);
    }
  }
  const crm = m.crm?.actuel, avant = m.crm?.avant;
  if(crm?.qualifiees != null && avant?.qualifiees != null){
    const v = variation(crm.qualifiees, avant.qualifiees);
    if(v.etat !== "gris") bouger(v.etat, d.objectif + " : " + fmt(crm.qualifiees) + " contre " + fmt(avant.qualifiees),
      crm.objectif == null ? "" : crm.qualifiees >= crm.objectif ? "La cible de " + fmt(crm.objectif) + " est atteinte." : "La cible est de " + fmt(crm.objectif) + ".", ["chiffres","objectif"]);
  }
  const total = variation(m.actuel?.clics, m.avant?.clics);
  if(total.etat !== "gris" && !m.details) bouger(total.etat, "Clics Google : " + total.texte,
    fmt(m.actuel.clics) + " contre " + fmt(m.avant.clics) + " sur la période précédente.", ["seo","clics"]);
  for(const x of d.interventions || []){
    const jalon = x.jalons.filter(j => ["positif","négatif"].includes(j.verdict)).at(-1);
    if(jalon) bouger(jalon.verdict === "positif" ? "vert" : "rouge", x.titre, "Effet " + jalon.verdict + " mesuré à J+" + jalon.jour + ".", ["intervention", x.id]);
  }
  const retards = interne ? echus(u) : [];
  if(retards.length) cartes.push({col:"rouge", rang:55, etat:"En retard", titre:pluriel(retards.length, "contrôle à faire", "contrôles à faire") + " après mise en ligne",
    texte:"Un nouveau relevé est nécessaire pour en mesurer l’effet.", quand:"Depuis le " + u.date(retards[0].j.date), open:["echeances", ""]});
  const absentes = (d.indexation || []).filter(x => !x.indexee).length;
  if(absentes) cartes.push({col:interne ? "rouge" : "gris", rang:60, etat:interne ? "À vérifier" : "Suivi", view:"indexation",
    titre:pluriel(absentes, "page absente", "pages absentes") + " de Google",
    texte:fmt(d.indexation.length - absentes) + " pages indexées sur " + fmt(d.indexation.length) + " contrôlées.",
    quand:d.sources?.inspection ? "Au " + u.date(d.sources.inspection.fin) : ""});
  const tarif = d.geo?.prix;
  if(tarif) cartes.push({col:interne ? "rouge" : "gris", rang:45, etat:interne ? "À vérifier" : "Suivi", titre:pluriel(tarif.passages.length, "réponse IA donne", "réponses IA donnent") + " un autre tarif que le site",
    texte:fmt(tarif.ancien) + " € HT par mois au lieu de " + fmt(tarif.site) + " €.", quand:"Au " + u.date(d.geo.date), open:["question", tarif.question]});
  return cartes;
}

function production(u){
  const {d, date, interne} = u, cartes = [];
  const publies = liste(u, "publication", depuis(u, u.fin), u.fin, false);
  if(publies.length) cartes.push({col:"vert", rang:20, etat:"Publié", titre:pluriel(publies.length, "page publiée", "pages publiées"),
    texte:"La dernière : " + publies[0].titre, quand:date(publies[0].quand), prod:"publication"});
  for(const c of d.contenus){
    const e = c.etapes.at(-1);
    if(e?.type !== "attente" || c.finAttente || /annul|arrêt|publi/i.test(c.statut.replace("Non publié", ""))) continue;
    if(u.repris(c)) continue;
    cartes.push({col:"rouge", rang:30, etat:interne ? "Validation attendue" : "À valider", titre:c.titre, texte:"En attente depuis le " + date(e.date, true) + ".", open:["contenu", c.id]});
  }
  const pretes = adaptations(u);
  if(pretes.length) cartes.push({col:"gris", rang:55, etat:"Diffusion à confirmer", view:"livrables", titre:pluriel(pretes.reduce((n, c) => n + c.adaptations.length, 0), "version préparée", "versions préparées") + " pour Substack, LinkedIn et X",
    texte:"À partir de " + pluriel(pretes.length, "article", "articles") + "."});
  return cartes;
}

// Le client a répondu : sa réponse remplace l’état de la carte, dans les deux vues.
const repondu = (u, r, texte) => ({col:u.ton(r.etat), rang:5, jour:r.jour, etat:r.etat, texte:r.remarque || texte, quand:u.date(r.jour)});
function mission(u){
  const {d, interne, date} = u, cartes = [], debut = depuis(u, u.fin), notes = depuis(u, u.aujourdhui);
  const [premiere, ...suite] = d.actions;
  if(premiere){
    const x = etatDecision(u);
    if(x.ton !== "vert" || x.jour >= notes) cartes.push({col:x.ton, rang:x.quand ? 5 : 30, jour:x.jour, etat:x.etat, titre:x.note ? premiere.titre : d.decision,
      texte:x.remarque || (x.note ? "" : premiere.raison), quand:x.quand ? date(x.jour) : "", open:x.note ? ["action", premiere.id] : ["decision", ""]});
  }
  for(const a of suite){
    if(d.engagements.some(e => e.action === a.id && e.retard > 0)) continue;
    const avant = precedente(u, a), etat = priorite(u, a), jour = note(u, a.id)?.quand.slice(0, 10), clos = etat === "Terminé";
    if(clos && jour < notes) continue;
    cartes.push({col:u.ton(etat), rang:clos ? 30 : avant ? 60 : 50, jour, etat, titre:a.titre, texte:avant && !clos ? "Après : " + avant : "", quand:jour ? date(jour) : a.responsable, open:["action", a.id]});
  }
  for(const e of d.engagements){
    if(e.etat === "Tenu"){
      if(e.realise && e.realise >= debut) cartes.push({col:"vert", rang:30, jour:e.realise, etat:"Tenu", titre:e.titre, texte:"", quand:date(e.realise), open:["engagement", e.id]});
      continue;
    }
    const r = reponse(u, "engagement:" + e.id), attend = e.etat === attendu;
    cartes.push({titre:e.titre, open:["engagement", e.id], ...r ? repondu(u, r, e.suite) : {col:attend || interne && e.etat !== "Ouvert" ? "rouge" : "gris", rang:attend ? 10 : e.retard > 0 ? 20 : 40,
      etat:!attend && e.retard > 0 ? pluriel(e.retard, "jour de retard", "jours de retard") : e.etat, texte:e.suite, quand:e.responsable}});
  }
  const rdv = d.appels.filter(a => a.etat === "prevu" && a.date >= u.aujourdhui).sort((a, b) => a.date.localeCompare(b.date))[0];
  if(rdv) cartes.push({col:"gris", rang:40, etat:"Rendez-vous", titre:rdv.titre, texte:rdv.sujets, quand:date(rdv.date), open:["call", rdv.id]});
  for(const x of remis(u)){
    if(x.date >= debut) cartes.push({col:"vert", rang:30, jour:x.date, etat:"Remis", titre:x.titre, texte:x.detail, quand:date(x.date), open:[x.open, x.id]});
  }
  return cartes;
}

// Les sites ajoutés décrivent leurs points avec un statut libre.
function points(u){
  const {d, date, ton} = u, debut = depuis(u, u.fin);
  if(!d.projet) return [];
  const cartes = d.points.filter(x => u.enCours(x) || ton(x.statut) === "vert").map(x => {
    const r = u.enCours(x) && reponse(u, "point:" + x.id), etat = etatPoint(u, x), col = ton(etat);
    if(r) return {titre:x.titre, open:["point", x.id], ...repondu(u, r, x.detail)};
    return {col, rang:etat === attendu ? 10 : col === "rouge" ? 25 : 30, jour:x.date, etat, titre:x.titre, texte:x.detail, quand:date(x.date), open:["point", x.id]};
  }).filter(c => c.col !== "vert" || c.jour >= debut);
  for(const x of d.travaux) if(x.jour >= debut) cartes.push({col:"vert", rang:30, jour:x.jour, etat:"Réalisé", titre:x.titre, texte:x.detail, quand:date(x.jour), open:["activite", x.id]});
  return cartes;
}

// Une action ouverte reste affichée jusqu’à sa clôture. Une action réalisée suit la période.
function suivi(u, actions, jour = u.aujourdhui, debut = depuis(u, jour)){
  if(!u.interne) return [];
  return actions.filter(x => x.statut !== "Réalisé" || x.jour >= debut).map(x => {
    const age = ecartJours(x.jour, jour), clos = x.statut === "Réalisé", bloque = x.statut === "Bloqué";
    const oubli = !clos && !bloque && age >= OUBLI, choix = x.decision && !bloque;
    return {col:oubli || choix ? "rouge" : u.ton(x.statut), statut:x.statut, jour:x.jour, titre:x.titre, quand:x.jour === u.aujourdhui ? "Aujourd’hui" : u.date(x.jour),
      rang:bloque ? 10 : choix ? 15 : oubli ? 40 : clos ? 30 : x.statut === "En cours" ? 10 : 20,
      etat:oubli ? "Sans nouvelle depuis " + pluriel(age, "jour", "jours") : choix ? "Décision attendue" : x.statut,
      texte:clos ? x.bilan : x.suite || x.bilan, open:["suivi", x.cle]};
  });
}

function ranger(u, journal){
  const parColonne = {rouge:[], gris:[], vert:[]};
  [...suivi(u, journal.actions), ...resultats(u), ...production(u), ...mission(u), ...points(u)]
    .sort((a, b) => a.rang - b.rang || (b.jour || "").localeCompare(a.jour || ""))
    .forEach(c => parColonne[c.col].push(c));
  return parColonne;
}

export function panneauSuivi(u, actions, cle){
  const x = u.interne && actions.find(l => l.cle === cle);
  if(!x) return ["Action indisponible", u.vider("Cette action ne figure plus dans le suivi.")];
  const liens = x.liens.map(([nom, url]) => '<a class="btn" href="' + u.esc(url) + '" target="_blank" rel="noopener noreferrer">' + u.esc(nom) + "</a>").join("");
  return [x.titre, u.champs([["Statut", x.statut], ["Date", u.date(x.jour, true)]]) +
    (x.bilan ? "<h3>Résultat</h3><p>" + u.esc(x.bilan) + "</p>" : "") + (x.suite ? "<h3>Prochaine étape</h3><p>" + u.esc(x.suite) + "</p>" : "") +
    (liens ? '<div class="actions">' + liens + "</div>" : "")];
}

// Un signe double ne passe jamais seul à la ligne.
const insecable = t => t.replace(/ ([?!:;»%])/g, "\u00a0$1").replace(/« /g, "«\u00a0");
const cible = (u, c) => c.open ? 'data-open="' + c.open[0] + '" data-id="' + u.esc(c.open[1]) + '"' : c.view ? 'data-view="' + c.view + '"' : 'data-prod="' + c.prod + '"';
const tuile = (u, t) => '<button class="tuile ' + t.etat + '" ' + cible(u, t) + "><span>" + u.esc(t.nom) + "</span><strong>" + u.esc(t.valeur) + "</strong><small>" +
  (t.etat === "gris" ? "" : u.icon(t.etat === "vert" ? "hausse" : "baisse", 15)) + u.esc(t.texte) + "</small></button>";
const carte = (u, c) => '<li><button class="carte ' + c.col + '" ' + cible(u, c) + "><strong>" + u.esc(insecable(c.titre)) + "</strong>" +
  (c.texte ? '<span class="carte-texte">' + u.esc(insecable(c.texte)) + "</span>" : "") +
  (c.etat || c.quand ? '<span class="carte-pied"><b>' + u.esc(c.etat) + "</b>" + (c.quand ? "<span>" + u.esc(c.quand) + "</span>" : "") + "</span>" : "") + "</button></li>";
// Sans carte, la colonne redevient grise : une couleur annonce toujours quelque chose.
const colonne = (u, teinte, nom, portee, vide, cartes, total = cartes.length, suite = "") =>
  '<section class="colonne ' + (total ? teinte : "gris") + '"><div class="tete-colonne"><h2>' + nom + "<span>" + total + "</span></h2>" + (portee ? "<p>" + portee + "</p>" : "") + "</div>" +
  (total ? '<ul class="pile">' + cartes.map(x => carte(u, x)).join("") + "</ul>" : '<p class="pile-vide">' + vide + "</p>") + suite + "</section>";
function pile(u, col, cartes){
  const c = colonnes[col], ouverte = u.s.colonne === col, reste = cartes.length - c.visibles;
  const portee = c[u.interne ? "interne" : "client"] + (col === "vert" && duree(u) ? " sur " + duree(u) + " jours" : "");
  return colonne(u, col, c.nom, portee, c.vide, ouverte ? cartes : cartes.slice(0, c.visibles), cartes.length,
    reste > 0 ? '<button class="pile-suite" data-set="colonne" data-value="' + col + '" aria-expanded="' + ouverte + '">' + (ouverte ? "Réduire" : "Voir " + pluriel(reste, "autre carte", "autres cartes")) + "</button>" : "");
}
// Actions du jour : les mêmes cartes, rangées par statut à la date choisie.
export function journee(u, actions, jour){
  const cartes = suivi(u, actions, jour, jour).map(c => ({...c, etat:c.etat === c.statut ? "" : c.etat, quand:c.jour === jour ? "" : "Depuis le " + u.date(c.jour)}));
  return '<div class="ensemble"><div class="tableau par-statut">' + statuts.map(statut =>
    colonne(u, u.ton(statut), statut, "", "Aucune action", cartes.filter(c => c.statut === statut))).join("") + "</div></div>";
}
// Chaque source s’arrête à sa date. La légende les donne toutes.
function legende(u, journal){
  const {mesure:m, range, d} = u;
  if(!m.actuel) return "";
  const portee = fin => duree(u) ? "du " + range(depuis(u, fin), fin, true) : "jusqu’au " + u.date(fin, true);
  return '<p class="legende">Google du ' + range(m.actuel.du, m.actuel.au, true) + (m.avant ? ", comparé à la période du " + range(m.avant.du, m.avant.au, true) : "") + "." +
    (d.geo ? " Relevé IA du " + u.date(d.geo.date, true) + "." : "") + (d.au === m.actuel.au ? "" : " Dossier " + portee(d.au) + ".") +
    (journal.actions.length && d.au !== u.aujourdhui ? " Journal " + portee(u.aujourdhui) + "." : "") + "</p>";
}

export function ensemble(u, journal, dates){
  const {d, esc, interne, lien, go, s} = u, tuiles = chiffres(u), cartes = ranger(u, journal);
  let page = '<div class="home-title"><div class="intro"><h1>' + esc(d.nom) + "</h1></div>" + lien("mission", "", "Fiche de mission") + "</div>";
  if(tuiles.length) page += '<div class="tuiles">' + tuiles.map(t => tuile(u, t)).join("") + "</div>" + legende(u, journal);
  else if(interne && !d.domaine.endsWith(".localhost")) page += '<p class="sans-releve">Aucun relevé Google pour ' + esc(d.domaine) + ". " + go("sources", "Ajouter un relevé") + "</p>";
  if(u.reponses.panne) page += '<p class="sans-releve" role="status">Les réponses enregistrées ne se lisent pas pour l’instant. ' + (interne ? "Des cartes peuvent montrer un état ancien." : "Celles que vous avez données ne figurent pas ici.") + "</p>";
  if(journal.panne) page += '<p class="sans-releve" role="status">Le journal des actions ne répond pas pour l’instant. Des cartes peuvent manquer.</p>';
  if(dates || Object.values(cartes).some(x => x.length)) page += '<div class="tableau">' + Object.keys(colonnes).map(col => pile(u, col, cartes[col])).join("") + "</div>";
  else if(!journal.panne) page += u.vider(interne ? "Aucune action enregistrée pour ce projet." : "Le suivi commence. Les premiers travaux et résultats partagés apparaîtront ici.");
  if(interne && d.projet) page += '<section class="private"><label for="prive">Notes privées</label><textarea id="prive" rows="3" placeholder="Question à préparer, décision à vérifier…">' + esc(s.prive) + "</textarea><small>Ces notes restent dans cet onglet, pour ce site uniquement.</small></section>";
  return '<div class="ensemble">' + page + "</div>";
}
