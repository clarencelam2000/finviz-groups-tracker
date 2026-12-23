import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import { computeEtNow, jobsInWindow, jobsForTick, JOB_SCHEDULE, DISPATCH_WINDOW_MINUTES, NYSE_EARLY_CLOSES } from '../src/routing.js';

describe('computeEtNow — ET wall-clock + auto-DST', () => {
  it('produces EDT (summer) wall-clock time, 4 hours behind UTC', () => {
    // 2026-07-15 19:50 UTC = 15:50 EDT (UTC-4), a Wednesday.
    const etNow = computeEtNow(new Date('2026-07-15T19:50:00Z'));
    expect(etNow).toEqual({ hour: 15, minute: 50, weekday: 3, dateStr: '2026-07-15' });
  });

  it('produces EST (winter) wall-clock time, 5 hours behind UTC', () => {
    // 2026-01-15 20:50 UTC = 15:50 EST (UTC-5), a Thursday.
    const etNow = computeEtNow(new Date('2026-01-15T20:50:00Z'));
    expect(etNow).toEqual({ hour: 15, minute: 50, weekday: 4, dateStr: '2026-01-15' });
  });

  it('crosses correctly on the spring-forward transition day (2nd Sunday March 2026-03-08)', () => {
    // 06:30 UTC = 01:30 EST (still winter offset, pre-2am local transition).
    const before = computeEtNow(new Date('2026-03-08T06:30:00Z'));
    expect(before).toEqual({ hour: 1, minute: 30, weekday: 7, dateStr: '2026-03-08' });

    // 07:30 UTC = 03:30 EDT (clocks jumped 2am -> 3am local at the transition).
    const after = computeEtNow(new Date('2026-03-08T07:30:00Z'));
    expect(after).toEqual({ hour: 3, minute: 30, weekday: 7, dateStr: '2026-03-08' });
  });

  it('crosses correctly on the fall-back transition day (1st Sunday November 2026-11-01)', () => {
    // 05:30 UTC = 01:30 EDT (pre-transition, still summer offset).
    const before = computeEtNow(new Date('2026-11-01T05:30:00Z'));
    expect(before).toEqual({ hour: 1, minute: 30, weekday: 7, dateStr: '2026-11-01' });

    // 07:30 UTC = 02:30 EST (post-transition, winter offset resumed).
    const after = computeEtNow(new Date('2026-11-01T07:30:00Z'));
    expect(after).toEqual({ hour: 2, minute: 30, weekday: 7, dateStr: '2026-11-01' });
  });

  it('handles a Friday-evening ET tick that is already Saturday in UTC', () => {
    // 2026-07-18 (Sat) 02:00 UTC = 2026-07-17 (Fri) 22:00 EDT.
    const etNow = computeEtNow(new Date('2026-07-18T02:00:00Z'));
    expect(etNow.weekday).toBe(5); // Friday, ET
    expect(etNow.dateStr).toBe('2026-07-17');
  });

  it('handles a Sunday-night ET tick that is already Monday in UTC', () => {
    // 2026-07-13 (Mon) 03:00 UTC = 2026-07-12 (Sun) 23:00 EDT.
    const etNow = computeEtNow(new Date('2026-07-13T03:00:00Z'));
    expect(etNow.weekday).toBe(7); // Sunday, ET
    expect(etNow.dateStr).toBe('2026-07-12');
  });
});

describe('JOB_SCHEDULE — sanity', () => {
  it('every target time lands on the */5 tick grid', () => {
    for (const job of JOB_SCHEDULE) {
      expect(job.minute % 5).toBe(0);
    }
  });

  it('every job name is unique (KV key collisions would silently cross-suppress dispatch)', () => {
    const names = JOB_SCHEDULE.map((j) => j.name);
    expect(new Set(names).size).toBe(names.length);
  });
});

