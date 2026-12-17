// SCAN-ALERTS (planning/scan-alerts.md): saved scans + nightly results + combined push.
import { describe, it, expect, beforeEach } from "vitest";
import { makeD1 } from "./helpers/d1.js";
import { handleRequest } from "../src/index.js";
import { mintToken } from "../src/auth.js";
import { subscribePush } from "../src/push.js";
import {
  validateScanPut,
  putScan,
  deleteScan,
  listScans,
  scanDefs,
  validateScanResults,
  applyScanResults,
  buildScanPushPayload,
  SCANS_MAX_PER_USER,
  SCAN_PUSH_NAMES_MAX,
} from "../src/scans.js";

const VAPID = { publicKey: "pk", privateKey: "sk", contactEmail: "x@example.com" };
const T0 = "2026-12-17T10:00:00.000Z";
const T1 = "2026-12-17T11:00:00.000Z";

function put(id, over = {}) {
  const v = validateScanPut(id, { name: "Tight 21", scr: { ttMin: 8 }, scr_key: "k1", alert: true, updated_at: T0, ...over });
  if (!v.ok) throw new Error(v.error);
  return v.value;
}

function okSend(calls) {
  return async (sub, vapid, payload) => {
    calls.push({ sub, payload: JSON.parse(payload) });
    return { ok: true, status: 201, gone: false };
  };
}

let db;
beforeEach(() => {
  db = makeD1();
});

describe("validateScanPut", () => {
  it("accepts a good body and refuses bad ids, names, scr and times", () => {
    expect(validateScanPut("s1", { name: "A", scr: {}, scr_key: "k", alert: false, updated_at: T0 }).ok).toBe(true);
    expect(validateScanPut("a/b", { name: "A", scr: {}, scr_key: "k", alert: false, updated_at: T0 }).ok).toBe(false);
    expect(validateScanPut("s1", { name: "", scr: {}, scr_key: "k", alert: false, updated_at: T0 }).ok).toBe(false);
    expect(validateScanPut("s1", { name: "x".repeat(33), scr: {}, scr_key: "k", alert: false, updated_at: T0 }).ok).toBe(false);
    expect(validateScanPut("s1", { name: "A", scr: [], scr_key: "k", alert: false, updated_at: T0 }).ok).toBe(false);
    expect(validateScanPut("s1", { name: "A", scr: { big: "x".repeat(5000) }, scr_key: "k", alert: false, updated_at: T0 }).ok).toBe(false);
    expect(validateScanPut("s1", { name: "A", scr: {}, scr_key: "k", alert: "yes", updated_at: T0 }).ok).toBe(false);
    expect(validateScanPut("s1", { name: "A", scr: {}, scr_key: "k", alert: true, updated_at: "soon" }).ok).toBe(false);
  });
});

