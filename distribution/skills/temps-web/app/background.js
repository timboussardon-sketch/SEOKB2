import {
  MINUTE, active, ajouter, ajouterEtape, avancer, charger, cocherEtape, demarrer, deplacer, pause,
  prochain, prolonger, reprendre, retirer, retirerEtape, suivante, terminer,
} from "./journee.js";

const heure = (instant) =>
  new Date(instant).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" });

// Les écritures passent l'une après l'autre : une alarme et un clic simultanés
// ne s'écrasent pas.
let file = Promise.resolve();
const aLaSuite = (travail) => (file = file.then(travail, travail));

async function lireProgramme() {
  try {
    const reponse = await fetch(chrome.runtime.getURL("taches.json"), { cache: "no-store" });
    return await reponse.json();
  } catch {
    return null;
  }
}

async function jouer(type) {
  if (!(await chrome.offscreen.hasDocument())) {
    await chrome.offscreen.createDocument({
      url: "son.html",
      reasons: ["AUDIO_PLAYBACK"],
      justification: "Signal sonore au départ et à la fin de chaque tâche.",
    });
  }
  await chrome.runtime.sendMessage({ cible: "son", type });
}

async function ouvrirFenetre() {
  const url = chrome.runtime.getURL("popup.html");
  const [ouverte] = await chrome.runtime.getContexts({ contextTypes: ["TAB"], documentUrls: [url] });
  if (ouverte) {
    await chrome.windows.update(ouverte.windowId, { focused: true, drawAttention: true });
    return;
  }
  await chrome.windows.create({ url, type: "popup", width: 420, height: 660, focused: true });
}

async function signaler(type, tache, etat) {
  // Dix minutes avant la fin : un ding, sans notification ni fenêtre.
  if (type === "rappel") return jouer(type).catch((e) => console.error("signal", type, e));
  const apres = suivante(etat);
  const textes =
    type === "depart"
      ? { title: `Départ : ${tache.titre}`, message: `C’est parti jusqu’à ${heure(tache.fin)}.` }
      : {
          title: `Fin : ${tache.titre}`,
          message: apres ? `Pause. Ensuite, ${apres.titre} à ${heure(apres.debut)}.` : "C’était la dernière tâche du jour.",
        };
  const envois = [
    jouer(type),
    chrome.notifications.create(`${type}-${tache.id}-${Date.now()}`, {
      type: "basic",
      iconUrl: chrome.runtime.getURL("icons/icon128.png"),
      priority: 2,
      requireInteraction: type === "fin",
      ...textes,
    }),
  ];
  if (type === "fin") envois.push(ouvrirFenetre());
  for (const r of await Promise.allSettled(envois))
    if (r.status === "rejected") console.error("signal", type, r.reason);
}

async function afficherBadge(etat, maintenant) {
  const t = active(etat);
  let texte = "";
  if (t?.statut === "en_cours") texte = String(Math.max(1, Math.ceil((t.fin - maintenant) / MINUTE)));
  if (t?.statut === "en_pause") texte = "II";
  await chrome.action.setBadgeBackgroundColor({ color: t?.statut === "en_pause" ? "#6b6b68" : "#1a1a19" });
  await chrome.action.setBadgeText({ text: texte });
}

// Lit l'état, applique une action, émet les signaux dus, reprogramme l'alarme.
function passer(action = (etat) => etat) {
  return aLaSuite(async () => {
    const maintenant = Date.now();
    const { journee } = await chrome.storage.local.get("journee");
    const avant = charger(journee, await lireProgramme(), maintenant);
    const voulu = action(avant, maintenant);
    const { etat, signaux } = avancer(voulu, maintenant);
    if (JSON.stringify(etat) !== JSON.stringify(journee)) await chrome.storage.local.set({ journee: etat });

    const quand = prochain(etat);
    if (quand) await chrome.alarms.create("signal", { when: Math.max(quand, Date.now() + 100) });
    else await chrome.alarms.clear("signal");
    await afficherBadge(etat, maintenant);

    // Un départ demandé au clic donne le même signal qu'un départ à l'heure.
    const lancee = active(voulu);
    if (lancee?.statut === "en_cours" && avant.taches.find((t) => t.id === lancee.id)?.statut === "prevue")
      signaux.unshift({ type: "depart", id: lancee.id });
    for (const s of signaux) await signaler(s.type, etat.taches.find((t) => t.id === s.id), etat);
    return etat;
  });
}

const ACTIONS = {
  lire: () => undefined,
  demarrer: ({ id }) => (etat, m) => demarrer(etat, id, m),
  pause: () => pause,
  reprendre: () => reprendre,
  prolonger: ({ minutes }) => (etat, m) => prolonger(etat, minutes, m),
  terminer: () => terminer,
  ajouter: ({ titre, heure: h }) => (etat) => ajouter(etat, { id: crypto.randomUUID(), titre, heure: h }),
  retirer: ({ id }) => (etat) => retirer(etat, id),
  deplacer: ({ id, heure: h }) => (etat, m) => deplacer(etat, id, h, m),
  ajouterEtape: ({ titre }) => (etat) => ajouterEtape(etat, { id: crypto.randomUUID(), titre }),
  cocherEtape: ({ id }) => (etat) => cocherEtape(etat, id),
  retirerEtape: ({ id }) => (etat) => retirerEtape(etat, id),
  restaurer: ({ etat: avant }) => (etat) => (avant.jour === etat.jour ? avant : etat),
};

chrome.runtime.onMessage.addListener((message, _, repondre) => {
  if (message.cible !== "journee") return false;
  if (message.type === "essai") {
    jouer(message.signal).then(() => repondre(true), (e) => repondre({ erreur: String(e) }));
    return true;
  }
  const preparer = ACTIONS[message.type];
  if (!preparer) return false;
  passer(preparer(message)).then(repondre, (e) => repondre({ erreur: String(e) }));
  return true;
});

chrome.alarms.onAlarm.addListener(() => passer());
chrome.notifications.onClicked.addListener((id) => {
  chrome.notifications.clear(id);
  ouvrirFenetre();
});

async function installer() {
  await chrome.storage.local.remove("design");
  await chrome.alarms.create("minute", { periodInMinutes: 1 });
  await passer();
}
chrome.runtime.onInstalled.addListener(installer);
chrome.runtime.onStartup.addListener(installer);
