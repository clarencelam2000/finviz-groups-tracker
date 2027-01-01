// PWA smoke check (DEV-SMOKE, 2026-12-11; DEV-SMOKE-DEEP, 2026-12-16): opens the app on a phone
// viewport, skips the first-visit intro, clicks every tab AND every sub-view inside it (the
// Radar / Participation / Ranks / Leaders / ETFs switch on Themes, Momentum / Rotation, Sustained
// / All Green / Map, RS strength / Leading-Lagging / Map), then runs real Lookup searches. Per
// surface it reports: text length, console errors, "NaN"/"undefined"/"Invalid Date" in the text,
// horizontal overflow, failed/4xx requests. Saves one screenshot per surface plus
// OUT_DIR/index.html (a contact sheet to open in a browser). Exits 1 if anything looks wrong.
//
//   node scripts/dev/pwa_smoke.js                         # live app (what's deployed)
//   node scripts/dev/pwa_smoke.js http://127.0.0.1:8000/  # unmerged code: python3 -m http.server 8000 --directory docs
//   SMOKE_DEEP=0 node scripts/dev/pwa_smoke.js            # top-level tabs only (the 2026-12-11 behaviour)
//
// Uses Node's pre-installed Playwright (cloud: require('playwright') works anywhere;
// locally: npm i -g playwright). Constants:
const DEFAULT_URL = 'https://clarencelam2000.github.io/finviz-groups-tracker/';
const DEVICE = 'iPhone 13';          // Playwright device preset; the owner uses the app on a phone
const TAB_SETTLE_MS = 1500;          // wait after each tab / sub-view click before reading the page
const OUT_DIR = process.env.OUT_DIR || '/tmp/pwa_smoke';
const BAD_TEXT = /NaN|undefined|Invalid Date/;
// Sub-view switch buttons inside a tab. A new switch that uses one of these attributes is swept
// with no edit here; one that uses another attribute needs adding.
const VIEW_SELECTOR = 'button[data-view], button[data-mview], button[data-tview]';
// Real Lookup searches (one stock, one industry, one sector): the Lookup tab is mostly empty
// until you search, so without these the smoke check never rendered a Lookup card.
const LOOKUP_QUERIES = ['NVDA', 'Semiconductors', 'Energy'];
const LOOKUP_SETTLE_MS = 3000;       // Lookup cards fetch per-stock data (worker /bars) after render
// Accessibility warnings, printed but never failing the run: tap targets under TAP_MIN_PX
// (WCAG 2.2 AA minimum is 24px) and buttons with no text, title or aria-label.
// An element marked data-tap-exempt="<reason>" is left out of the tap-target count (the group-map
// treemap, whose tile sizes are the data); it still counts for unlabeled buttons.
const TAP_MIN_PX = 24;
const SMOKE_DEEP = process.env.SMOKE_DEEP !== '0';
// SMOKE-NARROW (2027-01-01): every tab and sub-view is opened again at this width (the narrowest
// phone in use: older small iPhones and zoomed display) and fails if text runs off the screen.
// The page-scroll check above can't see that: a card that clips hides it, which is how the Picks
// month column sat off a 320px screen unnoticed. Text in a sideways scroller, or shortened with
// "…" on purpose, doesn't count.
const NARROW = { width: 320, height: 568 };
// SMOKE_REQUESTS_FAIL=0 (used by CI): failed/4xx requests are printed but don't fail the run,
// so a missing data file or a CDN blip doesn't block a code PR. JS errors, bad text and
// overflow still fail. Default 1 (manual runs: every problem fails).
const REQUESTS_FAIL = process.env.SMOKE_REQUESTS_FAIL !== '0';

