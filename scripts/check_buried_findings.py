"""check_buried_findings.py — run the app bar's floors on findings that were published without them.
(BURIED-FINDINGS, 2026-12-23; working agreement rule 15)

Research only. Reads data/research/lab_trades.json (every U&R trade of the Top RS list since 2017, base rule in
scripts/lab_trades.py) and prints, for each finding: trades, R with it and for the rest of the list, halves
(2017-21 / 2022-26), years better than the rest, the noise band, and the edge without its best 1 / 3 trades.

Edge = R of the group minus R of the list. Noise, 5th / 95th percentile over DRAWS:
  a stock-level fact  its labels are shuffled among the trades of the same entry date, so the test is which name was
                      picked that day, not which day it was
  a market reading    the on-dates are shifted along the calendar as a block (circular), as the QQQ sign's test did
A finding whose sign was chosen after seeing these years gets no out-of-sample credit here: this only says whether
it could be luck of the draw inside them. The within-date shuffle treats trades as independent though one stock keeps its
label for days, so that band is somewhat narrow. U&R only: the file holds no prior-day-high breaks.

Rerun (~30 s): python3 scripts/check_buried_findings.py > knowledge/buried-findings-checks.md
Check figure: RS 98+ in "any market", Top 30: printed n and R are the first row.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

SRC = Path(__file__).resolve().parent.parent / "data" / "research" / "lab_trades.json"
DRAWS = 1000
MIN_SHIFT = 60
SEED = 11
SPLIT = 2022


def load(path=SRC) -> tuple[pd.DataFrame, list[str]]:
    d = json.loads(path.read_text())
    T = pd.DataFrame(d["cols"])
    T["date"] = [d["dates"][j] for j in T["j"]] if max(T["j"]) < len(d["dates"]) else T["j"]
    return T, d["segs"]


def shuffled_within_date(r: np.ndarray, on: np.ndarray, day: np.ndarray, draws=DRAWS, seed=SEED) -> tuple[float, float]:
    """PURE. 5th / 95th percentile of the group's mean R minus the list's, labels shuffled inside each date."""
    rng = np.random.default_rng(seed)
    order = np.argsort(day, kind="stable")
    r, on, day = r[order], on[order], day[order]
    out = [r[np.lexsort((rng.random(len(r)), day))][on].mean() for _ in range(draws)]
    return tuple(np.percentile(np.array(out) - r.mean(), [5, 95]))


def shifted_dates(r: np.ndarray, on: np.ndarray, day: np.ndarray, draws=DRAWS, seed=SEED) -> tuple[float, float]:
    """PURE. Same, moving the block of on-dates along the calendar (day = session number)."""
    rng = np.random.default_rng(seed)
    lo, n = day.min(), day.max() - day.min() + 1
    m = np.zeros(n, bool)
    m[day[on] - lo] = True
    out = []
    for k in rng.integers(MIN_SHIFT, n - MIN_SHIFT, draws):
        sel = np.roll(m, k)[day - lo]
        if sel.any():
            out.append(r[sel].mean() - r.mean())
    return tuple(np.percentile(out, [5, 95]))


def check(T: pd.DataFrame, on: pd.Series, market=False) -> dict:
    ok = T["r"].notna()
    r, m, y, j = (x[ok].to_numpy() for x in (T["r"], on, T["year"], T["j"]))
    m = m.astype(bool)
    base = r.mean()
    band = (shifted_dates if market else shuffled_within_date)(r, m, j)
    top = np.sort(r[m])
    half = lambda k: (r[m & k].mean() - r[k].mean()) if (m & k).sum() >= 30 else np.nan  # noqa: E731
    yrs = [v for v in np.unique(y) if (m & (y == v)).sum() >= 10 and (~m & (y == v)).any()]
    return {"n": int(m.sum()), "r": r[m].mean(), "rest": r[~m].mean(), "edge": r[m].mean() - base, "band": band,
            "h": (half(y < SPLIT), half(y >= SPLIT)), "years": (sum(r[m & (y == v)].mean() > r[~m & (y == v)].mean() for v in yrs), len(yrs)),
            "drop": (top[:-1].mean() - base, top[:-3].mean() - base), "rest3": np.sort(r[~m])[:-3].mean()}


def main() -> int:
    T, segs = load()
    T["year"] = [int(str(x)[:4]) for x in T["date"]]
    print("# Buried findings against the bar's floors\n\nWritten by `scripts/check_buried_findings.py`. U&R of the Top 30 RS list, "
          "close under the 50 SMA exit, 2017–26. Edge = R minus the list's. `*` = outside the noise band. The without-best columns test a good sign; for a bad one read the last column.\n")
    for title, B in (("Any market", T[T.rk1 <= 30]), ("\"Both\" market", T[(T.rk1 <= 30) & (T.mkt == segs.index("both"))])):
        print(f"## {title}: {B.r.notna().sum():,} trades, {B.r.mean():+.2f}R\n")
        print("| finding | n | R | rest | edge | noise 5th / 95th | halves (edge) | years better than the rest | edge without best 1 / 3 | rest without its best 3 |\n" + "|---" * 10 + "|")
        rows = [("RS 98+", B.rs >= 98, 0), ("RS 99", B.rs >= 99, 0), ("$125M+ a day", B.dv >= 125, 0), ("$175M+ a day", B.dv >= 175, 0),
                ("checklist 6 of 6", B.pts == 6, 0), ("checklist 5+ of 6", B.pts >= 5, 0), ("checklist 3 or less", B.pts <= 3, 0),
                ("top 20 by close ÷ 40-day average", B.m40 <= 20, 0),
                ("low tested a gap zone", B.gap == 1, 0), ("low near a gap zone, not in it", B.gap == 2, 0)]
        if title == "Any market":
            rows += [(f"market: {s}", B.mkt == i, 1) for i, s in enumerate(segs)] + [("QQQ above its 200-day", B.q200 == 1, 1)]
        for name, on, mk in rows:
            if on.sum() < 30:
                continue
            c = check(B, on, bool(mk))
            star = "*" if not c["band"][0] <= c["edge"] <= c["band"][1] else ""
            print(f"| {name} | {c['n']:,} | {c['r']:+.2f} | {c['rest']:+.2f} | {c['edge']:+.2f}{star} | {c['band'][0]:+.2f} / {c['band'][1]:+.2f} | "
                  f"{c['h'][0]:+.2f} / {c['h'][1]:+.2f} | {c['years'][0]}/{c['years'][1]} | {c['drop'][0]:+.2f} / {c['drop'][1]:+.2f} | {c['rest3']:+.2f} |")
        print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
