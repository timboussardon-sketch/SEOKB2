// Règles de la journée. Aucune dépendance à Chrome : tout se teste avec node.
// Statuts d'une tâche : prevue, en_cours, en_pause, finie.

export const MINUTE = 60_000;
export const DUREE = 60;
export const PAUSE = 10;
export const RAPPEL = 10; // un ding quand il reste dix minutes

export const jourDe = (instant) => {
  const d = new Date(instant);
  const deux = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${deux(d.getMonth() + 1)}-${deux(d.getDate())}`;
};

export const instantDe = (jour, heure) => new Date(`${jour}T${heure}:00`).getTime();

export const active = (etat) =>
  etat.taches.find((t) => t.statut === "en_cours" || t.statut === "en_pause") ?? null;

export const suivante = (etat) => etat.taches.find((t) => t.statut === "prevue") ?? null;

const changer = (etat, id, champs) => ({
  ...etat,
  taches: etat.taches.map((t) => (t.id === id ? { ...t, ...champs } : t)),
});

// Temps passé à l'arrêt depuis le départ. La durée d'une tâche ne le compte pas.
const arret = (t, depuis, maintenant) => (t.arret ?? 0) + Math.max(0, maintenant - (depuis ?? maintenant));
export function dureeReelle(t, maintenant) {
  const bout = t.statut === "finie" ? t.fin : t.statut === "en_pause" ? (t.arreteA ?? maintenant) : Math.min(t.fin, maintenant);
  return bout - t.debut - (t.arret ?? 0);
}

// Minutes au-delà de la durée prévue, zéro si elle est tenue.
export const depassement = (t, maintenant) =>
  Math.max(0, Math.round(dureeReelle(t, maintenant) / MINUTE) - t.minutes);

const trier = (taches) => [...taches].sort((a, b) => a.debut - b.debut);

// Une tâche ne commence jamais avant la fin de la précédente et sa pause.
export function recaler(etat, maintenant, libre = 0) {
  const enCours = active(etat);
  if (enCours?.statut === "en_cours") libre = enCours.fin + PAUSE * MINUTE;
  if (enCours?.statut === "en_pause") libre = maintenant + enCours.reste + PAUSE * MINUTE;
  const taches = trier(etat.taches).map((t) => {
    if (t.statut !== "prevue") return t;
    const debut = Math.max(t.debut, libre);
    libre = debut + t.minutes * MINUTE + PAUSE * MINUTE;
    return { ...t, debut };
  });
  return { ...etat, taches: trier(taches) };
}

// Le fichier taches.json porte le programme du jour. Une tâche déjà commencée
// et une tâche ajoutée à la main ne sont pas touchées.
export function charger(etat, programme, maintenant) {
  const jour = jourDe(maintenant);
  const base = etat?.jour === jour ? etat : { jour, version: null, taches: [] };
  if (programme?.jour !== jour || programme.version === base.version) return base;
  const gardees = base.taches.filter((t) => t.statut !== "prevue" || t.ajoutee);
  const nouvelles = programme.taches
    .filter((t) => !gardees.some((g) => g.id === t.id))
    .map((t) => ({
      id: t.id,
      titre: t.titre,
      note: t.note ?? "",
      etapes: (t.etapes ?? []).map((titre, i) => ({ id: `${t.id}-${i}`, titre, faite: false })),
      minutes: t.minutes ?? DUREE,
      debut: instantDe(jour, t.debut),
      fin: null,
      reste: null,
      statut: "prevue",
    }));
  return recaler(
    { jour, version: programme.version, taches: [...gardees, ...nouvelles] },
    maintenant,
  );
}

export function demarrer(etat, id, maintenant) {
  const tache = etat.taches.find((t) => t.id === id);
  if (!tache || tache.statut !== "prevue" || active(etat)) return etat;
  return recaler(
    changer(etat, id, {
      statut: "en_cours",
      debut: maintenant,
      fin: maintenant + tache.minutes * MINUTE,
      rappele: tache.minutes <= RAPPEL,
    }),
    maintenant,
  );
}

export function pause(etat, maintenant) {
  const t = active(etat);
  if (t?.statut !== "en_cours") return etat;
  return changer(etat, t.id, { statut: "en_pause", reste: Math.max(0, t.fin - maintenant), fin: null, arreteA: maintenant });
}

export function reprendre(etat, maintenant) {
  const t = active(etat);
  if (t?.statut !== "en_pause") return etat;
  return recaler(
    changer(etat, t.id, { statut: "en_cours", fin: maintenant + t.reste, reste: null, arret: arret(t, t.arreteA, maintenant), arreteA: null }),
    maintenant,
  );
}

// Le ding sonne de nouveau si la prolongation repasse au-dessus de dix minutes.
const rappel = (reste) => ({ rappele: reste <= RAPPEL * MINUTE });

// Prolonge la tâche en cours. Sans tâche en cours, rouvre la dernière finie.
export function prolonger(etat, minutes, maintenant) {
  const t = active(etat);
  if (t?.statut === "en_cours")
    return recaler(changer(etat, t.id, { fin: t.fin + minutes * MINUTE, ...rappel(t.fin + minutes * MINUTE - maintenant) }), maintenant);
  if (t) return changer(etat, t.id, { reste: t.reste + minutes * MINUTE, ...rappel(t.reste + minutes * MINUTE) });
  const finie = etat.taches.filter((x) => x.statut === "finie").sort((a, b) => b.fin - a.fin)[0];
  if (!finie) return etat;
  return recaler(
    changer(etat, finie.id, { statut: "en_cours", fin: maintenant + minutes * MINUTE, arret: arret(finie, finie.fin, maintenant), ...rappel(minutes * MINUTE) }),
    maintenant,
  );
}

export function terminer(etat, maintenant) {
  const t = active(etat);
  if (!t) return etat;
  const finie = changer(etat, t.id, { statut: "finie", fin: maintenant, reste: null, arret: arret(t, t.arreteA, maintenant), arreteA: null });
  return recaler(finie, maintenant, maintenant + PAUSE * MINUTE);
}

export function ajouter(etat, { id, titre, heure }) {
  const debut = instantDe(etat.jour, heure);
  const tache = { id, titre, note: "", minutes: DUREE, debut, fin: null, reste: null, statut: "prevue", ajoutee: true };
  return { ...etat, taches: trier([...etat.taches, tache]) };
}

// Micro-tâches : une liste à cocher dans la tâche en cours ou en pause.
const etapes = (etat, transformer) => {
  const t = active(etat);
  return t ? changer(etat, t.id, { etapes: transformer(t.etapes ?? []) }) : etat;
};
export const ajouterEtape = (etat, { id, titre }) => etapes(etat, (l) => [...l, { id, titre, faite: false }]);
export const cocherEtape = (etat, id) => etapes(etat, (l) => l.map((e) => (e.id === id ? { ...e, faite: !e.faite } : e)));
export const retirerEtape = (etat, id) => etapes(etat, (l) => l.filter((e) => e.id !== id));

// L'heure choisie gagne : une tâche prévue qui la gêne passe après elle.
export function deplacer(etat, id, heure, maintenant) {
  const tache = etat.taches.find((t) => t.id === id);
  if (tache?.statut !== "prevue") return etat;
  const enCours = active(etat);
  const libre = enCours ? (enCours.fin ?? maintenant + enCours.reste) + PAUSE * MINUTE : 0;
  const debut = Math.max(instantDe(etat.jour, heure), libre);
  const taches = etat.taches.map((t) => {
    if (t.id === id) return { ...t, debut };
    const gene = t.statut === "prevue" && t.debut <= debut && t.debut + t.minutes * MINUTE > debut;
    return gene ? { ...t, debut: debut + (tache.minutes + PAUSE) * MINUTE } : t;
  });
  return recaler({ ...etat, taches }, maintenant);
}

export const retirer = (etat, id) => ({
  ...etat,
  taches: etat.taches.filter((t) => t.id !== id || t.statut === "en_cours" || t.statut === "en_pause"),
});

// Prochain instant où un signal est dû, ou null.
export function prochain(etat) {
  const t = active(etat);
  if (t) return t.statut !== "en_cours" ? null : t.rappele ? t.fin : t.fin - RAPPEL * MINUTE;
  return suivante(etat)?.debut ?? null;
}

// Applique ce qui est dû et rend les signaux à émettre, dans l'ordre.
export function avancer(etat, maintenant) {
  const signaux = [];
  const enCours = active(etat);
  if (enCours?.statut === "en_cours" && enCours.fin <= maintenant) {
    // Mac en veille à l'heure de fin : la pause se compte à partir du réveil.
    const constat = maintenant - enCours.fin > MINUTE ? maintenant : enCours.fin;
    etat = recaler(changer(etat, enCours.id, { statut: "finie" }), maintenant, constat + PAUSE * MINUTE);
    signaux.push({ type: "fin", id: enCours.id });
  } else if (enCours?.statut === "en_cours" && !enCours.rappele && enCours.fin - RAPPEL * MINUTE <= maintenant) {
    etat = changer(etat, enCours.id, { rappele: true });
    signaux.push({ type: "rappel", id: enCours.id });
  }
  const due = suivante(etat);
  if (!active(etat) && due && due.debut <= maintenant) {
    etat = demarrer(etat, due.id, maintenant);
    signaux.push({ type: "depart", id: due.id });
  }
  return { etat, signaux };
}