describe('jobsInWindow — pure, no "already dispatched" awareness', () => {
  it('returns [] outside any job window (illustrative routing table: any-other-tick)', () => {
    const etNow = { hour: 12, minute: 0, weekday: 3, dateStr: '2026-07-15' };
    expect(jobsInWindow(etNow)).toEqual([]);
  });

  it('returns preclose_status at 15:30 ET on a weekday, and not at other times (WS3b, issue #268)', () => {
    const atTarget = { hour: 15, minute: 30, weekday: 3, dateStr: '2026-07-15' };
    expect(jobsInWindow(atTarget)).toEqual(['preclose_status']);

    const before = { hour: 15, minute: 29, weekday: 3, dateStr: '2026-07-15' };
    expect(jobsInWindow(before)).toEqual([]);

    const after = { hour: 16, minute: 25, weekday: 3, dateStr: '2026-07-15' };
    expect(jobsInWindow(after)).toEqual([]);
  });

  it('returns collect_morning at 10:05 ET on a weekday (ADR-013 Phase B)', () => {
    const etNow = { hour: 10, minute: 5, weekday: 3, dateStr: '2026-07-15' };
    expect(jobsInWindow(etNow)).toEqual(['collect_morning']);
  });

  it('stays open through the window (10:34 ET, 29 min late, still inside the 30-min window)', () => {
    const etNow = { hour: 10, minute: 34, weekday: 3, dateStr: '2026-07-15' };
    expect(jobsInWindow(etNow)).toEqual(['collect_morning']);
  });

  it('closes collect_morning\'s window at 10:35 ET (target 10:05 + 30 min)', () => {
    const etNow = { hour: 10, minute: 35, weekday: 3, dateStr: '2026-07-15' };
    expect(jobsInWindow(etNow)).toEqual([]);
  });

  it('is not yet open at 10:04 ET, one minute before target', () => {
    const etNow = { hour: 10, minute: 4, weekday: 3, dateStr: '2026-07-15' };
    expect(jobsInWindow(etNow)).toEqual([]);
  });

  it('does not fire collect_morning on a weekend even at 10:05 local time', () => {
    const saturday = { hour: 10, minute: 5, weekday: 6, dateStr: '2026-07-18' };
    const sunday = { hour: 10, minute: 5, weekday: 7, dateStr: '2026-07-19' };
    expect(jobsInWindow(saturday)).toEqual([]);
    expect(jobsInWindow(sunday)).toEqual([]);
  });

  it('collect_morning is ungated (no `gated` flag), unlike picks', () => {
    const job = JOB_SCHEDULE.find((j) => j.name === 'collect_morning');
    expect(job.gated).toBeUndefined();
  });

  it('10:05 ET holds across DST: summer (EDT) instant', () => {
    // 2026-07-15 14:05 UTC = 10:05 EDT (UTC-4), a Wednesday.
    const etNow = computeEtNow(new Date('2026-07-15T14:05:00Z'));
    expect(jobsInWindow(etNow)).toEqual(['collect_morning']);
  });

  it('10:05 ET holds across DST: winter (EST) instant', () => {
    // 2026-01-15 15:05 UTC = 10:05 EST (UTC-5), a Thursday.
    const etNow = computeEtNow(new Date('2026-01-15T15:05:00Z'));
    expect(jobsInWindow(etNow)).toEqual(['collect_morning']);
  });

  it('returns collect_preclose, preclose_status AND held_preclose at 15:50 ET on a weekday (windows overlap: preclose_status 15:30-16:00, held_preclose 15:40-16:10, collect_preclose 15:50-16:20)', () => {
    const etNow = { hour: 15, minute: 50, weekday: 3, dateStr: '2026-07-15' };
    expect(jobsInWindow(etNow)).toEqual(['collect_preclose', 'preclose_status', 'held_preclose']);
  });

  it('returns collect_eod AND picks at 17:00 ET on a weekday (issue #259: picks shares collect_eod\'s target, gated on dependency not a later fixed time)', () => {
    const etNow = { hour: 17, minute: 0, weekday: 3, dateStr: '2026-07-15' };
    expect(jobsInWindow(etNow)).toEqual(['collect_eod', 'picks']);
  });

  it('returns just picks once collect_eod\'s own (shorter) window has closed but picks\' (longer, gate) window is still open', () => {
    const etNow = { hour: 18, minute: 30, weekday: 3, dateStr: '2026-07-15' };
    expect(jobsInWindow(etNow)).toEqual(['picks']);
  });

  it('stays open for the full window, not just the exact target minute', () => {
    // 15 minutes late, still inside collect_eod's 30-minute window (and
    // picks' much wider 120-minute gate window, since #259 sized it to
    // start at the same 17:00 target).
    const etNow = { hour: 17, minute: 15, weekday: 3, dateStr: '2026-07-15' };
    expect(jobsInWindow(etNow)).toEqual(['collect_eod', 'picks']);
  });

  it('closes once a job\'s own window elapses (collect_preclose, isolated — does not overlap picks\' window)', () => {
    // collect_preclose targets 15:50 with DISPATCH_WINDOW_MINUTES (30) window
    // -> closes at 16:20, exactly the tick asserted here.
    expect(DISPATCH_WINDOW_MINUTES).toBe(30);
    const etNow = { hour: 16, minute: 20, weekday: 3, dateStr: '2026-07-15' };
    expect(jobsInWindow(etNow)).toEqual([]);
  });

  it('gates on weekday: no jobs fire on Saturday or Sunday even at a valid time-of-day', () => {
    const saturday = { hour: 17, minute: 0, weekday: 6, dateStr: '2026-07-18' };
    const sunday = { hour: 17, minute: 0, weekday: 7, dateStr: '2026-07-19' };
    expect(jobsInWindow(saturday)).toEqual([]);
    expect(jobsInWindow(sunday)).toEqual([]);
  });

  it('returns picks AND held at 17:30 ET (picks\' wide gate window still open, held\'s own window just opened)', () => {
    const etNow = { hour: 17, minute: 30, weekday: 3, dateStr: '2026-07-15' };
    expect(jobsInWindow(etNow)).toEqual(['picks', 'held']);
  });

  it('closes held\'s window at 18:00 ET (target 17:30 + 30 min)', () => {
    const etNow = { hour: 18, minute: 0, weekday: 3, dateStr: '2026-07-15' };
    expect(jobsInWindow(etNow)).toEqual(['picks']);
  });

  it('does not fire held on a weekend even at 17:30 local time', () => {
    const saturday = { hour: 17, minute: 30, weekday: 6, dateStr: '2026-07-18' };
    const sunday = { hour: 17, minute: 30, weekday: 7, dateStr: '2026-07-19' };
    expect(jobsInWindow(saturday)).toEqual([]);
    expect(jobsInWindow(sunday)).toEqual([]);
  });

  it('held is ungated (no `gated` flag), unlike picks', () => {
    const job = JOB_SCHEDULE.find((j) => j.name === 'held');
    expect(job.gated).toBeUndefined();
  });

  it('returns preclose_status AND held_preclose at 15:40 ET (preclose_status window still open, held_preclose window just opened)', () => {
    const etNow = { hour: 15, minute: 40, weekday: 3, dateStr: '2026-07-15' };
    expect(jobsInWindow(etNow)).toEqual(['preclose_status', 'held_preclose']);
  });

  it('does not fire held_preclose on a weekend even at 15:40 local time', () => {
    const saturday = { hour: 15, minute: 40, weekday: 6, dateStr: '2026-07-18' };
    const sunday = { hour: 15, minute: 40, weekday: 7, dateStr: '2026-07-19' };
    expect(jobsInWindow(saturday)).toEqual([]);
    expect(jobsInWindow(sunday)).toEqual([]);
  });

  it('held_preclose is ungated (no `gated` flag)', () => {
    const job = JOB_SCHEDULE.find((j) => j.name === 'held_preclose');
    expect(job.gated).toBeUndefined();
  });
});

