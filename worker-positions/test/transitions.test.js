import { describe, it, expect, beforeEach } from "vitest";
import { makeD1 } from "./helpers/d1.js";
import { handleRequest } from "../src/index.js";
import { mintToken } from "../src/auth.js";
import { applyTransition, persistTransition, loadPosition, VOID_WINDOW_MINUTES, UNCONFIRM_WINDOW_MINUTES } from "../src/transitions.js";

// ── Fixture helpers ──────────────────────────────────────────────────────────────────────────

// A position sitting in `closing` with an exit signal awaiting confirmation — the state
// confirm-exit / still-holding act on. entry/stop give rMultiple() something real to compute.
function seedClosing(db, partial = {}) {
  return db._seedPosition({
    ticker: "VRT",
    state: "closing",
    entry_date: "2026-01-02",
    entry_price: 100,
    initial_stop: 90,
    profit_floor: 90,
    current_stop: 96,
    remaining_qty: 100,
    expected_exit_price: 96,
    exit_signal_date: "2026-02-10",
    exit_reason: "stop_hit",
    last_advanced_date: "2026-02-10",
    ...partial,
  });
}

// A settled `closed` position — the state correct-exit / reopen act on.
function seedClosed(db, partial = {}) {
  return db._seedPosition({
    ticker: "VRT",
    state: "closed",
    entry_date: "2026-01-02",
    entry_price: 100,
    initial_stop: 90,
    profit_floor: 90,
    current_stop: 96,
    remaining_qty: 100,
    expected_exit_price: 96,
    exit_signal_date: "2026-02-10",
    exit_reason: "stop_hit",
    exit_price: 96,
    closed_at: "2026-02-11T22:00:00Z",
    confirmation_status: "confirmed",
    last_advanced_date: "2026-02-10",
    ...partial,
  });
}

let db;
beforeEach(() => {
  db = makeD1();
});

// ── confirm-exit ─────────────────────────────────────────────────────────────────────────────
describe("applyTransition — confirm-exit", () => {
  it("closes at expected_exit_price when no fill is given", async () => {
    const p = seedClosing(db);
    const res = await applyTransition(db, { user_id: "owner", trade_id: p.trade_id, action: "confirm-exit", body: {} });
    expect(res.error).toBeUndefined();
    expect(res.position.state).toBe("closed");
    expect(res.position.exit_price).toBe(96);
    expect(res.position.confirmation_status).toBe("confirmed");

    const row = db._positions()[0];
    expect(row.state).toBe("closed");
    expect(row.exit_price).toBe(96);
    expect(row.confirmation_status).toBe("confirmed");
    const closed = db._events().find((e) => e.event_type === "closed");
    expect(closed).toBeTruthy();
    expect(JSON.parse(closed.payload).confirmation_status).toBe("confirmed");
    // R = (96 - 100) / (100 - 90) = -0.4
    expect(JSON.parse(closed.payload).r_multiple).toBeCloseTo(-0.4, 6);
  });

  it("records an edited actual fill that differs from the modeled price", async () => {
    const p = seedClosing(db);
    const res = await applyTransition(db, {
      user_id: "owner",
      trade_id: p.trade_id,
      action: "confirm-exit",
      body: { exit_price: 95.4 },
    });
    expect(res.position.exit_price).toBe(95.4);
    expect(db._positions()[0].exit_price).toBe(95.4);
  });

  it("rejects a non-positive or non-numeric fill (400) without a bogus close", async () => {
    for (const bad of [0, -1, "94", NaN]) {
      const p = seedClosing(db, { trade_id: `t-${bad}` });
      const res = await applyTransition(db, { user_id: "owner", trade_id: p.trade_id, action: "confirm-exit", body: { exit_price: bad } });
      expect(res.status).toBe(400);
      expect(db._positions().find((r) => r.trade_id === p.trade_id).state).toBe("closing");
    }
  });

  it("400s when no fill given and there is no expected_exit_price on file", async () => {
    const p = seedClosing(db, { expected_exit_price: null });
    const res = await applyTransition(db, { user_id: "owner", trade_id: p.trade_id, action: "confirm-exit", body: {} });
    expect(res.status).toBe(400);
  });

  it("409s from a non-closing state", async () => {
    const p = db._seedPosition({ state: "managing" });
    const res = await applyTransition(db, { user_id: "owner", trade_id: p.trade_id, action: "confirm-exit", body: {} });
    expect(res.status).toBe(409);
  });
});

