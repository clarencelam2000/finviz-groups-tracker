// SIGNAL-NEAR-ALERT: a push the evening one of his stocks turns on a tested edge.
import { describe, it, expect, beforeEach } from "vitest";
import { makeD1 } from "./helpers/d1.js";
import worker from "../src/index.js";
import { subscribePush } from "../src/push.js";
import { addWatch, patchWatch, listWatch } from "../src/watchlist.js";
import { signalRun, validateSignals, isCurrent, buildSignalPushPayload, SIGNAL_NAMES_MAX } from "../src/signalPush.js";

const D = "2026-12-30", EVENING = new Date("2026-12-30T22:40:00Z");
const it1 = (t, edge = "Early leader", close = null) => ({ t, edge, text: "over $10, stop $9", close });

describe("pure parts", () => {
  it("one name says the edge, the entry, whose list, the odds and the Nasdaq", () => {
    const p = JSON.parse(buildSignalPushPayload([{ ...it1("NAVN", "Off the Top 30, coming back", 72), tag: "Focus" }], { below: 11.9, zone: true }, "x"));
    expect(p.title).toBe("NAVN turned on: Off the Top 30, coming back");
    expect(p.body).toBe("Over $10, stop $9. On your Focus list. Close the evening before, 72 in 100. Nasdaq 11.9% below its high, inside the 4–15% zone.");
    expect(p.url).toBe("#today");
  });
  it("several names are listed, the rest counted, and a push stays small", () => {
    const hits = Array.from({ length: SIGNAL_NAMES_MAX + 2 }, (_, i) => ({ ...it1(`S${i}`), text: "x".repeat(160), tag: "held" }));
    const s = buildSignalPushPayload(hits, null, "x"), p = JSON.parse(s);
    expect(p.title).toBe("6 of your names turned on tonight");
    expect(p.body).toMatch(/\+2 more\.$/);
    expect(new TextEncoder().encode(s).length).toBeLessThan(3000);
    const two = JSON.parse(buildSignalPushPayload([{ ...it1("A"), tag: "held" }, { ...it1("A", "Gap trade"), tag: "held" }], null, "x"));
    expect(two.title).toBe("A turned on 2 edges");
    expect(two.body).toBe("A (held) Early leader: over $10, stop $9; also Gap trade: over $10, stop $9.");
  });
  it("stays under the Web Push limit with every edge on every name", () => {
    const hits = ["A", "B", "C", "D"].flatMap((t) => Array.from({ length: 10 }, (_, i) => ({ t, tag: "held", edge: `E${i}`, text: "é".repeat(160), close: null })));
    const s = buildSignalPushPayload(hits, { below: 5, zone: true }, "x");
    expect(new TextEncoder().encode(s).length).toBeLessThan(2500);
    expect(JSON.parse(s).body).toMatch(/é… Nasdaq 5\.0% below/);
  });
  it("last evening's list counts until the next open", () => {
    const at = (t) => isCurrent(D, new Date(t));
    expect([at("2026-12-30T22:40:00Z"), at("2026-12-31T04:00:00Z"), at("2026-12-31T14:29:00Z")]).toEqual([true, true, true]);
    expect([at("2026-12-31T14:30:00Z"), at("2027-01-01T01:00:00Z"), at("2027-01-04T10:00:00Z")]).toEqual([false, false, false]);
    expect(isCurrent("2026-12-31", new Date("2027-01-02T18:00:00Z"))).toBe(true);   // a holiday, then a Saturday
  });
  it("refuses a malformed post", () => {
    const ok = { date: D, qqq: null, items: [it1("BRK-B")] };
    expect(validateSignals(ok).ok).toBe(true);
    for (const b of [null, { ...ok, date: "x" }, { ...ok, items: "x" }, { ...ok, items: [it1("bad ticker")] }, { ...ok, items: [{ ...it1("A"), text: "y".repeat(161) }] }, { ...ok, items: [it1("A", "e", 101)] }]) expect(validateSignals(b).ok).toBe(false);
  });
});

