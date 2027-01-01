// LIVE-CROSS-PUSH: pushes when a watched stock crosses its level.
import { describe, it, expect, beforeEach } from "vitest";
import { makeD1 } from "./helpers/d1.js";
import worker from "../src/index.js";
import { subscribePush } from "../src/push.js";
import { addWatch, patchWatch, listWatch } from "../src/watchlist.js";
import { crossings, buildLevelPushPayload, etMinutes, levelRun, LEVEL_NAMES_MAX, prevSession } from "../src/levels.js";

const VAPID = { publicKey: "pk", privateKey: "sk", contactEmail: "x@example.com" };
const TODAY = "2026-12-30", NOW = new Date("2026-12-30T15:00:00Z"); // Wed 10:00 ET
const BAR = { trade_date: "2026-12-29", close: 100, high: 102, low: 98, sma20: 101, sma50: 95 };
const quote = (last, high, low, over = {}) => ({ date: TODAY, prevClose: 100, reg: { last, high, low }, ...over });
const focus = (over = {}) => ({ meta: '{"tier":"focus"}', level_type: null, level_value: null, ...over });
const keys = (w, q, bar = BAR) => crossings(w, bar, q, TODAY).map((x) => x.key);

describe("crossings", () => {
  it("reads the prior high and the undercut of the prior low, for Focus only", () => {
    expect(crossings(focus(), BAR, quote(102.5, 102.6, 99), TODAY)).toEqual([{ key: "high", tx: "over prior high 102.00", level: 102, px: 102.5 }]);
    expect(keys(focus(), quote(102, 102, 98))).toEqual([]);              // touched, not crossed
    expect(keys(focus(), quote(97.5, 99, 97))).toEqual([]);              // under it, not back over
    expect(keys(focus(), quote(98.5, 99, 97))).toEqual(["low"]);
    expect(keys(focus({ meta: '{"tier":"ready"}' }), quote(103, 103, 97))).toEqual([]);
  });
  it("reads the owner's own level on any list, only when yesterday closed on the other side", () => {
    const w = (level_type, level_value = null) => ({ meta: null, level_type, level_value });
    expect(keys(w("above", 103), quote(103.2, 103.5, 99))).toEqual(["level:above:103"]);
    expect(keys(w("above", 103), quote(101, 106, 99))).toEqual([]);       // back under: a level set after the spike stays quiet
    expect(keys(w("above", 99), quote(103, 103.5, 99))).toEqual([]);
    expect(keys(w("below", 97), quote(96.7, 99, 96.5))).toEqual(["level:below:97"]);
    expect(keys(w("reclaim_20ma"), quote(101.5, 102, 99))).toEqual(["level:reclaim_20ma:"]);
    expect(keys(w("reclaim_50ma"), quote(101.5, 102, 99))).toEqual([]);
  });
  it("says nothing on a stale bar, a split, a holiday or a failed quote", () => {
    const hit = quote(103, 103, 97);
    expect(keys(focus(), hit, { ...BAR, trade_date: "2026-12-28" })).toEqual([]);   // a night the quote job missed
    expect(keys(focus(), hit)).toEqual(["high", "low"]);
    expect(keys(focus(), { ...hit, prevClose: 101 })).toEqual([]);
    expect(keys(focus(), { ...hit, date: "2026-12-29" })).toEqual([]);
    expect(keys(focus(), hit, { ...BAR, trade_date: TODAY })).toEqual([]);
    expect(keys(focus(), { error: "rate_limited" })).toEqual([]);
    expect(keys(focus(), { ...hit, reg: null })).toEqual([]);
  });
});

it("payload: one stock names itself, many are counted, and it opens My list", () => {
  const x = { ticker: "MCK", tx: "over prior high 1102.94", px: 1105.2 };
  expect(JSON.parse(buildLevelPushPayload([x], "a"))).toEqual({ title: "MCK over prior high 1102.94", body: "Now 1105.20.", tag: "finviz-level-a", url: "#morning/watchlist" });
  const many = JSON.parse(buildLevelPushPayload(Array.from({ length: LEVEL_NAMES_MAX + 2 }, (_, i) => ({ ...x, ticker: `T${i}` })), "a"));
  expect(many.title).toBe("7 watched stocks crossed a level");
  expect(many.body).toMatch(/\+2 more$/);
});