// ── still-holding ────────────────────────────────────────────────────────────────────────────
describe("applyTransition — still-holding", () => {
  it("reverts closing → managing, clears exit fields, re-arms caution, logs a note", async () => {
    const p = seedClosing(db, { caution_flag: 1 });
    const res = await applyTransition(db, { user_id: "owner", trade_id: p.trade_id, action: "still-holding", body: {} });
    expect(res.position.state).toBe("managing");
    const row = db._positions()[0];
    expect(row.state).toBe("managing");
    expect(row.expected_exit_price).toBeNull();
    expect(row.exit_signal_date).toBeNull();
    expect(row.exit_reason).toBeNull();
    expect(row.caution_flag).toBe(0); // re-armed (CAUTION_REARM_ON_HOLD default)
    // ENGINE-RULES: the stop goes back to the rules' (the first stop), with the move on record; the other
    // engine columns are untouched by this write path
    expect(row.current_stop).toBe(90);
    expect(JSON.parse(db._events().find((e) => e.event_type === "stop_moved").payload)).toEqual({ from: 96, to: 90, basis: "first_stop" });
    expect(row.last_advanced_date).toBe("2026-02-10");
    const note = db._events().find((e) => e.event_type === "note");
    expect(JSON.parse(note.payload).still_holding).toBe(true);
  });

  it("409s from closed", async () => {
    const p = seedClosed(db);
    const res = await applyTransition(db, { user_id: "owner", trade_id: p.trade_id, action: "still-holding", body: {} });
    expect(res.status).toBe(409);
  });
});

// ── correct-exit ─────────────────────────────────────────────────────────────────────────────
describe("applyTransition — correct-exit", () => {
  it("appends exit_corrected, updates price + R, keeps state closed", async () => {
    const p = seedClosed(db);
    const res = await applyTransition(db, { user_id: "owner", trade_id: p.trade_id, action: "correct-exit", body: { exit_price: 97 } });
    expect(res.position.state).toBe("closed");
    expect(res.position.exit_price).toBe(97);
    const row = db._positions()[0];
    expect(row.exit_price).toBe(97);
    expect(row.confirmation_status).toBe("confirmed");
    const corrected = db._events().find((e) => e.event_type === "exit_corrected");
    expect(JSON.parse(corrected.payload).from).toBe(96);
    expect(JSON.parse(corrected.payload).to).toBe(97);
  });

  it("400s without a valid exit_price", async () => {
    const p = seedClosed(db);
    for (const bad of [undefined, 0, -5]) {
      const res = await applyTransition(db, { user_id: "owner", trade_id: p.trade_id, action: "correct-exit", body: { exit_price: bad } });
      expect(res.status).toBe(400);
    }
  });

  it("409s from a non-closed state", async () => {
    const p = seedClosing(db);
    const res = await applyTransition(db, { user_id: "owner", trade_id: p.trade_id, action: "correct-exit", body: { exit_price: 97 } });
    expect(res.status).toBe(409);
  });
});

// ── reopen ───────────────────────────────────────────────────────────────────────────────────
describe("applyTransition — reopen", () => {
  it("closed → managing, clears exit fields, re-arms caution, logs reopened", async () => {
    const p = seedClosed(db, { caution_flag: 1, confirmation_status: "auto" });
    const res = await applyTransition(db, { user_id: "owner", trade_id: p.trade_id, action: "reopen", body: {} });
    expect(res.position.state).toBe("managing");
    const row = db._positions()[0];
    expect(row.state).toBe("managing");
    expect(row.exit_price).toBeNull();
    expect(row.closed_at).toBeNull();
    expect(row.expected_exit_price).toBeNull();
    expect(row.exit_signal_date).toBeNull();
    expect(row.exit_reason).toBeNull();
    expect(row.confirmation_status).toBe("unconfirmed");
    expect(row.caution_flag).toBe(0);
    const reopened = db._events().find((e) => e.event_type === "reopened");
    expect(JSON.parse(reopened.payload).prior_exit_price).toBe(96);
  });

  it("409s from open/managing", async () => {
    const p = db._seedPosition({ state: "open" });
    const res = await applyTransition(db, { user_id: "owner", trade_id: p.trade_id, action: "reopen", body: {} });
    expect(res.status).toBe(409);
  });
});

