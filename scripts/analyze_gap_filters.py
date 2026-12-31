#!/usr/bin/env python3
"""analyze_gap_filters.py — which gap trades to press and which to pass up (GAP-FILTERS, 2026-12-30). Method ours; the ideas to test are the owner's.

The trade: a leader opens over the prior day's high; buy the open, stop at the prior day's low, out at the first close under the 50-day (GAP-DATED). This asks what was
already known at that open that separates the winners from the losers: the tape, its ETF, its industry and its industry's median stock, peers, the stock's own trend.

Trades   dated $1B+ names (scripts/dated_universe/patch.py), four sets that share no stock-day: ranks 1-30 (the app's list) and 31-100 by RS, 2018-26 and 2008-17. The same reads are
         then looked up on breaks of the prior high during the day and on undercuts bought at the close.
Reads    every feature in feature_library.py except the entry-day family, at the close BEFORE the open; plus the `at the open` ones here (gap, stop, SPY / QQQ / peers' opening prints).
Fifths   inside each year for a stock's own features; across the period for tape-wide ones, where the level is the point.
Luck     a feature's score = the top-minus-bottom gap over its standard error, averaged over the four gap sets. Every quarter's surprise is flipped as one block, in all sets at once; "all" counts the
         best score of every feature tried.
Rerun    EL=/tmp/el python3 scripts/analyze_gap_filters.py etf   --out /tmp/gf        (30 ETFs, daily since 2001, once)
         EL=/tmp/el python3 scripts/analyze_gap_filters.py read  --out /tmp/gf        (~5 min, 10 GB; --window pub / early runs one)
         python3 scripts/analyze_gap_filters.py report --out /tmp/gf --save knowledge/gap_filters
Study    knowledge/gap-filters-2026-12.md
"""
from __future__ import annotations

import argparse
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "dated_universe")]
import analyze_live_labels as ll  # noqa: E402
import feature_library as fl  # noqa: E402
from patch import EL  # noqa: E402

WIDE_N = 100            # ranks 31-100 are the check: same gates, stocks the app's list left out
ETFS = "XLK XLF XLE XLV XLI XLY XLP XLU XLB SMH IGV IBB XBI KRE KIE ITA XOP OIH GDX XME XHB ITB XRT IYT IYR IYZ IHI FXI EEM TAN".split()
TAPE_N = (10, 20)       # sessions of earlier gap trades the "are gaps working" read looks back over
RUNS = 20000
MIN_SIDE = 60           # trades a side needs before its gap is read
_X = None


def fetch_etfs(out: Path) -> None:
    import theme_radar as tr
    from concurrent.futures import ThreadPoolExecutor
    th = tr.Throttle(gap=0.4)
    with ThreadPoolExecutor(3) as ex:
        got = list(ex.map(lambda s: tr.fetch_one(s, rng="25y", cache_dir=out / "etf", throttle=th), ETFS))
    print({s: len(r["chart"]["result"][0]["timestamp"]) if r else None for s, r in zip(ETFS, got)})


def load_etfs(out: Path, ix: pd.DatetimeIndex) -> dict:
    from analyze_radar_tails import ohlc_from_chart
    F = {s: ohlc_from_chart(json.loads((out / "etf" / f"{s}.json").read_text())) for s in ETFS}
    return {k: pd.DataFrame({s: f[k] for s, f in F.items()}).reindex(ix) for k in ("open", "close")}


def running_r(c: np.ndarray, entry: float, risk: float, k: int, hold: int, r: float, n: int) -> np.ndarray:
    """PURE. A trade's result as it stood at each of the n closes from its entry day on: open profit in R while open, its final R once closed."""
    out = np.full(n, np.nan)
    m = min(n, len(c) - k)
    out[:m] = (c[k:k + m] - entry) / risk
    out[min(hold, n):m] = r         # closed on session k + hold
    return out


def tape(G: pd.DataFrame, X: dict, n: int) -> dict:
    """How the Top 30's gap trades of the last n sessions stood at each close: mean R, share above their entry, share stopped the day they were bought."""
    T = len(X["dates"])
    s, w, d, q = np.zeros(T + n), np.zeros(T + n), np.zeros(T + n), np.zeros(T + n)
    for k, j, sa, r, h in zip(G.k, G.j, G.stop_atr, G.gap_r, G.gap_hold):
        c, e = X["c"][:, j], X["o"][k, j]
        x = running_r(c, e, sa * X["atr"][k - 1, j], k, int(h), r, n)
        ok = np.isfinite(x)
        at = k + np.nonzero(ok)[0]
        s[at] += x[ok]
        w[at] += x[ok] > 0
        q[at] += 1
        d[at] += h == 0
    many = np.where(q[:T] >= 5, q[:T], np.nan)
    return {f"tape_r{n}": s[:T] / many, f"tape_up{n}": w[:T] / many * 100, f"tape_day1_{n}": d[:T] / many * 100, f"tape_n{n}": q[:T]}