describe("signalRun", () => {
  let db, sent;
  const run = (items, over = {}) => signalRun(db, { date: D, qqq: null, items }, { vapid: {}, now: EVENING, sendPushFn: async (s, v, p) => (sent.push(JSON.parse(p)), { ok: true }), ...over });
  const hold = (ticker, state = "open") =>
    db.prepare(`INSERT INTO positions (trade_id, user_id, ticker, state, entry_date, entry_price, initial_stop, current_stop, meta) VALUES (?, 'owner', ?, ?, '2026-12-01', 10, 9, 9, '{"source":"picks"}')`).bind(`t-${ticker}`, ticker, state).run();
  beforeEach(async () => {
    db = makeD1(); sent = [];
    await subscribePush(db, "owner", { endpoint: "https://push/1", p256dh: "a", auth: "b" });
    await addWatch(db, { user_id: "owner", ticker: "NAVN", tier: "focus", note: "keep me", now: EVENING });
    await addWatch(db, { user_id: "owner", ticker: "BRK.B", tier: "later", now: EVENING });
    await hold("AMC"); await hold("OLD", "closed");
  });

  it("sends only his names, held first, and nothing on a quiet evening", async () => {
    expect(await run([it1("ZZZ"), it1("OLD")])).toMatchObject({ hits: 0, pushed: 0 });
    expect(sent).toEqual([]);
    expect(await run([it1("ZZZ"), it1("BRK-B"), it1("NAVN"), it1("AMC")])).toMatchObject({ hits: 3, pushed: 1 });
    expect(sent[0].body).toMatch(/^AMC \(held\).*NAVN \(Focus\).*BRK\.B \(Later\)/);
    expect(sent[0].body).not.toMatch(/ZZZ|OLD/);
  });
  it("a second run the same evening sends only what is new, and keeps the row's other notes", async () => {
    await run([it1("NAVN"), it1("AMC")]);
    expect(await run([it1("NAVN"), it1("AMC")])).toMatchObject({ pushed: 0 });
    expect(await run([it1("NAVN"), it1("NAVN", "Gap trade"), it1("AMC")])).toMatchObject({ hits: 1, pushed: 1 });
    expect(sent[1].title).toBe("NAVN turned on: Gap trade");
    expect(await run([it1("NAVN", "Gap trade")])).toMatchObject({ pushed: 0 });
    const w = (await listWatch(db, "owner")).find((x) => x.ticker === "NAVN");
    expect(w.meta).toMatchObject({ tier: "focus", note: "keep me", sig: { date: D } });
    expect(JSON.parse((await db.prepare("SELECT meta FROM positions WHERE ticker = 'AMC'").first()).meta)).toMatchObject({ source: "picks", sig: { date: D, sent: ["Early leader"] } });
  });
  it("a damaged or empty meta doesn't make the push repeat", async () => {
    await db.prepare("UPDATE positions SET meta = '{broken' WHERE ticker = 'AMC'").run();
    await db.prepare("UPDATE watchlist SET meta = NULL WHERE ticker = 'BRK.B'").run();
    const items = [it1("AMC"), it1("BRK-B"), it1("NAVN")];
    expect(await run(items)).toMatchObject({ hits: 3, pushed: 1 });
    expect(await run(items)).toMatchObject({ hits: 0, pushed: 0 });
  });
  it("held and watched is one line", async () => {
    await addWatch(db, { user_id: "owner", ticker: "AMC", tier: "focus", now: EVENING });
    expect(await run([it1("AMC")])).toMatchObject({ hits: 1 });
    expect(sent[0].body).toMatch(/You hold it/);
  });
  it("tries again after a failed send, and drops a dead device", async () => {
    expect(await run([it1("AMC")], { sendPushFn: async () => { throw new Error("x"); } })).toMatchObject({ hits: 1, pushed: 0 });
    expect(await run([it1("AMC")])).toMatchObject({ pushed: 1 });
    await run([it1("NAVN")], { sendPushFn: async () => ({ gone: true }) });
    expect((await db.prepare("SELECT COUNT(*) AS n FROM push_subscriptions").first()).n).toBe(0);
  });
  it("a removed watch and an old list stay quiet", async () => {
    const w = (await listWatch(db, "owner")).find((x) => x.ticker === "NAVN");
    await patchWatch(db, { user_id: "owner", id: w.id, remove: true, now: EVENING });
    expect(await run([it1("NAVN")])).toMatchObject({ hits: 0 });
    expect(await run([it1("AMC")], { now: new Date("2026-12-31T15:00:00Z") })).toMatchObject({ stale: true, pushed: 0 });
  });
  it("the route needs the service token and gives no count of his names away", async () => {
    const env = { POSITIONS_DB: db, POSITIONS_INGEST_TOKEN: "ingest-token", POSITIONS_SESSION_SECRET: "s" };
    const go = (token, body) => worker.fetch(new Request("https://x/signals/night", { method: "POST", headers: { authorization: `Bearer ${token}`, "content-type": "application/json" }, body: JSON.stringify(body) }), env);
    expect((await go("nope", {})).status).toBe(401);
    expect((await go("ingest-token", { date: "x" })).status).toBe(400);
    const r = await go("ingest-token", { date: D, items: [it1("AMC")] });
    expect([r.status, await r.json()]).toEqual([200, { ok: true, items: 1 }]);
  });
});
