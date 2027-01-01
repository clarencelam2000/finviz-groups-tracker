#!/usr/bin/env python3
"""Opened over the prior day's high vs broke it during the day (GAP-THROUGH, 2026-12-29).

The Picks read used to say "Gapped through: entry here has poor R vs the planned stop". This checks it on the app's Top 30 by RS:
every prior-day-high break in `knowledge/entries_exits/top30_trades.csv.gz` (20,822 trades, 2018-26), split by where the stock OPENED
against that high, in ATRs. A stock that opened over it was bought at the open; one that broke it later, at the high. Stop = the
prior day's low, so the wider risk of a gap is already in its R.

Inputs: the saved trades (R from `analyze_entries_exits.py`; app exits = `r_eng_no2c`, 50-day exit = `r_s50a`) + Yahoo daily bars,
only to read the open, the prior high and the ATR on each entry day.

Rerun (about 10 minutes the first time, seconds after):
    python3 scripts/analyze_gap_through.py --cache exports/gap_through --fetch
    python3 scripts/analyze_gap_through.py --cache exports/gap_through --md knowledge/entries_exits/gap_through.md
Check figure: printed on the first line of the report ("matched ... trades, opened over the high ...").
"""
from __future__ import annotations

import argparse
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from theme_radar import Throttle, fetch_one  # noqa: E402

TRADES = Path(__file__).resolve().parent.parent / "knowledge/entries_exits/top30_trades.csv.gz"
R_COLS = {"r_eng_no2c": "app exits", "r_s50a": "50-day exit"}
# GAP_BINS — open minus the prior high, in ATRs. First bin = opened at or under it (broke it in the day). Not tuned: round steps.
GAP_BINS = [-np.inf, 0, 0.1, 0.25, 0.5, 1.0, np.inf]
GAP_NAMES = ["broke it in the day", "opened 0-0.1 ATR over", "0.1-0.25", "0.25-0.5", "0.5-1", "1+ ATR over"]
STOP_TOL = 0.02     # the saved stop width must match the bars' (entry - prior low) / ATR this closely (share of it), else the day isn't matched
ATR_N = 14
SLIP = 0.02         # ATR a side, as charged in the saved trades (analyze_radar_stages.SLIPPAGE_ATR)


def fetch(cache: Path, syms: list[str]) -> None:
    th = Throttle()
    with ThreadPoolExecutor(4) as ex:
        got = sum(bool(x) for x in ex.map(lambda s: fetch_one(s, rng="10y", cache_dir=cache, throttle=th), syms))
    print(f"{got} of {len(syms)} symbols, aborted={th.aborted}")


def r_50day(b: pd.DataFrame, j: int, entry: float, stop: float, atr: float, stopped_first: bool, s50: np.ndarray, max_hold: int = 120) -> float:
    """PURE. R of one break held to the first close under the 50-day (once it has closed above it), as `r_s50a` in analyze_entries_exits.py.
    stopped_first = a day that touched both entry and stop counts as stopped; False = the low came before the break (the other order)."""
    o, l, c = b["open"].to_numpy(), b["low"].to_numpy(), b["close"].to_numpy()
    slip, end = SLIP * atr, min(len(c) - 1, j + max_hold)
    risk = entry + slip - stop
    px, above = c[end], c[j] > s50[j]
    if stopped_first and l[j] <= stop:
        px = stop
    else:
        for k in range(j + 1, end + 1):
            if l[k] <= stop:
                px = min(o[k], stop)
                break
            if above and c[k] < s50[k]:
                px = c[k]
                break
            above = above or c[k] > s50[k]
    return (px - entry - 2 * slip) / risk


def day_facts(bars: pd.DataFrame) -> pd.DataFrame:
    """PURE. Daily OHLC by date -> per day: gap (open - prior high) / ATR, stop_atr as the saved trades measured it, close vs prior high. ATR = the prior day's."""
    o, h, l, c = (bars[k] for k in ("open", "high", "low", "close"))
    pc = c.shift(1)
    tr = pd.concat([h - l, (h - pc).abs(), (l - pc).abs()], axis=1).max(axis=1)
    atr = tr.rolling(ATR_N).mean().shift(1)
    ph, pl = h.shift(1), l.shift(1)
    entry = np.maximum(o, ph)
    return pd.DataFrame({"gap": (o - ph) / atr, "stop_chk": (entry - pl) / atr, "held": c > ph, "day_r": (c - entry) / atr,
                         "both": (o <= ph) & (l <= pl), "entry": entry, "stop": pl, "atr": atr})


def attach(trades: pd.DataFrame, cache: Path) -> pd.DataFrame:
    from analyze_radar_tails import ohlc_from_chart
    parts = []
    for sym, t in trades.groupby("sym"):
        p = fetch_one(sym, cache_dir=cache) if (cache / f"{sym}.json").exists() else None
        b = ohlc_from_chart(p) if p else None
        if b is None:
            continue
        b.index = pd.to_datetime(b.index).strftime("%Y-%m-%d")
        b = b[~b.index.duplicated()].dropna(subset=["open", "high", "low", "close"])
        x, at, s50 = t.join(day_facts(b), on="date"), {d: i for i, d in enumerate(b.index)}, b["close"].rolling(50).mean().to_numpy()
        for col, first in (("r_chk", True), ("r_other", False)):
            x[col] = [r_50day(b, at[r.date], r.entry, r.stop, r.atr, first, s50) if r.date in at and r.atr > 0 else np.nan for r in x.itertuples()]
        parts.append(x)
    return pd.concat(parts)


