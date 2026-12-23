// TRADE-FILLS (2026-12-23, owner; issue #670): what the owner really sold, next to what the engine modeled.
//
// The engine's `partial_exit` is a RULE firing (advance.js scale-out), not a sale, and an exit has a fill
// price but no fill date. The owner's own record lives in the append-only ledger as `owner_sales` events;
// no `positions` column is written and advance()/the sweep never read it, so it can't change a signal.
//
// Payload (each key optional; the newest event carrying a key wins, so an edit is a new event):
//   trims:     [[date, price, qty], ...]  the FULL list, oldest first; [] = "I sold nothing before the exit";
//              null = not recorded (also clears an earlier record)
//   exit_date: 'YYYY-MM-DD' | null        the ET day the rest was sold; counts only for the close it was
//                                         recorded on (event ts >= closed_at), so a reopen drops it

import { etDateStr, isoUtc } from "./time.js";

// SALES_MAX: most trims one position may carry. Only a bound on the payload; raise it freely.
export const SALES_MAX = 30;

function dayError(d, name, entry_date, today) {
  const t = typeof d === "string" && /^\d{4}-\d{2}-\d{2}$/.test(d) ? new Date(d + "T00:00:00Z") : null;
  if (!t || isNaN(t.getTime()) || t.toISOString().slice(0, 10) !== d) return `${name} must be YYYY-MM-DD`;
  if (t.getUTCDay() === 0 || t.getUTCDay() === 6) return `${name} is on a weekend`;
  if (d > today) return `${name} cannot be in the future`;
  if (entry_date && d < entry_date) return `${name} is before the entry`;
  return null;
}

// PURE. The owner's record from a trade's events (newest first, payload parsed).
// → { trims: [...]|null, exit_date: string|null, rev }; rev = id of the newest owner_sales event (0 = none).
export function ownerSales(newestFirst, pos) {
  // By id, not clock: `rev` is what saveSales compares with MAX(id).
  const evs = newestFirst.filter((e) => e.event_type === "owner_sales").sort((a, b) => b.id - a.id);
  const trims = evs.find((e) => "trims" in e.payload);
  const exit = evs.find((e) => "exit_date" in e.payload);
  const live = exit && pos.state === "closed" && pos.closed_at && exit.ts >= pos.closed_at;
  return { trims: trims ? trims.payload.trims : null, trims_date: trims && trims.payload.trims ? trims.trade_date : null, exit_date: live ? exit.payload.exit_date : null, rev: evs.length ? evs[0].id : 0 };
}

// PURE. → { ok, value: { trims, exit_date? } } or { ok: false, error }. exit_date: undefined = not sent.
export function validateSales(body, pos, today) {
  if (!body || !(body.trims === null || Array.isArray(body.trims))) return { ok: false, error: "trims must be a list or null" };
  if (body.trims && body.trims.length > SALES_MAX) return { ok: false, error: `at most ${SALES_MAX} trims` };
  const trims = [];
  for (const t of body.trims || []) {
    const e = dayError(t && t.date, "trim date", pos.entry_date, today);
    if (e) return { ok: false, error: e };
    if (![t.price, t.qty].every((x) => typeof x === "number" && Number.isFinite(x) && x > 0)) {
      return { ok: false, error: "trim price and shares must be numbers > 0" };
    }
    trims.push([t.date, t.price, t.qty]);
  }
  trims.sort((a, b) => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0));
  if (trims.length && !(trims.reduce((s, t) => s + t[2], 0) < pos.initial_qty)) {
    return { ok: false, error: "trims must leave some shares for the exit" };
  }
  const value = { trims: body.trims ? trims : null };
  if (body.exit_date !== undefined) {
    if (pos.state !== "closed") return { ok: false, error: "exit_date needs a closed position" };
    const e = body.exit_date === null ? null : exitDateError(body.exit_date, pos, trims, today);
    if (e) return { ok: false, error: e };
    value.exit_date = body.exit_date;
  }
  return { ok: true, value };
}

export function exitDateError(d, pos, trims, today) {
  const e = dayError(d, "exit_date", pos.entry_date, today);
  if (e) return e;
  return (trims || []).some((t) => t[0] > d) ? "exit_date is before a trim" : null;
}

// The owner's current record for one position (used by the save below and by confirm-exit).
export async function loadSales(db, user_id, pos) {
  const { results } = await db
    .prepare(
      `SELECT id, ts, event_type, trade_date, payload FROM position_events
       WHERE trade_id = ? AND user_id = ? AND event_type = 'owner_sales' ORDER BY id DESC`
    )
    .bind(pos.trade_id, user_id)
    .all();
  return ownerSales(results.map((r) => ({ ...r, payload: JSON.parse(r.payload || "{}") })), pos);
}

// Append one owner_sales event. `body.rev` = the record the client edited; a newer one (another device)
// is a 409, never a silent overwrite. The state is guarded too, as persistTransition does.
export async function saveSales(db, { user_id, pos, body, now = new Date() }) {
  if (pos.state === "voided") return { error: "not found", status: 404 };
  const v = validateSales(body, pos, etDateStr(now));
  if (!v.ok) return { error: v.error, status: 400 };
  if (!Number.isInteger(body.rev)) return { error: "rev is required", status: 400 };
  // An exit date already on file must stay on or after the last trim.
  if (v.value.exit_date === undefined) {
    const cur = await loadSales(db, user_id, pos);
    if (cur.exit_date && (v.value.trims || []).some((t) => t[0] > cur.exit_date)) return { error: "a trim is after the exit date", status: 400 };
  }
  const res = await db
    .prepare(
      `INSERT INTO position_events (trade_id, user_id, ts, trade_date, event_type, payload)
       SELECT ?, ?, ?, ?, 'owner_sales', ?
       WHERE EXISTS (SELECT 1 FROM positions WHERE trade_id = ? AND user_id = ? AND state = ?)
         AND COALESCE((SELECT MAX(id) FROM position_events
                       WHERE trade_id = ? AND user_id = ? AND event_type = 'owner_sales'), 0) = ?`
    )
    .bind(
      pos.trade_id, user_id, isoUtc(now), etDateStr(now), JSON.stringify(v.value),
      pos.trade_id, user_id, pos.state, pos.trade_id, user_id, body.rev
    )
    .run();
  if (res && res.meta && res.meta.changes === 0) return { error: "changed on another device, reload", status: 409 };
  return { sales: await loadSales(db, user_id, pos) };
}