def own_reads(D: pd.DataFrame, X: dict, P: dict, out: Path) -> tuple[pd.DataFrame, list]:
    """The reads the library doesn't carry: at the open, its ETF, and how the last gap trades have gone."""
    o, h, l, c, A = (X[x] for x in ("o", "h", "l", "c", "atr"))  # noqa: E741
    k, j = D.k.to_numpy(), D.j.to_numpy()
    p, Z, meta = k - 1, {}, []

    def put(fam, name, text, v):
        Z[name] = np.asarray(v, float)
        meta.append((fam, name, text))
    C = pd.DataFrame(c).ffill(limit=5).to_numpy()
    uni = P["uni"].to_numpy() & (P["mcap"].to_numpy() >= 1e9)
    go = np.full(o.shape, np.nan)
    go[1:] = (o[1:] / C[:-1] - 1) * 100
    go[1:][~uni[:-1]] = np.nan
    ph = np.full(o.shape, np.nan)
    ph[1:] = np.where(uni[:-1] & np.isfinite(o[1:]), (o[1:] > h[:-1]).astype(float), np.nan)
    f = "at the open"
    put(f, "o_gap", "Open vs the prior close, ATR", (o[k, j] - c[p, j]) / A[p, j])
    put(f, "o_over", "Open above the prior high, ATR", (o[k, j] - h[p, j]) / A[p, j])
    put(f, "o_gap_pct", "Open vs the prior close, %", go[k, j])
    put(f, "o_stop", "Open to the prior low, ATR (the stop)", (o[k, j] - l[p, j]) / A[p, j])
    ix = {}
    for s in ("SPY", "QQQ", "IWM"):
        q = P["ix"][s]
        ix[s] = ((q["open"] / q["close"].shift(1) - 1) * 100).to_numpy()
        put(f, f"o_{s.lower()}", f"{s}'s open vs its prior close, %", ix[s][k])
    put(f, "o_vs_spy", "Stock's opening gap minus SPY's, points", go[k, j] - ix["SPY"][k])
    put(f, "o_all_up", "% of all stocks opening above their prior close", np.nanmean(np.where(np.isfinite(go), go > 0, np.nan), axis=1)[k] * 100)
    put(f, "o_all_over", "% of all stocks opening over their prior high", np.nanmean(ph, axis=1)[k] * 100)
    on = np.zeros(o.shape, bool)
    on[1:] = X["rank"][:-1] <= 30
    lst = np.where(on, ph, np.nan)
    put(f, "o_list_over", "% of the Top 30 opening over their prior high", np.nanmean(lst, axis=1)[k] * 100)
    ind = np.array([P["ind"].get(s, "") for s in X["syms"]])
    med, shr, peers = (np.full(len(D), np.nan) for _ in range(3))
    for g in set(ind[j]) - {""}:
        cols, m = np.nonzero(ind == g)[0], np.nonzero(ind[j] == g)[0]
        a, b = go[np.ix_(k[m], cols)].copy(), ph[np.ix_(k[m], cols)].copy()
        self_ = cols[None, :] == j[m][:, None]
        a[self_] = b[self_] = np.nan
        n = np.isfinite(a).sum(1)
        ok = n >= 4
        med[m[ok]], shr[m[ok]], peers[m] = np.nanmedian(a[ok], axis=1), np.nanmean(b[ok], axis=1) * 100, np.nansum(b, axis=1)
    put(f, "o_ind_med", "Industry's median other stock: open vs prior close, %", med)
    put(f, "o_ind_over", "% of its industry's other stocks opening over their prior high", shr)
    put(f, "o_ind_n", "How many of its industry's other stocks open over their prior high", peers)
    put(f, "o_vs_ind", "Stock's opening gap minus its industry's median stock's, points", go[k, j] - med)

    # the day before
    f = "the day before"
    r = h[p, j] - l[p, j]
    put(f, "p_change", "Prior day's change, ATR", (c[p, j] - C[p - 1, j]) / A[p, j])
    put(f, "p_close_pos", "Where the prior day closed in its range, 0-1", np.where(r > 0, (c[p, j] - l[p, j]) / np.where(r > 0, r, 1), np.nan))
    put(f, "p_range", "Prior day's range, ATR", r / A[p, j])
    put(f, "p_high_ext50", "Prior high above the 50-day, ATR", (h[p, j] - X["s50"][p, j]) / A[p, j])
    og = np.zeros(o.shape)
    og[1:] = o[1:] > h[:-1]
    put(f, "p_gaps20", "Opens over the prior high in the last 20 sessions", (np.cumsum(og, 0)[p] - np.cumsum(og, 0)[p - 20])[np.arange(len(D)), j])

    # its ETF = the one of ETFS it moved with most over the 60 sessions before
    E = load_etfs(out, X["dates"])
    ec, eo = E["close"].ffill(limit=5), E["open"]
    er, sr = ec.pct_change(fill_method=None).to_numpy(), pd.DataFrame(C).pct_change(fill_method=None).to_numpy()
    best, rho = np.full(len(D), -1), np.full(len(D), np.nan)
    for t in np.unique(p):
        m = np.nonzero(p == t)[0]
        a, b = sr[t - 59:t + 1][:, j[m]], er[t - 59:t + 1]
        if len(a) < 60:
            continue
        a, b = a - a.mean(0), b - b.mean(0)
        cc = np.nan_to_num((a.T @ np.where(np.isfinite(b).all(0), b, 0)) / np.sqrt((a * a).sum(0)[:, None] * (b * b).sum(0)[None, :]), nan=-1)
        best[m], rho[m] = np.where(cc.max(1) > -1, cc.argmax(1), -1), np.where(cc.max(1) > -1, cc.max(1), np.nan)    # no usable ETF: no read
    s21, s50, s200 = ec.ewm(span=21, adjust=False, min_periods=21).mean(), ec.rolling(50).mean(), ec.rolling(200).mean()
    spy = P["ix"]["SPY"]["close"].ffill()
    pick = lambda d, at=p: np.where(best >= 0, d.to_numpy(float)[at, np.maximum(best, 0)], np.nan)  # noqa: E731
    put("near the 50-day", "ext_app", "Close above the 50-day, ATR(14) as a plain average (the app's distance; ext_s50 uses Wilder's)", X["ext"][p, j])
    f = "its ETF"
    put(f, "etf_corr", "Correlation with its closest ETF, 60 sessions", rho)
    for name, text, d in (("ext21", "ETF above its 21EMA, %", (ec / s21 - 1) * 100), ("ext50", "ETF above its 50-day, %", (ec / s50 - 1) * 100), ("ext200", "ETF above its 200-day, %", (ec / s200 - 1) * 100),
                          ("slope21", "ETF's 21EMA, % change over 5 sessions", fl._slope(s21, 5)), ("slope50", "ETF's 50-day, % change over 10 sessions", fl._slope(s50, 10)),
                          ("slope200", "ETF's 200-day, % change over 20 sessions", fl._slope(s200, 20)), ("ret5", "ETF's 5-session return, %", fl._ret(ec, 5)), ("ret20", "ETF's 20-session return, %", fl._ret(ec, 20)),
                          ("ret60", "ETF's 60-session return, %", fl._ret(ec, 60)), ("vs_spy20", "ETF's 20-session return minus SPY's", fl._ret(ec, 20).sub(fl._ret(spy, 20), axis=0)),
                          ("vs_spy60", "ETF's 60-session return minus SPY's", fl._ret(ec, 60).sub(fl._ret(spy, 60), axis=0)),
                          ("dd", "ETF below its 52-week closing high, %", (ec / ec.rolling(252, min_periods=120).max() - 1) * 100),
                          ("order", "ETF: price over 21, 21 over 50, 50 over 200-day, 0-3", ((ec > s21).astype(float) + (s21 > s50) + (s50 > s200)).where(s200.notna()))):
        put(f, f"etf_{name}", text, pick(d))
    put("at the open", "o_etf", "Its ETF's open vs its prior close, %", pick((eo / ec.shift(1) - 1) * 100, k))

    f = "how gaps have done"
    G = D[D.gap_r.notna() & (D["rank"] <= 30)]
    words = {"r": "mean R so far", "up": "% above their entry", "day1_": "% stopped the day they were bought", "n": "how many there were"}
    for n in TAPE_N:
        for name, v in tape(G, X, n).items():
            kind = name.replace("tape_", "").removesuffix(str(n))
            put(f, name, f"The Top 30's gap trades of the last {n} sessions, as of the prior close: {words[kind]}", v[p])
    return pd.DataFrame(Z), meta


