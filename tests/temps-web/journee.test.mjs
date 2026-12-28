import assert from "node:assert/strict";
import test from "node:test";
import {
  MINUTE, ajouter, ajouterEtape, avancer, charger, cocherEtape, retirerEtape, demarrer, depassement, deplacer, dureeReelle, instantDe, pause, prochain, prolonger, reprendre, retirer, terminer,
} from "../../distribution/skills/temps-web/app/journee.js";

const JOUR = "2026-12-28";
const a = (h) => instantDe(JOUR, h);
const programme = {
  jour: JOUR,
  version: 1,
  taches: [
    { id: "article", titre: "Article", debut: "10:45" },
    { id: "team", titre: "Team", debut: "11:55" },
    { id: "posts", titre: "Posts", debut: "13:45" },
  ],
};
const neuve = (h = "10:30") => charger(null, programme, a(h));
const t = (etat, id) => etat.taches.find((x) => x.id === id);

test("la journée se charge et le premier signal est au premier départ", () => {
  const e = neuve();
  assert.deepEqual(e.taches.map((x) => [x.id, x.debut, x.minutes]), [
    ["article", a("10:45"), 60], ["team", a("11:55"), 60], ["posts", a("13:45"), 60],
  ]);
  assert.equal(prochain(e), a("10:45"));
  assert.deepEqual(avancer(e, a("10:44")).signaux, []);
});

test("départ à l'heure, fin 60 minutes après, puis départ suivant", () => {
  let r = avancer(neuve(), a("10:45"));
  assert.deepEqual(r.signaux, [{ type: "depart", id: "article" }]);
  assert.equal(prochain(r.etat), a("11:35"));
  r = avancer(r.etat, a("11:35"));
  assert.deepEqual(r.signaux, [{ type: "rappel", id: "article" }]);
  assert.deepEqual(avancer(r.etat, a("11:36")).signaux, []);
  assert.equal(prochain(r.etat), a("11:45"));
  r = avancer(r.etat, a("11:45"));
  assert.deepEqual(r.signaux, [{ type: "fin", id: "article" }]);
  assert.equal(t(r.etat, "team").debut, a("11:55"));
  r = avancer(r.etat, a("11:55"));
  assert.deepEqual(r.signaux, [{ type: "depart", id: "team" }]);
  assert.equal(t(r.etat, "team").fin, a("12:55"));
});

test("un signal ne part qu'une fois", () => {
  const r = avancer(avancer(neuve(), a("10:45")).etat, a("11:45"));
  assert.deepEqual(avancer(r.etat, a("11:46")).signaux, []);
});

test("prolonger décale la suite et garde dix minutes de pause", () => {
  const e = prolonger(avancer(neuve(), a("10:45")).etat, 10, a("11:30"));
  assert.equal(t(e, "article").fin, a("11:55"));
  assert.equal(t(e, "team").debut, a("12:05"));
  assert.equal(t(e, "posts").debut, a("13:45"));
});

test("pause puis reprise : le temps restant est conservé, aucun signal pendant la pause", () => {
  let e = pause(avancer(neuve(), a("10:45")).etat, a("11:15"));
  assert.equal(prochain(e), null);
  assert.deepEqual(avancer(e, a("12:30")).signaux, []);
  e = reprendre(e, a("12:30"));
  assert.equal(t(e, "article").fin, a("13:00"));
  assert.equal(t(e, "team").debut, a("13:10"));
  assert.equal(t(e, "posts").debut, a("14:20"));
});

test("terminer après une longue pause laisse dix minutes avant la suite", () => {
  const e = terminer(pause(avancer(neuve(), a("10:45")).etat, a("11:15")), a("12:30"));
  assert.equal(t(e, "team").debut, a("12:40"));
  assert.deepEqual(avancer(e, a("12:30")).signaux, []);
});

