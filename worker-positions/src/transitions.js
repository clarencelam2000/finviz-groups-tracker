// Owner-driven state-transition wiring for finviz-positions — WS5 phase 3b-ii (SPRINT WS5-3b-ii).
//
// advance.js (phase 3a) already contains the PURE transition functions — confirmExit, stillHolding,
// correctExit, reopen (and autoConfirm, wired into the sweep, not here). This module is their D1
// wiring: load one position (user-scoped), enforce the state precondition, call the pure function,
// and persist the result under a compare-and-set guard. Nothing here re-implements transition logic.
//
// These are the mirror image of sweep.js's engine path: the sweep NEVER writes exit_price/closed_at/
// confirmation_status (persistAdvance's UPDATE is deliberately narrow) precisely because THOSE
// columns are user-owned and written HERE. persistTransition() is the only place the engine's
// exit-signal (Closing) becomes a settled, user-confirmed close.
//
// Design: planning/trade-lifecycle-engine.md §4 (state machine), §7 (edit/undo/confirm edge cases),
// §11; ADR-012. worker-positions/CLAUDE.md § Phase 3b-ii.

import { confirmExit, stillHolding, correctExit, reopen, effectiveConfig } from "./advance.js";
import { brokerStops, sameStop } from "./positions.js";
import { exitDateError, loadSales, saveSales } from "./sales.js";
import { etDateStr, isoUtc } from "./time.js";

// VOID_WINDOW_MINUTES (POS-UNDO, 2026-12-19): how long after a position is created (`opened_at`) the owner
// may void it ("Undo" toast in the PWA lasts 10 s; the server window is wider so a slow tap or a
// retry still works). Void is allowed only while state = 'open' AND last_advanced_date IS NULL (the
// engine never touched it) AND age <= this many minutes. Voiding never deletes: it sets state =
// 'voided' and appends a 'voided' event (position_events stays append-only). 'voided' is excluded from
// every state list (ALL_STATES, LIVE_STATES, HELD_STATES, ADVANCEABLE_STATES) and from the no-filter
// GET /positions. Documented in README § Configurable parameters + worker-positions/CLAUDE.md.
export const VOID_WINDOW_MINUTES = 15;

// UNCONFIRM_WINDOW_MINUTES (POS-CLOSE-UNDO, 2026-12-19): how long after the owner confirms an exit
// (`closed_at`) the PWA's "Closed X · Undo" toast may take it back. `POST /positions/:id/unconfirm`
// works only for state 'closed' with confirmation_status 'confirmed' (the owner's own confirm, never
// the nightly auto-confirm) within this many minutes. It returns the row to 'closing' exactly as it
// was before the confirm: exit_price / closed_at cleared, confirmation_status 'unconfirmed'; the exit
// signal (expected_exit_price, exit_signal_date, exit_reason) was never cleared by confirmExit, so it
// is still there. Appends an 'unconfirmed' event. Documented in README § Configurable parameters +
// worker-positions/README.md + worker-positions/CLAUDE.md.
export const UNCONFIRM_WINDOW_MINUTES = 15;

function isNum(x) {
  return typeof x === "number" && Number.isFinite(x);
}

// ── The columns persistTransition() may write. Deliberately the COMPLEMENT of persistAdvance()'s
// set: state + the four exit-signal fields + the three settled-close fields + caution_flag. It
// NEVER writes the other engine-managed columns (profit_floor, trail_basis, remaining_qty,
// highest_trim_atr, days_to_earnings, last_advanced_date) — those are the sweep's, and keeping the
// two write paths' column lists disjoint (except caution_flag and current_stop, legitimately reset by
// stillHolding/reopen) is what stops either path from clobbering the other's fields. current_stop is
// written ONLY by those two (RESUME_COLS, ENGINE-RULES): both start from closing/closed — a state the
// sweep does not advance — so there is no live contention on either column.
const TRANSITION_COLS = [
  "state",
  "expected_exit_price",
  "exit_signal_date",
  "exit_reason",
  "exit_price",
  "closed_at",
  "confirmation_status",
  "caution_flag",
];
const RESUME_COLS = [...TRANSITION_COLS, "current_stop"];

