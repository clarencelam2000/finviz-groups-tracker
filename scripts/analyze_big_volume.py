"""analyze_big_volume.py — do breakouts in stocks trading $1B+ a day pay more? (BIG-VOLUME-BREAKOUT, 2026-12-24)

RANK-VOLUME found it on ONE entry of ONE list: Top 30 prior-day-high breaks, +0.69 vs +0.05R. This asks whether it holds where it wasn't found.
  ENTRIES  pdh   break of the prior day's high (where it was found)     hh20  break of the 20-day high
           base  break of a base's high, after closes under the 9EMA, 21EMA or 50-day     coil  break of an RMVP coil's high
           All: buy stop, filled at the level or the open, stop = the prior day's low. One row per stock-day and entry.
  STOCKS   top30 = the app's Top 30 the evening before; r31 = ranked 31-50; off = in the top 50 within 25 sessions, not now.
  YES      20-session average dollar volume >= $1B the evening before.
FRESH = every r31 and off trade: other stock-days, though the same stocks can appear on other dates. The Top 30's other entries are NOT fresh
(a 20-day high also breaks the prior day's high), so they are read beside it, not as proof.
PASS, written before the run: yes beats no on at least two of the three other entries AND on r31 pdh, same sign before 2022 and since on
r31 + off pooled, still ahead of the same day's other breakouts, and still ahead without its top three stocks.
Beside R (eval harness § 7): +2 before -1 ATR, 20-session return over QQQ, a new 252-day high within 20 sessions, closes under the entry-day
low within 5, still in the RS top 50 after 20 / 65 sessions, trades a month. Exits: the app's (`eng_no2c`), 50-day, 21EMA.
Added after the first read (so leads, not passes): H calm stocks, I a breakout that closes back under its entry, J buying the close instead, K stocks that move with SPY.
Also every feature in feature_library.py on Top 30 prior-day-high breaks and on the $1B+ ones alone.

Rerun (build ~5 min, this ~3 min):
    python3 scripts/analyze_entries_exits.py build --app-list --top 50 --cache /tmp/bars10y --out /tmp/ee_app/top50
    python3 scripts/analyze_big_volume.py --cache /tmp/bars10y --app /tmp/ee_app/top50 --md knowledge/entries_exits/big_volume.md --log
Study: knowledge/big-volume-breakout-2026-12.md. Research only.
"""
from __future__ import annotations

import argparse
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_feature_split as fs  # noqa: E402
import eval_harness as eh  # noqa: E402
import feature_library as fl  # noqa: E402
from analyze_rank_volume import HEAD, app_list, line  # noqa: E402
from shortlist_rules import score  # noqa: E402

STUDY = "BIG-VOLUME-BREAKOUT 2026-12-24"
RUNS = 10000             # 200 features: at least 50 shuffles each
BIG = 1000               # $M a day
BANDS = [0, 100, 250, 500, 1000, 2000, 4000, np.inf]
ENTRY = {"pdh": "Prior-day-high break", "hh20": "20-day-high break", "base": "Base break (9EMA, 21EMA or 50-day)", "coil": "RMVP coil break"}
WHO = {"top30": "Top 30", "r31": "Ranked 31-50", "off": "Off the list"}
APP = "r_eng_no2c"
_X = None


def breakouts(T: pd.DataFrame) -> pd.DataFrame:
    """PURE. The four entries, one row per stock-day and entry (a base under two averages counts once)."""
    kind = {"pdh": "pdh", "hh20": "hh20", "rmvp_pdl": "coil", "brk_e9_pdl": "base", "brk_e21_pdl": "base", "brk_s50_pdl": "base"}
    d = T[T.setup.isin(kind)]
    d = d.assign(kind=d.setup.map(kind)).sort_values(["date", "sym", "setup"], kind="stable")
    return d.drop_duplicates(["sym", "date", "kind"]).reset_index(drop=True)


def drop_top(d: pd.DataFrame, k: int, col: str = APP) -> float:
    """PURE. R a trade without the k stocks that made the most R."""
    best = d.groupby("sym")[col].sum().nlargest(k).index
    return float(d.loc[~d.sym.isin(best), col].mean())


