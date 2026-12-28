import { describe, it, expect, vi, afterEach } from 'vitest';
import { dailyHoles, fillDailyHoles, HOLE_MAX_AGE_DAYS, HOUR_DAYS, handleRequest, barsFromChart, weeklyBars, barsAfterBreak, dayBars, fiveDayBars, barsWindow, WINDOW_CACHE_SECONDS, WINDOW_MAX_DAYS } from '../src/index.js';

function chart(closes, { off = -18000 } = {}) {
  // Two trading days, 16:00 ET closes (21:00 UTC).
  const ts = [Date.UTC(2026, 11, 10, 21) / 1000, Date.UTC(2026, 11, 11, 21) / 1000];
  return { chart: { result: [{ meta: { gmtoffset: off }, timestamp: ts.slice(0, closes.length),
    indicators: { quote: [{ open: [1, 2], high: [3, 4], low: [0.5, 1.5], close: closes, volume: [100, 200] }] } }] } };
}
const env = { LOOKUP_CACHE: {}, FMP_API_KEY: 'k' };
const req = (p) => new Request(`https://w.example.dev${p}`);

afterEach(() => vi.unstubAllGlobals());

describe('barsFromChart', () => {
  it('maps to exchange-local dates, oldest first', () => {
    const b = barsFromChart(chart([10, 11]));
    expect(b.d).toEqual(['2026-12-10', '2026-12-11']);
    expect(b.c).toEqual([10, 11]);
    expect(b.v).toEqual([100, 200]);
  });
  it('drops bars with a null close', () => {
    const b = barsFromChart(chart([10, null]));
    expect(b.d).toEqual(['2026-12-10']);
  });
  it('fills a null last close from meta.regularMarketPrice on the same day (BARS-LAST-CLOSE)', () => {
    const c = chart([10, null]);
    c.chart.result[0].meta = { gmtoffset: -18000, regularMarketPrice: 3.5, regularMarketTime: Date.UTC(2026, 11, 11, 21) / 1000 };
    const b = barsFromChart(c);
    expect(b.d).toEqual(['2026-12-10', '2026-12-11']);
    expect(b.c).toEqual([10, 3.5]);
    expect(b.h[1]).toBe(4);
  });
  it('keeps dropping the null last bar when the quote is another day or outside the bar range', () => {
    const other = chart([10, null]);
    other.chart.result[0].meta = { gmtoffset: -18000, regularMarketPrice: 3.5, regularMarketTime: Date.UTC(2026, 11, 10, 21) / 1000 };
    expect(barsFromChart(other).d).toEqual(['2026-12-10']);
    const outside = chart([10, null]);
    outside.chart.result[0].meta = { gmtoffset: -18000, regularMarketPrice: 9, regularMarketTime: Date.UTC(2026, 11, 11, 21) / 1000 };
    expect(barsFromChart(outside).d).toEqual(['2026-12-10']);
  });
  it('never fills a null close that is not the last bar', () => {
    const c = chart([null, 11]);
    c.chart.result[0].meta = { gmtoffset: -18000, regularMarketPrice: 3.5, regularMarketTime: Date.UTC(2026, 11, 10, 21) / 1000 };
    expect(barsFromChart(c).d).toEqual(['2026-12-11']);
  });
  it('returns null on a malformed payload', () => {
    expect(barsFromChart({})).toBeNull();
    expect(barsFromChart({ chart: { result: [] } })).toBeNull();
  });
});

