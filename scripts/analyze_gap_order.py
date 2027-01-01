#!/usr/bin/env python3
"""Which came first, the entry or the stop? (GAP-ORDER, 2026-12-30). A SMALL side check, not a performance study.

`analyze_gap_through.py` could not say how prior-day-high breaks during the day compare with opens over the high: on 20% of them the day
touched both the entry (the prior high) and the stop (the prior low), and daily bars don't order the two. The `bars` branch holds
5-minute bars since 2026-09-11, so this reads the order on those days. The owner (2026-12-30): "just treat as a small finding and pls do
not use these three months as some big datapoint or jump to conclusions from this downtrend". So it reports the ORDER only, no R.

Inputs: knowledge/entries_exits/top30_trades.csv.gz; the daily charts of analyze_gap_through.py; `git fetch origin bars:refs/remotes/origin/bars`
Rerun:  python3 scripts/analyze_gap_order.py --cache exports/gap_through
Check figure: the first line printed.
"""
from __future__ import annotations

import argparse
import io
import subprocess
from pathlib import Path

import pandas as pd

from analyze_gap_through import attach

ROOT = Path(__file__).resolve().parent.parent
MIN_BARS = 70       # of 78 five-minute bars in a full session


def order(day: pd.DataFrame, hi: float, lo: float) -> str:
    """PURE. One day's 5-minute bars (oldest first) against the prior day's high (entry) and low (stop):
    stopped = the low was touched after the break; dipped first = only before it; same bar = one bar did both and no later one hit the stop."""
    over = (day["high"] > hi).to_numpy()
    under = (day["low"] <= lo).to_numpy()
    if not over.any() or not under.any():
        return "not both"
    k = int(over.argmax())
    return "stopped" if under[k + 1:].any() else "same bar" if under[k] else "dipped first"


def five_minute(start: str) -> pd.DataFrame:
    git = lambda *a: subprocess.run(["git", *a], cwd=ROOT, check=True, capture_output=True).stdout  # noqa: E731
    files = [f for f in git("ls-tree", "-r", "--name-only", "origin/bars", "5m/").decode().split() if f.endswith(".csv.gz")]
    b = pd.concat([pd.read_csv(io.BytesIO(git("show", f"origin/bars:{f}")), compression="gzip", usecols=["ticker", "ts_et", "high", "low"]) for f in files])
    b = b.drop_duplicates(["ticker", "ts_et"]).sort_values(["ticker", "ts_et"])
    b["date"] = b["ts_et"].str[:10]
    return b[b["date"] >= start]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cache", type=Path, required=True)
    a = ap.parse_args(argv)
    B = five_minute("2026-09-11")
    t = pd.read_csv(ROOT / "knowledge/entries_exits/top30_trades.csv.gz")
    t = attach(t[(t["kind"] == "pdh") & (t["date"] >= B["date"].min())], a.cache)
    t = t[(t["stop_chk"] / t["stop_atr"] - 1).abs() <= 0.02]
    inday = t[~(t["gap"] > 0)]
    both = inday[inday["both"].fillna(False).astype(bool)]
    days = {k: g for k, g in B.groupby(["ticker", "date"])}
    got: dict[str, int] = {}
    for r in both.itertuples():
        d = days.get((r.sym, r.date))
        # in-day breaks are entered at the prior high, so entry = that high; stop = the prior low
        k = "no 5-minute bars" if d is None or len(d) < MIN_BARS else order(d, r.entry * (1 + 1e-6), r.stop * (1 + 1e-6))
        got[k] = got.get(k, 0) + 1
    print(f"{t['date'].min()} to {t['date'].max()}: {len(inday)} breaks in the day, {len(both)} touched both; order {dict(sorted(got.items()))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
