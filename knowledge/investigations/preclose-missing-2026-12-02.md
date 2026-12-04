# RCA: no pre-close status for 2026-12-02 (PICKS-SESSION-GUARD)

**Date of incident:** Wed 2026-12-02. **Found:** 2026-12-03 (the next day's trading brief
found no pre-close file for Dec 2). **Fixed in:** PICKS-SESSION-GUARD PR.

## What happened

| Time (ET) | Run | Effect |
|---|---|---|
| 10:47 | Daily Snapshot, `schedule` event (the 19:48 UTC **Dec 1** cron, ~20h late) | Wrote an intraday snapshot + deltas dated 2026-12-02 |
| 13:21 | Daily Picks Scrape **#197**, `schedule` event (the 23:31 UTC **Dec 1** cron, ~19h late) | `trading_date()` = 2026-12-02 (after 09:00 ET). Stale-read guard passed (deltas max date = 2026-12-02 from 10:47). Wrote mid-session picks dated 2026-12-02 to `picks.csv` / `picks_latest.csv` (commit `cb60cda`) |
| 15:30 | Pre-close Status, dispatched on time by the Cloudflare `finviz-cron-dispatcher` | `collect_morning.py --session pre_close` guard (b): `picks_latest.csv max date 2026-12-02 is not strictly before today 2026-12-02 — refusing to write.` Exit 1, nothing written |
| 17:05 | Daily Picks Scrape #198, Cloudflare-gated dispatch | Rewrote Dec 2 picks with settled data (so the picks list itself was not lost) |

Nothing alerted on the pre-close failure: the workflow had no healthcheck (TODO #268) and
no other alert path.

## Why it never happened before

The `collect_picks.yml` GitHub `schedule:` backstop (`31 23 * * 1-5`) has always fired late,
but until Dec 1 it always landed **before 09:00 ET**, where `trading_date()` rolls back to the
prior session. It just re-wrote the previous day's picks, which was harmless. GitHub's queueing
delay on this cron grew sharply:

| Cron (23:31 UTC) for | Fired (UTC) | Delay | ET at fire | Wrote date |
|---|---|---|---|---|
| Nov 3 – Nov 27 (19 fires) | 02:53 – 07:00 next day | 3.4h – 7.5h | 21:53 – 02:00 | prior day (harmless) |
| Nov 30 | Dec 1 11:58 | 12.5h | 06:58 | Nov 30 (rolled back, harmless) |
| **Dec 1** | **Dec 2 18:21** | **18.8h** | **13:21** | **Dec 2, mid-session: the incident** |
| Dec 2 | Dec 3 22:11 | 22.7h | 17:11 | (failed: see below) |

Dec 2 was the first fire to land inside market hours. It also needed today's deltas to exist,
which the equally late `collect.yml` backstop had provided at 10:47 ET. That backstop's delay
grew the same way (3–4h in October, 8.6h on Nov 24, 13.3h Dec 1, 20h Dec 2).

PR #450 (close_spark) did not cause this. The run that did was a scheduled event, not a manual
dispatch (`event: schedule` in the run metadata).

### Second symptom, Dec 3

Run #200 (the Dec 2 cron, 22.7h late) fired at 17:11 ET right after the gated run #199. A
schedule event checks out the commit from when GitHub queued it (`cf0afbd`, before #199's
push), so it re-scraped Dec 3 and then failed red on a `git pull --rebase` conflict in
`picks.csv` / `picks_latest.csv`. No data lost, but a red run and a wasted 50-page scrape.

## Fix (defense in depth)

1. **Session-settled guard** (`collect_picks.py`, `PICKS_EARLIEST_ET = (16, 30)`): an auto-dated
   run never writes picks for the trading date it is running on before 16:30 ET, whatever
   triggered it. `--date` still overrides deliberately.
2. **Backstop only fills gaps** (`--backstop`, passed only on `schedule` events): skips when
   that trading date's picks are already written. The workflow first resets a schedule run
   to the branch tip, so the check sees the gated run's push.
3. **Session runs fall back instead of refusing** (`collect_morning.py`
   `select_reference_picks`): if `picks_latest.csv` is already dated today, morning/pre-close
   tag against the latest date before today from `picks.csv` (which a same-day write never
   touches) and log a warning. Under the old code Dec 2's pre-close would still have run.
4. **Alert on failure**: `collect_preclose_status.yml` and `collect_morning.yml` open (or
   comment on) a GitHub issue when they fail, so the owner is notified the same day with no
   new secret.

## Not changed / follow-ups

- The `collect.yml` backstop still writes intraday snapshots under today's date when it lands
  mid-session. By design (last-write-wins, and the winter cron is 14:48 ET anyway), but the app
  shows those intraday rankings until the EOD run. Tracked as SPRINT `GH-CRON-DRIFT`.
- Why GitHub's delay grew is not visible from our side. Both backstops are kept per ADR-010.