// ── loadPosition(db, user_id, trade_id) — a single position, user-scoped, meta parsed to an object.
// User-scoped on purpose (the app-layer tenant boundary; D1 has no RLS): a trade_id belonging to
// another user returns null → the route 404s, never leaking existence. `meta` is a JSON TEXT column
// but effectiveConfig() reads it as an object, so parse it here at the load boundary (same rule as
// sweep.js's loadAdvanceablePositions — skip it and per-position config overrides silently vanish).
export async function loadPosition(db, user_id, trade_id) {
  const row = await db
    .prepare("SELECT * FROM positions WHERE trade_id = ? AND user_id = ?")
    .bind(trade_id, user_id)
    .first();
  if (!row) return null;
  let meta = {};
  try {
    meta = JSON.parse(row.meta || "{}");
  } catch {
    meta = {};
  }
  return { ...row, meta };
}

// ── persistTransition(db, {...}) — the ONLY DB-write path for the owner transitions. ─────────────
// Same compare-and-set idempotency shape as sweep.js's persistAdvance(), but the version column is
// `state` (not last_advanced_date): a transition is valid only from a known pre-state, and guarding
// on it makes a double-submit safe — two concurrent "confirm exit" requests both read `closing`,
// but only the first's UPDATE matches `state = 'closing'`; the second affects zero rows (and its
// guarded event INSERTs find nothing), so it no-ops instead of double-closing or double-logging.
//
// Ordering is load-bearing, identical to persistAdvance: guarded event INSERTs FIRST, the CAS UPDATE
// LAST. A transition that changes state (confirm/still-holding/reopen) would, if the UPDATE ran
// first, move `state` out from under every event statement's `WHERE EXISTS (... state = ?)` guard in
// the SAME batch and silently drop them. Events-first means the whole batch applies against one
// snapshot, or (on a lost CAS race) none of it does — never a partial apply.
//
// `state` is NOT NULL in the schema, so `state = ?` is a plain equality (unlike persistAdvance's
// nullable last_advanced_date, which needs `IS`). user_id is in every guard too — defense in depth
// on top of the user-scoped load, so no batch can ever touch another user's row.
export async function persistTransition(db, { trade_id, user_id, expectedState, position, events, now_iso, cols = TRANSITION_COLS }) {
  const stmts = [];

  for (const ev of events) {
    stmts.push(
      db
        .prepare(
          `INSERT INTO position_events (trade_id, user_id, ts, trade_date, event_type, payload)
           SELECT ?, ?, ?, ?, ?, ? WHERE EXISTS (
             SELECT 1 FROM positions WHERE trade_id = ? AND user_id = ? AND state = ?
           )`
        )
        .bind(
          trade_id,
          user_id,
          now_iso,
          ev.trade_date,
          ev.event_type,
          JSON.stringify(ev.payload || {}),
          trade_id,
          user_id,
          expectedState
        )
    );
  }

  stmts.push(
    db
      .prepare(
        `UPDATE positions SET ${cols.map((col) => `${col} = ?`).join(", ")}
         WHERE trade_id = ? AND user_id = ? AND state = ?`
      )
      .bind(...cols.map((col) => position[col]), trade_id, user_id, expectedState)
  );

  const results = await db.batch(stmts);
  const updateResult = results[results.length - 1];
  // Prefer the driver's change count; fall back to `true` if some driver omits meta.changes (matches
  // persistAdvance's reasoning — assume-applied beats a false negative on every write).
  const applied =
    updateResult && updateResult.meta && typeof updateResult.meta.changes === "number"
      ? updateResult.meta.changes === 1
      : true;
  return { applied };
}

