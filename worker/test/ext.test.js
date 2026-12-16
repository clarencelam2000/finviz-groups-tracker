import { describe, it, expect, vi, afterEach } from 'vitest';
import { readFileSync } from 'node:fs';
import { handleRequest, extFromChart, EXT_MAX_SYMBOLS } from '../src/index.js';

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