describe("putScan / deleteScan / listScans", () => {
  it("stores a scan with alert off by default column and reads it back", async () => {
    await putScan(db, "owner", put("s1", { alert: false }));
    const [s] = await listScans(db, "owner");
    expect(s).toMatchObject({ id: "s1", name: "Tight 21", scr: { ttMin: 8 }, scr_key: "k1", alert: false, last_date: null });
  });

  it("ignores an older write and takes a newer one", async () => {
    await putScan(db, "owner", put("s1", { updated_at: T1 }));
    const stale = await putScan(db, "owner", put("s1", { name: "Old", updated_at: T0 }));
    expect(stale.stale).toBe(true);
    expect((await listScans(db, "owner"))[0].name).toBe("Tight 21");
    await putScan(db, "owner", put("s1", { name: "New", updated_at: "2026-12-17T12:00:00.000Z" }));
    expect((await listScans(db, "owner"))[0].name).toBe("New");
  });

  it("resets the baseline when the screen changes, keeps it when only the name changes", async () => {
    await putScan(db, "owner", put("s1"));
    await applyScanResults(db, { radar_date: "2026-12-16", coverage: 1, results: [{ user_id: "owner", id: "s1", scr_key: "k1", syms: ["AAA"], carry: [] }] });
    await putScan(db, "owner", put("s1", { name: "Renamed", updated_at: T1 }));
    expect((await listScans(db, "owner"))[0].last_date).toBe("2026-12-16");
    await putScan(db, "owner", put("s1", { scr_key: "k2", updated_at: "2026-12-17T12:00:00.000Z" }));
    const s = (await listScans(db, "owner"))[0];
    expect(s.last_date).toBe(null);
    expect(s.last_syms).toBe(null);
  });

  it("resets the baseline when the bell goes back on or a deleted scan comes back", async () => {
    const R = { radar_date: "2026-12-16", coverage: 1, results: [{ user_id: "owner", id: "s1", scr_key: "k1", syms: ["AAA"], carry: [] }] };
    await putScan(db, "owner", put("s1"));
    await applyScanResults(db, R);
    await putScan(db, "owner", put("s1", { alert: false, updated_at: T1 }));
    expect((await listScans(db, "owner"))[0].last_date).toBe("2026-12-16"); // off keeps it
    await putScan(db, "owner", put("s1", { alert: true, updated_at: "2026-12-17T12:00:00.000Z" }));
    expect((await listScans(db, "owner"))[0].last_syms).toBe(null); // back on: fresh baseline
    await applyScanResults(db, { ...R, radar_date: "2026-12-17" });
    await deleteScan(db, "owner", "s1", "2026-12-17T13:00:00.000Z");
    await putScan(db, "owner", put("s1", { alert: false, updated_at: "2026-12-17T14:00:00.000Z" }));
    expect((await listScans(db, "owner"))[0].last_date).toBe(null);
  });

  it("caps live scans per user", async () => {
    for (let i = 0; i < SCANS_MAX_PER_USER; i++) await putScan(db, "owner", put(`s${i}`));
    const r = await putScan(db, "owner", put("extra"));
    expect(r.status).toBe(400);
    // updating an existing one still works
    expect((await putScan(db, "owner", put("s0", { name: "Edit", updated_at: T1 }))).scan.name).toBe("Edit");
  });

  it("delete is a tombstone that turns the alert off and survives an older write", async () => {
    await putScan(db, "owner", put("s1"));
    expect((await deleteScan(db, "owner", "s1", T1)).changed).toBe(true);
    let s = (await listScans(db, "owner"))[0];
    expect(s.deleted_at).toBe(T1);
    expect(s.alert).toBe(false);
    expect((await putScan(db, "owner", put("s1", { updated_at: T0 }))).stale).toBe(true);
    s = (await listScans(db, "owner"))[0];
    expect(s.deleted_at).toBe(T1);
    expect((await deleteScan(db, "owner", "nope")).changed).toBe(false);
  });
});

describe("scanDefs", () => {
  it("lists only alerting, live scans", async () => {
    await putScan(db, "owner", put("on"));
    await putScan(db, "owner", put("off", { alert: false }));
    await putScan(db, "owner", put("gone"));
    await deleteScan(db, "owner", "gone", T1);
    const defs = await scanDefs(db);
    expect(defs.map((d) => d.id)).toEqual(["on"]);
    expect(defs[0]).toMatchObject({ user_id: "owner", scr: { ttMin: 8 }, scr_key: "k1", last_syms: null });
  });
});

describe("validateScanResults", () => {
  const good = { radar_date: "2026-12-17", coverage: 0.99, results: [{ user_id: "owner", id: "s1", scr_key: "k", syms: ["BRK-B"], carry: [] }] };
  it("accepts good input and refuses bad dates, coverage and tickers", () => {
    expect(validateScanResults(good).ok).toBe(true);
    expect(validateScanResults({ ...good, radar_date: "12/17" }).ok).toBe(false);
    expect(validateScanResults({ ...good, coverage: 2 }).ok).toBe(false);
    expect(validateScanResults({ ...good, results: [{ ...good.results[0], syms: ["<b>"] }] }).ok).toBe(false);
    expect(validateScanResults({ ...good, results: [{ ...good.results[0], syms: new Array(3001).fill("A") }] }).ok).toBe(false);
    expect(validateScanResults({ ...good, results: [{ ...good.results[0], id: "../x" }] }).ok).toBe(false);
  });
});

