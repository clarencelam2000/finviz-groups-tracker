"""analyze_uar21_pullback.py — which plain reading of a pullback is behind "21EMA U&R with the 9EMA falling" (U&R-21-BENT, 2026-12-23).

Research only. The entries × exits study found a 21EMA undercut and rally made +1.07R with the 9EMA lower than 5
sessions ago and +0.04R with it higher, but a 10-session slope flipped it. A reading that turns on the number of
sessions is not one to show. This tests plainer ones, all known at the PRIOR close, on the same trades:
  under9    closes in a row under the 9EMA before the entry day (0 = still above it: the dip came in one day). Also
            the sessions in a row the 9EMA has fallen: an EMA falls exactly when the close is under it.
  depth     ATRs from the highest high of the last 20 sessions down to the prior close
  gap921    9EMA minus 21EMA, in ATR (how far the averages have closed up)
  since_hi  sessions since that 20-session high
Trades: uar_e21 (and uar_pdl as the contrast), list `now`, 21EMA rising, stop <= 1 ATR, exits as in
analyze_entries_exits.py. Every reading is scored in bins (a dose curve), split at each threshold, by year and list size.

Rerun (inputs from analyze_entries_exits.py fetch / build; ~1 min):
    python3 scripts/analyze_uar21_pullback.py --cache /tmp/bars10y --out /tmp/ee --md knowledge/entries_exits/uar21_pullback.md
NOTE: `noise_line` compares raw gaps across cuts of very different sizes, so its share is too high. The corrected test is in
analyze_reclaim_watch.py (RECLAIM-WATCH, same day); this one is kept so the published table can be rebuilt.
Check figure: uar_e21, 9EMA lower than 5 sessions ago, 2022-26 = +1.07R.
Study: knowledge/entries-exits-study-2026-12.md § 21EMA pullbacks.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_entries_exits import MAIN_FROM, ema, streak  # noqa: E402
from entries_exits_report import month_edge, table  # noqa: E402

NOISE_RUNS, MIN_SIDE = 400, 200                 # shuffles; cuts with fewer main trades on a side are left out
HIGH_BARS = 20                                   # window for depth / since_hi
FEATS = {                                        # reading -> bin edges (lo < x <= hi)
    "under9": [-1, 0, 1, 2, 3, 5, 99],
    "depth": [-9, 1, 2, 3, 4, 6, 99], "gap921": [-99, 0, .25, .5, 1, 1.5, 99], "since_hi": [-1, 2, 4, 7, 11, 20],
}
CUTS = {"under9": (1, 2, 3), "depth": (2, 3, 4), "gap921": (.25, .5, 1), "since_hi": (3, 5, 8)}
LOW_IS_DEEP = {"gap921"}                         # a small gap is the deeper pullback


def readings(h, c, atr) -> pd.DataFrame:
    """PURE. Every reading at each bar's close (the study reads the bar before the entry)."""
    h, c, atr = (np.asarray(x, float) for x in (h, c, atr))
    e9, e21 = ema(c, 9), ema(c, 21)
    top = pd.Series(h).rolling(HIGH_BARS, min_periods=HIGH_BARS)
    with np.errstate(invalid="ignore", divide="ignore"):
        return pd.DataFrame({
            "under9": streak(c < e9),
            "depth": (top.max().to_numpy() - c) / atr, "gap921": (e9 - e21) / atr,
            "since_hi": top.apply(lambda x: len(x) - 1 - np.argmax(x), raw=True).to_numpy()})


def load(trades: Path, cache: Path, frames: dict) -> pd.DataFrame:
    T = pd.read_pickle(trades)
    T = T[T.setup.isin(["uar_e21", "uar_pdl"]) & T.now & T.e21_up & (T.stop_atr <= 1)].copy()
    return with_readings(T, cache, frames)


