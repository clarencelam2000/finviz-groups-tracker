#!/usr/bin/env node
// QUICK-TESTS all-stocks side. Runs the app's OWN trigger and trade code, lifted word for word from docs/index.html, on bars read
// from stdin: one JSON line per stock { t, d, o, h, l, c, v }, SPY first. Prints { years: { "1": {...} } }. Called by quick_tests.py.
// Usage: node scripts/quick_tests.js YEARS [INDEX_HTML] < bars.jsonl
'use strict';
const fs = require('fs'), path = require('path');
const years = +process.argv[2], html = fs.readFileSync(process.argv[3] || path.join(__dirname, '..', 'docs', 'index.html'), 'utf8');
if (!(years > 0)) { console.error('quick_tests: YEARS missing'); process.exit(1); }
// A missing marker means the app was refactored: stop rather than test other rules.
const grab = (start, end) => {
  const i = html.indexOf(start), j = i < 0 ? -1 : html.indexOf(end, i + start.length);
  if (j < 0) { console.error(`quick_tests: marker not found in index.html: ${start}`); process.exit(1); }
  return html.slice(i, j);
};
const fn = name => { const s = grab(`    function ${name}(`, '\n    }\n'); return `${s}\n    }\n`; };
const line = start => grab(start, '\n');
const src = [line('    const SETUP_EMA_MIN_BARS = '), line('    const RS_LINE_MIN_SESSIONS = '), line('    const RS_LINE_EMA = '), line('    const RSI_PERIOD = '),
  ...['_setupEmaSeries', '_wilderAtrSeries', '_barsHLC', 'rsiSeries', 'macdSeries', 'rsLineSeries', 'rsLineEma'].map(fn),
  grab('    // ── QUICK-TESTS core', '    // ── end QUICK-TESTS core')].join('\n');
const Q = new Function(`${src}\nreturn { QT_SESSIONS, qtRead, qtTrades, qtSum };`)();

const out = { day: {}, pdl: {} };
let spy = null, stocks = 0, buf = '', first = null, last = null;
function one(text) {
  const b = JSON.parse(text);
  if (b.t === 'SPY') { spy = b; const k = Math.max(0, b.d.length - Q.QT_SESSIONS * years); first = b.d[k]; last = b.d[b.d.length - 1]; return; }
  if (!spy) throw new Error('SPY must come first');
  // The same calendar window for every stock.
  const x = Q.qtRead(b, spy), from = b.d.findIndex(d => d >= first);
  if (from < 0) return;
  stocks++;
  for (const stop of ['day', 'pdl']) for (const [k, ts] of Object.entries(Q.qtTrades(x, from, stop))) {
    const s = Q.qtSum(ts), o = out[stop][k] || (out[stop][k] = [0, 0, 0, 0, 0]);
    s.forEach((v, i) => { o[i] += v; });
  }
}
process.stdin.setEncoding('utf8');
process.stdin.on('data', c => { buf += c; let i; while ((i = buf.indexOf('\n')) >= 0) { if (i) one(buf.slice(0, i)); buf = buf.slice(i + 1); } });
process.stdin.on('end', () => {
  if (buf.trim()) one(buf);
  for (const o of Object.values(out)) for (const v of Object.values(o)) { v[2] = Math.round(v[2] * 100) / 100; v[4] = Math.round(v[4] * 100) / 100; }
  console.log(JSON.stringify({ years: { [years]: { from: first, to: last, stocks, ...out } } }));
});
