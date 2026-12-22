// What's New picture maker (WHATS-NEW-2, 2026-12-22): opens the app on a phone viewport, goes to
// a screen, optionally taps things, and saves one element (or the viewport) as a small .webp in
// docs/whatsnew/. Prints the `shots` JSON line to paste into the entry in docs/releases.json.
//
//   python3 -m http.server 8000 --directory docs &        # unmerged code
//   node scripts/dev/whatsnew_shot.js --name 2026-12-22-breadth --go '#today' --sel '#breadth-card' --cap 'Market breadth on Today'
//
//   --url   app to open (default http://127.0.0.1:8000/)     --go    hash to open first
//   --click CSS selector to tap (repeatable, in order)       --sel   element to capture (default: the viewport)
//   --eval  JS to run in the page before the picture         --h     crop height in CSS px, from the top
//   --ls    key=value for localStorage before the app loads (repeatable), e.g. fvt_seen_release_v1=2026.12.21.1
//   --name  file name without .webp (start with the date)    --cap   caption shown under it
//
// docs/ is PUBLIC: only capture public market data. Never sign in to Positions for a picture.
const VIEW = { width: 390, height: 844 };  // the owner reads the app on a phone
const SCALE = 2;                           // sharp on a phone; the app shows it at about half size
const QUALITY = [0.82, 0.7, 0.55, 0.4];    // tried in order until the file fits MAX_KB
const MAX_KB = 90;                         // same cap as tests/test_whats_new.py SHOT_MAX_KB
const SETTLE_MS = 2500;                    // wait after opening a screen; SHORT_MS after a tap
const SHORT_MS = 700;

const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const args = { click: [], ls: [] };
for (let i = 2; i < process.argv.length; i += 2) {
  const k = process.argv[i].replace(/^--/, ''), v = process.argv[i + 1];
  if (k === 'click' || k === 'ls') args[k].push(v); else args[k] = v;
}
if (!/^\d{4}-\d{2}-\d{2}-[a-z0-9-]+$/.test(args.name || '') || !args.cap) {
  console.error("need --name YYYY-MM-DD-topic and --cap 'caption'"); process.exit(2);
}
(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: VIEW, deviceScaleFactor: SCALE, isMobile: true, hasTouch: true, serviceWorkers: 'block' });
  await ctx.addInitScript(kv => {
    try { [['fvt_intro_seen_v3', 'true'], ...kv].forEach(([k, v]) => localStorage.setItem(k, v)); } catch (e) {}
  }, args.ls.map(x => [x.slice(0, x.indexOf('=')), x.slice(x.indexOf('=') + 1)]));
  const p = await ctx.newPage();
  await p.goto((args.url || 'http://127.0.0.1:8000/') + (args.go || ''), { waitUntil: 'networkidle', timeout: 60000 });
  await p.waitForTimeout(SETTLE_MS);
  for (const c of args.click) { await p.locator(c).first().click(); await p.waitForTimeout(SHORT_MS); }
  if (args.eval) { await p.evaluate(args.eval); await p.waitForTimeout(SHORT_MS); }
  let clip = { x: 0, y: 0, ...VIEW };
  if (args.sel) {
    const el = p.locator(args.sel).first();
    // Clear of the sticky header and tab bar, which would cover the top of the element.
    await el.evaluate(e => { e.style.scrollMarginTop = '130px'; e.scrollIntoView({ block: 'start' }); });
    await p.waitForTimeout(SHORT_MS);
    clip = await el.boundingBox();
  }
  clip.height = Math.min(clip.height, +args.h || Infinity, VIEW.height - clip.y);
  const png = (await p.screenshot({ clip })).toString('base64');
  const conv = await ctx.newPage();
  let out;
  for (const q of QUALITY) {
    out = await conv.evaluate(async ([src, quality]) => {
      const im = new Image(); im.src = 'data:image/png;base64,' + src; await im.decode();
      const c = document.createElement('canvas'); c.width = im.width; c.height = im.height;
      c.getContext('2d').drawImage(im, 0, 0);
      return { w: im.width, h: im.height, data: c.toDataURL('image/webp', quality).split(',')[1] };
    }, [png, q]);
    if (out.data.length * 0.75 <= MAX_KB * 1024) break;
  }
  await b.close();
  const buf = Buffer.from(out.data, 'base64');
  if (buf.length > MAX_KB * 1024) { console.error(`still ${Math.round(buf.length / 1024)} KB: capture a smaller area (--sel / --h)`); process.exit(1); }
  const dir = path.join(__dirname, '..', '..', 'docs', 'whatsnew');
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(path.join(dir, args.name + '.webp'), buf);
  console.log(JSON.stringify({ src: `whatsnew/${args.name}.webp`, w: out.w, h: out.h, cap: args.cap }) + `   ${Math.round(buf.length / 1024)} KB`);
})().catch(e => { console.error(e.message); process.exit(1); });