def _family(fam):
    x, k, j = _X
    if fam != "character":
        return fam, *fl.read(x, fam, k, j)
    from types import SimpleNamespace
    u, jj = np.unique(j, return_inverse=True)       # a loop over stocks: only the ones traded
    y = SimpleNamespace(**{n: getattr(x, n).iloc[:, u] for n in ("C", "H", "L")})
    return fam, *fl.read(y, fam, k, jj)


def read(window: str, out: Path) -> None:
    global _X
    ll.ERAS["first"] = ("2002-01-02", "2007-12-31")     # never read before the rules below were written
    P = ll.load("dated", window)
    X = ll.frames(P, 0)
    ll.TOP_N = WIDE_N
    D = ll.days(X, *ll.ERAS[window])
    D = D[D.gap_r.notna() | D.in_r.notna() | (D.lab == 3)].sort_values(["k", "j"]).reset_index(drop=True)
    k, j = D.k.to_numpy(), D.j.to_numpy()
    groups = {}
    for s, g in P["ind"].items():
        groups.setdefault(g, []).append(s)
    m = pd.read_pickle(EL / "wide_meta.pkl")
    names, dates = {n: i for i, n in enumerate(m["names"])}, pd.DatetimeIndex(m["dates"])
    a = dates.get_loc(X["dates"][0])
    jj = [names[s] for s in X["syms"]]
    raw = pd.DataFrame(np.load(EL / "wide_RAW.npy", mmap_mode="r")[a:a + len(X["dates"])][:, jj], index=X["dates"], columns=X["syms"]).astype(float)
    x = fl.context(P["F"], P["ix"]["SPY"], P["ix"]["QQQ"], groups, {}, on_list=pd.DataFrame(X["rank"] <= 30, X["dates"], X["syms"]), member=P["uni"])
    x.unsplit = raw / x.C           # the price on the screen that day
    _X = (x, k, j)
    Z, meta = own_reads(D, X, P, out)
    fams = [f for f in fl.FAMILIES if f != "entry day"]
    with Pool(3) as pool:
        got = list(pool.imap_unordered(_family, sorted(fams, key=lambda f: f not in ("character", "group", "weekly", "list"))))
    vals = {n: v for _, vs, _ in got for n, v in vs.items()}
    meta = [(fam, n, t) for fam in fams for f, _, tx in got if f == fam for n, t in tx.items()] + meta
    Z = pd.concat([pd.DataFrame(vals), Z], axis=1)[[n for _, n, _ in meta]].replace([np.inf, -np.inf], np.nan).astype("float32")
    D["sym"], D["cap"] = [X["syms"][i] for i in j], P["mcap"].to_numpy()[k - 1, j] / 1e9
    D["ind"] = [P["ind"].get(s, "") for s in D.sym]
    pd.to_pickle({"D": D, "Z": Z, "meta": pd.DataFrame(meta, columns=["family", "name", "text"])}, out / f"reads_{window}.pkl")
    print(window, len(D), Z.shape, "missing:", Z.isna().mean().nlargest(8).round(2).to_dict())


