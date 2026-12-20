"""momentum_rank_cuts.py — cuts on the STOCKBEE-MOMRANK trade table (research only).

Reads OUT/momrank_trades.pkl written by scripts/analyze_momentum_rank.py and prints the tables in
knowledge/stockbee-momentum-rank-2026-12.md: overlap lists (RS ∩ momentum rank, each alone), the
momentum ratio as a cut INSIDE Top 20 RS (binned), month concentration, stop-width bins and the
>= 0.1 ATR check run, exit mix and holds, the handoff's two triage flags, and by-year rows.

All rows: any U&R entry, EMA9 and EMA21 rising, stop <= 1 ATR, exit close < SMA50, one trade per
(stock, day) (analyze_momentum_rank.uar_trades). Market "both" = my_up AND up_or_ftd.

Rerun:  python3 scripts/analyze_momentum_rank_cuts.py --trades knowledge/stockbee/momrank_trades.pkl
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_momentum_rank import (BUYOUT_MAX_RANGE5, BUYOUT_MIN_MOM20, SPIKE_MIN_RATIO, SPIKE_MIN_RET,  # noqa: E402
                                   ev, fmt, uar_trades)

STOP_BINS = (0, 0.05, 0.1, 0.25, 0.5, 1.0)
MIN_STOP_CHECK_ATR = 0.1


def show(lab, d, col="r_s50"):
    e = ev(d[col].to_numpy(), d["year"].to_numpy())
    print(fmt(lab, e))
    return e


def section(t):
    print(f"\n== {t}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--trades", type=Path, required=True)
    args = ap.parse_args(argv)
    T = pd.read_pickle(args.trades)
    U = uar_trades(T)
    for mk in ("all", "both"):
        D = U if mk == "all" else U[U["t_both"]]
        section(f"Overlap: RS and momentum rank together or alone (market {mk})")
        rs = D["in_rs20"]
        for k in ("sb40_20", "sb40_30", "sb120_20", "sb30_20", "sbshort_20"):
            sb = D[f"in_{k}"]
            show(f"rs20 AND {k}", D[rs & sb]); show(f"rs20, not {k}", D[rs & ~sb]); show(f"{k}, not rs20", D[sb & ~rs])
        show("rs20 OR sb40_20", D[rs | D["in_sb40_20"]]); show("rs20 (reference)", D[rs])
        section(f"Momentum ratio as a cut inside Top 20 RS (market {mk}): rank of C/SMA_n among pre")
        R = D[rs]
        for n in (40, 120, 10):
            col = f"rank_sb{n}"
            for lo, hi in ((1, 20), (21, 50), (51, 100), (101, 200), (201, 10_000)):
                show(f"rs20, C/SMA{n} rank {lo}-{hi}", R[(R[col] >= lo) & (R[col] <= hi)])
        for n in (40, 120):
            col = f"ma{n}"
            q = R[col].quantile([0, .2, .4, .6, .8, 1]).to_numpy()
            for a, b in zip(q[:-1], q[1:]):
                show(f"rs20, C/SMA{n} {a:.3f}-{b:.3f}", R[(R[col] >= a) & (R[col] <= b)])
    section("Equal-size lists by market (n names a day ranked after the gate)")
    for k in ("g_rs10", "g_sb40_10", "g_sb120_10", "g_rs20", "g_sb40_20", "g_sb120_20"):
        for mk in ("my_up", "up_or_ftd", "both"):
            show(f"{k} [{mk}]", U[U[f"in_{k}"] & U[f"t_{mk}"]])
        show(f"{k} [neither up nor ftd]", U[U[f"in_{k}"] & ~U["t_up_or_ftd"]])
    section("By year, any market (R/trade)")
    for k in ("base", "rs20", "g_rs10", "sb40_20", "sb120_10", "g_sb40_10", "g_sb120_10", "sb10_20", "rand20"):
        d = U[U[f"in_{k}"]]
        y = d.groupby("year")["r_s50"].agg(["mean", "size"])
        print(f"{k:12s} " + " ".join(f"{int(i)}:{r['mean']:+.2f}({int(r['size'])})" for i, r in y.iterrows()))
    section("Month concentration (any market): share of total R from the best 5 months")
    for k in ("rs20", "sb40_20", "sb120_10", "g_rs10", "g_sb120_10"):
        d = U[U[f"in_{k}"]]
        m = d.groupby(d["date"].dt.to_period("M"))["r_s50"].sum().sort_values(ascending=False)
        print(f"{k:12s} total {m.sum():8.0f}R  best5 {m.iloc[:5].sum():7.0f}R ({m.iloc[:5].sum() / m.sum() * 100:.0f}%)  "
              f"months {len(m)}  positive {int((m > 0).sum())}  best {', '.join(str(p) for p in m.index[:5])}")
    section("Stock concentration (any market): 5 best symbols' share of total R, R/trade without them")
    for k in ("rs20", "sb40_20", "sb120_10", "sbpure120_20", "rspure_20", "g_rs10", "g_sb120_10"):
        d = U[U[f"in_{k}"]]
        g = d.groupby("sym")["r_s50"].sum().sort_values(ascending=False)
        rest = d[~d["sym"].isin(g.index[:5])]
        print(f"{k:12s} total {g.sum():7.0f}R top5 {g.iloc[:5].sum() / g.sum() * 100:4.0f}% [{', '.join(g.index[:5])}] "
              f"without: n {len(rest)} {rest['r_s50'].mean():+.2f}R")
    section("Stop width (any market), sb40_20 and rs20")
    for k in ("sb40_20", "rs20", "sb120_10"):
        d = U[U[f"in_{k}"]]
        for a, b in zip(STOP_BINS, STOP_BINS[1:]):
            show(f"{k} stop {a}-{b} ATR", d[(d["stop_atr"] > a) & (d["stop_atr"] <= b)])
        show(f"{k} CHECK stop >= {MIN_STOP_CHECK_ATR} ATR", d[d["stop_atr"] >= MIN_STOP_CHECK_ATR])
        print(f"   median stop {d['stop_atr'].median():.2f} ATR / {d['stop_pct'].median():.2f}% of price")
    section("Exit mix and holds (any market, close < SMA50 exit)")
    for k in ("sb40_20", "rs20", "sb120_10"):
        d = U[U[f"in_{k}"]]
        for why, g in d.groupby("why_s50"):
            print(f"{k:10s} {why:9s} share {len(g) / len(d) * 100:5.1f}%  avg R {g['r_s50'].mean():+6.2f}  "
                  f"median hold {g['hold_s50'].median():4.0f}")
        big = d[d["r_s50"] >= 10]
        print(f"{k:10s} 10R+ trades {len(big)}: median hold {big['hold_s50'].median():.0f} sessions, "
              f"median move {big['move_atr'].median():.1f} ATR")
    section("The handoff's triage flags inside the momentum lists (any market)")
    U = U.assign(buyout=(U["ma20"] >= BUYOUT_MIN_MOM20) & (U["range5"] < BUYOUT_MAX_RANGE5),
                 spike=((U["mr10"] / U["ma10"]) >= SPIKE_MIN_RATIO) & (U["ret1"] >= SPIKE_MIN_RET))
    for k in ("sb10_20", "sb20_20", "sbshort_20", "sb40_20"):
        d = U[U[f"in_{k}"]]
        print(f"{k:10s} buyout-pin flagged {int(d['buyout'].sum())} of {len(d)}; spike flagged {int(d['spike'].sum())}")
        if d["buyout"].sum():
            show(f"{k} buyout flag", d[d["buyout"]]); print("   e.g.", ", ".join(f"{s} {t.date()}" for s, t in d.loc[d['buyout'], ['sym', 'date']].head(8).to_numpy()))
        if d["spike"].sum():
            show(f"{k} spike flag", d[d["spike"]])
    # one-day-spike share among all list days: spike_ratio_10 >= 1.25 on the list day (not only spike-day trades)
    sp = U["mr10"] / U["ma10"]
    for k in ("sb10_20", "sbraw10_20"):
        d = U[U[f"in_{k}"]]
        print(f"{k}: trades with C/C10 over C/AVGC10 >= {SPIKE_MIN_RATIO}: {int((sp[d.index] >= SPIKE_MIN_RATIO).sum())} of {len(d)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