// ── ackStop(db, {...}) — WS5-7 owner "✓ Updated" tap, event-only, NOT a transition. ────────────────
// Records that the owner raised their broker's resting stop to the position's CURRENT stop. This is
// deliberately NOT routed through applyTransition/persistTransition: it writes NO `positions` column
// (unlike every transition above, which writes exactly TRANSITION_COLS), so it can never clobber
// either the engine's write path (sweep.js's persistAdvance, which owns current_stop/profit_floor/
// trail_basis/etc) or persistTransition's own columns — it shares no row with either. It only ever
// APPENDS a single `stop_ack` event to the append-only position_events ledger (a new event_type; no
// migration needed, event_type has no CHECK constraint — see CLAUDE.md § the owner transitions).
// Idempotent: a repeated tap while current_stop hasn't moved does not append a duplicate event, so
// mashing the button doesn't spam the activity trail.
export async function ackStop(db, { user_id, trade_id, seen, now = new Date() }) {
  const pos = await loadPosition(db, user_id, trade_id); // user-scoped -> null 404s (no existence leak)
  if (!pos) return { error: "not found", status: 404 };
  const value = pos.current_stop;
  if (!isNum(value)) {
    return { error: "position has no current_stop to acknowledge", status: 409 };
  }
  // The owner confirms the price on their screen; the sweep may have moved the stop since.
  if (isNum(seen) && !sameStop(seen, value)) return { error: `the app's stop is now ${value.toFixed(2)}`, status: 409 };
  const now_iso = isoUtc(now);
  const trade_date = etDateStr(now);
  // Guarded insert: only append if the newest word on the broker's stop (an ack, or the owner's own
  // price: TRADE-STOPS) isn't already an ack of this value.
  // Keeps the activity trail clean on repeated taps. (Append-only; corrections are new events.)
  await db
    .prepare(
      `INSERT INTO position_events (trade_id, user_id, ts, trade_date, event_type, payload)
       SELECT ?, ?, ?, ?, 'stop_ack', ?
       WHERE NOT EXISTS (
         SELECT 1 FROM position_events
         WHERE trade_id = ? AND user_id = ? AND event_type = 'stop_ack'
           AND json_extract(payload, '$.value') = ?
           AND id = (SELECT MAX(id) FROM position_events
                     WHERE trade_id = ? AND user_id = ? AND event_type IN ('stop_ack', 'owner_stop'))
       )`
    )
    .bind(
      trade_id, user_id, now_iso, trade_date,
      JSON.stringify({ value, basis: pos.trail_basis ?? null }),
      trade_id, user_id, value, trade_id, user_id
    )
    .run();
  return { ok: true, stop_ack_value: value, broker: await loadBroker(db, user_id, trade_id, value) };
}

