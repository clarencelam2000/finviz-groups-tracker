"""analyze_market_link.py — does a stock that moves with SPY make the better undercut? (MARKET-LINK, 2026-12-23)

Follow-up to analyze_feature_split.py, whose one feature past the luck bar was corr60: the correlation of a stock's daily
moves with SPY's over the 60 sessions before the entry. This tries to break it:
  windows 20 / 40 / 60 / 120, QQQ instead of SPY; every year; winners capped at 10R; the move in ATR; biggest trades off;
  what it stands in for (same-day percentile, beta, share of steady stocks); and FRESH trades the reading was not found on:
  21EMA and other U&Rs by stocks off the Top 30, and by stocks ranked 31-50.
Second lead, same trades: the highest RS score in its own industry (yes / no; ties broken by the unrounded score).
Fifths are cut inside each year; `day` = the stock's percentile among that day's trades of the set, so the market's own
state can't produce the gap. Luck = results slid round inside each year (one reading, nothing searched).

Rerun (~40 s): python3 scripts/analyze_market_link.py --cache /tmp/bars10y --out /tmp/ee/top30 --md knowledge/entries_exits/market_link.md
Needs top30/trades.pkl and its sibling top50/trades.pkl (analyze_entries_exits.py build). Study: knowledge/winners-losers-2026-12.md.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_feature_split import fifths, sides, split_all  # noqa: E402

RUNS = 4000          # shuffles per line
UAR = ["uar_pdl", "uar_e9", "uar_e21", "uar_s50"]


def corr(C: pd.DataFrame, bench: pd.Series, n: int) -> pd.DataFrame:
    """PURE. Rolling correlation of daily returns with the benchmark's."""
    r, m = C.pct_change(fill_method=None), bench.pct_change(fill_method=None)
    a = lambda z: z.rolling(n, min_periods=n).mean()  # noqa: E731
    cov = a(r.mul(m, axis=0)) - a(r).mul(a(m), axis=0)
    v1, v2 = a(r * r) - a(r) ** 2, a(m * m) - a(m) ** 2
    return cov.div(np.sqrt(v2), axis=0) / np.sqrt(v1.where(v1 > 0))