SETS = {"top30 2018-26": ("pub", True), "31-100 2018-26": ("pub", False), "top30 2008-17": ("early", True), "31-100 2008-17": ("early", False)}
TRADES = {"gap": "gap_r", "break": "in_r", "undercut": "r"}
# The rules, written down after 2008-26 was read and before 2002-07 was (that window had been built but never run):
#   zone     QQQ closed 4% to 15% below its 52-week closing high: a pullback, not a new high and not a bear market
#   near     the stock closed up to 2 ATR above its 50-day
#   etf      the ETF it moves with most closed no more than 7% above its own 50-day
ZONE, NEAR, ETF_MAX = (-15.0, -4.0), 2.0, 7.0
TAPE_WIDE = ("market", "how gaps have done")
TAPE_NAMES = ("o_spy", "o_qqq", "o_iwm", "o_all_up", "o_all_over", "o_list_over")


def split_fifths(v: np.ndarray, year: np.ndarray | None) -> tuple[np.ndarray, np.ndarray]:
    """PURE. (top fifth, bottom fifth); year None = across the whole period."""
    from analyze_feature_split import sides
    return sides(v.astype(float), np.zeros(len(v), int) if year is None else year)


def score(r: np.ndarray, block: np.ndarray, hi: np.ndarray, lo: np.ndarray) -> tuple[float, float, np.ndarray]:
    """PURE. (gap, gap / its standard error, each block's part of the gap once the average result is taken out): flipping blocks' signs = one lucky history."""
    if min(hi.sum(), lo.sum()) < MIN_SIDE:
        return np.nan, 0.0, np.zeros(block.max() + 1)
    e = r - r.mean()
    w = np.where(hi, 1 / hi.sum(), 0) - np.where(lo, 1 / lo.sum(), 0)
    part = np.bincount(block, e * w, block.max() + 1)
    se = np.sqrt(r[hi].var() / hi.sum() + r[lo].var() / lo.sum())
    return float(part.sum()), float(part.sum() / se), part / se


def load_sets(out: Path) -> tuple[dict, pd.DataFrame]:
    got = {w: pd.read_pickle(out / f"reads_{w}.pkl") for w in ("pub", "early")}
    return got, got["pub"]["meta"]


