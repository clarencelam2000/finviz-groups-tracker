#!/usr/bin/env python3
"""analyze_live_labels.py — the gap trade on companies as they were, and what each Picks live label has been worth (LIVE-LABELS, 2026-12-30). Method ours.

Two questions, one price panel:
  1. GAP-DATED: does "Top 30 by RS opens over the prior high, bought at the open, stop at the prior day's low, 50-day exit" hold on dated names?
  2. LIVE-LABELS: Picks live gives every stock one label a day. Read at the close, with one and the same trade for all, which labels did better?

Panel    scripts/early_leaders_hold/build_wide_panel.py then patch_ended.py -> $EL; names one column each by scripts/dated_universe/patch.py.
Arms     dated = ranked and listed only among companies worth $1B+ that evening; today = today's radar names on the same prices (the control: it should land
         near the published +0.25R); dated5 / dated10 = the same at $5B+ and $10B+.
List     the app's: $15M+ a day, within 20% of the 52-week closing high, over the 50-day; top 30 by RS; then drop names over 4 ATR above the 50-day.
Timing   list, ATR and levels are the prior close's. The gap trade fills at the open. A label is read at the close and its trade fills at that close.
Costs    0.02 ATR a side. No floor on the stop width; a stop table is printed. R = (exit - entry - costs) / (entry - stop).
Rerun    EL=/tmp/el python3 scripts/analyze_live_labels.py --out knowledge/live_labels      (about 2 minutes, 6 GB)
Check    see knowledge/live-labels-2026-12.md § Rerun
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "dated_universe")]

SLIP = 0.02             # ATR a side, as every study here
MAX_HOLD = 250          # sessions
TOP_N = 30
EXT_MAX = 4.0           # ATRs over the 50-day (theme_radar.RL_EXT_MAX_ATR)
MIN_DV = 15e6
NEAR_HIGH = 0.80
TOL = 0.01              # ATR a level must be passed by to count as undercut (LIVE_LEVEL_TOL_ATR in the app)
GAPS = (0, .1, .25, .5, 1, np.inf)
GAP_NAMES = ("0-0.1 ATR", "0.1-0.25", "0.25-0.5", "0.5-1", "1+")
LABELS = ("opened over, held", "crossed over, held", "went over, back under", "undercut, back over", "inside", "under the low")
SPLIT = {True: 2021, False: 2012}          # last year of the first half (2018-21 / 2022-26, 2008-12 / 2013-17)
ERAS = {"pub": ("2018-01-01", "2026-12-18"), "early": ("2008-01-01", "2017-12-31")}


def label(o, h, l, c, ph, pl, refs, tol):  # noqa: E741
    """PURE. The app's label for one day, read at the close (liveState in docs/index.html, no 5-minute path): over the prior high (opened / crossed), under the prior
    low, undercut of a level and back over it, went over and back under, or inside. refs = levels an undercut can come back over (prior low, 21EMA, 50SMA)."""
    if c <= pl:
        return 5
    if c > ph:
        return 0 if o > ph else 1
    if any(np.isfinite(r) and 0 < r < ph and l < r - tol and c > r for r in refs):
        return 3
    return 2 if h > ph + tol else 4


def walk(o, l, c, s50, k, entry, stop, atr, same_day_stop):  # noqa: E741
    """PURE. R of one long filled on day k: stop (the open when it opens under), else the first close under the 50-day, else MAX_HOLD or the last price.
    same_day_stop: the entry day's low comes after the fill (a fill at the open), so a touch that day is a loss."""
    slip = SLIP * atr
    risk = entry + slip - stop
    if not risk > 0:
        return np.nan, 0
    if same_day_stop and l[k] <= stop:
        return (stop - entry - 2 * slip) / risk, 0
    end, px, last = min(len(c) - 1, k + MAX_HOLD), c[k], k
    for i in range(k + 1, end + 1):
        if not np.isfinite(c[i]):
            continue            # stopped trading: out at the last price
        last = i
        if l[i] <= stop:
            px = min(o[i], stop)
            break
        px = c[i]
        if c[i] < s50[i]:
            break
    return (px - entry - 2 * slip) / risk, last - k


