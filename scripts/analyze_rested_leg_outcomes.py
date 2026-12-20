"""analyze_rested_leg_outcomes.py — what trading the rested-leg setup would have felt like, trade by trade.

Research only (STOCKBEE-ROBUST, 2026-12-20). Study doc: knowledge/rested-leg-robustness-2026-12.md § Outcomes.

Owner ask (2026-12-20): "It's real but streaky ... Say more? Give me all the deets", "which combination or
combinations are we talking about", "which factors seem to boost EV".

For each combination (all Top 20 RS U&R trades; the rested-leg label; + volume dry-up; + QQQ above its
200SMA; and the label with each booster), in trades taken in date order with 1R risk each:
  how often it wins, how big the wins are, how much of the total R the few biggest trades carry, the longest
  run of losers, the deepest fall in summed R from a peak, trades between 10R+ winners, each year's result,
  and the chance that a run of N trades in a row (N = a typical year's count) ends below zero.
Then the boosters: each one's lift inside the label, and the label split by how many robust boosters a
trade has.

Inputs (from the cached bars; nothing is fetched): --triage triage_trades.pkl, --label rl_trades.pkl
(see knowledge/rested-leg-robustness-2026-12.md § Rerun).
Rerun:
    python3 scripts/analyze_rested_leg_outcomes.py --triage knowledge/stockbee/triage_trades.pkl \
        --label knowledge/rested_leg/rl_trades.pkl > knowledge/rested_leg/outcomes_out.txt
Check figure: the "rested leg" row reads n 522, +3.27R.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_momentum_rank_triage as tri  # noqa: E402

SEED = 11
N_PATHS = 5000


def path_stats(d: pd.DataFrame) -> dict:
    """d: trades with `r`, `date`, `year`, `sym`, `hold`; taken in date order, 1R risk each."""
    d = d.sort_values(["date", "sym"])
    r = d["r"].to_numpy(float)
    n = len(r)
    yrs = d["year"].nunique()
    cum = np.cumsum(r)
    peak = np.maximum.accumulate(np.concatenate([[0.0], cum]))[1:]
    dd = float((cum - peak).min()) if n else 0.0
    lose = r <= 0
    streak = best = 0
    for x in lose:
        streak = streak + 1 if x else 0
        best = max(best, streak)
    big = np.flatnonzero(r >= 10)
    gaps = np.diff(big) if len(big) > 1 else np.array([])
    srt = np.sort(r)[::-1]
    tot = r.sum()
    per_year = d.groupby("year")["r"].agg(["size", "mean", "sum"]).round(2)
    # chance that a typical year's worth of trades, drawn at random from the history, sums below zero
    k = max(1, int(round(n / max(1, yrs))))
    rng = np.random.default_rng(SEED)
    sums = r[rng.integers(0, n, size=(N_PATHS, k))].sum(1) if n else np.array([0.0])
    return {
        "n": n, "per_year": round(n / max(1, yrs), 1), "R": round(float(r.mean()), 2), "median": round(float(np.median(r)), 2),
        "win%": round(100 * float((r > 0).mean()), 1), "lose_1R%": round(100 * float((r <= -0.9).mean()), 1),
        "avg_win": round(float(r[r > 0].mean()), 2) if (r > 0).any() else None,
        "avg_loss": round(float(r[r <= 0].mean()), 2) if (r <= 0).any() else None,
        "5R+%": round(100 * float((r >= 5).mean()), 1), "10R+%": round(100 * float((r >= 10).mean()), 1),
        "20R+%": round(100 * float((r >= 20).mean()), 1), "50R+": int((r >= 50).sum()),
        "top5_share%": round(100 * float(srt[:5].sum() / tot), 0) if tot > 0 else None,
        "R_without_top5": round(float(srt[5:].mean()), 2) if n > 5 else None,
        "R_without_top10pct": round(float(srt[max(1, n // 10):].mean()), 2) if n > 10 else None,
        "longest_losing_run": best, "max_drawdown_R": round(dd, 1),
        "trades_between_10R+_median": int(np.median(gaps)) if len(gaps) else None,
        "trades_between_10R+_max": int(gaps.max()) if len(gaps) else None,
        "hold_win_median": int(d.loc[d["r"] > 0, "hold"].median()) if (r > 0).any() else None,
        "hold_loss_median": int(d.loc[d["r"] <= 0, "hold"].median()) if (r <= 0).any() else None,
        "year_size": k, "P(year sum < 0)%": round(100 * float((sums < 0).mean()), 1),
        "P(year sum < 0) median year R": round(float(np.median(sums)), 1),
        "years": {int(y): [int(a), float(b), float(c)] for y, (a, b, c) in per_year.iterrows()},
    }


def show(name: str, s: dict) -> str:
    yrs = "  ".join(f"{y}: {a} tr {b:+.2f}R (sum {c:+.0f})" for y, (a, b, c) in s["years"].items())
    return (f"-- {name}\n"
            f"   n {s['n']} (~{s['per_year']} a year)  {s['R']:+.2f}R/trade  median {s['median']:+.2f}R  win {s['win%']}%  "
            f"lose ~1R {s['lose_1R%']}%  avg win {s['avg_win']}R  avg loss {s['avg_loss']}R\n"
            f"   5R+ {s['5R+%']}%  10R+ {s['10R+%']}%  20R+ {s['20R+%']}%  50R+ trades {s['50R+']}  "
            f"top 5 trades = {s['top5_share%']}% of all R  without top 5 {s['R_without_top5']}R  without top 10% {s['R_without_top10pct']}R\n"
            f"   longest losing run {s['longest_losing_run']}  deepest fall {s['max_drawdown_R']}R  "
            f"trades between 10R+ wins: median {s['trades_between_10R+_median']}, longest {s['trades_between_10R+_max']}  "
            f"hold: winners {s['hold_win_median']} sessions, losers {s['hold_loss_median']}\n"
            f"   a random {s['year_size']}-trade year: below zero {s['P(year sum < 0)%']}% of the time, median sum {s['P(year sum < 0) median year R']}R\n"
            f"   by year: {yrs}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--triage", type=Path, default=Path("knowledge/stockbee/triage_trades.pkl"))
    ap.add_argument("--label", type=Path, default=Path("knowledge/rested_leg/rl_trades.pkl"))
    ap.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    U = tri.uar(pd.read_pickle(a.triage))
    U = U[U["in_rs20"] & U["r_s50"].notna()].assign(r=lambda x: x["r_s50"], hold=lambda x: x["hold_s50"])
    T = pd.read_pickle(a.label)
    L = T[(T["rank_rs"] <= 20) & T["r_s50"].notna()].assign(r=lambda x: x["r_s50"], hold=lambda x: x["hold_s50"])
    dry = L["vdu_add"] <= 0.8
    q200 = L["qqq_s200"] >= 1
    combos = {
        "all Top 20 RS U&R trades (the list today)": U,
        "rested leg (row 111)": L,
        "rested leg + QQQ above its 200SMA": L[q200],
        "rested leg + volume dry-up (row 122)": L[dry],
        "rested leg + dry-up + QQQ above its 200SMA (row 126)": L[dry & q200],
        "rested leg WITHOUT the dry-up": L[~dry],
    }
    out = {}
    print("== 1. What each combination was like, trade by trade (1R risk each, in date order) ==")
    for nm, d in combos.items():
        s = path_stats(d)
        out[nm] = s
        print(show(nm, s))
    # boosters inside the label
    boosters = {
        "volume dry-up (5 ÷ prior 15 sessions <= 0.8)": dry,
        "QQQ above its 200SMA": q200,
        "RS rank <= 10": L["rank_rs"] <= 10,
        "quiet prior day (RVOL <= 0.8)": L["rvol"] <= 0.8,
        "price <= $20": L["price"] <= 20,
        "breadth above the 50SMA >= 70%": L["breadth50"] >= 0.7,
    }
    print("\n== 2. Boosters inside the rested leg (base = the label, +%.2fR, n %d) ==" % (L["r"].mean(), len(L)))
    for nm, m in boosters.items():
        g, h = L[m], L[~m]
        ex = L[~L["sym"].isin(["NIO", "AXTI", "RIOT"])]
        mm = m[ex.index]
        print(f"   {nm:48s} with n {len(g):3d} {g['r'].mean():+.2f}R | without n {len(h):3d} {h['r'].mean():+.2f}R"
              f" | ex NIO/AXTI/RIOT with {ex.loc[mm, 'r'].mean():+.2f}R without {ex.loc[~mm, 'r'].mean():+.2f}R")
    print("\n== 3. The label by how many of the two robust boosters it has (dry-up, QQQ above its 200SMA) ==")
    cnt = dry.astype(int) + q200.astype(int)
    for k in (0, 1, 2):
        g = L[cnt == k]
        s = path_stats(g)
        out[f"boosters={k}"] = s
        print(f"   {k} of 2: n {s['n']:3d} {s['R']:+.2f}R  win {s['win%']}%  10R+ {s['10R+%']}%  without top 5 {s['R_without_top5']}R")
    print("   with RS rank <= 10 as a third:")
    cnt3 = cnt + (L["rank_rs"] <= 10).astype(int)
    for k in (0, 1, 2, 3):
        g = L[cnt3 == k]
        if len(g):
            print(f"   {k} of 3: n {len(g):3d} {g['r'].mean():+.2f}R  win {100 * (g['r'] > 0).mean():.1f}%  10R+ {100 * (g['r'] >= 10).mean():.1f}%")
    if a.json:
        a.json.write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
