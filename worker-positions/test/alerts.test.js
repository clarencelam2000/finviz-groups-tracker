// ALERTS-PAGE + MARKET-PUSH: what each alert last did, a test push, and the evening the market read switches.
import { describe, it, expect, beforeEach } from "vitest";
import { makeD1 } from "./helpers/d1.js";
import { handleRequest } from "../src/index.js";
import { subscribePush, buildExitPushPayload, buildPreClosePushPayload } from "../src/push.js";
import { alertStatus, sendTest } from "../src/alerts.js";
import { marketRun, validateMarket, logSent } from "../src/marketPush.js";
import { validateSignals } from "../src/signalPush.js";
import { putScan, applyScanResults, validateScanPut, listScans } from "../src/scans.js";

const D = "2026-12-30", EVENING = new Date("2026-12-30T22:40:00Z"), E1 = "https://push/1";
const market = { title: "Nasdaq left the 4–15% zone: 3.8% below its high", body: "Since 2018 …" };
let db, sent;
const send = (r = { ok: true }) => async (s, v, p) => (sent.push({ to: s.endpoint, ...JSON.parse(p) }), r);
beforeEach(async () => {
  db = makeD1(); sent = [];
  await subscribePush(db, "owner", { endpoint: E1, p256dh: "a", auth: "b" });
});

describe("the market switch", () => {
  const run = (over = {}, r) => marketRun(db, { date: D, market }, { vapid: {}, now: EVENING, sendPushFn: send(r), ...over });
  it("goes out once an evening, to every device", async () => {
    await subscribePush(db, "owner", { endpoint: "https://push/2", p256dh: "a", auth: "b" });
    expect(await run()).toEqual({ pushed: 1 });
    expect(await run()).toEqual({ pushed: 0 });
    expect(sent.map((s) => s.to)).toEqual([E1, "https://push/2"]);
    expect(sent[0]).toMatchObject({ ...market, url: "#today", tag: `finviz-market-${D}` });
  });
  it("a failed send is tried again on the evening's second run; a dead device is dropped", async () => {
    expect(await run({}, { ok: false })).toEqual({ pushed: 0 });
    expect(await run()).toEqual({ pushed: 1 });
    const other = makeD1();
    await subscribePush(other, "owner", { endpoint: E1, p256dh: "a", auth: "b" });
    await marketRun(other, { date: D, market }, { vapid: {}, now: EVENING, sendPushFn: send({ gone: true }) });
    expect((await alertStatus(other, "owner")).devices).toBe(0);
  });
  it("says nothing without a switch, without keys, or once the next session has opened", async () => {
    expect(await marketRun(db, { date: D, market: null }, { vapid: {}, now: EVENING, sendPushFn: send() })).toEqual({ pushed: 0 });
    expect(await run({ vapid: null })).toEqual({ pushed: 0 });
    expect(await run({ now: new Date("2026-12-31T14:30:00Z") })).toEqual({ pushed: 0 });
    expect(sent).toEqual([]);
  });
  it("refuses malformed words, and an evening's post may leave them out", () => {
    expect(validateMarket(undefined)).toBe(null);
    for (const m of ["x", {}, { title: "t" }, { ...market, body: "y".repeat(401) }]) expect(validateMarket(m)).toBe(false);
    const post = { date: D, items: [] };
    expect(validateSignals(post).value.market).toBe(null);
    expect(validateSignals({ ...post, market }).value.market).toEqual(market);
    expect(validateSignals({ ...post, market: {} }).ok).toBe(false);
  });
});

