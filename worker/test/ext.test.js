import { describe, it, expect, vi, afterEach } from 'vitest';
import { readFileSync } from 'node:fs';
import { handleRequest, extFromChart, handleExt, mapLimit, EXT_MAX_SYMBOLS, EXT_CONCURRENCY } from '../src/index.js';

// Real Yahoo payload: NVDA 2026-12-15, 1d/5m includePrePost, fetched 22:45 ET (pre + regular + post bars).
const NVDA = JSON.parse(readFileSync(new URL('../../tests/fixtures/yahoo_ext/nvda_2026-12-15_post.json', import.meta.url)));
const tp = NVDA.chart.result[0].meta.currentTradingPeriod;

afterEach(() => vi.unstubAllGlobals());

// Synthetic day: pre 04:00-09:30, regular 09:30-16:00, post 16:00-20:00 ET (EST, gmtoffset -18000).
const T = (h, m = 0) => Date.UTC(2026, 11, 16, h + 5, m) / 1000;
function day(bars, meta = {}) {
  return { chart: { result: [{
    meta: { gmtoffset: -18000, chartPreviousClose: 100, regularMarketPrice: 110, regularMarketTime: T(16), ...meta,
      currentTradingPeriod: { pre: { start: T(4), end: T(9, 30) }, regular: { start: T(9, 30), end: T(16) }, post: { start: T(16), end: T(20) } } },
    timestamp: bars.map(b => b[0]),
    indicators: { quote: [{ open: bars.map(b => b[1]), high: bars.map(b => b[1]), low: bars.map(b => b[1]), close: bars.map(b => b[1]), volume: bars.map(b => b[2]) }] },
  }] } };
}

describe('extFromChart', () => {
  it('reads the real NVDA after-hours payload', () => {
    const e = extFromChart(NVDA, tp.post.start + 3600);
    expect(e.date).toBe('2026-12-15');
    expect(e.session).toBe('post');
    expect(e.prevClose).toBeCloseTo(123.62, 2);
    expect(e.regClose).toBeCloseTo(119.22, 2);
    expect(e.post.last).toBeGreaterThan(110);
    expect(e.post.chg).toBeCloseTo((e.post.last / 119.22 - 1) * 100, 6);
    expect(e.post.vol).toBeNull();   // Yahoo sends 0 volume on extended bars
    expect(e.pre).not.toBeNull();
    expect(e.pre.chg).toBeCloseTo((e.pre.last / 123.62 - 1) * 100, 6);
  });
  it('premarket only: gap vs prior close, no regular close yet', () => {
    const e = extFromChart(day([[T(4, 5), 101, 500], [T(8, 0), 103, 1500], [T(8, 5), null, 0]], { regularMarketPrice: 100, regularMarketTime: T(-8) }), T(8, 10));
    expect(e.session).toBe('pre');
    expect(e.pre).toMatchObject({ last: 103, high: 103, low: 101, vol: 2000 });
    expect(e.pre.chg).toBeCloseTo(3, 6);
    expect(e.regClose).toBeNull();
    expect(e.post).toBeNull();
  });
  it('mid-session: regClose is the latest regular print, session regular', () => {
    const e = extFromChart(day([[T(10), 105, 1], [T(11), 106, 1]], { regularMarketPrice: 106, regularMarketTime: T(11) }), T(11, 2));
    expect(e.session).toBe('regular');
    expect(e.regClose).toBe(106);
  });
  it('after the close: post change vs the day close; closed after 20:00', () => {
    const p = day([[T(15, 55), 109, 1], [T(16, 30), 112.2, 40], [T(19, 55), 115.5, 60]]);
    const e = extFromChart(p, T(21));
    expect(e.session).toBe('closed');
    expect(e.regClose).toBe(110);
    expect(e.post.last).toBe(115.5);
    expect(e.post.chg).toBeCloseTo(5, 6);
    expect(e.post.vol).toBe(100);
  });
  it('null on a malformed payload or no trading periods', () => {
    expect(extFromChart({}, 0)).toBeNull();
    const p = day([]); delete p.chart.result[0].meta.currentTradingPeriod;
    expect(extFromChart(p, 0)).toBeNull();
  });
});

