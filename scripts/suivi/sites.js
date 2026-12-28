// Ce module et ses routes sont réservés au consultant.
const modal = document.querySelector("#creation");
const form = document.querySelector("#site");
const erreur = document.querySelector("#erreur");
const recherche = document.querySelector("#chercher");
const bouton = document.querySelector("#site-actif");
const cle = "suivi:ajout-v1";
let enCours = false;
function conserver(valeur) {
  try {
    if (valeur) sessionStorage.setItem(cle, JSON.stringify(valeur));
    else sessionStorage.removeItem(cle);
  } catch { /* Conserver le formulaire en mémoire. */ }
}
try {
  const ancien = JSON.parse(sessionStorage.getItem(cle) || "{}");
  for (const champ of form.elements) {
    if (champ.name && typeof ancien[champ.name] === "string") champ.value = ancien[champ.name];
  }
} catch { /* Le formulaire reste utilisable sans stockage local. */ }
const saisie = () => Object.fromEntries(new FormData(form));

for (const b of form.querySelectorAll("[data-fermer]")) {
  b.addEventListener("click", () => { if (!enCours) modal.close(); });
}
modal?.addEventListener("cancel", e => { if (enCours) e.preventDefault(); });
form.addEventListener("input", () => { erreur.hidden = true; conserver(saisie()); });
form.addEventListener("submit", async e => {
  e.preventDefault();
  if (enCours) return;
  const corps = saisie();
  enCours = true;
  erreur.hidden = true;
  for (const champ of form.elements) champ.disabled = true;
  try {
    const rep = await fetch("/sites", {
      method: "POST", headers: {"Content-Type":"application/json", "X-Projet":form.dataset.cle},
      body: JSON.stringify(corps), redirect: "error", cache:"no-store"
    });
    if (!rep.ok) {
      erreur.textContent = (await rep.text()) || "Actualisez la page pour réessayer.";
      erreur.hidden = false;
      return;
    }
    const {port} = await rep.json();
    if (!Number.isInteger(port) || port < 20000 || port > 65535) throw Error();
    conserver(null);
    form.reset();
    modal?.close();
    location.assign("http://localhost:" + port + "/");
  } catch {
    erreur.textContent = "Le serveur local ne répond pas. Actualisez la liste avant de réessayer.";
    erreur.hidden = false;
  } finally {
    enCours = false;
    for (const champ of form.elements) champ.disabled = false;
  }
});

// Logo du projet ouvert, depuis sa fiche de mission.
const image = Object.assign(document.createElement("input"), {type:"file", accept:".svg,.png,.webp,.jpg,.jpeg,.gif,.ico"});
async function changerIcone(chemin, corps) {
  const etat = document.querySelector("#etat-icone");
  etat.textContent = "Mise à jour…";
  try {
    const rep = await fetch(chemin, {
      method:"POST", headers:{"X-Projet":form.dataset.cle}, body:corps, redirect:"error", cache:"no-store"
    });
    if (!rep.ok) {
      etat.textContent = (await rep.text()) || "Actualisez la page pour réessayer.";
      return;
    }
    const version = "?v=" + Date.now();
    for (const vue of document.querySelectorAll('img[src^="/icone"]')) vue.src = vue.getAttribute("src").split("?")[0] + version;
    etat.textContent = "Logo mis à jour.";
  } catch {
    etat.textContent = "Le serveur local ne répond pas. Actualisez la page avant de réessayer.";
  }
}
image.addEventListener("change", () => {
  if (image.files[0]) changerIcone("/icone", image.files[0]);
  image.value = "";
});
document.addEventListener("click", e => {
  const choix = e.target.closest("[data-icone]")?.dataset.icone;
  if (choix === "image") image.click();
  else if (choix) changerIcone("/icone/" + choix);
});

function selecteur() {
  const choix = document.querySelector("#choix-site");
  const menu = document.querySelector("#autres-sites");
  const liste = document.querySelector("#liste-sites");
  const ajouter = document.querySelector("#ajouter");
  const clef = v => v.toLocaleLowerCase("fr").normalize("NFD").replace(/\p{M}/gu, "").trim();
  const liens = () => [...liste.querySelectorAll("a:not([hidden])")];
  function filtrer() {
    const filtre = clef(recherche.value);
    let nombre = 0;
    for (const ligne of liste.querySelectorAll("[data-site]")) {
      ligne.hidden = !clef(ligne.children[1].textContent).includes(filtre);
      if (!ligne.hidden) nombre++;
    }
    const exemples = liste.querySelector(".exemples");
    if (exemples) exemples.hidden = !liste.querySelector(".exemples ~ [data-site]:not([hidden])");
    document.querySelector("#absent").hidden = nombre !== 0;
  }
  function fermer() {
    menu.hidden = true;
    bouton.setAttribute("aria-expanded", "false");
    recherche.value = "";
  }
  async function ouvrir() {
    bouton.setAttribute("aria-expanded", "true");
    menu.hidden = false;
    filtrer();
    liste.scrollTop = 0;
    // Sur écran tactile, laisser la liste visible sans ouvrir le clavier.
    if (!matchMedia("(pointer: coarse)").matches) recherche.focus({preventScroll:true});
    try {
      // Tenir compte des sites créés dans un autre onglet, sans recharger les notes.
      const res = await fetch("/choix-projets", {cache:"no-store", redirect:"error"});
      if (!res.ok) throw Error();
      const html = await res.text();
      if (menu.hidden || liste.contains(document.activeElement)) return;
      liste.innerHTML = html;
      filtrer();
    } catch {
      // La liste initiale rendue par le serveur reste utilisable.
    }
  }
  bouton.addEventListener("click", () => menu.hidden ? ouvrir() : fermer());
  recherche.addEventListener("input", filtrer);
  document.addEventListener("pointerdown", e => {
    if (!menu.hidden && !choix.contains(e.target)) fermer();
  });
  document.addEventListener("focusin", e => {
    if (!menu.hidden && !choix.contains(e.target)) fermer();
  });
  document.addEventListener("keydown", e => {
    if (menu.hidden) return;
    if (e.key === "Escape") {
      e.preventDefault();
      e.stopPropagation();
      fermer();
      bouton.focus();
    } else if (e.key === "Enter" && e.target === recherche) {
      e.preventDefault();
      liens()[0]?.click();
    } else if (["ArrowDown","ArrowUp"].includes(e.key) && choix.contains(e.target)) {
      e.preventDefault();
      const cibles = [recherche, ...liens(), ajouter];
      const i = Math.max(0, cibles.indexOf(e.target));
      cibles[(i + (e.key === "ArrowDown" ? 1 : -1) + cibles.length) % cibles.length].focus();
    }
  }, true);
  ajouter.addEventListener("click", () => {
    fermer();
    bouton.focus({preventScroll:true});
    modal.showModal();
  });
  window.addEventListener("pagehide", fermer);
  matchMedia("(max-width: 820px)").addEventListener("change", fermer);
}
if (bouton) selecteur();
