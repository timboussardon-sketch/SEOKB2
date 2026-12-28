import { MINUTE, active, depassement, dureeReelle, jourDe, suivante } from "./journee.js";

const $ = (s) => document.querySelector(s);
const deux = (n) => String(n).padStart(2, "0");
const heure = (instant) => {
  const d = new Date(instant);
  return `${deux(d.getHours())}:${deux(d.getMinutes())}`;
};
const duree = (ms) => {
  const s = Math.max(0, Math.ceil(ms / 1000));
  if (s > 3600) {
    const m = Math.ceil(s / 60);
    return `${Math.floor(m / 60)} h ${deux(m % 60)}`;
  }
  return `${Math.floor(s / 60)}:${deux(s % 60)}`;
};

// « 45 min », « 1 h », « 1 h 05 ».
const enHeures = (m) => {
  if (m < 60) return `${m} min`;
  return m % 60 ? `${Math.floor(m / 60)} h ${deux(m % 60)}` : `${m / 60} h`;
};
const dureeFinie = (t) => enHeures(Math.max(1, Math.round(dureeReelle(t, Date.now()) / MINUTE)));

let etat = null;
let affiche = null;

async function agir(type, plus = {}) {
  const reponse = await chrome.runtime.sendMessage({ cible: "journee", type, ...plus });
  $("#erreur").hidden = !reponse?.erreur;
  if (reponse?.erreur) $("#erreur").textContent = `L’action n’est pas passée : ${reponse.erreur}`;
  else if (reponse?.taches) afficher(reponse);
}

// Retirer et terminer se rattrapent pendant dix secondes.
let effacer;
async function agirAvecRetour(type, plus, texte) {
  const avant = etat;
  await agir(type, plus);
  $("#retour span").textContent = texte;
  $("#retour").hidden = false;
  $("#retour button").onclick = () => {
    $("#retour").hidden = true;
    agir("restaurer", { etat: avant });
  };
  clearTimeout(effacer);
  effacer = setTimeout(() => ($("#retour").hidden = true), 10_000);
}

const bouton = (texte, action, classe = "") => {
  const b = Object.assign(document.createElement("button"), { type: "button", textContent: texte, className: classe });
  b.addEventListener("click", action);
  return b;
};
const icone = (trace) => {
  const boite = document.createElement("div");
  boite.innerHTML = `<svg viewBox="0 0 20 20" aria-hidden="true"><path d="${trace}" /></svg>`;
  return boite.firstChild;
};

const resteAFaire = (t) => {
  const oubliees = (t?.etapes ?? []).filter((e) => !e.faite).map((e) => e.titre);
  return oubliees.length ? `Pas coché : ${oubliees.join(", ")}` : "";
};

function moment() {
  const t = active(etat);
  const apres = suivante(etat);
  const finie = etat.taches.filter((x) => x.statut === "finie").sort((a, b) => b.fin - a.fin)[0];
  const terminer = () => bouton("Terminer", () => agirAvecRetour("terminer", {}, "Tâche terminée."));
  if (t?.statut === "en_cours")
    return {
      nom: "cours",
      titre: t.titre,
      reste: () => t.fin - Date.now(),
      phrase: `Fin à ${heure(t.fin)}`,
      note: t.note,
      commandes: [
        bouton("Pause", () => agir("pause"), "premier"),
        bouton("+10 min", () => agir("prolonger", { minutes: 10 })),
        terminer(),
      ],
    };
  if (t)
    return {
      nom: "pause",
      titre: t.titre,
      reste: () => t.reste,
      phrase: "En pause",
      note: t.note,
      commandes: [bouton("Reprendre", () => agir("reprendre"), "premier"), terminer()],
    };
  const encore = finie ? [bouton("Encore 10 min", () => agir("prolonger", { minutes: 10 }))] : [];
  if (apres)
    return {
      nom: "attente",
      titre: finie ? `Terminé en ${dureeFinie(finie)} : ${finie.titre}` : "Prochain départ dans",
      reste: () => apres.debut - Date.now(),
      phrase: finie ? `de pause, puis ${apres.titre}` : apres.titre,
      note: resteAFaire(finie),
      commandes: [bouton("Commencer maintenant", () => agir("demarrer", { id: apres.id }), "premier"), ...encore],
    };
  return {
    nom: "vide",
    titre: finie ? "Tout est fait pour aujourd’hui." : "Rien de prévu aujourd’hui.",
    phrase: finie ? "" : "Ajoute ta première tâche.",
    note: resteAFaire(finie),
    commandes: encore,
  };
}

