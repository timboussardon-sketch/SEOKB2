export function champPrive(u){
 if(!u.interne)return "";
 return `<section><div class="private"><label for="prive">${u.icon("lock",16)} Mes notes privées</label><textarea id="prive" rows="3" placeholder="Objection à préparer, point à vérifier…">${u.esc(u.s.prive)}</textarea><small>Conservées dans cet onglet. Elles restent exclues de la vue client et des exports.</small></div></section>`;
}