try:
    from numba import njit
    label_, walk = label, njit(walk)
except ImportError:             # slower, same numbers
    label_ = label


def ev(r) -> dict:
    """PURE. Trades, R, win share, average win and loss, 10R+ share."""
    r = pd.Series(r).dropna()
    if not len(r):
        return dict(n=0, R=None, win=None, aw=None, al=None, t10=None)
    f = lambda x: None if not len(x) else round(float(x.mean()), 3)  # noqa: E731
    return dict(n=int(len(r)), R=f(r), win=f(r > 0), aw=f(r[r > 0]), al=f(r[r <= 0]), t10=f(r >= 10))


def one_at_a_time(d: pd.DataFrame) -> pd.Series:
    """PURE. True for a trade whose stock has no earlier kept trade still open (k = fill index, hold = sessions held)."""
    keep, busy = [], {}
    for j, k, h in zip(d.j, d.k, d.hold):
        ok = k > busy.get(j, -1)
        if ok:
            busy[j] = k + h
        keep.append(ok)
    return pd.Series(keep, index=d.index)


def frames(P: dict, floor: float) -> dict:
    import theme_radar as tr
    F = {k: P["F"][n] for k, n in (("o", "open"), ("h", "high"), ("l", "low"), ("c", "close"), ("v", "volume"))}
    C = F["c"]
    uni = P["uni"] if not floor else P["uni"] & (P["mcap"] >= floor)
    dv = (C * F["v"]).rolling(20, min_periods=20).mean()
    s50, hi = C.rolling(50, min_periods=50).mean(), C.rolling(252, min_periods=252).max()
    pc = C.shift(1)
    trg = np.fmax(np.fmax((F["h"] - F["l"]).to_numpy(), (F["h"] - pc).abs().to_numpy()), (F["l"] - pc).abs().to_numpy())
    atr = pd.DataFrame(trg, index=C.index, columns=C.columns).rolling(14, min_periods=14).mean()
    score = tr.rs_score(C.ffill(limit=5)).where(uni)
    pct = score.rank(axis=1, pct=True)
    rs = (pct * 99).clip(lower=1).round()
    liquid = uni & (dv >= MIN_DV) & (C > s50)
    pre = liquid & (C >= hi * NEAR_HIGH) & rs.notna()
    key = (rs + dv.rank(axis=1, pct=True) * .5).where(pre)
    rank = key.rank(axis=1, ascending=False, method="first")
    return {**{k: v.to_numpy(float) for k, v in F.items()}, "s50": s50.to_numpy(), "atr": atr.to_numpy(), "e21": C.ewm(span=21, adjust=False, min_periods=21).mean().to_numpy(),
            "rank": rank.to_numpy(), "liquid": liquid.to_numpy(), "ext": ((C - s50) / atr).to_numpy(), "dates": C.index, "syms": list(C.columns)}


