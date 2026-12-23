// REPO-GUARDS-2: generates tests/fixtures/engine_parity.json — the shared fixture that pins the
// Python port of advance() (scripts/analyze_r_expectancy.py `_manage_engine`, the R-study's
// "engine" exit) to the real engine (src/advance.js). advance.js is the source of truth: this
// script folds it over seeded random bar paths and records each trade's outcome. Two tests then
// read the same file:
//   - worker-positions/test/engine_parity.test.js: advance.js still produces these outcomes
//   - tests/test_engine_parity.py: the Python port produces the same outcomes
// Regenerate ONLY after a deliberate engine change (then port it to Python until pytest passes):
//   cd worker-positions && node test/parity/gen_engine_parity.mjs
import { writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, resolve } from "node:path";
import { foldEngine } from "./fold.mjs";

// PARITY_SEED / PARITY_CASES: fixed so the fixture is reproducible. PARITY_CASES is sized so
// every exit reason and the trim path are hit many times (the generator prints the counts).
const PARITY_SEED = 20261210;
const PARITY_CASES = 240;
const PARITY_KNOB_CASES = 240;  // extra cases run with meta.config knob overrides
const PARITY_SWITCH_CASES = 240;  // TOP-RS-EXIT-SWITCH: EXIT_SWITCH_R cases (appended last)
const HISTORY_BARS = 60;   // bars before entry, so SMA50/ATR exist at entry (some cases cut this)
const MAX_HOLD_BARS = 40;  // bars after the entry session

