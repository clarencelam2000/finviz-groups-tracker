#!/usr/bin/env python3
"""Stale-data check (FRESHNESS, 2026-12-15): is every store the app reads as new as it should be?

`validate_data.py` checks that the committed data has the right *shape*. Nothing checked
that it is *recent*: a job that stops running leaves the old files in place, every check
stays green, and the app quietly shows last week. In Nov 2026 the picks store stopped at
2026-11-03 for 12 sessions (the ETF quote-parser outage) and the 10:05/15:30 status stores
stopped for 7, and on 2026-12-02 the 15:30 read never landed.

For each store this script reads the newest session date it holds and compares it with
the newest session that store should hold by now:

  expected = the latest trading day d with d < today, or d == today once `now` (US/Eastern)
             is past the store's READY_BY time.

A store is STALE when it is one or more trading sessions behind `expected`. The weekly
30-minute bar archive (orphan branch `bars`) is checked by week instead: from Monday
BARS_READY_BY ET on, it must hold a session from the previous Mon-Fri week.

READY_BY times are the latest a store landed in Nov 1 - Dec 14 2026 plus a margin
(git commit times of each file; see knowledge/investigations/data-freshness-2026-12-15.md).
Replayed hourly over that period, these settings flag the four real gaps above and nothing
else (0 false alarms). The primary scheduler is the Cloudflare cron worker (ADR-010), so
a store's own landing time doesn't drift much; this check's own trigger may (GitHub
`schedule:`), which only makes an alert late, never wrong.

Usage:
  python scripts/check_freshness.py                 # table + ::error:: per stale store, exit 1 if any
  python scripts/check_freshness.py --now 2026-11-05T22:00:00-05:00   # replay a moment
  python scripts/check_freshness.py --bars-ref origin/bars            # default; skipped if absent
Env: AI_DISABLED=1 (the AI kill switch) skips the AI store, since no new AI file is expected.
Exit 0 = all fresh, 1 = something stale, 2 = the check itself failed (crash, unreadable bars ref).
"""
from __future__ import annotations

import argparse
import csv
import functools
import gzip
import io
import json
import os
import re
import subprocess
import sys
import traceback
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import Callable
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
# Exit codes: validate_data.yml opens a "Stale data" issue on EXIT_STALE only, and a
# "Freshness check failed" issue on anything else non-zero (crash, bad git read, argparse).
EXIT_STALE = 1
EXIT_CHECK_ERROR = 2
EASTERN = ZoneInfo("America/New_York")
sys.path.insert(0, str(Path(__file__).resolve().parent))


@functools.lru_cache(maxsize=1)
def _holidays() -> frozenset:
    # market_calendar has no third-party imports, so this never silently degrades to
    # weekends-only (it used to, via collect.py's playwright import).
    from market_calendar import NYSE_HOLIDAYS  # noqa: WPS433
    return NYSE_HOLIDAYS


def is_trading_day(d: date) -> bool:
    return d.weekday() < 5 and d.isoformat() not in _holidays()


def last_trading_day_on_or_before(d: date) -> date:
    while not is_trading_day(d):
        d -= timedelta(days=1)
    return d


def sessions_between(newest: date, expected: date) -> int:
    """Trading sessions after `newest` up to and including `expected` (0 = up to date)."""
    n, d = 0, newest + timedelta(days=1)
    while d <= expected:
        n += is_trading_day(d)
        d += timedelta(days=1)
    return n


def expected_session(now_et: datetime, ready_by: time) -> date:
    """Newest session a store with this READY_BY should hold at `now_et`."""
    today = now_et.date()
    if is_trading_day(today) and now_et.time() >= ready_by:
        return today
    return last_trading_day_on_or_before(today - timedelta(days=1))


def week_monday(d: date) -> date:
    return d - timedelta(days=d.weekday())