def days(X: dict, a: str, b: str, every: bool = False) -> pd.DataFrame:
    """One row per listed stock and day: list and levels from the prior close, the day's label, its gap trade, its trade at the high, and the label trade at the close."""
    d0, d1 = X["dates"].searchsorted(pd.Timestamp(a)), X["dates"].searchsorted(pd.Timestamp(b), "right")
    on = (X["liquid"] if every else X["rank"] <= TOP_N) & (X["ext"] <= EXT_MAX) & (X["ext"] > 0)
    I, J = np.nonzero(on[d0 - 1:d1 - 1])
    I = I + d0
    o, h, l, c, s50 = (X[k] for k in ("o", "h", "l", "c", "s50"))  # noqa: E741
    cols = {k: np.asfortranarray(X[k]) for k in ("o", "l", "c", "s50")}
    R = []
    for i, j in zip(I, J):
        p, A = i - 1, X["atr"][i - 1, j]
        if not (np.isfinite(c[i, j]) and np.isfinite(o[i, j]) and A > 0 and np.isfinite(h[p, j])):
            continue
        ph, pl = h[p, j], l[p, j]
        col = [cols[k][:, j] for k in ("o", "l", "c", "s50")]
        lab = label_(o[i, j], h[i, j], l[i, j], c[i, j], ph, pl, (pl, X["e21"][p, j], s50[p, j]), TOL * A)
        g = hold = hi1 = hi2 = hh = np.nan
        both = False
        if o[i, j] > ph:
            g, hold = walk(*col, i, o[i, j], pl, A, True)
        elif h[i, j] > ph:
            hi2, hh = walk(*col, i, ph, pl, A, False)
            both = l[i, j] <= pl
            hi1 = walk(*col, i, ph, pl, A, True)[0]
        r, rh = walk(*col, i, c[i, j], l[i, j], A, False) if c[i, j] > l[i, j] else (np.nan, 0)
        f = [(c[min(i + n, len(c) - 1), j] - c[i, j]) / A for n in (5, 10)]
        R.append((i, j, X["rank"][p, j], lab, (o[i, j] - ph) / A, (o[i, j] - pl) / A, g, hold, hi1, hi2, hh, both, r, rh, (c[i, j] - l[i, j]) / A, *f))
    D = pd.DataFrame(R, columns=["k", "j", "rank", "lab", "gap", "stop_atr", "gap_r", "gap_hold", "in_r", "in_r2", "in_hold", "both", "r", "hold", "lstop", "f5", "f10"])
    D["date"], D["year"] = X["dates"][D.k], X["dates"][D.k].year
    return D


def load(arm: str, window: str) -> dict:
    import patch
    P = patch.panel(arm, window)
    m = pd.read_pickle(patch.EL / "wide_meta.pkl")
    names, dates = list(m["names"]), pd.DatetimeIndex(m["dates"])
    ix = P["F"]["close"].index
    a = dates.get_loc(ix[0])
    jj = [names.index(s) for s in P["F"]["close"].columns]
    P["mcap"] = pd.DataFrame(np.load(patch.EL / "wide_SHR.npy", mmap_mode="r")[a:a + len(ix)][:, jj], index=ix, columns=P["F"]["close"].columns) * P["F"]["close"]
    return P


def gap_block(D: pd.DataFrame) -> dict:
    g = D[D.gap_r.notna()].sort_values(["k", "j"]).reset_index(drop=True)
    g["hold"] = g.gap_hold
    one = g[one_at_a_time(g)]
    half = SPLIT[D.year.min() >= 2018]
    b = pd.cut(g.gap, GAPS, labels=GAP_NAMES)
    inday = D[D.in_r.notna()]
    halves = lambda d, col: [ev(d[d.year <= half][col])["R"], ev(d[d.year > half][col])["R"]]  # noqa: E731
    return {"all": ev(g.gap_r), "all_halves": halves(g, "gap_r"), "one": ev(one.gap_r), "one_halves": halves(one, "gap_r"), "split_after": int(half),
            "years": {int(y): [ev(d.gap_r)["R"], len(d)] for y, d in one.groupby("year")}, "bins": {n: ev(g.gap_r[b == n]) for n in GAP_NAMES},
            "stop": {n: ev(g.gap_r[(g.stop_atr > lo) & (g.stop_atr <= hi)]) for n, lo, hi in (("under 0.5 ATR", 0, .5), ("0.5-1", .5, 1), ("1-1.5", 1, 1.5), ("over 1.5", 1.5, 99))},
            "top10": ev(g.gap_r[g["rank"] <= 10]), "in_stopped": ev(inday.in_r), "in_other": ev(inday.in_r2), "in_both": round(float(inday.both.mean()), 3),
            "best3_out": ev(one.gap_r.sort_values()[3:-3])["R"]}