def screen(got: dict, meta: pd.DataFrame, trade: str = "gap", runs: int = RUNS) -> pd.DataFrame:
    """One row per feature: its top-minus-bottom gap in each set, the averaged score, and luck (own, and best of all)."""
    col, rows, parts = TRADES[trade], {}, []
    qs = pd.period_range("2008Q1", "2026Q4", freq="Q")
    for name, (w, top) in SETS.items():
        D, Z = got[w]["D"], got[w]["Z"]
        m = (D[col].notna() & ((D["rank"] <= 30) == top) & ((D.lab == 3) if trade == "undercut" else True)).to_numpy()
        r, year = D[col].to_numpy()[m], D.year.to_numpy()[m]
        block = qs.get_indexer(D.date[m].dt.to_period("Q"))
        pp = np.zeros((len(meta), len(qs)))
        for i, (fam, f) in enumerate(zip(meta.family, meta.name)):
            wide = fam in TAPE_WIDE or f in TAPE_NAMES
            hi, lo = split_fifths(Z[f].to_numpy()[m], None if wide else year)
            g, t, part = score(r, block, hi, lo)
            pp[i, :len(part)] = part
            rows.setdefault(f, {})[name] = g
            rows[f][f"t {name}"] = t
        parts.append(pp)
    T = pd.DataFrame(rows).T
    S = sum(parts) / 2          # four sets, each about one standard error wide: the sum / 2 is again about one
    real = S.sum(1)
    flips = np.random.default_rng(11).choice((-1.0, 1.0), (runs, S.shape[1])).astype("float32")
    N = np.abs(flips @ S.T.astype("float32"))
    sd = np.sqrt((S ** 2).sum(1))           # quarters move together, so a feature's own flips set its scale
    sd[sd == 0] = np.inf
    best = (N / sd).max(1)
    T["score"] = real / sd
    T["own"] = ((N >= np.abs(real)).sum(0) + 1) / (runs + 1)
    T["all"] = [((best >= abs(z)).sum() + 1) / (runs + 1) for z in real / sd]
    T["same"] = [int(max((T.loc[f, list(SETS)] > 0).sum(), (T.loc[f, list(SETS)] < 0).sum())) for f in T.index]
    T["family"], T["text"] = meta.family.to_numpy(), meta.text.to_numpy()
    return T


WINDOWS = ("pub", "early", "first")
RULES = ("zone", "near", "etf")


def checks(Z: pd.DataFrame, zone=ZONE, near=NEAR, etf=ETF_MAX) -> pd.DataFrame:
    """PURE. The three rules, true / false per trade. A stock with no ETF read (too few prices) passes that one."""
    return pd.DataFrame({"zone": (Z.qqq_dd >= zone[0]) & (Z.qqq_dd <= zone[1]), "near": Z.ext_app <= near, "etf": ~(Z.etf_ext50 > etf)})


def full(d: pd.DataFrame, col: str = "gap_r") -> dict:
    """PURE. ll.ev plus the share stopped the day it was bought, total R and the longest run without a winner."""
    out = ll.ev(d[col])
    if not out["n"]:
        return out
    r = d[col].to_numpy()
    run = worst = 0
    for lost in r[np.lexsort((d["rank"], d.k))] <= 0:       # by date, then rank
        run = run + 1 if lost else 0
        worst = max(worst, run)
    out["longest_loss"] = worst
    out["total"] = round(float(r.sum()), 0)
    if col == "gap_r":
        out["day1"] = round(float((d.gap_hold == 0).mean()), 3)
        out["hold_win"] = float(d.gap_hold[d.gap_r > 0].median())
    out["best3_out"] = round(float(np.sort(r)[3:-3].mean()), 3) if len(r) > 20 else None
    return out


def ladder_luck(d: pd.DataFrame, n: pd.Series, runs: int = RUNS) -> dict:
    """How often R climbs this steeply with the count when each quarter's surprise is flipped as one block; and the same with whole half-years."""
    out, r = {}, d.gap_r.to_numpy()
    x = (n - n.mean()).to_numpy(float)
    e = (r - r.mean()) * x / (x * x).sum()
    for name, block in (("quarter", d.date.dt.year * 4 + d.date.dt.quarter), ("half_year", d.date.dt.year * 2 + (d.date.dt.month > 6))):
        part = np.bincount(pd.factorize(block)[0], e)
        f = np.random.default_rng(3).choice((-1.0, 1.0), (runs, len(part))) @ part
        out[name] = round(float(((f >= part.sum()).sum() + 1) / (runs + 1)), 4)
    out["slope"] = round(float(e.sum()), 3)
    return out


def pick_rules(D: pd.DataFrame, Z: pd.DataFrame) -> dict:
    """The cut-offs one period would have picked on its own (highest gap over its standard error; ranks 1-100)."""
    ok = D.gap_r.notna()
    r, z = D.gap_r[ok].to_numpy(), Z[ok]

    def t(m):
        m = m.to_numpy()
        return -9 if min(m.mean(), 1 - m.mean()) < .1 else (r[m].mean() - r[~m].mean()) / np.sqrt(r[m].var() / m.sum() + r[~m].var() / (~m).sum())
    zone = max(((lo, hi) for lo in (-30, -25, -20, -15, -12, -10) for hi in (0, -1, -2, -3, -4, -5, -6)), key=lambda c: t((z.qqq_dd >= c[0]) & (z.qqq_dd <= c[1])))
    return {"zone": zone, "near": max((1, 1.5, 2, 2.5, 3), key=lambda c: t(z.ext_app <= c)), "etf": max((0, 2, 3, 5, 7, 10), key=lambda c: t(~(z.etf_ext50 > c)))}