def expected_bars_week(now_et: datetime, ready_by: time) -> date:
    """Monday of the newest Mon-Fri week the weekly archive should hold at `now_et`.

    By week, not by session, so a Friday holiday needs no calendar: any session that
    week counts.
    """
    this_monday = week_monday(now_et.date())
    if now_et.date() == this_monday and now_et.time() < ready_by:
        return this_monday - timedelta(days=14)
    return this_monday - timedelta(days=7)


def last_completed_week(as_of: date) -> date:
    """Monday of the newest Mon-Fri week whose Friday is before `as_of`.

    The weekly scoreboard run on `as_of` should see this week's bars: on Sat Dec 12,
    Sun Dec 13 or Mon Dec 14 2026 that is the week of Dec 7; on Fri Dec 11 it is Nov 30.
    """
    friday = as_of - timedelta(days=((as_of.weekday() - 4) % 7) or 7)
    return friday - timedelta(days=4)


# ---------------------------------------------------------------------------
# Readers: each returns the newest session date in a store, or None if it has none.
# ---------------------------------------------------------------------------
def newest_csv_date(path: Path, col: str = "date", where: tuple[str, str] | None = None) -> date | None:
    best = None
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            if where and r.get(where[0]) != where[1]:
                continue
            v = (r.get(col) or "")[:10]
            if v and (best is None or v > best):
                best = v
    return date.fromisoformat(best) if best else None


def newest_json_date(path: Path, key: str) -> date | None:
    j = json.loads(path.read_text())
    v = j.get(key)
    if isinstance(v, list):
        v = v[-1] if v else None
    return date.fromisoformat(str(v)[:10]) if v else None


def newest_ai_date(folder: Path) -> date | None:
    days = sorted(p.stem for p in folder.glob("20??-??-??.json"))
    return date.fromisoformat(days[-1]) if days else None


def newest_bars_date(repo: Path, ref: str, interval: str = "30m") -> date | None:
    """Newest bar date on the `bars` branch: max ts_et, newest week file first.

    Walks back through older week files when the newest holds no dated rows (an empty or
    headers-only gzip from a run with nothing to archive), so one empty file doesn't read
    as "no archive". None = no file on the branch has a dated row.
    """
    names = subprocess.run(["git", "-C", str(repo), "ls-tree", "-r", "--name-only", ref],
                           capture_output=True, text=True, check=True).stdout.split()
    weeks = sorted(n for n in names if re.fullmatch(rf"{interval}/\d{{4}}/\d{{4}}-W\d{{2}}(-\d+)?\.csv\.gz", n))
    # A same-week re-run writes YYYY-Www-2.csv.gz, so group files by week and take the max
    # over every file of the newest week that has any dated row.
    by_week: dict[str, list[str]] = {}
    for n in weeks:
        by_week.setdefault(re.sub(r"(-\d+)?\.csv\.gz$", "", n), []).append(n)
    for wk in sorted(by_week, reverse=True):
        found = []
        for name in by_week[wk]:
            raw = subprocess.run(["git", "-C", str(repo), "show", f"{ref}:{name}"],
                                 capture_output=True, check=True).stdout
            d = newest_ts_date(gzip.decompress(raw).decode())
            if d is not None:
                found.append(d)
        if found:
            return max(found)
    return None


def newest_ts_date(text: str) -> date | None:
    """Max ts_et date in one week file's CSV text; None if it has no dated rows."""
    best = None
    for r in csv.DictReader(io.StringIO(text)):
        v = (r.get("ts_et") or "")[:10]
        if v and (best is None or v > best):
            best = v
    return date.fromisoformat(best) if best else None


@dataclass(frozen=True)
class Store:
    name: str
    what: str          # plain words for the alert
    ready_by: time     # ET time today's session should be in the store by
    read: Callable[[Path], date | None]
    path: str          # repo-relative, for "missing file" and the table