function mulberry32(a) {
  return () => {
    a |= 0; a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const r4 = (x) => Math.round(x * 1e4) / 1e4;

function makeCase(rnd, id) {
  // Regimes: steady trend (reaches 7+ ATR over the 50MA -> trims), trend that stalls halfway
  // (closes under the 20MA while the trail sits on the 50MA -> two-close exit), chop, fade, and an
  // uptrend with a crash day (a 3+ ATR one-day drop that still closes above the 50MA).
  const regime = ["trend", "stall", "stall", "chop", "fade", "crash"][Math.floor(rnd() * 6)];
  const young = rnd() < 0.125;  // young listing: SMA50 missing for the first part of the hold
  const entryIdx = young ? 32 : HISTORY_BARS;
  const n = entryIdx + 1 + MAX_HOLD_BARS;
  const trendDrift = 0.01 + rnd() * 0.012;
  const vol = regime === "chop" || regime === "fade" ? 0.012 + rnd() * 0.015 : 0.005 + rnd() * 0.008;
  const stallAt = entryIdx + 6 + Math.floor(rnd() * 20);
  const bars = [];
  let close = 50 + rnd() * 150;
  for (let i = 0; i < n; i++) {
    const prev = close;
    let drift = { trend: trendDrift, stall: trendDrift, chop: 0, fade: -0.005, crash: trendDrift }[regime];
    if (regime === "stall" && i >= stallAt) drift = -0.004;
    let ret = drift + vol * (rnd() * 2 - 1) * 1.7;
    if (regime === "crash" && i > entryIdx + 8 && rnd() < 0.1) ret = -(0.05 + rnd() * 0.08);
    const gap = rnd() < 0.08 ? (rnd() * 2 - 1) * vol * 3 : 0;
    const open = prev * (1 + gap);
    close = prev * (1 + ret);
    const high = Math.max(open, close) * (1 + rnd() * vol);
    const low = Math.min(open, close) * (1 - rnd() * vol);
    bars.push({ open: r4(open), high: r4(high), low: r4(low), close: r4(close) });
  }
  // Indicators on the rounded series. Simple-average ATR(14) of true range: any definition works,
  // both engines read the same value.
  const sma = (k, w) => (k + 1 < w ? null : r4(bars.slice(k + 1 - w, k + 1).reduce((s, b) => s + b.close, 0) / w));
  for (let k = 0; k < n; k++) {
    const b = bars[k];
    b.sma20 = sma(k, 20);
    b.sma50 = sma(k, 50);
    if (k >= 14) {
      let s = 0;
      for (let j = k - 13; j <= k; j++) {
        const pc = bars[j - 1].close;
        s += Math.max(bars[j].high - bars[j].low, Math.abs(bars[j].high - pc), Math.abs(bars[j].low - pc));
      }
      b.atr = r4(s / 14);
    } else b.atr = null;
  }
  // path[0] is the entry session; the engine never advances it (the sweep starts the next day).
  const path = bars.slice(entryIdx);
  const entryBar = path[0];
  const fill = r4(entryBar.low + (entryBar.high - entryBar.low) * rnd());
  const stop = r4(fill - entryBar.atr * (0.3 + rnd() * 1.7));
  if (rnd() < 0.05) {  // a feed gap: one bar with no ATR or MAs
    const k = 1 + Math.floor(rnd() * (path.length - 1));
    path[k] = { ...path[k], atr: null, sma20: null, sma50: null };
  }
  return { id, regime, fill, stop, bars: path };
}

// Compact on-disk form: one array per bar in BAR_FIELDS order (keeps the fixture small).
export const BAR_FIELDS = ["open", "high", "low", "close", "sma20", "sma50", "atr"];

function main() {
  const rnd = mulberry32(PARITY_SEED);
  const cases = [];
  for (let i = 0; i < PARITY_CASES; i++) {
    const c = makeCase(rnd, `case_${String(i).padStart(3, "0")}`);
    if (c.stop >= c.fill) continue;
    cases.push(record(c));
  }
  // Knob cases (ENGINE-20SMA-TAIL): same paths, per-position meta.config overrides. Appended AFTER the
  // default cases. Cycles: the rules before ENGINE-RULES (2026-12-23: both trails on, breakeven at +1R; the
  // studies until then ran on them), the same with no 20MA trail, the two-close exit back on (the default
  // until TWO-CLOSE-RULE, 2026-12-23), the Top RS preset.
  const KNOB_CONFIGS = [
    { BREAKEVEN_R: 1, PRE_WIDEN_TRAIL: "20ma", WIDEN_TRAIL_BASIS: true, TWO_CLOSE_EXIT: 2 },
    { BREAKEVEN_R: 1, PRE_WIDEN_TRAIL: "none", WIDEN_TRAIL_BASIS: true, TWO_CLOSE_EXIT: 2 },
    { TWO_CLOSE_EXIT: 2 },
    { TWO_CLOSE_EXIT: 999, PRE_WIDEN_TRAIL: "none" },
  ];
  for (let i = 0; i < PARITY_KNOB_CASES; i++) {
    const c = makeCase(rnd, `knob_${String(i).padStart(3, "0")}`);
    if (c.stop >= c.fill) continue;
    c.config = KNOB_CONFIGS[i % KNOB_CONFIGS.length];
    cases.push(record(c));
  }
  // Exit-switch cases (TOP-RS-EXIT-SWITCH): 20SMA close until peak high-R >= k, then 50SMA. k = 1/2 so
  // the flip happens on the short random paths; the last config is the PWA's TOP_RS_SWITCH_PRESET (k 5).
  const SWITCH_CONFIGS = [
    { EXIT_SWITCH_R: 1 },
    { EXIT_SWITCH_R: 2 },
    { EXIT_SWITCH_R: 5 },
    { TWO_CLOSE_EXIT: 999, PRE_WIDEN_TRAIL: "none", WIDEN_TRAIL_BASIS: false, BREAKEVEN_R: 999,
      TRIM_START_ATR: 999, SEVERE_BREAKDOWN_ATR: 999, EXIT_SWITCH_R: 2 },
    { TWO_CLOSE_EXIT: 999, PRE_WIDEN_TRAIL: "none", WIDEN_TRAIL_BASIS: false, BREAKEVEN_R: 999,
      TRIM_START_ATR: 999, SEVERE_BREAKDOWN_ATR: 999, EXIT_SWITCH_R: 5 },
  ];
  for (let i = 0; i < PARITY_SWITCH_CASES; i++) {
    const c = makeCase(rnd, `switch_${String(i).padStart(3, "0")}`);
    if (c.stop >= c.fill) continue;
    c.config = SWITCH_CONFIGS[i % SWITCH_CONFIGS.length];
    cases.push(record(c));
  }
  writeOut(cases);
}

function record(c) {
  {
    const e = foldEngine(c);
    return {
      id: c.id, regime: c.regime, fill: c.fill, stop: c.stop,
      ...(c.config ? { config: c.config } : {}),
      bars: c.bars.slice(0, e.exit_index + 1).map((b) => BAR_FIELDS.map((f) => b[f])),
      // Only the bars the engine can reach are kept (exit bar included).
      expected: { ...e, r: Math.round(e.r * 1e9) / 1e9 },
    };
  }
}

function writeOut(cases) {
  const counts = {};
  let trimmed = 0;
  for (const c of cases) {
    counts[c.expected.reason] = (counts[c.expected.reason] || 0) + 1;
    if (c.expected.trims > 0) trimmed++;
  }
  const out = {
    _note: "Generated by worker-positions/test/parity/gen_engine_parity.mjs from src/advance.js. " +
      "Do not edit by hand. See REPO-GUARDS-2 in .session/SPRINT.md.",
    seed: PARITY_SEED,
    bar_fields: BAR_FIELDS,
    cases,
  };
  const here = dirname(fileURLToPath(import.meta.url));
  const dest = resolve(here, "../../../tests/fixtures/engine_parity.json");
  // One case per line: diffs stay readable after a regeneration.
  const body = out.cases.map((c) => "  " + JSON.stringify(c)).join(",\n");
  const head = JSON.stringify({ _note: out._note, seed: out.seed, bar_fields: out.bar_fields });
  writeFileSync(dest, head.slice(0, -1) + ',\n "cases": [\n' + body + "\n]}\n");
  console.log(`wrote ${cases.length} cases to ${dest}`);
  console.log("exit reasons:", counts, "cases with trims:", trimmed);
}

main();
