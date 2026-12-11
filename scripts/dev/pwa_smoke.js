// PWA smoke check (DEV-SMOKE, 2026-12-11): opens the app on a phone viewport, skips the
// first-visit intro, clicks every tab, and reports per tab: text length, console errors,
// "NaN"/"undefined"/"Invalid Date" in the text, horizontal overflow, failed/4xx requests.
// Saves one screenshot per tab to OUT_DIR. Exits 1 if anything looks wrong.
//
//   node scripts/dev/pwa_smoke.js                         # live app (what's deployed)
//   node scripts/dev/pwa_smoke.js http://127.0.0.1:8000/  # unmerged code: python3 -m http.server 8000 --directory docs
//
// Uses Node's pre-installed Playwright (cloud: require('playwright') works anywhere;
// locally: npm i -g playwright). Constants:
const DEFAULT_URL = 'https://clarencelam2000.github.io/finviz-groups-tracker/';
const DEVICE = 'iPhone 13';          // Playwright device preset; the owner uses the app on a phone
const TAB_SETTLE_MS = 1500;          // wait after each tab click before reading the page
const OUT_DIR = process.env.OUT_DIR || '/tmp/pwa_smoke';
const BAD_TEXT = /NaN|undefined|Invalid Date/;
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
  const errs = [], bad = new Set();
  let problems = 0;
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
  for (const t of await p.$$eval('.tab-btn', bs => bs.map(x => x.dataset.tab))) {
    const before = errs.length;
    await p.click(`.tab-btn[data-tab="${t}"]`);
    await p.waitForTimeout(TAB_SETTLE_MS);
    const txt = (await p.innerText('body')).replace(/\s+/g, ' ');
    const hit = txt.match(new RegExp('.{0,40}(' + BAD_TEXT.source + ').{0,20}'));
    const overflow = await p.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    const flags = [errs.length > before && `${errs.length - before} console errors`, hit && `text: "${hit[0]}"`,
                   overflow > 2 && `overflows ${overflow}px`].filter(Boolean);
    problems += flags.length;
    console.log(`${t.padEnd(12)} ${String(txt.length).padStart(6)} chars  ${flags.join('; ') || 'ok'}`);
    await p.screenshot({ path: `${OUT_DIR}/${t}.png` });
  }
  errs.forEach(e => console.log('console: ' + e));
  [...bad].forEach(e => console.log('request: ' + e));
  problems += errs.length + (REQUESTS_FAIL ? bad.size : 0);
  console.log(`screenshots in ${OUT_DIR}\n${problems ? problems + ' problem(s)' : 'all clear'}`);
  await b.close();
  process.exit(problems ? 1 : 0);
})();