describe('weekly bars (CHART-WEEKLY)', () => {
  it('groups Mon-Fri, dates each week by its last session, keeps the running week', () => {
    const b = { d: ['2026-12-10', '2026-12-11', '2026-12-14', '2026-12-18', '2026-12-21'], o: [10, 11, 12, 13, 14],
      h: [12, 15, 13, 16, 14.5], l: [9, 10, 8, 12, 13], c: [11, 12, 12.5, 15, 14.2], v: [1, 2, 3, null, 5] };
    expect(weeklyBars(b)).toEqual({ d: ['2026-12-11', '2026-12-18', '2026-12-21'], o: [10, 12, 14], h: [15, 16, 14.5],
      l: [9, 8, 13], c: [12, 15, 14.2], v: [3, 3, 5] });
  });
  it('a week across New Year is one bar; a missing open or low falls back to the close', () => {
    const w = weeklyBars({ d: ['2025-12-31', '2026-01-02'], o: [null, 5], h: [null, 6], l: [null, 4], c: [5, 5.5], v: [1, 1] });
    expect(w).toEqual({ d: ['2026-01-02'], o: [5], h: [6], l: [4], c: [5.5], v: [2] });
  });
  it('cuts a bad-data jump on daily bars and keeps a real move that spans days', () => {
    const mk = c => ({ d: c.map((_, i) => `d${i}`), o: c, h: c, l: c, c, v: c.map(() => 100) });
    const bad = barsAfterBreak(mk([10, 10, 1, 1.1, 1.2]));
    expect(bad.bars.c).toEqual([1, 1.1, 1.2]);
    expect(bad.brk).toEqual({ d: 'd2', from: 10, to: 1 });
    expect(barsAfterBreak(mk([10, 6, 3.5, 2, 2.1])).brk).toBeNull();   // -80% over three days
    const real = mk([10, 10, 30, 31, 32]);
    real.v[2] = 900;
    expect(barsAfterBreak(real).brk).toBeNull();
  });
  it('tf=w asks Yahoo for 5 years and says it is weekly; plain /bars is unchanged', async () => {
    const f = vi.fn(async () => new Response(JSON.stringify(chart([10, 11])), { status: 200 }));
    vi.stubGlobal('fetch', f);
    const w = await (await handleRequest(req('/bars?t=NVDA&tf=w'), env)).json();
    expect(f.mock.calls[0][0]).toContain('range=5y&interval=1d&events=split');
    expect(w.tf).toBe('w');
    expect(w.bars.d).toEqual(['2026-12-11']);
    const d = await (await handleRequest(req('/bars?t=NVDA'), env)).json();
    expect(f.mock.calls[1][0]).toContain('range=1y');
    expect(d.tf).toBeUndefined();
    expect(d.bars.d).toHaveLength(2);
  });
});

describe('GET /bars', () => {
  it('rejects a bad symbol without calling upstream', async () => {
    const f = vi.fn();
    vi.stubGlobal('fetch', f);
    const r = await (await handleRequest(req('/bars?t=../x'), env)).json();
    expect(r.error).toBe('bad_symbol');
    expect(f).not.toHaveBeenCalled();
  });
  it('proxies Yahoo and maps share classes to the dash form', async () => {
    const f = vi.fn(async () => new Response(JSON.stringify(chart([10, 11])), { status: 200 }));
    vi.stubGlobal('fetch', f);
    const resp = await handleRequest(req('/bars?t=brk.b'), env);
    expect(resp.headers.get('Access-Control-Allow-Origin')).toBe('*');
    const r = await resp.json();
    expect(r.symbol).toBe('BRK.B');
    expect(r.bars.c).toEqual([10, 11]);
    expect(f.mock.calls[0][0]).toContain('/BRK-B?range=1y&interval=1d');
  });
  it('reports upstream errors as JSON, never throws', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => new Response('x', { status: 429 })));
    expect((await (await handleRequest(req('/bars?t=NVDA'), env)).json()).error).toBe('rate_limited');
    vi.stubGlobal('fetch', vi.fn(async () => new Response('x', { status: 404 })));
    expect((await (await handleRequest(req('/bars?t=NVDA'), env)).json()).error).toBe('ticker_not_found');
    vi.stubGlobal('fetch', vi.fn(async () => { throw new Error('t'); }));
    expect((await (await handleRequest(req('/bars?t=NVDA'), env)).json()).error).toBe('upstream_timeout');
  });
});

