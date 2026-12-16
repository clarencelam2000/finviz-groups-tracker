/**
 * Finviz Ticker Lookup — Cloudflare Worker (TICKER-1 / Phase 2).
 *
 * GET /lookup?t=AAPL → company profile + Finviz sector/industry classification.
 *   - KV cache (30d TTL) keyed by uppercased symbol.
 *   - On miss, calls FMP `stable/profile` (see knowledge/fmp-api-findings.md:
 *     the plan's legacy /api/v3/profile/ endpoint is dead for new free keys).
 * GET /bars?t=AAPL → 1y of daily OHLCV from Yahoo (edge-cached 15 min) for Lookup's setup card,
 *   splits Yahoo left unadjusted applied (`splits` lists them; SPLIT-ADJ).
 * GET /health → liveness + KV ping.
 * OPTIONS    → CORS preflight.
 *
 * All errors return HTTP 200 with {error: "..."} so front-ends distinguish error
 * types without catching HTTP status codes.
 */
import { lookupTaxonomy, lookupSector, lookupEtf } from './taxonomy.js';

const FMP_PROFILE_URL = 'https://financialmodelingprep.com/stable/profile';
const DEFAULT_TTL_SECONDS = 2592000; // 30 days
const FMP_TIMEOUT_MS = 5000;

const CORS_HEADERS = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Methods': 'GET, OPTIONS',
  'Access-Control-Allow-Headers': 'Content-Type',
};

function jsonResponse(obj, status = 200) {
  return new Response(JSON.stringify(obj), {
    status,
    headers: { 'Content-Type': 'application/json', ...CORS_HEADERS },
  });
}

function log(fields) {
  try {
    console.log(JSON.stringify({ ts: new Date().toISOString(), ...fields }));
  } catch (_) {
    // logging must never break a request
  }
}

export async function handleRequest(request, env) {
  const url = new URL(request.url);

  if (request.method === 'OPTIONS') {
    return new Response(null, { status: 204, headers: CORS_HEADERS });
  }
  if (url.pathname === '/health') {
    return handleHealth(env);
  }
  if (url.pathname === '/lookup') {
    return handleLookup(url, env);
  }
  if (url.pathname === '/bars') {
    return handleBars(url, request);
  }
  if (url.pathname === '/stats') {
    return handleStats(env);
  }
  if (url.pathname === '/cache' && request.method === 'DELETE') {
    return handleCacheBust(url, env);
  }
  return jsonResponse({ error: 'not_found' }, 404);
}

async function handleHealth(env) {
  let kvOk = false;
  try {
    await env.LOOKUP_CACHE.get('__health_ping__');
    kvOk = true;
  } catch (_) {
    kvOk = false;
  }
  return jsonResponse({ status: 'ok', timestamp: new Date().toISOString(), kv_ok: kvOk });
}

async function handleLookup(url, env) {
  const start = Date.now();
  const symbol = (url.searchParams.get('t') || '').trim().toUpperCase();
  if (!symbol) {
    return jsonResponse({ error: 'missing_symbol' });
  }

  let cacheHit = false;
  let fmpCalled = false;
  let response;

  try {
    const cached = await env.LOOKUP_CACHE.get(symbol);
    if (cached) {
      cacheHit = true;
      response = JSON.parse(cached);
    } else {
      fmpCalled = true;
      const result = await fetchProfile(symbol, env);
      if (result.error) {
        response = { error: result.error };
        // don't cache transient/lookup errors
      } else {
        response = result.data;
        const ttl = parseInt(env.CACHE_TTL_SECONDS, 10) || DEFAULT_TTL_SECONDS;
        await env.LOOKUP_CACHE.put(symbol, JSON.stringify(response), { expirationTtl: ttl });
        await incrementFmpCallCount(env);
      }
    }
  } catch (e) {
    response = { error: 'internal_error' };
    log({ symbol, level: 'error', message: String(e && e.message ? e.message : e) });
  }

  log({
    symbol,
    cache_hit: cacheHit,
    fmp_called: fmpCalled,
    error: (response && response.error) || null,
    latency_ms: Date.now() - start,
  });
  return jsonResponse(response);
}

/**
 * Fetch + normalize an FMP `stable/profile` record into our response schema.
 * Returns {data} on success or {error} on any failure.
 */