def one(d, x, r) -> tuple[float, float, float, float]:
    y = d.year.to_numpy()
    hi, lo = sides(x, y)
    g, own, _ = split_all(r, y, hi[None], lo[None], runs=RUNS)
    since = y >= 2022
    return float(g[0]), float(own[0]), *(float(r[hi & p].mean() - r[lo & p].mean()) for p in (~since, since))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--md", type=Path)
    a = ap.parse_args(argv)
    from analyze_radar_stages import load_bars
    from analyze_radar_tails import ohlc_from_chart
    from theme_radar import fetch_one
    T, T50 = (pd.read_pickle(p) for p in (a.out / "trades.pkl", a.out.parent / "top50/trades.pkl"))
    ok = lambda t: t[t.e21_up & (t.stop_atr <= 1)]  # noqa: E731
    u, u50 = ok(T[T.setup == "uar_e21"]), ok(T50[(T50.setup == "uar_e21") & T50.now])
    on = pd.MultiIndex.from_frame(T[T.now & (T.setup == "any")][["sym", "date"]])
    S = {"Top 30, 21EMA U&R (found here)": u[u.now], "FRESH: off the list, 21EMA U&R": u[~u.now],
         "FRESH: ranked 31-50, 21EMA U&R": u50[~pd.MultiIndex.from_frame(u50[["sym", "date"]]).isin(on)],
         "Top 30, prior low / 9EMA / 50-day U&R": ok(T[T.now & T.setup.isin(UAR) & (T.setup != "uar_e21")]).sort_values("setup").drop_duplicates(["sym", "date"]),
         "Top 30, prior-day-high break": T[T.now & (T.setup == "pdh")], "Every close on the Top 30": T[T.now & (T.setup == "any")]}
    dup = pd.MultiIndex.from_frame(u[u.now][["sym", "date"]])
    k = "Top 30, prior low / 9EMA / 50-day U&R"
    S[k] = S[k][~pd.MultiIndex.from_frame(S[k][["sym", "date"]]).isin(dup)]
    S = {n: d.sort_values(["date", "sym"], kind="stable") for n, d in S.items()}
    ix = {s: ohlc_from_chart(fetch_one(s, rng="10y", cache_dir=a.cache))["close"] for s in ("SPY", "QQQ")}
    C = load_bars(a.cache, sorted(set(T.sym) | set(T50.sym)), "10y")["close"].reindex(ix["SPY"].index).ffill()
    X = {f"{b}{n}": corr(C, ix[b].reindex(C.index), n).to_numpy() for b, n in (("SPY", 60), ("SPY", 20), ("SPY", 40), ("SPY", 120), ("QQQ", 60))}

    def at(d, key):
        return X[key][C.index.get_indexer(d.date) - 1, C.columns.get_indexer(d.sym)]
    f = "{:+.2f}".format
    out = ["Correlation with SPY's daily moves over 60 sessions, read the day before. Gap = R/trade, top fifth minus bottom fifth.", "",
           "| Trades | Exit | Trades | Fifths, low to high (R) | Gap | Luck | Before 2022 / since |", "|---|---|---|---|---|---|---|"]
    for n, d in S.items():
        for ex, lab in (("eng_no2c", "app"), ("s50a", "50-day")):
            r, x = d[f"r_{ex}"].to_numpy(), at(d, "SPY60")
            g = one(d, x, r)
            out.append(f"| {n} | {lab} | {len(d):,} | {' '.join(f(v) for v in fifths(x, r, d.year.to_numpy()))} | {f(g[0])} | {g[1] * 100:.1f}% | {f(g[2])} / {f(g[3])} |")
    out += ["", "## Other ways to read it, the app's exits", "", "| Version | " + " | ".join(list(S)[:4]) + " |", "|---|" + "---|" * 4]
    cells = lambda fn: " | ".join((lambda g: f"{f(g[0])} ({g[1] * 100:.1f}%)")(fn(d)) for d in list(S.values())[:4])  # noqa: E731
    R = lambda d: d.r_eng_no2c.to_numpy()  # noqa: E731
    for key in X:
        out.append(f"| {key[:3]}, {key[3:]} sessions | {cells(lambda d, key=key: one(d, at(d, key), R(d)))} |")
    out.append(f"| SPY 60, winners capped at 10R | {cells(lambda d: one(d, at(d, 'SPY60'), np.minimum(R(d), 10)))} |")
    out.append(f"| SPY 60, move in ATR | {cells(lambda d: one(d, at(d, 'SPY60'), R(d) * d.stop_atr.to_numpy()))} |")
    out.append(f"| SPY 60, ranked against that day's other trades | {cells(lambda d: one(d, np.where(d.groupby('date').sym.transform('size') >= 3, pd.Series(at(d, 'SPY60'), d.index).groupby(d.date).rank(pct=True), np.nan), R(d)))} |")
    out += ["", "## Year by year, the app's exits: closest fifth / least-linked fifth (trades each)", "", "| Year | " + " | ".join(list(S)[:4]) + " |", "|---|" + "---|" * 4]
    for y in range(2018, 2027):
        c = []
        for d in list(S.values())[:4]:
            hi, lo = sides(at(d, "SPY60"), d.year.to_numpy())
            m = (d.year == y).to_numpy()
            c.append(f"{f(R(d)[hi & m].mean())} / {f(R(d)[lo & m].mean())} ({(hi & m).sum()})")
        out.append(f"| {y} | " + " | ".join(c) + " |")
    d = S["Top 30, 21EMA U&R (found here)"]
    x = at(d, "SPY60")
    hi, _ = sides(x, d.year.to_numpy())
    t = d[hi].sort_values("r_eng_no2c", ascending=False)
    s = t.r_eng_no2c
    out += ["", f"Closest fifth, Top 30: median correlation {np.nanmedian(x[hi]):.2f} (all trades {np.nanmedian(x):.2f}); win {(s > 0).mean() * 100:.0f}%, 5R+ {(s >= 5).mean() * 100:.0f}%; "
            f"minus top 3 / top 5 {f(s.iloc[3:].mean())} / {f(s.iloc[5:].mean())}. Largest: " + ", ".join(f"{q.sym} {q.date:%Y-%m-%d} {q.r_eng_no2c:+.0f}R" for q in t.head(8).itertuples()) + "."]
    # second lead: the highest RS rating in its own industry (yes/no), same trades
    from theme_radar import load_baskets, rs_score
    from price_history import yahoo_symbol
    from analyze_entries_exits import symbols
    allC = load_bars(a.cache, [s for s in symbols() if s not in ix], "10y")["close"].reindex(C.index).ffill()
    rs = rs_score(allC)             # the unrounded score: ratings stop at 99, so several stocks can tie
    rating = rs.rank(axis=1, pct=True).mul(99).clip(lower=1).round()
    top, tied = (pd.DataFrame(np.nan, index=rs.index, columns=rs.columns) for _ in range(2))
    for v in load_baskets()["industry"].values():
        c = [s for s in dict.fromkeys(yahoo_symbol(t) for t in v) if s in rs.columns]
        if len(c) >= 5:
            top[c] = rs[c].rank(axis=1, ascending=False, method="min").where(rs[c].notna())
            tied[c] = rating[c].rank(axis=1, ascending=False, method="min").where(rs[c].notna())
    out += ["", "## The strongest stock in its industry (highest unrounded RS score of its Finviz industry, 5+ stocks), the app's exits", "",
            "| Trades | #1 (trades) | #2-3 | #4 or lower | #1 minus the rest | Luck | Before 2022 / since |", "|---|---|---|---|---|---|---|"]
    for n, d in S.items():
        k = top.to_numpy()[rs.index.get_indexer(d.date) - 1, rs.columns.get_indexer(d.sym)]
        r, y = R(d), d.year.to_numpy()
        hi, lo = k == 1, k > 1
        g, own, _ = split_all(r, y, hi[None], lo[None], runs=RUNS)
        h = [r[hi & p].mean() - r[lo & p].mean() for p in (y < 2022, y >= 2022)]
        out.append(f"| {n} | {f(r[hi].mean())} ({hi.sum():,}) | {f(r[(k > 1) & (k <= 3)].mean())} | {f(r[k > 3].mean())} | {f(g[0])} | {own[0] * 100:.1f}% | {f(h[0])} / {f(h[1])} |")
    out += ["", "### Ties: same rounded rating as #1, but not #1 by the score", "", "| Trades | True #1 | Tied with it only | The rest |", "|---|---|---|---|"]
    for n, d in S.items():
        k, t = (z.to_numpy()[rs.index.get_indexer(d.date) - 1, rs.columns.get_indexer(d.sym)] for z in (top, tied))
        r = R(d)
        out.append(f"| {n} | " + " | ".join(f"{f(r[m].mean())} ({m.sum():,})" for m in (k == 1, (t == 1) & (k > 1), (t > 1) & (k > 1))) + " |")
    size = pd.Series({s: len(v) for v in load_baskets()["industry"].values() for s in map(yahoo_symbol, v)})
    rec = T[T.setup.isin(["rec_e9_lod", "rec_e21_lod"])].sort_values("setup").drop_duplicates(["sym", "date"])
    rec = rec[rec.days <= 10]           # one row per stock-day first (the 21EMA's), as in analyze_reclaim_watch.split_watch
    N = {**S, "Off-list reclaims (the card)": rec[rec.recent & ~rec.now].sort_values(["date", "sym"], kind="stable")}
    out += ["", "### Is it only high RS, a small industry or one good year? #1 against the rest", "",
            "| Trades | #1 / rest | Inside the same RS rating | Industries of 15+ stocks | Winners capped at 10R | Move in ATR | Years ahead | 5R+ share, #1 / rest | Moves with SPY least 4 fifths | Same day's others: #1 / them (days with both) |", "|---|" + "---|" * 9]
    for n, d in N.items():
        k = top.to_numpy()[rs.index.get_indexer(d.date) - 1, rs.columns.get_indexer(d.sym)]
        r, y, hi, lo = R(d), d.year.to_numpy(), k == 1, k > 1
        gap = lambda v, m=slice(None), hi=hi, lo=lo: v[m][hi[m]].mean() - v[m][lo[m]].mean()  # noqa: E731
        bins = pd.DataFrame({"r": r, "rs": d.rs.to_numpy().round(), "hi": hi})[hi | lo].groupby(["rs", "hi"]).r.agg(["mean", "size"]).unstack().dropna()
        w = bins["size"].min(axis=1)
        same = ((bins["mean"][True] - bins["mean"][False]) * w).sum() / w.sum()
        day = pd.DataFrame({"r": r, "d": d.date.to_numpy(), "hi": hi})[hi | lo].groupby(["d", "hi"]).r.agg(["mean", "size"]).unstack().dropna()
        nh = day["size"][True]
        ys = [gap(r, y == v) for v in np.unique(y)]
        link = at(d, "SPY60")
        calm = ~sides(link, y)[0]
        out.append(f"| {n} | {f(r[hi].mean())} ({hi.sum():,}) / {f(r[lo].mean())} ({lo.sum():,}) | {f(same)} | {f(gap(r, d.sym.map(size).to_numpy() >= 15))} | {f(gap(np.minimum(r, 10)))} | "
                   f"{f(gap(r * d.stop_atr.to_numpy()))} | {sum(v > 0 for v in ys)}/{len(ys)} | {(r[hi] >= 5).mean() * 100:.1f}% / {(r[lo] >= 5).mean() * 100:.1f}% | {f(gap(r, calm))} | {f((day['mean'][True] * nh).sum() / nh.sum())} / {f((day['mean'][False] * nh).sum() / nh.sum())} ({len(day):,}) |")
    text = "\n".join(out) + "\n"
    if a.md:
        a.md.write_text(text)
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
