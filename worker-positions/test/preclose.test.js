import { describe, it, expect, beforeEach } from "vitest";
import { makeD1 } from "./helpers/d1.js";
import { handleRequest } from "../src/index.js";
import { mintToken } from "../src/auth.js";
import { computePreCloseAdvisory, readPreCloseAdvisory, PRECLOSE_SEVERITY, day1Fact } from "../src/preclose.js";
import { etDateStr } from "../src/time.js";

// ── Fixture helpers (mirrors test/sweep.test.js's quoteRow/pctForLevel conventions) ─────────────

// Inverse of advance.js's recoverMaLevel(close, pct) = close / (1 + pct/100).
function pctForLevel(close, level) {
  return `${((close / level - 1) * 100).toFixed(6)}%`;
}

// A single provisional bar in the SAME shape validateIngestBatch() produces per row — i.e. NO
// trade_date on the row itself (trade_date is a batch-level field; see src/preclose.js header for
// why computePreCloseAdvisory stamps it back on before calling normalizeBar()).
function quote({ ticker = "AAPL", close, sma20, sma50, low, high, open, prev_close, atr = 2 }) {
  const raw = { Ticker: ticker };
  if (sma20 != null && close != null) raw.SMA20 = pctForLevel(close, sma20);
  if (sma50 != null && close != null) raw.SMA50 = pctForLevel(close, sma50);
  return {
    ticker,
    prev_close: prev_close ?? close,
    open: open ?? close,
    high: high ?? close,
    low: low ?? close,
    close,
    atr,
    raw: JSON.stringify(raw),
  };
}

function seedPos(db, overrides = {}) {
  return db._seedPosition({
    ticker: "AAPL",
    user_id: "owner",
    state: "open",
    entry_date: "2026-08-01",
    entry_price: 100,
    initial_stop: 90,
    stop_basis: "manual",
    initial_qty: 100,
    profit_floor: 90,
    current_stop: 90,
    trail_basis: "20ma",
    remaining_qty: 100,
    caution_flag: 0,
    meta: "{}",
    ...overrides,
  });
}

