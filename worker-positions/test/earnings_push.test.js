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
  it("one push per earnings event: skips within 7 days, re-sends after", async () => {
    seed({ days_to_earnings: 3 });
    const { sent, fn } = ok();
    await run(fn, "2026-08-04");
    const r2 = await run(fn, "2026-08-05"); // next night, days now 2 in reality, still same event
    expect(r2.skipped).toBe(1);
    expect(sent).toHaveLength(1);
    await run(fn, "2026-08-11"); // exactly 7 days later: still inside the window
    expect(sent).toHaveLength(1);
    await run(fn, "2026-08-12"); // 8 days later: a new event
    expect(sent).toHaveLength(2);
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