# READY_BY values (FRESHNESS): latest landing Nov 1 - Dec 14 2026, plus margin.
#   EOD snapshots + deltas + feed: landed by ~16:00 ET (the 15:50 pre-close run stamps the day)
#   picks, ATRP: ~17:25 ET (worst 23.6h = a backstop day; gate window ends 19:00 ET)
#   AI note: ~17:06 ET;  themes (breadth/radar/ETFs): ~17:25 ET, basket ETFs ~20:50 ET once
#   10:05 status: ~10:20 ET;  15:30 status: ~15:40 ET
READY_EOD = time(20, 0)
READY_PICKS = time(21, 0)
READY_THEMES = time(22, 0)
READY_MORNING = time(11, 30)
READY_PRECLOSE = time(16, 30)
# BARS_READY_BY: Monday ET time by which the weekly archive (archive_bars.yml, Saturday cron,
# seen up to ~15h late) must hold the previous week.
BARS_READY_BY = time(8, 0)

STORES: list[Store] = [
    Store("sectors", "sector snapshot", READY_EOD,
          lambda r: newest_csv_date(r / "data/sectors/snapshots.csv"), "data/sectors/snapshots.csv"),
    Store("industries", "industry snapshot", READY_EOD,
          lambda r: newest_csv_date(r / "data/industries/snapshots.csv"), "data/industries/snapshots.csv"),
    Store("sector_deltas", "sector ranks and deltas", READY_EOD,
          lambda r: newest_csv_date(r / "data/sectors/deltas.csv"), "data/sectors/deltas.csv"),
    Store("industry_deltas", "industry ranks and deltas", READY_EOD,
          lambda r: newest_csv_date(r / "data/industries/deltas.csv"), "data/industries/deltas.csv"),
    Store("benchmark", "SPY benchmark row", READY_EOD,
          lambda r: newest_csv_date(r / "data/benchmark/snapshots.csv", where=("ticker", "SPY")),
          "data/benchmark/snapshots.csv"),
    Store("agent_feed", "public agent feed (manifest)", READY_EOD,
          lambda r: newest_json_date(r / "data/api/manifest.json", "as_of"), "data/api/manifest.json"),
    Store("picks_legacy", "old industry-bucket picks", READY_PICKS,
          lambda r: newest_csv_date(r / "data/picks/picks_legacy_latest.csv"), "data/picks/picks_legacy_latest.csv"),
    Store("picks", "daily picks", READY_THEMES,
          lambda r: newest_csv_date(r / "data/picks/picks_latest.csv"), "data/picks/picks_latest.csv"),
    Store("atrp", "ATRP facts for picks", READY_THEMES,
          lambda r: newest_json_date(r / "data/picks/atrp_latest.json", "date"), "data/picks/atrp_latest.json"),
    Store("rmvp", "RMVP pivots for picks", READY_THEMES,
          lambda r: newest_json_date(r / "data/picks/rmvp_latest.json", "date"), "data/picks/rmvp_latest.json"),
    Store("trend", "trend / U&R facts for picks", READY_THEMES,
          lambda r: newest_json_date(r / "data/picks/trend_latest.json", "date"), "data/picks/trend_latest.json"),
    Store("market_state", "market state (SPY/QQQ trend + follow-through)", READY_PICKS,
          lambda r: newest_json_date(r / "data/picks/market_state.json", "date"), "data/picks/market_state.json"),
    Store("ai", "AI note", READY_PICKS,
          lambda r: newest_ai_date(r / "data/ai"), "data/ai"),
    Store("morning", "10:05 status read", READY_MORNING,
          lambda r: newest_csv_date(r / "data/picks/sessions/morning_latest.csv"),
          "data/picks/sessions/morning_latest.csv"),
    Store("pre_close", "15:30 status read", READY_PRECLOSE,
          lambda r: newest_csv_date(r / "data/picks/sessions/pre_close_latest.csv"),
          "data/picks/sessions/pre_close_latest.csv"),
    Store("breadth", "industry/theme participation", READY_THEMES,
          lambda r: newest_csv_date(r / "data/themes/breadth.csv"), "data/themes/breadth.csv"),
    Store("radar", "theme radar", READY_THEMES,
          lambda r: newest_json_date(r / "data/themes/radar_recent.json", "dates"),
          "data/themes/radar_recent.json"),
    Store("radar_waves", "theme radar waves (Today line, Picks chips)", READY_THEMES,
          lambda r: newest_json_date(r / "data/themes/radar_waves.json", "dates"),
          "data/themes/radar_waves.json"),
    Store("edge_board", "live edges (Today) and their live record", READY_THEMES,
          lambda r: newest_json_date(r / "data/themes/edge_board.json", "date"),
          "data/themes/edge_board.json"),
    Store("growth_list", "sales growers (Today) and their live record", READY_THEMES,
          lambda r: newest_json_date(r / "data/themes/growth_list.json", "date"),
          "data/themes/growth_list.json"),
    Store("quick_tests", "quick tests' all-stocks numbers (charts)", READY_THEMES,
          lambda r: date.fromisoformat(json.loads((r / "data/themes/quick_tests.json").read_text())["years"]["1"]["to"]),
          "data/themes/quick_tests.json"),
    Store("basket_etfs", "closest ETFs per basket", READY_THEMES,
          lambda r: newest_json_date(r / "data/themes/basket_etfs.json", "as_of"),
          "data/themes/basket_etfs.json"),
    Store("gap_checks", "gap trade checks on the Top 30", READY_THEMES,
          lambda r: newest_json_date(r / "data/themes/gap_checks.json", "date"), "data/themes/gap_checks.json"),
    Store("signals_night", "what turned on tonight (Today, evening push)", READY_THEMES,
          lambda r: newest_json_date(r / "data/themes/signals_night.json", "date"), "data/themes/signals_night.json"),
    Store("market_breadth", "Nasdaq-100 / S&P 500 breadth (Today card)", READY_THEMES,
          lambda r: newest_json_date(r / "data/market/breadth.json", "date"), "data/market/breadth.json"),
    Store("lab_live", "Lab tab: tonight's list and newest trades", READY_THEMES,
          lambda r: date.fromisoformat(json.loads((r / "data/research/lab_live.json").read_text())["now"]["date"]),
          "data/research/lab_live.json"),
]