// ── tenant scoping + not-found ─────────────────────────────────────────────────────────────────
describe("applyTransition — scoping and errors", () => {
  it("404s on an unknown trade_id", async () => {
    const res = await applyTransition(db, { user_id: "owner", trade_id: "nope", action: "confirm-exit", body: {} });
    expect(res.status).toBe(404);
  });

  it("404s on another user's position (no cross-tenant leak)", async () => {
    const p = seedClosing(db, { user_id: "someone-else" });
    const res = await applyTransition(db, { user_id: "owner", trade_id: p.trade_id, action: "confirm-exit", body: {} });
    expect(res.status).toBe(404);
    expect(db._positions()[0].state).toBe("closing"); // untouched
  });

  it("400s on an unknown action", async () => {
    const p = seedClosing(db);
    const res = await applyTransition(db, { user_id: "owner", trade_id: p.trade_id, action: "delete", body: {} });
    expect(res.status).toBe(400);
  });

  it("a second confirm-exit sees the closed state and 409s (double-submit safe)", async () => {
    const p = seedClosing(db);
    const first = await applyTransition(db, { user_id: "owner", trade_id: p.trade_id, action: "confirm-exit", body: {} });
    expect(first.position.state).toBe("closed");
    const second = await applyTransition(db, { user_id: "owner", trade_id: p.trade_id, action: "confirm-exit", body: {} });
    expect(second.status).toBe(409);
    // exactly one closed event — no duplicate ledger row from the retry
    expect(db._events().filter((e) => e.event_type === "closed").length).toBe(1);
  });
});

// ── persistTransition CAS ──────────────────────────────────────────────────────────────────────
describe("persistTransition — compare-and-set on state", () => {
  it("no-ops (applied=false, no event) when the pre-state guard fails", async () => {
    const p = seedClosed(db); // actual state is 'closed'
    const { applied } = await persistTransition(db, {
      trade_id: p.trade_id,
      user_id: "owner",
      expectedState: "closing", // stale expectation — lost the race
      position: { ...p, state: "closed", exit_price: 1, closed_at: "x", confirmation_status: "auto", caution_flag: 0 },
      events: [{ event_type: "closed", trade_date: "2026-02-12", payload: {} }],
      now_iso: "2026-02-12T22:00:00Z",
    });
    expect(applied).toBe(false);
    expect(db._events().length).toBe(0); // guarded INSERT dropped too
  });
});

// ── HTTP route surface ─────────────────────────────────────────────────────────────────────────
const SECRET = "test-secret-abc123-abc123-abc123";
const INGEST_TOKEN = "ingest-token-super-secret-0123456789";