def ev(r: pd.Series) -> dict:
    """PURE. n, mean R, win %, average win and loss, 10R+ share."""
    w = r[r > 0]
    return {"n": len(r), "R": r.mean(), "win": (r > 0).mean() * 100, "aw": w.mean(), "al": r[r <= 0].mean(), "t10": (r >= 10).mean() * 100}


def gap_bin(g: pd.Series) -> pd.Series:
    """PURE. Name of each trade's GAP_BINS bin (the edge belongs to the lower one: exactly at the high = broke it in the day)."""
    return pd.cut(g, GAP_BINS, labels=GAP_NAMES, right=True)


def report(T: pd.DataFrame, total: int) -> str:
    ok = (T["stop_chk"] / T["stop_atr"] - 1).abs() <= STOP_TOL
    D = T[ok].copy()
    D["bin"], D["over"], D["year"] = gap_bin(D["gap"]), D["gap"] > 0, D["date"].str[:4].astype(int)
    out = [f"Check: matched {len(D):,} of {total:,} trades to their day's bars; opened over the high {int(D['over'].sum()):,}, "
           f"{D.loc[D['over'], 'r_eng_no2c'].mean():+.3f}R; broke it in the day {int((~D['over']).sum()):,}, {D.loc[~D['over'], 'r_eng_no2c'].mean():+.3f}R (app exits).", ""]
    head = "| {} | Trades | R a trade | Win % | Avg win | Avg loss | 10R+ | Stop, ATR | Move kept, ATR | 2018-21 | 2022-26 |\n|---|---|---|---|---|---|---|---|---|---|---|"

    def line(name, d, col):
        e = ev(d[col])
        a = d[d.year <= 2021][col].mean(), d[d.year >= 2022][col].mean()
        return (f"| {name} | {e['n']:,} | {e['R']:+.2f} | {e['win']:.0f} | {e['aw']:+.1f} | {e['al']:+.2f} | {e['t10']:.1f}% | {d['stop_atr'].median():.2f} | "
                f"{(d[col] * (d['stop_atr'] + SLIP)).mean():+.2f} | {a[0]:+.2f} | {a[1]:+.2f} |")
    for col, name in R_COLS.items():
        out += [f"### Top 30 by RS, {name}", "", head.format("Where it opened")]
        out += [line(b, D[D["bin"] == b], col) for b in GAP_NAMES]
        out += [line("**all that opened over**", D[D["over"]], col), "", f"Top 10 by RS, {name}", "", head.format("Where it opened")]
        out += [line(b, D[(D["bin"] == b) & D["ten"]], col) for b in GAP_NAMES] + [""]
    amb, inday = D["both"].fillna(False).astype(bool), D[~D["over"]]
    out += ["### Days that touched both the entry and the prior low", "",
            "Daily bars don't say which came first. The saved trades count such a day as stopped; the other order (dipped first, then broke out) is the best case for the breaks in the day. "
            "A stock that opened over the high was bought at the open, so its low always came after.", "",
            f"- {int(amb.sum()):,} of {len(inday):,} breaks in the day ({amb.sum() / len(inday) * 100:.0f}%) are such days. Rebuilt 50-day exit vs the saved one: {D['r_chk'].mean():+.3f}R vs {D['r_s50a'].mean():+.3f}R.", "",
            "| 50-day exit | Trades | Counted as stopped | The other order | Only days with no doubt |", "|---|---|---|---|---|"]
    for name, d in (("opened over", D[D["over"]]), ("broke it in the day", inday), ("Top 10: opened over", D[D["over"] & D["ten"]]), ("Top 10: broke it in the day", inday[inday["ten"]])):
        out.append(f"| {name} | {len(d):,} | {d['r_chk'].mean():+.2f} | {d['r_other'].mean():+.2f} | {d[~d['both']]['r_chk'].mean():+.2f} |")
    out += ["", "### By year, app exits: opened over / broke it in the day", "", "| Year | Opened over | n | In the day | n |", "|---|---|---|---|---|"]
    for y, d in D.groupby("year"):
        a, b = d[d.over]["r_eng_no2c"], d[~d.over]["r_eng_no2c"]
        out.append(f"| {y} | {a.mean():+.2f} | {len(a)} | {b.mean():+.2f} | {len(b)} |")
    both = D.groupby(["date", "over"])["r_eng_no2c"].mean().unstack().dropna()
    out += ["", f"Same days (both kinds present, {len(both):,} days): opened over {both[True].mean():+.2f}R, in the day {both[False].mean():+.2f}R a day; opened over ahead on {(both[True] > both[False]).mean() * 100:.0f}% of days.", "",
            "### The entry day's close", "", "| Where it opened | Closed over the prior high | Close minus entry, ATR |", "|---|---|---|"]
    out += [f"| {b} | {d['held'].mean() * 100:.0f}% | {d['day_r'].mean():+.2f} |" for b, d in D.groupby("bin", observed=True)]
    return "\n".join(out) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--fetch", action="store_true")
    ap.add_argument("--md", type=Path)
    a = ap.parse_args(argv)
    t = pd.read_csv(TRADES)
    t = t[t["kind"] == "pdh"]
    if a.fetch:
        fetch(a.cache, sorted(t["sym"].unique()))
        return 0
    txt = report(attach(t, a.cache), len(t))
    print(txt)
    if a.md:
        a.md.write_text(txt)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
