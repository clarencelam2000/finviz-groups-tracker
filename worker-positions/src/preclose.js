// Pre-close advisory compute for finviz-positions (WS5-8 PR-1a, issue: file when this lands).
//
// At 15:40 ET a GitHub-Actions job scrapes near-final bars for held tickers and POSTs them to
// POST /positions/preclose-advisory. This module runs the PURE advance() engine against each held
// position's CURRENT persisted state + that provisional bar, classifies what the engine WOULD
// signal, and stores ONLY the computed result in preclose_advisory. It is deliberately DISJOINT
// from positions/ticker_quotes/position_events — the 17:30 settled sweep (src/sweep.js) stays the
// sole writer of those three. A 15:40 write to ticker_quotes or positions.last_advanced_date would
// make the 17:30 sweep a no-op (loadBarsAfter's window would already be past today's bar), which is
// exactly the bug this module must never introduce. See worker-positions/CLAUDE.md § pre-close
// advisory for the invariant in one place.
//
// Design: this spec (WS5-8 PR-1a, locked). Reuses advance()/normalizeBar()/effectiveConfig() from
// advance.js verbatim — no engine logic is re-implemented here.

import { advance, normalizeBar, effectiveConfig, ruleStop } from "./advance.js";
import { loadAdvanceablePositions, barWindowStart } from "./sweep.js";

// Severity of an exit reason (advance.js EXIT_REASONS). "act" = it already happened intraday (the stop
// was touched, or it opened below the stop). "close" = the exit is decided by the 4:00 close and is on
// track at this price. BOTH push (PUSHED_SEVERITIES in push.js): an exit that is only decided at the close
// is exactly the one the owner can act on only if told before it (PRECLOSE-CLOSE-EXITS, owner 2026-12-23;
// before that the MA closes were "heads_up" and never reached the phone). An unmapped reason counts as
// "close", so a new exit rule can never be silent.
export const PRECLOSE_SEVERITY = Object.freeze({
  stop_hit: "act",
  gap_down_below_stop: "act",
  severe_breakdown: "close",
  close_below_50ma: "close",
  close_below_20ma: "close",
  two_close_below_20ma: "close",
});
const DEFAULT_SEVERITY = "close";

// Exit-signal items (WS5-8b will add "reclaim").
const CATEGORY_EXIT = "exit";
// R-EXP-DAY1-FACT: a facts-only line for a position entered TODAY — provisional close vs fill, in
// R and in ATR. Never a signal: it does not count toward n_flagged, carries no severity, and the
// engine is not run on it (the entry-day bar is skipped for the reason given in the loop below).
const CATEGORY_DAY1 = "day1";
// ENGINE-RULES: the high has reached +BREAKEVEN_R for the first time: the app suggests a trim. Pushed, not
// counted in n_flagged (it is not an exit).
const CATEGORY_TRIM = "trim";
// PRECLOSE-CLOSE-EXITS: a held name this run could not check (no quote, or no moving average in it). Said
// out loud, because "nothing to act on" would otherwise be shown for a position nobody looked at.
const CATEGORY_UNCHECKED = "unchecked";

// day1Fact(pos, bar) — PURE. R = (close − fill) / (fill − initial_stop); ATR multiple =
// (close − fill) / bar.atr. Each is null when its denominator is missing or not positive.
// Returns null when there is no fill or no close to compare.
export function day1Fact(pos, bar) {
  const fill = pos && pos.entry_price;
  const close = bar && bar.close;
  if (typeof fill !== "number" || typeof close !== "number") return null;
  const risk = typeof pos.initial_stop === "number" ? fill - pos.initial_stop : NaN;
  const atr = bar.atr;
  return {
    trade_id: pos.trade_id,
    ticker: pos.ticker,
    category: CATEGORY_DAY1,
    price: close,
    fill,
    r: risk > 0 ? (close - fill) / risk : null,
    atr_mult: typeof atr === "number" && atr > 0 ? (close - fill) / atr : null,
  };
}