// SPLIT-ADJ (2026-12-15): same fixtures and outcomes as tests/test_yahoo_splits.py (parity).
import { readFileSync } from 'node:fs';
import { splitAdjustChart } from '../src/index.js';
const fx = (s) => JSON.parse(readFileSync(new URL(`../../tests/fixtures/yahoo_splits/${s}.json`, import.meta.url), 'utf8'));

describe('splitAdjustChart', () => {
  const expected = { EMBJ: ['2026-11-16'], SPWR: ['2026-11-18'], SCCO: [], BMNR: [], MRNA: [], WBX: [], CDLR: [], AGXI: [] };
  for (const [sym, dates] of Object.entries(expected)) {
    it(`${sym}: applies only the listed splits Yahoo left unadjusted`, () => {
      const raw = fx(sym);
      const before = JSON.stringify(raw);
      const { splits } = splitAdjustChart(raw);
      expect(splits.map(s => s.d)).toEqual(dates);
      expect(JSON.stringify(raw)).toBe(before);   // input not mutated
    });
  }
  it('EMBJ bars end up on one basis (no x0.24 day), volume scaled', () => {
    const raw = fx('EMBJ');
    const b = barsFromChart(raw);
    let worst = 1;
    for (let k = 1; k < b.c.length; k++) worst = Math.max(worst, b.c[k] / b.c[k - 1], b.c[k - 1] / b.c[k]);
    expect(worst).toBeLessThan(1.15);
    const q = raw.chart.result[0].indicators.quote[0];
    expect(b.c[0]).toBeCloseTo(q.close[0] / 4, 6);
    expect(b.v[0]).toBeCloseTo(q.volume[0] * 4, 0);
    expect(splitAdjustChart(splitAdjustChart(raw).payload).splits).toEqual([]);   // idempotent
  });
  it('/bars asks for split events and returns the applied list', async () => {
    const f = vi.fn(async () => new Response(JSON.stringify(fx('SPWR')), { status: 200 }));
    vi.stubGlobal('fetch', f);
    const r = await (await handleRequest(req('/bars?t=SPWR'), env)).json();
    expect(f.mock.calls[0][0]).toContain('events=split');
    expect(r.splits).toEqual([{ d: '2026-11-18', ratio: '1:35' }]);
  });
  it('malformed input is returned untouched', () => {
    const p = {};
    expect(splitAdjustChart(p)).toEqual({ payload: p, splits: [] });
  });
});

describe('splitAdjustChart edge cases', () => {
  it('skips a split event with no date instead of throwing', () => {
    const p = fx('EMBJ');
    p.chart.result[0].events.splits.bad = { numerator: 2, denominator: 1 };
    expect(splitAdjustChart(p).splits.map(s => s.d)).toEqual(['2026-11-16']);
  });
});