def pair(d: pd.DataFrame, yes: np.ndarray, col: str = APP) -> dict:
    """PURE. yes against no: R, eras, same day's others, without the top stocks of each side."""
    r, e = d[col].to_numpy(float), (d.year >= 2022).to_numpy()
    f = lambda m: float(r[m].mean()) if m.any() else np.nan  # noqa: E731
    z = score(r, d.j.to_numpy(), d.j.to_numpy() // 21, d.year.to_numpy(), e.astype(int), yes) if 1 < yes.sum() < len(d) else None
    return {"n": int(yes.sum()), "yes": f(yes), "no": f(~yes), "gap0": f(yes & ~e) - f(~yes & ~e), "gap1": f(yes & e) - f(~yes & e), "same_day": z["gap"] if z else np.nan,
            "years": f"{z['years']}/{z['of']}" if z else "-", "top3_yes": drop_top(d[yes], 3, col), "top3_no": drop_top(d[~yes], 3, col)}


def exit_50(o, low, c, s50, j: int, stop: float, hold: int = 120) -> float:
    """PURE. Exit price of a trade alive at the close of bar j: the stop (a gap = the open) or a close under the 50-day once it has closed over it
    since the entry, else the last close (analyze_entries_exits' s50a)."""
    end, armed = min(len(c) - 1, j + hold), c[j] > s50[j]
    for k in range(j + 1, end + 1):
        if low[k] <= stop:
            return min(o[k], stop)
        armed = armed or c[k] > s50[k]
        if armed and c[k] < s50[k]:
            return c[k]
    return c[end]


def low_first(D: pd.DataFrame, o, low, c, s50, row, col) -> tuple[np.ndarray, np.ndarray, float]:
    """PURE. 50-day-exit R of (the break buyer if the low came BEFORE the entry on days that touched both, the close buyer on every close over the
    entry), and the share of a 1-in-40 sample where exit_50 disagrees with the table. A two-sided day is certainly stopped when it was bought
    at the open or closed at or under the stop. The close buyer doesn't depend on the order inside the day; NaN where it never buys."""
    brk, late = D.r_s50a.to_numpy(float).copy(), np.full(len(D), np.nan)
    slip, bad = .02 * D.atr.to_numpy(), []
    for n, (i, j, en, st, al) in enumerate(zip(col, row, D.entry, D.stop, D.alive)):
        over = c[j, i] > en
        maybe = not al and o[j, i] < en and c[j, i] > st
        if not (over or maybe or n % 40 == 0):
            continue
        px = exit_50(o[:, i], low[:, i], c[:, i], s50[:, i], j, st) if over or maybe or al else np.nan
        r = (px - en - 2 * slip[n]) / (en + slip[n] - st)
        if al and n % 40 == 0:
            bad.append(abs(r - brk[n]) > 1e-6)
        if maybe:
            brk[n] = r
        if over:
            late[n] = (px - c[j, i] - 2 * slip[n]) / (c[j, i] + slip[n] - st)
    return brk, late, float(np.mean(bad)) if bad else 0.0


def at_the_close(d: pd.DataFrame) -> pd.DataFrame:
    """PURE. The entry day's close, in R. `red` = not stopped that day and closed at or under the entry; `now_r` = R if sold right there; `late` = R of a
    trade bought at that close instead (same stop, 50-day exit, so exact: that exit never looks at the entry price). A day that went under
    the stop counts as stopped, since daily bars can't say which came first."""
    slip = .02 * d.atr
    risk, risk2 = d.entry + slip - d.stop, d.close + slip - d.stop
    alive = d.low > d.stop
    out = pd.DataFrame({"alive": alive, "red": alive & (d.close <= d.entry), "now_r": ((d.close - d.entry - 2 * slip) / risk).where(alive)})
    out["late"] = ((d.r_s50a * risk + d.entry - d.close) / risk2).where(alive)
    return out


def _family(f):
    return f, *fl.read(_X[0], f, _X[1], _X[2])


def _luck(job):
    k, ex, r, yr, hi, lo = job
    return k, ex, fs.split_all(r, yr, hi, lo, runs=RUNS)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--app", type=Path, required=True)
    ap.add_argument("--md", type=Path)
    ap.add_argument("--log", action="store_true")
    a = ap.parse_args(argv)
    global _X
    from analyze_entries_exits import symbols
    from analyze_radar_stages import load_bars
    from analyze_radar_tails import ohlc_from_chart
    from price_history import yahoo_symbol
    from theme_radar import fetch_one, load_baskets
    ix = {s: ohlc_from_chart(fetch_one(s, rng="10y", cache_dir=a.cache)) for s in ("SPY", "QQQ")}
    F = {k: v.reindex(ix["SPY"].index) for k, v in load_bars(a.cache, [s for s in symbols() if s not in ix], "10y").items()}
    C = F["close"].ffill()
    D = breakouts(pd.read_pickle(a.app / "trades.pkl"))
    assert (C.index.get_indexer(D.date) == D.j).all(), "trades.pkl was built on other bars"
    col, row = C.columns.get_indexer(D.sym), D.j.to_numpy()
    on30, on50 = (app_list(F, n).fillna(False).to_numpy(bool) for n in (30, 50))
    D["who"] = np.where(on30[row - 1, col], "top30", np.where(D.now, "r31", "off"))
    assert on50[row - 1, col][D.now].all(), "a top 50 trade that isn't on the rebuilt list"
    D["big"] = D.dvol >= BIG
    x0 = fl.context(F, ix["SPY"], ix["QQQ"], {}, {})
    # path and leadership facts
    H, L, Cn = (F[k].to_numpy() for k in ("high", "low", "close"))
    Hw, Lw, Cw = (eh.fwd_window(X, row, col, 20) for X in (H, L, Cn))
    D["race"] = eh.barrier_race(Hw, Lw, D.entry, D.atr, 2, 1) == 1
    with np.errstate(all="ignore"):
        q = ix["QQQ"]["close"].reindex(C.index).ffill().to_numpy()
        q20 = np.append(q, [np.nan] * 20)[row + 20] / q[row] - 1           # QQQ from that day's close; the stock from its entry
        D["x20"] = (Cw[:, 19] / D.entry - 1 - q20) * 100
        hi = F["high"].rolling(252, min_periods=60).max().to_numpy()[row - 1, col]
        D["newhi"] = np.where(np.isfinite(Hw[:, 19]), np.nanmax(Hw, axis=1) > hi, np.nan)
        D["squat"] = np.where(np.isfinite(Cw[:, 4]), (Cw[:, :5] < L[row, col][:, None]).any(axis=1), np.nan)
    D["close"], D["low"] = C.to_numpy()[row, col], np.fmin(L[row, col], C.to_numpy()[row, col])
    D["calm"] = (lambda q: q / q.rolling(50, min_periods=30).mean())(x0.A / x0.C).to_numpy()[row - 1, col]
    D = D.join(at_the_close(D))
    cn, on_, lw, s5 = C.to_numpy(), F["open"].ffill().to_numpy(), F["low"].fillna(C).to_numpy(), C.rolling(50, min_periods=50).mean().to_numpy()
    kind, late, bad = low_first(D, on_, lw, cn, s5, row, col)
    assert bad < .01, f"exit_50 disagrees with the trade table on {bad:.1%}"
    D["kind_r"], D["late_all"] = kind, late
    pad = np.vstack([on50.astype(float), np.full((65, on50.shape[1]), np.nan)])
    D["lead20"], D["lead65"] = pad[row + 20, col], pad[row + 65, col]

    f = lambda v, p="{:+.2f}": p.format(v) if np.isfinite(v) else "–"  # noqa: E731
    out = ["# $1B+ a day on breakouts", "", "Generated by `scripts/analyze_big_volume.py`. Yes = $1B+ a day (20-session average) the evening before. App's exits unless named. Same day = against that day's other trades of the row's set.", "",
           "## A. Every entry, every group of stocks", "", "| Entry | Stocks | $1B+ trades | $1B+ | Under | Gap before 2022 / since | Gap to same day (years ahead) | Without top 3 stocks: $1B+ / under | 50-day exit | 21EMA exit |", "|---|---|---|---|---|---|---|---|---|---|"]
    def add(n, w, d):
        g, x5, x2 = (pair(d, d.big.to_numpy(), c) for c in (APP, "r_s50a", "r_e21"))
        out.append(f"| {n} | {w} | {g['n']:,} | {f(g['yes'])} | {f(g['no'])} | {f(g['gap0'])} / {f(g['gap1'])} | {f(g['same_day'])} ({g['years']}) | {f(g['top3_yes'])} / {f(g['top3_no'])} | {f(x5['yes'])} / {f(x5['no'])} | {f(x2['yes'])} / {f(x2['no'])} |")
    for k, n in ENTRY.items():
        for w, t in WHO.items():
            add(n, t, D[(D.kind == k) & (D.who == w)])
        add(n, "Fresh: 31-50 and off", D[(D.kind == k) & (D.who != "top30")])
    p = D[D.kind == "pdh"]
    hh = pd.MultiIndex.from_frame(p[["sym", "date"]]).isin(pd.MultiIndex.from_frame(D[D.kind == "hh20"][["sym", "date"]]))
    for w in ("top30", "r31"):
        add("Prior-day high, day also broke the 20-day high", WHO[w], p[(p.who == w) & hh])
        add("Prior-day high, day did not", WHO[w], p[(p.who == w) & ~hh])
    out += ["", "## B. The dose: $M a day"]
    for k, w in (("pdh", ["top30"]), ("hh20", ["top30"]), ("pdh", ["r31", "off"]), ("hh20", ["r31", "off"])):
        d = D[(D.kind == k) & D.who.isin(w)]
        v = d.dvol.to_numpy()
        out += ["", f"### {ENTRY[k]}: {' and '.join(WHO[x] for x in w)}", "", f"| | {HEAD}"]
        out += [f"| {lo}{'-' + str(hi) if np.isfinite(hi) else '+'} | {line(d, (v >= lo) & (v < hi))} |" for lo, hi in zip(BANDS, BANDS[1:])]
        out += [f"| {c}+ | {line(d, v >= c)} |" for c in (500, 750, 1000, 1500, 2000)]
    out += ["", "## C. By year, prior-day-high breaks: R a trade (trades)", "", "| Year | Top 30, $1B+ | Top 30, under | Fresh, $1B+ | Fresh, under |", "|---|---|---|---|---|"]
    for y, g in p.groupby("year"):
        cell = lambda m: f"{f(g[APP][m].mean())} ({int(m.sum()):,})"  # noqa: E731, B023
        out.append(f"| {y} | " + " | ".join(cell(m) for m in ((g.who == "top30") & g.big, (g.who == "top30") & ~g.big, (g.who != "top30") & g.big, (g.who != "top30") & ~g.big)) + " |")
    out += ["", "## D. Beyond R", "", "| Entry | Stocks | | Trades | Win | 5R+ | 10R+ | Median R | +2 ATR before -1 | 20 sessions vs QQQ: mean / median | New 252-day high in 20 | Closed under the day's low in 5 | In the RS top 50 after 20 / 65 | Longest losing run | Trades a month |", "|---|" + "---|" * 14]
    months = D.date.dt.to_period("M").nunique()
    for k in ("pdh", "hh20"):
        for w, lab in ((["top30"], "Top 30"), (["r31", "off"], "Fresh")):
            for b in (True, False):
                d = D[(D.kind == k) & D.who.isin(w) & (D.big == b)]
                z = eh.distribution(d[APP], years=d.year, dates=d.date)
                out.append(f"| {ENTRY[k]} | {lab} | {'$1B+' if b else 'Under'} | {len(d):,} | {(d[APP] > 0).mean():.0%} | {z['share_5r'] if z['share_5r'] > 1 else z['share_5r'] * 100:.1f}% | {(d[APP] >= 10).mean():.1%} | {d[APP].median():+.2f} | {d.race.mean():.0%} | {d.x20.mean():+.1f}% / {d.x20.median():+.1f}% | {d.newhi.mean():.0%} | {d.squat.mean():.0%} | {d.lead20.mean():.0%} / {d.lead65.mean():.0%} | {z['streak']} | {len(d) / months:.0f} |")
    # what else could explain it
    out += ["", "## E. Is it the volume, or something that comes with it? Prior-day-high breaks, all stocks of the top 50 and off", "", "| Same slice | $1B+ trades | $1B+ | Under | Gap before 2022 / since |", "|---|---|---|---|---|"]
    up = p.m_my_up.to_numpy(bool)
    cuts = {"Stop within 0.5 ATR": p.stop_atr <= .5, "Stop 0.5-1 ATR": (p.stop_atr > .5) & (p.stop_atr <= 1), "Stop over 1 ATR": p.stop_atr > 1, "Stop 0.1 ATR or more": p.stop_atr >= .1, "ADR under 4%": p.adr < 4, "ADR 4-6%": (p.adr >= 4) & (p.adr < 6), "ADR 6%+": p.adr >= 6,
            "RS 98+": p.rs >= 98, "RS under 98": p.rs < 98, "Market up (owner's rule)": up, "Market not up": ~up}
    for n, m in cuts.items():
        g = pair(p[m], p[m].big.to_numpy())
        out.append(f"| {n} | {g['n']:,} | {f(g['yes'])} | {f(g['no'])} | {f(g['gap0'])} / {f(g['gap1'])} |")
    out += ["", "## F. Who made it", ""]
    for w, lab in ((["top30"], "Top 30"), (["r31", "off"], "Fresh")):
        d = p[p.who.isin(w) & p.big]
        t = d.groupby("sym")[APP].agg(["sum", "size"]).sort_values("sum", ascending=False)
        out.append(f"- {lab}, {len(t)} stocks, {(t['sum'] > 0).mean():.0%} of them ahead: " + ", ".join(f"{s} {z['sum']:+.0f}R ({int(z['size'])})" for s, z in t.head(8).iterrows()) + f". Without the top 1 / 3 / 5: {drop_top(d, 1):+.2f} / {drop_top(d, 3):+.2f} / {drop_top(d, 5):+.2f}R.")
        x = d.sort_values(APP, ascending=False).head(4)
        out.append("  - Largest: " + "; ".join(f"{r.sym} {r.date:%Y-%m-%d} {getattr(r, APP):+.0f}R, stop {r.stop_atr:.2f} ATR" for r in x.itertuples()))
    # every feature
    ind = {k: {g: list(dict.fromkeys(yahoo_symbol(t) for t in v)) for g, v in b.items()} for k, b in load_baskets().items()}
    splits = {}
    for s in C.columns:
        ev = fetch_one(s, rng="10y", cache_dir=a.cache)["chart"]["result"][0].get("events", {}).get("splits", {})
        splits[s] = [(pd.Timestamp(v["date"], unit="s").normalize(), v["numerator"] / v["denominator"]) for v in ev.values()]
    x = fl.context(F, ix["SPY"], ix["QQQ"], ind["industry"], ind.get("theme", {}), on_list=pd.DataFrame(on30, C.index, C.columns), splits=splits)
    A = pd.concat([p[p.who == "top30"].assign(set="pdh"), p[p.big].assign(set="pdh1b"), p[p.big & (p.who != "top30")].assign(set="pdh1b_fresh")]).sort_values(["set", "date", "sym"], kind="stable").reset_index(drop=True)
    _X = (x, A.j.to_numpy(), C.columns.get_indexer(A.sym))
    with Pool(3) as pool:
        got = list(pool.imap_unordered(_family, sorted(fl.FAMILIES, key=lambda g: g != "group")))
    meta = [(fam, n, t) for fam in fl.FAMILIES for g, v, tx in got if g == fam for n, t in tx.items()] + [("trade", n, fs.TRADE_FACTS[n]) for n in fs.TRADE_FACTS]
    vals = {n: v for _, vs, _ in got for n, v in vs.items()}
    vals |= {"stop_atr": A.stop_atr.to_numpy(), "stop_pct": A.stop_pct.to_numpy(), "same_day": A.groupby(["set", "date"]).sym.transform("size").to_numpy()}
    vals |= {n: np.full(len(A), np.nan) for n in fs.TRADE_FACTS if n not in vals}      # facts about reclaims: kept so the library page keeps their rows
    names = [n for _, n, _ in meta]
    X = np.stack([np.asarray(vals[n], float) for n in names], 1)
    X[~np.isfinite(X)] = np.nan
    keep, jobs, rows = {}, [], []
    sets = {"pdh": "Top 30 prior-day-high breaks", "pdh1b": "All $1B+ prior-day-high breaks", "pdh1b_fresh": "The $1B+ ones off the Top 30"}
    for k in sets:
        m = (A.set == k).to_numpy()
        yr = A.year[m].to_numpy()
        HL = [fs.sides(X[m, i], yr) for i in range(len(names))]
        keep[k] = (A[m], X[m], yr, np.stack([h for h, _ in HL]), np.stack([z for _, z in HL]))
        jobs += [(k, ex, A[f"r_{ex}"][m].to_numpy(), yr, *keep[k][3:]) for ex in fs.EXITS]
    with Pool(3) as pool:
        res = {(k, ex): v for k, ex, v in pool.imap_unordered(_luck, jobs)}
    for k, (d, xx, yr, up_, lo) in keep.items():
        for ex in fs.EXITS:
            r, (g, own, al) = d[f"r_{ex}"].to_numpy(), res[k, ex]
            for i, (fam, n, _) in enumerate(meta):
                h = [float(r[up_[i] & e].mean() - r[lo[i] & e].mean()) if min((up_[i] & e).sum(), (lo[i] & e).sum()) >= 20 else np.nan for e in (yr < 2022, yr >= 2022)]
                rows.append({"study": STUDY, "trades": k, "exit": ex, "family": fam, "feature": n, "n": int(up_[i].sum() + lo[i].sum()), "gap": g[i], "gap_before": h[0], "gap_since": h[1], "luck_own": own[i], "luck_all": al[i],
                             "auc_big": fs.auc(xx[:, i], r >= 5, r <= -.8), "auc_win": fs.auc(xx[:, i], r > 0, r <= 0)})
    Q = pd.DataFrame(rows)
    text = {n: t for _, n, t in meta}
    out += ["", f"## G. Every feature ({len(names)}), top fifth minus bottom fifth", "", f"{RUNS:,} shuffles. Chance alone gives about {len(names) * .05:.0f} at 5% or less per table."]
    for k, lab in sets.items():
        d, xx, yr, *_ = keep[k]
        z = Q[(Q.trades == k) & (Q.exit == "eng_no2c")]
        out += ["", f"### {lab}, app's exits: {len(d):,} trades, {(z.luck_own <= .05).sum()} features at 5% or less", "", "| Feature | Fifths, low to high | Gap | Before 2022 / since | Own luck | Luck over all |", "|---|---|---|---|---|---|"]
        for t in z.sort_values("luck_own", kind="stable").head(14).itertuples():
            out.append(f"| {text[t.feature]} (`{t.feature}`) | {' '.join(f(v) for v in fs.fifths(xx[:, names.index(t.feature)], d[APP].to_numpy(), yr))} | {f(t.gap)} | {f(t.gap_before)} / {f(t.gap_since)} | {t.luck_own:.1%} | {t.luck_all:.0%} |")
    out += ["", "## H. Calm stocks: ATR % against its own 50-day average the evening before (found in G on $1B+ trades)", "", "| Entry | Stocks | Volume | " + " | ".join(("0.8 or less", "0.8-0.9", "0.9-1.0", "1.0-1.1", "Over 1.1")) + " | 0.9 or less vs the rest: before 2022 / since | Same day (years ahead) | Without top 3 stocks |", "|---|" + "---|" * 10]
    for k in ("pdh", "hh20"):
        for w, lab in ((["top30"], "Top 30"), (["r31", "off"], "Fresh")):
            for b in (True, False):
                d = D[(D.kind == k) & D.who.isin(w) & (D.big == b)]
                g = pair(d, (d.calm <= .9).to_numpy())
                cells = [f"{f(d[APP][z].mean())} ({int(z.sum()):,})" for lo, hi in ((0, .8), (.8, .9), (.9, 1), (1, 1.1), (1.1, 99)) for z in [(d.calm > lo) & (d.calm <= hi)]]
                out.append(f"| {ENTRY[k]} | {lab} | {'$1B+' if b else 'Under'} | " + " | ".join(cells) + f" | {f(g['gap0'])} / {f(g['gap1'])} | {f(g['same_day'])} ({g['years']}) | {f(g['top3_yes'])} |")
    out += ["", "## I. The breakout closed back at or under the entry: sell at that close, or hold to the stop?", "", "Not stopped that day. App's exits after it.", "", "| Entry | Stocks | Years | Such trades | Share of all | Sold at the close | Held | Held, 50-day exit | Held: 5R+ | Years holding was better | Holding, without its top 3 stocks |", "|---|" + "---|" * 10]
    eras = {"All": D.year > 0, "Before 2022": D.year < 2022, "Since": D.year >= 2022}
    for k in ENTRY:
        for w, lab in ((["top30"], "Top 30"), (["r31", "off"], "Fresh")):
            for e, m in eras.items():
                a_ = D[(D.kind == k) & D.who.isin(w) & m]
                d = a_[a_.red]
                y = (d[APP] - d.now_r).groupby(d.year).mean()
                out.append(f"| {ENTRY[k]} | {lab} | {e} | {len(d):,} | {len(d) / len(a_):.0%} | {f(d.now_r.mean())} | {f(d[APP].mean())} | {f(d.r_s50a.mean())} | {(d[APP] >= 5).mean():.1%} | {(y > 0).sum()} of {len(y)} | {f(drop_top(d, 3))} |")
    out += ["", "## J. Buy the break, or wait and buy the close if it held?", "", "50-day exit and the same stop (the prior day's low) for both. R is measured from each entry's own price. Held = closed over the entry. Days that touched both the entry and the stop count as stopped, except in the last two columns: the break buyer if the low came first (days bought at the open or closed under the stop stay stopped), and the close buyer on every close over the entry, which no order inside the day can change.", "",
            "| Entry | Stocks | Years | Buy every break (trades) | Win | Wait for the close (trades) | Win | 5R+ break / close | Years the close was better | Without top 3 stocks: break / close | Low first: break / every close over the entry (trades) | Total R: break as counted / break, low first / close |", "|---|" + "---|" * 11]
    for k in ENTRY:
        for w, lab in ((["top30"], "Top 30"), (["r31", "off"], "Fresh")):
            for e, m in eras.items():
                d = D[(D.kind == k) & D.who.isin(w) & m]
                h = d[d.alive & ~d.red]
                y = h.groupby("year").late.mean() - d.groupby("year").r_s50a.mean()
                out.append(f"| {ENTRY[k]} | {lab} | {e} | {f(d.r_s50a.mean())} ({len(d):,}) | {(d.r_s50a > 0).mean():.0%} | {f(h.late.mean())} ({len(h):,}) | {(h.late > 0).mean():.0%} | {(d.r_s50a >= 5).mean():.1%} / {(h.late >= 5).mean():.1%} | {(y > 0).sum()} of {len(y)} | {f(drop_top(d, 3, 'r_s50a'))} / {f(drop_top(h, 3, 'late'))} | {f(d.kind_r.mean())} / {f(d.late_all.mean())} ({int(d.late_all.notna().sum()):,}) | {d.r_s50a.sum():+,.0f} / {d.kind_r.sum():+,.0f} / {d.late_all.sum():+,.0f} |")
    out += ["", "## K. Stocks that move with SPY (60-session correlation, fifths inside each year)", "", "| Entry | Stocks | Fifths, least to most linked | Closest fifth (trades) | The rest | Gap before 2022 / since | Gap to same day (years ahead) | Without top 3 stocks: closest / rest |", "|---|" + "---|" * 7]
    D["corr60"] = fl.read(x0, "strength", row, col)[0]["corr60"]
    for k in ENTRY:
        for w, lab in ((["top30"], "Top 30"), (["r31", "off"], "Fresh")):
            d = D[(D.kind == k) & D.who.isin(w)]
            cc, yr = d.corr60.to_numpy(float), d.year.to_numpy()
            g = pair(d, fs.sides(cc, yr)[0])
            out.append(f"| {ENTRY[k]} | {lab} | {' '.join(f(v) for v in fs.fifths(cc, d[APP].to_numpy(), yr))} | {f(g['yes'])} ({g['n']:,}) | {f(g['no'])} | {f(g['gap0'])} / {f(g['gap1'])} | {f(g['same_day'])} ({g['years']}) | {f(g['top3_yes'])} / {f(g['top3_no'])} |")
    D.to_pickle(a.app / "big_volume.pkl")
    pd.to_pickle({"A": A, "X": pd.DataFrame(X, columns=names), "Q": Q}, a.app / "big_volume_features.pkl")
    body = "\n".join(out) + "\n"
    if a.md:
        a.md.write_text(body)
    if a.log:
        fs.log(Q, pd.DataFrame(meta, columns=["family", "name", "text"]))
    print(body)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
