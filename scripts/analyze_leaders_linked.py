"""analyze_leaders_linked.py — is it a better time to buy when many leaders move with SPY? (LEADERS-LINKED, 2026-12-24)

SPY-LINKED-WHEN found breakouts paying more on evenings when more of the Top 30 follow SPY. This runs that reading as a market sign on EVERY entry the
chart study has (owner, 2026-12-24: "it's for breakouts only? Not for UnR or other entries?"), and tests the reasons it could work.
  READING  share of the app's Top 30 whose 60-session correlation of daily moves with SPY's is >= 0.5, at the close BEFORE the entry.
  SIGN     on at 40% or more (picked on Top 30 / 31-100 breaks and undercuts; 30% and 50%, 40 and 120 sessions beside it).
  LISTS    Top 30 and ranks 31-100, all within 4 ATR of the 50-day (`now` in the trade table). Undercuts: 21EMA rising, stop <= 1 ATR.
  EXIT     the app's current rules (r_eng_no2c); 50-day exit beside it.
  LUCK     flip_luck by quarter: the reading barely changes from one day to the next, so trades weeks apart aren't separate evidence.

Rerun (build in analyze_spy_linked.py; this ~1 min):
    python3 scripts/analyze_leaders_linked.py --cache /tmp/bars10y --app /tmp/ee_app/top100 --md knowledge/entries_exits/leaders_linked.md
Study: knowledge/leaders-linked-study-2026-12.md. Research only.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import eval_harness as eh  # noqa: E402
import market_state as ms  # noqa: E402
from analyze_big_volume import APP, drop_top  # noqa: E402
from analyze_rank_volume import app_list  # noqa: E402
from analyze_spy_linked import DRUG, LINKED, undercuts  # noqa: E402
from recheck_rule_search import flip_luck, ids, pct  # noqa: E402

LEVEL = 0.4      # share of the Top 30 that is linked for the sign to be on
RUNS = 1000
GROUPS = {
    "Breakouts": {"pdh": "Prior-day-high break", "hh20": "20-day-high break", "rmvp_coil": "RMVP coil break", "brk_e9_pdl": "Base break, under the 9EMA", "brk_e21_pdl": "Base break, under the 21EMA", "on_e9": "Break after sitting on the 9EMA", "on_e21": "Break after sitting on the 21EMA"},
    "Undercuts (same day)": {"uar_pdl": "Prior low U&R", "uar_e9": "9EMA U&R", "uar_e21": "21EMA U&R", "uar_s50": "50-day U&R"},
    "Reclaims (1-20 closes under)": {"rec_e9_lod": "9EMA reclaim", "rec_e21_lod": "21EMA reclaim"},
    "Pullbacks that hold": {"tag_e9": "9EMA tag", "tag_e21": "21EMA tag", "tag_s50": "50-day tag", "fib": "Fibonacci pullback", "gap_test": "Gap tested and held", "gap_ur": "Gap undercut and reclaimed"},
    "Other": {"rs_nhbp": "RS line high before price", "rs_up": "RS line back over its 21EMA", "cluster": "Close over tight 9/21/50", "macd_up": "MACD cross", "rsi50": "RSI over 50", "w10": "10-week reclaim"},
    "Control": {"any": "Every close, no setup"},
}


def share_linked(R: pd.DataFrame, bench: pd.Series, on: pd.DataFrame, n: int = 60, level: float = LINKED) -> pd.Series:
    """PURE. Per session, the share of the list whose n-session correlation with the benchmark is at or over level."""
    return (R.rolling(n).corr(bench).where(on) >= level).sum(axis=1) / on.sum(axis=1).replace(0, np.nan)


def runs(flag: np.ndarray) -> int:
    """PURE. How many separate stretches a sign was on."""
    f = np.asarray(flag, bool)
    return int((f & ~np.r_[False, f[:-1]]).sum())


def pullback(close: pd.Series) -> pd.Series:
    """PURE. The Billboard's QQQ pullback sign on every bar (same rule as market_state.pullback_read)."""
    since = pd.Series([np.nan if v is None else v for v in ms.sessions_since_drop(close.tolist())], close.index, dtype=float)
    return (since <= ms.PB_WINDOW) & (close > close.rolling(ms.MS_SMA200_LEN).mean())


