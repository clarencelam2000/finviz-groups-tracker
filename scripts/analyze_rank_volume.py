"""analyze_rank_volume.py — industry rank, dollar volume and weekly facts on the Top 30's undercuts (RANK-VOLUME, 2026-12-24)

Owner asks: "#1 industry mark - any data on #2 or 3 etc, like monotonical? Also vs just pure RS rank? Or … within the 99RS, then going by
industry mark gives extra boost?" and "check various weekly volume features too? Or weekly features in general".
  A  dose: the stock's RS place inside its Finviz industry (5+ stocks), #1, #2, #3 ...
  B  the same against pure RS: its place on the Top 30 itself, and #1 against the rest at the same place
  C  dollar volume: bands, cutoffs, a rank instead of a dollar figure, and beside #1 in industry
  D  the weekly family of feature_library.py, plus dollar volume rank, with analyze_feature_split's luck test
Trades: the app-list table (`--app-list`), rising 21EMA and stop <= 1 ATR on undercuts, the app's current exits (`eng_no2c`: no two-close
rule) and the 50-day close exit. Everything is read the evening before. Same day = against that day's other trades of the set.

Rerun (~4 min): python3 scripts/analyze_rank_volume.py --cache /tmp/bars10y --app /tmp/ee_app/top30 --md knowledge/entries_exits/rank_volume.md --log
Study: knowledge/rank-volume-study-2026-12.md. Research only.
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
import feature_library as fl  # noqa: E402
from shortlist_rules import score  # noqa: E402

STUDY = "RANK-VOLUME 2026-12-24"
RUNS = 5000              # 28 facts: at least 50 shuffles each
EXITS = {"eng_no2c": "app", "s50a": "50-day"}
UAR = ["uar_pdl", "uar_e9", "uar_s50"]
BANDS = [0, 100, 250, 500, 1000, 2000, np.inf]           # $M a day
CUTS = [250, 500, 750, 1000, 1500, 2000]
WHAT = {"u21": "Top 30, 21EMA U&R", "uar": "Top 30, prior low / 9EMA / 50-day U&R", "pdh": "Top 30, prior-day-high break",
        "off21": "Off the list, 21EMA U&R", "rec": "Off the list, reclaims"}


def trade_sets(T: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """PURE. One row per stock-day in each set; no Top 30 undercut sits in two of them."""
    ok = T[T.e21_up & (T.stop_atr <= 1)]
    u = ok[ok.setup == "uar_e21"]
    key = lambda d: pd.MultiIndex.from_frame(d[["sym", "date"]])  # noqa: E731
    more = ok[ok.now & ok.setup.isin(UAR)].sort_values("setup").drop_duplicates(["sym", "date"])
    rec = T[T.setup.isin(["rec_e9_lod", "rec_e21_lod"])].sort_values("setup").drop_duplicates(["sym", "date"])
    S = {"u21": u[u.now], "uar": more[~key(more).isin(key(u[u.now]))], "pdh": T[T.now & (T.setup == "pdh")], "off21": u[~u.now], "rec": rec[(rec.days <= 10) & rec.recent & ~rec.now]}
    return {k: d.sort_values(["date", "sym"], kind="stable").reset_index(drop=True) for k, d in S.items()}


def industry_place(score_: pd.DataFrame, groups: dict[str, list[str]], least: int = 5) -> pd.DataFrame:
    """PURE. 1 = highest unrounded RS score of its industry that evening."""
    out = pd.DataFrame(np.nan, index=score_.index, columns=score_.columns)
    for v in groups.values():
        c = [s for s in dict.fromkeys(v) if s in score_.columns]
        if len(c) >= least:
            out[c] = score_[c].rank(axis=1, ascending=False, method="min")
    return out


def app_list(F: dict[str, pd.DataFrame], n: int = 30) -> pd.DataFrame:
    """The app's Top 30 each evening, names far over their 50-day average included (analyze_entries_exits.build's `on`; the
    trades themselves are only taken within 4 ATR of it)."""
    import analyze_picks_sources as aps
    from theme_radar import trend_template
    C = F["close"]
    tt, dv = trend_template(C), (C * F["volume"]).rolling(20, min_periods=20).mean() / 1e6
    ok = (C > C.rolling(50, min_periods=50).mean()) & (dv >= aps.MIN_DOLLAR_VOL_M) & (tt["h52"] >= -aps.NEAR_HIGH_PCT) & tt["rs"].notna()
    return aps.top_n_per_row(tt["rs"] + dv.rank(axis=1, pct=True) * .5, ok, n)


def line(d: pd.DataFrame, m: np.ndarray, ex: str = "eng_no2c", pool: np.ndarray | None = None) -> str:
    """PURE. trades | R | 50-day exit R | win | 5R+ | capped at 10R | before 2022 / since | gap to the same day's others (years ahead)."""
    r, r2 = d[f"r_{ex}"].to_numpy(float), d.r_s50a.to_numpy(float)
    pool = np.ones(len(d), bool) if pool is None else pool
    q = d[pool]
    x = score(r[pool], q.j.to_numpy(), q.j.to_numpy() // 21, q.year.to_numpy(), (q.year >= 2022).to_numpy().astype(int), m[pool]) if 1 < m.sum() < pool.sum() else None
    if not m.sum():
        return "0 | | | | | | | "
    e = (d.year >= 2022).to_numpy()
    h = " / ".join(f"{r[m & p].mean():+.2f}" if (m & p).any() else "–" for p in (~e, e))
    return (f"{m.sum():,} | {r[m].mean():+.2f} | {r2[m].mean():+.2f} | {(r[m] > 0).mean():.0%} | {(r[m] >= 5).mean():.1%} | {np.minimum(r[m], 10).mean():+.2f} | {h} | "
            + (f"{x['gap']:+.2f} ({x['years']}/{x['of']})" if x else "–"))


HEAD = "Trades | R, app's exits | R, 50-day exit | Win | 5R+ | R capped at 10 | Before 2022 / since | Gap to same day (years ahead) |\n|---|---|---|---|---|---|---|---|---|"


def table(title: str, d: pd.DataFrame, rows, pool=None) -> list[str]:
    return ["", f"### {title}", "", f"| | {HEAD}", *(f"| {n} | {line(d, np.asarray(m, bool), pool=pool)} |" for n, m in rows)]


_X = None


def _family(f):
    return fl.read(_X[0], f, _X[1], _X[2])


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
    from theme_radar import fetch_one, load_baskets, rs_score
    T = pd.read_pickle(a.app / "trades.pkl")
    ix = {s: ohlc_from_chart(fetch_one(s, rng="10y", cache_dir=a.cache)) for s in ("SPY", "QQQ")}
    F = {k: v.reindex(ix["SPY"].index) for k, v in load_bars(a.cache, [s for s in symbols() if s not in ix], "10y").items()}
    C = F["close"].ffill()
    S = trade_sets(T)
    assert all((C.index.get_indexer(d.date) == d.j).all() for d in S.values()), "trades.pkl was built on other bars"
    rs = rs_score(C)
    ind = {g: [yahoo_symbol(t) for t in v] for g, v in load_baskets()["industry"].items()}
    place = industry_place(rs, ind)
    on = app_list(F)
    lst = rs.where(on).rank(axis=1, ascending=False, method="first").to_numpy()     # place among all 30, as theme_radar's `first_top`
    x = fl.context(F, ix["SPY"], ix["QQQ"], {}, {})
    big = pd.concat([d.assign(set=k) for k, d in S.items()], ignore_index=True)
    col = C.columns.get_indexer(big.sym)
    big["place"], big["spot"] = place.to_numpy()[big.j - 1, col], lst[big.j - 1, col]
    assert np.isfinite(big.spot[big.set.isin(["u21", "uar", "pdh"])]).all(), "a Top 30 trade that isn't on the rebuilt list"
    _X = (x, big.j.to_numpy(), col)
    with Pool(2) as pool:
        (wv, wt), (vv, vt) = pool.map(_family, ["weekly", "volume"])
    big["dvrank"] = np.round((1 - vv["dvol_rank"]) * (x.C * x.V).rolling(20).mean().notna().sum(axis=1).to_numpy()[big.j - 1]) + 1      # 1 = most traded that evening
    S = {k: big[big.set == k].reset_index(drop=True) for k in S}
    out = ["# Industry rank, dollar volume and weekly facts", "", "Generated by `scripts/analyze_rank_volume.py`. Gap to same day = against that day's other trades of the set.", "",
           "## A. Place inside its industry by RS", "", "Stocks whose industry has under 5 with prices are left out."]
    for k, d in S.items():
        p = d.place.to_numpy()
        out += table(WHAT[k], d, [("#1", p == 1), ("#2", p == 2), ("#3", p == 3), ("#4-5", (p >= 4) & (p <= 5)), ("#6-10", (p >= 6) & (p <= 10)), ("#11 or lower", p > 10)], pool=np.isfinite(p))
    out += ["", "## B. Against pure RS", "", "Place on the Top 30 by unrounded RS the evening before (1 = strongest stock on the list)."]
    for k in ("u21", "uar", "pdh"):
        d = S[k]
        p, s = d.place.to_numpy(), d.spot.to_numpy()
        out += table(f"{WHAT[k]}: place on the list", d, [(n, (s >= lo) & (s <= hi)) for n, lo, hi in (("Top 5", 1, 5), ("6-10", 6, 10), ("11-20", 11, 20), ("21-30", 21, 30))])
        out += table(f"{WHAT[k]}: both together", d, [(f"{n}, {w}", (s >= lo) & (s <= hi) & m) for n, lo, hi in (("Top 10 RS", 1, 10), ("RS 11-20", 11, 20), ("RS 21-30", 21, 30)) for w, m in (("#1 in industry", p == 1), ("not #1", p > 1))], pool=np.isfinite(p))
        g = d.rs.round().to_numpy() >= 99
        out += table(f"{WHAT[k]}: RS rating 99", d, [("99 and #1", g & (p == 1)), ("99, not #1", g & (p > 1)), ("Under 99 and #1", ~g & (p == 1)), ("Under 99, not #1", ~g & (p > 1))], pool=np.isfinite(p))
    out += ["", "## C. Dollar volume, 20-session average"]
    for k, d in S.items():
        v = d.dvol.to_numpy()
        out += table(f"{WHAT[k]}: bands, $M", d, [(f"{lo}-{hi}" if np.isfinite(hi) else f"{lo}+", (v >= lo) & (v < hi)) for lo, hi in zip(BANDS, BANDS[1:])])
    for k in ("u21", "uar", "pdh"):
        d = S[k]
        v, p, n = d.dvol.to_numpy(), d.place.to_numpy(), d.dvrank.to_numpy()
        out += table(f"{WHAT[k]}: cutoffs", d, [(f"${c}M or more", v >= c) for c in CUTS] + [(f"Among the {c} most traded stocks that day", n <= c) for c in (50, 100, 200, 400)])
        b = v >= 1000
        out += table(f"{WHAT[k]}: with #1 in its industry", d, [("$1B+ and #1", b & (p == 1)), ("$1B+, not #1", b & (p > 1)), ("Under $1B and #1", ~b & (p == 1)), ("Under $1B, not #1", ~b & (p > 1))], pool=np.isfinite(p))
    d = S["u21"]
    v, r = d.dvol.to_numpy(), d.r_eng_no2c.to_numpy()
    out += table("Top 30, 21EMA U&R by year: $1B+ then the rest", d, [(f"{y}, {n}", (d.year == y).to_numpy() & m) for y in sorted(d.year.unique()) for n, m in (("$1B+", v >= 1000), ("rest", v < 1000))])
    tot = d[v >= 1000].groupby("sym").r_eng_no2c.agg(["sum", "size"]).sort_values("sum", ascending=False)
    out += ["", f"$1B+ trades come from {len(tot)} stocks. Most R: " + ", ".join(f"{s} {z['sum']:+.0f}R ({int(z['size'])})" for s, z in tot.head(6).iterrows()) + f". Without {tot.index[0]}: {r[(v >= 1000) & (d.sym != tot.index[0]).to_numpy()].mean():+.2f}R."]
    # D: weekly family + dollar volume rank, each set and exit; luck counted over this whole family inside a set and exit
    names = [*wv, "dvol_rank"]
    text = {**wt, "dvol_rank": vt["dvol_rank"]}
    X = np.stack([*(wv[n] for n in wv), vv["dvol_rank"]], 1).astype(float)
    X[~np.isfinite(X)] = np.nan
    rows, jobs, keep = [], [], {}
    for k in S:
        m = (big.set == k).to_numpy()
        yr = big.year[m].to_numpy()
        HL = [fs.sides(X[m, i], yr) for i in range(len(names))]
        keep[k] = (big[m], X[m], yr, np.stack([h for h, _ in HL]), np.stack([z for _, z in HL]))
        jobs += [(k, ex, big[f"r_{ex}"][m].to_numpy(), yr, keep[k][3], keep[k][4]) for ex in EXITS]
    with Pool(3) as pool:
        res = {(k, ex): v for k, ex, v in pool.imap_unordered(_luck, jobs)}
    for k, (d, xx, yr, hi, lo) in keep.items():
        for ex in EXITS:
            r = d[f"r_{ex}"].to_numpy()
            g, own, al = res[k, ex]
            for i, n in enumerate(names):
                h = [float(r[hi[i] & p].mean() - r[lo[i] & p].mean()) if min((hi[i] & p).sum(), (lo[i] & p).sum()) >= 20 else np.nan for p in (yr < 2022, yr >= 2022)]
                rows.append({"study": STUDY, "trades": k, "exit": ex, "family": "volume" if n == "dvol_rank" else "weekly", "feature": n, "n": int(hi[i].sum() + lo[i].sum()), "gap": g[i],
                             "gap_before": h[0], "gap_since": h[1], "luck_own": own[i], "luck_all": al[i], "auc_big": fs.auc(xx[:, i], r >= 5, r <= -.8), "auc_win": fs.auc(xx[:, i], r > 0, r <= 0)})
    Q = pd.DataFrame(rows)
    f = "{:+.2f}".format
    G = Q.set_index(["feature", "trades", "exit"])
    out += ["", "## D. Weekly facts: top fifth minus bottom fifth, R a trade", "", "App's exits (own luck). A yes/no fact compares yes with no. Fifths are cut inside each year. Sorted by how many sets agree in direction, then by luck.", "",
            "| Fact | " + " | ".join(WHAT.values()) + " | Same direction |", "|---|" + "---|" * (len(S) + 1)]
    order = sorted(names, key=lambda n: (-max((G.loc[n].xs("eng_no2c", level=1).gap > 0).sum(), (G.loc[n].xs("eng_no2c", level=1).gap < 0).sum()), np.log(G.loc[n].xs("eng_no2c", level=1).luck_own).sum()))
    for n in order:
        z = G.loc[n].xs("eng_no2c", level=1).loc[list(S)]
        out.append(f"| {text[n]} (`{n}`) | " + " | ".join(f"{f(g)} ({w:.0%})" for g, w in zip(z.gap, z.luck_own)) + f" | {max((z.gap > 0).sum(), (z.gap < 0).sum())} of {len(z)} |")
    out += ["", "### The ones with own luck of 5% or less on any set, up close", "", "| Fact | Trades | Exit | Fifths, low to high | Gap | Before 2022 / since | Own luck | Luck over all here |", "|---|---|---|---|---|---|---|---|"]
    for t in Q[Q.luck_own <= .05].sort_values("luck_own").itertuples():
        d, xx, yr, *_ = keep[t.trades]
        out.append(f"| `{t.feature}` | {WHAT[t.trades]} | {EXITS[t.exit]} | {' '.join(f(v) if np.isfinite(v) else '–' for v in fs.fifths(xx[:, names.index(t.feature)], d[f'r_{t.exit}'].to_numpy(), yr))} | {f(t.gap)} | {f(t.gap_before)} / {f(t.gap_since)} | {t.luck_own:.1%} | {t.luck_all:.0%} |")
    out += ["", "## E. The leads, up close", "", "Yes against no (weekly facts: that side's fifth against the rest). App's exits, then the 50-day. Same day = days with both.", "",
            "| Idea | Trades | Exit | Yes | No | Own luck | Before 2022 / since: gap | Gap to same day (years ahead) | One trade per stock a month: yes / no |", "|---|---|---|---|---|---|---|---|---|"]
    weekly = {"Longest since its highest weekly close of 52 (top fifth)": ("w_since_hi52", 0), "Quietest last week's volume (bottom fifth)": ("w_vol10", 1), "Most volume in up weeks (top fifth)": ("w_updown_vol10", 0),
              "Most accumulation weeks (top fifth)": ("w_accum10", 0)}
    for k, (d, xx, yr, hi, lo) in keep.items():
        d = d.reset_index(drop=True)
        p, e = d.place.to_numpy(), yr >= 2022
        L = {n: ((hi, lo)[side][names.index(f_)], np.isfinite(xx[:, names.index(f_)])) for n, (f_, side) in weekly.items()}
        if k in ("u21", "uar", "pdh"):
            L = {"#1 in its industry": (p == 1, np.isfinite(p)), "#1 in its industry and top 10 by RS": ((p == 1) & (d.spot <= 10).to_numpy(), np.isfinite(p)),
                 "Among the #1s: top 10 by RS": ((p == 1) & (d.spot <= 10).to_numpy(), p == 1), "Among the top 10 by RS: #1 in its industry": ((p == 1) & (d.spot <= 10).to_numpy(), (np.isfinite(p) & (d.spot <= 10)).to_numpy()), "$1B+ a day": ((d.dvol >= 1000).to_numpy(), np.ones(len(d), bool)), **L}
        once = ~pd.DataFrame({"s": d.sym, "m": pd.to_datetime(d.date).dt.strftime("%Y-%m")}).duplicated().to_numpy()
        for n, (m, ok) in L.items():
            no = ok & ~m
            for ex, lab in EXITS.items():
                r = d[f"r_{ex}"].to_numpy()
                own = fs.split_all(r, yr, m[None], no[None], runs=RUNS)[1][0]
                z = score(r[ok], d.j.to_numpy()[ok], d.j.to_numpy()[ok] // 21, yr[ok], e[ok].astype(int), m[ok])
                out.append(f"| {n} | {WHAT[k]} | {lab} | {f(r[m].mean())} ({m.sum():,}) | {f(r[no].mean())} ({no.sum():,}) | {own:.1%} | " + " / ".join(f(r[m & q].mean() - r[no & q].mean()) for q in (~e, e))
                           + f" | {f(z['gap'])} ({z['years']}/{z['of']}) | {f(r[m & once].mean())} / {f(r[no & once].mean())} |")
    n5 = int((Q.luck_own <= .05).sum())
    out += ["", f"{n5} of {len(Q)} readings have own luck of 5% or less; chance alone gives about {len(Q) * .05:.0f}."]
    big.assign(**{n: X[:, i] for i, n in enumerate(names)}).to_pickle(a.app / "rank_volume.pkl")
    text_ = "\n".join(out) + "\n"
    if a.md:
        a.md.write_text(text_)
    if a.log:
        meta = [(fam, n, t) for fam, n, t, _ in fl.catalog(fl.context(F, ix["SPY"], ix["QQQ"], ind, {k: [yahoo_symbol(t) for t in v] for k, v in load_baskets().get("theme", {}).items()}))]
        meta += [("trade", n, t) for n, t in fs.TRADE_FACTS.items()]
        fs.log(Q, pd.DataFrame(meta, columns=["family", "name", "text"]))
    print(text_)
    return 0


def _luck(job):
    k, ex, r, yr, hi, lo = job
    return k, ex, fs.split_all(r, yr, hi, lo, runs=RUNS)


if __name__ == "__main__":
    raise SystemExit(main())