describe('GET /ext', () => {
  const env = { LOOKUP_CACHE: {}, FMP_API_KEY: 'k' };
  it('rejects bad and too many symbols', async () => {
    const bad = await (await handleRequest(new Request('https://w.dev/ext?t=SPY,%3Cx%3E'), env)).json();
    expect(bad.error).toBe('bad_symbol');
    const many = Array.from({ length: EXT_MAX_SYMBOLS + 1 }, (_, i) => `T${i}`).join(',');
    const too = await (await handleRequest(new Request(`https://w.dev/ext?t=${many}`), env)).json();
    expect(too.error).toBe('too_many_symbols');
  });
  it('returns one entry per ticker, errors per ticker', async () => {
    vi.stubGlobal('fetch', vi.fn(async (u) => (String(u).includes('/NVDA?')
      ? new Response(JSON.stringify(NVDA), { status: 200 })
      : new Response('nope', { status: 404 }))));
    const r = await handleRequest(new Request('https://w.dev/ext?t=nvda,ZZZZ,NVDA'), env);
    const j = await r.json();
    expect(Object.keys(j.quotes).sort()).toEqual(['NVDA', 'ZZZZ']);
    expect(j.quotes.NVDA.regClose).toBeCloseTo(119.22, 2);
    expect(j.quotes.ZZZZ.error).toBe('ticker_not_found');
    expect(r.headers.get('Access-Control-Allow-Origin')).toBeTruthy();
  });
});

describe('extFromChart overnight, close print and live (EXT-OVERNIGHT / EXT-CLOSE-PRINT / EXT-LIVE)', () => {
  const D = 86400;
  // Yahoo at 00:00 ET: periods already point at the next day, bars are still today's.
  const rolled = (bars, days = 1) => {
    const p = day(bars);
    const t = p.chart.result[0].meta.currentTradingPeriod;
    for (const k of ['pre', 'regular', 'post']) { t[k].start += days * D; t[k].end += days * D; }
    return p;
  };
  it('after midnight it still returns the last session after-hours', () => {
    const e = extFromChart(rolled([[T(15, 55), 109, 1], [T(17), 112, 0]]), T(25));
    expect(e.date).toBe('2026-12-16');
    expect(e.session).toBe('closed');
    expect(e.regClose).toBe(110);
    expect(e.post.last).toBe(112);
  });
  it('a weekend (3 days later) shifts back by whole days', () => {
    const e = extFromChart(rolled([[T(15, 55), 109, 1], [T(18), 99, 0]], 3), T(16) + 2 * D);
    expect(e.post.last).toBe(99);
    expect(e.post.chg).toBeCloseTo(-10, 6);
  });
  it('skips the 16:00 closing print, so no trades after hours = no post read', () => {
    const e = extFromChart(day([[T(15, 55), 109, 1], [T(16), 110, 0]]), T(17));
    expect(e.post).toBeNull();
  });
  it('keeps a real 16:00 bar that trades away from the close', () => {
    const e = extFromChart(day([[T(15, 55), 109, 1], [T(16), 111, 0]]), T(17));
    expect(e.post.last).toBe(111);
  });
  it('regular part = latest print vs the prior close', () => {
    const e = extFromChart(day([[T(10), 105, 1], [T(11), 104, 1]], { regularMarketPrice: 104, regularMarketTime: T(11) }), T(11, 2));
    expect(e.reg).toMatchObject({ last: 104, high: 105, low: 104 });
    expect(e.reg.chg).toBeCloseTo(4, 6);
  });
});