async function fetchProfile(symbol, env) {
  const apiKey = env.FMP_API_KEY;
  if (!apiKey) {
    log({ symbol, level: 'error', message: 'FMP_API_KEY not configured' });
    return { error: 'internal_error' };
  }

  const apiUrl =
    `${FMP_PROFILE_URL}?symbol=${encodeURIComponent(symbol)}&apikey=${encodeURIComponent(apiKey)}`;

  let resp;
  try {
    resp = await fetch(apiUrl, { signal: AbortSignal.timeout(FMP_TIMEOUT_MS) });
  } catch (e) {
    log({ symbol, level: 'error', message: `FMP fetch failed: ${e && e.name}` });
    return { error: 'fmp_timeout' };
  }

  if (resp.status === 429) {
    console.error(`FMP rate limited (429) for ${symbol}`);
    return { error: 'rate_limited' };
  }
  if (resp.status >= 500) {
    console.error(`FMP ${resp.status} for ${symbol}`);
    return { error: 'fmp_unavailable' };
  }
  if (!resp.ok) {
    console.error(`FMP ${resp.status} for ${symbol}`);
    return { error: 'fmp_unavailable' };
  }

  let payload;
  try {
    payload = await resp.json();
  } catch (e) {
    console.error(`FMP returned non-JSON for ${symbol}`);
    return { error: 'internal_error' };
  }

  if (!Array.isArray(payload) || payload.length === 0) {
    return { error: 'ticker_not_found' };
  }

  const p = payload[0];
  const tax = lookupTaxonomy(p.industry);
  const finvizSector = tax.finviz_sector || lookupSector(p.sector);

  const rawCap = typeof p.marketCap === 'number' ? p.marketCap : Number(p.marketCap);
  const marketCapB = Number.isFinite(rawCap) ? rawCap / 1e9 : null;

  // ETF override layer: curated group assignments take precedence over FMP taxonomy.
  // Only applied when FMP signals isEtf; non-ETF path is unchanged.
  let resolvedIndustry = tax.finviz_industry;
  let resolvedSector = finvizSector;
  let classificationSource = 'fmp_taxonomy';
  let etfKind = null;

  if (Boolean(p.isEtf)) {
    const ov = lookupEtf(symbol);
    if (ov) {
      resolvedIndustry = ov.finviz_industry;   // blank for sector/diversified kinds
      resolvedSector = ov.finviz_sector;        // blank for diversified kind
      classificationSource = 'etf_override';
      etfKind = ov.kind;
    }
  }

  return {
    data: {
      symbol: p.symbol || symbol,
      company_name: p.companyName || '',
      description: p.description || '',
      image: p.image || '',
      exchange: p.exchange || '',
      country: p.country || '',
      market_cap_b: marketCapB,
      ceo: p.ceo || '',
      website: p.website || '',
      fmp_sector: p.sector || '',
      fmp_industry: p.industry || '',
      finviz_sector: resolvedSector,
      finviz_industry: resolvedIndustry,
      industry_confidence: etfKind ? null : tax.confidence,
      classification_source: classificationSource,
      etf_kind: etfKind,
      is_etf: Boolean(p.isEtf),
      is_adr: Boolean(p.isAdr),
      is_fund: Boolean(p.isFund),
      cached_at: new Date().toISOString(),
      error: null,
    },
  };
}

/** Increment today's FMP API call counter in KV (best-effort; never throws). */
async function incrementFmpCallCount(env) {
  try {
    const day = new Date().toISOString().slice(0, 10);
    const key = `fmp_calls_${day}`;
    const prev = parseInt((await env.LOOKUP_CACHE.get(key)) || '0', 10);
    await env.LOOKUP_CACHE.put(key, String(prev + 1), { expirationTtl: 86400 * 7 });
  } catch (_) {
    // counter failure must never fail a lookup request
  }
}

async function handleStats(env) {
  const day = new Date().toISOString().slice(0, 10);
  const key = `fmp_calls_${day}`;
  const fmpCallsToday = parseInt((await env.LOOKUP_CACHE.get(key)) || '0', 10);
  return jsonResponse({ date: day, fmp_calls_today: fmpCallsToday });
}

async function handleCacheBust(url, env) {
  const sym = (url.searchParams.get('t') || '').trim().toUpperCase();
  if (!sym) {
    return jsonResponse({ error: 'missing_symbol' });
  }
  await env.LOOKUP_CACHE.delete(sym);
  return jsonResponse({ deleted: sym });
}

// ── GET /bars?t=NVDA (LOOKUP-SETUP, 2026-12-14) ─────────────────────────────
// One year of daily OHLCV from Yahoo's public chart endpoint (no key), so the PWA's
// Lookup tab can show any ticker's own setup (MA distances, ATR extension, RS vs SPY).
// Yahoo sends no CORS header, so the browser can't call it directly. All math is done
// client-side (docs/index.html computeStockSetup); this only proxies and normalizes.
// Cached in the edge Cache API (not KV: KV's free plan allows 1,000 writes/day).
// BARS_CACHE_SECONDS — how long one ticker's bars are reused. 900 = 15 min: fresh enough
// for an intraday glance, cheap on Yahoo. BARS_RANGE — 1y covers the 200-day MA and the
// 52-week high. BARS_TIMEOUT_MS — Yahoo fetch timeout.
export const YAHOO_CHART_URL = 'https://query1.finance.yahoo.com/v8/finance/chart/';
export const BARS_RANGE = '1y';
export const BARS_CACHE_SECONDS = 900;
const BARS_TIMEOUT_MS = 6000;
const BARS_SYMBOL_RE = /^[A-Z0-9][A-Z0-9.\-]{0,9}$/;

