"""analyze_spy_linked.py — do stocks that move with SPY make better trades? (SPY-LINKED, 2026-12-24)

BIG-VOLUME-BREAKOUT and WINNERS-LOSERS both found `corr60` (60-session correlation of daily moves with SPY's, read the evening before) sorting
trades, as fifths. This turns it into one level a chart could show and tries it on stocks no study here has used: ranked 51-100 by RS.
  LINKED   corr60 >= 0.5 (picked on Top 50 and off-list trades; 0.4 and 0.6 beside it).
  ENTRIES  pdh, hh20, base, coil breakouts (analyze_big_volume); u21 = 21EMA undercut and rally, uar = prior low / 9EMA / 50-day ones
           (21EMA rising, stop <= 1 ATR). One row per stock-day and entry.
  STOCKS   the app's Top 30 the evening before, 31-50, 51-100 (all `now`, so within 4 ATR of the 50-day).
PASS, written before any 51-100 trade was read: linked beats the rest on pdh AND on undercuts (u21 + uar) there, each with the same sign before
2022 and since, ahead of the same day's others, and ahead without its top three stocks.
Then: neighbours (40 / 60 / 120 sessions, QQQ instead of SPY), what else could explain it (ADR, volume, RS, market), with #1 in industry, path measures.

Rerun (build ~8 min, this ~1 min):
    python3 scripts/analyze_entries_exits.py build --app-list --top 100 --cache /tmp/bars10y --out /tmp/ee_app/top100
    python3 scripts/analyze_spy_linked.py --cache /tmp/bars10y --app /tmp/ee_app/top100 --md knowledge/entries_exits/spy_linked.md
Study: knowledge/spy-linked-study-2026-12.md. Research only.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import eval_harness as eh  # noqa: E402
from analyze_big_volume import APP, breakouts, pair  # noqa: E402
from analyze_rank_volume import app_list, industry_place  # noqa: E402
from recheck_rule_search import flip_luck, ids, pct  # noqa: E402

LINKED = 0.5
RUNS = 2000       # flips a luck share is read from
DRUG = ["Biotechnology", "Drug Manufacturers - Specialty & Generic", "Drug Manufacturers - General", "Diagnostics & Research"]   # = RC_OWN_SKIP in theme_radar.py
LEVELS = [-1, .1, .2, .3, .4, .5, .6, .7, 1.01]
WHO = {"top30": "Top 30", "r31": "31-50", "r51": "51-100"}
ENTRY = {"pdh": "Prior-day-high break", "hh20": "20-day-high break", "base": "Base break", "coil": "RMVP coil break", "u21": "21EMA undercut", "uar": "Other undercuts"}


def undercuts(T: pd.DataFrame) -> pd.DataFrame:
    """PURE. u21 and uar, one row per stock-day over both: a 21EMA undercut is never counted again as another one."""
    ok = T[T.e21_up & (T.stop_atr <= 1)]
    d = ok[ok.setup.isin(["uar_e21", "uar_pdl", "uar_e9", "uar_s50"])]
    d = d.assign(kind=np.where(d.setup == "uar_e21", "u21", "uar"))
    return d.sort_values(["date", "sym", "kind", "setup"], kind="stable").drop_duplicates(["sym", "date"])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--app", type=Path, required=True)
    ap.add_argument("--md", type=Path)
    a = ap.parse_args(argv)
    from analyze_entries_exits import symbols
    from analyze_radar_stages import load_bars
    from analyze_radar_tails import ohlc_from_chart
    from price_history import yahoo_symbol
    from theme_radar import fetch_one, load_baskets, rs_score
    ix = {s: ohlc_from_chart(fetch_one(s, rng="10y", cache_dir=a.cache)) for s in ("SPY", "QQQ")}
    F = {k: v.reindex(ix["SPY"].index) for k, v in load_bars(a.cache, [s for s in symbols() if s not in ix], "10y").items()}
    C = F["close"].ffill()
    T = pd.read_pickle(a.app / "trades.pkl")
    T = T[T.now]
    D = pd.concat([breakouts(T), undercuts(T)]).sort_values(["date", "sym", "kind"], kind="stable").reset_index(drop=True)
    assert (C.index.get_indexer(D.date) == D.j).all(), "trades.pkl was built on other bars"
    row, col = D.j.to_numpy(), C.columns.get_indexer(D.sym)
    on = {n: app_list(F, n).fillna(False).to_numpy(bool)[row - 1, col] for n in (30, 50, 100)}
    assert on[100].all(), "a top 100 trade that isn't on the rebuilt list"
    D["who"] = np.select([on[30], on[50]], ["top30", "r31"], "r51")
    R, q = C.pct_change(fill_method=None), {k: v["close"].reindex(C.index).ffill().pct_change() for k, v in ix.items()}
    at = lambda X: X.to_numpy()[row - 1, col]  # noqa: E731
    for k, n, s in (("c60", 60, "SPY"), ("c40", 40, "SPY"), ("c120", 120, "SPY"), ("q60", 60, "QQQ")):
        D[k] = at(R.rolling(n).corr(q[s]))
    D["beta"] = at(R.rolling(60).cov(q["SPY"])) / q["SPY"].rolling(60).var().to_numpy()[row - 1]
    D["place"] = at(industry_place(rs_score(C), {g: [yahoo_symbol(t) for t in v] for g, v in load_baskets()["industry"].items()}))
    D = D[D.c60.notna()].reset_index(drop=True)
    row, col = D.j.to_numpy(), C.columns.get_indexer(D.sym)
    Hw, Lw, Cw = (eh.fwd_window(F[k].to_numpy(), row, col, 20) for k in ("high", "low", "close"))
    D["race"] = np.where(np.isfinite(Hw[:, 19]), eh.barrier_race(Hw, Lw, D.entry, D.atr, 2, 1) == 1, np.nan)
    qq = np.append(ix["QQQ"]["close"].reindex(C.index).ffill().to_numpy(), [np.nan] * 20)
    D["x20"] = (Cw[:, 19] / D.entry - qq[row + 20] / qq[row]) * 100
    hi = F["high"].rolling(252, min_periods=60).max().to_numpy()[row - 1, col]
    D["newhi"] = np.where(np.isfinite(Hw[:, 19]), np.nanmax(np.where(np.isfinite(Hw), Hw, -np.inf), axis=1) > hi, np.nan)
    pad = np.vstack([app_list(F, 100).fillna(False).to_numpy(float), np.full((65, C.shape[1]), np.nan)])
    D["lead65"] = pad[row + 65, col]

    f = lambda v, p="{:+.2f}": p.format(v) if np.isfinite(v) else "–"  # noqa: E731
    out = ["# Stocks that move with SPY", "", f"Generated by `scripts/analyze_spy_linked.py`. Linked = 60-session correlation with SPY of {LINKED} or more, read the evening before. App's exits unless named. Same day = against that day's other trades of the row's set.", ""]
    cols = "| Entry | Stocks | Linked trades | Linked | The rest | Gap before 2022 / since | Gap to same day (years ahead) | Without top 3 stocks: linked / rest | 50-day exit |"

    def add(n, w, d, m=None):
        m = (d.c60 >= LINKED).to_numpy() if m is None else np.asarray(m, bool)
        g, x = pair(d, m), pair(d, m, "r_s50a")
        out.append(f"| {n} | {w} | {g['n']:,} | {f(g['yes'])} | {f(g['no'])} | {f(g['gap0'])} / {f(g['gap1'])} | {f(g['same_day'])} ({g['years']}) | {f(g['top3_yes'])} / {f(g['top3_no'])} | {f(x['yes'])} / {f(x['no'])} |")
    und, brk = D.kind.isin(["u21", "uar"]), D.kind == "pdh"
    out += ["## A. The bar: ranks 51-100", "", cols, "|---|" + "---|" * 8]
    for n, m in (("Prior-day-high break", brk), ("Undercuts, all four", und)):
        add(n, "51-100", D[m & (D.who == "r51")])
    out += ["", "## B. Every entry, every rank band", "", cols, "|---|" + "---|" * 8]
    for k, n in ENTRY.items():
        for w, lab in WHO.items():
            add(n, lab, D[(D.kind == k) & (D.who == w)])
    out += ["", "## C. The dose: R a trade (trades) by correlation with SPY", "", "| Set | " + " | ".join(("Under 0.1", "0.1-0.2", "0.2-0.3", "0.3-0.4", "0.4-0.5", "0.5-0.6", "0.6-0.7", "0.7+")) + " |", "|---|" + "---|" * 8]
    for n, m in (("Prior-day-high breaks", brk), ("Undercuts", und)):
        for w, lab in WHO.items():
            d = D[m & (D.who == w)]
            out.append(f"| {n}, {lab} | " + " | ".join(f"{f(d[APP][z].mean())} ({int(z.sum()):,})" for lo, hi_ in zip(LEVELS, LEVELS[1:]) for z in [(d.c60 >= lo) & (d.c60 < hi_)]) + " |")
    out += ["", "## D. Neighbours (ranks 1-100)", "", cols.replace("Linked trades", "Trades"), "|---|" + "---|" * 8]
    for n, m in (("Prior-day-high break", brk), ("Undercuts", und)):
        d = D[m]
        for lab, z in (("0.4+", d.c60 >= .4), ("0.5+", d.c60 >= .5), ("0.6+", d.c60 >= .6), ("40 sessions, 0.5+", d.c40 >= .5), ("120 sessions, 0.5+", d.c120 >= .5), ("QQQ, 0.5+", d.q60 >= .5), ("Beta 1.5+ instead", d.beta >= 1.5), ("Beta 2.5+ instead", d.beta >= 2.5)):
            add(n, lab, d, z)
    out += ["", "## E. Is it something else? Linked against the rest inside each slice (ranks 1-100)", "", cols, "|---|" + "---|" * 8]
    up = D.m_my_up.to_numpy(bool)
    cuts = {"ADR under 4%": D.adr < 4, "ADR 4-6%": (D.adr >= 4) & (D.adr < 6), "ADR 6%+": D.adr >= 6, "Under $250M a day": D.dvol < 250, "$250M+ a day": D.dvol >= 250, "Beta under 1.5": D.beta < 1.5, "Beta 1.5+": D.beta >= 1.5,
            "Market up (owner's rule)": up, "Market not up": ~up, "Stop 0.1 ATR or more": D.stop_atr >= .1}
    for n, m in (("Prior-day-high break", brk), ("Undercuts", und)):
        for lab, z in cuts.items():
            add(n, lab, D[m & z])
    out += ["", "## F. With #1 in its industry: R a trade (trades), before 2022 / since", "", "| Set | #1, linked | #1, not linked | Not #1, linked | Not #1, not linked | Not #1, under 0.3 |", "|---|---|---|---|---|---|"]
    for n, m in (("Prior-day-high breaks", brk), ("Undercuts", und)):
        for w, lab in WHO.items():
            d = D[m & (D.who == w) & D.place.notna()]
            e, L, one = d.year >= 2022, d.c60 >= LINKED, d.place == 1
            r = d[APP]
            out.append(f"| {n}, {lab} | " + " | ".join(f"{f(r[z].mean())} ({int(z.sum()):,}), {f(r[z & ~e].mean())} / {f(r[z & e].mean())}" for z in (one & L, one & ~L, ~one & L, ~one & ~L, ~one & (d.c60 < .3))) + " |")
    out += ["", "## G. By year: linked against the rest", "", "| Year | " + " | ".join(f"{n}, {lab}" for n in ("Breaks", "Undercuts") for lab in WHO.values()) + " |", "|---|" + "---|" * 6]
    for y, g in D.groupby("year"):
        cell = []
        for k in (["pdh"], ["u21", "uar"]):
            for w in WHO:
                d = g[g.kind.isin(k) & (g.who == w)]
                L = d.c60 >= LINKED
                cell.append(f"{f(d[APP][L].mean())} / {f(d[APP][~L].mean())} ({int(L.sum())})")
        out.append(f"| {y} | " + " | ".join(cell) + " |")
    out += ["", "## H. Beyond R (ranks 1-100)", "", "| Entry | | Trades | Win | 5R+ | 10R+ | Average win / loss | +2 ATR before -1 | 20 sessions vs QQQ: mean / median | New 252-day high in 20 | Still in the RS top 100 after 65 |", "|---|" + "---|" * 10]
    for n, m in (("Prior-day-high break", brk), ("Undercuts", und)):
        for lab, z in (("Linked", D.c60 >= LINKED), ("Rest", D.c60 < LINKED)):
            d = D[m & z]
            r = d[APP]
            out.append(f"| {n} | {lab} | {len(d):,} | {(r > 0).mean():.0%} | {(r >= 5).mean():.1%} | {(r >= 10).mean():.1%} | {r[r > 0].mean():+.1f} / {r[r <= 0].mean():+.2f} | {d.race.mean():.0%} | {d.x20.mean():+.1f}% / {d.x20.median():+.1f}% | {d.newhi.mean():.0%} | {d.lead65.mean():.0%} |")
    out += ["", "## I. Who made it", ""]
    for n, m in (("Prior-day-high breaks", brk), ("Undercuts", und)):
        d = D[m & (D.who == "r51") & (D.c60 >= LINKED)]
        t = d.groupby("sym")[APP].agg(["sum", "size"]).sort_values("sum", ascending=False)
        out.append(f"- {n}, 51-100, linked: {len(t)} stocks. " + ", ".join(f"{s} {z['sum']:+.0f}R ({int(z['size'])})" for s, z in t.head(6).iterrows()) + ".")
    out += ["", "## J. The weak end: stocks that move on their own (added after the first read)", "", cols.replace("Linked trades", "Low trades").replace("| Linked |", "| Low |").replace("linked / rest", "low / rest"), "|---|" + "---|" * 8]
    bio = D.industry.isin(DRUG)
    for n, m in (("Prior-day-high break", brk), ("Undercuts", und)):
        for w, lab in WHO.items():
            d = D[m & (D.who == w)]
            add(n, f"{lab}, under 0.2", d, d.c60 < .2)
            for t, z in (("without drug industries (the mark)" if w == "top30" else "without drug industries", ~bio), ("only those", bio)):
                add(n, f"{lab}, under 0.2, {t}", D[m & (D.who == w) & z], (D.c60 < .2)[m & (D.who == w) & z])
        d = D[m]
        for t in (.1, .2, .3):
            add(n, f"1-100, under {t}", d, d.c60 < t)
        d = D[m & ~bio]
        add(n, "1-100 without biotech, drugs and diagnostics, under 0.2", d, d.c60 < .2)
        d = D[m & bio]
        add(n, "Only those, under 0.2", d, d.c60 < .2)
        d = D[m]
        add(n, "1-100, QQQ under 0.2", d, d.q60 < .2)
        add(n, "1-100, 40 sessions under 0.2", d, d.c40 < .2)
    out += ["", "### Luck", "", f"Share of {RUNS:,} runs where chance alone makes a gap this big: results flipped in whole blocks (`recheck_rule_search.flip_luck`), one comparison, no payment for the cutoffs tried.", "",
            "| Set (without drug industries, under 0.2) | Gap, the rest minus low | By stock | By month | By quarter |", "|---|---|---|---|---|"]
    for n, m in (("Prior-day-high break", brk), ("Undercuts", und)):
        for lab, z in (("Top 30", D.who == "top30"), ("31-100", D.who != "top30")):
            d = D[m & z & ~bio]
            L, r = (d.c60 < .2).to_numpy(), d[APP].to_numpy(float)
            e = r - np.where(L, r[L].mean(), r[~L].mean())
            gap = lambda x, L=L: x[~L].mean() - x[L].mean()  # noqa: E731
            luck = flip_luck(gap, e, gap(r), {"s": ids(d.sym), "m": ids(d.date.dt.year * 100 + d.date.dt.month), "q": ids(d.date.dt.year * 10 + d.date.dt.quarter)}, RUNS)
            out.append(f"| {n}, {lab} | {gap(r):+.2f} | " + " | ".join(pct(luck[k], RUNS) for k in "smq") + " |")
    low = D[brk & (D.c60 < .2)]
    top = low.drop_duplicates(["sym", "date"]).industry.replace("", "no industry on file").value_counts(normalize=True).head(5)
    out += ["", "Industries of the low breakouts: " + ", ".join(f"{k} {v:.0%}" for k, v in top.items()) + f". Win {(low[APP] > 0).mean():.0%}, 5R+ {(low[APP] >= 5).mean():.1%}, 10R+ {(low[APP] >= 10).mean():.1%}."]
    lst = app_list(F).fillna(False).astype(bool)
    wide = ((R.rolling(60).corr(q["SPY"]).where(lst) >= LINKED).sum(axis=1) / lst.sum(axis=1).replace(0, np.nan)).to_numpy()[row - 1]     # share of the Top 30 that is linked
    rel = (D.c60 - D.groupby("date").c60.transform("mean")).to_numpy()
    out += ["", "## K. Which stock, or when? (SPY-LINKED-WHEN)", "", "Fifths by trades, lowest first. *When* = share of the Top 30 that was linked the evening before. *Which* = the stock's correlation minus the average of that day's trades here.", "",
            "| Set | Read | 1 | 2 | 3 | 4 | 5 | Fifth minus first, before 2022 / since |", "|---|---|---|---|---|---|---|---|"]
    for n, m in (("Prior-day-high breaks", brk), ("Undercuts", und)):
        for lab, z in (("Top 30", D.who == "top30"), ("31-100", D.who != "top30")):
            k = (m & z).to_numpy()
            r, e = D[APP].to_numpy(float)[k], (D.year >= 2022).to_numpy()[k]
            for name, x in (("When", wide[k]), ("Which", rel[k])):
                g = pd.qcut(x, 5, labels=False, duplicates="drop")
                out.append(f"| {n}, {lab} | {name} | " + " | ".join(f"{r[g == i].mean():+.2f} ({int((g == i).sum()):,})" for i in range(5)) + " | " + " / ".join(f(r[(g == 4) & (e == h)].mean() - r[(g == 0) & (e == h)].mean()) for h in (False, True)) + " |")
    last = D.date.max()
    share = R.rolling(60).corr(q["SPY"]).where(app_list(F).fillna(False).astype(bool))
    out += ["", f"On the Top 30, {(share >= LINKED).sum(axis=1).iloc[-250:].mean():.0f} of 30 were linked on an average evening of the last year, {int((share.loc[last] >= LINKED).sum())} on {last:%Y-%m-%d}; under 0.2: {(share < .2).sum(axis=1).iloc[-250:].mean():.0f}, and {int((share.loc[last] < .2).sum())}."]
    D.to_pickle(a.app / "spy_linked.pkl")
    body = "\n".join(out) + "\n"
    if a.md:
        a.md.write_text(body)
    print(body)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