describe('5-minute bars (CHART-TODAY-5M)', () => {
  const D = Date.UTC(2026, 11, 21, 5) / 1000, T = (h, m = 0, s = 0) => D + h * 3600 + m * 60 + s;   // ET midnight
  const mk = (rows, meta = {}) => ({ chart: { result: [{ meta: { gmtoffset: -18000, chartPreviousClose: 100, currentTradingPeriod: {
    pre: { start: T(4), end: T(9, 30) }, regular: { start: T(9, 30), end: T(16) }, post: { start: T(16), end: T(20) } }, ...meta },
    timestamp: rows.map(r => r[0]), indicators: { quote: [{ open: rows.map(r => r[1]), high: rows.map(r => r[2]), low: rows.map(r => r[3]), close: rows.map(r => r[4]), volume: rows.map(r => r[5]) }] } }] } });
  const rows = [[T(9, 25), 101, 102, 100, 101.5, 0], [T(9, 30), 102, 104, 101, 103, 500], [T(9, 35), 103, 105, 102, null, null], [T(9, 40), 103, 106, 103, 105, 400], [T(9, 42, 10), 107, 107, 107, 107, 0]];
  it('keeps pre-market apart, skips empty bars and folds the latest trade into its 5 minutes', () => {
    const r = dayBars(mk(rows), T(9, 43));
    expect(r).toMatchObject({ day: '2026-12-21', session: 'regular', prev: 100, npre: 1 });
    expect(r.bars).toEqual({ d: ['2026-12-21 09:25', '2026-12-21 09:30', '2026-12-21 09:40'], o: [101, 102, 103], h: [102, 104, 107], l: [100, 101, 103], c: [101.5, 103, 107], v: [0, 500, 400] });
  });
  it('ends on the official close and leaves after-hours out', () => {
    const r = dayBars(mk([[T(15, 55), 110, 111, 109, 110, 900], [T(16), 112, 112, 112, 112, 0], [T(16, 5), 113, 114, 113, 114, 0]], { regularMarketPrice: 112, regularMarketTime: T(16) }), T(17));
    expect(r.bars.d).toEqual(['2026-12-21 15:55']);
    expect([r.bars.c[0], r.bars.h[0], r.session]).toEqual([112, 112, 'post']);
  });
  it('overnight after a half day keeps after-hours trades out of the session', () => {
    const j = mk([[T(12, 55), 110, 111, 109, 110, 900], [T(13), 112, 112, 112, 112, 0], [T(13, 5), 113, 114, 113, 114, 0], [T(15, 55), 90, 90, 90, 90, 0]], { regularMarketPrice: 112, regularMarketTime: T(13) });
    const p = j.chart.result[0].meta.currentTradingPeriod;            // Yahoo already reports the next day
    for (const k of Object.keys(p)) { p[k].start += 86400; p[k].end += 86400; }
    const r = dayBars(j, T(25));
    expect(r.bars.d).toEqual(['2026-12-21 12:55']);
    expect(r.bars.c).toEqual([112]);
  });
  it('says no_bars before the first trade, and tf=5 asks for 5-minute bars, reused for a minute', async () => {
    expect(dayBars(mk([]), T(5))).toBeNull();
    const f = vi.fn(async () => new Response(JSON.stringify(mk(rows)), { status: 200 }));
    vi.stubGlobal('fetch', f);
    const resp = await handleRequest(req('/bars?t=NVDA&tf=5'), env);
    expect(f.mock.calls[0][0]).toContain('range=1d&interval=5m&includePrePost=true');
    expect(resp.headers.get('Cache-Control')).toBe('public, max-age=60');
    expect((await resp.json()).tf).toBe('5');
    vi.stubGlobal('fetch', vi.fn(async () => new Response(JSON.stringify(mk([])), { status: 200 })));
    expect((await (await handleRequest(req('/bars?t=NVDA&tf=5'), env)).json()).error).toBe('no_bars');
  });
});

