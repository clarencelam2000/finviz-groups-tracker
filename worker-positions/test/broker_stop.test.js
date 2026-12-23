import { describe, it, expect, beforeEach } from "vitest";
import { makeD1 } from "./helpers/d1.js";
import { ackStop, recordStop } from "../src/transitions.js";
import { listPositions } from "../src/positions.js";

const T = (d) => new Date(`${d}T18:00:00Z`);
let db, p;
beforeEach(() => { db = makeD1(); p = db._seedPosition({ ticker: "VRT", state: "managing", entry_date: "2026-01-02", entry_price: 100, initial_stop: 90, current_stop: 96 }); });
const set = (price, d, user_id = "owner", seen) => recordStop(db, { user_id, trade_id: p.trade_id, body: { price, seen }, now: T(d) });
const ack = (d) => ackStop(db, { user_id: "owner", trade_id: p.trade_id, now: T(d) });
const broker = async () => (await listPositions(db, "owner"))[0].broker;
const moved = async (d, to) => { await db.prepare("UPDATE positions SET current_stop = ? WHERE trade_id = ?").bind(to, p.trade_id).run(); return db.prepare("INSERT INTO position_events (trade_id, user_id, ts, trade_date, event_type, payload) VALUES (?, 'owner', ?, ?, 'stop_moved', ?)")
  .bind(p.trade_id, `${d}T22:00:00Z`, d, JSON.stringify({ to })).run(); };

describe("the owner's broker stop (TRADE-STOPS)", () => {
  it("nothing recorded: an ack alone changes nothing", async () => {
    await ack("2026-02-02");
    expect(await broker()).toEqual({ at: null, date: null, fresh: false, own: false, stops: null });
  });

  it("the newest word wins; the engine's columns are never written", async () => {
    const r = await set(93.5, "2026-02-03");
    expect(r.broker).toEqual({ at: 93.5, date: "2026-02-03", fresh: true, own: true, stops: [["2026-02-03", 93.5]] });
    await moved("2026-02-04", 98);
    const before = JSON.stringify(db._positions()[0]);
    expect((await broker()).fresh).toBe(false);
    expect((await broker()).at).toBe(93.5);
    expect((await ack("2026-02-05")).broker).toEqual({ at: 98, date: "2026-02-05", fresh: true, own: false, stops: [["2026-02-03", 93.5], ["2026-02-05", 98]] });
    await set(94, "2026-02-06");
    expect(JSON.stringify(db._positions()[0])).toBe(before);
  });

  it("back to the app's stop is saved even when that price was acked before", async () => {
    await ack("2026-02-02");
    await set(93.5, "2026-02-03");
    expect((await ack("2026-02-03")).broker.at).toBe(96);
    await ack("2026-02-04");
    expect(db._events().filter((e) => e.event_type === "stop_ack")).toHaveLength(2);
  });

  it("an ack stays your resting stop after the app moves on", async () => {
    await set(93.5, "2026-02-03");
    await ack("2026-02-03");
    await moved("2026-02-04", 98);
    expect(await broker()).toMatchObject({ at: 96, fresh: false });
  });

  it("a stale screen: the typed price is kept, and the app's move is still to do", async () => {
    await moved("2026-02-04", 98);                                    // the screen still shows 96
    const r = await set(96, "2026-02-05", "owner", 96);
    expect(r).toMatchObject({ broker: { at: 96, fresh: false }, current_stop: 98 });
    expect(await ackStop(db, { user_id: "owner", trade_id: p.trade_id, seen: 96 })).toEqual({ error: "the app's stop is now 98.00", status: 409 });
    const same = await set(98, "2026-02-05", "owner", 96);
    expect(same).toMatchObject({ stop_ack_value: 98, broker: { at: 98, fresh: true } });
  });

  it("many edits don't crowd out the stop moves on the card", async () => {
    await moved("2026-02-04", 98);
    for (let i = 0; i < 9; i++) await set(90 + i / 10, "2026-02-05");
    expect((await listPositions(db, "owner"))[0].events.map((e) => e.event_type).sort()).toEqual(["owner_stop", "stop_moved"]);
  });

  it("refuses bad prices, other users and finished trades", async () => {
    for (const x of [0, -1, "93", null, NaN]) expect((await set(x, "2026-02-03")).status).toBe(400);
    expect((await set(93, "2026-02-03", "someone")).status).toBe(404);
    await db.prepare("UPDATE positions SET state='closed'").run();
    expect((await set(93, "2026-02-03")).status).toBe(409);
    expect(db._events().filter((e) => e.event_type === "owner_stop")).toHaveLength(0);
  });
});