describe('GET /ext guardrails (EXT-GUARD)', () => {
  const mkCache = () => {
    const m = new Map();
    return { m, match: async (r) => (m.has(r.url) ? new Response(m.get(r.url)) : undefined), put: async (r, res) => { m.set(r.url, await res.text()); } };
  };
  const u = q => new URL(`https://w.dev/ext?t=${q}`);
  it('each symbol hits Yahoo at most once while cached, whatever the chunk mix', async () => {
    const cache = mkCache();
    const fetchOne = vi.fn(async s => ({ date: 'd', session: 'post', s }));
    await handleExt(u('AAA,BBB'), { cache, fetchOne });
    await handleExt(u('BBB,CCC'), { cache, fetchOne });
    const j = await (await handleExt(u('AAA,CCC'), { cache, fetchOne })).json();
    expect(fetchOne.mock.calls.map(c => c[0]).sort()).toEqual(['AAA', 'BBB', 'CCC']);
    expect(j.quotes.AAA.s).toBe('AAA');
  });
  it('a 429 starts a cooldown: no more Yahoo calls, nothing cached, no-store', async () => {
    const cache = mkCache();
    const fetchOne = vi.fn(async () => ({ error: 'rate_limited' }));
    const r = await handleExt(u('AAA,BBB,CCC'), { cache, fetchOne });
    expect(r.headers.get('Cache-Control')).toBe('no-store');
    const n = fetchOne.mock.calls.length;
    expect(n).toBeLessThanOrEqual(EXT_CONCURRENCY);
    const j = await (await handleExt(u('DDD'), { cache, fetchOne })).json();
    expect(j.quotes.DDD.error).toBe('rate_limited');
    expect(fetchOne.mock.calls.length).toBe(n);
    expect([...cache.m.keys()].some(k => k.includes('/ext1/'))).toBe(false);
  });
  it('timeouts are not cached; not-found is', async () => {
    const cache = mkCache();
    const fetchOne = vi.fn(async s => ({ error: s === 'AAA' ? 'upstream_timeout' : 'ticker_not_found' }));
    await handleExt(u('AAA,BBB'), { cache, fetchOne });
    await handleExt(u('AAA,BBB'), { cache, fetchOne });
    expect(fetchOne.mock.calls.map(c => c[0])).toEqual(['AAA', 'BBB', 'AAA']);
  });
  it('mapLimit keeps order and caps in-flight work', async () => {
    let live = 0, peak = 0;
    const out = await mapLimit([1, 2, 3, 4, 5, 6, 7, 8, 9], 3, async x => { live++; peak = Math.max(peak, live); await new Promise(r => setTimeout(r, 2)); live--; return x * 2; });
    expect(out).toEqual([2, 4, 6, 8, 10, 12, 14, 16, 18]);
    expect(peak).toBe(3);
  });
});

describe('extFromChart prior close before the open (EXT-PREV)', () => {
  it('premarket % is vs yesterday close (regularMarketPrice), not chartPreviousClose', () => {
    // Yahoo at 08:47 ET: chartPreviousClose = two sessions back (90), regularMarketPrice = yesterday (100).
    const e = extFromChart(day([[T(8, 45), 105, 0]], { chartPreviousClose: 90, regularMarketPrice: 100, regularMarketTime: T(-8) }), T(8, 50));
    expect(e.prevClose).toBe(100);
    expect(e.pre.chg).toBeCloseTo(5, 6);
  });
  it('after the open chartPreviousClose is kept', () => {
    const e = extFromChart(day([[T(10), 105, 1]], { chartPreviousClose: 100, regularMarketPrice: 105, regularMarketTime: T(10) }), T(10, 5));
    expect(e.prevClose).toBe(100);
  });
});

describe('extFromChart with no bars yet (EXT-NO-BARS)', () => {
  it('a chart with no timestamp key reads as no trades, not null', () => {
    const p = day([]); delete p.chart.result[0].timestamp;
    const e = extFromChart(p, T(8));
    expect(e).not.toBeNull();
    expect(e.session).toBe('pre');
    expect(e.pre).toBeNull();
  });
});