function battre() {
  const texte = affiche.reste ? duree(affiche.reste()) : "";
  if ($("#compteur").textContent !== texte) $("#compteur").textContent = texte;
  bilan();
  document.title = texte ? `${texte} · ${affiche.titre}` : "Chrono";
}

// Quarts d'heure à venir. Une heure déjà posée reste proposée telle quelle.
function heures(posee) {
  const quart = 15 * MINUTE;
  const choix = [];
  for (let i = Math.ceil(Date.now() / quart) * quart; jourDe(i) === etat.jour; i += quart) choix.push(heure(i));
  if (posee && !choix.includes(posee)) choix.push(posee);
  return choix.sort().map((h) => new Option(h, h, false, h === posee));
}

function etape(e) {
  const li = document.createElement("li");
  const label = document.createElement("label");
  const case_ = Object.assign(document.createElement("input"), { type: "checkbox", checked: e.faite, id: `etape-${e.id}` });
  case_.addEventListener("change", () => agir("cocherEtape", { id: e.id }));
  label.append(case_, Object.assign(document.createElement("span"), { textContent: e.titre }));
  const retirer = bouton("", () => agirAvecRetour("retirerEtape", { id: e.id }, "Micro-tâche retirée."), "retirer");
  retirer.title = "Retirer";
  retirer.setAttribute("aria-label", `Retirer ${e.titre}`);
  retirer.append(icone("M4 4l12 12M16 4 4 16"));
  li.append(label, retirer);
  return li;
}

function aVenir(t) {
  const li = document.createElement("li");
  const quand = document.createElement("select");
  quand.setAttribute("aria-label", `Heure de départ de ${t.titre}`);
  quand.append(...heures(heure(t.debut)));
  quand.addEventListener("change", () => agir("deplacer", { id: t.id, heure: quand.value }));
  const nom = Object.assign(document.createElement("span"), { textContent: t.titre });
  const retirer = bouton("", () => agirAvecRetour("retirer", { id: t.id }, "Tâche retirée."), "retirer");
  retirer.title = "Retirer";
  retirer.setAttribute("aria-label", `Retirer ${t.titre}`);
  retirer.append(icone("M4 4l12 12M16 4 4 16"));
  li.append(quand, nom, retirer);
  return li;
}

function faite(t) {
  const li = document.createElement("li");
  const quand = Object.assign(document.createElement("time"), { textContent: heure(t.debut) });
  const nom = Object.assign(document.createElement("span"), { textContent: t.titre });
  const temps = Object.assign(document.createElement("strong"), { textContent: dureeFinie(t) });
  li.append(quand, nom, temps, icone("M3.5 10.5 8 15l8.5-10"));
  return li;
}

// Onglet Bilan : une case par tâche commencée. Verte si la durée prévue est
// tenue ; au-delà, le rouge gagne la case et la couvre presque à +30 minutes.
const ROUGE = 30;
let dernierBilan = "";

