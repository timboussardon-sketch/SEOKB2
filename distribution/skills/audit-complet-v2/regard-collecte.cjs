// Collecte de l'onglet « Analyse » (V[8], affiché sous Résumé) : CTA, formulaires, affirmations chiffrées, captures du premier écran.
// usage : node regard-collecte.cjs <dossier-audit> <url1> [url2 ...]   (ou --sitemap https://site/sitemap.xml)
// sortie : <dossier>/regard/regard.json, regard-digest.md, captures/*.png
// Ne soumet jamais un formulaire : on regarde ce qu'il demande, on ne l'envoie pas.
// Les champs pièges à robots (hauteur ≤ 4 px ou tabindex -1) ne sont pas comptés.
const path = require('path'), fs = require('fs');
// Playwright : `npm install playwright` puis `npx playwright install chromium`, à la racine du coffre.
const { chromium } = require('playwright');

const VERBES = /(r[ée]serv|demand|candidat|postul|contact|appel|call|rdv|rendez|audit|commenc|essai|essay|t[ée]l[ée]charg|d[ée]couvr|inscri|prendre|parler|devis|acheter|commander|rejoindre|d[ée]marrer|tester|obtenir|recevoir|voir le|voir les|en savoir)/i;
const CLAIM = /(\d[\d\s.,]*\s?(€|euros?|%|jours?|semaines?|mois|ans?|heures?|h\b|clients?|entreprises?|missions?|pages?|sites?|leads?|places?|participants?|personnes?|projets?|consultants?|x\b|fois|clics?|positions?|impressions?|appels?|calls?)|gratuit|offert|garanti|sans engagement|rembours|places limitées|\btarif|\bprix\b)/i;