describe("computePreCloseAdvisory", () => {
  let db;
  beforeEach(() => {
    db = makeD1();
  });

  it("1. act signal: a bar whose low is below the stop -> stop_hit, ref_level = the rule stop", async () => {
    seedPos(db, { initial_stop: 95, profit_floor: 95, current_stop: 95 });
    const result = await computePreCloseAdvisory(db, {
      quotes: [quote({ close: 100, sma20: 90, sma50: 80, low: 94, open: 101 })],
      trade_date: "2026-08-20",
    });
    expect(result).toEqual({ trade_date: "2026-08-20", users: 1, checked: 1, flagged: 1 });

    const row = await readPreCloseAdvisory(db, "owner", "2026-08-20");
    expect(row.n_checked).toBe(1);
    expect(row.n_flagged).toBe(1);
    expect(row.items).toHaveLength(1);
    expect(row.items[0]).toMatchObject({
      ticker: "AAPL",
      category: "exit",
      severity: "act",
      signal: "stop_hit",
      ref_level: 95,
      price: 100,
    });
    expect(PRECLOSE_SEVERITY.stop_hit).toBe("act");
  });

  it("2. close-decided signal: close_below_50ma -> severity close, correct ref_level (sma50)", async () => {
    // sma20 must stay ABOVE the close too, or the 20MA rule (checked after the 50MA rule but not
    // reached since 50MA returns first) would confuse the fixture's intent — keep both below close
    // so close_below_50ma (checked first) is the one that fires.
    seedPos(db, { current_stop: 70 }); // stop well below close/low so stop_hit doesn't pre-empt it
    const result = await computePreCloseAdvisory(db, {
      quotes: [quote({ close: 95, sma20: 100, sma50: 100, low: 94, open: 96 })],
      trade_date: "2026-08-20",
    });
    expect(result.flagged).toBe(1);
    const row = await readPreCloseAdvisory(db, "owner", "2026-08-20");
    expect(row.items[0].signal).toBe("close_below_50ma");
    expect(row.items[0].severity).toBe("close");
    expect(row.items[0].ref_level).toBeCloseTo(100, 5);
  });

  it("2b. every close-type exit is severity close and carries the line it is measured against", async () => {
    seedPos(db, { ticker: "TWO", caution_flag: 1, meta: JSON.stringify({ config: { TWO_CLOSE_EXIT: 2 } }) });
    seedPos(db, { ticker: "PLAIN", caution_flag: 1 }); // standard rules: no two-close exit
    seedPos(db, { ticker: "CRASH" });
    seedPos(db, { ticker: "SWITCH", meta: JSON.stringify({ config: { TWO_CLOSE_EXIT: 999, EXIT_SWITCH_R: 5 } }) });
    await computePreCloseAdvisory(db, {
      quotes: [
        quote({ ticker: "TWO", close: 99, sma20: 100, sma50: 95 }),
        quote({ ticker: "PLAIN", close: 99, sma20: 100, sma50: 95 }),
        quote({ ticker: "CRASH", close: 97, sma20: 96, sma50: 95, prev_close: 104 }),
        quote({ ticker: "SWITCH", close: 99, sma20: 100, sma50: 95 }),
      ],
      trade_date: "2026-08-20",
    });
    const items = Object.fromEntries((await readPreCloseAdvisory(db, "owner", "2026-08-20")).items.map((i) => [i.ticker, i]));
    expect(items.TWO).toMatchObject({ signal: "two_close_below_20ma", severity: "close" });
    expect(items.PLAIN).toBeUndefined();
    expect(items.TWO.ref_level).toBeCloseTo(100, 4);
    expect(items.CRASH).toMatchObject({ signal: "severe_breakdown", severity: "close", ref_level: null });
    expect(items.SWITCH).toMatchObject({ signal: "close_below_20ma", severity: "close" });
    expect(items.SWITCH.ref_level).toBeCloseTo(100, 4);
  });

  it("2c. no quote or no moving averages -> an 'unchecked' line instead of a silent all-clear", async () => {
    seedPos(db, { ticker: "NOQUOTE" });
    seedPos(db, { ticker: "NOMA" });
    const res = await computePreCloseAdvisory(db, { quotes: [quote({ ticker: "NOMA", close: 101 })], trade_date: "2026-08-20" });
    expect(res.flagged).toBe(0);
    const { items } = await readPreCloseAdvisory(db, "owner", "2026-08-20");
    expect(items.map((i) => [i.ticker, i.category, i.missing]).sort()).toEqual([["NOMA", "unchecked", "moving averages"], ["NOQUOTE", "unchecked", "price"]]);
  });

  it("2c2. 'unchecked' asks only for what the trade's own rules read", async () => {
    seedPos(db, { ticker: "TOP", meta: JSON.stringify({ config: { TWO_CLOSE_EXIT: 999, PRE_WIDEN_TRAIL: "none" } }) });
    seedPos(db, { ticker: "STD" });
    seedPos(db, { ticker: "TWO", meta: JSON.stringify({ config: { TWO_CLOSE_EXIT: 2 } }) });
    const q = (ticker) => ({ ...quote({ ticker, close: 101, sma50: 95 }), sma20: null });
    await computePreCloseAdvisory(db, { quotes: [q("TOP"), q("STD"), q("TWO")], trade_date: "2026-08-20" });
    const { items } = await readPreCloseAdvisory(db, "owner", "2026-08-20");
    expect(items.map((i) => [i.ticker, i.missing])).toEqual([["TWO", "moving averages"]]); // only a two-close trade reads the 20-day
  });

  it("2d. first +3R high -> a trim line with the shares; not counted as an exit", async () => {
    seedPos(db);
    const res = await computePreCloseAdvisory(db, { quotes: [quote({ close: 128, high: 130.5, low: 125, sma20: 121, sma50: 118 })], trade_date: "2026-08-20" });
    expect(res.flagged).toBe(0);
    const { items } = await readPreCloseAdvisory(db, "owner", "2026-08-20");
    expect(items).toHaveLength(1);
    expect(items[0]).toMatchObject({ category: "trim", at_r: 3, pct: 0.15, qty: 15, price: 128 });
  });

  it("3. all-clear: a bar that signals nothing still upserts a receipt row (n_checked>=1, n_flagged=0)", async () => {
    seedPos(db, { current_stop: 80 });
    const result = await computePreCloseAdvisory(db, {
      quotes: [quote({ close: 110, sma20: 95, sma50: 90, low: 108, open: 109 })],
      trade_date: "2026-08-20",
    });
    expect(result).toEqual({ trade_date: "2026-08-20", users: 1, checked: 1, flagged: 0 });
    const row = await readPreCloseAdvisory(db, "owner", "2026-08-20");
    expect(row.n_checked).toBeGreaterThanOrEqual(1);
    expect(row.n_flagged).toBe(0);
    expect(row.items).toEqual([]);
  });

  it("4. a `closing` position is not evaluated or reported", async () => {
    seedPos(db, { state: "closing", current_stop: 200 }); // would stop-hit at any price if evaluated
    const result = await computePreCloseAdvisory(db, {
      quotes: [quote({ close: 100, sma20: 90, sma50: 80, low: 99, open: 100 })],
      trade_date: "2026-08-20",
    });
    expect(result.users).toBe(0);
    expect(result.checked).toBe(0);
    const row = await readPreCloseAdvisory(db, "owner", "2026-08-20");
    expect(row).toBeNull();
  });

  it("5. DISJOINTNESS (critical): positions/ticker_quotes are untouched by the compute", async () => {
    seedPos(db, { current_stop: 95 });
    const positionsBefore = db._positions();
    const quotesBefore = db._quotes();
    expect(quotesBefore).toEqual([]); // nothing seeded into ticker_quotes at all

    await computePreCloseAdvisory(db, {
      quotes: [quote({ close: 100, sma20: 90, sma50: 80, low: 94, open: 101 })], // triggers stop_hit
      trade_date: "2026-08-20",
    });

    const positionsAfter = db._positions();
    const quotesAfter = db._quotes();
    expect(positionsAfter).toEqual(positionsBefore); // byte-identical: state, last_advanced_date, meta, etc.
    expect(positionsAfter[0].last_advanced_date).toBeNull();
    expect(positionsAfter[0].state).toBe("open");
    expect(quotesAfter).toEqual([]); // still zero rows in ticker_quotes — no bar was ever persisted
  });

  it("6. upsert/self-heal: a second run with different bars overwrites the first (last-write-wins)", async () => {
    seedPos(db, { current_stop: 80 });
    await computePreCloseAdvisory(db, {
      quotes: [quote({ close: 110, sma20: 95, sma50: 90, low: 108, open: 109 })], // all-clear
      trade_date: "2026-08-20",
    });
    let row = await readPreCloseAdvisory(db, "owner", "2026-08-20");
    expect(row.n_flagged).toBe(0);

    await computePreCloseAdvisory(db, {
      quotes: [quote({ close: 100, sma20: 90, sma50: 80, low: 79, open: 100 })], // stop_hit this time
      trade_date: "2026-08-20",
    });
    row = await readPreCloseAdvisory(db, "owner", "2026-08-20");
    expect(row.n_flagged).toBe(1);
    expect(row.items[0].signal).toBe("stop_hit");

    // Still exactly ONE row for (owner, 2026-08-20) — the upsert didn't create a duplicate.
    const raw = await db.prepare("SELECT COUNT(*) as n FROM preclose_advisory").first();
    expect(raw.n).toBe(1);
  });

  it("7. readPreCloseAdvisory: parsed shape; unknown user/date -> null", async () => {
    seedPos(db, { current_stop: 80 });
    await computePreCloseAdvisory(db, {
      quotes: [quote({ close: 110, sma20: 95, sma50: 90, low: 108, open: 109 })],
      trade_date: "2026-08-20",
    });
    const row = await readPreCloseAdvisory(db, "owner", "2026-08-20");
    expect(row).toMatchObject({ n_checked: 1, n_flagged: 0, items: [] });
    expect(typeof row.ran_at).toBe("string");

    expect(await readPreCloseAdvisory(db, "owner", "2099-01-01")).toBeNull();
    expect(await readPreCloseAdvisory(db, "someone-else", "2026-08-20")).toBeNull();
  });

  it("9. entry-day guard: a position entered TODAY is counted but never flagged (mirrors the sweep window)", async () => {
    // The 17:30 sweep never advances a position on its own entry-day bar (barWindowStart's exclusive
    // floor — the day's low is largely pre-purchase). The advisory MUST mirror that, or it would
    // surface a false "act — stop hit" the settled engine then never confirms. Here entry_date ==
    // trade_date, and the bar's low (94) is below the stop (95): a naive compute would flag stop_hit.
    seedPos(db, { entry_date: "2026-08-20", current_stop: 95 });
    const result = await computePreCloseAdvisory(db, {
      quotes: [quote({ close: 100, sma20: 90, sma50: 80, low: 94, open: 101 })],
      trade_date: "2026-08-20",
    });
    // Counted in the book (receipt), but zero flagged — the window guard skipped evaluation.
    expect(result).toEqual({ trade_date: "2026-08-20", users: 1, checked: 1, flagged: 0 });
    const row = await readPreCloseAdvisory(db, "owner", "2026-08-20");
    expect(row.n_checked).toBe(1);
    expect(row.n_flagged).toBe(0);
    // No exit item; only the R-EXP-DAY1-FACT plain fact (close vs fill) rides along.
    expect(row.items.filter((i) => i.category !== "day1")).toEqual([]);
    expect(row.items.map((i) => i.category)).toEqual(["day1"]);
  });

  it("8. tenancy: the WHERE clause keys on user_id (single-user harness — see auth.js SINGLE_USER_ID)", async () => {
    // This worker is single-user at present (src/auth.js SINGLE_USER_ID = "owner"; makeD1()'s
    // _seedPosition also defaults user_id to "owner"), so seeding a genuinely second, independently
    // authenticated user isn't exercised elsewhere in this test suite either — flagged per the spec's
    // "comment + single-user test is acceptable" allowance. What IS asserted here: the read is scoped
    // by user_id, not just trade_date — a row for a different user_id does not leak into this read.
    seedPos(db, { current_stop: 95, user_id: "owner" });
    await computePreCloseAdvisory(db, {
      quotes: [quote({ close: 100, sma20: 90, sma50: 80, low: 94, open: 101 })],
      trade_date: "2026-08-20",
    });
    expect(await readPreCloseAdvisory(db, "owner", "2026-08-20")).not.toBeNull();
    expect(await readPreCloseAdvisory(db, "not-owner", "2026-08-20")).toBeNull();
  });
});