@dataclass
class Result:
    name: str
    what: str
    newest: date | None
    expected: date | None
    behind: int | None     # sessions (weeks for the bars archive); None = couldn't read
    note: str = ""
    error: bool = False    # the check itself failed (not a data problem): exit 2, not 1

    @property
    def stale(self) -> bool:
        return not self.error and (self.behind is None or self.behind > 0)


def check_stores(root: Path, now_et: datetime, stores: list[Store] = STORES,
                 skip: frozenset = frozenset()) -> list[Result]:
    out = []
    for s in stores:
        if s.name in skip:
            continue
        exp = expected_session(now_et, s.ready_by)
        if not (root / s.path).exists():
            out.append(Result(s.name, s.what, None, exp, None, f"{s.path} is missing"))
            continue
        try:
            newest = s.read(root)
            if newest is not None and not isinstance(newest, date):   # one bad reader used to crash the whole check (FRESH-READER)
                raise TypeError(f"its reader gave {type(newest).__name__}, not a date")
        except Exception as e:  # unreadable file: report, don't crash the other checks
            out.append(Result(s.name, s.what, None, exp, None, f"couldn't read {s.path}: {e}"))
            continue
        if newest is None:
            out.append(Result(s.name, s.what, None, exp, None, f"{s.path} has no dated rows"))
            continue
        out.append(Result(s.name, s.what, newest, exp, sessions_between(newest, exp)))
    return out