describe('early closes (PRECLOSE-CLOSE-EXITS)', () => {
  const at = (hour, minute, dateStr = '2026-12-24') => ({ hour, minute, weekday: 4, dateStr });
  it('the held pre-close check runs at 12:35 on a 1:00 PM close, stops before the bell, and not at 15:40', () => {
    expect(jobsInWindow(at(12, 30))).toEqual([]);
    expect(jobsInWindow(at(12, 35))).toEqual(['held_preclose']);
    expect(jobsInWindow(at(12, 50))).toEqual(['held_preclose']);
    expect(jobsInWindow(at(12, 55))).toEqual([]);
    expect(jobsInWindow(at(15, 40))).not.toContain('held_preclose');
  });
  it('a normal day keeps 15:40, and the other jobs keep their times on an early close', () => {
    expect(jobsInWindow(at(12, 35, '2026-12-23'))).toEqual([]);
    expect(jobsInWindow(at(15, 40, '2026-12-23'))).toContain('held_preclose');
    expect(jobsInWindow(at(17, 30))).toContain('held');
  });
  it('every listed date is a weekday the exchange is open', () => {
    const holidays = readFileSync(new URL('../../scripts/market_calendar.py', import.meta.url), 'utf8');
    for (const d of NYSE_EARLY_CLOSES) {
      expect([0, 6]).not.toContain(new Date(d + 'T12:00:00Z').getUTCDay());
      expect(holidays).not.toContain(`"${d}"`);
    }
  });
});

