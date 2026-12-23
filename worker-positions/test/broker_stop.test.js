import { describe, it, expect, beforeEach } from "vitest";
import { makeD1 } from "./helpers/d1.js";
import { ackStop, recordStop } from "../src/transitions.js";
import { listPositions } from "../src/positions.js";

const T = (d) => new Date(`${d}T18:00:00Z`);
let db, p;
beforeEach(() => { db = makeD1(); p = db._seedPosition({ ticker: "VRT", state: "managing", entry_date: "2026-01-02", entry_price: 100, initial_stop: 90, current_stop: 96 }); });
const set = (price, d, user_id = "owner") => recordStop(db, { user_id, trade_id: p.trade_id, body: { price }, now: T(d) });
const ack = (d) => ackStop(db, { user_id: "owner", trade_id: p.trade_id, now: T(d) });
const broker = async () => (await listPositions(db, "owner"))[0].broker;
const moved = (d, to) => db.prepare("INSERT INTO position_events (trade_id, user_id, ts, trade_date, event_type, payload) VALUES (?, 'owner', ?, ?, 'stop_moved', ?)")
  .bind(p.trade_id, `${d}T22:00:00Z`, d, JSON.stringify({ to })).run();

describe("the owner's broker stop (TRADE-STOPS)", () => {
  it("nothing recorded: an ack alone changes nothing", async () => {
    await ack("2026-02-02");
    expect(await broker()).toEqual({ own: null, date: null, fresh: false, stops: null });
  });

  it("the newest word wins; the engine's columns are never written", async () => {
    const before = JSON.stringify(db._positions()[0]);
    const r = await set(93.5, "2026-02-03");
    expect(r.broker).toEqual({ own: 93.5, date: "2026-02-03", fresh: true, stops: [["2026-02-03", 93.5]] });
    await moved("2026-02-04", 98);
    expect((await broker()).fresh).toBe(false);
    expect((await broker()).own).toBe(93.5);
    expect((await ack("2026-02-05")).broker).toEqual({ own: null, date: "2026-02-05", fresh: true, stops: [["2026-02-03", 93.5], ["2026-02-05", 96]] });
    expect(JSON.stringify(db._positions()[0])).toBe(before);
  });

  it("back to the app's stop is saved even when that price was acked before", async () => {
    await ack("2026-02-02");
    await set(93.5, "2026-02-03");
    expect((await ack("2026-02-03")).broker.own).toBe(null);
    await ack("2026-02-04");
    expect(db._events().filter((e) => e.event_type === "stop_ack")).toHaveLength(2);
  });

  it("refuses bad prices, other users and finished trades", async () => {
    for (const x of [0, -1, "93", null, NaN]) expect((await set(x, "2026-02-03")).status).toBe(400);
    expect((await set(93, "2026-02-03", "someone")).status).toBe(404);
    await db.prepare("UPDATE positions SET state='closed'").run();
    expect((await set(93, "2026-02-03")).status).toBe(409);
    expect(db._events().filter((e) => e.event_type === "owner_stop")).toHaveLength(0);
  });
});