def with_readings(T: pd.DataFrame, cache: Path, frames: dict) -> pd.DataFrame:
    """The trades plus each reading at the bar before the entry (`frames` caches the bars between calls)."""
    from analyze_radar_stages import load_bars
    from analyze_radar_tails import ohlc_from_chart
    from analyze_entries_exits import fetch_one
    if not frames:
        ix = ohlc_from_chart(fetch_one("SPY", rng="10y", cache_dir=cache)).index
        frames["ix"], frames["sym"], frames["bars"] = ix, {}, load_bars
    miss = sorted(set(T.sym) - set(frames["sym"]))
    if miss:
        F = frames["bars"](cache, miss, "10y")
        for s in miss:
            frames["sym"][s] = {k: F[k][s].reindex(frames["ix"]).ffill().to_numpy() for k in ("high", "close")}
    out = []
    for s, d in T.groupby("sym"):
        f, p = frames["sym"][s], d.j.to_numpy() - 1
        first = int(np.argmax(np.isfinite(f["close"])))
        # ATR differs bar to bar; the trade row already carries the prior bar's, so read depth and gap in $ and divide by it
        R = readings(f["high"][first:], f["close"][first:], np.ones(len(f["close"]) - first)).iloc[p - first].set_index(d.index)
        R[["depth", "gap921"]] = R[["depth", "gap921"]].div(d.atr, axis=0)
        out.append(R)
    return T.join(pd.concat(out))


def split(T: pd.DataFrame, f: str, cut: float) -> tuple[pd.Series, pd.Series]:
    deep = T[f] <= cut if f in LOW_IS_DEEP else T[f] >= cut
    return deep, ~deep & T[f].notna()


def diff_rows(T: pd.DataFrame, ex: str) -> list[str]:
    """Deeper minus shallower at every cut: main, before, resampled months, years better."""
    out = []
    for u in ("uar_e21", "uar_pdl"):
        d = T[T.setup == u]
        pairs = [("9EMA vs 5 sessions ago (first study)", ~d.e9_up, d.e9_up)]
        pairs += [(f"{f} {'<=' if f in LOW_IS_DEEP else '>='} {c}", *split(d, f, c)) for f, cs in CUTS.items() for c in cs]
        for name, a, b in pairs:
            cells = []
            for yr in (d.year >= MAIN_FROM, d.year < MAIN_FROM):
                x, y = d[a & yr], d[b & yr]
                lo, hi = month_edge(x, y, f"r_{ex}")
                cells += [f"{x[f'r_{ex}'].mean():+.2f} ({len(x):,})", f"{y[f'r_{ex}'].mean():+.2f} ({len(y):,})", f"{lo:+.2f} to {hi:+.2f}"]
            ya, yb = (d[m].groupby("year")[f"r_{ex}"].mean() for m in (a, b))
            both = ya.index.intersection(yb.index)
            out.append(f"| {u} | {name} | " + " | ".join(cells) + f" | {(ya[both] > yb[both]).sum()}/{len(both)} |")
    return out


def noise_line(d: pd.DataFrame, col: str, runs=NOISE_RUNS, seed=11) -> tuple[float, float]:
    """PURE. The readings are dealt out at random among the same year's trades; each run keeps its best cut, scored by
    the worse of its two periods (as we would pick it). Returns (95th percentile, share of runs at or above under9 >= 1)."""
    r, main_, rng = d[col].to_numpy(), (d.year >= MAIN_FROM).to_numpy(), np.random.default_rng(seed)
    deep = np.array([split(d, f, c)[0].to_numpy() for f, cs in CUTS.items() for c in cs])
    deep = deep[[min((x & y).sum(), (~x & y).sum()) >= MIN_SIDE for x in deep for y in (main_,)]]
    groups = [np.nonzero((d.year == y).to_numpy())[0] for y in d.year.unique()]

    def gaps(m):
        return min(r[m & y].mean() - r[~m & y].mean() for y in (main_, ~main_))
    real, best = gaps((d.under9 >= 1).to_numpy()), []
    for _ in range(runs):
        ix = np.arange(len(d))
        for g in groups:
            ix[g] = rng.permutation(g)
        best.append(max(gaps(m[ix]) for m in deep))
    return float(np.percentile(best, 95)), float((np.array(best) >= real).mean())