async function main() {
  const [dir, ...rest] = process.argv.slice(2);
  let urls = rest;
  if (rest[0] === '--sitemap') {
    const xml = await (await fetch(rest[1])).text();
    urls = [...xml.matchAll(/<loc>([^<]+)<\/loc>/g)].map(m => m[1].trim());
  }
  const out = path.join(dir, 'regard'); fs.mkdirSync(path.join(out, 'captures'), { recursive: true });
  const browser = await chromium.launch();
  const vues = { ordi: { viewport: { width: 1366, height: 860 } }, mobile: { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true } };
  const pages = [];
  for (const url of urls) {
    const rec = { url, vues: {} };
    for (const [nom, opts] of Object.entries(vues)) {
      const ctx = await browser.newContext({ ...opts, locale: 'fr-FR' });
      const p = await ctx.newPage();
      try {
        const r = await p.goto(url, { waitUntil: 'networkidle', timeout: 45000 });
        rec.status = r ? r.status() : null;
        await p.waitForTimeout(800);
        const slug = (new URL(url).pathname.replace(/\W+/g, '-').replace(/^-|-$/g, '') || 'accueil');
        await p.screenshot({ path: path.join(out, 'captures', `${slug}-${nom}.png`) });
        rec.vues[nom] = await p.evaluate(({ verbes, claim }) => {
          const V = new RegExp(verbes, 'i'), C = new RegExp(claim, 'i');
          const H = innerHeight;
          const vis = el => { const r = el.getBoundingClientRect(), s = getComputedStyle(el); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && +s.opacity > 0; };
          const zone = el => el.closest('header,nav') ? 'menu' : el.closest('footer') ? 'pied' : 'contenu';
          const bouton = el => { const s = getComputedStyle(el); const bg = s.backgroundColor; return (bg && bg !== 'rgba(0, 0, 0, 0)' && bg !== 'transparent' && parseFloat(s.paddingLeft) >= 8) || /btn|button|cta/i.test(el.className || ''); };
          const ctas = [];
          for (const el of document.querySelectorAll('a[href],button')) {
            if (!vis(el)) continue;
            const t = (el.innerText || el.getAttribute('aria-label') || '').replace(/\s+/g, ' ').trim();
            if (!t || t.length > 80) continue;
            const href = el.tagName === 'A' ? el.getAttribute('href') : null;
            const isBtn = bouton(el);
            if (!isBtn && !V.test(t)) continue;
            const r = el.getBoundingClientRect();
            let fixe = false; for (let a = el; a && a !== document.body; a = a.parentElement) { const ps = getComputedStyle(a).position; if (ps === 'fixed') { fixe = true; break; } }
            if (fixe && el.closest('header,nav') === null && /cookie|accepter|refuser|param[ée]trer|whatsapp/i.test(t + ' ' + (el.closest('[class]')?.className || ''))) continue;
            ctas.push({ fixe, texte: t, href, abs: href ? el.href : null, zone: zone(el), bouton: isBtn, y: Math.round(r.top + scrollY), premier_ecran: r.top + scrollY < H, type: el.tagName.toLowerCase() });
          }
          const forms = [...document.querySelectorAll('form')].map(f => ({
            action: f.getAttribute('action'), method: f.method,
            champs: [...f.querySelectorAll('input,select,textarea')].filter(i => !['hidden', 'submit'].includes(i.type) && i.getBoundingClientRect().height > 4 && i.tabIndex !== -1).map(i => ({ nom: i.name || i.id, type: i.type || i.tagName.toLowerCase(), requis: i.required, label: (i.labels && i.labels[0] ? i.labels[0].innerText : i.placeholder || '').trim().slice(0, 60) })),
            envoi: ([...f.querySelectorAll('button,[type=submit]')].map(b => (b.innerText || b.value || '').trim()).filter(Boolean)[0] || null),
          }));
          const iframes = [...document.querySelectorAll('iframe')].map(i => i.src).filter(Boolean);
          const main = document.querySelector('main') || document.body;
          const clone = main.cloneNode(true); clone.querySelectorAll('header,nav,footer,script,style,noscript').forEach(n => n.remove());
          const texte = clone.innerText.replace(/\n{2,}/g, '\n');
          const phrases = texte.split(/\n|(?<=[.!?])\s+/).map(s => s.trim()).filter(s => s.length > 3 && s.length < 260);
          const affirmations = [...new Set(phrases.filter(s => C.test(s)))];
          const contacts = [...new Set((document.body.innerHTML.match(/(mailto:[^"'\s>]+|tel:[^"'\s>]+)/g) || []))];
          return { title: document.title, meta: (document.querySelector('meta[name=description]') || {}).content || null,
            h1: [...document.querySelectorAll('h1')].map(h => h.innerText.trim()), h2: [...document.querySelectorAll('h2')].map(h => h.innerText.trim()).slice(0, 30),
            ctas, forms, iframes, affirmations, contacts, mots: texte.split(/\s+/).filter(Boolean).length };
        }, { verbes: VERBES.source, claim: CLAIM.source });
        // le site peut rediriger selon la langue du navigateur (fr-FR ici) : le noter, sinon on lit une autre page que celle demandée
        rec.vues[nom].finale = p.url();
        if (p.url().split('#')[0] !== url.split('#')[0]) rec.vues[nom].redirigee = true;
      } catch (e) { rec.vues[nom] = { erreur: String(e).slice(0, 200) }; }
      await ctx.close();
    }
    pages.push(rec); process.stderr.write(`${rec.status} ${url}\n`);
  }

  // test des destinations : chaque href unique, une fois
  const cibles = new Map();
  for (const pg of pages) for (const v of Object.values(pg.vues)) for (const c of (v.ctas || [])) {
    const k = c.abs || c.href || `(bouton sans lien) ${c.texte}`;
    if (!cibles.has(k)) cibles.set(k, { cible: k, textes: new Set(), pages: new Set() });
    cibles.get(k).textes.add(c.texte); cibles.get(k).pages.add(pg.url);
  }
  const ctx = await browser.newContext({ viewport: { width: 1366, height: 860 }, locale: 'fr-FR' });
  const tests = [];
  for (const c of cibles.values()) {
    const t = { cible: c.cible, textes: [...c.textes], nb_pages: c.pages.size };
    try {
      if (/^mailto:|^tel:/.test(c.cible)) { t.type = c.cible.split(':')[0]; t.ok = /^mailto:[^@\s]+@[^@\s]+\.[a-z]{2,}/i.test(c.cible) || /^tel:\+?[\d\s.-]{8,}$/.test(decodeURIComponent(c.cible)); }
      else if (c.cible.startsWith('(bouton')) { t.type = 'bouton'; t.ok = null; }
      else {
        const u = new URL(c.cible);
        if (u.hash && u.origin + u.pathname === new URL(c.pages.values().next().value).origin + new URL(c.pages.values().next().value).pathname) { t.type = 'ancre'; }
        if (/linkedin\.com|(^|\.)x\.com|twitter\.com|instagram\.com|facebook\.com/.test(u.hostname)) { t.type = 'reseau'; t.ok = null; t.note = 'non testable : le réseau bloque les robots'; tests.push(t); continue; }
        if (/\.(pdf|zip|docx?|xlsx?|pptx?)$/i.test(u.pathname)) {
          const r = await fetch(c.cible, { method: 'HEAD', redirect: 'follow' });
          t.type = 'fichier'; t.status = r.status; t.ok = r.ok; t.contenu = r.headers.get('content-type'); tests.push(t); continue;
        }
        const p = await ctx.newPage();
        const r = await p.goto(c.cible, { waitUntil: 'networkidle', timeout: 30000 });
        await p.waitForTimeout(600);
        t.status = r ? r.status() : null; t.finale = p.url(); t.redirige = p.url().split('#')[0] !== c.cible.split('#')[0];
        Object.assign(t, await p.evaluate(h => ({
          titre: document.title, h1: (document.querySelector('h1') || {}).innerText || null,
          ancre_trouvee: h ? !!document.getElementById(h.slice(1)) : null,
          formulaires: [...document.querySelectorAll('form')].map(f => ({ champs: [...f.querySelectorAll('input,select,textarea')].filter(i => !['hidden', 'submit'].includes(i.type) && i.getBoundingClientRect().height > 4 && i.tabIndex !== -1).length, requis: f.querySelectorAll('[required]').length, envoi: ([...f.querySelectorAll('button,[type=submit]')].map(b => (b.innerText || b.value || '').trim()).filter(Boolean)[0] || null) })),
          reservation: [...document.querySelectorAll('iframe,a[href]')].map(e => e.src || e.href).filter(s => /cal\.com|calendly|tally|typeform|hubspot|zcal|savvycal/.test(s || '')).slice(0, 5),
        }), u.hash || ''));
        t.ok = t.status >= 200 && t.status < 400 && (t.ancre_trouvee !== false);
        await p.close();
      }
    } catch (e) { t.ok = false; t.erreur = String(e).slice(0, 160); }
    tests.push(t);
  }
  await browser.close();
  fs.writeFileSync(path.join(out, 'regard.json'), JSON.stringify({ date: new Date().toISOString(), pages, tests }, null, 1));

  // digest lisible : ce que le rédacteur lit, jamais le JSON
  const L = [`# Analyse : relevé du ${new Date().toISOString().slice(0, 10)}`, '', `${pages.length} pages ouvertes en ordinateur (1366 px) et mobile (390 px). Aucun formulaire envoyé.`, ''];
  L.push('## CTA du premier écran, par page (ordinateur | mobile)');
  for (const pg of pages) {
    const f = v => (v && v.ctas ? v.ctas.filter(c => c.premier_ecran && !c.fixe && c.zone !== 'pied' && (c.bouton || c.zone === 'contenu')).map(c => `« ${c.texte} »→${c.href}`).join(' · ') || '—' : 'erreur');
    L.push(`- ${new URL(pg.url).pathname} [${pg.status}]${pg.vues.ordi?.redirigee ? ` REDIRIGÉE vers ${pg.vues.ordi.finale} (navigateur en fr-FR : vérifier en en-US avant d'écrire quoi que ce soit)` : ''} H1 « ${(pg.vues.ordi?.h1 || []).join(' / ')} » | ordi : ${f(pg.vues.ordi)} | mobile : ${f(pg.vues.mobile)}`);
  }
  L.push('', '## Destinations testées');
  for (const t of tests.sort((a, b) => b.nb_pages - a.nb_pages)) {
    const fm = (t.formulaires || []).map(f => `form ${f.champs} champs/${f.requis} requis, bouton « ${f.envoi} »`).join(' ; ');
    L.push(`- ${t.ok === false ? 'KO' : t.ok ? 'ok' : '?'}${t.note ? ' (' + t.note + ')' : ''} ${t.cible} (${t.nb_pages} p.) libellés : ${t.textes.map(x => `« ${x} »`).join(', ')} → ${t.status ?? t.type ?? ''}${t.redirige ? ` redirige vers ${t.finale}` : ''}${t.ancre_trouvee === false ? ' ANCRE INTROUVABLE' : ''} | titre « ${t.titre || ''} » ${fm}${t.reservation?.length ? ' | réservation : ' + t.reservation.join(' ') : ''}${t.erreur ? ' | ' + t.erreur : ''}`);
  }
  L.push('', '## Formulaires présents sur les pages');
  for (const pg of pages) for (const f of (pg.vues.ordi?.forms || [])) L.push(`- ${new URL(pg.url).pathname} : ${f.champs.length} champs (${f.champs.filter(c => c.requis).length} requis) [${f.champs.map(c => c.label || c.nom).join(' | ')}] bouton « ${f.envoi} »`);
  L.push('', '## Affirmations chiffrées et promesses, par page (matière des contradictions)');
  for (const pg of pages) { const a = pg.vues.ordi?.affirmations || []; if (a.length) { L.push(`### ${new URL(pg.url).pathname}`); a.slice(0, 40).forEach(s => L.push(`- ${s}`)); } }
  L.push('', '## Title / meta / H1');
  for (const pg of pages) { const v = pg.vues.ordi || {}; L.push(`- ${new URL(pg.url).pathname} | title « ${v.title} » | meta « ${v.meta} » | H1 « ${(v.h1 || []).join(' / ')} »`); }
  L.push('', '## Contacts trouvés (mailto / tel)');
  L.push([...new Set(pages.flatMap(pg => pg.vues.ordi?.contacts || []))].join(' · ') || '—');
  fs.writeFileSync(path.join(out, 'regard-digest.md'), L.join('\n'));
  console.log('écrit', path.join(out, 'regard-digest.md'));
}
main().catch(e => { console.error(e); process.exit(1); });
