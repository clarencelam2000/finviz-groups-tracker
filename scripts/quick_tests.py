#!/usr/bin/env python3
"""quick_tests.py — what the charts' ten common triggers did on all liquid stocks (QUICK-TESTS, 2026-12-29).

The all-stocks numbers beside each row of ⚡ Quick tests on a chart. Reads the radar's cached Yahoo charts, cleans them as the radar
does, and hands them to scripts/quick_tests.js, which runs the app's own code (lifted from docs/index.html), so there is no second
copy of the rules. Rule and trigger list: planning/quick-tests.md. Writes data/themes/quick_tests.json (DERIVED):
{schema, years: {"1"|"5": {from, to, stocks, day|pdl: {trigger|any: [trades, won, sum R, still open, sum of winners' R]}}}}.
Today's stocks only, so delisted names are missing.

  python3 scripts/quick_tests.py --bars-cache DIR             # past year, nightly (theme_breadth.yml); keeps the 5-year block
  python3 scripts/quick_tests.py --bars-cache DIR --years 5   # by hand, on a 10-year cache (scripts/theme_radar.fetch_bars layout)
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import theme_radar as tr  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "themes" / "quick_tests.json"
MIN_DOLLAR_VOL = 20e6   # average dollar volume over the last DVOL_SESSIONS, as the app's other lists; higher = fewer, bigger stocks
DVOL_SESSIONS = 20
WARMUP = 220            # sessions kept before the window so the 200MA is ready on its first day
MIN_STOCKS = 1000       # fewer than this = a broken cache: keep the old file and fail


def line_of(sym: str, df, sessions: int) -> str:
    """PURE. Bars frame → one JSON line for quick_tests.js; blank prices stay null."""
    df = df.tail(sessions)
    num = lambda s: [None if not np.isfinite(v) else round(float(v), 6) for v in s]  # noqa: E731
    return json.dumps({"t": sym, "d": [str(d)[:10] for d in df.index], **{k: num(df[n]) for k, n in
                       (("o", "open"), ("h", "high"), ("l", "low"), ("c", "close"), ("v", "volume"))}})


def liquid(df) -> bool:
    """PURE. Trades MIN_DOLLAR_VOL or more a day lately."""
    return len(df) >= DVOL_SESSIONS and float((df["close"] * df["volume"]).tail(DVOL_SESSIONS).mean()) >= MIN_DOLLAR_VOL


def merged(old: dict, new: dict) -> dict:
    """PURE. The new window over the stored file; the other window stays."""
    keep = old.get("years", {}) if old.get("schema") == 1 else {}
    return {"schema": 1, "years": {**keep, **new["years"]}}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bars-cache", type=Path, required=True)
    ap.add_argument("--years", type=int, default=1, choices=(1, 5))
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args()
    now, sessions = datetime.now(timezone.utc), 252 * a.years + WARMUP

    def bars(p: Path):
        try:
            df = tr.bars_from_chart(json.loads(p.read_text()))
        except ValueError:
            return None
        return tr.drop_unsettled(df, now) if df is not None else None

    spy = bars(a.bars_cache / "SPY.json")
    if spy is None or not len(spy):
        print("quick_tests: no SPY bars, file kept")
        return 1
    if len(spy) < sessions:
        print(f"quick_tests: SPY has {len(spy)} sessions, {a.years} year(s) need {sessions}; file kept")
        return 1
    p = subprocess.Popen(["node", str(ROOT / "scripts" / "quick_tests.js"), str(a.years)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    p.stdin.write(line_of("SPY", spy, sessions) + "\n")
    for f in sorted(a.bars_cache.glob("*.json")):
        df = bars(f) if f.stem != "SPY" else None
        # A chart that ends early is a stock that stopped trading or didn't load tonight.
        if df is not None and len(df) and df.index[-1] == spy.index[-1] and liquid(df):
            p.stdin.write(line_of(f.stem, df, sessions) + "\n")
    p.stdin.close()
    text = p.stdout.read()
    if p.wait() != 0:
        print("quick_tests: the test run failed, file kept")
        return 1
    new = json.loads(text)
    w = new["years"][str(a.years)]
    if w["stocks"] < MIN_STOCKS:
        print(f"quick_tests: only {w['stocks']} stocks, file kept")
        return 1
    old = json.loads(a.out.read_text()) if a.out.exists() else {}
    a.out.write_text(json.dumps(merged(old, new), separators=(",", ":")) + "\n")
    print(f"{w['stocks']:,} stocks, signals {w['from']} to {w['to']}")
    for k in w["day"]:
        print(f"{k:8s} " + "  |  ".join(f"{s}: {w[s][k][0]:>9,} trades {w[s][k][1] / max(1, w[s][k][0]):.0%} won {w[s][k][2] / max(1, w[s][k][0]):+.2f}R" for s in ("day", "pdl")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