describe("applyScanResults", () => {
  const res = (date, syms, carry = [], over = {}) => ({
    radar_date: date,
    coverage: 1,
    results: [{ user_id: "owner", id: "s1", scr_key: "k1", syms, carry, ...over }],
  });

  beforeEach(async () => {
    await putScan(db, "owner", put("s1"));
    await subscribePush(db, "owner", { endpoint: "https://push.example/1", p256dh: "p", auth: "a" });
  });

  it("first night stores a baseline and sends nothing", async () => {
    const calls = [];
    const out = await applyScanResults(db, res("2026-12-16", ["AAA", "BBB"]), { vapid: VAPID, sendPushFn: okSend(calls) });
    expect(out).toMatchObject({ evaluated: 1, baselined: 1, pushed: 0 });
    expect(calls).toHaveLength(0);
    expect((await listScans(db, "owner"))[0].last_syms).toEqual(["AAA", "BBB"]);
  });

  it("pushes only the new names, once per date", async () => {
    const calls = [];
    const send = okSend(calls);
    await applyScanResults(db, res("2026-12-16", ["AAA", "BBB"]), { vapid: VAPID, sendPushFn: send });
    const out = await applyScanResults(db, res("2026-12-17", ["BBB", "CCC", "DDD"]), { vapid: VAPID, sendPushFn: send });
    expect(out).toMatchObject({ evaluated: 1, pushed: 1, users_pushed: 1 });
    expect(calls).toHaveLength(1);
    expect(calls[0].payload).toMatchObject({ title: "Scans: 2 new names", tag: "finviz-scans", url: "#themes/leaders" });
    expect(calls[0].payload.body).toBe("Tight 21: 2 new (CCC, DDD) · 3 match");
    // the same date again (a rerun) is skipped, no second push
    const again = await applyScanResults(db, res("2026-12-17", ["BBB", "CCC", "DDD", "EEE"]), { vapid: VAPID, sendPushFn: send });
    expect(again).toMatchObject({ evaluated: 0, skipped: 1 });
    expect(calls).toHaveLength(1);
    // an older date is skipped too
    expect((await applyScanResults(db, res("2026-12-15", ["ZZZ"]), { vapid: VAPID, sendPushFn: send })).skipped).toBe(1);
    expect((await listScans(db, "owner"))[0].last_date).toBe("2026-12-17");
  });

  it("names missing from the file carry forward and don't come back as new", async () => {
    const calls = [];
    const send = okSend(calls);
    await applyScanResults(db, res("2026-12-15", ["AAA", "BBB"]), { vapid: VAPID, sendPushFn: send });
    await applyScanResults(db, res("2026-12-16", ["AAA"], ["BBB"]), { vapid: VAPID, sendPushFn: send });
    expect((await listScans(db, "owner"))[0].last_syms).toEqual(["AAA", "BBB"]);
    await applyScanResults(db, res("2026-12-17", ["AAA", "BBB"]), { vapid: VAPID, sendPushFn: send });
    expect(calls).toHaveLength(0);
  });

  it("a thin radar run stores and sends nothing", async () => {
    const out = await applyScanResults(db, { ...res("2026-12-16", ["AAA"]), coverage: 0.9 }, { vapid: VAPID, sendPushFn: okSend([]) });
    expect(out.skipped_coverage).toBe(true);
    expect((await listScans(db, "owner"))[0].last_date).toBe(null);
  });

  it("skips a changed screen, a scan with the alert off and a deleted scan", async () => {
    expect((await applyScanResults(db, res("2026-12-16", ["AAA"], [], { scr_key: "other" }))).skipped).toBe(1);
    await putScan(db, "owner", put("s1", { alert: false, updated_at: T1 }));
    expect((await applyScanResults(db, res("2026-12-16", ["AAA"]))).skipped).toBe(1);
    await deleteScan(db, "owner", "s1");
    expect((await applyScanResults(db, res("2026-12-16", ["AAA"]))).skipped).toBe(1);
  });

  it("stores without VAPID config and prunes a gone subscription", async () => {
    await applyScanResults(db, res("2026-12-15", ["AAA"]));
    const out = await applyScanResults(db, res("2026-12-16", ["AAA", "BBB"]), {
      vapid: VAPID,
      sendPushFn: async () => ({ ok: false, status: 410, gone: true }),
    });
    expect(out.pushed).toBe(0);
    const { results } = await db.prepare(`SELECT COUNT(*) AS n FROM push_subscriptions`).all();
    expect(results[0].n).toBe(0);
  });
});