def label_block(D: pd.DataFrame) -> dict:
    half = SPLIT[D.year.min() >= 2018]
    night = D.groupby("k").r.transform("mean")
    out = {}
    for i, n in enumerate(LABELS):
        d = D[D.lab == i]
        out[n] = {**ev(d.r), "share": round(len(d) / len(D), 3), "h1": ev(d[d.year <= half].r)["R"], "h2": ev(d[d.year > half].r)["R"],
                  "vs_night": round(float((d.r - night[d.index]).mean()), 3), "years_ahead": int(sum((x.r - night[x.index]).mean() > 0 for _, x in d.groupby("year"))),
                  "years": int(d.year.nunique()), "stop": round(float(d.lstop.median()), 2), "r_tenth": ev(d[d.lstop >= .1].r)["R"], "f5": round(float(d.f5.mean()), 3), "f10": round(float(d.f10.mean()), 3)}
    out["every listed stock"] = {**ev(D.r), "h1": ev(D[D.year <= half].r)["R"], "h2": ev(D[D.year > half].r)["R"], "f5": round(float(D.f5.mean()), 3), "f10": round(float(D.f10.mean()), 3)}
    return out


def market(P: dict) -> pd.DataFrame:
    """The tape at each session's close (and SPY's open), read by the next day's trades one session later."""
    q, s = P["ix"]["QQQ"], P["ix"]["SPY"]
    c = q["close"].ffill()
    e21, s200 = c.ewm(span=21, adjust=False).mean(), c.rolling(200, min_periods=200).mean()
    off = c / c.rolling(20, min_periods=20).max() - 1
    return pd.DataFrame({"q200": c > s200, "q21": c > e21, "pull": (off.rolling(20).min() <= -.08) & (c > s200), "spy_gap": (s["open"] / s["close"].shift(1) - 1) * 100})


def cuts(D: pd.DataFrame, X: dict, P: dict) -> dict:
    """The gap trade and the undercut trade under each condition known before the fill: {trade: {condition: {level: n, R, win}}}."""
    M = market(P)
    corr = P["F"]["close"].ffill().pct_change(fill_method=None).rolling(60).corr(P["ix"]["SPY"]["close"].ffill().pct_change()).to_numpy()
    p, k, j = D.k.to_numpy() - 1, D.k.to_numpy(), D.j.to_numpy()
    prev = lambda a, n=0: a[p - n, j]  # noqa: E731
    c, h, l, A = (X[x] for x in ("c", "h", "l", "atr"))  # noqa: E741
    hi = pd.DataFrame(c).rolling(252, min_periods=252).max().to_numpy()
    rng = pd.DataFrame(h - l)
    lnk = pd.DataFrame(np.where(X["rank"] <= TOP_N, corr, np.nan))
    share = (lnk >= .5).sum(axis=1) / lnk.notna().sum(axis=1).clip(lower=1)
    B = {"QQQ vs its 200-day": np.where(M.q200.to_numpy()[p], "over", "under"), "QQQ vs its 21EMA": np.where(M.q21.to_numpy()[p], "over", "under"),
         "QQQ fell 8%+ in the last 20 sessions, over its 200-day": np.where(M.pull.to_numpy()[p], "yes", "no"),
         "leaders that move with SPY": np.where(share.to_numpy()[p] >= .4, "40%+", "under 40%"),
         "SPY's own open": pd.cut(M.spy_gap.to_numpy()[k], (-99, -.25, .25, 99), labels=("down 0.25%+", "flat", "up 0.25%+")).astype(str),
         "RS rank": pd.cut(D["rank"], (0, 10, 20, 30), labels=("1-10", "11-20", "21-30")).astype(str).to_numpy(),
         "moves with SPY": pd.cut(prev(corr), (-1.1, .2, .5, 1.1), labels=("under 0.2", "0.2-0.5", "0.5+")).astype(str),
         "over the 50-day": pd.cut(prev(X["ext"]), (0, 1, 2, 3, 4), labels=("0-1 ATR", "1-2", "2-3", "3-4")).astype(str),
         "off its 52-week closing high": pd.cut((prev(c) / prev(hi) - 1) * 100, (-99, -10, -5, -.001, 1), labels=("10-20%", "5-10%", "0-5%", "at the high")).astype(str),
         "day before": np.where(prev(rng.to_numpy()) <= prev(rng.rolling(7).min().to_numpy()), "narrowest of 7", np.where((prev(h) <= prev(h, 1)) & (prev(l) >= prev(l, 1)), "inside day", "other")),
         "vs its 21EMA the evening before": np.where(prev(c) > prev(X["e21"]), "over", "under")}
    out = {}
    for name, r in (("gap", D.gap_r), ("undercut", D.r.where(D.lab == 3))):
        ok = r.notna().to_numpy()
        out[name] = {"all": {"all": ev(r)}}
        for b, v in B.items():
            out[name][b] = {str(x): {**ev(r[ok & (v == x)]), "ex2020": ev(r[ok & (v == x) & (D.year != 2020)])["R"],
                                     "years": f"{sum(g.mean() > 0 for _, g in r[ok & (v == x)].groupby(D.year))}/{D.year[ok & (v == x)].nunique()}"} for x in sorted(set(v[ok])) if x != "nan"}
    return out


