#!/usr/bin/env node
// SCAN-ALERTS nightly evaluator (planning/scan-alerts.md).
//
// After the theme radar run commits data/themes/radar_recent.json, this script:
//   1. GETs the alerting saved Leaders scans from the finviz-positions worker (/scans/defs,
//      service token POSITIONS_INGEST_TOKEN),
//   2. evaluates each one on the fresh radar file with the PWA's OWN screen code, extracted
//      verbatim from docs/index.html (same grabs as tests/test_pwa_screen.py — one copy, no port),
//   3. POSTs {radar_date, coverage, results:[{user_id, id, scr_key, syms, carry}]} to
//      /scans/results. The worker diffs against its stored match set, stores the new one with a
//      compare-and-set, and sends one combined push. A rerun is harmless (server date guard).
//
// `syms`  = radar keys (Yahoo form, e.g. BRK-B) the scan matches today.
// `carry` = names in the server's last_syms that are missing from today's radar file, so a name
//           that failed to load for a day doesn't come back as "new" tomorrow.
//
// Usage: node scripts/scan_alerts.js [--radar PATH] [--index PATH] [--gap PATH] [--growth PATH] [--defs FILE] [--dry-run]
// Env:   POSITIONS_API (default below), POSITIONS_INGEST_TOKEN (needed unless --defs + --dry-run).
// Logs counts only; never scan names (private) or the token.
'use strict';

const fs = require('fs');
const path = require('path');

// DEFAULT_POSITIONS_API: the finviz-positions worker (same host the PWA's POSITIONS_API uses).
// Overridden by the POSITIONS_API env var (the workflow passes the POSITIONS_WORKER_URL secret).
const DEFAULT_POSITIONS_API = 'https://finviz-positions.salmonbaby8.workers.dev';
// REQUEST_TIMEOUT_MS: per-request timeout for the two worker calls. The worker answers in well
// under a second; 30 s only guards against a hung connection holding the job.
const REQUEST_TIMEOUT_MS = 30000;

const ROOT = path.resolve(__dirname, '..');

function fail(msg) {
  console.error(`scan_alerts: ${msg}`);
  process.exit(1);
}

function parseArgs(argv) {
  const a = { radar: path.join(ROOT, 'data/themes/radar_recent.json'), index: path.join(ROOT, 'docs/index.html'), gap: path.join(ROOT, 'data/themes/gap_checks.json'), growth: path.join(ROOT, 'data/themes/growth_list.json'), defs: null, dryRun: false };
  for (let i = 0; i < argv.length; i++) {
    const k = argv[i];
    if (k === '--dry-run') a.dryRun = true;
    else if (k === '--radar' || k === '--index' || k === '--gap' || k === '--growth' || k === '--defs') {
      if (i + 1 >= argv.length) fail(`${k} needs a value`);
      a[k.slice(2)] = argv[++i];
    } else fail(`unknown argument ${k}`);
  }
  return a;
}

// The PWA's screen code, extracted by exact marker strings. A missing marker means the PWA was
// refactored: fail loudly rather than evaluate with the wrong rules.
function loadScreenCode(indexPath) {
  let s;
  try { s = fs.readFileSync(indexPath, 'utf8'); } catch (e) { fail(`cannot read ${indexPath}`); }
  const grab = (start, end) => {
    const i = s.indexOf(start);
    if (i < 0) fail(`marker not found in index.html: ${JSON.stringify(start)}`);
    const j = s.indexOf(end, i + start.length);
    if (j < 0) fail(`end marker not found in index.html: ${JSON.stringify(end)}`);
    return s.slice(i, j);
  };
  const line = start => grab(start, '\n');
  const src = [
    line('    const LEADERS_MIN_NAMES = '),
    line('    const RS_LINE_MIN_SCHEMA = '),
    grab('    const NYSE_HOLIDAYS = new Set([', '    // Days strictly after the data date'),
    grab('    const TT_CRITERIA = ', '    const LEADERS_TT_CHOICES'),
    grab('    function radarName(', '    // "How the theme unfolds"'),
    line('    const LH_WON_HALF = '),
    line('    function leaderHealthComeback('),
    line('    const LH_FLAGS_MIN = '),
    line('    function leaderFlagsWait('),
    line('    const STACK_EDGE_BOXES = '),
    line('    function stackBest('),
    line('    function stackTested('),
    line('    function _leKey('),
    line('    const GR_SCHEMA = '),
    line('    function growthData('),
    grab('    function growthAttach(', '    function growthItemFor('),
    grab('    // ── SCREEN core', '    // ── end SCREEN core'),
    grab('    function leaderPass(', '    function loadLeadersPrefs('),
    line('    function leaderScrKey(scr) {'),
    // GAP-SURFACES: tonight's gap names, worked out by the same code as Today's card.
    grab('    const GAP_CHECKS_TESTED = {', '    let _gapChecksLoading'),
    line('    function stackData('),
    line('    function stackItem('),
    line('    const GAP_TODAY_MIN = '),
    grab('    function gapTonight(', '    // " · opens over'),
  ].join('\n');
  try {
    // eslint-disable-next-line no-new-func
    return new Function(`${src}\nreturn { radarName, leaderPass, normalizeLeaderScr, leaderEffectiveScreen, leaderAnyOn, leaderScrKey, leaderTestedMissing, gapAttach, growthAttach };`)();
  } catch (e) {
    fail(`extracted screen code did not load: ${e.message}`);
  }
}

