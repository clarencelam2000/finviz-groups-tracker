import { describe, it, expect, beforeEach } from "vitest";
import { makeD1 } from "./helpers/d1.js";
import { applyTransition, recordSales } from "../src/transitions.js";
import { listPositions } from "../src/positions.js";
import { validateSales, SALES_MAX } from "../src/sales.js";
import { handleRequest } from "../src/index.js";
import { mintToken } from "../src/auth.js";

const T = (d) => new Date(`${d}T22:00:00Z`);
const NOW = T("2026-02-20");
let db;
beforeEach(() => { db = makeD1(); });
const seed = (over = {}) => db._seedPosition({ ticker: "VRT", state: "managing", entry_date: "2026-01-02", entry_price: 100, initial_stop: 90,
  initial_qty: 100, remaining_qty: 80, current_stop: 96, ...over });
const closing = { state: "closing", expected_exit_price: 96, exit_signal_date: "2026-02-10", exit_reason: "stop_hit" };
const save = (p, body, now = NOW, user_id = "owner") => recordSales(db, { user_id, trade_id: p.trade_id, body, now });
const row = async () => (await listPositions(db, "owner"))[0];
const one = [{ date: "2026-02-03", price: 130, qty: 10 }];

describe("owner sales (TRADE-FILLS)", () => {
  it("records, replaces and clears trims without touching the engine's columns", async () => {
    const p = seed(), before = JSON.stringify(db._positions()[0]);
    expect((await row()).sales).toEqual({ trims: null, trims_date: null, exit_date: null, rev: 0 });
    const a = await save(p, { trims: [{ date: "2026-02-05", price: 131, qty: 5 }, ...one], rev: 0 });
    expect(a.sales.trims).toEqual([["2026-02-03", 130, 10], ["2026-02-05", 131, 5]]);
    const b = await save(p, { trims: [], rev: a.sales.rev });
    expect(b.sales.trims).toEqual([]);
    expect((await row()).sales).toEqual(b.sales);
    expect(JSON.stringify(db._positions()[0])).toBe(before);
    expect(db._events().filter((e) => e.event_type === "owner_sales")).toHaveLength(2);
  });

  it("refuses to overwrite a record saved elsewhere since", async () => {
    const p = seed();
    await save(p, { trims: one, rev: 0 });
    expect((await save(p, { trims: [], rev: 0 })).status).toBe(409);
    expect((await row()).sales.trims).toHaveLength(1);
    expect((await save(p, { trims: [] })).status).toBe(400);
  });

  it("null clears the record; edits don't crowd the card's events; a clock step back can't hide a save", async () => {
    const p = seed();
    await db.prepare("INSERT INTO position_events (trade_id, user_id, ts, trade_date, event_type, payload) VALUES (?, 'owner', '2026-02-02T22:00:00Z', '2026-02-02', 'stop_moved', '{\"to\":99}')").bind(p.trade_id).run();
    let rev = 0;
    for (let i = 0; i < 9; i++) rev = (await save(p, { trims: one, rev })).sales.rev;
    expect((await row()).events.map((e) => e.event_type)).toEqual(["owner_sales", "stop_moved"]);
    const back = await save(p, { trims: null, rev }, T("2026-02-19"));
    expect(back.sales.trims).toBe(null);
    expect(back.sales.rev).toBeGreaterThan(rev);
    expect((await row()).sales).toEqual(back.sales);
  });

  it("another user's trade is not found", async () => {
    expect((await save(seed(), { trims: one, rev: 0 }, NOW, "someone")).status).toBe(404);
    expect((await save(seed({ state: "voided" }), { trims: one, rev: 0 })).status).toBe(404);
  });

  it("validates dates, prices, shares and the total", () => {
    const pos = { state: "managing", entry_date: "2026-01-05", initial_qty: 10 }, today = "2026-02-20";
    const bad = (t) => validateSales({ trims: [{ date: "2026-02-03", price: 5, qty: 2, ...t }] }, pos, today).ok;
    expect(bad({})).toBe(true);
    for (const t of [{ date: "2026-02-30" }, { date: "2026-02-07" }, { date: "2026-02-23" }, { date: "2026-01-02" }, { date: null },
      { price: 0 }, { price: "5" }, { qty: -1 }, { qty: 10 }, { qty: Infinity }]) expect(bad(t)).toBe(false);
    expect(validateSales({}, pos, today).ok).toBe(false);
    expect(validateSales({ trims: Array(SALES_MAX + 1).fill({ date: "2026-02-03", price: 5, qty: 0.1 }) }, pos, today).ok).toBe(false);
    expect(validateSales({ trims: [], exit_date: "2026-02-03" }, pos, today).ok).toBe(false);
  });

  it("the exit date rides on confirm and is dropped by a reopen, also after the next close", async () => {
    const p = seed(closing);
    const act = (action, body, now) => applyTransition(db, { user_id: "owner", trade_id: p.trade_id, action, body, now });
    expect((await act("confirm-exit", { exit_date: "2026-03-02" }, NOW)).status).toBe(400);
    expect(db._positions()[0].state).toBe("closing");
    await act("confirm-exit", { exit_price: 95, exit_date: "2026-02-11" }, NOW);
    expect((await row()).sales.exit_date).toBe("2026-02-11");
    await act("reopen", {}, T("2026-02-23"));
    expect((await row()).sales.exit_date).toBe(null);
    await db.prepare("UPDATE positions SET state='closing', expected_exit_price=97, exit_signal_date='2026-02-24' WHERE trade_id=?").bind(p.trade_id).run();
    await act("confirm-exit", {}, T("2026-02-25"));
    expect((await row()).sales.exit_date).toBe(null);
  });

  it("keeps the exit date and the trims in order", async () => {
    const p = seed({ ...closing, state: "closed", exit_price: 96, closed_at: "2026-02-12T22:00:00Z" });
    const a = await save(p, { trims: one, exit_date: "2026-02-11", rev: 0 });
    expect(a.sales.exit_date).toBe("2026-02-11");
    expect((await save(p, { trims: one, exit_date: "2026-02-02", rev: a.sales.rev })).status).toBe(400);
    expect((await save(p, { trims: [{ ...one[0], date: "2026-02-12" }], rev: a.sales.rev })).status).toBe(400);
    expect((await save(p, { trims: one, exit_date: null, rev: a.sales.rev })).sales.exit_date).toBe(null);
  });

  it("route: needs a sign-in, saves with one", async () => {
    const env = { POSITIONS_DB: db, POSITIONS_SESSION_SECRET: "s".repeat(40), POSITIONS_AUTH_PASSPHRASE: "x" }, p = seed();
    const post = (h) => handleRequest(new Request(`https://x.dev/positions/${p.trade_id}/sales`, { method: "POST", headers: { "content-type": "application/json", ...h },
      body: JSON.stringify({ trims: one, rev: 0 }) }), env);
    expect((await post({})).status).toBe(401);
    const res = await post({ authorization: `Bearer ${await mintToken(env, "owner")}` });
    expect(res.status).toBe(200);
    expect((await res.json()).sales.trims).toHaveLength(1);
  });
});