// What this position's own rules needed from the quote and didn't get, in words; null when nothing is missing.
// Only the averages its rules read count (the standard rules never use the 20-day).
function missingInputs(pos, bar, cfg) {
  const no = (v) => typeof v !== "number";
  const on = (v) => typeof v === "number" && v < 999;
  if (no(bar.close) || no(bar.low)) return "price";
  const sw = typeof cfg.EXIT_SWITCH_R === "number";
  const on50 = sw ? typeof pos.peak_r === "number" && pos.peak_r >= cfg.EXIT_SWITCH_R : cfg.HARD_EXIT_BASIS !== "20ma";
  const need20 = !on50 || on(cfg.TWO_CLOSE_EXIT);
  if ((on50 && no(bar.sma50)) || (need20 && no(bar.sma20))) return "moving averages";
  if (on(cfg.SEVERE_BREAKDOWN_ATR) && (no(bar.atr) || no(bar.prev_close))) return "ATR or prior close";
  if (on(cfg.BREAKEVEN_R) && no(bar.high)) return "day's high";
  return null;
}

function refLevelFor(reason, pos, bar, cfg) {
  switch (reason) {
    case "stop_hit":
    case "gap_down_below_stop":
      { const stop = ruleStop(pos, cfg); return typeof stop === "number" ? stop : null; }
    case "close_below_50ma":
      return typeof bar.sma50 === "number" ? bar.sma50 : null;
    case "close_below_20ma":
    case "two_close_below_20ma":
      return typeof bar.sma20 === "number" ? bar.sma20 : null;
    default:
      // severe_breakdown and any unmapped reason have no single natural reference level.
      return null;
  }
}

