"""Decide whether collect.yml's GitHub `schedule:` backstop should scrape (GH-CRON-DRIFT).

Cloudflare (worker-cron) is the primary trigger for collect.yml. The GitHub
`schedule:` cron is a backstop in case that single trigger dies (ADR-010 keeps it
on purpose). But GitHub's queueing delay on it grew to 19-24h in Dec 2026, so a
fire can land mid-session and stamp intraday rankings as today's snapshot (the
app shows them until the 17:00 ET run overwrites them). This gate makes the
backstop do only the job it exists for: fill a trading day that has no settled
(post-close) snapshot yet.

Decision for a backstop fire at `now_et`, whose trading date is `trading_date(now_et)`:
  - that date already has a settled snapshot   -> skip (the primary run did it)
  - that date is today and it's before 16:30 ET -> skip (session not settled)
  - otherwise                                   -> run (fill the missing day)

Only the backstop calls this; Cloudflare and manual dispatches are unchanged.
Usage (collect.yml): python scripts/backstop_gate.py   -> writes skip=true|false
to $GITHUB_OUTPUT when set, prints the reason either way, always exits 0.
"""

import csv
import os
import sys
from datetime import datetime
from pathlib import Path

import pytz

sys.path.insert(0, str(Path(__file__).parent))
from collect import trading_date  # noqa: E402

BASE_DIR = Path(__file__).parent.parent
SNAPSHOT_PATHS = [BASE_DIR / "data" / "sectors" / "snapshots.csv",
                  BASE_DIR / "data" / "industries" / "snapshots.csv"]
EASTERN = pytz.timezone("US/Eastern")

# BACKSTOP_SETTLED_ET: ET wall-clock time after which a snapshot counts as the
# day's settled (post-close) read, and before which the backstop won't scrape
# today. 16:30 leaves a margin past the 16:00 close and matches collect_picks.py's
# PICKS_EARLIEST_ET. Raising it past 17:00 would treat the Cloudflare EOD run's
# snapshot as unsettled and make the backstop re-scrape every day. Documented in:
# here + README § Configurable parameters + CLAUDE.md § Automation.
BACKSTOP_SETTLED_ET = (16, 30)


def is_settled(collected_at_utc: str, date_str: str) -> bool:
    """True if a row collected at `collected_at_utc` (ISO, UTC) is a settled read
    for trading date `date_str`: collected on/after 16:30 ET that day, or any
    later day (e.g. a pre-09:00 next-morning run that trading_date rolled back)."""
    try:
        ts = datetime.fromisoformat(collected_at_utc.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return False
    et = ts.astimezone(EASTERN)
    et_date = et.strftime("%Y-%m-%d")
    if et_date != date_str:
        return et_date > date_str
    return (et.hour, et.minute) >= BACKSTOP_SETTLED_ET


def decide(now_et: datetime, rows_by_file: list) -> tuple:
    """PURE. Returns (skip: bool, reason: str).

    `rows_by_file`: one list of snapshot dict rows per snapshot CSV. The day
    counts as settled only if EVERY file has a settled row for it, so a run that
    wrote sectors but died before industries still gets filled.
    """
    date_str = trading_date(now_et)
    settled = all(
        any(r.get("date") == date_str and is_settled(r.get("collected_at", ""), date_str)
            for r in rows)
        for rows in rows_by_file
    )
    if settled:
        return True, f"{date_str} already has a settled snapshot — nothing to fill."
    if date_str == now_et.strftime("%Y-%m-%d") and \
            (now_et.hour, now_et.minute) < BACKSTOP_SETTLED_ET:
        return True, (f"{now_et:%H:%M} ET is before {BACKSTOP_SETTLED_ET[0]:02d}:"
                      f"{BACKSTOP_SETTLED_ET[1]:02d} ET on {date_str} — session not settled.")
    return False, f"{date_str} has no settled snapshot — backstop will collect it."


def _read(path: Path) -> list:
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    skip, reason = decide(datetime.now(EASTERN), [_read(p) for p in SNAPSHOT_PATHS])
    print(("SKIP: " if skip else "RUN: ") + reason)
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as f:
            f.write(f"skip={'true' if skip else 'false'}\n")


if __name__ == "__main__":
    main()