describe("status", () => {
  it("never sent is null; each kind then shows its own last date", async () => {
    expect(await alertStatus(db, "owner")).toEqual({ devices: 1, last: { positions: null, levels: null, signals: null, scans: null, gap: null, market: null } });
    const watch = (t, meta) => db.prepare(`INSERT INTO watchlist (user_id, ticker, sessions_remaining, created_at, meta) VALUES ('owner', ?, 5, 'x', ?)`).bind(t, meta).run();
    await watch("A", JSON.stringify({ alerts: { date: "2026-12-29", sent: ["high"] } }));
    await watch("B", JSON.stringify({ alerts: { date: "2026-12-30", sent: ["low"] }, sig: { date: "2026-12-28", sent: ["x"] } }));
    await watch("C", "not json");
    await logSent(db, "owner", "2026-12-24", "gap_push_sent", EVENING);
    await logSent(db, "owner", D, "market_push_sent", EVENING);
    await logSent(db, "owner", "2026-12-28", "preclose_push_sent", EVENING);
    await logSent(db, "owner", "2026-12-22", "push_sent", EVENING);
    await logSent(db, "someone", "2027-01-05", "push_sent", EVENING);
    const scan = (id, tested, d) => db.prepare(`INSERT INTO saved_scans (user_id, id, name, scr_json, scr_key, alert, last_push_date, updated_at) VALUES ('owner', ?, 'x', ?, 'k', 1, ?, 'x')`).bind(id, JSON.stringify({ tested }), d).run();
    await scan("s1", ["gapcalm"], "2026-12-29");
    await scan("s2", [], "2026-12-21");
    expect((await alertStatus(db, "owner")).last).toEqual({ positions: "2026-12-28", levels: "2026-12-30", signals: "2026-12-28", scans: "2026-12-21", gap: "2026-12-29", market: D });
  });
  it("both routes need the owner's sign-in", async () => {
    const env = { POSITIONS_DB: db, POSITIONS_SESSION_SECRET: "x".repeat(32) };
    for (const [p, method] of [["/push/status", "GET"], ["/push/test", "POST"]]) expect((await handleRequest(new Request(`https://w${p}`, { method }), env)).status).toBe(401);
  });
});

describe("a test push", () => {
  const go = (ep = E1, r, vapid = {}) => sendTest(db, "owner", ep, { vapid, now: EVENING, sendPushFn: send(r) });
  it("goes to the asking phone only", async () => {
    await subscribePush(db, "owner", { endpoint: "https://push/2", p256dh: "a", auth: "b" });
    expect(await go()).toEqual({ ok: true });
    expect(sent.map((s) => s.to)).toEqual([E1]);
  });
  it("says why it didn't", async () => {
    expect(await go("https://push/none")).toEqual({ ok: false, reason: "unknown" });
    expect(await go(E1, undefined, null)).toEqual({ ok: false, reason: "off" });
    expect(await go(E1, { ok: false, status: 403 })).toEqual({ ok: false, reason: "refused" });
    expect(await go(E1, { gone: true })).toEqual({ ok: false, reason: "gone" });
    expect(await go()).toEqual({ ok: false, reason: "unknown" });
  });
});

describe("no alert wipes another off the lock screen", () => {
  it("two exits in one run have their own tags", () => {
    const tag = (f, t, over = {}) => JSON.parse(f({ ticker: t, ...over })).tag;
    for (const f of [buildExitPushPayload, buildPreClosePushPayload]) expect(tag(f, "AAA")).not.toBe(tag(f, "BBB"));
    expect(tag(buildPreClosePushPayload, "AAA", { severity: "close" })).not.toBe(tag(buildPreClosePushPayload, "BBB", { severity: "close" }));
  });
});

describe("a scan's first evening", () => {
  const put = (over = {}) => validateScanPut("s1", { name: "x", scr: { ttMin: 8 }, scr_key: "k", alert: true, updated_at: "2026-12-30T20:00:00Z", ...over });
  const night = () => applyScanResults(db, { radar_date: D, coverage: 1, results: [{ user_id: "owner", id: "s1", scr_key: "k", syms: ["AAA", "NEW"], carry: [] }] }, { vapid: {}, sendPushFn: send() });
  it("pushes what is new against what the app showed when it went on", async () => {
    await putScan(db, "owner", put({ seen: { date: "2026-12-29", syms: ["AAA", "AAA"] } }).value);
    expect(await night()).toMatchObject({ evaluated: 1, baselined: 0, pushed: 1 });
    expect(sent[0].body).toBe("x: 1 new (NEW) · 2 match");
  });
  it("off then on again takes the new list, and without one the first evening is the baseline", async () => {
    await putScan(db, "owner", put({ seen: { date: "2026-12-28", syms: ["OLD"] } }).value);
    await putScan(db, "owner", put({ alert: false, updated_at: "2026-12-30T20:01:00Z" }).value);
    await putScan(db, "owner", put({ updated_at: "2026-12-30T20:02:00Z", seen: { date: "2026-12-29", syms: ["AAA"] } }).value);
    expect((await listScans(db, "owner"))[0]).toMatchObject({ last_date: "2026-12-29", last_syms: ["AAA"] });
    await putScan(db, "owner", put({ scr_key: "k2", updated_at: "2026-12-30T20:03:00Z" }).value);
    expect((await listScans(db, "owner"))[0].last_syms).toBe(null);
  });
  it("refuses a bad list", () => {
    for (const seen of ["x", { date: "x", syms: [] }, { date: D, syms: ["<b>"] }]) expect(put({ seen }).ok).toBe(false);
  });
});
