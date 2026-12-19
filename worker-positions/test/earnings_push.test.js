import { describe, it, expect, beforeEach } from "vitest";
import { makeD1 } from "./helpers/d1.js";
import { sweep } from "../src/sweep.js";
import { subscribePush, buildEarningsPushPayload, dispatchEarningsPushes, EARNINGS_PUSH_DAYS } from "../src/push.js";

const VAPID = { publicKey: "pk", privateKey: "sk", contactEmail: "a@b.c" };
const TD = "2026-08-04";
let db;
beforeEach(async () => {
  db = makeD1();
  await subscribePush(db, "owner", { endpoint: "https://push.example/a", p256dh: "p1", auth: "a1" });
});
const ok = () => {
  const sent = [];
  const fn = async (sub, vapid, payload) => (sent.push(JSON.parse(payload)), { ok: true, status: 201, gone: false });
  return { sent, fn };
};
const run = (fn, trade_date = TD) => dispatchEarningsPushes(db, { vapid: VAPID, sendPushFn: fn, now_iso: `${trade_date}T21:35:00Z`, trade_date });
const seed = (o) => db._seedPosition({ ticker: "AAPL", state: "managing", entry_date: "2026-07-01", ...o });

describe("buildEarningsPushPayload", () => {
  it("wording for 0 / 1 / 3 days", () => {
    const p0 = JSON.parse(buildEarningsPushPayload({ ticker: "AAPL", days: 0 }));
    expect(p0.title).toBe("📅 AAPL — earnings today");
    expect(JSON.parse(buildEarningsPushPayload({ ticker: "AAPL", days: 1 })).title).toBe("📅 AAPL — earnings tomorrow");
    const p3 = JSON.parse(buildEarningsPushPayload({ ticker: "AAPL", days: 3 }));
    expect(p3.title).toBe("📅 AAPL — earnings in 3 days");
    expect(p3.body).toBe("You hold AAPL. Earnings flag only — the engine never auto-exits on earnings.");
    expect(p3.tag).toBe("earnings-AAPL");
    expect(p3.url).toBe("#positions");
  });
});

describe("dispatchEarningsPushes selection", () => {
  it("sends for 0..EARNINGS_PUSH_DAYS in open/managing/closing; not for 4, null, negative, closed", async () => {
    expect(EARNINGS_PUSH_DAYS).toBe(3);
    seed({ ticker: "A0", days_to_earnings: 0, state: "open" });
    seed({ ticker: "A3", days_to_earnings: 3 });
    seed({ ticker: "AC", days_to_earnings: 2, state: "closing" });
    seed({ ticker: "A4", days_to_earnings: 4 });
    seed({ ticker: "AN", days_to_earnings: null });
    seed({ ticker: "AM", days_to_earnings: -2 });
    seed({ ticker: "AX", days_to_earnings: 1, state: "closed" });
    const { sent, fn } = ok();
    const r = await run(fn);
    expect(sent.map((p) => p.ticker).sort()).toEqual(["A0", "A3", "AC"]);
    expect(r.sent).toBe(3);
    const ev = db._events().filter((e) => e.event_type === "earnings_notified");
    expect(ev).toHaveLength(3);
    const a3 = ev.find((e) => JSON.parse(e.payload).days === 3);
    expect(JSON.parse(a3.payload).earnings_date).toBe("2026-08-07");
  });

  it("no VAPID config -> nothing", async () => {
    seed({ days_to_earnings: 1 });
    const r = await dispatchEarningsPushes(db, { vapid: null, now_iso: "x", trade_date: TD });
    expect(r.sent).toBe(0);
  });
});

describe("dispatchEarningsPushes dedupe", () => {
  it("one push per earnings event: skips the same event the next night", async () => {
    seed({ trade_id: "t1", days_to_earnings: 3, last_advanced_date: "2026-08-04" });
    const { sent, fn } = ok();
    await run(fn, "2026-08-04");
    await db.prepare("UPDATE positions SET days_to_earnings = 2, last_advanced_date = '2026-08-05' WHERE trade_id = 't1'").run();
    const r2 = await run(fn, "2026-08-05");
    expect(r2.skipped).toBe(1);
    expect(sent).toHaveLength(1);
  });

  it("a stale stored value is aged by days since its bar: no repeat after the report", async () => {
    // Bars stopped after 08-04 (feed miss): the stored 3 is still there on 08-12.
    seed({ days_to_earnings: 3, last_advanced_date: "2026-08-04" });
    const { sent, fn } = ok();
    await run(fn, "2026-08-04");
    expect(sent).toHaveLength(1);
    await run(fn, "2026-08-12");
    expect(sent).toHaveLength(1);
  });

  it("the next report, after the dedupe window, sends again", async () => {
    seed({ trade_id: "t2", days_to_earnings: 3, last_advanced_date: "2026-08-04" });
    const { sent, fn } = ok();
    await run(fn, "2026-08-04");
    await db.prepare("UPDATE positions SET days_to_earnings = 2, last_advanced_date = '2026-11-03' WHERE trade_id = 't2'").run();
    await run(fn, "2026-11-03");
    expect(sent.map((p) => p.title)).toEqual(["📅 AAPL — earnings in 3 days", "📅 AAPL — earnings in 2 days"]);
  });

  it("an older value still reminds when its projected date comes into range", async () => {
    // A closing position frozen at 6 days on 08-01: the report is 08-07, so 08-04 is 3 days out.
    seed({ days_to_earnings: 6, last_advanced_date: "2026-08-01", state: "closing" });
    const { sent, fn } = ok();
    await run(fn, "2026-08-04");
    expect(sent.map((p) => p.title)).toEqual(["📅 AAPL — earnings in 3 days"]);
    const ev = db._events().find((e) => e.event_type === "earnings_notified");
    expect(JSON.parse(ev.payload)).toEqual({ days: 3, earnings_date: "2026-08-07" });
  });

  it("before the first advance the value is anchored to the log day (opened_at, ET)", async () => {
    seed({ days_to_earnings: 2, opened_at: "2026-08-03T14:00:00Z" });
    const { sent, fn } = ok();
    await run(fn, "2026-08-04");
    expect(sent.map((p) => p.title)).toEqual(["📅 AAPL — earnings tomorrow"]);
  });

  it("failed send writes no marker, so it retries", async () => {
    seed({ days_to_earnings: 1 });
    await run(async () => ({ ok: false, status: 500, gone: false }));
    expect(db._events().filter((e) => e.event_type === "earnings_notified")).toHaveLength(0);
  });
});

describe("sweep integration", () => {
  it("sweep still succeeds and returns normally when the earnings send throws", async () => {
    seed({ days_to_earnings: 2 });
    const now = new Date("2026-08-04T21:35:00Z");
    const throwing = async () => {
      throw new Error("network down");
    };
    const result = await sweep(db, { now, push: { vapid: VAPID, sendPushFn: throwing } });
    expect(result.pushed).toBe(0);
    expect(db._events().filter((e) => e.event_type === "earnings_notified")).toHaveLength(0);
  });

  it("sweep dispatches an earnings push and counts it in pushed", async () => {
    seed({ days_to_earnings: 2 });
    const { sent, fn } = ok();
    const result = await sweep(db, { now: new Date("2026-08-04T21:35:00Z"), push: { vapid: VAPID, sendPushFn: fn } });
    expect(sent).toHaveLength(1);
    expect(result.pushed).toBe(1);
  });
});
