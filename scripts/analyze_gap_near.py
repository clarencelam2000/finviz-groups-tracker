#!/usr/bin/env python3
"""analyze_gap_near.py — "the low stopped just above an unfilled up gap": neighbours, lists, entries (GAP-NEAR-CARD).

Research only. Takes the near-a-gap result (knowledge/buried-findings-2026-12.md) through the checks it had not had:
the 0.25 ATR distance moved, distance bands, Top 10/20/30/50 lists, 21EMA exit, each undercut line, wider stops,
other market definitions, and whether the state still says something when it is read the evening before.

Rows: scripts/lab_trades.py's U&R trades (same list, base rule, fills, exits), plus, on the same list rule read at p = j-1:
  next    U&R on day j, bought at the OPEN of j+1, stop = low of day j (skipped if the open is at or under it or > 1 ATR over)
  pdh     day j trades over day p's high: bought there (or at the open), stop = day p's low, stop <= 1 ATR
States: `k<w>` = gap_kind on the entry bar with the near distance set to w ATR; `kp` = gap_kind of bar p (the chip the
evening before the entry), 0.25 ATR. `dist` = ATRs from the low down to the nearest open up-gap top under it.

Rerun (repo root; bars: `python3 scripts/breadth_bars.py` cache of {SYM}.csv.gz; ~2 min on 4 cores):
  python3 scripts/analyze_gap_near.py --bars-cache <CACHE> > knowledge/gap-near-checks.md
Check figure: first row, U&R Top 30 any market, near at 0.25 ATR: 1,514 trades, -0.08R vs +0.45R on bars to 2026-12-22 (the committed
lab_trades.json, built on Yahoo bars of another day, gives 1,413 trades at -0.01R vs +0.54R).
Limits: today's members only; the state was picked on these same years; daily bars can't order a pdh entry and its stop
(the worse case is taken).
"""
from __future__ import annotations

import argparse
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_buried_findings as cb  # noqa: E402
import drendel_gaps as dg  # noqa: E402
import eval_harness as eh  # noqa: E402
import lab_trades as lt  # noqa: E402
from theme_radar import load_baskets  # noqa: E402

START = "2016-12-20"     # as the committed lab_trades.json
LAB_CUT = "2026-06-18"    # lab_trades.json `cut`
WIDTHS = (0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5)
NEAR = 2                 # lab_trades.GAPS index
KEEP = ["sym", "j", "su", "rk1", "sta", "mkt", "q200", "r", "r21", "hold", "why", "best", "mv"]


def dist_above(gaps: list[dict], l, c, atr_p: float, j: int) -> float:
    """PURE. ATRs from bar j's low down to the nearest up-gap top under it (gap open at the prior close); nan if none."""
    d = [l[j] - min([g["top0"]] + [c[k] for k in g["shrinks"] if k < j]) for g in gaps
         if g["dir"] == "up" and g["i"] < j and (g["filled"] is None or g["filled"] >= j)
         and j <= g["i"] + dg.GAP_LOOKBACK_SESSIONS]
    d = [x for x in d if x > 0]
    return min(d) / atr_p if d else np.nan


def kind_at(gaps, h, l, c, atr_p, j, w=dg.GAP_NEAR_ATR) -> int:
    old, dg.GAP_NEAR_ATR = dg.GAP_NEAR_ATR, w
    try:
        return lt.gap_kind(gaps, h, l, c, atr_p, j)[0]
    finally:
        dg.GAP_NEAR_ATR = old