describe('review follow-ups (EXT-DST, no premarket fallback, 403 cooldown, no-store)', () => {
  it('across a DST change the day is rebuilt from regularMarketTime', () => {
    // Friday bars (EST); Yahoo reports Monday periods one hour earlier in UTC (EDT): 3 days minus 1h.
    const p = day([[T(15, 55), 109, 1], [T(16), 110, 0], [T(16, 30), 111, 0]]);
    const tp2 = p.chart.result[0].meta.currentTradingPeriod;
    for (const k of ['pre', 'regular', 'post']) { tp2[k].start += 3 * 86400 - 3600; tp2[k].end += 3 * 86400 - 3600; }
    const e = extFromChart(p, T(16) + 2 * 86400);
    expect(e.regClose).toBe(110);
    expect(e.post.last).toBe(111);         // 16:00 close print skipped, 15:55 not read as AH
    expect(e.post.chg).toBeCloseTo((111 / 110 - 1) * 100, 6);
  });
  it('premarket with only yesterday bars does not fall back to yesterday', () => {
    const p = day([[T(17), 112, 0]]);
    const tp2 = p.chart.result[0].meta.currentTradingPeriod;
    for (const k of ['pre', 'regular', 'post']) { tp2[k].start += 86400; tp2[k].end += 86400; }
    const e = extFromChart(p, T(8) + 86400);
    expect(e.session).toBe('pre');
    expect(e.pre).toBeNull();
    expect(e.post).toBeNull();
  });
  it('403 from Yahoo starts the cooldown too; responses are no-store', async () => {
    const m = new Map();
    const cache = { match: async (r) => (m.has(r.url) ? new Response(m.get(r.url)) : undefined), put: async (r, res) => { m.set(r.url, await res.text()); } };
    vi.stubGlobal('fetch', vi.fn(async () => new Response('blocked', { status: 403 })));
    const r = await handleExt(new URL('https://w.dev/ext?t=AAA'), { cache });
    expect((await r.json()).quotes.AAA.error).toBe('rate_limited');
    expect(r.headers.get('Cache-Control')).toBe('no-store');
    expect(m.has('https://w.dev/ext-cooldown')).toBe(true);
    const ok = await handleExt(new URL('https://w.dev/ext?t=BBB'), { cache, fetchOne: async () => ({ session: 'post' }) });
    expect(ok.headers.get('Cache-Control')).toBe('no-store');
  });
});

describe('the day as 5-minute bars (DAY-PATH)', () => {
  const bars = [[T(9, 25), 99, 1], [T(9, 30), 101, 5], [T(9, 35), 104, 5], [T(9, 45), 102, 5], [T(10, 5), 107, 5], [T(10, 7), 106, 5], [T(16), 110, 0]];
  it('one slot per bar from the open, null where nothing traded, the newest print kept in its slot', () => {
    const r = extFromChart(day(bars), T(10, 8)).reg;
    expect(r.open).toBe(101);
    expect(r.path.start).toBe(T(9, 30));
    expect(r.path.c).toEqual([101, 104, null, 102, null, null, null, 106]);
    expect(r.path.h[7]).toBe(107);
    expect(r.path.l[7]).toBe(106);
  });
  it('the opening range only once 30 minutes are over', () => {
    expect(extFromChart(day(bars.slice(0, 4)), T(9, 50)).reg.or).toBeNull();
    expect(extFromChart(day(bars), T(10, 8)).reg.or).toEqual([104, 101]);
  });
  it('/ext sends the bars only when asked', async () => {
    const fetchOne = async () => extFromChart(day(bars), T(10, 8));
    const get = async q => (await (await handleExt(new URL(`https://w.dev/ext?t=AAA${q}`), { fetchOne, cache: null, now: T(10, 8) * 1000 })).json()).quotes.AAA.reg;
    expect((await get('')).path).toBeUndefined();
    expect((await get('')).open).toBe(101);
    expect((await get('&path=1')).path.c).toHaveLength(8);
  });
  it('a full real day has 78 slots and its extremes match the day', () => {
    const r = extFromChart(NVDA, tp.post.start + 3600).reg;
    expect(r.path.c).toHaveLength(78);
    expect(Math.max(...r.path.h.filter(Boolean))).toBeCloseTo(r.high, 2);
  });
});
