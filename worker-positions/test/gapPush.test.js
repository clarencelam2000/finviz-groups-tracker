// GAP-NEAR-PUSH: the gap trade's names before the open and just after it.
import { describe, it, expect, beforeEach } from "vitest";
import { makeD1 } from "./helpers/d1.js";
import { subscribePush } from "../src/push.js";
import { gapRun, isGapScan, overHigh, buildGapPushPayload, GAP_NAMES_MAX } from "../src/gapPush.js";

const TODAY = "2026-12-30", EVE = "2026-12-29";
const PRE = new Date("2026-12-30T14:20:25Z"), OPEN = new Date("2026-12-30T14:35:25Z"); // 9:20 and 9:35 New York, with the cron's usual seconds
const LV = { SN: { c: 247, hi: 251, lo: 246.9 }, GKOS: { c: 276, hi: 278.7, lo: 275.2 }, MRNA: { c: 251, hi: 253.4, lo: 234 } };
const q = (prevClose, pre, open) => ({ date: TODAY, prevClose, pre: pre ? { last: pre } : null, reg: open ? { open, last: open } : null });

describe("pure parts", () => {
  it("knows a scan of the gap names from any other", () => {
    expect(isGapScan({ tested: ["gapcalm"] })).toBe(true);
    expect(isGapScan({ tested: ["gapcalm", "gapbig"] })).toBe(true);
    for (const s of [{}, null, { tested: [] }, { tested: ["gapcalm", "rested"] }]) expect(isGapScan(s)).toBe(false);
  });
  it("reads the pre-market price before the open and the opening price after it", () => {
    const Q = { SN: q(247, 252, 250), GKOS: q(276, 278, 280) };
    expect(overHigh(["SN", "GKOS"], LV, Q, TODAY, false).map((x) => x.t)).toEqual(["SN"]);
    expect(overHigh(["SN", "GKOS"], LV, Q, TODAY, true).map((x) => x.t)).toEqual(["GKOS"]);
  });
  it("skips a split, an old quote, a failed one and a name with no levels", () => {
    expect(overHigh(["SN", "GKOS", "MRNA", "NEW"], LV, { SN: q(123.5, 252), GKOS: { ...q(276, 280), date: EVE }, MRNA: { error: "rate_limited" }, NEW: q(10, 12) }, TODAY, false)).toEqual([]);
  });
  it("says the facts and counts what doesn't fit", () => {
    const one = JSON.parse(buildGapPushPayload([{ t: "SN", px: 252.1, hi: 251, lo: 246.9 }], false, TODAY));
    expect(one.title).toBe("Gap trade: 1 over the prior high before the open");
    expect(one.body).toBe("SN at 252.10, over 251.00 (prior low 246.90)");
    const many = JSON.parse(buildGapPushPayload(Array.from({ length: GAP_NAMES_MAX + 2 }, () => ({ t: "A", px: 2, hi: 1.5, lo: 1 })), true, TODAY));
    expect(many.body).toMatch(/A opened 2\.00.*\+2 more$/);
  });
});

describe("gapRun", () => {
  let db, sent, asked, file;
  const run = (Q, now = PRE, over = {}) =>
    gapRun(db, {
      lookup: { fetch: async (u) => (asked.push(new URL(u).searchParams.get("t")), new Response(JSON.stringify({ quotes: Q }))) },
      vapid: {}, now, sendPushFn: async (s, v, p) => (sent.push(JSON.parse(p)), { ok: true }),
      fetchFn: async () => new Response(JSON.stringify({ stack: file })), ...over,
    });
  const scan = (id, tested, syms, { alert = 1, date = EVE } = {}) =>
    db.prepare(`INSERT INTO saved_scans (user_id, id, name, scr_json, scr_key, alert, last_date, last_syms, updated_at) VALUES ('owner', ?, 'x', ?, 'k', ?, ?, ?, 'x')`)
      .bind(id, JSON.stringify({ tested }), alert, date, JSON.stringify(syms)).run();
  beforeEach(async () => {
    db = makeD1(); sent = []; asked = []; file = { date: EVE, names: LV };
    await subscribePush(db, "owner", { endpoint: "https://push/1", p256dh: "a", auth: "b" });
  });

  it("pushes at 9:20 and at 9:35, only the names the scan held the evening before", async () => {
    await scan("s1", ["gapcalm"], ["GKOS", "SN"]);
    const Q = { SN: q(247, 252, 250), GKOS: q(276, 279, 280), MRNA: q(251, 260, 260) };
    expect(await run(Q)).toMatchObject({ names: 2, over: 2, pushed: 1 });
    expect(asked).toEqual(["GKOS,SN"]);
    expect(await run(Q, OPEN)).toMatchObject({ over: 1, pushed: 1 });
    expect(sent.map((s) => s.title)).toEqual(["Gap trade: 2 over the prior high before the open", "Gap trade: 1 opened over the prior high"]);
    expect(sent[0].tag).not.toBe(sent[1].tag);
  });
  it("stays quiet at any other minute, on another evening's list, with the bell off, or with a mixed scan", async () => {
    const Q = { SN: q(247, 252, 252) };
    await scan("s1", ["gapcalm"], ["SN"]);
    for (const t of ["2026-12-30T14:15:25Z", "2026-12-30T14:40:25Z", "2027-01-02T14:20:25Z"]) expect((await run(Q, new Date(t))).idle).toBe(true);
    await db.prepare("DELETE FROM saved_scans").run();
    await scan("s2", ["gapcalm"], ["SN"], { date: "2026-12-28" });
    await scan("s3", ["gapcalm"], ["SN"], { alert: 0 });
    await scan("s4", ["gapcalm", "rested"], ["SN"]);
    expect(await run(Q)).toEqual({ names: 0, over: 0, pushed: 0 });
    expect(asked).toEqual([]);
  });
  it("sends nothing on a file from another evening, a failed file, or no names over", async () => {
    await scan("s1", ["gapcalm"], ["SN"]);
    file = { date: "2026-12-28", names: LV };
    expect(await run({ SN: q(247, 252) })).toMatchObject({ no_levels: true });
    expect(await run({}, PRE, { fetchFn: async () => { throw new Error("x"); } })).toMatchObject({ no_levels: true });
    file = { date: EVE, names: LV };
    expect(await run({ SN: q(247, 250) })).toMatchObject({ over: 0, pushed: 0 });
    expect(sent).toEqual([]);
  });
});
