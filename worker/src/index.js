/**
 * Finviz Ticker Lookup — Cloudflare Worker (TICKER-1 / Phase 2).
 *
 * GET /lookup?t=AAPL → company profile + Finviz sector/industry classification.
 *   - KV cache (30d TTL) keyed by uppercased symbol.
 *   - On miss, calls FMP `stable/profile` (see knowledge/fmp-api-findings.md:
 *     the plan's legacy /api/v3/profile/ endpoint is dead for new free keys).
 * GET /bars?t=AAPL&tf=5 → the latest session's 5-minute bars, pre-market included
 * GET /bars?t=AAPL&tf=15 → the last five sessions' 15-minute bars, regular hours (CHART-5D)
 * GET /bars?t=AAPL&tf=60 → the last 21 sessions' hourly bars, regular hours (CHART-HOURLY)
 * GET /bars?t=AAPL&tf=w → 5y of weekly bars (CHART-WEEKLY)
 * GET /bars?t=AAPL → 1y of daily OHLCV from Yahoo (edge-cached 15 min) for Lookup's setup card,
 *   splits Yahoo left unadjusted applied (`splits` lists them; SPLIT-ADJ).
 * GET /ext?t=A,B,...[&path=1] → premarket / live / after-hours reads, with the day's 5-minute path on request (EXT-HOURS, PICKS-LIVE)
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
  if (url.pathname === '/ext') {
    return handleExt(url);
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
// CHART-WEEKLY (2026-12-22): GET /bars?t=X&tf=w → weekly bars built here from WEEK_RANGE of daily
// bars (5y ≈ 261 weeks, enough for a 40-week average on a multi-year view), so the phone downloads
// a tenth of the daily data and splits are fixed by the same rule first.
export const WEEK_RANGE = '5y';
// CHART-TODAY-5M (2026-12-22): GET /bars?t=X&tf=5 → the latest session's 5-minute bars, pre-market
// included. DAY_CACHE_SECONDS: how long one answer is reused; also the most often Yahoo is asked
// for a symbol, per Cloudflare location. The app refreshes an open 1D chart about this often.
export const DAY_CACHE_SECONDS = 60;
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

// Bad-data jumps with no listed split, cut on the DAILY bars before weeks are built: a real
// multi-day move can look like a jump in weeks, and a bad week would mix two price scales.
// Same rule and constants as docs/index.html barsAfterBreak / breakIsReal (test-enforced).
export const PRICE_BREAK_RATIO = 2.5;
export const BREAK_REAL_VOLUME_X = 3;
export const BREAK_VOLUME_LOOKBACK = 20;
export const BREAK_STALE_SHARE = 0.5;
const median = a => { const s = [...a].sort((x, y) => x - y), m = s.length >> 1; return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2; };
function breakIsReal(v, c, i) {
  const lo = Math.max(0, i - BREAK_VOLUME_LOOKBACK), n = i - lo, vols = [], dols = [];
  for (let k = lo; k < i; k++) if (v[k] > 0) { vols.push(v[k]); if (c[k] > 0) dols.push(v[k] * c[k]); }
  if (!vols.length || !dols.length || n - vols.length >= BREAK_STALE_SHARE * n || !(v[i] > 0)) return false;
  return v[i] >= BREAK_REAL_VOLUME_X * median(vols) && v[i] * c[i] >= BREAK_REAL_VOLUME_X * median(dols);
}
export function barsAfterBreak(bars) {
  const c = bars.c;
  for (let i = c.length - 1; i >= 1; i--) {
    const r = c[i] / c[i - 1];
    if (!(c[i] > 0) || !(c[i - 1] > 0) || (r <= PRICE_BREAK_RATIO && r >= 1 / PRICE_BREAK_RATIO) || breakIsReal(bars.v, c, i)) continue;
    if (c.length - i < 2) break;
    return { bars: Object.fromEntries(Object.entries(bars).map(([k, x]) => [k, x.slice(i)])), brk: { d: bars.d[i], from: c[i - 1], to: c[i] } };
  }
  return { bars, brk: null };
}

// PURE. Daily bars → weekly (Mon–Fri), oldest first. Each bar is dated by its LAST session, so a
// holiday week or the week still running shows the day it is read to. Missing values are skipped.
export function weeklyBars(b) {
  const out = { d: [], o: [], h: [], l: [], c: [], v: [] };
  const px = x => (x === null ? null : Number(x.toPrecision(7)));
  let wk = null, k = -1;
  b.d.forEach((d, i) => {
    const t = Date.parse(`${d}T00:00:00Z`), monday = t - ((new Date(t).getUTCDay() + 6) % 7) * 86400000;
    const c = b.c[i], o = b.o[i] ?? c, h = Math.max(b.h[i] ?? c, c), l = Math.min(b.l[i] ?? c, c);
    if (monday !== wk) {
      wk = monday; k++;
      out.d.push(d); out.o.push(o); out.h.push(h); out.l.push(l); out.c.push(c); out.v.push(b.v[i] || 0);
    } else {
      out.d[k] = d; out.h[k] = Math.max(out.h[k], h); out.l[k] = Math.min(out.l[k], l); out.c[k] = c; out.v[k] += b.v[i] || 0;
    }
  });
  for (const key of ['o', 'h', 'l', 'c']) out[key] = out[key].map(px);
  return out;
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

// PURE. Yahoo 1d/5m includePrePost chart → { day, session, prev, npre, bars } or null (no bars yet).
// bars.d = 'YYYY-MM-DD HH:MM' (exchange time, the 5 minutes starting then), oldest first; the first
// `npre` are pre-market. After-hours bars are left out (/ext has that price). Yahoo's extra
// off-grid point (the latest trade) joins the 5 minutes it falls in, and the last regular bar
// ends on the official close once there is one. prev = the prior session's close.
export function dayBars(payload, nowSec) {
  const e = extFromChart(payload, nowSec);
  if (!e) return null;
  const res = payload.chart.result[0], ts = res.timestamp || [], q = (res.indicators.quote || [])[0] || {};
  const { pre, reg } = extWindows({ ...res, timestamp: ts }, nowSec), off = Number(res.meta.gmtoffset || 0);
  const b = { d: [], o: [], h: [], l: [], c: [], v: [] };
  let slot = null, k = -1, npre = 0;
  const px = x => Number(x.toPrecision(7));
  ts.forEach((t, i) => {
    const c = q.close ? q.close[i] : null;
    if (t < pre.start || t >= reg.end || !(c > 0)) return;
    const at = Math.floor(t / 300) * 300, g = key => (q[key] && q[key][i] > 0 ? q[key][i] : c);
    if (at !== slot) {
      slot = at; k++;
      if (at < reg.start) npre++;
      b.d.push(new Date((at + off) * 1000).toISOString().slice(0, 16).replace('T', ' '));
      b.o.push(px(g('open'))); b.h.push(px(Math.max(g('high'), c))); b.l.push(px(Math.min(g('low'), c))); b.c.push(px(c)); b.v.push(q.volume && q.volume[i] > 0 ? q.volume[i] : 0);
    } else {
      b.h[k] = px(Math.max(b.h[k], g('high'), c)); b.l[k] = px(Math.min(b.l[k], g('low'), c)); b.c[k] = px(c); b.v[k] += q.volume && q.volume[i] > 0 ? q.volume[i] : 0;
    }
  });
  if (k < 0) return null;
  if (k >= npre && e.regClose > 0) { b.c[k] = px(e.regClose); b.h[k] = Math.max(b.h[k], b.c[k]); b.l[k] = Math.min(b.l[k], b.c[k]); }
  return { day: e.date, session: e.session, prev: e.prevClose, npre, bars: b };
}

// CHART-5D (2026-12-22): GET /bars?t=X&tf=15 → the last five sessions in 15-minute bars, regular hours.
// PURE. Yahoo 5d/15m chart → { day (newest), session: 'regular' while it trades, else 'post',
// prev (the close before the first session), bars } or null. Yahoo lists each session's hours
// (tradingPeriods, half days included): its extra latest-trade point joins the 15 minutes it falls
// in, one stamped at the close only sets the last bar's close. The newest session ends on the official close.
// FIVE_DAYS — sessions returned. One more is asked for (range=6d): before the open Yahoo may count
// today, still empty, as one of them.
export const FIVE_DAYS = 5;
// CHART-HOURLY (2026-12-28): GET /bars?t=X&tf=60 → the same answer in 1-hour bars (9:30, 10:30 … 15:30, the last one half an hour).
// HOUR_DAYS — sessions returned: a month, about as many candles as the PWA's 6M daily chart. Built from 30-minute bars (kept 60 days): Yahoo's own hourly ones miss 12:30 on half days.
export const HOUR_DAYS = 21;
export function fiveDayBars(payload, nowSec, keep = FIVE_DAYS, step = 900) {   // step = seconds per bar
  let res;
  try { res = payload.chart.result[0]; } catch (_) { return null; }
  const m = (res && res.meta) || {}, q = (res && res.indicators && res.indicators.quote && res.indicators.quote[0]) || {};
  const per = (Array.isArray(m.tradingPeriods) ? m.tradingPeriods.flat() : []).filter(p => p && p.end > p.start), off = Number(m.gmtoffset || 0);
  const b = { d: [], o: [], h: [], l: [], c: [], v: [] }, px = x => Number(x.toPrecision(7));
  let slot = null, k = -1, last = null;
  ((res && res.timestamp) || []).forEach((t, i) => {
    const c = q.close ? q.close[i] : null, p = per.find(x => t >= x.start && t <= x.end);
    if (!p || !(c > 0)) return;
    const g = key => (q[key] && q[key][i] > 0 ? q[key][i] : c), v = q.volume && q.volume[i] > 0 ? q.volume[i] : 0;
    const at = p.start + Math.floor((t - p.start) / step) * step;
    if (t < p.end && at !== slot) {
      slot = at; k++; last = p;
      b.d.push(new Date((at + Number(p.gmtoffset ?? off)) * 1000).toISOString().slice(0, 16).replace('T', ' '));   // each session's own offset: a clock change can fall inside
      b.o.push(px(g('open'))); b.h.push(px(Math.max(g('high'), c))); b.l.push(px(Math.min(g('low'), c))); b.c.push(px(c)); b.v.push(v);
    } else if (last === p) {
      b.h[k] = px(Math.max(b.h[k], g('high'), c)); b.l[k] = px(Math.min(b.l[k], g('low'), c)); b.c[k] = px(c); b.v[k] += v;
    }
  });
  if (k < 0) return null;
  if (m.regularMarketPrice > 0 && m.regularMarketTime >= last.end - 60 && m.regularMarketTime < last.end + 3600) {
    b.c[k] = px(m.regularMarketPrice); b.h[k] = Math.max(b.h[k], b.c[k]); b.l[k] = Math.min(b.l[k], b.c[k]);
  }
  const days = [...new Set(b.d.map(x => x.slice(0, 10)))], from = days.length > keep ? b.d.findIndex(x => x.startsWith(days[days.length - keep])) : 0;
  const prev = from > 0 ? b.c[from - 1] : m.chartPreviousClose > 0 ? m.chartPreviousClose : null;
  return { day: days[days.length - 1], session: nowSec < last.end ? 'regular' : 'post', prev, bars: Object.fromEntries(Object.entries(b).map(([key, a]) => [key, a.slice(from)])) };
}

// LAB-LIVE (2026-12-23): GET /bars?t=X&from=YYYY-MM-DD&to=YYYY-MM-DD → daily bars of a past window, both
// days included, for a past trade's chart on the Lab tab. The answer repeats from / to, so the PWA can tell
// it from an older worker, which ignores them and sends the last year.
// WINDOW_MAX_DAYS — longest window in calendar days (a trade is up to 120 sessions + a year of averages before it).
// WINDOW_CACHE_SECONDS — a window that ended more than WINDOW_SETTLED_DAYS ago no longer changes: kept 7 days.
export const WINDOW_MAX_DAYS = 800;
export const WINDOW_CACHE_SECONDS = 7 * 86400;
const WINDOW_SETTLED_DAYS = 5;
const DAY_MS = 86400000;
// PURE. null = no window asked for, false = a bad one, else { from, to, p1, p2, settled } (p1 / p2 epoch seconds).
export function barsWindow(params, nowMs) {
  const from = params.get('from'), to = params.get('to');
  if (from === null && to === null) return null;
  const ms = d => {
    const t = /^\d{4}-\d{2}-\d{2}$/.test(d || '') ? Date.parse(`${d}T00:00:00Z`) : NaN;
    return t && new Date(t).toISOString().slice(0, 10) === d ? t : NaN;   // 2026-02-31 rolls over: refused
  };
  const a = ms(from), b = ms(to);
  if (!(a < b) || b - a > WINDOW_MAX_DAYS * DAY_MS || a > nowMs) return false;
  return { from, to, p1: a / 1000, p2: b / 1000 + 86400, settled: b < nowMs - WINDOW_SETTLED_DAYS * DAY_MS };
}

// BARS-HOLE (2026-12-23): Yahoo can blank a whole finished session in the DAILY feed (2026-12-22 came
// back all null for nearly every US symbol the next morning) while its intraday feed still has it. The
// blank bar was dropped, so charts skipped a day and the next bar's % change covered two days.
// dailyHoles finds such days, fillDailyHoles rebuilds them from 15-minute bars (volume is approximate:
// Yahoo's intraday volume runs about 0.4–2× the daily figure). Python twin: scripts/yahoo_splits.py.
// HOLE_MAX_AGE_DAYS — how far back (calendar days) a blank day is repaired. 7: the 15-minute request
// covers 6 sessions; older blanks stay dropped.
export const HOLE_MAX_AGE_DAYS = 7;
// PURE. → [YYYY-MM-DD] finished sessions with a null close. Today's bar and a null last close that
// lastBarClose can fill are not holes; nor is a day on/before a listed split (two price bases).
export function dailyHoles(payload, nowSec) {
  let res;
  try { res = payload.chart.result[0]; } catch (_) { return []; }
  const q = (res && res.indicators && res.indicators.quote && res.indicators.quote[0]) || {}, ts = (res && res.timestamp) || [];
  if (!ts.length || !Array.isArray(q.close) || q.close.length !== ts.length) return [];
  const off = Number((res.meta && res.meta.gmtoffset) || 0), today = localDate(nowSec, off), oldest = localDate(nowSec - HOLE_MAX_AGE_DAYS * 86400, off);
  const splits = Object.values((res.events && res.events.splits) || {}).map(e => localDate(Number(e.date) || 0, off));
  return ts.map((t, i) => ({ d: localDate(t, off), i }))
    .filter(({ d, i }) => q.close[i] == null && d < today && d >= oldest && !splits.some(s => s >= d)
      && !(i === ts.length - 1 && lastBarClose(res, q, off) !== null))
    .map(x => x.d);
}
// PURE. → { payload, filled: [dates] }. `intraday` = fiveDayBars().bars. `closes` = { date: official close },
// used instead of the last 15-minute price, which misses the closing auction. Input is never mutated.
export function fillDailyHoles(payload, holes, intraday, closes = {}) {
  const days = {};
  ((intraday && intraday.d) || []).forEach((t, i) => { (days[t.slice(0, 10)] = days[t.slice(0, 10)] || []).push(i); });
  const todo = holes.filter(d => days[d]);
  if (!todo.length) return { payload, filled: [] };
  const out = JSON.parse(JSON.stringify(payload)), res = out.chart.result[0], q = res.indicators.quote[0];
  const off = Number((res.meta && res.meta.gmtoffset) || 0);
  res.timestamp.forEach((t, i) => {
    const d = localDate(t, off);
    if (!todo.includes(d) || q.close[i] != null) return;
    const ix = days[d], at = k => ix.map(j => intraday[k][j]), c = closes[d] > 0 ? closes[d] : intraday.c[ix[ix.length - 1]];
    const bar = { open: intraday.o[ix[0]], high: Math.max(...at('h'), c), low: Math.min(...at('l'), c), close: c, volume: at('v').reduce((a, b) => a + b, 0) };
    for (const k of Object.keys(bar)) if (Array.isArray(q[k])) q[k][i] = bar[k];
  });
  return { payload: out, filled: todo };
}
// Best effort: two more Yahoo requests, only when a day is blank; on any failure the day stays dropped as before.
async function repairDaily(payload, ysym, symbol) {
  const now = Math.floor(Date.now() / 1000), holes = dailyHoles(payload, now);
  if (!holes.length) return { payload, filled: [] };
  const get = async range => {
    const r = await fetch(`${YAHOO_CHART_URL}${encodeURIComponent(ysym)}?range=${range}&interval=15m`, { headers: { 'User-Agent': 'Mozilla/5.0' }, signal: AbortSignal.timeout(BARS_TIMEOUT_MS) });
    if (!r.ok) throw new Error(`upstream ${r.status}`);
    return r.json();
  };
  try {
    const [days, day] = await Promise.all([get(`${FIVE_DAYS + 1}d`), get('1d').catch(() => null)]);
    const five = fiveDayBars(days, now), closes = {};
    // The 1-day answer's chartPreviousClose is the official close of the session before its own:
    // the hole's, when the hole is the bar right before that session's.
    const res = payload.chart.result[0], off = Number((res.meta && res.meta.gmtoffset) || 0), dates = res.timestamp.map(t => localDate(t, off));
    const one = day && day.chart && day.chart.result && day.chart.result[0];
    if (one && one.timestamp && one.timestamp.length && one.meta.chartPreviousClose > 0) {
      const i = dates.indexOf(localDate(one.timestamp[0], off));
      if (i > 0) closes[dates[i - 1]] = one.meta.chartPreviousClose;
    }
    const out = fillDailyHoles(payload, holes, five && five.bars, closes);
    log({ symbol, level: 'warn', message: `daily bars blank for ${holes.join(',')}; rebuilt ${out.filled.join(',') || 'none'}` });
    return out;
  } catch (e) {
    log({ symbol, level: 'error', message: `daily bars blank for ${holes.join(',')}; repair failed: ${e && e.message}` });
    return { payload, filled: [] };
  }
}

async function handleBars(url, request) {
  const symbol = (url.searchParams.get('t') || '').trim().toUpperCase();
  if (!BARS_SYMBOL_RE.test(symbol)) return jsonResponse({ error: 'bad_symbol' });
  const win = barsWindow(url.searchParams, Date.now());
  if (win === false || (win && url.searchParams.get('tf'))) return jsonResponse({ error: 'bad_window' });
  const cache = typeof caches !== 'undefined' ? caches.default : null;
  const tf = url.searchParams.get('tf'), weekly = tf === 'w', fiveMin = tf === '5', fiveDay = tf === '15', hourly = tf === '60', intraday = fiveMin || fiveDay || hourly;
  const cacheKey = new Request(`${url.origin}/bars?t=${encodeURIComponent(symbol)}${weekly ? '&tf=w' : intraday ? `&tf=${tf}` : win ? `&from=${win.from}&to=${win.to}` : ''}`);
  if (cache) {
    try {
      const hit = await cache.match(cacheKey);
      if (hit) return hit;
    } catch (_) { /* cache is best-effort */ }
  }
  // Intraday bars back off with /ext after a Yahoo 429 (same marker): both are asked every few minutes.
  const coolKey = new Request(`${url.origin}/ext-cooldown`);
  if (cache && intraday) {
    try { if (await cache.match(coolKey)) return jsonResponse({ error: 'rate_limited' }); } catch (_) { /* best-effort */ }
  }
  const ysym = symbol.replace(/\./g, '-');   // BRK.B → BRK-B (Yahoo's share-class form)
  let resp;
  try {
    resp = await fetch(`${YAHOO_CHART_URL}${encodeURIComponent(ysym)}?${fiveMin ? 'range=1d&interval=5m&includePrePost=true' : fiveDay || hourly ? `range=${(hourly ? HOUR_DAYS : FIVE_DAYS) + 1}d&interval=${hourly ? '30m' : '15m'}&events=split` : win ? `period1=${win.p1}&period2=${win.p2}&interval=1d&events=split` : `range=${weekly ? WEEK_RANGE : BARS_RANGE}&interval=1d&events=split`}`, {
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
    if (cache && intraday && resp.status === 429) {
      try { await cache.put(coolKey, new Response('1', { headers: { 'Cache-Control': `public, max-age=${EXT_COOLDOWN_SECONDS}` } })); } catch (_) { /* best-effort */ }
    }
    return jsonResponse({ error: resp.status === 429 ? 'rate_limited' : 'upstream_unavailable' });
  }
  const answer = async (body, seconds) => {
    const out = new Response(JSON.stringify({ symbol, ...body, fetched_at: new Date().toISOString() }), {
      status: 200,
      headers: { 'Content-Type': 'application/json', 'Cache-Control': `public, max-age=${seconds}`, ...CORS_HEADERS },
    });
    if (cache) {
      try { await cache.put(cacheKey, out.clone()); } catch (_) { /* best-effort */ }
    }
    return out;
  };
  if (intraday) {
    let d = null;
    const now = Math.floor(Date.now() / 1000);
    try { const j = await resp.json(); 
      if (fiveDay || hourly) {
        const adj = splitAdjustChart(j);
        if (adj.splits.length) adj.payload.chart.result[0].meta.chartPreviousClose = null;   // still on the old price basis
        d = hourly ? fiveDayBars(adj.payload, now, HOUR_DAYS, 3600) : fiveDayBars(adj.payload, now);
      } else d = dayBars(j, now);
     } catch (_) { /* no bars */ }
    return d ? answer({ tf, ...d }, DAY_CACHE_SECONDS) : jsonResponse({ error: 'no_bars' });
  }
  let bars, splits = [], filled = [];
  try {
    const fix = await repairDaily(await resp.json(), ysym, symbol);
    filled = fix.filled;
    const adj = splitAdjustChart(fix.payload);
    splits = adj.splits;   // listed for the PWA's note
    bars = barsFromChart(adj.payload, { adjust: false });
  } catch (_) { bars = null; }
  if (!bars) return jsonResponse({ error: 'no_bars' });
  let brk = null;
  if (weekly) {
    const cut = barsAfterBreak(bars);
    bars = weeklyBars(cut.bars);
    brk = cut.brk;
  }
  return answer({ ...(weekly ? { tf: 'w', brk } : win ? { from: win.from, to: win.to } : {}), bars, splits, ...(filled.length ? { filled } : {}) }, win && win.settled ? WINDOW_CACHE_SECONDS : BARS_CACHE_SECONDS);
}

// ── Extended hours + live (EXT-HOURS, 2026-12-16; EXT-GUARD / EXT-LIVE, 2026-12-17) ─────────
// GET /ext?t=A,B,C[&path=1] → premarket / regular / after-hours read per ticker from Yahoo's 1-day
// 5-minute chart with includePrePost (04:00–20:00 ET).
// EXT_MAX_SYMBOLS — tickers per call (the PWA sends chunks of this size, EXT_CHUNK). Cache API
//   calls may count as subrequests (free plan: 50): 1 cooldown read + per symbol 1 cache read +
//   ≤1 Yahoo fetch + 1 cache write + 1 cooldown write = 38 at 12 (it was 20 = 62, too many).
// EXT_CACHE_SECONDS — EXT-GUARD: each SYMBOL's answer is cached on its own this long, so Yahoo
//   sees at most one chart call per symbol per EXT_CACHE_SECONDS per Cloudflare location, however
//   many tabs, reloads or chunk mixes ask. Raising it = fewer Yahoo calls, staler prints.
// EXT_COOLDOWN_SECONDS — after Yahoo answers 429 (or 403 / 999, its block answers), every /ext call skips Yahoo for this long
//   (answers 'rate_limited' from a cached marker) instead of hammering it.
// EXT_CONCURRENCY — Yahoo fetches in flight at once per call (Workers queue past 6 anyway; a
//   queued fetch would burn its EXT_TIMEOUT_MS waiting).
export const EXT_MAX_SYMBOLS = 12;
export const EXT_CACHE_SECONDS = 180;
export const EXT_COOLDOWN_SECONDS = 300;
export const EXT_CONCURRENCY = 6;
const EXT_TIMEOUT_MS = 5000;
// Errors worth retrying soon: never cached, and they make the whole answer no-store.
const EXT_TRANSIENT = new Set(['rate_limited', 'upstream_unavailable', 'upstream_timeout']);

// PURE. The pre / regular / after-hours windows (epoch seconds) of the session the bars are from.
// Shared by /ext and the 5-minute bars. `res` = Yahoo's chart result with a timestamp array.
// HALF_DAY_SECONDS — length of an early-close session (09:30–13:00 ET).
const HALF_DAY_SECONDS = 3.5 * 3600;
function extWindows(res, nowSec) {
  const m = res.meta, tp = m.currentTradingPeriod;
  const lastTs = res.timestamp.length ? res.timestamp[res.timestamp.length - 1] : null;
  let shift = 0;
  // Only before 04:00 ET: a premarket with no trade yet today must not fall back to yesterday.
  if (lastTs !== null && lastTs < tp.pre.start && nowSec < tp.pre.start) shift = Math.ceil((tp.pre.start - lastTs) / 86400) * 86400;
  const per = k => ({ start: tp[k].start - shift, end: tp[k].end - shift });
  let pre = per('pre'), reg = per('regular'), post = per('post');
  // EXT-DST: whole-day shifts are an hour off across a DST change (Mon EDT → Fri EST). Yahoo's
  // regularMarketTime is the last session's 16:00 close, so when it sits within an hour of the
  // shifted close the day is rebuilt from it (04:00 / 09:30 / 16:00 / 20:00 ET; no DST change
  // happens inside those hours).
  if (shift && m.regularMarketTime > 0) {
    const E = Math.round(m.regularMarketTime / 300) * 300;
    if (Math.abs(E - reg.end) <= 3600) {
      pre = { start: E - 12 * 3600, end: E - 6.5 * 3600 };
      reg = { start: E - 6.5 * 3600, end: E };
      post = { start: E, end: E + 4 * 3600 };
    } else if (Math.abs(E - (reg.start + HALF_DAY_SECONDS)) <= 300) {
      // A half day (closed 13:00 ET): the shifted windows are a full day's, so after-hours trades
      // would read as the regular session.
      reg.end = post.start = reg.start + HALF_DAY_SECONDS;
    }
  }
  return { pre, reg, post };
}

// PURE. Yahoo 1d/5m includePrePost chart → { date, session, prevClose, regClose, pre, reg, post }
// or null. session = where `nowSec` falls: 'pre' | 'regular' | 'post' | 'closed'.
// pre = { last, chg (% vs prevClose), high, low, vol, time } from bars inside the pre period;
// reg = the same for the regular session (chg vs prevClose; mid-session it is the latest print);
// post = the same after the close (chg vs regClose). null when that period has no priced bar.
// EXT-OVERNIGHT: from midnight ET Yahoo already reports the NEXT day's currentTradingPeriod
// while the bars are still the last session's (checked live 2026-12-16 00:00 ET), so when no bar
// reaches the reported premarket the periods are moved back to the last bar's day (whole days,
// so weekends and holidays work too) and that session's after-hours read is returned.
// EXT-CLOSE-PRINT: Yahoo emits a bar stamped exactly 16:00 at the closing price; it is the close,
// not an after-hours trade, so it is skipped (else a name with no after-hours trades read
// "AH +0.0%").
export function extFromChart(payload, nowSec) {
  let res;
  try { res = payload.chart.result[0]; } catch (_) { return null; }
  if (!res || !res.meta) return null;
  // EXT-NO-BARS: a symbol with no trades yet today comes back with no `timestamp` key at all
  // (EMBJ 08:47 ET 2026-12-17); that is "no trades", not a failed read.
  if (!Array.isArray(res.timestamp)) res = { ...res, timestamp: [] };
  const m = res.meta, tp = m.currentTradingPeriod || {};
  if (!tp.pre || !tp.regular || !tp.post) return null;
  const q = (res.indicators && res.indicators.quote && res.indicators.quote[0]) || {};
  const off = Number(m.gmtoffset || 0);
  const day = t => new Date((t + off) * 1000).toISOString().slice(0, 10);
  const { pre, reg, post } = extWindows(res, nowSec);
  // EXT-PREV (checked live 2026-12-17 08:47 ET): before the open Yahoo's chartPreviousClose is
  // the close of the session BEFORE yesterday (NVDA 119.22 = Dec 15) while regularMarketPrice
  // still holds yesterday's close (123.28 = Dec 16), so premarket % was a two-day move. When the
  // last regular quote is from before this chart day's open, that quote is the prior close.
  const prevClose = (m.regularMarketPrice > 0 && m.regularMarketTime > 0 && m.regularMarketTime < reg.start) ? m.regularMarketPrice
    : m.chartPreviousClose > 0 ? m.chartPreviousClose : (m.previousClose > 0 ? m.previousClose : null);
  const pick = (start, end, skip) => {
    let last = null, time = null, high = null, low = null, vol = 0, open = null;
    res.timestamp.forEach((ts, i) => {
      if (ts < start || ts >= end) return;
      const c = q.close ? q.close[i] : null;
      if (!(c > 0) || (skip && skip(ts, c))) return;
      last = c; time = ts;
      if (open === null) open = q.open && q.open[i] > 0 ? q.open[i] : c;
      const h = q.high && q.high[i] > 0 ? q.high[i] : c, l = q.low && q.low[i] > 0 ? q.low[i] : c;
      high = high === null ? h : Math.max(high, h);
      low = low === null ? l : Math.min(low, l);
      vol += q.volume && q.volume[i] > 0 ? q.volume[i] : 0;
    });
    // Yahoo reports 0 volume on extended-hours bars (checked 2026-12-15), so 0 → null, not a fact.
    return last === null ? null : { last, open, high, low, vol: vol > 0 ? vol : null, time };
  };
  const p = pick(pre.start, pre.end), r = pick(reg.start, reg.end);
  // The day's regular close: Yahoo's quote once the regular session has ended, else the last
  // regular bar (mid-session it is the latest print, not a close).
  let regClose = null;
  if (m.regularMarketPrice > 0 && m.regularMarketTime >= reg.end - 60 && day(m.regularMarketTime) === day(reg.start)) regClose = m.regularMarketPrice;
  else if (r) regClose = r.last;
  const a = pick(post.start, post.end, (ts, c) => ts === post.start && regClose !== null && Math.abs(c - regClose) < 1e-6);
  const pct = (x, base) => (base > 0 ? (x / base - 1) * 100 : null);
  if (p) p.chg = pct(p.last, prevClose);
  if (r) r.chg = pct(r.last, prevClose);
  if (a) a.chg = pct(a.last, regClose);
  if (r) Object.assign(r, dayPath(res.timestamp, q, reg, nowSec));
  let session = 'closed';
  if (nowSec >= pre.start && nowSec < pre.end) session = 'pre';
  else if (nowSec >= reg.start && nowSec < reg.end) session = 'regular';
  else if (nowSec >= post.start && nowSec < post.end) session = 'post';
  return { date: day(reg.start), session, prevClose, regClose, pre: p, reg: r, post: a };
}

// DAY-PATH (2026-12-29): the regular session as 5-minute highs, lows and closes, one slot per bar from the open (null = no trade),
// for the Watchlist tab's live read: when a stock crossed the prior high or low, and its small day line. Sent only for `&path=1`.
// or = [high, low] of the first OR_SECONDS, once they are over (the same 30-minute opening range the 10:05 read stores).
const PATH_STEP = 300, OR_SECONDS = 1800;
const px5 = v => (v > 0 ? Number(v.toPrecision(6)) : null);
export function dayPath(ts, q, reg, nowSec) {
  const n = Math.round((reg.end - reg.start) / PATH_STEP);
  const h = [], l = [], c = [];
  ts.forEach((t, i) => {
    const k = Math.floor((t - reg.start) / PATH_STEP), close = q.close ? q.close[i] : null;
    if (t < reg.start || t >= reg.end || k >= n || !(close > 0)) return;
    while (c.length <= k) { h.push(null); l.push(null); c.push(null); }
    // Yahoo's newest print can share a slot with the bar it belongs to: keep the slot's extremes and the newer close.
    const hi = q.high && q.high[i] > 0 ? q.high[i] : close, lo = q.low && q.low[i] > 0 ? q.low[i] : close;
    h[k] = px5(h[k] === null ? hi : Math.max(h[k], hi)); l[k] = px5(l[k] === null ? lo : Math.min(l[k], lo)); c[k] = px5(close);
  });
  const m = OR_SECONDS / PATH_STEP, seen = f => f.slice(0, m).filter(v => v !== null);
  const or = nowSec >= reg.start + OR_SECONDS && seen(h).length ? [Math.max(...seen(h)), Math.min(...seen(l))] : null;
  return { or, path: { start: reg.start, h, l, c } };
}

async function fetchExtOne(symbol, nowSec) {
  const ysym = symbol.replace(/\./g, '-');
  try {
    const resp = await fetch(`${YAHOO_CHART_URL}${encodeURIComponent(ysym)}?range=1d&interval=5m&includePrePost=true`, {
      headers: { 'User-Agent': 'Mozilla/5.0' },
      signal: AbortSignal.timeout(EXT_TIMEOUT_MS),
    });
    if (!resp.ok) return { error: resp.status === 404 ? 'ticker_not_found' : (resp.status === 429 || resp.status === 403 || resp.status === 999) ? 'rate_limited' : 'upstream_unavailable' };
    return extFromChart(await resp.json(), nowSec) || { error: 'no_data' };
  } catch (e) {
    return { error: 'upstream_timeout' };
  }
}

// PURE-ish: run fn over items with at most `limit` in flight; results in input order.
export async function mapLimit(items, limit, fn) {
  const out = new Array(items.length);
  let next = 0;
  const worker = async () => { while (next < items.length) { const i = next++; out[i] = await fn(items[i], i); } };
  await Promise.all(Array.from({ length: Math.min(limit, items.length) }, worker));
  return out;
}

async function handleExt(url, deps = {}) {
  const fetchOne = deps.fetchOne || fetchExtOne;
  const raw = (url.searchParams.get('t') || '').toUpperCase().split(',').map(x => x.trim()).filter(Boolean);
  const symbols = [...new Set(raw)].sort();
  if (!symbols.length || symbols.length > EXT_MAX_SYMBOLS || !symbols.every(x => BARS_SYMBOL_RE.test(x))) {
    return jsonResponse({ error: symbols.length > EXT_MAX_SYMBOLS ? 'too_many_symbols' : 'bad_symbol' });
  }
  const cache = deps.cache !== undefined ? deps.cache : (typeof caches !== 'undefined' ? caches.default : null);
  const key = s => new Request(`${url.origin}/ext1/${encodeURIComponent(s)}`);
  const coolKey = new Request(`${url.origin}/ext-cooldown`);
  const nowSec = Math.floor((deps.now || Date.now()) / 1000);
  let cooling = false;
  if (cache) { try { cooling = !!(await cache.match(coolKey)); } catch (_) { /* best-effort */ } }
  let yahoo = 0, hits = 0;
  const vals = await mapLimit(symbols, EXT_CONCURRENCY, async sym => {
    if (cache) {
      try { const hit = await cache.match(key(sym)); if (hit) { hits++; return await hit.json(); } } catch (_) { /* best-effort */ }
    }
    if (cooling) return { error: 'rate_limited' };
    yahoo++;
    const v = await fetchOne(sym, nowSec);
    if (v && v.error === 'rate_limited' && !cooling) {
      cooling = true;
      if (cache) { try { await cache.put(coolKey, new Response('1', { headers: { 'Cache-Control': `public, max-age=${EXT_COOLDOWN_SECONDS}` } })); } catch (_) { /* best-effort */ } }
    }
    if (cache && v && !EXT_TRANSIENT.has(v.error)) {
      try { await cache.put(key(sym), new Response(JSON.stringify(v), { headers: { 'Content-Type': 'application/json', 'Cache-Control': `public, max-age=${EXT_CACHE_SECONDS}` } })); } catch (_) { /* best-effort */ }
    }
    return v;
  });
  const full = url.searchParams.get('path') === '1';   // DAY-PATH: only the Watchlist tab asks for the bars
  const slim = v => { if (full || !v || !v.reg || !v.reg.path) return v; const { path, ...reg } = v.reg; return { ...v, reg }; };
  const quotes = Object.fromEntries(symbols.map((sym, i) => [sym, slim(vals[i])]));
  log({ route: '/ext', symbols: symbols.length, cache_hits: hits, yahoo_calls: yahoo, cooling });
  return new Response(JSON.stringify({ quotes, fetched_at: new Date(nowSec * 1000).toISOString() }), {
    status: 200,
    headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store', ...CORS_HEADERS },
    // no-store: freshness is the per-symbol edge cache's job; a browser copy on top of it made a
    // "Live" price up to two cache lives old.
  });
}
export { handleExt };

export default {
  fetch: handleRequest,
};