def one(ci: int) -> tuple[list, list]:
    G = lt.G
    if not G["inlist"][:, ci].any():
        return [], []
    o, h, l, c = (G["F"][x][:, ci] for x in ("open", "high", "low", "close"))
    a, e9, e21, s50 = (G[k][:, ci] for k in ("A", "E9", "E21", "S50"))
    f0 = int(np.argmax(np.isfinite(c)))
    gaps = dg.gap_zones(h[f0:], l[f0:], c[f0:], atr=a[f0:])
    K = lambda j, w=0.25: kind_at(gaps, h[f0:], l[f0:], c[f0:], a[j - 1], j - f0, w)  # noqa: E731
    nb50, nb21 = lt.next_below(c, s50), lt.next_below(c, e21)
    n, U, P = len(c), [], []

    def trade(j, en, sp, atr, pdh=False):
        slip = lt.SLIPPAGE_ATR * atr
        return [(lt.exit_trade(j, en, sp, o, l, c, nb, check_entry_day=pdh)[0] - slip - en - slip) / (en + slip - sp)
                for nb in (nb50, nb21)]
    for r in lt.work(ci):
        j = r["j"]
        d = {k: r[k] for k in KEEP}
        d.update({f"k{w}": K(j, w) for w in WIDTHS})
        d["kp"] = K(j - 1)
        d["dist"] = dist_above(gaps, l[f0:], c[f0:], a[j - 1], j - f0)
        d["rn"] = np.nan
        # gate as the base rule: stop at most 1 ATR, open above the stop
        if j + 2 < n and 0 < (o[j + 1] - l[j]) / a[j] <= lt.STOP_CAP_ATR:
            d["rn"] = trade(j + 1, o[j + 1], l[j], a[j], True)[0]
        U.append(d)
    mem = G["inlist"][:, ci]
    for j in range(lt.aps.WARMUP, n - 1):
        p = j - 1
        if not mem[p] or not a[p] > 0 or not h[j] > h[p] or not e9[p] > e9[p - 5] or not e21[p] > e21[p - 5]:
            continue
        en, sp = max(o[j], h[p]), l[p]
        if not 0 < (en - sp) / a[p] <= lt.STOP_CAP_ATR:
            continue
        r50, r21 = trade(j, en, sp, a[p], True)
        P.append({"sym": G["cols"][ci], "j": j, "rk1": float(G["f"]["rk1"][p, ci]),
                  "mkt": float(G["mk"]["mkt"][p]), "r": r50, "r21": r21, "kp": K(p)})
    return U, P


def row(name: str, B: pd.DataFrame, on: pd.Series, col="r") -> str:
    B = B.assign(r=B[col])
    c = cb.check(B, on)
    star = "*" if not c["band"][0] <= c["edge"] <= c["band"][1] else ""
    return (f"| {name} | {c['n']:,} | {c['r']:+.2f} | {c['rest']:+.2f} | {c['edge']:+.2f}{star} | {c['band'][0]:+.2f} / {c['band'][1]:+.2f} | "
            f"{c['h'][0]:+.2f} / {c['h'][1]:+.2f} | {c['years'][0]}/{c['years'][1]} | {c['rest3']:+.2f} |")


HEAD = ("| cut | n near | R near | R rest | edge | noise 5th / 95th | halves (edge) | years near did better | rest without its best 3 |\n" + "|---" * 9 + "|")