// ── applyTransition(db, {...}) — the route handler's single entry point. ─────────────────────────
// Returns { position } on success (meta as an object, matching /positions), or { error, status } on
// a precondition failure (404 not found, 409 wrong state / lost CAS race, 400 bad input). PURE of
// the HTTP layer — index.js only maps this to a Response.
//
// State preconditions (§4 state machine): confirm-exit and still-holding require `closing` (there is
// an exit signal to resolve); correct-exit and reopen require `closed` (there is a settled close to
// amend). Any other current state is a 409, not a silent no-op — the caller asked for something the
// position can't do right now.
export async function applyTransition(db, { user_id, trade_id, action, body = {}, now = new Date() }) {
  const pos = await loadPosition(db, user_id, trade_id);
  if (!pos) return { error: "not found", status: 404 };

  const now_iso = isoUtc(now);
  const trade_date = etDateStr(now); // the ET session this owner action is stamped to in the ledger.
  const cfg = effectiveConfig(pos);

  let outcome;
  let expectedState;

  if (action === "confirm-exit") {
    if (pos.state !== "closing") return { error: `cannot confirm-exit from state '${pos.state}'`, status: 409 };
    // Editable actual fill (§7): body.exit_price overrides the modeled expected_exit_price, but only
    // if it is a real positive number — a client sending 0/negative/non-numeric must not record a
    // bogus fill (confirmExit()'s own isNum() would happily accept 0). Omitted → default to expected.
    let exit_price;
    if (body.exit_price === undefined || body.exit_price === null) {
      exit_price = pos.expected_exit_price;
      if (!isNum(exit_price)) return { error: "no exit_price given and no expected_exit_price on file", status: 400 };
    } else if (isNum(body.exit_price) && body.exit_price > 0) {
      exit_price = body.exit_price;
    } else {
      return { error: "exit_price must be a number > 0", status: 400 };
    }
    outcome = confirmExit(pos, { exit_price, trade_date, now_iso });
    // TRADE-FILLS: the day it was really sold, in the same batch as the close (optional).
    if (body.exit_date !== undefined && body.exit_date !== null) {
      const cur = await loadSales(db, user_id, pos);
      const e = exitDateError(body.exit_date, pos, cur.trims, trade_date);
      if (e) return { error: e, status: 400 };
      outcome.events.push({ event_type: "owner_sales", payload: { exit_date: body.exit_date } });
    }
    expectedState = "closing";
  } else if (action === "still-holding") {
    if (pos.state !== "closing") return { error: `cannot still-holding from state '${pos.state}'`, status: 409 };
    outcome = stillHolding(pos, cfg, { trade_date });
    expectedState = "closing";
  } else if (action === "correct-exit") {
    if (pos.state !== "closed") return { error: `cannot correct-exit from state '${pos.state}'`, status: 409 };
    if (!isNum(body.exit_price) || body.exit_price <= 0) return { error: "exit_price must be a number > 0", status: 400 };
    outcome = correctExit(pos, { exit_price: body.exit_price, trade_date });
    expectedState = "closed";
  } else if (action === "reopen") {
    if (pos.state !== "closed") return { error: `cannot reopen from state '${pos.state}'`, status: 409 };
    outcome = reopen(pos, { trade_date });
    expectedState = "closed";
  } else if (action === "unconfirm") {
    if (pos.state !== "closed") return { error: `cannot unconfirm from state '${pos.state}'`, status: 409 };
    if (pos.confirmation_status !== "confirmed") {
      return { error: "cannot unconfirm: only a close you confirmed can be undone", status: 409 };
    }
    const closedMs = Date.parse(pos.closed_at || "");
    if (!Number.isFinite(closedMs)) return { error: "cannot unconfirm: position has no close time", status: 409 };
    if (now.getTime() - closedMs > UNCONFIRM_WINDOW_MINUTES * 60 * 1000) {
      return { error: `cannot unconfirm: more than ${UNCONFIRM_WINDOW_MINUTES} minutes since it was closed`, status: 409 };
    }
    // correctExit() sets 'confirmed' on any close, the nightly auto-confirm included, and keeps
    // closed_at: a corrected close is not a plain confirm to take back (going to closing would let
    // the next sweep auto-confirm at the modeled price and drop the correction).
    const corrected = await db
      .prepare(`SELECT 1 FROM position_events WHERE trade_id = ? AND user_id = ? AND event_type = 'exit_corrected' AND ts >= ? LIMIT 1`)
      .bind(trade_id, user_id, pos.closed_at)
      .first();
    if (corrected) return { error: "cannot unconfirm: this close's fill was corrected", status: 409 };
    outcome = {
      position: { ...pos, state: "closing", exit_price: null, closed_at: null, confirmation_status: "unconfirmed" },
      events: [{ event_type: "unconfirmed", payload: { prior_exit_price: pos.exit_price, closed_at: pos.closed_at } }],
      trade_date,
    };
    expectedState = "closed";
  } else if (action === "void") {
    if (pos.state !== "open") return { error: `cannot void from state '${pos.state}'`, status: 409 };
    if (pos.last_advanced_date != null) {
      return { error: "cannot void: the daily engine has already processed this position", status: 409 };
    }
    const openedMs = Date.parse(pos.opened_at || "");
    if (!Number.isFinite(openedMs)) return { error: "cannot void: position has no creation time", status: 409 };
    if (now.getTime() - openedMs > VOID_WINDOW_MINUTES * 60 * 1000) {
      return { error: `cannot void: more than ${VOID_WINDOW_MINUTES} minutes since it was logged`, status: 409 };
    }
    outcome = {
      position: { ...pos, state: "voided" },
      events: [{ event_type: "voided", payload: { opened_at: pos.opened_at, ticker: pos.ticker } }],
      trade_date,
    };
    expectedState = "open";
  } else {
    return { error: "unknown transition", status: 400 };
  }

  // The pure transition fns return trade_date as a SIBLING of events (not stamped per-event, the way
  // advanceThroughBars does for the fold). position_events.trade_date is NOT NULL, so stamp each
  // event with the transition's trade_date here before persisting.
  const events = outcome.events.map((ev) => ({ ...ev, trade_date: outcome.trade_date ?? trade_date }));
  const { applied } = await persistTransition(db, {
    trade_id,
    user_id,
    expectedState,
    position: outcome.position,
    events,
    now_iso,
    cols: action === "still-holding" || action === "reopen" ? RESUME_COLS : TRANSITION_COLS,
  });
  // Lost the CAS race (another request/sweep changed the state between our load and our write): the
  // position is no longer in the pre-state we validated. Report a conflict rather than a stale 200.
  if (!applied) return { error: "position state changed concurrently, retry", status: 409 };

  // outcome.position.meta is already the parsed object (loadPosition parsed it, the pure fns spread
  // it through), so the response matches /positions' object-meta shape without re-parsing.
  return { position: outcome.position };
}