describe('five days of 15-minute bars (CHART-5D)', () => {
  const day = n => Date.UTC(2026, 11, n, 5) / 1000, T = (n, h, m = 0, s = 0) => day(n) + h * 3600 + m * 60 + s;   // ET
  const mk = (rows, meta = {}) => ({ chart: { result: [{ meta: { gmtoffset: -18000, chartPreviousClose: 99,
    tradingPeriods: [[{ start: T(18, 9, 30), end: T(18, 13) }], [{ start: T(21, 9, 30), end: T(21, 16) }]], ...meta },
    timestamp: rows.map(r => r[0]), indicators: { quote: [{ open: rows.map(r => r[1]), high: rows.map(r => r[2]), low: rows.map(r => r[3]), close: rows.map(r => r[4]), volume: rows.map(r => r[5]) }] } }] } });
  const rows = [[T(18, 9, 30), 100, 102, 99, 101, 10], [T(18, 12, 45), 101, 103, 100, 102, 20], [T(18, 13), 102.5, 102.5, 102.5, 102.5, 0], [T(18, 13, 5), 90, 90, 90, 90, 5],
    [T(21, 9, 30), 104, 106, 103, 105, 30], [T(21, 9, 45), 105, 107, 104, null, null], [T(21, 10), 105, 107, 104, 106, 40], [T(21, 10, 7, 12), 108, 108, 108, 108, 0]];
  it('keeps each session to its hours, folds the close print and the latest trade in', () => {
    const r = fiveDayBars(mk(rows), T(21, 10, 7));
    expect(r).toMatchObject({ day: '2026-12-21', session: 'regular', prev: 99 });
    expect(r.bars).toEqual({ d: ['2026-12-18 09:30', '2026-12-18 12:45', '2026-12-21 09:30', '2026-12-21 10:00'],
      o: [100, 101, 104, 105], h: [102, 103, 106, 108], l: [99, 100, 103, 104], c: [101, 102.5, 105, 108], v: [10, 20, 30, 40] });
  });
  it('ends on the official close, and before the next open still reads as closed', () => {
    const r = fiveDayBars(mk(rows, { regularMarketPrice: 109, regularMarketTime: T(21, 16) }), T(22, 8));
    expect([r.bars.c[3], r.bars.h[3], r.session]).toEqual([109, 109, 'post']);
    expect(fiveDayBars(mk([]), T(21, 8))).toBeNull();
    expect(fiveDayBars({}, 1)).toBeNull();
  });
  it('keeps five of six sessions, each on its own clock', () => {
    const per = [16, 17, 18, 21, 22, 23].map((n, i) => ({ start: T(n, 9, 30) - (i < 3 ? 3600 : 0), end: T(n, 16) - (i < 3 ? 3600 : 0), gmtoffset: i < 3 ? -14400 : -18000 }));
    const r = fiveDayBars(mk(per.map((p, i) => [p.start, 100 + i, 100 + i, 100 + i, 100 + i, 1]), { tradingPeriods: per.map(p => [p]) }), T(23, 10));
    expect(r.bars.d).toEqual([17, 18, 21, 22, 23].map(n => `2026-12-${n} 09:30`));
    expect([r.prev, r.bars.c[0]]).toEqual([100, 101]);
  });
  it('tf=15 asks for five days of 15-minute bars, reused for a minute', async () => {
    const f = vi.fn(async () => new Response(JSON.stringify(mk(rows)), { status: 200 }));
    vi.stubGlobal('fetch', f);
    const resp = await handleRequest(req('/bars?t=NVDA&tf=15'), env);
    expect(f.mock.calls[0][0]).toContain('range=6d&interval=15m');
    expect(resp.headers.get('Cache-Control')).toBe('public, max-age=60');
    expect(await resp.json()).toMatchObject({ tf: '15', day: '2026-12-21' });
  });
});

describe('a month of hourly bars (CHART-HOURLY)', () => {
  const at = (n, h, m = 0) => Date.UTC(2026, 11, n, h + 5, m) / 1000;   // ET
  const per = [18, 21].map(n => [{ start: at(n, 9, 30), end: at(n, n === 18 ? 13 : 16), gmtoffset: -18000 }]);
  // Yahoo's 30-minute bars, plus a point at the close or at the latest trade.
  const ts = [at(18, 9, 30), at(18, 10), at(18, 12, 30), at(18, 13), at(21, 9, 30), at(21, 10, 30), at(21, 10, 59)], c = [98, 100, 101, 102, 104, 105, 107];
  const mk = () => ({ chart: { result: [{ meta: { gmtoffset: -18000, chartPreviousClose: 99, tradingPeriods: per }, timestamp: ts, indicators: { quote: [{ open: c, high: c, low: c, close: c, volume: c.map((_, i) => (i === 3 ? 0 : 5)) }] } }] } });
  it('one bar an hour from the open, a half day ends at 13:00, the latest trade joins its hour', () => {
    const r = fiveDayBars(mk(), at(21, 11), 21, 3600);
    expect(r.bars.d).toEqual(['2026-12-18 09:30', '2026-12-18 12:30', '2026-12-21 09:30', '2026-12-21 10:30']);
    expect(r.bars.c).toEqual([100, 102, 104, 107]);
    expect([r.prev, r.session, r.day]).toEqual([99, 'regular', '2026-12-21']);
    expect(r.bars.v).toEqual([10, 5, 5, 10]);
    expect(fiveDayBars(mk(), at(21, 11), 1, 3600)).toMatchObject({ prev: 102, bars: { c: [104, 107] } });
  });
  it('tf=60 asks for one session more than it returns, and backs off like the other intraday bars', async () => {
    const f = vi.fn(async () => new Response(JSON.stringify(mk()), { status: 200 }));
    vi.stubGlobal('fetch', f);
    const resp = await handleRequest(req('/bars?t=NVDA&tf=60'), env);
    expect(f.mock.calls[0][0]).toContain(`range=${HOUR_DAYS + 1}d&interval=30m&events=split`);
    expect(resp.headers.get('Cache-Control')).toBe('public, max-age=60');
    expect(await resp.json()).toMatchObject({ tf: '60', day: '2026-12-21' });
  });
});