def forward(P_ix: pd.DataFrame) -> dict:
    """What QQQ itself did over the next 20 and 60 sessions from each depth, so a reader can see how much of the zone is the index."""
    c = P_ix
    dd = (c / c.rolling(252, min_periods=60).max() - 1) * 100
    b = pd.cut(dd, (-99, ZONE[0], ZONE[1], 0.01), labels=("deeper than 15%", "4-15% below", "within 4%"))
    return {str(k): {"days": int(len(v)), **{f"f{n}": round(float((c.shift(-n) / c - 1)[v.index].mean() * 100), 2) for n in (20, 60)}} for k, v in c.groupby(b, observed=True)}


ZONED = lambda z: (z.qqq_dd >= ZONE[0]) & (z.qqq_dd <= ZONE[1])  # noqa: E731
CONDITIONS = {          # the owner's market ideas as plain yes / no conditions, every gap trade
    "QQQ more than 20% down": lambda z: z.qqq_dd < -20,
    "QQQ in a full uptrend (over 21 over 50 over 200)": lambda z: z.qqq_order == 3,
    "QQQ in a full downtrend (none of the three)": lambda z: z.qqq_order == 0,
    "QQQ under a falling 200-day": lambda z: (z.qqq_slope200 <= 0) & (z.qqq_ext200 <= 0),
    "SPY opens 0.25%+ down while QQQ is under its 200-day": lambda z: (z.o_spy < -.25) & (z.qqq_ext200 < 0),
    "zone, climbing out (was 15%+ down within 60 sessions)": lambda z: ZONED(z) & (z.qqq_worst60 < ZONE[0]),
    "zone, not deeper than 15% in 60 sessions": lambda z: ZONED(z) & (z.qqq_worst60 >= ZONE[0]),
    "zone, over the 200-day": lambda z: ZONED(z) & (z.qqq_ext200 > 0),
    "zone, under the 200-day": lambda z: ZONED(z) & (z.qqq_ext200 <= 0),
    "zone, under the 200-day, climbing out": lambda z: ZONED(z) & (z.qqq_ext200 <= 0) & (z.qqq_worst60 < ZONE[0]),
    "zone, under the 200-day, first time down": lambda z: ZONED(z) & (z.qqq_ext200 <= 0) & (z.qqq_worst60 >= ZONE[0]),
    "stock's four averages in order and rising": lambda z: z.mas_order_up == 1,
    "stock's 50-day falling": lambda z: z.slope_s50 < 0,
    "stock's 200-day falling": lambda z: z.slope_s200 < 0,
    "its ETF over 21 over 50 over 200": lambda z: z.etf_order == 3,
    "its ETF 7%+ over its 50-day": lambda z: z.etf_ext50 > ETF_MAX,
    "its ETF 8%+ below its high": lambda z: z.etf_dd <= -8,
    "industry's median stock 2+ ATR over its 50-day": lambda z: z.ind_med_ext50 >= 2,
    "75%+ of its industry in full uptrends": lambda z: z.ind_order >= 75,
    "under 25% of its industry in full uptrends": lambda z: z.ind_order < 25,
    "35%+ of its industry also opens over the high": lambda z: z.o_ind_over >= 35,
    "half of last 20 sessions' gap trades in profit": lambda z: z.tape_up20 >= 50,
}


def conditions(got: dict) -> dict:
    """{condition: {set: [R, n]}} plus the Top 30 over all 25 years."""
    out = {}
    for name, f in CONDITIONS.items():
        row, pool, late = {}, [], []
        for w in WINDOWS:
            D, m = got[w]["D"], f(got[w]["Z"]).to_numpy() & got[w]["D"].gap_r.notna().to_numpy()
            for top in (True, False):
                r = D.gap_r[m & ((D["rank"] <= 30) == top)]
                row[f"{'top30' if top else '31-100'}_{w}"] = [ll.ev(r)["R"], len(r)]
                pool += [r] if top else []
                late += [r[D.year.loc[r.index] != 2020]] if top else []
        row["top30_pub_x2020"], row["top30_all_x2020"] = [ll.ev(late[0])["R"], len(late[0])], [ll.ev(pd.concat(late))["R"], sum(map(len, late))]
        row["top30_all"] = [ll.ev(pd.concat(pool))["R"], sum(map(len, pool))]
        out[name] = row
    return out