describe("levelRun", () => {
  let db, sent, asked;
  const send = async (sub, v, p) => (sent.push(JSON.parse(p)), { ok: true });
  const lookup = (q) => ({ fetch: async (u) => (asked.push(new URL(u).searchParams.get("t")), new Response(JSON.stringify({ quotes: q }))) });
  const run = (q, over = {}) => levelRun(db, { lookup: lookup(q), vapid: VAPID, now: NOW, sendPushFn: send, ...over });
  const bar = (t) =>
    db.prepare(`INSERT INTO ticker_quotes (ticker, trade_date, close, high, low, raw, collected_at) VALUES (?, '2026-12-29', 100, 102, 98, '{}', 'x')`).bind(t).run();
  beforeEach(async () => {
    db = makeD1();
    sent = [];
    asked = [];
    await subscribePush(db, "owner", { endpoint: "https://push/1", p256dh: "a", auth: "b" });
    for (const [ticker, tier] of [["AAA", "focus"], ["BBB", "ready"], ["CCC", "focus"]]) {
      await addWatch(db, { user_id: "owner", ticker, tier, note: "keep me", now: NOW });
      await bar(ticker);
    }
  });

  it("pushes a crossing once a day, keeps the list and note, and sends a later one on its own", async () => {
    const q = { AAA: quote(103, 103, 99), CCC: quote(101, 101, 99) };
    expect(await run(q)).toMatchObject({ watched: 2, priced: 2, crossed: 1, pushed: 1 });
    expect(asked).toEqual(["CCC,AAA"]);
    expect(sent[0].title).toBe("AAA over prior high 102.00");
    expect(await run(q)).toMatchObject({ crossed: 0, pushed: 0 });
    expect((await listWatch(db, "owner")).find((w) => w.ticker === "AAA").meta).toMatchObject({ tier: "focus", note: "keep me", alerts: { date: TODAY, sent: ["high"] } });
    await run({ ...q, CCC: quote(98.5, 101, 97) });
    expect(sent.map((s) => s.title)).toEqual(["AAA over prior high 102.00", "CCC undercut, back over prior low 98.00"]);
  });
  it("tries again after a failed send", async () => {
    const q = { AAA: quote(103, 103, 99) };
    expect(await run(q, { sendPushFn: async () => ({ ok: false }) })).toMatchObject({ crossed: 1, pushed: 0 });
    expect(await run(q)).toMatchObject({ pushed: 1 });
  });
  it("a level moved up after it went alerts again", async () => {
    const id = (await listWatch(db, "owner")).find((x) => x.ticker === "BBB").id;
    const move = (v) => patchWatch(db, { user_id: "owner", id, level_type: "above", level_value: v, now: NOW });
    await move(103);
    expect(await run({ BBB: quote(104, 104, 99) })).toMatchObject({ pushed: 1 });
    await move(106);
    expect(await run({ BBB: quote(104, 104, 99) })).toMatchObject({ pushed: 0 });
    expect(await run({ BBB: quote(107, 107, 99) })).toMatchObject({ pushed: 1 });
    expect(sent[1].title).toBe("BBB over your 106.00");
  });
  it("a removed or moved stock goes quiet", async () => {
    const [w] = (await listWatch(db, "owner")).filter((x) => x.ticker === "AAA");
    await patchWatch(db, { user_id: "owner", id: w.id, tier: "later", now: NOW });
    expect(await run({ AAA: quote(103, 103, 99) })).toMatchObject({ watched: 1, crossed: 0 });
  });
  it("prices nothing outside market hours, at the weekend, or with no device to push to", async () => {
    for (const t of ["2026-12-30T14:30:00Z", "2026-12-30T21:05:00Z", "2027-01-02T15:00:00Z"]) expect((await run({}, { now: new Date(t) })).idle).toBe(true);
    await db.prepare("DELETE FROM push_subscriptions").run();
    expect(await run({})).toMatchObject({ watched: 0 });
    expect(asked).toEqual([]);
  });
  it("survives a lookup failure and is wired to the schedule", async () => {
    expect(await run({}, { lookup: { fetch: async () => { throw new Error("x"); } } })).toMatchObject({ priced: 0, pushed: 0 });
    let p;
    await worker.scheduled({ scheduledTime: +new Date("2027-01-02T15:00:00Z") }, { POSITIONS_DB: db }, { waitUntil: (x) => (p ??= x) });   // the level run is handed over first
    await expect(p).resolves.toBeUndefined();
  });
});

it("the session before skips weekends and holidays", () => {
  expect(["2026-12-30", "2026-12-28", "2027-01-04"].map(prevSession)).toEqual(["2026-12-29", "2026-12-24", "2026-12-31"]);
});

it("New York time follows the clock change", () => {
  expect(etMinutes(new Date("2026-12-30T14:35:00Z")).mins).toBe(575);
  expect(etMinutes(new Date("2026-07-01T13:35:00Z")).mins).toBe(575);
});