describe('/bars past window (LAB-LIVE)', () => {
  const now = Date.UTC(2026, 11, 23), q = s => new URLSearchParams(s);
  it('reads a window, both days included', () => {
    expect(barsWindow(q('t=X'), now)).toBe(null);
    expect(barsWindow(q('from=2024-01-02&to=2024-03-01'), now)).toEqual(
      { from: '2024-01-02', to: '2024-03-01', p1: Date.UTC(2024, 0, 2) / 1000, p2: Date.UTC(2024, 2, 2) / 1000, settled: true });
    expect(barsWindow(q('from=2026-01-02&to=2026-12-22'), now).settled).toBe(false);
  });
  it('refuses half a window, bad dates, a reversed, future or too long one', () => {
    for (const s of ['from=2024-01-02', 'to=2024-01-02', 'from=2024-1-2&to=2024-03-01', 'from=2024-02-31&to=2024-05-01',
      'from=2024-03-01&to=2024-01-02', 'from=2027-01-02&to=2027-02-02', 'from=2024-01-02&to=2026-12-01', 'from=&to=']) {
      expect(barsWindow(q(s), now), s).toBe(false);
    }
    expect(WINDOW_MAX_DAYS).toBeLessThan(1064);
  });
  it('asks Yahoo for that window, repeats it and keeps it for days', async () => {
    let asked = '';
    vi.stubGlobal('fetch', async u => { asked = String(u); return new Response(JSON.stringify(chart([10, 11]))); });
    const r = await handleRequest(req('/bars?t=NVDA&from=2024-01-02&to=2024-03-01'), env), j = await r.json();
    expect(asked).toContain(`period1=${Date.UTC(2024, 0, 2) / 1000}&period2=${Date.UTC(2024, 2, 2) / 1000}&interval=1d&events=split`);
    expect(asked).not.toContain('range=');
    expect([j.symbol, j.from, j.to, j.bars.c]).toEqual(['NVDA', '2024-01-02', '2024-03-01', [10, 11]]);
    expect(r.headers.get('Cache-Control')).toBe(`public, max-age=${WINDOW_CACHE_SECONDS}`);
  });
  it('a bad window never reaches Yahoo; a plain request is unchanged', async () => {
    const f = vi.fn(async () => new Response(JSON.stringify(chart([10, 11]))));
    vi.stubGlobal('fetch', f);
    for (const s of ['from=2024-03-01&to=2024-01-02', 'from=2024-01-02&to=2024-03-01&tf=w']) {
      expect((await (await handleRequest(req(`/bars?t=NVDA&${s}`), env)).json()).error).toBe('bad_window');
    }
    expect(f).not.toHaveBeenCalled();
    const j = await (await handleRequest(req('/bars?t=NVDA'), env)).json();
    expect('from' in j).toBe(false);
    expect(String(f.mock.calls[0][0])).toContain('range=1y');
  });
});

