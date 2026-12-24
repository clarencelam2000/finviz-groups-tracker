"""analyze_stacked_edges.py — the Top 30 edges on top of each other (STACKED-EDGES, 2026-12-24)

Three reads were found one at a time: #1 by RS in its industry, top 10 on the list, and how closely a stock follows SPY. The owner: "#1 in industry and top 10 by
RS is real alpha plus the stacked findings and so must be surfaced in A+ fashion". This is the study behind the Leaders ladder in the app.
  PLACE   lead10 = #1 by unrounded RS score in its industry (5+ scored members) and top 10 of the Top 30 by the same score; lead = #1, ranked 11-30; rest = not #1.
  LINK    60-session correlation of daily moves with SPY's: own < 0.2, mid, with >= 0.5. Drug, biotech and diagnostics stocks under 0.2 count as mid
          (they did the opposite, SPY-LINKED).
  DIP     u9 = the stock had already closed under its 9EMA the evening before a 21EMA undercut (against coming straight down from above it).
  ENTRY   breaks = prior-day-high; undercuts = prior low / 9EMA / 21EMA / 50-day, 21EMA rising, stop <= 1 ATR, one per stock-day; u21 = the 21EMA ones.
Everything is read the evening before the entry. App's current exits (r_eng_no2c); 50-day exit beside it. Stocks within 4 ATR of the 50-day.
Also here: the fine steps by correlation, the market sign and the two Billboard signs by stretch (best AND worst taken out).

Rerun (inputs from analyze_entries_exits.py fetch / build and analyze_spy_linked.py; this ~1 min):
    python3 scripts/analyze_stacked_edges.py --cache /tmp/bars10y --app /tmp/ee_app/top100 --md knowledge/entries_exits/stacked_edges.md --trades knowledge/entries_exits/top30_trades.csv.gz
Without the bars, from the saved trades (the ladder, the grid and the steps only):
    python3 scripts/analyze_stacked_edges.py --saved knowledge/entries_exits/top30_trades.csv.gz
Study: knowledge/stacked-edges-study-2026-12.md. Research only; the app's copy of the grid is STACK_GRID in docs/index.html (tests/test_stacked_edges.py holds them equal).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import market_state as ms  # noqa: E402
from analyze_big_volume import APP, drop_top  # noqa: E402
from analyze_leaders_linked import LEVEL, by_stretch, pullback, share_linked  # noqa: E402
from analyze_spy_linked import DRUG  # noqa: E402

PLACES = {"lead10": "#1 in industry, top 10", "lead": "#1 in industry, 11-30", "rest": "Not #1"}
LINKS = {"own": "Under 0.2", "mid": "0.2-0.5", "with": "0.5+"}
ENTRIES = {"breaks": "Prior-day-high breaks", "undercuts": "Undercuts, all four", "u21": "21EMA undercuts"}
STEPS = [-1, .1, .2, .3, .4, .5, .6, 1.01]
KEEP = ["date", "sym", "kind", "place", "ten", "c60", "drug", "sign", "stop_atr", APP, "r_s50a", "u9"]      # the saved trade table


def cell(d: pd.DataFrame) -> pd.DataFrame:
    """PURE. Adds p (PLACES) and k (LINKS) to trades with place, ten, c60, drug."""
    p = np.select([(d.place == 1) & d.ten, d.place == 1], ["lead10", "lead"], "rest")
    k = np.select([(d.c60 < .2) & ~d.drug, d.c60 >= .5], ["own", "with"], "mid")
    return d.assign(p=p, k=k)


def pick(d: pd.DataFrame, entry: str) -> pd.DataFrame:
    """PURE. The trades of one ENTRIES key."""
    return d[d.kind.isin({"breaks": ["pdh"], "undercuts": ["u21", "uar"], "u21": ["u21"]}[entry])]


def grid(d: pd.DataFrame) -> dict:
    """PURE. {entry: {place: {link: [R, trades]}}}: what the app shows."""
    return {e: {p: {k: [round(float(g[APP].mean()), 2), len(g)] for k in LINKS for g in [x[(x.p == p) & (x.k == k)]]} for p in PLACES}
            for e in ("breaks", "undercuts") for x in [pick(d, e)]}


def tables(D: pd.DataFrame) -> list[str]:
    """PURE. The report parts that need only the saved trades."""
    f = lambda v: f"{v:+.2f}" if np.isfinite(v) else "–"  # noqa: E731
    c = lambda r: f"{f(r.mean())} ({len(r):,})" if len(r) else "–"  # noqa: E731
    since = D.date >= "2022-01-01"
    out = ["## A. The ladder: place", "", "| Entry | Place | Trades | R | Before 2022 / since | Win | 5R+ | 10R+ | Average win / loss | Years ahead of all | Without its 3 best stocks | 50-day exit | Stop 0.1 ATR+ |", "|---|---|" + "---|" * 11]
    for e, n in ENTRIES.items():
        x = pick(D, e)
        for p, lab in {**PLACES, "all": "All"}.items():
            g = x if p == "all" else x[x.p == p]
            r, s = g[APP], since[g.index]
            y = g.groupby(g.date.dt.year)[APP].mean() - x.groupby(x.date.dt.year)[APP].mean()
            out.append(f"| {n} | {lab} | {len(g):,} | {f(r.mean())} | {f(r[~s].mean())} / {f(r[s].mean())} | {(r > 0).mean():.0%} | {(r >= 5).mean():.1%} | {(r >= 10).mean():.1%} | {r[r > 0].mean():+.1f} / {r[r <= 0].mean():+.2f} | "
                       + ("–" if p == "all" else f"{int((y > 0).sum())}/{y.notna().sum()}") + f" | {f(drop_top(g, 3, APP))} | {f(g.r_s50a.mean())} | {f(r[g.stop_atr >= .1].mean())} |")
    out += ["", "## B. The grid: place and link", "", "R a trade (trades), before 2022 / since.", "", "| Entry | Place | " + " | ".join(LINKS.values()) + " |", "|---|---|---|---|---|"]
    for e, n in ENTRIES.items():
        x = pick(D, e)
        for p, lab in PLACES.items():
            cs = []
            for k in LINKS:
                r = x[(x.p == p) & (x.k == k)][APP]
                s = since[r.index]
                cs.append(f"{c(r)}, {f(r[~s].mean())} / {f(r[s].mean())}")
            out.append(f"| {n} | {lab} | " + " | ".join(cs) + " |")
    out += ["", "## C. The steps by correlation with SPY (without drug, biotech and diagnostics stocks)", "", "| Entry | Under 0.1 | 0.1-0.2 | 0.2-0.3 | 0.3-0.4 | 0.4-0.5 | 0.5-0.6 | 0.6+ |", "|---|" + "---|" * 7]
    for e, n in ENTRIES.items():
        x = pick(D, e)
        x = x[~x.drug]
        out.append(f"| {n} | " + " | ".join(c(x[(x.c60 >= a) & (x.c60 < b)][APP]) for a, b in zip(STEPS, STEPS[1:])) + " |")
    out += ["", "## D. The steps by place in the industry", "", "| Entry | #1 | #2 | #3 | #4-5 | #6+ |", "|---|---|---|---|---|---|"]
    for e, n in ENTRIES.items():
        x = pick(D, e)
        out.append(f"| {n} | " + " | ".join(c(x[(x.place >= a) & (x.place <= b)][APP]) for a, b in ((1, 1), (2, 2), (3, 3), (4, 5), (6, 999))) + " |")
    out += ["", "## E. The ladder with the market sign on and off", "", f"Sign on = {LEVEL:.0%}+ of the Top 30 follow SPY.", "", "| Entry | Place | On | Off |", "|---|---|---|---|"]
    for e, n in ENTRIES.items():
        x = pick(D, e)
        for p, lab in PLACES.items():
            out.append(f"| {n} | {lab} | " + " | ".join(c(x[(x.p == p) & (x.sign == s)][APP]) for s in (True, False)) + " |")
    out += ["", "## F. Against the same day's other Top 30 trades", "", "Average over days with both, R.", "", "| Entry | Set | Days | Gap | Days ahead |", "|---|---|---|---|---|"]
    for e, n in ENTRIES.items():
        x = pick(D, e)
        for lab, m in (("#1 and top 10", x.p == "lead10"), ("#1", x.place == 1), ("0.5+", x.k == "with"), ("#1 and 0.5+", (x.place == 1) & (x.k == "with"))):
            t = pd.DataFrame({"a": x[m].groupby("date")[APP].mean(), "b": x[~m].groupby("date")[APP].mean()}).dropna()
            out.append(f"| {n} | {lab} | {len(t):,} | {f((t.a - t.b).mean())} | {(t.a > t.b).mean():.0%} |")
    out += ["", "## G. 21EMA undercuts: after a close under the 9EMA, or straight down", "", "| Place | After a close under the 9EMA | Straight down | Before 2022 / since, after | Before 2022 / since, straight | Years after beats straight | Without 3 best stocks |", "|---|---|---|---|---|---|---|"]
    u = D[D.kind == "uar"]
    x = pick(D, "u21")
    out.append(f"| The other undercuts, all places | {c(u[u.u9][APP])} | {c(u[~u.u9][APP])} | | | | |")
    for lab, m in (("All", x.place > 0), ("#1 in industry", x.place == 1), ("#1, top 10", x.p == "lead10"), ("#1, 11-30", x.p == "lead"), ("Not #1", x.place > 1), ("#1 and 0.5+", (x.place == 1) & (x.k == "with")), ("#1 and under 0.5", (x.place == 1) & (x.k != "with"))):
        a, b = x[m & x.u9], x[m & ~x.u9]
        h = lambda g: f"{f(g[APP][~since[g.index]].mean())} / {f(g[APP][since[g.index]].mean())}"  # noqa: E731
        y = (a.groupby(a.date.dt.year)[APP].mean() - b.groupby(b.date.dt.year)[APP].mean()).dropna()
        out.append(f"| {lab} | {c(a[APP])} | {c(b[APP])} | {h(a)} | {h(b)} | {int((y > 0).sum())}/{len(y)} | {f(drop_top(a, 3, APP))} / {f(drop_top(b, 3, APP))} |")
    return out


def build(cache: Path, app: Path) -> tuple[pd.DataFrame, list[str]]:
    from analyze_entries_exits import symbols
    from analyze_radar_stages import load_bars
    from analyze_radar_tails import ohlc_from_chart
    from analyze_rank_volume import app_list
    from theme_radar import RC_FIRST_TOP, fetch_one, rs_score
    spy, qqq = (ohlc_from_chart(fetch_one(s, rng="10y", cache_dir=cache)) for s in ("SPY", "QQQ"))
    F = {k: v.reindex(spy.index) for k, v in load_bars(cache, [s for s in symbols() if s not in ("SPY", "QQQ")], "10y").items()}
    C = F["close"].ffill()
    top30 = app_list(F, 30).fillna(False).astype(bool)
    share = share_linked(C.pct_change(fill_method=None), spy["close"].pct_change(), top30)
    A = pd.read_pickle(app / "spy_linked.pkl")
    assert (C.index.get_indexer(A.date) == A.j).all(), "spy_linked.pkl was built on other bars"
    D = A[A.kind.isin(["pdh", "u21", "uar"]) & (A.who == "top30")].copy()
    row = D.j.to_numpy() - 1
    under = (C < C.ewm(span=9, adjust=False).mean()).to_numpy()[row, C.columns.get_indexer(D.sym)]
    ten = rs_score(C).where(top30).rank(axis=1, ascending=False, method="first") <= RC_FIRST_TOP        # the app's own top 10 (theme_radar.stack)
    D["u9"], D["ten"], D["sign"], D["drug"] = under, ten.to_numpy()[row, C.columns.get_indexer(D.sym)], share.to_numpy()[row] >= LEVEL, D.industry.isin(DRUG)
    D = D[D.place.notna()].reset_index(drop=True)          # an industry with 5+ scored members
    q = qqq["close"].reindex(C.index).ffill()
    since = [i if v is None else v for i, v in enumerate(ms.sessions_since_drop(q.tolist()))]
    hot = np.array([bool(r is not None and r > ms.OB_RSI_LEVEL and s > ms.OB_CALM_SESSIONS) for r, s in zip(ms.rsi_wilder(q.tolist()), since)])
    f = lambda v: f"{v:+.2f}"  # noqa: E731
    out = ["", "## H. The market signs by stretch", "", "Gap = on minus off, app's exits. A momentum edge always looks worse without its best, so the best 3 and worst 3 are taken out together; best only is beside it.", "",
           "| Sign | Entry | List | On | Off | Whole list | Gap | Without best 3 and worst 3 | Without best 3 only | Stretches ahead of off |", "|---|---|---|---|---|---|---|---|---|---|"]
    for n, flag in (("40%+ of the Top 30 follow SPY", (share >= LEVEL).to_numpy()), ("QQQ pullback (on the Billboard)", pullback(q).to_numpy()), ("QQQ overbought (on the Billboard)", hot)):
        for e in ("breaks", "undercuts"):
            for lab, z in (("Top 30", A.who == "top30"), ("31-100", A.who != "top30")):
                d = pick(A[z], e)
                z_on = np.asarray(flag, bool)[d.j.to_numpy() - 1]
                x = by_stretch(d[APP].to_numpy(float), d.j.to_numpy() - 1, flag)
                w = by_stretch(-d[APP].to_numpy(float), d.j.to_numpy() - 1, flag) if n.startswith("QQQ over") else x
                out.append(f"| {n} | {ENTRIES[e]} | {lab} | {f(d[APP][z_on].mean())} ({int(z_on.sum()):,}) | {f(d[APP][~z_on].mean())} | {f(d[APP].mean())} | {f(x['gap'])} | {f(x['bw3'])} | " + (f"{f(-w['b3'])} (its worst 3 out)" if w is not x else f(x["b3"])) + f" | {x['ahead']} of {x['n']} |")
    return D, out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cache", type=Path)
    ap.add_argument("--app", type=Path)
    ap.add_argument("--saved", type=Path)
    ap.add_argument("--md", type=Path)
    ap.add_argument("--trades", type=Path)
    a = ap.parse_args(argv)
    if a.saved:
        D, extra = pd.read_csv(a.saved, parse_dates=["date"]), []
    else:
        D, extra = build(a.cache, a.app)
        if a.trades:
            D[KEEP].assign(**{k: D[k].round(4) for k in ("stop_atr", APP, "r_s50a")}, c60=D.c60.round(6)).to_csv(a.trades, index=False, compression={"method": "gzip", "mtime": 0})
    D = cell(D)
    body = "\n".join(["# Stacked edges on the Top 30", "", "Generated by `scripts/analyze_stacked_edges.py`. 2018-26, app's exits unless named, everything read the evening before.", "", *tables(D), *extra]) + "\n"
    if a.md:
        a.md.write_text(body)
    print(body)
    print("STACK_GRID", grid(D))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