test("terminer en avance garde l'heure prévue ; on peut démarrer tout de suite", () => {
  const e = terminer(avancer(neuve(), a("10:45")).etat, a("11:20"));
  assert.equal(t(e, "team").debut, a("11:55"));
  const lance = demarrer(e, "team", a("11:25"));
  assert.equal(t(lance, "team").fin, a("12:25"));
});

test("Mac en veille à la fin : un seul signal de fin, puis la pause", () => {
  const r = avancer(avancer(neuve(), a("10:45")).etat, a("13:00"));
  assert.deepEqual(r.signaux, [{ type: "fin", id: "article" }]);
  assert.equal(t(r.etat, "team").debut, a("13:10"));
  assert.equal(t(r.etat, "posts").debut, a("14:20"));
});

test("+10 min après la fin rouvre la tâche", () => {
  const e = prolonger(avancer(avancer(neuve(), a("10:45")).etat, a("11:45")).etat, 10, a("11:46"));
  assert.equal(t(e, "article").statut, "en_cours");
  assert.equal(t(e, "article").fin, a("11:56"));
  assert.equal(t(e, "team").debut, a("12:06"));
});

test("un programme modifié respecte le travail commencé et les ajouts à la main", () => {
  let e = ajouter(avancer(neuve(), a("10:45")).etat, { id: "x", titre: "Banque", heure: "17:00" });
  e = charger(e, { jour: JOUR, version: 2, taches: [{ id: "article", titre: "Autre", debut: "15:00" }, { id: "neuf", titre: "Neuf", debut: "11:00" }] }, a("11:00"));
  assert.deepEqual(e.taches.map((x) => x.id), ["article", "neuf", "x"]);
  assert.equal(t(e, "article").statut, "en_cours");
  assert.equal(t(e, "neuf").debut, a("11:55"));
});

test("le lendemain repart d'une journée vide", () => {
  const e = charger(neuve(), programme, instantDe("2026-12-29", "09:00"));
  assert.deepEqual(e, { jour: "2026-12-29", version: null, taches: [] });
});

test("retirer enlève une tâche prévue, jamais celle en cours", () => {
  const e = avancer(neuve(), a("10:45")).etat;
  assert.equal(retirer(e, "team").taches.length, 2);
  assert.equal(retirer(e, "article").taches.length, 3);
  assert.equal(MINUTE, 60000);
});

test("l'heure choisie gagne, la tâche gênée passe après, la tâche en cours ne bouge pas", () => {
  const e = avancer(neuve(), a("10:45")).etat;
  const heures = (x) => x.taches.map((y) => [y.id, y.debut]);
  assert.deepEqual(heures(deplacer(e, "team", "14:00", a("11:00"))), [
    ["article", a("10:45")], ["team", a("14:00")], ["posts", a("15:10")],
  ]);
  assert.deepEqual(heures(deplacer(e, "posts", "11:15", a("11:00"))), [
    ["article", a("10:45")], ["posts", a("11:55")], ["team", a("13:05")],
  ]);
  assert.equal(deplacer(e, "article", "15:00", a("11:00")), e);
});

test("micro-tâches : ajout, coche et retrait dans la tâche en cours seulement, gardées en pause et à la prolongation", () => {
  const vide = neuve();
  assert.equal(ajouterEtape(vide, { id: "e1", titre: "Sources" }), vide);
  const { etapes: _, ...ancienne } = avancer(vide, a("10:45")).etat.taches[0];
  let e = { ...avancer(vide, a("10:45")).etat };
  e.taches = [ancienne, ...e.taches.slice(1)];
  e = ajouterEtape(ajouterEtape(e, { id: "e1", titre: "Sources" }), { id: "e2", titre: "Titre" });
  e = cocherEtape(e, "e1");
  const voulu = [{ id: "e1", titre: "Sources", faite: true }, { id: "e2", titre: "Titre", faite: false }];
  assert.deepEqual(t(e, "article").etapes, voulu);
  assert.deepEqual(t(e, "team").etapes, []);
  assert.deepEqual(t(prolonger(avancer(pause(reprendre(pause(e, a("11:00")), a("11:01")), a("11:02")), a("11:03")).etat, 10, a("11:04")), "article").etapes, voulu);
  assert.deepEqual(t(prolonger(avancer(e, a("11:45")).etat, 10, a("11:46")), "article").etapes, voulu);
  assert.deepEqual(t(retirerEtape(e, "e1"), "article").etapes, [voulu[1]]);
  const f = charger(null, { ...programme, taches: [{ ...programme.taches[0], etapes: ["Sources"] }] }, a("10:00"));
  assert.deepEqual(f.taches[0].etapes, [{ id: "article-0", titre: "Sources", faite: false }]);
});