def by_stretch(r: np.ndarray, day: np.ndarray, flag: np.ndarray) -> dict:
    """PURE. The gap with whole stretches of the sign taken out. day = each trade's place in flag (the evening before)."""
    f = np.asarray(flag, bool)
    no = np.cumsum(f & ~np.r_[False, f[:-1]])
    on = f[day]
    off, g = r[~on].mean(), pd.Series(r[on]).groupby(no[day][on])
    best = (g.sum() - g.size() * r[~on].mean()).sort_values(ascending=False).index
    gap = lambda drop: float(r[on][~np.isin(no[day][on], list(drop))].mean() - off)  # noqa: E731
    return {"gap": gap([]), "b1": gap(best[:1]), "b3": gap(best[:3]), "bw3": gap([*best[:3], *best[-3:]]), "ahead": int((g.mean() > off).sum()), "n": len(best), "starts": [int(np.argmax(no == k)) for k in best[:3]]}


def read(d: pd.DataFrame, m: np.ndarray, luck_runs: int = RUNS, col: str = APP) -> dict:
    """PURE. On against off: R, eras, years ahead, luck by quarter."""
    r, e, y = d[col].to_numpy(float), (d.year >= 2022).to_numpy(), d.year.to_numpy()
    av = lambda z: float(r[z].mean()) if z.sum() >= 20 else np.nan  # noqa: E731
    yrs = [av(m & (y == k)) > av(~m & (y == k)) for k in np.unique(y) if (m & (y == k)).sum() >= 20 and (~m & (y == k)).sum() >= 20]
    out = {"n": int(m.sum()), "on": av(m), "off": av(~m), "g0": av(m & ~e) - av(~m & ~e), "g1": av(m & e) - av(~m & e), "y": f"{sum(yrs)}/{len(yrs)}", "luck": np.nan}
    if luck_runs and m.sum() >= 20 and (~m).sum() >= 20:
        gap = lambda x: x[m].mean() - x[~m].mean()  # noqa: E731
        out["luck"] = flip_luck(gap, r - np.where(m, r[m].mean(), r[~m].mean()), gap(r), {"q": ids(y * 10 + d.date.dt.quarter.to_numpy())}, luck_runs)["q"]
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--app", type=Path, required=True)
    ap.add_argument("--md", type=Path)
    a = ap.parse_args(argv)
    from analyze_entries_exits import symbols
    from analyze_radar_stages import load_bars
    from analyze_radar_tails import ohlc_from_chart
    from theme_radar import fetch_one
    spy, qqq = (ohlc_from_chart(fetch_one(s, rng="10y", cache_dir=a.cache)) for s in ("SPY", "QQQ"))
    F = {k: v.reindex(spy.index) for k, v in load_bars(a.cache, [s for s in symbols() if s not in ("SPY", "QQQ")], "10y").items()}
    C = F["close"].ffill()
    R, b = C.pct_change(fill_method=None), spy["close"].pct_change()
    lists = {n: app_list(F, n).fillna(False).astype(bool) for n in (30, 100)}
    S = {f"{w}s": share_linked(R, b, lists[30], w) for w in (40, 60, 120)} | {"100": share_linked(R, b, lists[100])}
    q = qqq["close"].reindex(C.index).ffill()
    M = pd.DataFrame({"s": S["60s"], "s40": S["40s"], "s120": S["120s"], "s100": S["100"], "vol": b.rolling(20).std() * 252 ** .5 * 100, "pull": pullback(q), "a200": q > q.rolling(200).mean()})
    T = pd.read_pickle(a.app / "trades.pkl")
    T = T[T.now]
    names = {k: (g, n) for g, v in GROUPS.items() for k, n in v.items()}
    T = T[T.setup.isin(list(names))]
    D = pd.concat([T[~T.setup.str.startswith("uar")], T[T.setup.str.startswith("uar") & T.e21_up & (T.stop_atr <= 1)]])
    D = D.sort_values(["date", "sym", "setup"], kind="stable").reset_index(drop=True)
    assert (C.index.get_indexer(D.date) == D.j).all(), "trades.pkl was built on other bars"
    row, col = D.j.to_numpy(), C.columns.get_indexer(D.sym)
    D["top30"] = lists[30].to_numpy()[row - 1, col]
    D["c60"] = R.rolling(60).corr(b).to_numpy()[row - 1, col]
    D["beta"] = (R.rolling(60).cov(b)).to_numpy()[row - 1, col] / b.rolling(60).var().to_numpy()[row - 1]
    for k in M:
        D[k] = M[k].to_numpy()[row - 1]
    cl, sp = np.vstack([C.to_numpy(), np.full((20, C.shape[1]), np.nan)]), np.append(spy["close"].to_numpy(), [np.nan] * 20)
    D["f20"], D["m20"] = (cl[row + 20, col] / D.entry - 1) * 100, (sp[row + 20] / sp[row] - 1) * 100
    Hw, Lw = (eh.fwd_window(F[k].to_numpy(), row, col, 20) for k in ("high", "low"))
    D["race"] = np.where(np.isfinite(Hw[:, 19]), eh.barrier_race(Hw, Lw, D.entry, D.atr, 2, 1) == 1, np.nan)
    D = D[D.s.notna()].reset_index(drop=True)

    f = lambda v, p="{:+.2f}": p.format(v) if np.isfinite(v) else "–"  # noqa: E731
    out = ["# How many leaders follow SPY, as a market sign", "", f"Generated by `scripts/analyze_leaders_linked.py`. On = {LEVEL:.0%} or more of the Top 30 have a 60-session correlation with SPY of {LINKED} or more, read the evening before. App's exits. Luck = share of {RUNS:,} runs where results flipped by whole quarters make a gap this big.", ""]
    head = "| Entry | Trades on | On | Off | Gap before 2022 / since | Years ahead | Luck | 50-day exit on / off |"

    def add(n, d, m, k=RUNS):
        m = np.asarray(m, bool)
        g, x = read(d, m, k), read(d, m, 0, "r_s50a")
        out.append(f"| {n} | {g['n']:,} | {f(g['on'])} | {f(g['off'])} | {f(g['g0'])} / {f(g['g1'])} | {g['y']} | {pct(g['luck'], RUNS) if np.isfinite(g['luck']) else '–'} | {f(x['on'])} / {f(x['off'])} |")
    bands = (("Top 30", D.top30), ("Ranks 31-100", ~D.top30))
    for lab, z in bands:
        out += [f"## A. Every entry, {lab}", "", head, "|---|" + "---|" * 7]
        for g, v in GROUPS.items():
            for s, n in v.items():
                d = D[z & (D.setup == s)]
                add(f"{n} ({g.split(' (')[0].lower()})", d, d.s >= LEVEL)
        out.append("")
    und = undercuts(T)
    key = pd.MultiIndex.from_frame(und[["sym", "date", "setup"]])
    one = pd.MultiIndex.from_frame(D[["sym", "date", "setup"]]).isin(key)      # one undercut per stock-day
    kinds = {"Prior-day-high breaks": D.setup == "pdh", "Undercuts, all four": pd.Series(one, D.index), "Every close": D.setup == "any"}
    out += ["## B. Neighbours (on = the row's rule)", "", head, "|---|" + "---|" * 7]
    for n, k in kinds.items():
        for lab, z in bands:
            d = D[k & z]
            for t, c, v in (("30%", "s", .3), ("40%", "s", .4), ("50%", "s", .5), ("40 sessions, 40%", "s40", .4), ("120 sessions, 40%", "s120", .4), ("share of the Top 100, 40%", "s100", .4)):
                add(f"{n}, {lab}: {t}", d, d[c] >= v, 400)
    out += ["", "## C. Why: what changes when it's on", "", "20 sessions after the entry: the stock's move, SPY's move, and the stock's move beyond its beta times SPY's.", "",
            "| Entry | Sign | Trades | Win | 5R+ | 10R+ | Average win / loss | +2 ATR before -1 | Stock 20d | SPY 20d | Beyond beta | SPY up after 20d |", "|---|" + "---|" * 11]
    for n, k in kinds.items():
        for lab, z in bands:
            for t, w in (("On", D.s >= LEVEL), ("Off", D.s < LEVEL)):
                d = D[k & z & w]
                r = d[APP]
                out.append(f"| {n}, {lab} | {t} | {len(d):,} | {(r > 0).mean():.0%} | {(r >= 5).mean():.1%} | {(r >= 10).mean():.1%} | {r[r > 0].mean():+.1f} / {r[r <= 0].mean():+.2f} | {d.race.mean():.0%} | {d.f20.mean():+.1f}% | {d.m20.mean():+.1f}% | {(d.f20 - d.beta * d.m20).mean():+.1f}% | {(d.m20 > 0).sum() / d.m20.notna().sum():.0%} |")
    days = M.dropna(subset=["s"]).loc["2018":]
    fw = (spy["close"].shift(-20) / spy["close"] - 1).reindex(days.index) * 100
    on = (days.s >= LEVEL).to_numpy()
    out += ["", f"SPY itself, every evening since 2018: next 20 sessions {fw[on].mean():+.1f}% with it on ({on.sum()} evenings in {runs(on)} stretches), {fw[~on].mean():+.1f}% off. On {on.mean():.0%} of evenings. By year: " + ", ".join(f"{y} {g:.0%}" for y, g in (days.s >= LEVEL).groupby(days.index.year).mean().items()) + f". Latest {days.index[-1]:%Y-%m-%d}: {days.s.iloc[-1]:.0%}.",
            "", "## D. The stock and the day together: R (trades)", "", "Stock follows SPY = 0.5 or more; on its own = under 0.2.", "", "| Set | Sign | Follows SPY | Between | On its own |", "|---|---|---|---|---|"]
    for n, k in list(kinds.items())[:2]:
        for lab, z in bands:
            for t, w in (("On", D.s >= LEVEL), ("Off", D.s < LEVEL)):
                d = D[k & z & w]
                out.append(f"| {n}, {lab} | {t} | " + " | ".join(f"{f(d[APP][x].mean())} ({int(x.sum()):,})" for x in (d.c60 >= .5, (d.c60 >= .2) & (d.c60 < .5), d.c60 < .2)) + " |")
    out += ["", "## E. Is it one of the market reads we already have? On against off inside each", "", head, "|---|" + "---|" * 7]
    cut = {"Market up (owner's rule)": D.m_my_up.astype(bool), "Market not up": ~D.m_my_up.astype(bool), "QQQ pullback sign on": D["pull"].astype(bool), "QQQ pullback sign off": ~D["pull"].astype(bool), "QQQ above its 200-day": D.a200.astype(bool), "QQQ under its 200-day": ~D.a200.astype(bool),
           "Calm market (SPY 20-day volatility under 13)": D.vol < 13, "Volatility 13-20": (D.vol >= 13) & (D.vol < 20), "Volatility 20+": D.vol >= 20, "Without 2020": D.year != 2020}
    for n, k in list(kinds.items())[:2]:
        for lab, z in bands:
            for t, w in cut.items():
                d = D[k & z & w]
                add(f"{n}, {lab}: {t}", d, d.s >= LEVEL, 400)
    out += ["", "## F. By year: on / off (trades on)", "", "| Year | " + " | ".join(f"{n}, {lab}" for n in list(kinds)[:2] for lab, _ in bands) + " |", "|---|" + "---|" * 4]
    for y, g in D.groupby("year"):
        cells = []
        for k in list(kinds.values())[:2]:
            for _, z in bands:
                d = g[k[g.index] & z[g.index]]
                m = d.s >= LEVEL
                cells.append(f"{f(d[APP][m].mean())} / {f(d[APP][~m].mean())} ({int(m.sum()):,})")
        out.append(f"| {y} | " + " | ".join(cells) + " |")
    r1 = R.abs().rolling(60)
    D["jump"] = (r1.max() / r1.sum()).to_numpy()[D.j.to_numpy() - 1, C.columns.get_indexer(D.sym)] * 100
    out += ["", "## G. Why: the stock itself (drug, biotech and diagnostics stocks left out, as on the Picks mark)", "", "Biggest day = the largest single move's share of all the movement in the 60 sessions the correlation is read from.", "",
            "| Set | Correlation with SPY | Trades | R | Win | 5R+ | Average win / loss | +2 ATR before -1 | Stock 20d: mean / median | Beyond beta 20d | Biggest day | Stop, in ATR |", "|---|" + "---|" * 11]
    for n, k in list(kinds.items())[:2]:
        for lab, z in bands:
            for t, w in (("Under 0.2", D.c60 < .2), ("0.2-0.5", (D.c60 >= .2) & (D.c60 < .5)), ("0.5+", D.c60 >= .5)):
                d = D[k & z & w & ~D.industry.isin(DRUG)]
                r = d[APP]
                out.append(f"| {n}, {lab} | {t} | {len(d):,} | {r.mean():+.2f} | {(r > 0).mean():.0%} | {(r >= 5).mean():.1%} | {r[r > 0].mean():+.1f} / {r[r <= 0].mean():+.2f} | {d.race.mean():.0%} | {d.f20.mean():+.1f}% / {d.f20.median():+.1f}% | {(d.f20 - d.beta * d.m20).mean():+.1f}% | {d.jump.mean():.0f}% | {d.stop_atr.median():.2f} |")
    out += ["", "In thirds by biggest day (calmest, middle, jumpiest), R of trades under 0.2:", ""]
    for n, k in list(kinds.items())[:2]:
        for lab, z in bands:
            d = D[k & z & ~D.industry.isin(DRUG)]
            t = pd.qcut(d.jump, 3, labels=False)
            out.append(f"- {n}, {lab}: " + " / ".join(f(d[APP][(t == i) & (d.c60 < .2)].mean()) for i in range(3)))
    flag = (M.s >= LEVEL).to_numpy()
    out += ["", "## H. By stretch: does it rest on a few of them?", "", "Gap = on minus off, in R. A stretch = evenings in a row with it on.", "", "| Set | All | Without the best stretch | Without the best 3 | Without the best 3 and worst 3 | Stretches ahead of off | The best 3 started |", "|---|---|---|---|---|---|---|"]
    for n, k in kinds.items():
        for lab, z in bands:
            d = D[k & z]
            x = by_stretch(d[APP].to_numpy(float), d.j.to_numpy() - 1, flag)
            out.append(f"| {n}, {lab} | {f(x['gap'])} | {f(x['b1'])} | {f(x['b3'])} | {f(x['bw3'])} | {x['ahead']} of {x['n']} | " + ", ".join(f"{C.index[i]:%Y-%m-%d}" for i in x["starts"]) + " |")
    past = ((spy["close"] / spy["close"].shift(60) - 1) * 100).reindex(days.index)
    out += ["", f"SPY's 60 sessions before an evening with it on: {past[on].mean():+.1f}% on average; with it off {past[~on].mean():+.1f}%.",
            "", "## I. How much of the gap is SPY's? (50-day exit)", "", "Hedged = each trade's R less its beta times SPY's move over the same hold. Beta is fixed at entry, so this is approximate. Median = the middle trade's 20-session move beyond beta.", "",
            "| Set | Gap | Hedged gap | Median beyond beta: on / off |", "|---|---|---|---|"]
    px = spy["close"].to_numpy()
    for n, k in kinds.items():
        for lab, z in bands:
            d = D[k & z].dropna(subset=["hold_s50", "beta", "r_s50"])
            j, m = d.j.to_numpy(), (d.s >= LEVEL).to_numpy()
            part = d.beta.to_numpy() * (px[j + d.hold_s50.to_numpy(int)] / px[j] - 1) * d.entry.to_numpy() / (d.entry - d.stop + .02 * d.atr).to_numpy()
            r, bb = d.r_s50.to_numpy(float), (d.f20 - d.beta * d.m20).to_numpy()
            out.append(f"| {n}, {lab} | {f(r[m].mean() - r[~m].mean())} | {f((r - part)[m].mean() - (r - part)[~m].mean())} | {np.nanmedian(bb[m]):+.2f}% / {np.nanmedian(bb[~m]):+.2f}% |")
    out += ["", "Without the three best stocks, on / off: " + "; ".join(f"{n}, {lab} {f(drop_top(D[k & z & (D.s >= LEVEL)], 3, APP))} / {f(drop_top(D[k & z & (D.s < LEVEL)], 3, APP))}" for n, k in list(kinds.items())[:2] for lab, z in bands) + "."]
    body = "\n".join(out) + "\n"
    if a.md:
        a.md.write_text(body)
    print(body)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