// computePreCloseAdvisory(db, { quotes, trade_date, now }) — the compute + upsert.
//
// `quotes` is the validated ingest batch's `rows` array (validateIngestBatch's output shape, the
// SAME rows ingestQuotes() consumes) — each has `ticker`, `close`, `high`, `low`, `open`, `raw`
// (JSON string of the wide scrape), etc. NOTE (spec deviation, see PR description): those rows do
// NOT carry `trade_date` per-row — validateIngestBatch keeps `trade_date` at the batch level and
// ingestQuotes() stamps it onto every row only at INSERT time. normalizeBar() requires
// row.trade_date to be a pure function of the row (advance.js comment), so this function stamps
// the batch's `trade_date` onto each row before normalizing — mirroring what ingestQuotes() does,
// without touching ticker_quotes itself.
export async function computePreCloseAdvisory(db, { quotes, trade_date, now = new Date() }) {
  const ran_at = now.toISOString();

  // Map<ticker, quoteRow>, upper-cased key; last wins on a duplicate ticker in the batch.
  const byTicker = new Map();
  for (const q of quotes || []) {
    if (!q || typeof q.ticker !== "string") continue;
    byTicker.set(q.ticker.trim().toUpperCase(), q);
  }

  // Same two-state set the 17:30 sweep advances (open/managing) — a `closing` position already
  // carries its signal in the red confirmation strip and must not be re-reported here.
  const positions = await loadAdvanceablePositions(db);

  // Per-user accumulation: { checked, items }.
  const byUser = new Map();

  for (const pos of positions) {
    const userId = pos.user_id;
    if (!byUser.has(userId)) byUser.set(userId, { checked: 0, items: [], facts: [] });
    const bucket = byUser.get(userId);
    bucket.checked++; // every open/managing position counts toward "your book" (drives the receipt count)

    // Only FLAG positions the 17:30 settled sweep would actually advance on today's bar. The sweep
    // gates each position on the exclusive window barWindowStart(pos) < trade_date (sweep.js); a
    // position entered today (or backdated, or already advanced today) is deliberately NOT advanced
    // on this bar — its entry-day `low` is largely pre-purchase and would fire a FALSE stop_hit. If
    // the advisory ignored that guard it would surface an "act — stop hit" the settled engine then
    // never confirms, directly contradicting the 17:30 result. So mirror the same window here: still
    // count it in the book above, but never evaluate/flag it.
    const windowStart = barWindowStart(pos);
    if (pos.entry_date === trade_date && windowStart === trade_date) {
      // Entered today: no engine read, but report the day-1 close vs fill as a plain fact.
      const q = byTicker.get((pos.ticker || "").toUpperCase());
      const fact = q ? day1Fact(pos, normalizeBar({ ...q, trade_date })) : null;
      if (fact) bucket.facts.push(fact);
      continue;
    }
    if (!windowStart || !(trade_date > windowStart)) continue;

    const quoteRow = byTicker.get((pos.ticker || "").toUpperCase());
    if (!quoteRow) {
      bucket.facts.push({ trade_id: pos.trade_id, ticker: pos.ticker, category: CATEGORY_UNCHECKED, missing: "price" });
      continue;
    }

    const bar = normalizeBar({ ...quoteRow, trade_date });
    const cfg = effectiveConfig(pos);
    // PURE, in-memory only: ONE bar, no persistence, the returned `position` is discarded — the
    // advisory must never advance real position state (HARD INVARIANT #1).
    const { events } = advance(pos, bar, cfg);

    // An exit is emitted as a SINGLE event_type "exit_signal" event carrying the reason in
    // payload.reason (see advance.js signalExit()) — not a reason-named event_type. Confirmed by
    // reading advance.js directly: `{ event_type: "exit_signal", payload: { reason, ... } }`.
    const exitEvent = events.find((e) => e.event_type === "exit_signal");
    if (!exitEvent) {
      const missing = missingInputs(pos, bar, cfg);
      if (missing) {
        bucket.facts.push({ trade_id: pos.trade_id, ticker: pos.ticker, category: CATEGORY_UNCHECKED, missing });
      }
      const trim = events.find((e) => e.event_type === "trim_suggested");
      if (trim) {
        bucket.facts.push({ trade_id: pos.trade_id, ticker: pos.ticker, category: CATEGORY_TRIM, price: bar.close, ...trim.payload });
      }
      continue; // no exit signal this bar.
    }

    const reason = exitEvent.payload && exitEvent.payload.reason;
    const severity = PRECLOSE_SEVERITY[reason] || DEFAULT_SEVERITY;
    bucket.items.push({
      trade_id: pos.trade_id,
      ticker: pos.ticker,
      category: CATEGORY_EXIT,
      severity,
      signal: reason,
      price: bar.close,
      ref_level: refLevelFor(reason, pos, bar, cfg),
    });
  }

  // Upsert one row per user_id present in the loaded set — even n_flagged=0 gets a row (the "we
  // checked, nothing to act on" receipt the PWA reads).
  for (const [userId, bucket] of byUser) {
    await db
      .prepare(
        `INSERT INTO preclose_advisory (user_id, trade_date, ran_at, n_checked, n_flagged, items)
         VALUES (?, ?, ?, ?, ?, ?)
         ON CONFLICT(user_id, trade_date) DO UPDATE SET
           ran_at=excluded.ran_at, n_checked=excluded.n_checked, n_flagged=excluded.n_flagged, items=excluded.items`
      )
      // day1 / trim / unchecked lines ride in the same items JSON (no new column); n_flagged counts exits only.
      .bind(userId, trade_date, ran_at, bucket.checked, bucket.items.length, JSON.stringify([...bucket.items, ...bucket.facts]))
      .run();
  }

  let checked = 0;
  let flagged = 0;
  for (const bucket of byUser.values()) {
    checked += bucket.checked;
    flagged += bucket.items.length;
  }

  // Counts-only return (mirrors /advance's counts-only ethos for a service-token caller) — no
  // private per-position data crosses back to the caller of this function.
  return { trade_date, users: byUser.size, checked, flagged };
}

// readPreCloseAdvisory(db, user_id, trade_date) — the owner-bearer GET's read path.
export async function readPreCloseAdvisory(db, user_id, trade_date) {
  const row = await db
    .prepare("SELECT * FROM preclose_advisory WHERE user_id = ? AND trade_date = ?")
    .bind(user_id, trade_date)
    .first();
  if (!row) return null;
  let items = [];
  try {
    items = JSON.parse(row.items || "[]");
  } catch {
    items = [];
  }
  return { ran_at: row.ran_at, n_checked: row.n_checked, n_flagged: row.n_flagged, items };
}
