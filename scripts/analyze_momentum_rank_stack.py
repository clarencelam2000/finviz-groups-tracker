"""momentum_rank_stack.py — Top 20 RS stacked with Stockbee's C/SMA40 rank (research only, STOCKBEE-MOMRANK).

The cut that came out of momentum_rank_cuts.py: inside Top 20 RS, names that are ALSO among the 20
highest C / SMA40 (close over its 40-day simple average, ranked inside the same pre-filter) did far
better than the rest of the list. This script checks it the way the working agreement asks: size
curve, neighbouring horizons, by year / month / market, stop >= 0.1 ATR, one position per stock,
a one-session-old ranking, the round-3 checklist items it may overlap with (RS >= 98, $ volume, ADR,
stop % of price, extension above the 21EMA), the 21EMA exit, and the biggest winners.

Rerun:  python3 scripts/analyze_momentum_rank_stack.py --trades knowledge/stockbee/momrank_trades.pkl --bars-cache /tmp/bars10y
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_momentum_rank import ev, fmt, uar_trades  # noqa: E402

STACK_N = 20      # C/SMA40 rank cutoff (inside the pre-filter) for the stack
HORIZON = 40


def show(lab, d, col="r_s50"):
    e = ev(d[col].to_numpy(), d["year"].to_numpy())
    tail = d[d[col] >= 10]
    # working agreement rule 7: report where the tail came from (how many trades, dates and stocks)
    print(fmt(lab, e) + (f" tail_n {len(tail)} tail_dates {tail['date'].nunique()} tail_syms {tail['sym'].nunique()}"
                         if e.get("n") else ""))
    return e


def positions(d: pd.DataFrame) -> pd.DataFrame:
    """One open position per stock (r4lib convention): skip an entry while the last kept one is open."""
    d = d.sort_values(["sym", "j"]); keep = []; last = {}
    for i, s, j, h in zip(d.index, d["sym"].to_numpy(), d["j"].to_numpy(), d["hold_s50"].to_numpy()):
        if j > last.get(s, -1):
            keep.append(i); last[s] = j + h
    return d.loc[keep]


def tape(cache: Path) -> pd.DataFrame:
    """SPY / QQQ tape facts per session, read at the PRIOR close (indexed by the entry day)."""
    from analyze_radar_tails import ohlc_from_chart
    from theme_radar import fetch_one
    cols = {}
    for s in ("SPY", "QQQ"):
        c = ohlc_from_chart(fetch_one(s, rng="10y", cache_dir=cache) or {})["close"]
        e21, s50, s200 = c.ewm(span=21, adjust=False).mean(), c.rolling(50).mean(), c.rolling(200).mean()
        cols[f"{s}>e21"] = c > e21
        cols[f"{s}>s50"] = c > s50
        cols[f"{s}>s200"] = c > s200
        # stage 2 (Weinstein-style, on the index): above a rising 200-day; stage 4: below a falling one
        cols[f"{s} stage2"] = (c > s200) & (s200 > s200.shift(20))
        cols[f"{s} stage4"] = (c < s200) & (s200 < s200.shift(20))
        dd = c / c.rolling(60).max() - 1
        cols[f"{s} rebound"] = (dd.rolling(60).min() <= -0.10) & (c > e21)   # within 60 sessions of a 10%+ drop, back over the 21EMA
    return pd.DataFrame(cols).shift(1)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--trades", type=Path, required=True)
    ap.add_argument("--bars-cache", type=Path, default=Path("/tmp/bars10y"), help="for the SPY / QQQ tape table")
    args = ap.parse_args(argv)
    U = uar_trades(pd.read_pickle(args.trades))
    rs = U["in_rs20"]
    stack = rs & (U[f"rank_sb{HORIZON}"] <= STACK_N)
    print(f"stack trades {int(stack.sum())}, rs20 trades {int(rs.sum())}; stack names a day (median over list days): "
          f"{U[stack].groupby('date')['sym'].nunique().median():.0f}")
    print("\n== Size curve inside Top 20 RS: C/SMA40 rank <= k (any market / both)")
    for k in (5, 10, 15, 20, 25, 30, 40, 50, 100):
        m = rs & (U["rank_sb40"] <= k)
        show(f"rs20 & C/SMA40 rank <= {k}", U[m]); show("   [both]", U[m & U["t_both"]])
    print("\n== Neighbouring horizons inside Top 20 RS (rank <= 20)")
    for n in (10, 20, 30, 40, 60, 120):
        m = rs & (U[f"rank_sb{n}"] <= 20)
        show(f"rs20 & C/SMA{n} top 20", U[m]); show("   rest of rs20", U[rs & ~(U[f'rank_sb{n}'] <= 20)])
    print("\n== Markets")
    for mk in ("my_up", "up_or_ftd", "both"):
        show(f"stack [{mk}]", U[stack & U[f"t_{mk}"]]); show(f"rs20 [{mk}]", U[rs & U[f"t_{mk}"]])
    show("stack [neither up nor ftd]", U[stack & ~U["t_up_or_ftd"]]); show("rs20 [neither]", U[rs & ~U["t_up_or_ftd"]])
    print("\n== Tape (owner question pattern 5): SPY / QQQ at the prior close, on and off")
    tp = tape(args.bars_cache).reindex(U["date"].to_numpy())
    for k in tp.columns:
        on = tp[k].fillna(False).to_numpy(bool)
        for lab, m in (("stack", stack), ("rest", rs & ~stack)):
            show(f"{lab} [{k}]", U[m & on]); show(f"{lab} [not {k}]", U[m & ~on])
    print("\n== By year (stack vs rest of rs20, R/trade (n))")
    for lab, m in (("stack", stack), ("rest", rs & ~stack)):
        y = U[m].groupby("year")["r_s50"].agg(["mean", "size"])
        print(f"{lab:6s} " + " ".join(f"{int(i)}:{r['mean']:+.2f}({int(r['size'])})" for i, r in y.iterrows()))
    print("\n== Month concentration")
    for lab, m in (("stack", stack), ("rest", rs & ~stack), ("rs20", rs)):
        g = U[m].groupby(U.loc[m, "date"].dt.to_period("M"))["r_s50"].sum().sort_values(ascending=False)
        print(f"{lab:6s} total {g.sum():7.0f}R best5 {g.iloc[:5].sum():6.0f}R ({g.iloc[:5].sum() / g.sum() * 100:.0f}%) "
              f"months {len(g)} positive {int((g > 0).sum())}; without best 5: "
              f"{(g.sum() - g.iloc[:5].sum()) / max(1, m.sum() - U[m & U['date'].dt.to_period('M').isin(g.index[:5])].shape[0]):+.2f}R/trade")
    print("\n== Stock concentration: share of total R from the 5 best symbols, and R/trade without them")
    for lab, m in (("stack", stack), ("rest", rs & ~stack), ("rs20", rs)):
        g = U[m].groupby("sym")["r_s50"].sum().sort_values(ascending=False)
        top5 = list(g.index[:5]); d = U[m & ~U["sym"].isin(top5)]
        print(f"{lab:6s} total {g.sum():7.0f}R top5 {g.iloc[:5].sum():6.0f}R ({g.iloc[:5].sum() / g.sum() * 100:.0f}%) "
              f"[{', '.join(f'{s} {g[s]:.0f}' for s in top5)}]; without them n {len(d)} {d['r_s50'].mean():+.2f}R/trade")
    print("\n== Best symbols by year (stack / rest), to explain the years")
    for lab, m in (("stack", stack), ("rest", rs & ~stack)):
        for y, gg in U[m].groupby("year"):
            g = gg.groupby("sym")["r_s50"].sum().sort_values(ascending=False)
            print(f"{lab:6s} {y}: n {len(gg)} {gg['r_s50'].mean():+.2f}R; best {', '.join(f'{s} {g[s]:+.0f}' for s in g.index[:3])}")
    print("\n== Checks")
    show("stack, stop >= 0.1 ATR", U[stack & (U["stop_atr"] >= 0.1)])
    show("rest of rs20, stop >= 0.1 ATR", U[rs & ~stack & (U["stop_atr"] >= 0.1)])
    show("stack, one position per stock", positions(U[stack])); show("rs20, one position per stock", positions(U[rs]))
    show("rest of rs20, one position per stock", positions(U[rs & ~stack]))
    show("stack, exit close < 21EMA", U[stack], col="r_e21"); show("rs20, exit close < 21EMA", U[rs], col="r_e21")
    lag = U["in_base"] & (U["rank_rs_lag1"] <= 20)
    show("lag1: rs20 (yesterday) & C/SMA40 top20 (yesterday)", U[lag & (U["rank_sb40_lag1"] <= 20)])
    show("lag1: rest", U[lag & ~(U["rank_sb40_lag1"] <= 20)])
    # mixed: Top RS from the session before (how Picks reads the radar), M40 rank at the prior close
    show("mixed: rs20 (yesterday) & C/SMA40 top20 (today)", U[lag & (U["rank_sb40"] <= 20)])
    show("mixed: rest", U[lag & ~(U["rank_sb40"] <= 20)])
    print("\n== Against the round-3 checklist items (inside Top 20 RS): with the stack vs without")
    items = {"rs98": U["rs"] >= 98, "dvol175": U["dv"] >= 175, "adr3": U["adr"] >= 3, "stop1pct": U["stop_pct"] >= 1,
             "ext21_045": U["ext21_atr"] >= 0.45}
    for k, it in items.items():
        show(f"{k} & stack", U[rs & it & stack]); show(f"{k} & not stack", U[rs & it & ~stack])
    pts = sum(v.astype(int) for v in items.values())
    print("  points (5 of the 6 round-3 items; 'fresh' not rebuilt here)")
    for p in range(6):
        show(f"  pts {p} & stack", U[rs & (pts == p) & stack]); show(f"  pts {p} & not stack", U[rs & (pts == p) & ~stack])
    print("  stack share of trades with ext21 >= 0.45 ATR:",
          f"{(U[stack]['ext21_atr'] >= 0.45).mean() * 100:.0f}% vs rest {(U[rs & ~stack]['ext21_atr'] >= 0.45).mean() * 100:.0f}%")
    print("  median facts stack / rest: " + ", ".join(
        f"{c} {U[stack][c].median():.2f}/{U[rs & ~stack][c].median():.2f}"
        for c in ("rs", "ma40", "ma120", "ext21_atr", "ext50_atr", "adr", "dv", "stop_atr", "stop_pct")))
    print("\n== Biggest stack winners")
    top = U[stack].sort_values("r_s50", ascending=False).head(15)
    for _, r in top.iterrows():
        print(f"  {r['sym']:6s} {r['date'].date()} {r['setup']:9s} R {r['r_s50']:+6.1f} move {r['move_atr']:5.1f} ATR "
              f"stop {r['stop_atr']:.2f} ATR hold {r['hold_s50']} C/SMA40 {r['ma40']:.2f} RS {r['rs']:.0f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