// TRADE-FILLS: the owner's real sales. Event-only like ackStop: no `positions` column is written.
export async function recordSales(db, { user_id, trade_id, body, now = new Date() }) {
  const pos = await loadPosition(db, user_id, trade_id);
  if (!pos) return { error: "not found", status: 404 };
  return saveSales(db, { user_id, pos, body, now });
}

// TRADE-STOPS (2026-12-23, #670): the stop the owner really set at the broker, when it isn't the app's.
// Event-only like ackStop: `current_stop` stays the engine's and still drives every exit signal.
// body = { price, seen }: seen = the app's stop on the owner's screen, which the nightly sweep may have moved
// since. A price equal to the app's stop NOW is an ack; anything else is kept exactly as typed.
export async function recordStop(db, { user_id, trade_id, body, now = new Date() }) {
  const pos = await loadPosition(db, user_id, trade_id);
  if (!pos) return { error: "not found", status: 404 };
  if (pos.state !== "open" && pos.state !== "managing") return { error: `cannot set a stop in state '${pos.state}'`, status: 409 };
  const price = body && body.price, app = pos.current_stop ?? null;
  if (!isNum(price) || price <= 0) return { error: "price must be a number > 0", status: 400 };
  if (sameStop(price, app)) return { ...(await ackStop(db, { user_id, trade_id, now })), current_stop: app };
  const res = await db
    .prepare(
      `INSERT INTO position_events (trade_id, user_id, ts, trade_date, event_type, payload)
       SELECT ?, ?, ?, ?, 'owner_stop', ?
       WHERE EXISTS (SELECT 1 FROM positions WHERE trade_id = ? AND user_id = ? AND state IN ('open', 'managing'))`
    )
    .bind(trade_id, user_id, isoUtc(now), etDateStr(now), JSON.stringify({ value: price, app: isNum(body.seen) ? body.seen : app }), trade_id, user_id)
    .run();
  if (!res.meta || !res.meta.changes) return { error: "this trade just closed, reload", status: 409 };
  return { broker: await loadBroker(db, user_id, trade_id, app), current_stop: app };
}

export async function loadBroker(db, user_id, trade_id, current_stop) {
  const { results } = await db
    .prepare(
      `SELECT id, trade_date, event_type, payload FROM position_events
       WHERE trade_id = ? AND user_id = ? AND event_type IN ('owner_stop', 'stop_ack')`
    )
    .bind(trade_id, user_id)
    .all();
  return brokerStops(results.map((r) => ({ ...r, payload: JSON.parse(r.payload || "{}") })), current_stop);
}