NEAR = 2.0              # ATRs over the 50-day the evening before: "near" is up to this, half of the list's own limit of 4


def near50(D: pd.DataFrame, X: dict, luck: bool = True) -> dict:
    """The gap trade and the break in the day by the evening before's distance over the 50-day, in whole ATRs, and near (up to NEAR) against far.
    luck: how often a gap this wide between near and far appears when each quarter's near and far averages swap sides at random (one-sided)."""
    D = D.assign(ext=X["ext"][D.k - 1, D.j], q=D.date.dt.year * 4 + D.date.dt.quarter)
    out = {}
    for name, col in (("gap", "gap_r"), ("in the day, stopped first", "in_r"), ("in the day, other order", "in_r2")):
        d = D[D[col].notna()]
        r, near = d[col], d.ext <= NEAR
        o = {f"{a}-{a + 1}": ev(r[(d.ext > a) & (d.ext <= a + 1)]) for a in range(4)}
        o["near"], o["far"] = ev(r[near]), ev(r[~near])
        o["ex2020"] = [ev(r[near & (d.year != 2020)])["R"], ev(r[~near & (d.year != 2020)])["R"]]
        y = pd.DataFrame({"y": d.year, "r": r, "n": near}).groupby(["y", "n"]).r.mean().unstack()
        o["years"] = {int(k): [round(float(v[True]), 2), round(float(v[False]), 2)] for k, v in y.iterrows()}
        o["years_ahead"] = f"{int((y[True] > y[False]).sum())}/{len(y)}"
        half = SPLIT[D.year.min() >= 2018]
        o["halves"] = [[ev(r[near & m])["R"], ev(r[~near & m])["R"]] for m in (d.year <= half, d.year > half)]
        o["best3_out"] = [ev(r[m].sort_values()[3:-3])["R"] for m in (near, ~near)]
        k = np.arange(len(X["dates"]))
        nights = pd.DataFrame({"k": d.k, "r": r, "n": near}).groupby(["k", "n"]).r.mean().unstack().dropna()
        o["same_night"] = [round(float((nights[True] - nights[False]).mean()), 3), len(nights)]
        if luck:
            rng = np.random.default_rng(7)
            g = pd.DataFrame({"q": d.q, "r": r, "n": near}).groupby(["q", "n"]).r.agg(["sum", "count"]).unstack(fill_value=0)
            sn, sf, cn, cf = (g[x][b].to_numpy(float) for x, b in (("sum", True), ("sum", False), ("count", True), ("count", False)))
            mid = (sn.sum() + sf.sum()) / (cn.sum() + cf.sum())
            en, ef = sn - mid * cn, sf - mid * cf          # flip each quarter's surprise as one block
            real = en.sum() / cn.sum() - ef.sum() / cf.sum()
            sg = rng.choice((-1, 1), (5000, len(g)))
            o["luck"] = round(float(((sg @ en) / cn.sum() - (sg @ ef) / cf.sum() >= real).mean()), 4)
        out[name] = o
    g = D[D.gap_r.notna()].sort_values(["k", "j"]).reset_index(drop=True)
    g["hold"] = g.gap_hold
    for n, m in (("near", g.ext <= NEAR), ("far", g.ext > NEAR)):
        h = g[m].reset_index(drop=True)
        h = h[one_at_a_time(h)]
        out["gap"][f"{n}_one"] = ev(h.gap_r)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    res = {}
    for window, arms in (("pub", (("today", 0), ("dated", 0), ("dated5", 5e9), ("dated10", 10e9))), ("early", (("dated", 0),))):
        P, was = None, None
        for arm, floor in arms:
            base = arm.rstrip("0123456789")
            if base != was:
                P, was = load(base, window), base
            X = frames(P, floor)
            D = days(X, *ERAS[window])
            key = f"{arm}_{window}"
            res[key] = {"gap": gap_block(D), "labels": label_block(D)}
            if key == "dated_pub":
                E = days(X, *ERAS[window], every=True)
                res[key]["every_liquid"] = {"all": ev(E.gap_r), "labels": {n: ev(E.r[E.lab == i]) for i, n in enumerate(LABELS)}}
                res[key]["every_liquid"]["near50"] = near50(E, X, luck=False)
                D.assign(ext=X["ext"][D.k - 1, D.j].round(2), sym=[X["syms"][j] for j in D.j])[["date", "sym", "rank", "lab", "gap", "gap_r", "gap_hold", "in_r", "in_r2", "r", "hold", "lstop", "ext"]].round(3).to_csv(a.out / "days_dated.csv.gz", index=False)
            res[key]["near50"] = near50(D, X)
            if arm == "dated":
                res[key]["cuts"] = cuts(D, X, P)
            g = res[key]["gap"]
            print(f"\n== {key}: gap, every signal {g['all']}  halves {g['all_halves']}\n   one at a time {g['one']}  halves {g['one_halves']}  best and worst 3 out {g['best3_out']}")
            print("   years", g["years"], "\n   in the day: stopped first", g["in_stopped"], "\n   other order", g["in_other"], "both", g["in_both"], "\n   top 10", g["top10"])
            print(pd.DataFrame(g["bins"]).T.to_string(), "\n", pd.DataFrame(g["stop"]).T.to_string())
            print(pd.DataFrame(res[key]["labels"]).T.to_string(), flush=True)
    for key, v in [*((k, v["near50"]) for k, v in res.items()), ("every liquid stock", res["dated_pub"]["every_liquid"]["near50"])]:
        print(f"\n== near the 50-day, {key}")
        for t, o in v.items():
            print(f"{t:26s}", " ".join(f"{a}: {o[a]['R']:+.2f} ({o[a]['n']})" for a in ("0-1", "1-2", "2-3", "3-4", "near", "far")),
                  {k: o[k] for k in o if k not in ("0-1", "1-2", "2-3", "3-4", "near", "far", "years")})
        print("  gap by year near/far", v["gap"]["years"], v["gap"]["near"])
    for t in ("gap", "undercut"):
        print(f"\n== {t}: trades, R (without 2020), years above zero | 2018-26 | 2008-17")
        for b, v in res["dated_pub"]["cuts"][t].items():
            for x, a_ in v.items():
                e = res["dated_early"]["cuts"][t][b].get(x, {})
                print(f"{b[:44]:44s} {x:16s} {a_['n']:6d} {a_['R']:+.2f} ({a_.get('ex2020')}) {a_.get('years')} | {e.get('n')} {e.get('R')} {e.get('years')}")
    print("\nevery liquid $1B+ stock over its 50-day:", json.dumps(res["dated_pub"]["every_liquid"]))
    (a.out / "results.json").write_text(json.dumps(res, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