function bilan() {
  if ($("#bilan").hidden) return;
  const maintenant = Date.now();
  const lignes = etat.taches
    .filter((t) => t.statut !== "prevue")
    .map((t) => {
      const trop = depassement(t, maintenant);
      const calme = { finie: "Tenu", en_cours: "En cours", en_pause: "En pause" }[t.statut];
      const fait = `${t.statut === "finie" ? "fait" : "déjà"} ${dureeFinie(t)}`;
      return { titre: t.titre, trop, detail: `Prévu ${enHeures(t.minutes)}, ${fait}`, verdict: trop ? `+${enHeures(trop)}` : calme };
    });
  const cle = JSON.stringify(lignes);
  if (cle === dernierBilan) return;
  dernierBilan = cle;
  $("#rien").hidden = lignes.length > 0;
  $("#bilan ol").replaceChildren(...lignes.map((l) => {
    const li = document.createElement("li");
    const part = Math.min(1, l.trop / ROUGE);
    li.classList.toggle("depasse", l.trop > 0);
    li.style.setProperty("--vert", `${Math.round(55 * (1 - part))}%`);
    li.style.setProperty("--rouge", `${Math.round(100 - 60 * part)}%`);
    li.append(
      Object.assign(document.createElement("strong"), { textContent: l.titre }),
      Object.assign(document.createElement("b"), { textContent: l.verdict }),
      Object.assign(document.createElement("span"), { textContent: l.detail }),
    );
    return li;
  }));
}

for (const b of document.querySelectorAll("#onglets button"))
  b.addEventListener("click", () => {
    for (const autre of document.querySelectorAll("#onglets button")) {
      const choisi = autre === b;
      if (choisi) autre.setAttribute("aria-current", "page");
      else autre.removeAttribute("aria-current");
      document.getElementById(autre.dataset.onglet).hidden = !choisi;
    }
    bilan();
  });

function afficher(nouveau) {
  etat = nouveau;
  affiche = moment();
  document.body.dataset.etat = affiche.nom;
  $("#titre").textContent = affiche.titre;
  $("#phrase").textContent = affiche.phrase;
  $("#note").textContent = affiche.note ?? "";
  $("#commandes").replaceChildren(...affiche.commandes);

  // La liste est refaite à chaque changement : le clavier garde sa place.
  const auClavier = document.activeElement?.id;
  $("#micro").hidden = !active(etat);
  $("#micro ul").replaceChildren(...(active(etat)?.etapes ?? []).map(etape));
  if (auClavier?.startsWith("etape-")) document.getElementById(auClavier)?.focus();

  const prevues = etat.taches.filter((t) => t.statut === "prevue");
  const faites = etat.taches.filter((t) => t.statut === "finie");
  $("#venir").hidden = !prevues.length;
  $("#venir ol").replaceChildren(...prevues.map(aVenir));
  $("#faites").hidden = !faites.length;
  $("#faites ol").replaceChildren(...faites.map(faite));

  if (document.activeElement !== $("#heure")) {
    const fins = etat.taches.filter((t) => t.statut !== "finie").map((t) => (t.fin ?? t.debut + t.minutes * MINUTE) + 10 * MINUTE);
    const libre = heure(Math.max(Date.now(), ...fins));
    const choix = heures();
    (choix.find((o) => o.value >= libre) ?? choix.at(-1)).selected = true;
    $("#heure").replaceChildren(...choix);
  }
  battre();
}

$("#ajout").addEventListener("submit", async (e) => {
  e.preventDefault();
  const titre = $("#nouveau").value.trim();
  if (!titre) return;
  await agir("ajouter", { titre, heure: $("#heure").value });
  $("#nouveau").value = "";
  document.activeElement.blur();
});
$("#micro form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const titre = $("#etape").value.trim();
  $("#etape").value = "";
  if (titre) await agir("ajouterEtape", { titre });
});
for (const b of document.querySelectorAll("[data-essai]"))
  b.addEventListener("click", () => agir("essai", { signal: b.dataset.essai }));

chrome.storage.onChanged.addListener((c) => c.journee?.newValue && afficher(c.journee.newValue));

// Chrome garde l'ancienne version en mémoire tant que l'extension n'est pas
// rechargée : la page compare avec le fichier sur le disque et la recharge.
const surDisque = await (await fetch(chrome.runtime.getURL("manifest.json"), { cache: "no-store" })).json();
if (surDisque.version !== chrome.runtime.getManifest().version) chrome.runtime.reload();
else {
  await agir("lire");
  setInterval(battre, 250);
}