// Pure: evaluate the defs on one radar file → the /scans/results body.
function evaluate(code, data, defs) {
  const dates = (data && data.dates) || [];
  const names = (data && data.names) || {};
  const cov = (data && data.coverage) || {};
  const coverage = cov.symbols ? cov.priced / cov.symbols : 0;
  const keys = Object.keys(names);
  // A tested list that didn't build tonight isn't an empty list: skip its scans, so the server keeps last night's names.
  // Same for market cap and VARS days: a column blank for every stock is a failed build, not "nobody passes".
  const fields = (data && data.name_fields) || [];
  const blank = ['mc', 'vd'].filter(k => fields.includes(k) && keys.length && keys.every(s => names[s][fields.indexOf(k)] == null));
  const skipped = d => { const scr = code.normalizeLeaderScr(d.scr); return code.leaderTestedMissing(scr, data).length > 0 || blank.some(k => scr.rr && scr.rr[k]); };
  defs.filter(skipped).forEach(d => console.log(`scan_alerts:   scan ${d.id}: skipped, something it filters by didn't build tonight`));
  const results = defs.filter(d => !skipped(d)).map(d => {
    const scr = code.normalizeLeaderScr(d.scr);
    const eff = code.leaderEffectiveScreen(scr, data);
    const syms = !code.leaderAnyOn(eff) ? [] : keys.filter(sym => {
      const f = code.radarName(data, sym);
      return f && code.leaderPass(f, eff);
    });
    const last = Array.isArray(d.last_syms) ? d.last_syms : [];
    const carry = last.filter(t => !Object.prototype.hasOwnProperty.call(names, t));
    return { user_id: d.user_id, id: d.id, scr_key: d.scr_key, syms, carry };
  });
  return { radar_date: dates.length ? dates[dates.length - 1] : null, coverage, results };
}

async function call(api, token, method, route, body) {
  const ctrl = new AbortController();
  const t = setTimeout(() => ctrl.abort(), REQUEST_TIMEOUT_MS);
  let resp;
  try {
    resp = await fetch(`${api}${route}`, {
      method,
      headers: { Authorization: `Bearer ${token}`, ...(body ? { 'Content-Type': 'application/json' } : {}) },
      body: body ? JSON.stringify(body) : undefined,
      signal: ctrl.signal,
    });
  } catch (e) {
    fail(`${method} ${route} failed: ${e.name === 'AbortError' ? 'timeout' : e.message}`);
  } finally {
    clearTimeout(t);
  }
  if (!resp.ok) fail(`${method} ${route} returned HTTP ${resp.status}`);
  try { return await resp.json(); } catch (e) { fail(`${method} ${route} returned non-JSON`); }
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  const api = (process.env.POSITIONS_API || DEFAULT_POSITIONS_API).replace(/\/+$/, '');
  const token = process.env.POSITIONS_INGEST_TOKEN || '';
  if (!token && !(args.defs && args.dryRun)) fail('POSITIONS_INGEST_TOKEN is not set');

  const code = loadScreenCode(args.index);

  let data;
  try { data = JSON.parse(fs.readFileSync(args.radar, 'utf8')); } catch (e) { fail(`cannot read radar file ${args.radar}`); }

  // The gap trade's checks (scripts/gap_checks.py, the step before this one). Missing or from another evening: its scans are skipped, like any list that didn't build.
  try { code.gapAttach(data, JSON.parse(fs.readFileSync(args.gap, 'utf8'))); } catch (e) { console.log('scan_alerts: no gap checks tonight'); }
  // SCREEN-GROWTH: tonight's sales growers (scripts/growth_list.py), same treatment.
  try { code.growthAttach(data, JSON.parse(fs.readFileSync(args.growth, 'utf8'))); } catch (e) { console.log('scan_alerts: no sales growers tonight'); }

  let defs;
  if (args.defs) {
    try { defs = JSON.parse(fs.readFileSync(args.defs, 'utf8')); } catch (e) { fail(`cannot read defs file ${args.defs}`); }
  } else {
    defs = await call(api, token, 'GET', '/scans/defs');
  }
  const scans = (defs && Array.isArray(defs.scans)) ? defs.scans : [];
  if (!scans.length) {
    console.log('scan_alerts: no alerting scans, nothing to do');
    return;
  }

  const body = evaluate(code, data, scans);
  if (!body.radar_date) fail('radar file has no dates');
  console.log(`scan_alerts: radar ${body.radar_date}, coverage ${(body.coverage * 100).toFixed(1)}%, ${scans.length} scan(s)`);
  body.results.forEach(r => console.log(`scan_alerts:   scan ${r.id}: ${r.syms.length} match, ${r.carry.length} carried`));

  if (args.dryRun) {
    console.log(JSON.stringify(body));
    return;
  }
  const res = await call(api, token, 'POST', '/scans/results', body);
  const counts = Object.entries(res || {}).filter(([, v]) => typeof v === 'number').map(([k, v]) => `${k} ${v}`).join(', ');
  console.log(`scan_alerts: server: ${counts || 'ok'}`);
}

if (require.main === module) main();

module.exports = { evaluate, loadScreenCode };