// SPLIT-ADJ (2026-12-15): Yahoo sometimes leaves a split unadjusted (EMBJ 4:1 on 2026-11-16
// read $78.73 → $18.90; SPWR 1:35 read $0.097 → $4.19) but still lists it when asked
// (&events=split). splitAdjustChart applies each listed split whose bars are still on two
// bases: r = first open on/after the split ÷ last close before it; applied when
// |ln(r·factor)| < SPLIT_MATCH_MARGIN·|ln r| (clearly nearer the split ratio than no change).
// Prices before the split ÷ factor, volume × factor. Splits moving the price < SPLIT_MIN_FACTOR
// (stock dividends) are skipped. Same rule and constants as scripts/yahoo_splits.py (parity
// tested on shared fixtures, tests/fixtures/yahoo_splits/). Bad-data jumps with no listed
// split are cut client-side (docs/index.html barsAfterBreak).
export const SPLIT_MATCH_MARGIN = 0.5;
export const SPLIT_MIN_FACTOR = 1.2;

function localDate(ts, off) { return new Date((ts + off) * 1000).toISOString().slice(0, 10); }

// PURE. → { payload, splits: [{ d, ratio }] }; payload is a modified copy only when a split
// was applied, else the input. Malformed input comes back untouched with splits [].
export function splitAdjustChart(payload) {
  let res;
  try { res = payload.chart.result[0]; } catch (_) { return { payload, splits: [] }; }
  const evs = (res && res.events && res.events.splits) || {};
  const q = (res && res.indicators && res.indicators.quote && res.indicators.quote[0]) || {};
  const ts = (res && res.timestamp) || [];
  const close = q.close || [];
  if (!ts.length || close.length !== ts.length) return { payload, splits: [] };
  const off = Number((res.meta && res.meta.gmtoffset) || 0);
  const dates = ts.map(t => localDate(t, off));
  const open = q.open || [];
  const todo = [];
  const events = Object.values(evs).filter(e => e && isFinite(Number(e.date))).map(e => ({
    d: localDate(Number(e.date), off), n: Number(e.numerator), den: Number(e.denominator),
    ratio: e.splitRatio || `${e.numerator}:${e.denominator}`,
  })).filter(e => e.n > 0 && e.den > 0 && e.n !== e.den && isFinite(e.n / e.den)).sort((a, b) => (a.d < b.d ? -1 : 1));
  for (const e of events) {
    const f = e.n / e.den;
    if (Math.max(f, 1 / f) < SPLIT_MIN_FACTOR) continue;
    const i = dates.findIndex(d => d >= e.d);
    if (i <= 0) continue;
    let before = null;
    for (let k = i - 1; k >= 0; k--) if (close[k] != null) { before = close[k]; break; }
    let k = i;
    while (k < close.length && close[k] == null) k++;
    if (before == null || k >= close.length) continue;
    const after = open[k] != null ? open[k] : close[k];
    if (!(before > 0) || !(after > 0)) continue;
    const r = after / before;
    if (Math.abs(Math.log(r * f)) < SPLIT_MATCH_MARGIN * Math.abs(Math.log(r))) todo.push({ i, f, d: e.d, ratio: e.ratio });
  }
  if (!todo.length) return { payload, splits: [] };
  const out = JSON.parse(JSON.stringify(payload));
  const oq = out.chart.result[0].indicators.quote[0];
  for (const t of todo) {
    for (const key of ['open', 'high', 'low', 'close']) {
      const a = oq[key];
      if (a) for (let k = 0; k < Math.min(t.i, a.length); k++) if (a[k] != null) a[k] = a[k] / t.f;
    }
    const v = oq.volume;
    if (v) for (let k = 0; k < Math.min(t.i, v.length); k++) if (v[k] != null) v[k] = v[k] * t.f;
  }
  return { payload: out, splits: todo.map(t => ({ d: t.d, ratio: t.ratio })) };
}