describe('blank finished day in the daily feed (BARS-HOLE)', () => {
  const at = (d, h, m = 0) => Date.UTC(2026, 11, d, h + 5, m) / 1000;   // ET clock → epoch
  const now = at(23, 10, 20);
  const daily = () => ({ chart: { result: [{ meta: { gmtoffset: -18000, dataGranularity: '1d' }, timestamp: [at(18, 9, 30), at(21, 9, 30), at(22, 9, 30), at(23, 9, 30)],
    indicators: { quote: [{ open: [137, 145, null, 133.9], high: [141, 146, null, 136.6], low: [134, 140, null, 133.6], close: [141.2, 141.44, null, 135.3], volume: [9, 8, null, 5] }] } }] } });
  const m15 = () => ({ chart: { result: [{ meta: { gmtoffset: -18000, tradingPeriods: [[{ start: at(22, 9, 30), end: at(22, 16), gmtoffset: -18000 }]] }, timestamp: [at(22, 9, 30), at(22, 12), at(22, 15, 45)],
    indicators: { quote: [{ open: [134.44, 135, 134.5], high: [136, 136.45, 135], low: [133.89, 134, 134.4], close: [135, 134.5, 134.91], volume: [10, 20, 30] }] } }] } });
  const one = () => ({ chart: { result: [{ meta: { gmtoffset: -18000, chartPreviousClose: 134.93 }, timestamp: [at(23, 9, 30)], indicators: { quote: [{ close: [135] }] } }] } });
  it('finds only finished, recent, unsplit days', () => {
    expect(dailyHoles(daily(), now)).toEqual(['2026-12-22']);
    expect(dailyHoles(daily(), at(22, 20))).toEqual([]);                                  // still that day
    expect(dailyHoles(daily(), now + (HOLE_MAX_AGE_DAYS + 1) * 86400)).toEqual([]);       // too old
    const s = daily(); s.chart.result[0].events = { splits: { a: { date: at(23, 9, 30), numerator: 4, denominator: 1 } } };
    expect(dailyHoles(s, now)).toEqual([]);
    expect(dailyHoles({}, now)).toEqual([]);
  });
  it('leaves the payload alone with no intraday bars for the day', () => {
    const p = daily();
    expect(fillDailyHoles(p, ['2026-12-22'], null)).toEqual({ payload: p, filled: [] });
  });
  const stub = fn => { vi.useFakeTimers({ now: now * 1000, toFake: ['Date'] }); const f = vi.fn(fn); vi.stubGlobal('fetch', f); return f; };
  afterEach(() => vi.useRealTimers());
  const ok = x => new Response(JSON.stringify(x), { status: 200 });
  it('/bars rebuilds the day, with the official close', async () => {
    stub(async u => ok(u.includes('range=6d') ? m15() : u.includes('range=1d') ? one() : daily()));
    const r = await (await handleRequest(req('/bars?t=NVDA'), env)).json();
    expect(r.filled).toEqual(['2026-12-22']);
    expect(r.bars.d).toEqual(['2026-12-18', '2026-12-21', '2026-12-22', '2026-12-23']);
    expect(['o', 'h', 'l', 'c', 'v'].map(k => r.bars[k][2])).toEqual([134.44, 136.45, 133.89, 134.93, 60]);
  });
  it('falls back to the last 15-minute price, then to dropping the day', async () => {
    stub(async u => (u.includes('range=6d') ? ok(m15()) : u.includes('range=1d') ? new Response('x', { status: 500 }) : ok(daily())));
    expect((await (await handleRequest(req('/bars?t=NVDA'), env)).json()).bars.c[2]).toBe(134.91);
    stub(async u => (u.includes('interval=15m') ? new Response('x', { status: 429 }) : ok(daily())));
    const r = await (await handleRequest(req('/bars?t=NVDA'), env)).json();
    expect(r.bars.d).toEqual(['2026-12-18', '2026-12-21', '2026-12-23']);
    expect(r.filled).toBeUndefined();
  });
  it('asks Yahoo once when nothing is blank', async () => {
    const p = daily(); p.chart.result[0].indicators.quote[0].close[2] = 134.93;
    const f = stub(async () => ok(p));
    await handleRequest(req('/bars?t=NVDA'), env);
    expect(f).toHaveBeenCalledTimes(1);
  });
});