def log(T: pd.DataFrame, got: dict, meta: pd.DataFrame) -> None:
    """The shared feature list's rows and page (feature-library.md). Features this study didn't run keep the line they have."""
    import re

    import analyze_feature_split as fs
    rows = []
    for name in ("top30 2018-26", "top30 2008-17"):
        w, top = SETS[name]
        D, Z = got[w]["D"], got[w]["Z"]
        m = (D.gap_r.notna() & (D["rank"] <= 30)).to_numpy()
        r = D.gap_r.to_numpy()[m]
        for f, fam in zip(meta.name, meta.family):
            if fam in fl.FAMILIES:
                x = Z[f].to_numpy()[m]
                rows.append({"study": "GAP-FILTERS 2026-12-30", "trades": "gap" if w == "pub" else "gap08", "exit": "s50a", "family": fam, "feature": f, "n": int(np.isfinite(x).sum()), "gap": T.loc[f, name],
                             "luck_own": T.loc[f, "own"], "luck_all": T.loc[f, "all"], "auc_big": fs.auc(x, r >= fs.BIG_R, r <= fs.STOPPED_R), "auc_win": fs.auc(x, r > 0, r <= 0)})
    old, fam, keep = fs.LIBRARY.read_text(), "", []
    for line in old[old.index("<!-- table:start -->"):].splitlines():
        if h := re.match(r"### (.+) \(\d+\)", line):
            fam = h[1].lower()
        elif c := re.match(r"\| `(\w+)` \| (.+?) \|", line):
            keep.append((fam, c[1], c[2]))
    mine = [(a, b, c) for a, b, c in meta.itertuples(index=False) if a in fl.FAMILIES]
    have = {b for _, b, _ in mine}
    order = {f: i for i, f in enumerate([*fl.FAMILIES, "trade"])}
    every = sorted(mine + [k for k in keep if k[1] not in have], key=lambda k: order.get(k[0], 99))
    fs.log(pd.DataFrame(rows), pd.DataFrame(every, columns=["family", "name", "text"]))