// PURE. Yahoo chart JSON → { d:[YYYY-MM-DD], o, h, l, c, v } oldest first, exchange-local
// dates (timestamp + gmtoffset), bars with a null close dropped. null on a malformed payload.
// Listed splits Yahoo left unadjusted are applied first (splitAdjustChart) unless
// { adjust: false } says the caller already did.
export function barsFromChart(payload, { adjust = true } = {}) {
  if (adjust) payload = splitAdjustChart(payload).payload;
  let res;
  try { res = payload.chart.result[0]; } catch (_) { return null; }
  if (!res || !Array.isArray(res.timestamp)) return null;
  const q = (res.indicators && res.indicators.quote && res.indicators.quote[0]) || {};
  const off = Number((res.meta && res.meta.gmtoffset) || 0);
  const out = { d: [], o: [], h: [], l: [], c: [], v: [] };
  const lastClose = lastBarClose(res, q, off);
  res.timestamp.forEach((ts, i) => {
    let c = q.close ? q.close[i] : null;
    if ((c === null || c === undefined) && i === res.timestamp.length - 1) c = lastClose;
    if (c === null || c === undefined) return;
    out.d.push(new Date((ts + off) * 1000).toISOString().slice(0, 10));
    out.o.push(q.open ? q.open[i] : null);
    out.h.push(q.high ? q.high[i] : null);
    out.l.push(q.low ? q.low[i] : null);
    out.c.push(c);
    out.v.push(q.volume ? q.volume[i] : null);
  });
  return out.d.length ? out : null;
}

// PURE (BARS-LAST-CLOSE, 2026-12-16). After the close Yahoo can send the day's bar with
// open/high/low/volume filled but close null (SPY on 2026-12-15 at 22:15 ET), so the bar was
// dropped and evening charts ended a day early. meta.regularMarketPrice is that day's last
// trade: use it only for the final bar, only when meta.regularMarketTime falls on the same
// exchange-local date and the bar has a high and low to bound it. Else null (bar dropped).
export function lastBarClose(res, q, off) {
  const ts = res.timestamp, i = ts.length - 1, m = res.meta || {};
  if (i < 0 || !(m.regularMarketPrice > 0) || !m.regularMarketTime) return null;
  const day = t => new Date((t + off) * 1000).toISOString().slice(0, 10);
  if (day(m.regularMarketTime) !== day(ts[i])) return null;
  const h = q.high ? q.high[i] : null, l = q.low ? q.low[i] : null;
  if (!(h > 0) || !(l > 0)) return null;
  const p = m.regularMarketPrice;
  // Tolerance for rounding between the quote and the bar (cents on a 2-dp feed).
  return p <= h * 1.001 && p >= l * 0.999 ? p : null;
}

async function handleBars(url, request) {
  const symbol = (url.searchParams.get('t') || '').trim().toUpperCase();
  if (!BARS_SYMBOL_RE.test(symbol)) return jsonResponse({ error: 'bad_symbol' });
  const cache = typeof caches !== 'undefined' ? caches.default : null;
  const cacheKey = new Request(`${url.origin}/bars?t=${encodeURIComponent(symbol)}`);
  if (cache) {
    try {
      const hit = await cache.match(cacheKey);
      if (hit) return hit;
    } catch (_) { /* cache is best-effort */ }
  }
  const ysym = symbol.replace(/\./g, '-');   // BRK.B → BRK-B (Yahoo's share-class form)
  let resp;
  try {
    resp = await fetch(`${YAHOO_CHART_URL}${encodeURIComponent(ysym)}?range=${BARS_RANGE}&interval=1d&events=split`, {
      headers: { 'User-Agent': 'Mozilla/5.0' },
      signal: AbortSignal.timeout(BARS_TIMEOUT_MS),
    });
  } catch (e) {
    log({ symbol, level: 'error', message: `bars fetch failed: ${e && e.name}` });
    return jsonResponse({ error: 'upstream_timeout' });
  }
  if (resp.status === 404) return jsonResponse({ error: 'ticker_not_found' });
  if (!resp.ok) {
    log({ symbol, level: 'error', message: `bars upstream ${resp.status}` });
    return jsonResponse({ error: resp.status === 429 ? 'rate_limited' : 'upstream_unavailable' });
  }
  let bars, splits = [];
  try {
    const adj = splitAdjustChart(await resp.json());
    splits = adj.splits;   // listed for the PWA's note
    bars = barsFromChart(adj.payload, { adjust: false });
  } catch (_) { bars = null; }
  if (!bars) return jsonResponse({ error: 'no_bars' });
  const out = new Response(JSON.stringify({ symbol, bars, splits, fetched_at: new Date().toISOString() }), {
    status: 200,
    headers: { 'Content-Type': 'application/json', 'Cache-Control': `public, max-age=${BARS_CACHE_SECONDS}`, ...CORS_HEADERS },
  });
  if (cache) {
    try { await cache.put(cacheKey, out.clone()); } catch (_) { /* best-effort */ }
  }
  return out;
}

export default {
  fetch: handleRequest,
};
