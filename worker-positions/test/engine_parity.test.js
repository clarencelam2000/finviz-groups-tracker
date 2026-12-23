// REPO-GUARDS-2: advance.js must still produce the outcomes recorded in the shared parity fixture.
// The Python port (tests/test_engine_parity.py) is checked against the SAME file, so the two
// engines agree as long as both tests pass. If this test fails after a deliberate engine change,
// regenerate the fixture (node test/parity/gen_engine_parity.mjs), then port the change to
// scripts/analyze_r_expectancy.py `_manage_engine` until the pytest passes too.
import { describe, it, expect } from "vitest";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, resolve } from "node:path";
import { foldEngine } from "./parity/fold.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const fixture = JSON.parse(readFileSync(resolve(here, "../../tests/fixtures/engine_parity.json"), "utf8"));

describe("engine parity fixture (REPO-GUARDS-2)", () => {
  it("covers every exit path and the trim path", () => {
    const reasons = new Set(fixture.cases.map((c) => c.expected.reason));
    for (const r of ["stop_hit", "gap_down_below_stop", "close_below_50ma", "severe_breakdown",
      "two_close_below_20ma", "open"]) {
      expect(reasons.has(r), r).toBe(true);
    }
    expect(fixture.cases.some((c) => c.expected.trims > 0)).toBe(true);
  });

  it("knob cases exist and the knobs change outcomes (PRE_WIDEN_TRAIL none, TWO_CLOSE_EXIT 2)", () => {
    const knob = fixture.cases.filter((c) => c.config);
    expect(knob.some((c) => c.config.PRE_WIDEN_TRAIL === "none")).toBe(true);
    expect(knob.some((c) => c.config.TWO_CLOSE_EXIT === 999)).toBe(true);
    // Off by default (999): only a case that turns it on may exit on two_close_below_20ma.
    expect(fixture.cases.filter((c) => c.config?.TWO_CLOSE_EXIT !== 2)
      .some((c) => c.expected.reason === "two_close_below_20ma")).toBe(false);
  });

  it("advance.js reproduces every recorded outcome", () => {
    for (const c of fixture.cases) {
      const bars = c.bars.map((a) => Object.fromEntries(fixture.bar_fields.map((f, i) => [f, a[i]])));
      const got = foldEngine({ fill: c.fill, stop: c.stop, bars, config: c.config });
      const want = c.expected;
      expect({ id: c.id, k: got.exit_index, reason: got.reason, trims: got.trims })
        .toEqual({ id: c.id, k: want.exit_index, reason: want.reason, trims: want.trims });
      expect(got.exit_price, c.id).toBeCloseTo(want.exit_price, 9);
      expect(got.remaining_qty, c.id).toBeCloseTo(want.remaining_qty, 9);
      expect(got.r, c.id).toBeCloseTo(want.r, 7);
    }
  });
});