def report(out: Path, save: Path, to_library: bool = False) -> None:
    got = {w: pd.read_pickle(out / f"reads_{w}.pkl") for w in WINDOWS}
    meta, res = got["pub"]["meta"], {}
    T = screen(got, meta)
    T.round(4).to_csv(save / "screen_gap.csv", index_label="feature")
    if to_library:
        log(T, got, meta)
    res["conditions"] = conditions(got)
    for t in ("break", "undercut"):
        screen(got, meta, t).round(4).to_csv(save / f"screen_{t}.csv", index_label="feature")
    picked = {w: pick_rules(got[w]["D"], got[w]["Z"]) for w in WINDOWS}
    res["picked_by_one_period"] = {w: {k: list(v) if isinstance(v, tuple) else v for k, v in q.items()} for w, q in picked.items()}
    for w in WINDOWS:
        D, Z = got[w]["D"], got[w]["Z"]
        K = checks(Z)
        n = K.sum(axis=1)
        for top in (True, False):
            g = D.gap_r.notna() & ((D["rank"] <= 30) == top)
            d, k, c = D[g], K[g], n[g]
            q = {"all": full(d), "steps": {i: full(d[c == i]) for i in range(4)}, "luck": ladder_luck(d, c)}
            q["rules"] = {r: {"yes": full(d[k[r]]), "no": full(d[~k[r]])} for r in RULES}
            two = k.near.astype(int) + k.etf
            q["cells"] = {z: [{**full(d[(k.zone == (z == "in")) & (two == i)]), "ex2020": ll.ev(d.gap_r[(k.zone == (z == "in")) & (two == i) & (d.year != 2020)])["R"]} for i in range(3)] for z in ("in", "out")}
            q["zone_luck"] = ladder_luck(d, k.zone.astype(int))
            q["zone_ex2020"] = [ll.ev(d.gap_r[(k.zone == v) & (d.year != 2020)])["R"] for v in (True, False)]
            q["cells_luck"] = {z: ladder_luck(d[k.zone == (z == "in")], two[k.zone == (z == "in")]) for z in ("in", "out")}
            q["adds"] = {r: {f"{i} of the other two": [full(d[(k.drop(columns=r).sum(axis=1) == i) & (k[r] == v)]) for v in (True, False)] for i in range(3)} for r in RULES}
            q["years"] = {int(y): [[ll.ev(d.gap_r[(d.year == y) & m])["R"], int(((d.year == y) & m).sum())] for m in (c <= 1, c >= 2)] for y in sorted(d.year.unique())}
            q["caps"] = {f: {i: ll.ev(d.gap_r[(d.cap >= f) & (c == i)]) for i in range(4)} for f in (5, 10)}
            q["ex2020"] = {i: ll.ev(d.gap_r[(c == i) & (d.year != 2020)])["R"] for i in range(4)}
            q["stop_tenth"] = {i: ll.ev(d.gap_r[(d.stop_atr >= .1) & (c == i)])["R"] for i in range(4)}
            s = d.assign(hold=d.gap_hold, n=c).reset_index(drop=True)
            q["one_at_a_time"] = {}
            for i in range(4):
                h = s[s.n == i].reset_index(drop=True)
                q["one_at_a_time"][i] = ll.ev(h.gap_r[ll.one_at_a_time(h)])
            q["depth"] = {f"{a} to {b}": full(d[(Z[g].qqq_dd > a) & (Z[g].qqq_dd <= b)]) for a, b in ((-99, -25), (-25, -15), (-15, -8), (-8, -4), (-4, -1), (-1, 0))}
            nights = d.assign(m=k.near & k.etf).groupby(["k", "m"]).gap_r.mean().unstack().dropna()
            q["same_night_near_and_etf"] = [round(float((nights[True] - nights[False]).mean()), 3), len(nights)]
            z = k.zone.to_numpy()
            q["zone_stretches"] = int((pd.Series(d.groupby("k").size().index[pd.Series(z, d.k).groupby(level=0).first().to_numpy()]).diff() > 10).sum() + 1) if z.any() else 0
            q["picked_elsewhere"] = {}
            for o in WINDOWS:
                if o != w:
                    c2 = checks(Z[g], **picked[o]).sum(axis=1)
                    q["picked_elsewhere"][o] = [ll.ev(d.gap_r[c2 == i])["R"] for i in range(4)]
            for t, col, m in (("break", "in_r", D.in_r.notna()), ("break, other order", "in_r2", D.in_r2.notna()), ("undercut", "r", (D.lab == 3) & D.r.notna())):
                m = m & ((D["rank"] <= 30) == top)
                q[t] = {"all": ll.ev(D[col][m]), "steps": {i: ll.ev(D[col][m & (n == i)]) for i in range(4)}, "zone": [ll.ev(D[col][m & (K.zone == v)]) for v in (True, False)]}
            res[f"{'top30' if top else '31-100'}_{w}"] = q
        if w == "pub":
            x = D[D.gap_r.notna() & (D["rank"] <= 30)]
            x.assign(n=n, **K.astype(int), qqq_dd=Z.qqq_dd, ext50=Z.ext_app, etf_ext50=Z.etf_ext50)[["date", "sym", "rank", "n", *RULES, "qqq_dd", "ext50", "etf_ext50", "stop_atr", "gap_r", "gap_hold", "ind"]].round(3).to_csv(
                save / "gap_trades.csv.gz", index=False, compression={"method": "gzip", "mtime": 0})
    q = pd.DatetimeIndex(pd.read_pickle(EL / "wide_meta.pkl")["dates"])
    names = list(pd.read_pickle(EL / "wide_meta.pkl")["names"])
    c = pd.Series(np.load(EL / "wide_C.npy", mmap_mode="r")[:, names.index("QQQ")], q).dropna()
    res["qqq_after"] = {w: forward(c[a:b]) for w, (a, b) in {"2018-26": ("2017", "2026"), "2008-17": ("2007", "2017"), "2002-07": ("2001", "2007")}.items()}
    (save / "results.json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    f = lambda v: "  --  " if v is None else f"{v:+.2f}"  # noqa: E731
    print("picked by one period:", res["picked_by_one_period"])
    for k, q in res.items():
        if "_" not in k or "steps" not in q:
            continue
        print(f"\n== {k}: all {f(q['all']['R'])} ({q['all']['n']})  luck {q['luck']}  zone stretches {q['zone_stretches']}  same night {q['same_night_near_and_etf']}")
        for i in range(4):
            v = q["steps"][i]
            print(f"  {i} of 3  {f(v['R'])} n {v['n']} win {v['win']} aw {v['aw']} al {v['al']} 10R+ {v['t10']} day1 {v['day1']} total {v['total']} best/worst3 out {v['best3_out']} | one at a time {f(q['one_at_a_time'][i]['R'])} | $5B {f(q['caps'][5][i]['R'])} ({q['caps'][5][i]['n']}) $10B {f(q['caps'][10][i]['R'])} ({q['caps'][10][i]['n']})"
                  f" | break {f(q['break']['steps'][i]['R'])}/{f(q['break, other order']['steps'][i]['R'])} | undercut {f(q['undercut']['steps'][i]['R'])}")
        print("  zone in / out by the other two", {z: [f(v["R"]) + f" ({v['n']}; ex-2020 {f(v['ex2020'])}; win {v['win']}, aw {v['aw']})" for v in c] for z, c in q["cells"].items()}, "luck", q["cells_luck"])
        print("  zone alone: luck", q["zone_luck"], "ex-2020", q["zone_ex2020"])
        print("  0-1 / 2-3 by year", {y: (f(a[0]), f(b[0])) for y, (a, b) in q["years"].items()})
        print("  adds", {r: {i: [f(x["R"]) + f" ({x['n']})" for x in v] for i, v in z.items()} for r, z in q["adds"].items()})
        print("  steps with the cut-offs another period picked", {o: [f(x) for x in v] for o, v in q["picked_elsewhere"].items()})
    for n, v in res["conditions"].items():
        print(f"{n:56s}", " | ".join(f"{k} {f(a)} ({b})" for k, (a, b) in v.items()))
    print("QQQ after", json.dumps(res["qqq_after"]))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=("etf", "read", "report"))
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--window", choices=("pub", "early", "first"))
    ap.add_argument("--save", type=Path)
    ap.add_argument("--log", action="store_true", help="also add the reads to knowledge/features/ and redraw the shared feature list")
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    if a.mode == "etf":
        fetch_etfs(a.out)
    elif a.mode == "read":
        for w in [a.window] if a.window else ("pub", "early", "first"):
            read(w, a.out)
    else:
        a.save.mkdir(parents=True, exist_ok=True)
        report(a.out, a.save, a.log)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
