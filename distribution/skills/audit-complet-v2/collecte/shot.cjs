// Captures des onglets d'un dashboard d'audit et contrôle d'aération (getComputedStyle).
//   node shot.cjs <dashboard.html> <dossier-captures> [--vues 1,2,5,9] [--largeurs 1440,390]
// Écrit onglet<N>-<largeur>.png et aeration.json dans le dossier de captures.
// Playwright : `npm install playwright` puis `npx playwright install chromium`, à la racine du coffre.
const fs = require('fs'); const path = require('path');
let chromium;
try { ({ chromium } = require('playwright')); }
catch (e) { console.error('Playwright introuvable : npm install playwright, puis npx playwright install chromium. Captures non faites.'); process.exit(2); }
const args = process.argv.slice(2);
const opt = (nom, defaut) => { const i = args.indexOf(nom); return i >= 0 && args[i + 1] ? args[i + 1] : defaut; };
const html = args[0], dir = args[1];
if (!html || !dir) { console.error('usage : node shot.cjs <dashboard.html> <dossier-captures> [--vues 1,2,5,9] [--largeurs 1440,390]'); process.exit(1); }
const vues = opt('--vues', '1,2,5,9').split(',').map(Number);
const largeurs = opt('--largeurs', '1440,390').split(',').map(Number);
(async () => {
  fs.mkdirSync(dir, { recursive: true });
  const b = await chromium.launch();
  const rows = [], errors = [];
  for (const largeur of largeurs) {
    const p = await b.newPage({ viewport: { width: largeur, height: 900 } });
    p.on('pageerror', e => errors.push(String(e)));
    await p.goto('file://' + path.resolve(html));
    await p.evaluate(() => { const v = document.getElementById('avert'); if (v) v.setAttribute('hidden', ''); });
    for (const n of vues) {
      const present = await p.evaluate(n => { const t = document.querySelector('#nav .fs-nav-item[data-view="' + n + '"]'); if (t) t.click(); return !!t; }, n);
      if (!present) { rows.push({ view: String(n), largeur, absent: true }); continue; }
      await p.waitForTimeout(300);
      rows.push(await p.evaluate(({ n, largeur }) => {
        const v = document.querySelector('.kchat-msg[data-view="' + n + '"]');
        const ps = [...v.querySelectorAll('p')].filter(x => x.offsetParent && !x.closest('table') && !x.closest('.graf') && x.textContent.trim().length > 40);
        const sp = ps.slice(1, 6).map(x => getComputedStyle(x).marginTop);
        const over = ps.filter(x => (x.textContent.match(/[.!?](\s|$)/g) || []).length > 3).map(x => x.textContent.slice(0, 80));
        return { view: String(n), largeur, paragraphs: ps.length, spacing: sp, paraOver3Sentences: over.length, over,
                 scrollWidth: document.documentElement.scrollWidth, clientWidth: document.documentElement.clientWidth,
                 unresolved: /\{[A-Za-z_]|\bNone\b|undefined/.test(v.innerText) };
      }, { n, largeur }));
      const hh = await p.evaluate(() => { let m = 900; document.querySelectorAll('*').forEach(e => { const cs = getComputedStyle(e); if ((cs.overflowY === 'auto' || cs.overflowY === 'scroll') && e.scrollHeight > e.clientHeight) m = Math.max(m, e.scrollHeight + 200); }); return Math.min(m, 16000); });
      await p.setViewportSize({ width: largeur, height: hh }); await p.waitForTimeout(200);
      await p.screenshot({ path: path.join(dir, 'onglet' + n + '-' + largeur + '.png') });
      await p.setViewportSize({ width: largeur, height: 900 });
    }
    await p.close();
  }
  fs.writeFileSync(path.join(dir, 'aeration.json'), JSON.stringify({ rows, errors }, null, 2));
  await b.close();
  console.log(rows.length + ' captures, ' + errors.length + ' erreur(s) de page : ' + path.join(dir, 'aeration.json'));
})();
