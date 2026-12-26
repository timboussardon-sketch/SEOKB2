import html
from projets import COULEURS
esc=html.escape
def choix(sites, actif):
    """N’envoyer que les identités et les liens des vues consultant."""
    lignes = []
    exercices = False
    for site in sites:
        if site.get("fictif") and not exercices:
            lignes.append('<p class="exemples">Exemples fictifs</p>')
            exercices = True
        nom, domaine = esc(site["nom"]), esc(site["domaine"])
        identite = f'<span><strong>{nom}</strong><small>{domaine}</small></span>'
        icone = f'<span aria-hidden="true" class="pastille" style="background:{site["couleur"]}">{esc(site["nom"][0].upper())}</span>'
        if not site.get("port"):
            lignes.append(f'<div data-site class="indisponible">{icone}<span>{nom}<small>Accès suspendu</small></span></div>')
            continue
        courant = ' aria-current="true"' if site["id"] == actif else ''
        coche = '<span aria-hidden="true" class="coche">✓</span>' if courant else ''
        lignes.append(f'<a data-site href="http://localhost:{site["port"]}/" rel="noopener noreferrer"{courant}>{icone}{identite}{coche}</a>')
    return "".join(lignes)


def selecteur(actif, liste):
    nom, domaine = esc(actif["nom"]), esc(actif["domaine"])
    logo = '<img width="28" height="28" src="/identite.svg" alt="">'
    return f"""<div id="choix-site">
      <button type="button" id="site-actif" aria-expanded="false" aria-controls="autres-sites"
        aria-label="Site actif · {nom} · Changer de projet" title="{nom} · {domaine}">
        {logo}
        <span><small>Site actif</small><strong>{nom}</strong></span>
        <svg width="15" height="15" viewBox="0 0 16 16" fill="none" aria-hidden="true">
          <path d="m4 6 4 4 4-4" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>
      </button>
      <div id="autres-sites" hidden>
        <input type="search" id="chercher" aria-label="Rechercher un projet" placeholder="Rechercher un projet" autocomplete="off">
        <div id="liste-sites">{liste}</div>
        <p id="absent" role="status" hidden>Aucun projet trouvé.</p>
        <button type="button" id="ajouter"><span aria-hidden="true">＋</span> Ajouter un site</button>
      </div>
    </div>"""


def formulaire(jeton, premier=False):
    couleurs = ''.join(f'<option value="{code}">{nom}</option>' for code, nom in
                       zip(COULEURS, ("Bleu", "Vert", "Ocre", "Violet", "Framboise", "Bleu pétrole"), strict=True))

    titre = '<h1>Ajouter un site</h1>' if premier else '<h2 id="titre-creation">Ajouter un site</h2>'
    fermer = '' if premier else '<button type="button" class="icon" data-fermer aria-label="Fermer">×</button>'
    annuler = '' if premier else '<button type="button" data-fermer>Annuler</button>'
    contenu = f'''<form id="site" data-cle="{esc(jeton)}">
        <div class="titre-creation">{titre}{fermer}</div>
        <p>Le nom, le domaine et l’objectif apparaissent dans les deux vues.</p>
        <label>Nom du projet<input name="nom" maxlength="85" required autofocus placeholder="Nom du client ou de la marque"></label>
        <label>Domaine du site<input name="domaine" inputmode="url" autocomplete="off" autocapitalize="off" spellcheck="false" maxlength="300" required placeholder="exemple.fr"></label>
        <label>Objectif commercial (facultatif)<input name="objectif" maxlength="340" placeholder="Par exemple, obtenir des demandes de devis qualifiées"></label>
        <label>Début de la mission (facultatif)<input type="date" name="debut"></label>
        <label>Couleur du projet<select name="couleur">{couleurs}</select></label>
        <p class="discret">Création locale. Aucun appel au site, import de données ou envoi au client.</p>
        <p role="alert" id="erreur" hidden></p>
        <div class="actions">{annuler}
          <button class="btn primary" type="submit">Créer les deux vues</button></div>
      </form>'''
    if not premier:
        contenu = f'<dialog id="creation" aria-labelledby="titre-creation">{contenu}</dialog>'
    return contenu + '<script src="/sites.js" type="module"></script>'