def check_bars(root: Path, now_et: datetime, ref: str) -> Result | None:
    """None when the ref isn't available locally (e.g. a checkout without the bars branch)."""
    ok = subprocess.run(["git", "-C", str(root), "rev-parse", "--verify", "--quiet", ref],
                        capture_output=True).returncode == 0
    if not ok:
        return None
    exp_week = expected_bars_week(now_et, BARS_READY_BY)
    what = "30-minute bar archive (weekly)"
    try:
        newest = newest_bars_date(root, ref)
    except (subprocess.CalledProcessError, OSError, EOFError, gzip.BadGzipFile, UnicodeDecodeError) as e:
        return Result("bars_30m", what, None, exp_week, None, f"couldn't read {ref}: {e}", error=True)
    if newest is None:
        return Result("bars_30m", what, None, exp_week, None, f"no dated 30m rows on {ref}")
    behind = max(0, (exp_week - week_monday(newest)).days // 7)
    return Result("bars_30m", what, newest, exp_week, behind,
                  "" if behind == 0 else f"expected a session in the week of {exp_week}")


def format_table(results: list[Result]) -> str:
    rows = [f"{'store':16s} {'newest':10s}  {'expected':10s}  status"]
    for r in results:
        status = "CHECK FAILED, " + r.note if r.error else "ok" if not r.stale else (
            f"STALE, {r.behind} {'week' if r.name.startswith('bars') else 'session'}(s) behind"
            if r.behind is not None else "STALE, " + r.note)
        rows.append(f"{r.name:16s} {str(r.newest or '-'):10s}  {str(r.expected or '-'):10s}  {status}")
    return "\n".join(rows)


def error_line(r: Result) -> str:
    if r.behind is None:
        return f"{r.what}: {r.note}"
    unit = "week" if r.name.startswith("bars") else "session"
    return (f"{r.what} ends {r.newest}, {r.behind} {unit}(s) behind (expected {r.expected}). "
            f"The job that writes it may not have run.")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--now", default=None, help="ISO time to check as of (default: now)")
    ap.add_argument("--bars-ref", default="origin/bars", help="git ref of the bars branch ('' = skip)")
    a = ap.parse_args(argv)
    root = Path(a.root)
    now = datetime.fromisoformat(a.now) if a.now else datetime.now(EASTERN)
    now_et = (now if now.tzinfo else now.replace(tzinfo=EASTERN)).astimezone(EASTERN)
    skip = frozenset({"ai"}) if os.getenv("AI_DISABLED", "").lower() in ("1", "true", "yes") else frozenset()
    results = check_stores(root, now_et, skip=skip)
    if a.bars_ref:
        b = check_bars(root, now_et, a.bars_ref)
        if b is None:
            print(f"note: {a.bars_ref} not found locally; bar archive not checked "
                  f"(git fetch origin bars:refs/remotes/origin/bars)")
        else:
            results.append(b)
    print(f"Freshness as of {now_et:%Y-%m-%d %H:%M} ET")
    print(format_table(results))
    if skip:
        print("note: AI_DISABLED is set; AI note not checked")
    stale = [r for r in results if r.stale]
    broken = [r for r in results if r.error]
    for r in stale:
        print(f"::error::{error_line(r)}")
    for r in broken:
        print(f"::error::freshness check could not run for {r.what}: {r.note}")
    print("check_freshness:", "OK" if not (stale or broken) else
          f"{len(stale)} stale, {len(broken)} check error(s)")
    # 1 = stale data (opens "Stale data" issue); 2 = the check itself failed (opens
    # "Freshness check failed"); stale wins so a real data gap is never reported as a crash.
    return EXIT_STALE if stale else EXIT_CHECK_ERROR if broken else 0


def run(argv=None) -> int:
    """main() with crashes mapped to EXIT_CHECK_ERROR, so CI never reads a traceback as stale data."""
    try:
        return main(argv)
    except SystemExit:
        raise
    except Exception:  # noqa: BLE001 - any crash is a check failure, not a data failure
        traceback.print_exc()
        print("::error::check_freshness crashed (see traceback); data freshness unknown")
        return EXIT_CHECK_ERROR


if __name__ == "__main__":
    sys.exit(run())
