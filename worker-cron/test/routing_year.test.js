// REPO-GUARDS-3: property test over every 5-minute tick of 2027 (both DST switches included).
// Simulates the real loop in index.js: jobsInWindow -> jobsForTick with a dispatchedToday map
// that records each dispatch (as the KV `last_dispatch_<job>` record does), assuming every
// dispatch succeeds. Asserts, for every job:
//   - fires exactly once on every Mon-Fri ET date, never on Sat/Sun
//   - fires on the FIRST tick of its window, i.e. at exactly its ET target time, in EST and EDT
//   - no tick dispatches anything outside a job's window
// Holidays: routing.js has NO holiday calendar. Weekday NYSE holidays dispatch like any other
// weekday; the workflows handle them (collect.py trading_date() rolls back to the last trading
// day). This test pins that on purpose so a change is deliberate. See REPO-GUARDS-7 in SPRINT.
import { describe, it, expect } from "vitest";
import { readFileSync } from "node:fs";
import { computeEtNow, jobsInWindow, jobsForTick, jobTarget, JOB_SCHEDULE } from "../src/routing.js";

// 2027 NYSE holidays, read from scripts/market_calendar.py NYSE_HOLIDAYS so the list can't drift.
const NYSE_HOLIDAYS_2027 = [...new Set(
  readFileSync(new URL("../../scripts/market_calendar.py", import.meta.url), "utf8").match(/2027-\d\d-\d\d/g),
)];

function simulateYear() {
  const fired = {}; // job -> [{dateStr, hour, minute, weekday}]
  const last = {};
  const strays = [];
  const start = Date.UTC(2027, 0, 1, 5, 0); // 00:00 EST Jan 1
  const end = Date.UTC(2028, 0, 1, 5, 0);
  for (let t = start; t < end; t += 5 * 60 * 1000) {
    const et = computeEtNow(new Date(t));
    const inWin = jobsInWindow(et);
    const due = jobsForTick(et, last);
    for (const name of due) {
      if (!inWin.includes(name)) strays.push({ name, et });
      last[name] = et.dateStr;
      (fired[name] ||= []).push(et);
    }
  }
  return { fired, strays };
}

const { fired, strays } = simulateYear();

function weekdaysOf2027() {
  const out = [];
  for (let d = new Date(Date.UTC(2027, 0, 1)); d.getUTCFullYear() === 2027; d.setUTCDate(d.getUTCDate() + 1)) {
    const wd = d.getUTCDay();
    if (wd >= 1 && wd <= 5) out.push(d.toISOString().slice(0, 10));
  }
  return out;
}
const WEEKDAYS = weekdaysOf2027();

describe("cron dispatcher over every tick of 2027 (REPO-GUARDS-3)", () => {
  it("never dispatches outside a job's window", () => {
    expect(strays).toEqual([]);
  });

  for (const job of JOB_SCHEDULE) {
    describe(job.name, () => {
      const runs = fired[job.name] || [];
      it("fires exactly once per Mon-Fri ET date and never on a weekend", () => {
        expect(runs.map((r) => r.dateStr)).toEqual(WEEKDAYS);
        expect(runs.every((r) => r.weekday >= 1 && r.weekday <= 5)).toBe(true);
      });
      it("fires at exactly its ET target time, across both DST switches", () => {
        const off = runs.filter((r) => { const t = jobTarget(job, r.dateStr); return r.hour !== t.hour || r.minute !== t.minute; });
        expect(off).toEqual([]);
        // Spot-check the days right after each 2027 switch (Mar 14, Nov 7).
        for (const d of ["2027-03-12", "2027-03-15", "2027-11-05", "2027-11-08"]) {
          expect(runs.find((r) => r.dateStr === d), d).toMatchObject({ hour: job.hour, minute: job.minute });
        }
      });
      it("still dispatches on weekday NYSE holidays (no holiday calendar in routing.js)", () => {
        const dates = new Set(runs.map((r) => r.dateStr));
        expect(NYSE_HOLIDAYS_2027.length).toBeGreaterThanOrEqual(9);
        for (const h of NYSE_HOLIDAYS_2027) expect(dates.has(h), h).toBe(true);
      });
    });
  }

  it("a missed tick self-heals on the next tick inside the window", () => {
    // Drop the 17:00 ET tick on 2027-03-15 (EDT, so 21:00 UTC); 17:05 must pick collect_eod up.
    const at1705 = computeEtNow(new Date(Date.UTC(2027, 2, 15, 21, 5)));
    expect(jobsForTick(at1705, {})).toContain("collect_eod");
    // Once recorded for the day, later ticks in the window don't re-fire it.
    expect(jobsForTick(at1705, { collect_eod: "2027-03-15" })).not.toContain("collect_eod");
  });
});
