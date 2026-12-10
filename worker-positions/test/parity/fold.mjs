// REPO-GUARDS-2: folds the real advance() over one parity case, exactly as the sweep does
// (advanceThroughBars): one call per settled bar after the entry session, stop at the first
// exit signal. Returns the outcome both engines are compared on.
import { advance, ENGINE_CONFIG } from "../../src/advance.js";

export function foldEngine({ fill, stop, bars }) {
  let pos = {
    state: "open", entry_price: fill, initial_stop: stop, profit_floor: stop, current_stop: stop,
    trail_basis: "20ma", remaining_qty: 1, caution_flag: 0, highest_trim_atr: 0,
    days_to_earnings: null, last_advanced_date: null, meta: { widen_enabled: true },
  };
  let proceeds = 0;
  let trims = 0;
  for (let k = 1; k < bars.length; k++) {
    const b = bars[k];
    const bar = { ...b, prev_close: bars[k - 1].close, trade_date: `d${String(k).padStart(3, "0")}` };
    const res = advance(pos, bar, ENGINE_CONFIG);
    for (const e of res.events) {
      if (e.event_type === "partial_exit") { proceeds += e.payload.qty * e.payload.price; trims++; }
    }
    pos = res.position;
    if (pos.state === "closing") {
      return outcome(fill, stop, k, pos.exit_reason, pos.expected_exit_price, pos.remaining_qty, proceeds, trims);
    }
  }
  const last = bars.length - 1;
  return outcome(fill, stop, last, "open", bars[last].close, pos.remaining_qty, proceeds, trims);
}

function outcome(fill, stop, k, reason, price, qty, proceeds, trims) {
  // Same blended-R formula as analyze_r_expectancy.manage(): trimmed pieces at their trim prices.
  const r = (proceeds + qty * price - fill) / (fill - stop);
  return { exit_index: k, reason, exit_price: price, remaining_qty: qty, trims, r };
}