function txReq(path, { method = "POST", body, token } = {}) {
  const headers = {};
  if (token) headers.authorization = `Bearer ${token}`;
  if (body !== undefined) headers["content-type"] = "application/json";
  return new Request(`https://finviz-positions.workers.dev${path}`, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
}

describe("transition routes via handleRequest", () => {
  let env;
  beforeEach(() => {
    env = {
      POSITIONS_SESSION_SECRET: SECRET,
      POSITIONS_AUTH_PASSPHRASE: "correct horse",
      POSITIONS_INGEST_TOKEN: INGEST_TOKEN,
      ALLOWED_ORIGINS: "https://clarencelam2000.github.io",
      POSITIONS_DB: makeD1(),
    };
  });

  it("401s without an owner token", async () => {
    const p = seedClosing(env.POSITIONS_DB);
    const res = await handleRequest(txReq(`/positions/${p.trade_id}/confirm-exit`, { body: {} }), env);
    expect(res.status).toBe(401);
  });

  it("rejects the service (ingest) token — owner-only route", async () => {
    const p = seedClosing(env.POSITIONS_DB);
    const res = await handleRequest(txReq(`/positions/${p.trade_id}/confirm-exit`, { body: {}, token: INGEST_TOKEN }), env);
    expect(res.status).toBe(401);
    expect(env.POSITIONS_DB._positions()[0].state).toBe("closing");
  });

  it("confirms an exit end-to-end with an owner token", async () => {
    const p = seedClosing(env.POSITIONS_DB);
    const token = await mintToken(env);
    const res = await handleRequest(txReq(`/positions/${p.trade_id}/confirm-exit`, { body: { exit_price: 95.5 }, token }), env);
    expect(res.status).toBe(200);
    const { position } = await res.json();
    expect(position.state).toBe("closed");
    expect(position.exit_price).toBe(95.5);
  });

  it("404s an unknown trade_id through the route", async () => {
    const token = await mintToken(env);
    const res = await handleRequest(txReq(`/positions/ghost/reopen`, { body: {}, token }), env);
    expect(res.status).toBe(404);
  });

  it("400s on malformed JSON body", async () => {
    const p = seedClosing(env.POSITIONS_DB);
    const token = await mintToken(env);
    const bad = new Request(`https://finviz-positions.workers.dev/positions/${p.trade_id}/confirm-exit`, {
      method: "POST",
      headers: { authorization: `Bearer ${token}`, "content-type": "application/json" },
      body: "{not json",
    });
    const res = await handleRequest(bad, env);
    expect(res.status).toBe(400);
  });

  it("does not shadow the /positions collection route", async () => {
    const token = await mintToken(env);
    const res = await handleRequest(txReq(`/positions`, { method: "GET", token }), env);
    expect(res.status).toBe(200); // list, not a transition 404
  });

  it("400s (not an uncaught URIError) on a malformed percent-encoded trade_id", async () => {
    const token = await mintToken(env);
    const bad = new Request(`https://finviz-positions.workers.dev/positions/%E0%A4%A/confirm-exit`, {
      method: "POST",
      headers: { authorization: `Bearer ${token}`, origin: "https://clarencelam2000.github.io" },
    });
    const res = await handleRequest(bad, env);
    expect(res.status).toBe(400);
    // Must still be a proper CORS'd json() response, not a raw thrown error.
    expect(res.headers.get("access-control-allow-origin")).toBeTruthy();
  });
});

// ── void (POS-UNDO) ──────────────────────────────────────────────────────────────────────────
describe("applyTransition — void", () => {
  const NOW = new Date("2026-12-18T15:00:00Z");
  const seedOpen = (partial = {}) =>
    db._seedPosition({ ticker: "VRT", state: "open", opened_at: "2026-12-18T14:55:00Z", last_advanced_date: null, ...partial });
  const run = (p, opts = {}) =>
    applyTransition(db, { user_id: "owner", trade_id: p.trade_id, action: "void", now: NOW, ...opts });

  it("voids a fresh open position and appends a voided event (no delete)", async () => {
    const p = seedOpen();
    const res = await run(p);
    expect(res.position.state).toBe("voided");
    expect((await loadPosition(db, "owner", p.trade_id)).state).toBe("voided");
    const evs = (await db.prepare("SELECT event_type FROM position_events WHERE trade_id = ?").bind(p.trade_id).all()).results;
    expect(evs.map((e) => e.event_type)).toEqual(["voided"]);
  });

  it("409s once the window has passed", async () => {
    const p = seedOpen({ opened_at: new Date(NOW.getTime() - (VOID_WINDOW_MINUTES + 1) * 60000).toISOString() });
    const res = await run(p);
    expect(res.status).toBe(409);
    expect((await loadPosition(db, "owner", p.trade_id)).state).toBe("open");
  });

  it("409s when the engine already advanced it", async () => {
    const p = seedOpen({ last_advanced_date: "2026-12-18" });
    expect((await run(p)).status).toBe(409);
  });

  it("409s from managing/closing/closed and when already voided", async () => {
    for (const state of ["managing", "closing", "closed", "voided"]) {
      const p = seedOpen({ state });
      expect((await run(p)).status).toBe(409);
    }
  });

  it("409s with no opened_at", async () => {
    const p = seedOpen({ opened_at: null });
    expect((await run(p)).status).toBe(409);
  });

  it("404s another user's position", async () => {
    const p = seedOpen({ user_id: "someone_else" });
    expect((await run(p)).status).toBe(404);
  });

  it("a second void 409s (double-submit safe) and logs one event", async () => {
    const p = seedOpen();
    await run(p);
    expect((await run(p)).status).toBe(409);
    const n = (await db.prepare("SELECT COUNT(*) c FROM position_events WHERE trade_id = ?").bind(p.trade_id).first()).c;
    expect(n).toBe(1);
  });
});

// ── unconfirm (POS-CLOSE-UNDO) ─────────────────────────────────────────────────────────────
describe("applyTransition — unconfirm", () => {
  const NOW = new Date("2026-12-18T21:10:00Z");
  const seedClosed = (partial = {}) =>
    db._seedPosition({
      ticker: "NVT", state: "closed", confirmation_status: "confirmed",
      closed_at: "2026-12-18T21:05:00Z", exit_price: 166.1,
      expected_exit_price: 167.44, exit_signal_date: "2026-12-17", exit_reason: "stop_hit", ...partial,
    });
  const run = (p, opts = {}) =>
    applyTransition(db, { user_id: "owner", trade_id: p.trade_id, action: "unconfirm", now: NOW, ...opts });

  it("puts a just-confirmed close back to closing with its exit signal intact", async () => {
    const p = seedClosed();
    const res = await run(p);
    expect(res.position.state).toBe("closing");
    const row = await loadPosition(db, "owner", p.trade_id);
    expect(row.state).toBe("closing");
    expect(row.exit_price).toBeNull();
    expect(row.closed_at).toBeNull();
    expect(row.confirmation_status).toBe("unconfirmed");
    expect(row.expected_exit_price).toBe(167.44);
    expect(row.exit_signal_date).toBe("2026-12-17");
    expect(row.exit_reason).toBe("stop_hit");
    const evs = (await db.prepare("SELECT event_type, payload FROM position_events WHERE trade_id = ?").bind(p.trade_id).all()).results;
    expect(evs.map((e) => e.event_type)).toEqual(["unconfirmed"]);
    expect(JSON.parse(evs[0].payload).prior_exit_price).toBe(166.1);
  });

  it("409s after the window, for an auto-confirmed close, and from any other state", async () => {
    const old = seedClosed({ closed_at: new Date(NOW.getTime() - (UNCONFIRM_WINDOW_MINUTES + 1) * 60000).toISOString() });
    expect((await run(old)).status).toBe(409);
    expect((await loadPosition(db, "owner", old.trade_id)).state).toBe("closed");
    expect((await run(seedClosed({ confirmation_status: "auto" }))).status).toBe(409);
    expect((await run(seedClosed({ closed_at: null }))).status).toBe(409);
    for (const state of ["open", "managing", "closing", "voided"]) {
      expect((await run(seedClosed({ state }))).status).toBe(409);
    }
  });

  it("409s when the close's fill was corrected (an auto-confirm corrected reads 'confirmed')", async () => {
    const p = seedClosed({ confirmation_status: "auto" });
    const fix = await applyTransition(db, { user_id: "owner", trade_id: p.trade_id, action: "correct-exit",
      body: { exit_price: 165 }, now: new Date("2026-12-18T21:06:00Z") });
    expect(fix.position.confirmation_status).toBe("confirmed");
    expect((await run(p)).status).toBe(409);
    expect((await loadPosition(db, "owner", p.trade_id)).state).toBe("closed");
  });

  it("404s another user's position; a second unconfirm 409s", async () => {
    expect((await run(seedClosed({ user_id: "someone_else" }))).status).toBe(404);
    const p = seedClosed();
    await run(p);
    expect((await run(p)).status).toBe(409);
  });

  it("the undone close can be confirmed again", async () => {
    const p = seedClosed();
    await run(p);
    const res = await applyTransition(db, { user_id: "owner", trade_id: p.trade_id, action: "confirm-exit", now: NOW });
    expect(res.position.state).toBe("closed");
    expect(res.position.exit_price).toBe(167.44);
  });
});

describe("void — route and exclusion from every state query", () => {
  let env;
  beforeEach(() => {
    env = {
      POSITIONS_SESSION_SECRET: SECRET,
      POSITIONS_AUTH_PASSPHRASE: "correct horse",
      POSITIONS_INGEST_TOKEN: INGEST_TOKEN,
      ALLOWED_ORIGINS: "https://clarencelam2000.github.io",
      POSITIONS_DB: makeD1(),
    };
  });

  it("POST /positions/:id/void works with an owner token, 401 without, rejects the service token", async () => {
    const fresh = new Date().toISOString();
    const p = env.POSITIONS_DB._seedPosition({ ticker: "VRT", state: "open", opened_at: fresh });
    expect((await handleRequest(txReq(`/positions/${p.trade_id}/void`), env)).status).toBe(401);
    expect((await handleRequest(txReq(`/positions/${p.trade_id}/void`, { token: INGEST_TOKEN }), env)).status).toBe(401);
    const token = await mintToken(env, "owner");
    const res = await handleRequest(txReq(`/positions/${p.trade_id}/void`, { token }), env);
    expect(res.status).toBe(200);
    expect((await res.json()).position.state).toBe("voided");
    // Second call: 409 with a reason.
    const again = await handleRequest(txReq(`/positions/${p.trade_id}/void`, { token }), env);
    expect(again.status).toBe(409);
    expect((await again.json()).error).toMatch(/voided/);
  });

  it("POST /positions/:id/unconfirm needs the owner token", async () => {
    const p = env.POSITIONS_DB._seedPosition({ ticker: "NVT", state: "closed", confirmation_status: "confirmed",
      closed_at: new Date().toISOString(), exit_price: 10, expected_exit_price: 10 });
    expect((await handleRequest(txReq(`/positions/${p.trade_id}/unconfirm`), env)).status).toBe(401);
    expect((await handleRequest(txReq(`/positions/${p.trade_id}/unconfirm`, { token: INGEST_TOKEN }), env)).status).toBe(401);
    const token = await mintToken(env, "owner");
    const res = await handleRequest(txReq(`/positions/${p.trade_id}/unconfirm`, { token }), env);
    expect(res.status).toBe(200);
    expect((await res.json()).position.state).toBe("closing");
  });

  it("a voided row is absent from GET /positions (no filter and every ?state=)", async () => {
    const token = await mintToken(env, "owner");
    env.POSITIONS_DB._seedPosition({ ticker: "GONE", state: "voided" });
    env.POSITIONS_DB._seedPosition({ ticker: "KEEP", state: "open" });
    const all = await (await handleRequest(new Request("https://x.workers.dev/positions", { headers: { authorization: `Bearer ${token}` } }), env)).json();
    expect(all.positions.map((p) => p.ticker)).toEqual(["KEEP"]);
    const st = await (await handleRequest(new Request("https://x.workers.dev/positions?state=open,managing,closing,closed", { headers: { authorization: `Bearer ${token}` } }), env)).json();
    expect(st.positions.map((p) => p.ticker)).toEqual(["KEEP"]);
  });

  it("a voided row is absent from the held-tickers union", async () => {
    env.POSITIONS_DB._seedPosition({ ticker: "GONE", state: "voided" });
    env.POSITIONS_DB._seedPosition({ ticker: "KEEP", state: "open" });
    const res = await handleRequest(
      new Request("https://x.workers.dev/held-tickers", { headers: { authorization: `Bearer ${INGEST_TOKEN}` } }),
      env
    );
    const body = await res.json();
    expect(JSON.stringify(body)).toContain("KEEP");
    expect(JSON.stringify(body)).not.toContain("GONE");
  });
});