def closer(T: pd.DataFrame) -> list[str]:
    """The plain reading by exit: payoff shape, biggest trades out, year by year, subsets, noise."""
    U = T[T.setup == "uar_e21"]
    a, n = U.under9 >= 1, pd.Series(True, index=U.index)
    subs = [("all", n), ("5-6 checks", U.checks >= 5), ("<= 4 checks", U.checks <= 4), ("market up", U.m_both), ("market not up", ~U.m_both),
            ("stop >= 0.1 ATR", U.stop_atr >= .1), ("9EMA higher than 10 sessions ago", U.e9_s10 > 0), ("9EMA lower than 10 sessions ago", U.e9_s10 <= 0)]
    out: list[str] = []
    for ex, lab in (("s50a", "50-day close exit"), ("eng_no2c", "the app's exit rules")):
        rows = [(f"{s}: {w}", m & k, ex) for s, m in subs for w, k in (("closed under the 9EMA first", a), ("came straight from above it", ~a))]
        out += table(f"21EMA U&R after a close under the 9EMA, or straight from above it ({lab})", U, rows, "Trades")
        col = f"r_{ex}"
        out += ["", f"### Without the biggest trades ({lab}, R/trade: closed under first vs straight)", "", "| Period | All | Minus top 1 each | Minus top 3 each | Minus top 5 each |", "|---|---|---|---|---|"]
        for per, y in (("main", U.year >= MAIN_FROM), ("before", U.year < MAIN_FROM)):
            x, z = (np.sort(U.loc[k & y, col].to_numpy()) for k in (a, ~a))
            out.append(f"| {per} | " + " | ".join(f"{x[:len(x) - q].mean():+.2f} vs {z[:len(z) - q].mean():+.2f}" for q in (0, 1, 3, 5)) + " |")
        p95, share = noise_line(U, col)
        out += ["", f"Noise ({lab}): the best of all cuts on shuffled readings reaches {p95:+.2f}R in its worse period at the 95th percentile; "
                f"{share * 100:.0f}% of runs match or beat this reading. (Too harsh: see the corrected test in reclaim_watch.md.)"]
        g = U.groupby(["year", a])[col].agg(["mean", "count"]).unstack()
        out += ["", "| Year | Closed under first | Straight |", "|---|---|---|"]
        out += [f"| {y} | {v[('mean', True)]:+.2f} ({v[('count', True)]:.0f}) | {v[('mean', False)]:+.2f} ({v[('count', False)]:.0f}) |" for y, v in g.iterrows()]
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True, help="folder with trades.pkl, or topN folders each holding one")
    ap.add_argument("--md", type=Path)
    a = ap.parse_args(argv)
    frames: dict = {}
    main_dir = a.out if (a.out / "trades.pkl").exists() else a.out / "top30"
    T = load(main_dir / "trades.pkl", a.cache, frames)
    chk = T[(T.setup == "uar_e21") & ~T.e9_up & (T.year >= MAIN_FROM)]
    out = [f"Data {T.date.min():%Y-%m-%d} to {T.date.max():%Y-%m-%d}. Main = {MAIN_FROM} on.",
           f"Check figure: uar_e21, 9EMA lower than 5 sessions ago, main = {chk.r_s50a.mean():+.2f}R on {len(chk):,}."]
    out += closer(T)
    for ex, lab in (("s50a", "50-day close exit"), ("eng_no2c", "the app's exit rules")):
        rows = [(f"{u}, {f} {lo} to {hi}", (T.setup == u) & (T[f] > lo) & (T[f] <= hi), ex)
                for u in ("uar_e21", "uar_pdl") for f, b in FEATS.items() for lo, hi in zip(b, b[1:])]
        out += table(f"Dose curves, {lab}", T, rows, "Entry")
        out += ["", f"### Deeper minus shallower, {lab}", "",
                "| U&R | Cut | Deeper, main | Shallower, main | 5-95% of the gap | Deeper, before | Shallower, before | 5-95% | Years deeper won |",
                "|---|---|---|---|---|---|---|---|---|", *diff_rows(T, ex)]
    sizes = {n: a.out / f"top{n}" / "trades.pkl" for n in (10, 20, 30, 50)}
    if all(p.exists() for p in sizes.values()):
        cells: dict = {}
        for n, p in sizes.items():
            Z = T if n == 30 else load(p, a.cache, frames)
            Z = Z[Z.setup == "uar_e21"]
            for f, cs in CUTS.items():
                for c in cs:
                    d, s = split(Z, f, c)
                    m = Z.year >= MAIN_FROM
                    cells.setdefault(f"{f} {'<=' if f in LOW_IS_DEEP else '>='} {c}", []).append(
                        " / ".join(f"{Z.r_s50a[d & y].mean() - Z.r_s50a[s & y].mean():+.2f}" for y in (m, ~m)))
        out += ["", "### 21EMA U&R by list size: deeper minus shallower, main / before (50-day close exit)", "",
                "| Cut | " + " | ".join(f"Top {n}" for n in sizes) + " |", "|---|" + "---|" * len(sizes)]
        out += [f"| {k} | " + " | ".join(v) + " |" for k, v in cells.items()]
    text = "\n".join(out) + "\n"
    if a.md:
        a.md.write_text(text)
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