// ── Route-level auth-split tests (mirror the /advance and /ingest/quotes conventions) ────────────
describe("routes: POST /positions/preclose-advisory + GET /positions/preclose", () => {
  const SECRET = "test-secret-abc123-abc123-abc123";
  const PASSPHRASE = "correct horse";
  const INGEST_TOKEN = "ingest-token-super-secret-0123456789";
  let env;
  beforeEach(() => {
    env = {
      POSITIONS_SESSION_SECRET: SECRET,
      POSITIONS_AUTH_PASSPHRASE: PASSPHRASE,
      POSITIONS_INGEST_TOKEN: INGEST_TOKEN,
      ALLOWED_ORIGINS: "https://clarencelam2000.github.io",
      POSITIONS_DB: makeD1(),
    };
  });

  function req(path, { method = "GET", body, token } = {}) {
    const headers = {};
    if (token) headers.authorization = `Bearer ${token}`;
    if (body !== undefined) headers["content-type"] = "application/json";
    return new Request(`https://finviz-positions.workers.dev${path}`, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  }

  const batchBody = {
    trade_date: "2026-08-20",
    collected_at: "2026-08-20T19:40:00Z",
    quotes: [{ ticker: "AAPL", close: 100, high: 100, low: 99, open: 100, raw: { Ticker: "AAPL" } }],
  };

  it("service token can POST the advisory ingest and gets counts only", async () => {
    env.POSITIONS_DB._seedPosition({ ticker: "AAPL", state: "open", user_id: "owner", current_stop: 80 });
    const res = await handleRequest(req("/positions/preclose-advisory", { method: "POST", token: INGEST_TOKEN, body: batchBody }), env);
    expect(res.status).toBe(200);
    const body = await res.json();
    expect(body).toEqual({ trade_date: "2026-08-20", users: 1, checked: 1, flagged: 0 });
    expect(body.results).toBeUndefined();
  });

  it("service token cannot GET /positions/preclose", async () => {
    const res = await handleRequest(req("/positions/preclose", { token: INGEST_TOKEN }), env);
    expect(res.status).toBe(401);
  });

  it("owner bearer cannot POST the advisory ingest", async () => {
    const ownerToken = await mintToken(env, "owner");
    const res = await handleRequest(req("/positions/preclose-advisory", { method: "POST", token: ownerToken, body: batchBody }), env);
    expect(res.status).toBe(401);
  });

  it("owner bearer can GET /positions/preclose and gets a null-safe empty shape when nothing ran yet", async () => {
    const ownerToken = await mintToken(env, "owner");
    const res = await handleRequest(req("/positions/preclose", { token: ownerToken }), env);
    expect(res.status).toBe(200);
    expect(await res.json()).toEqual({ ran_at: null, n_checked: 0, n_flagged: 0, items: [] });
  });

  it("end-to-end: POST then GET returns the computed advisory for today's ET date", async () => {
    // entry_date in the past (2020) so it's strictly before today's trade_date — the sweep window
    // guard (barWindowStart) only evaluates a position whose entry_date < the bar's date.
    env.POSITIONS_DB._seedPosition({ ticker: "AAPL", state: "open", user_id: "owner", entry_date: "2020-01-01", current_stop: 200 }); // guaranteed stop_hit
    // Use TODAY's ET date so the GET (which always reads today) finds the row the POST wrote.
    const today = etDateStr(new Date());
    const body = { ...batchBody, trade_date: today };
    const postRes = await handleRequest(req("/positions/preclose-advisory", { method: "POST", token: INGEST_TOKEN, body }), env);
    expect(postRes.status).toBe(200);

    const ownerToken = await mintToken(env, "owner");
    const getRes = await handleRequest(req("/positions/preclose", { token: ownerToken }), env);
    expect(getRes.status).toBe(200);
    const advisory = await getRes.json();
    expect(advisory.n_flagged).toBe(1);
    // batchBody's open (100) sits below the seeded current_stop (200), so this is the honest
    // gap-down variant of the stop-hit rule (advance.js signalExit), not the plain in-range one.
    expect(advisory.items[0].signal).toBe("gap_down_below_stop");
    expect(PRECLOSE_SEVERITY.gap_down_below_stop).toBe("act");
  });

  it("malformed batch 400s (reuses validateIngestBatch)", async () => {
    const res = await handleRequest(
      req("/positions/preclose-advisory", { method: "POST", token: INGEST_TOKEN, body: { trade_date: "bad", quotes: [] } }),
      env
    );
    expect(res.status).toBe(400);
  });
});

describe("R-EXP-DAY1-FACT: day-1 close vs fill", () => {
  it("day1Fact computes R and ATR multiple from fill, initial stop and bar ATR", () => {
    const f = day1Fact({ trade_id: "t", ticker: "X", entry_price: 100, initial_stop: 95 }, { close: 98.5, atr: 2 });
    expect(f.r).toBeCloseTo(-0.3, 6);
    expect(f.atr_mult).toBeCloseTo(-0.75, 6);
    expect(f.fill).toBe(100);
    expect(f.price).toBe(98.5);
  });

  it("day1Fact leaves R/ATR null when the denominator is missing or not positive", () => {
    const f = day1Fact({ entry_price: 100, initial_stop: 100 }, { close: 101, atr: 0 });
    expect(f.r).toBeNull();
    expect(f.atr_mult).toBeNull();
    expect(day1Fact({ entry_price: null }, { close: 1 })).toBeNull();
  });

  it("a position entered today gets a day1 item, is not flagged, and no engine signal fires", async () => {
    const db = makeD1();
    const today = "2026-12-08";
    await seedPos(db, { entry_date: today, entry_price: 100, initial_stop: 90, current_stop: 90, profit_floor: 90 });
    // low below the stop: would be a false stop_hit if the engine ran on the entry-day bar.
    const res = await computePreCloseAdvisory(db, {
      quotes: [quote({ close: 97, low: 85, atr: 4 })],
      trade_date: today,
      now: new Date("2026-12-08T20:40:00Z"),
    });
    expect(res.flagged).toBe(0);
    const read = await readPreCloseAdvisory(db, "owner", today);
    expect(read.n_flagged).toBe(0);
    expect(read.items).toHaveLength(1);
    expect(read.items[0]).toMatchObject({ category: "day1", ticker: "AAPL", fill: 100, price: 97 });
    expect(read.items[0].r).toBeCloseTo(-0.3, 6);
    expect(read.items[0].atr_mult).toBeCloseTo(-0.75, 6);
  });
});