test("le ding sonne une fois, revient après une prolongation, jamais dans une rallonge de dix minutes", () => {
  const sonne = avancer(avancer(neuve(), a("10:45")).etat, a("11:35")).etat;
  const plus = prolonger(sonne, 10, a("11:40"));
  assert.equal(prochain(plus), a("11:45"));
  assert.deepEqual(avancer(plus, a("11:45")).signaux, [{ type: "rappel", id: "article" }]);
  const rouvert = prolonger(avancer(sonne, a("11:45")).etat, 10, a("11:45"));
  assert.equal(prochain(rouvert), a("11:55"));
  assert.deepEqual(avancer(rouvert, a("11:46")).signaux, []);
  const repris = reprendre(pause(sonne, a("11:38")), a("12:00"));
  assert.deepEqual(avancer(repris, a("12:01")).signaux, []);
  const { rappele: _, ...ancienne } = avancer(neuve(), a("10:45")).etat.taches[0];
  assert.equal(prochain({ jour: JOUR, version: 1, taches: [ancienne] }), a("11:35"));
});

test("la durée d'une tâche finie compte le travail, sans les pauses ni l'attente avant une rallonge", () => {
  const minutes = (e) => dureeReelle(t(e, "article"), a("23:00")) / MINUTE;
  const lancee = avancer(neuve(), a("10:45")).etat;
  assert.equal(minutes(avancer(lancee, a("11:45")).etat), 60);
  assert.equal(minutes(avancer(lancee, a("13:00")).etat), 60);
  assert.equal(minutes(terminer(lancee, a("11:20"))), 35);
  const arretee = pause(lancee, a("11:15"));
  assert.equal(minutes(terminer(arretee, a("12:30"))), 30);
  const reprise = reprendre(arretee, a("12:30"));
  assert.equal(minutes(avancer(reprise, a("13:00")).etat), 60);
  assert.equal(minutes(terminer(pause(reprise, a("12:40")), a("12:55"))), 40);
  const rallongee = prolonger(avancer(lancee, a("11:45")).etat, 10, a("11:50"));
  assert.equal(minutes(avancer(rallongee, a("12:00")).etat), 70);
});

test("le dépassement se compte en minutes au-delà du prévu, y compris pendant la tâche et en pause", () => {
  const trop = (e, h) => depassement(t(e, "article"), a(h));
  const lancee = avancer(neuve(), a("10:45")).etat;
  assert.equal(trop(lancee, "11:15"), 0);
  assert.equal(trop(avancer(lancee, a("11:45")).etat, "15:00"), 0);
  assert.equal(trop(terminer(lancee, a("11:20")), "15:00"), 0);
  const longue = prolonger(prolonger(lancee, 10, a("11:40")), 10, a("11:41"));
  assert.equal(trop(longue, "11:40"), 0);
  assert.equal(trop(longue, "11:52"), 7);
  assert.equal(trop(pause(longue, a("11:52")), "13:00"), 7);
  assert.equal(trop(terminer(pause(longue, a("11:52")), a("13:00")), "15:00"), 7);
  assert.equal(trop(avancer(longue, a("12:05")).etat, "15:00"), 20);
});