def report(U: pd.DataFrame, P: pd.DataFrame) -> None:
    near = lambda B, k="k0.25": B[k] == NEAR  # noqa: E731
    T = U[U.rk1 <= 30]
    print("# Near a gap zone, not touched: checks\n\nWritten by `scripts/analyze_gap_near.py`. Edge = R near minus the whole list. `*` = outside the noise band.\n")
    print("## Distance moved (U&R, Top 30, any market, 50SMA exit)\n\n" + HEAD)
    print(row("0.25 ATR (as published)", T, near(T)))
    for w in WIDTHS:
        print(row(f"within {w} ATR", T, near(T, f"k{w}")))
    print("\n## Distance bands: low above the nearest gap top (states test / undercut / inside / lost removed)\n\n| band, ATR | n | R | win % | years + |\n|---|---|---|---|---|")
    F = T[T["k0.5"].isin([0, NEAR])]
    lo = 0.0
    for hi in (0.1, 0.25, 0.5, 1, 2, np.inf):
        d = F[(F.dist > lo) & (F.dist <= hi)]
        e = eh.distribution(d.r, d.year)
        print(f"| {lo}–{hi} | {e['n']:,} | {e['mean']:+.2f} | {e['win'] * 100:.0f} | {e['years_pos']} |")
        lo = hi
    d = F[F.dist.isna()]
    if len(d):
        print(f"| no gap below | {len(d):,} | {d.r.mean():+.2f} | {(d.r > 0).mean() * 100:.0f} | |")
    print("\n## Every state (Top 30, any market)\n\n| state | n | R | win % | avg win / loss | 10R+ % | median | 21EMA exit R |\n" + "|---" * 8 + "|")
    for i, s in list(enumerate(lt.GAPS)) + [(None, "whole list"), (-1, "everything but near")]:
        d = T if i is None else T[~near(T)] if i == -1 else T[T["k0.25"] == i]
        x = d.r.dropna()
        print(f"| {s} | {len(x):,} | {x.mean():+.2f} | {(x > 0).mean() * 100:.0f} | {x[x > 0].mean():+.2f} / {x[x <= 0].mean():+.2f} | {(x >= 10).mean() * 100:.1f} | {x.median():+.2f} | {d.r21.mean():+.2f} |")
    print("\n## Lists, exits, lines, stops, markets\n\n" + HEAD)
    for nn in (10, 20, 50):
        B = U[U.rk1 <= nn]
        print(row(f"Top {nn}", B, near(B)))
    B = U[(U.rk1 > 30) & (U.rk1 <= 50)]
    print(row("ranks 31–50 only", B, near(B)))
    print(row("21EMA exit", T, near(T), "r21"))
    for k, b in lt.SETUPS:
        B = T[(T.su.astype(int) & b) > 0]
        print(row(f"undercut: {k[4:]}", B, near(B)))
    for m in (0.1, 0.25):
        B = T[T.sta >= m]
        print(row(f"stop ≥ {m} ATR", B, near(B)))
    for i, s in enumerate(lt.SEGS):
        B = T[T.mkt == i]
        if near(B).sum() >= 30:
            print(row(f"market: {s}", B, near(B)))
    B = T[T.year != 2020]
    print(row("without 2020", B, near(B)))
    print("\n## Read the evening before (what the Picks chip can say about the next session)\n\n" + HEAD)
    print(row("U&R day near, bought next open", T, near(T), "rn"))
    print(row("chip near last night, U&R today", T, near(T, "kp")))
    B = T[~near(T)]
    print(row("chip near last night, U&R today whose own low is NOT near a gap", B, near(B, "kp")))
    B = T[~near(T, "kp")]
    print(row("own low near a gap, chip NOT near last night", B, near(B)))
    print(row("either one", T, near(T) | near(T, "kp")))
    for nn in (30, 50):
        B = P[P.rk1 <= nn]
        print(row(f"chip near last night, prior-day-high break today, Top {nn}", B, near(B, "kp")))
    B = P[P.rk1 <= 30]
    print(row("same, Top 30, 21EMA exit", B, near(B, "kp"), "r21"))
    cut = lt.G["dates"].index(LAB_CUT) if lt.G else None
    if cut:
        print(row(f"(own low near) entries before {LAB_CUT}, the committed file's span", T[T.j < cut], near(T[T.j < cut])))
        print(row(f"(own low near) entries since {LAB_CUT}", T[T.j >= cut], near(T[T.j >= cut])))
    print("\n## By year (Top 30, any market)\n\n| year | n near | near | rest |\n|---|---|---|---|")
    for y, d in T.groupby("year"):
        print(f"| {y} | {near(d).sum()} | {d.r[near(d)].mean():+.2f} | {d.r[~near(d)].mean():+.2f} |")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bars-cache", type=Path, required=True)
    a = ap.parse_args()
    ind = load_baskets()["industry"]
    rd = lambda s: pd.read_csv(p, index_col="date", parse_dates=True).loc[START:] if (p := a.bars_cache / f"{s}.csv.gz").exists() else None  # noqa: E731
    syms = sorted({lt.yahoo_symbol(t) for b in load_baskets().values() for v in b.values() for t in v})
    B = {s: x for s in syms if (x := rd(s)) is not None and len(x)}
    spy, qqq = rd("SPY"), rd("QQQ")
    F = {k: pd.DataFrame({s: x[k] for s, x in B.items()}).reindex(spy.index) for k in ("open", "high", "low", "close", "volume")}
    lt.LIST_N, lt.LIST_N0 = 50, 0
    lt.build(ind, F, spy, qqq.reindex(spy.index).ffill())
    with Pool(4) as pool:
        res = pool.map(one, range(len(lt.G["cols"])), chunksize=8)
    yr = lambda T: T.assign(year=[int(lt.G["dates"][int(j)][:4]) for j in T["j"]])  # noqa: E731
    U, P = (yr(pd.DataFrame([r for x in res for r in x[i]])) for i in (0, 1))
    print(f"{len(B)}/{len(syms)} symbols, {lt.G['dates'][0]} to {lt.G['dates'][-1]}", file=sys.stderr)
    report(U[U.r.notna()].reset_index(drop=True), P[P.r.notna()].reset_index(drop=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