const { chromium, devices } = require('playwright');
const fs = require('fs');
(async () => {
  const url = process.argv[2] || DEFAULT_URL;
  fs.mkdirSync(OUT_DIR, { recursive: true });
  const b = await chromium.launch();
  const p = await (await b.newContext(devices[DEVICE])).newPage();
  const errs = [], bad = new Set(), sheet = [];
  let problems = 0, warnings = 0;
  // Off the live site, the service worker 404s (index.html registers the GitHub Pages path
  // '/finviz-groups-tracker/sw.js'); that's expected locally, so it's ignored there.
  const local = !url.startsWith(DEFAULT_URL);
  const ignore = m => m.startsWith('Failed to load resource') || (local && m.includes('when fetching the script'));
  p.on('console', m => m.type() === 'error' && !ignore(m.text()) && errs.push(m.text().slice(0, 200)));
  p.on('pageerror', e => errs.push('pageerror: ' + e.message.slice(0, 200)));
  p.on('requestfailed', r => bad.add(r.failure().errorText + ' ' + r.url()));
  p.on('response', r => r.status() >= 400 && bad.add(r.status() + ' ' + r.url()));
  await p.goto(url, { waitUntil: 'networkidle', timeout: 60000 });
  await p.getByText('Skip', { exact: true }).click({ timeout: 3000 }).catch(() => {});
  const rel = await p.request.get(new URL('releases.json', url).href).then(r => r.json()).catch(() => ({}));
  console.log(`url ${url}\nrelease ${rel.current || '?'}`);
  // EXPECT_RELEASE (set by CI after a Pages deploy): fail if the app serves another release,
  // so a stale deploy can't pass the check against old code.
  const want = process.env.EXPECT_RELEASE;
  if (want && rel.current !== want) { console.log(`stale: expected release ${want}`); problems++; }

  // Read the page as it is now and record one surface.
  const inspect = async (name, before, scope) => {
    const txt = (await p.innerText('body')).replace(/\s+/g, ' ');
    const hit = txt.match(new RegExp('.{0,40}(' + BAD_TEXT.source + ').{0,20}'));
    const r = await p.evaluate(([tapMin, scopeSel]) => {
      const root = (scopeSel && document.querySelector(scopeSel)) || document.body;
      const vis = e => { const b = e.getBoundingClientRect(); return b.width > 0 && b.height > 0 && b.bottom > 0 && b.top < innerHeight; };
      const small = [], unnamed = [];
      for (const e of root.querySelectorAll('button, a[href], input:not([type=hidden]), select')) {
        if (!vis(e)) continue;
        const b = e.getBoundingClientRect();
        const label = (e.getAttribute('aria-label') || e.getAttribute('title') || e.innerText || e.value || e.placeholder || '').trim().replace(/\s+/g, ' ');
        const inline = e.tagName === 'A' && getComputedStyle(e).display === 'inline'; // WCAG 2.5.8 inline exception
        if (!inline && !e.closest('[data-tap-exempt]') && (b.width < tapMin || b.height < tapMin)) small.push(`${Math.round(b.width)}x${Math.round(b.height)} "${label.slice(0, 30)}"`);
        if (!label && e.tagName === 'BUTTON') unnamed.push(e.id || e.className.split(' ')[0] || 'button');
      }
      return { overflow: document.documentElement.scrollWidth - innerWidth, small, unnamed };
    }, [TAP_MIN_PX, scope]);
    const flags = [errs.length > before && `${errs.length - before} console errors`, hit && `text: "${hit[0]}"`,
                   r.overflow > 2 && `overflows ${r.overflow}px`].filter(Boolean);
    const warn = [r.small.length && `${r.small.length} small tap target(s)`, r.unnamed.length && `${r.unnamed.length} unlabeled button(s)`].filter(Boolean);
    problems += flags.length; warnings += r.small.length + r.unnamed.length;
    console.log(`${name.padEnd(24)} ${String(txt.length).padStart(6)} chars  ${flags.join('; ') || 'ok'}${warn.length ? '  · ' + warn.join(', ') : ''}`);
    const file = name.replace(/[^a-z0-9]+/gi, '_') + '.png';
    await p.screenshot({ path: `${OUT_DIR}/${file}` });
    sheet.push({ name, file, flags: [...flags, ...errs.slice(before)], small: r.small, unnamed: r.unnamed });
  };

  for (const t of await p.$$eval('.tab-btn', bs => bs.map(x => x.dataset.tab))) {
    let before = errs.length;
    // LEGACY-TAB: Movers / Momentum / Strength / vs Mkt buttons show only once Legacy is open.
    if (await p.$(`.legacy-btn[data-tab="${t}"]`)) await p.click('#legacy-tab');
    await p.click(`.tab-btn[data-tab="${t}"]`);
    await p.waitForTimeout(TAB_SETTLE_MS);
    await inspect(t, before, `#tab-${t}`);
    if (!SMOKE_DEEP) continue;
    // Sub-views: the first button is the view the tab opened on (already recorded above).
    const views = await p.$$eval(`#tab-${t} ${VIEW_SELECTOR}`, bs => bs
      .filter(x => x.getBoundingClientRect().width > 0)
      .map(x => ({ attr: ['data-view', 'data-mview', 'data-tview'].find(a => x.hasAttribute(a)), v: x.getAttribute(['data-view', 'data-mview', 'data-tview'].find(a => x.hasAttribute(a))), label: x.innerText.trim() })));
    for (const v of views.slice(1)) {
      before = errs.length;
      try {
        await p.click(`#tab-${t} button[${v.attr}="${v.v}"]`, { timeout: 5000 });
        await p.waitForTimeout(TAB_SETTLE_MS);
        await inspect(`${t}/${v.v}`, before, `#tab-${t}`);
      } catch (e) { console.log(`${(t + '/' + v.v).padEnd(24)} could not open: ${e.message.split('\n')[0]}`); problems++; }
    }
    if (views.length > 1) await p.click(`#tab-${t} button[${views[0].attr}="${views[0].v}"]`).catch(() => {}); // leave the tab as found
  }

  if (SMOKE_DEEP) {
    await p.click('.tab-btn[data-tab="lookup"]').catch(() => {});
    for (const q of LOOKUP_QUERIES) {
      const before = errs.length;
      try {
        await p.fill('#ticker-input', q, { timeout: 5000 });
        await p.click('#ticker-submit', { timeout: 5000 });
      } catch (e) { console.log(`lookup "${q}" could not search: ${e.message.split('\n')[0]}`); problems++; continue; }
      await p.waitForTimeout(LOOKUP_SETTLE_MS);
      const empty = await p.$eval('#lookup-result', e => e.innerText.trim().length < 20).catch(() => true);
      if (empty) { console.log(`lookup "${q}" rendered nothing`); problems++; }
      await inspect(`lookup:${q}`, before, '#tab-lookup');
    }
  }

  // Text that runs off the side of the screen, as "word" (px past the edge).
  const cutOff = () => p.evaluate(() => {
    const out = [];
    const wanted = e => { for (let a = e; a && a !== document.body; a = a.parentElement) {
      const c = getComputedStyle(a); if (/(auto|scroll)/.test(c.overflowX) || c.textOverflow === 'ellipsis') return true; } return false; };
    for (const e of document.querySelectorAll('body *')) {
      const nodes = [...e.childNodes].filter(n => n.nodeType === 3 && n.textContent.trim());
      const text = nodes.map(n => n.textContent).join('').trim();
      if (!text || !e.getClientRects().length || getComputedStyle(e).visibility === 'hidden' || e.getBoundingClientRect().width <= 1) continue;
      // The text itself, not its box: a narrow box can hold a long unwrapped line.
      const past = Math.round(Math.max(...nodes.map(n => { const r = document.createRange(); r.selectNodeContents(n);
        const b = r.getBoundingClientRect(); return b.width ? Math.max(b.right - innerWidth, -b.left) : 0; })));
      if (past > 2 && !wanted(e)) out.push(`"${text.slice(0, 20)}" ${past}px`);
    }
    return out;
  });
  const narrowCheck = async (label) => {
    await p.waitForTimeout(TAB_SETTLE_MS);
    const cut = await cutOff();
    if (!cut.length) return;
    const name = `${label}@${NARROW.width}`, file = name.replace(/[^a-z0-9]+/gi, '_') + '.png';
    const flag = `off the screen: ${cut.length} (${cut.slice(0, 4).join(', ')})`;
    problems++; console.log(`${name.padEnd(24)} ${flag}`);
    await p.screenshot({ path: `${OUT_DIR}/${file}` });
    sheet.push({ name, file, flags: [flag], small: [], unnamed: [] });
  };
  await p.setViewportSize(NARROW);
  for (const t of await p.$$eval('.tab-btn', bs => bs.map(x => x.dataset.tab))) {
    if (await p.$(`.legacy-btn[data-tab="${t}"]`)) await p.click('#legacy-tab');
    await p.click(`.tab-btn[data-tab="${t}"]`);
    const views = SMOKE_DEEP ? await p.$$eval(`#tab-${t} ${VIEW_SELECTOR}`, bs => bs.filter(x => x.getBoundingClientRect().width > 0)
      .map(x => { const a = ['data-view', 'data-mview', 'data-tview'].find(k => x.hasAttribute(k)); return `button[${a}="${x.getAttribute(a)}"]`; })) : [];
    for (const view of views.length ? views : [null]) {
      const label = `${t}${view ? '/' + view.split('"')[1] : ''}`;
      if (view) {
        try { await p.click(`#tab-${t} ${view}`, { timeout: 5000 }); }
        catch (e) { console.log(`${label}@${NARROW.width} could not open: ${e.message.split('\n')[0]}`); problems++; continue; }
      }
      await narrowCheck(label);
    }
    if (views.length > 1) await p.click(`#tab-${t} ${views[0]}`).catch(() => {});
  }

  if (SMOKE_DEEP) {
    await p.click('.tab-btn[data-tab="lookup"]').catch(() => {});
    for (const q of LOOKUP_QUERIES) {
      try { await p.fill('#ticker-input', q, { timeout: 5000 }); await p.click('#ticker-submit', { timeout: 5000 }); }
      catch (e) { console.log(`lookup "${q}"@${NARROW.width} could not search: ${e.message.split('\n')[0]}`); problems++; continue; }
      await p.waitForTimeout(LOOKUP_SETTLE_MS);
      await narrowCheck(`lookup:${q}`);
    }
  }

  errs.forEach(e => console.log('console: ' + e));
  [...bad].forEach(e => console.log('request: ' + e));
  problems += errs.length + (REQUESTS_FAIL ? bad.size : 0);

  // Contact sheet: every screenshot with its flags, so a person can eyeball the whole app at once.
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
  fs.writeFileSync(`${OUT_DIR}/index.html`, `<!doctype html><meta charset=utf-8><title>PWA smoke</title>
<style>body{font:14px system-ui;margin:20px;background:#0f172a;color:#e2e8f0}.g{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:14px}
.c{background:#1e293b;border-radius:10px;padding:10px}.c img{width:100%;border-radius:6px}.bad{color:#f87171}.ok{color:#4ade80}.w{color:#fbbf24}ul{margin:4px 0;padding-left:18px;font-size:12px}</style>
<h2>${esc(url)} · release ${esc(rel.current || '?')} · ${new Date().toISOString().slice(0, 16)}Z · ${problems ? `<span class=bad>${problems} problem(s)</span>` : '<span class=ok>all clear</span>'}</h2>
<div class=g>${sheet.map(s => `<div class=c><b>${esc(s.name)}</b> ${s.flags.length ? '<span class=bad>✗</span>' : '<span class=ok>✓</span>'}
<a href="${esc(s.file)}"><img src="${esc(s.file)}" loading=lazy></a>${s.flags.length ? `<ul class=bad>${s.flags.map(f => `<li>${esc(f)}</li>`).join('')}</ul>` : ''}
${s.small.length ? `<details><summary class=w>${s.small.length} small tap target(s)</summary><ul>${s.small.map(x => `<li>${esc(x)}</li>`).join('')}</ul></details>` : ''}
${s.unnamed.length ? `<details><summary class=w>${s.unnamed.length} unlabeled button(s)</summary><ul>${s.unnamed.map(x => `<li>${esc(x)}</li>`).join('')}</ul></details>` : ''}</div>`).join('')}</div>`);

  console.log(`screenshots + contact sheet in ${OUT_DIR}/index.html${warnings ? `\n${warnings} accessibility warning(s) (not failures; see index.html)` : ''}\n${problems ? problems + ' problem(s)' : 'all clear'}`);
  await b.close();
  process.exit(problems ? 1 : 0);
})();