describe("buildScanPushPayload", () => {
  it("lists up to the cap and counts the rest", () => {
    const fresh = ["A", "B", "C", "D", "E", "F", "G"];
    const p = JSON.parse(buildScanPushPayload([{ name: "X", fresh, total: 9 }, { name: "Y", fresh: ["Q"], total: 1 }]));
    expect(SCAN_PUSH_NAMES_MAX).toBe(5);
    expect(p.title).toBe("Scans: 8 new names");
    expect(p.body).toBe("X: 7 new (A, B, C, D, E +2) · 9 match; Y: 1 new (Q) · 1 match");
  });
});

describe("routes", () => {
  const ENV = () => ({
    POSITIONS_DB: db,
    POSITIONS_SESSION_SECRET: "test-secret-0123456789abcdef0123456789",
    POSITIONS_INGEST_TOKEN: "ingest-token",
    ALLOWED_ORIGINS: "https://clarencelam2000.github.io",
  });
  const req = (path, { method = "GET", token, body } = {}) =>
    new Request(`https://w.example${path}`, {
      method,
      headers: {
        ...(token ? { authorization: `Bearer ${token}` } : {}),
        ...(body !== undefined ? { "content-type": "application/json" } : {}),
        origin: "https://clarencelam2000.github.io",
      },
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });

  it("owner can put, list and delete; the service token can't", async () => {
    const env = ENV();
    const owner = await mintToken(env);
    const body = { name: "A", scr: { ttMin: 8 }, scr_key: "k", alert: true, updated_at: T0 };
    let r = await handleRequest(req("/scans/s1", { method: "PUT", token: owner, body }), env);
    expect(r.status).toBe(200);
    expect(r.headers.get("Access-Control-Allow-Methods")).toContain("PUT");
    r = await handleRequest(req("/scans", { token: owner }), env);
    expect((await r.json()).scans).toHaveLength(1);
    r = await handleRequest(req("/scans/s1", { method: "PUT", token: "ingest-token", body }), env);
    expect(r.status).toBe(401);
    r = await handleRequest(req("/scans/s1", { method: "DELETE", token: owner }), env);
    expect(r.status).toBe(200);
    r = await handleRequest(req("/scans/missing", { method: "DELETE", token: owner }), env);
    expect(r.status).toBe(404);
  });

  it("service token reads defs and posts results; the owner token can't", async () => {
    const env = ENV();
    const owner = await mintToken(env);
    await putScan(db, "owner", put("s1"));
    let r = await handleRequest(req("/scans/defs", { token: "ingest-token" }), env);
    expect((await r.json()).scans.map((s) => s.id)).toEqual(["s1"]);
    r = await handleRequest(req("/scans/defs", { token: owner }), env);
    expect(r.status).toBe(401);
    const body = { radar_date: "2026-12-16", coverage: 1, results: [{ user_id: "owner", id: "s1", scr_key: "k1", syms: ["AAA"], carry: [] }] };
    r = await handleRequest(req("/scans/results", { method: "POST", token: "ingest-token", body }), env);
    expect(r.status).toBe(200);
    expect(await r.json()).toMatchObject({ evaluated: 1, baselined: 1 });
    r = await handleRequest(req("/scans/results", { method: "POST", token: "ingest-token", body: { ...body, coverage: "x" } }), env);
    expect(r.status).toBe(400);
  });
});