describe('jobsForTick — self-healing dispatch (staff amendment on #258)', () => {
  it('dispatches every job whose window is open and not yet dispatched today (collect_eod and picks share the 17:00 target — #259)', () => {
    const etNow = { hour: 17, minute: 0, weekday: 3, dateStr: '2026-07-15' };
    expect(jobsForTick(etNow, {})).toEqual(['collect_eod', 'picks']);
  });

  it('does not re-dispatch a job already recorded as dispatched today, while an undispatched sibling in the same window still is', () => {
    const etNow = { hour: 17, minute: 0, weekday: 3, dateStr: '2026-07-15' };
    const dispatchedToday = { collect_eod: '2026-07-15' };
    expect(jobsForTick(etNow, dispatchedToday)).toEqual(['picks']);
  });

  it('re-dispatches if the recorded date is stale (yesterday, not today)', () => {
    const etNow = { hour: 17, minute: 0, weekday: 3, dateStr: '2026-07-15' };
    const dispatchedToday = { collect_eod: '2026-07-14' };
    expect(jobsForTick(etNow, dispatchedToday)).toEqual(['collect_eod', 'picks']);
  });

  it('self-heals a delayed tick: a late tick within the window still dispatches', () => {
    // The exact :00 tick was skipped/delayed by Cloudflare; the :20 tick
    // picks it up because the job hasn't been dispatched today yet.
    const etNow = { hour: 17, minute: 20, weekday: 3, dateStr: '2026-07-15' };
    expect(jobsForTick(etNow, {})).toEqual(['collect_eod', 'picks']);
  });

  it('does not dispatch a job once its own window has closed, even if never dispatched (collect_preclose, isolated)', () => {
    const etNow = { hour: 16, minute: 20, weekday: 3, dateStr: '2026-07-15' }; // collect_preclose window closes at 16:20
    expect(jobsForTick(etNow, {})).toEqual([]);
  });

  it('a plain no-op tick (no job in window) returns [] regardless of dispatchedToday', () => {
    const etNow = { hour: 12, minute: 0, weekday: 3, dateStr: '2026-07-15' };
    expect(jobsForTick(etNow, { collect_eod: '2026-07-14' })).toEqual([]);
  });

  it('dispatches collect_morning at 10:05 ET when not yet dispatched today', () => {
    const etNow = { hour: 10, minute: 5, weekday: 3, dateStr: '2026-07-15' };
    expect(jobsForTick(etNow, {})).toEqual(['collect_morning']);
  });

  it('self-heals a delayed collect_morning tick (10:20 ET, 15 min late, still inside window)', () => {
    const etNow = { hour: 10, minute: 20, weekday: 3, dateStr: '2026-07-15' };
    expect(jobsForTick(etNow, {})).toEqual(['collect_morning']);
  });

  it('does not re-dispatch collect_morning already recorded as dispatched today', () => {
    const etNow = { hour: 9, minute: 45, weekday: 3, dateStr: '2026-07-15' };
    expect(jobsForTick(etNow, { collect_morning: '2026-07-15' })).toEqual([]);
  });

  it('dispatches held at 17:30 ET when not yet dispatched today (picks\' own wide gate window is also open and undispatched)', () => {
    const etNow = { hour: 17, minute: 30, weekday: 3, dateStr: '2026-07-15' };
    expect(jobsForTick(etNow, {})).toEqual(['picks', 'held']);
  });

  it('self-heals a delayed held tick (17:45 ET, 15 min late, still inside window)', () => {
    const etNow = { hour: 17, minute: 45, weekday: 3, dateStr: '2026-07-15' };
    expect(jobsForTick(etNow, { picks: '2026-07-15' })).toEqual(['held']);
  });

  it('does not re-dispatch held already recorded as dispatched today', () => {
    const etNow = { hour: 17, minute: 30, weekday: 3, dateStr: '2026-07-15' };
    expect(jobsForTick(etNow, { held: '2026-07-15', picks: '2026-07-15' })).toEqual([]);
  });

  it('dispatches held_preclose at 15:40 ET when not yet dispatched today (preclose_status already dispatched)', () => {
    const etNow = { hour: 15, minute: 40, weekday: 3, dateStr: '2026-07-15' };
    expect(jobsForTick(etNow, { preclose_status: '2026-07-15' })).toEqual(['held_preclose']);
  });

  it('self-heals a delayed held_preclose tick (16:00 ET, 20 min late, still inside window; preclose_status window just closed, collect_preclose window just opened)', () => {
    const etNow = { hour: 16, minute: 0, weekday: 3, dateStr: '2026-07-15' };
    expect(jobsForTick(etNow, { preclose_status: '2026-07-15' })).toEqual(['collect_preclose', 'held_preclose']);
  });

  it('does not re-dispatch held_preclose already recorded as dispatched today', () => {
    const etNow = { hour: 15, minute: 40, weekday: 3, dateStr: '2026-07-15' };
    expect(jobsForTick(etNow, { held_preclose: '2026-07-15', preclose_status: '2026-07-15' })).toEqual([]);
  });
});
