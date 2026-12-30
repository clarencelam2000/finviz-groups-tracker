#!/usr/bin/env python3
"""analyze_gap_trend_width.py — two follow-ups to the gap trade's three checks (GAP-TREND / GAP-WIDTH, 2026-12-30). The questions are the owner's, the cuts are ours.

Trend    "actual MA trends and relative trend and price trend": SPY, QQQ and IWM against eight averages each, every average's direction, every pair's order, all orderings of price / 21 / 50 / 200,
         price structure, QQQ and IWM against SPY. And the claim itself, "in downtrending markets funds use gap ups to sell": where stocks that open over the prior high close that day and later.
Width    "ATR widths, ATRp, and also the stop width as a percentage / fraction of ATR": bands of the stop, the prior day's bar, ATR %, ATR % against its own average, and the same open with other stops.
         Every band also inside the earlier rounds: the three checks, the Nasdaq zone, breaks during the day, undercuts.
Trades   the ones analyze_gap_filters.py read (dated $1B+ names, 2002-07 / 2008-17 / 2018-26, Top 30 by RS and ranks 31-100). 2002-07 was read once in that round, so it is no longer a blind period.
Rerun    EL=/tmp/el python3 scripts/analyze_gap_trend_width.py build  --out /tmp/gf      (needs analyze_gap_filters.py read first; ~1 min a window)
         python3 scripts/analyze_gap_trend_width.py report --out /tmp/gf --save knowledge/gap_trend_width --log
Study    knowledge/gap-trend-width-2026-12.md
"""
from __future__ import annotations

import argparse
import itertools
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "dated_universe")]
import analyze_feature_split as fs  # noqa: E402
import analyze_gap_filters as gf  # noqa: E402
import analyze_live_labels as ll  # noqa: E402

WINDOWS = {"pub": "2018-26", "early": "2008-17", "first": "2002-07"}
MAS = {"9E": 5, "10": 5, "20": 5, "21E": 5, "50": 10, "100": 20, "150": 20, "200": 20}      # average -> sessions its direction is read over (the feature library's choice, extended)
PAIRS = [(a, b) for a, b in itertools.combinations(MAS, 2) if (a, b) not in (("9E", "10"), ("20", "21E"))]
INDEXES = ("QQQ", "SPY", "IWM")
STOPS = {"half ATR": .5, "0.75 ATR": .75, "1 ATR": 1.0, "1.5 ATR": 1.5, "2 ATR": 2.0}       # stops tried instead of the prior low, below the open
RUNS = 5000


# ---------- build: what the saved reads don't carry ----------
def build(window: str, out: Path) -> None:
    ll.ERAS["first"] = ("2002-01-02", "2007-12-31")
    P = ll.load("dated", window)
    X = ll.frames(P, 0)
    D = pd.read_pickle(out / f"reads_{window}.pkl")["D"]
    o, h, l, c, A = (X[x] for x in ("o", "h", "l", "c", "atr"))  # noqa: E741
    k, j = D.k.to_numpy(), D.j.to_numpy()
    E = pd.DataFrame({"atr": A[k - 1, j], "o1": o[k - 1, j], "h1": h[k - 1, j], "l1": l[k - 1, j], "c1": c[k - 1, j], "c2": c[k - 2, j], "o": o[k, j], "h": h[k, j], "l": l[k, j], "c": c[k, j]})
    cols = {n: np.asfortranarray(X[n]) for n in ("o", "l", "c", "s50")}
    alt = {n: np.full(len(D), np.nan) for n in (*STOPS, "mid of the bar", "prior low, at most 1 ATR")}
    g = np.nonzero(D.gap_r.notna().to_numpy())[0]
    for i in g:
        kk, jj, e = k[i], j[i], E.o[i]
        col = [cols[n][:, jj] for n in ("o", "l", "c", "s50")]
        s = {n: e - w * E.atr[i] for n, w in STOPS.items()}
        s["mid of the bar"], s["prior low, at most 1 ATR"] = (E.h1[i] + E.l1[i]) / 2, max(E.l1[i], e - E.atr[i])
        for n, v in s.items():
            alt[n][i] = ll.walk(*col, kk, e, v, E.atr[i], True)[0]
    # every $1B+ stock that opens over its prior high: where it goes from that open, in its own ATRs, against the same day's other $1B+ stocks
    d0, d1 = X["dates"].searchsorted(pd.Timestamp(ll.ERAS[window][0])), X["dates"].searchsorted(pd.Timestamp(ll.ERAS[window][1]), "right")
    C = pd.DataFrame(c).ffill(limit=5).to_numpy()
    rows = []
    for t in range(d0, d1):
        ok = X["liquid"][t - 1] | (P["uni"].to_numpy()[t - 1] & (np.nan_to_num(c[t - 1] * X["v"][t - 1]) >= 2e7))
        ok &= np.isfinite(o[t]) & np.isfinite(c[t]) & (A[t - 1] > 0) & np.isfinite(h[t - 1])
        over = ok & (o[t] > h[t - 1])
        up = X["rank"][t - 1] <= 30
        r = {"date": X["dates"][t], "n_ok": int(ok.sum()), "n_over": int(over.sum()), "n_list": int((over & up).sum())}
        for f in (0, 1, 5, 10, 20):
            if t + f < len(c):
                m = np.clip((C[t + f] - o[t]) / A[t - 1], -15, 15)
                r[f"over_{f}"], r[f"rest_{f}"], r[f"list_{f}"] = nm(m[over]), nm(m[ok & ~over]), nm(m[over & up])
        r["red"] = nm((c[t] < o[t])[over].astype(float))
        r["under_low"] = nm((l[t] <= l[t - 1])[over].astype(float))
        r["red_list"] = nm((c[t] < o[t])[over & up].astype(float))
        rows.append(r)
    pd.to_pickle({"E": E, "alt": pd.DataFrame(alt), "day": pd.DataFrame(rows).set_index("date"), "ix": P["ix"]}, out / f"extra_{window}.pkl")
    print(window, len(D), len(g), len(rows))


def nm(a: np.ndarray) -> float:
    a = a[np.isfinite(a)]
    return float(a.mean()) if len(a) else np.nan


# ---------- trend reads, all at the close before the open ----------
def averages(c: pd.Series) -> pd.DataFrame:
    """PURE. Close and the eight averages."""
    M = {"price": c}
    for m in MAS:
        n = int(m.rstrip("E"))
        M[m] = c.ewm(span=n, adjust=False, min_periods=n).mean() if m.endswith("E") else c.rolling(n).mean()
    return pd.DataFrame(M)


def swings(h: pd.Series, l: pd.Series, n: int = 20) -> pd.Series:  # noqa: E741
    """PURE. Price structure over two back-to-back n-session windows: 'higher high, higher low', 'lower high, lower low', or 'mixed'."""
    hh, ll_ = h.rolling(n).max(), l.rolling(n).min()
    a, b = hh > hh.shift(n), ll_ > ll_.shift(n)
    return pd.Series(np.select([a & b, ~a & ~b], ["higher high, higher low", "lower high, lower low"], "mixed"), h.index).where(hh.shift(n).notna())


def trend_reads(ix: dict) -> pd.DataFrame:
    """PURE. One yes / no column per read, on each close (True / False / NaN when there isn't enough history)."""
    R = {}
    for s in INDEXES:
        q = ix[s].dropna(subset=["close"])
        M = averages(q["close"])
        up = {m: M[m] > M[m].shift(n) for m, n in MAS.items()}
        ok = {m: M[m].shift(n).notna() for m, n in MAS.items()}
        for m in MAS:
            over, k = M.price > M[m], ok[m]
            R[f"{s}|vs|over {m}"] = over.where(k)
            R[f"{s}|dir|{m} rising"] = up[m].where(k)
            for a, an in ((True, "over"), (False, "under")):
                for b, bn in ((True, "rising"), (False, "falling")):
                    R[f"{s}|state|{an} a {bn} {m}"] = ((over == a) & (up[m] == b)).where(k)
        for a, b in PAIRS:
            R[f"{s}|pair|{a} over {b}"] = (M[a] > M[b]).where(ok[b])
        for a, b in (("21E", "50"), ("50", "200"), ("20", "50"), ("50", "150"), ("21E", "200")):
            k = ok[a] & ok[b]
            R[f"{s}|both|{a} over {b}, both rising"] = ((M[a] > M[b]) & up[a] & up[b]).where(k)
            R[f"{s}|both|{a} under {b}, both falling"] = ((M[a] < M[b]) & ~up[a] & ~up[b]).where(k)
        F = M[["price", "21E", "50", "200"]].dropna().set_axis(["price", "21", "50", "200"], axis=1)
        v = F.to_numpy()
        names = np.array(F.columns)
        o = pd.Series([" > ".join(names[i]) for i in np.argsort(-v, axis=1, kind="stable")], F.index)
        for p in itertools.permutations(F.columns):
            R[f"{s}|order|{' > '.join(p)}"] = (o == " > ".join(p)).reindex(M.index).where(ok["200"])
        k = ok["200"]
        full = (M.price > M["21E"]) & (M["21E"] > M["50"]) & (M["50"] > M["200"])
        none = (M.price < M["21E"]) & (M["21E"] < M["50"]) & (M["50"] < M["200"])
        R[f"{s}|trend|full uptrend: in order, all rising"] = (full & up["21E"] & up["50"] & up["200"]).where(k)
        R[f"{s}|trend|full downtrend: in order, all falling"] = (none & ~up["21E"] & ~up["50"] & ~up["200"]).where(k)
        R[f"{s}|trend|under all eight averages"] = M[list(MAS)].gt(M.price, axis=0).all(axis=1).where(k)
        R[f"{s}|trend|over all eight averages"] = M[list(MAS)].lt(M.price, axis=0).all(axis=1).where(k)
        R[f"{s}|trend|all eight rising"] = pd.DataFrame(up).all(axis=1).where(k)
        R[f"{s}|trend|all eight falling"] = (~pd.DataFrame(up)).all(axis=1).where(k)
        R[f"{s}|trend|turning up: 21 rising, 50 and 200 falling"] = (up["21E"] & ~up["50"] & ~up["200"]).where(k)
        R[f"{s}|trend|rolling over: 21 falling, 50 and 200 rising"] = (~up["21E"] & up["50"] & up["200"]).where(k)
        w = swings(q["high"], q["low"])
        for n in ("higher high, higher low", "lower high, lower low"):
            R[f"{s}|price|{n} (20 v 20 sessions)"] = (w == n).where(w.notna())
        for n in (20, 60, 120):
            R[f"{s}|price|up over {n} sessions"] = (M.price > M.price.shift(n)).where(M.price.shift(n).notna())
    b = ix["SPY"]["close"]
    for s in ("QQQ", "IWM"):
        rel = (ix[s]["close"] / b).dropna()
        for n, d in ((21, 5), (50, 10), (200, 20)):
            a = rel.rolling(n).mean()
            k = a.shift(d).notna()
            R[f"{s}/SPY|relative|over its {n}-day"] = (rel > a).where(k)
            R[f"{s}/SPY|relative|{n}-day rising"] = (a > a.shift(d)).where(k)
            R[f"{s}/SPY|relative|under a falling {n}-day"] = ((rel < a) & (a < a.shift(d))).where(k)
    return pd.DataFrame(R).astype("float32")


def luck(sets: list, runs: int = RUNS) -> pd.DataFrame:
    """PURE. sets = [(r, quarter code, trades x reads array of 1 / 0 / NaN)]. Each read's yes-minus-no gap over its standard error, averaged over the sets; quarters flipped as blocks in every set
    at once. own = how often luck does as well on that read, all = how often the best of every read tried does."""
    qn = max(q.max() for _, q, _ in sets) + 1
    S = np.zeros((sets[0][2].shape[1], qn))
    for r, q, B in sets:
        for i in range(B.shape[1]):
            hi, lo = B[:, i] == 1, B[:, i] == 0
            if min(hi.sum(), lo.sum()) < gf.MIN_SIDE:
                continue
            se = np.sqrt(r[hi].var() / hi.sum() + r[lo].var() / lo.sum())
            d = r - r[hi | lo].mean()
            S[i] += (np.bincount(q[hi], d[hi], qn) / hi.sum() - np.bincount(q[lo], d[lo], qn) / lo.sum()) / se / np.sqrt(len(sets))
    sd = np.sqrt((S ** 2).sum(1))
    sd[sd == 0] = np.inf
    f = np.random.default_rng(5).choice((-1.0, 1.0), (runs, qn)).astype("float32")
    N = np.abs(f @ S.T.astype("float32"))
    z, best = S.sum(1) / sd, (N / sd).max(1)
    return pd.DataFrame({"score": z, "own": ((N >= np.abs(S.sum(1))).sum(0) + 1) / (runs + 1), "all": [((best >= abs(x)).sum() + 1) / (runs + 1) for x in z]})


# ---------- report ----------
# The Nasdaq's trend as six states that never overlap, in the order they are checked. The nightly job (scripts/gap_checks.py trend_read) and the app use the first three.
STATES = {"down": "QQQ|trend|full downtrend: in order, all falling", "turn": "QQQ|state|over a falling 50", "up": "QQQ|trend|full uptrend: in order, all rising",
          "under a falling 50, other": "QQQ|state|under a falling 50", "under a rising 50": "QQQ|state|under a rising 50"}
REST = "over a rising 50, other"
BANDS = {"atr_pct": (0, 3, 4, 5, 6, 8, 99), "stop_pct": (0, 3, 5, 8, 99), "stop_atr": (0, .75, 1, 1.5, 2, 99), "bar": (0, .5, .75, 1, 1.5, 2, 99), "atrp": (0, .8, .9, 1, 1.1, 1.2, 9)}
CALM = 4.0              # ATR as % of price: "calm" in the app at or under this


def stat(d: pd.DataFrame, col: str = "gap_r") -> dict:
    e = ll.ev(d[col])
    if e["n"] and col == "gap_r":
        e.update(day1=round(float((d.gap_hold == 0).mean()), 3), x20=ll.ev(d.gap_r[d.year != 2020])["R"], pct=round(float((d.gap_r * d.stop_pct).mean()), 2), total=round(float(d.gap_r.sum())))
    return e


def rn(r: pd.Series) -> list:
    return [ll.ev(r)["R"], int(len(r))]


def load(out: Path) -> dict:
    G = {}
    for w in WINDOWS:
        a, b = pd.read_pickle(out / f"reads_{w}.pkl"), pd.read_pickle(out / f"extra_{w}.pkl")
        D, Z, E = a["D"], a["Z"], b["E"]
        K = gf.checks(Z)
        T = pd.concat([D, E, b["alt"].add_prefix("alt:")], axis=1).assign(zone=K.zone, near=K.near, etf=K.etf, n3=K.sum(axis=1), atr_pct=E.atr / E.c1 * 100, stop_pct=(E.o - E.l1) / E.o * 100,
                                                                          atrp=Z.atr_ratio50, bar=(E.h1 - E.l1) / E.atr)
        R = trend_reads(b["ix"])
        at = R.shift(1).reindex(pd.DatetimeIndex(D.date))            # the close before the open
        T["state"] = np.select([at[n].to_numpy() == 1 for n in STATES.values()], list(STATES), REST)
        G[w] = dict(T=T, day=b["day"], R=R, at=at.to_numpy(), q=b["ix"]["QQQ"]["close"].dropna())
    return G


def by_state(T: pd.DataFrame, s: str) -> dict:
    """One Nasdaq state: the gap trade in it and out of it, inside the earlier rounds, by year, and the other entries."""
    top, on = T["rank"] <= 30, T.state == s
    g = T.gap_r.notna()
    d, k = T[g & top & on], np.sort(T.k[g & top & on].unique())
    days, tot = d.k.nunique(), T.gap_r[g & top]
    e = {"yes": stat(d), "no": stat(T[g & top & ~on]), "stretches": int((np.diff(k) > 10).sum() + 1) if len(k) else 0, "share_of_trades": round(len(d) / len(tot), 3), "share_of_total_R": round(float(d.gap_r.sum() / tot.sum()), 2),
         "zone": {z: rn(d.gap_r[d.zone == v]) for z, v in (("in", True), ("out", False))}, "checks": [rn(d.gap_r[d.n3 == i]) for i in range(4)], "near": [rn(d.gap_r[d.near == v]) for v in (True, False)],
         "calm": [rn(d.gap_r[(d.atr_pct <= CALM) == v]) for v in (True, False)], "31-100": [rn(T.gap_r[g & ~top & m]) for m in (on, ~on)], "x3": round(float(d.gap_r.sort_values().iloc[3:-3].mean()), 2) if len(d) > 20 else None,
         "years": {int(y): rn(v) for y, v in d.groupby("year").gap_r}, "sessions": days}
    h = d.assign(hold=d.gap_hold).reset_index(drop=True)
    e["one_at_a_time"] = rn(h.gap_r[ll.one_at_a_time(h)])
    for t, c, m in (("break, stopped first", "in_r", T.in_r.notna()), ("break, other order", "in_r2", T.in_r2.notna()), ("undercut", "r", (T.lab == 3) & T.r.notna())):
        e[t] = [rn(T[c][m & top & v]) for v in (on, ~on)] + [rn(T[c][m & ~top & v]) for v in (on, ~on)]
    return e


def turn_grid(T: pd.DataFrame, q: pd.Series) -> dict:
    """The same idea with other lengths: QQQ over a falling n-day, direction read over s sessions; and by how many closes in a row it had been true (50-day, 10)."""
    r = T.gap_r[T.gap_r.notna() & (T["rank"] <= 30)]
    at = pd.DatetimeIndex(T.date[r.index])
    out = {}
    for n in (20, 30, 40, 50, 60, 80, 100):
        a = q.rolling(n).mean()
        for s in (5, 10, 20):
            out[f"{n}-day, {s}"] = rn(r[((q > a) & (a < a.shift(s))).shift(1, fill_value=False).reindex(at).to_numpy()])
    a = q.rolling(50).mean()
    m = (q > a) & (a < a.shift(10))
    run = m.groupby((~m).cumsum()).cumsum().shift(1).reindex(at).to_numpy()
    out["day in a row"] = {f"{a}-{b}": rn(r[(run >= a) & (run <= b)]) for a, b in ((1, 2), (3, 5), (6, 10), (11, 99))}
    return out


def sold(day: pd.DataFrame, R: pd.DataFrame) -> dict:
    """The owner's claim itself. Per day, then averaged: stocks that opened over the prior high against the same day's other stocks, from the open, in each stock's own ATRs."""
    out = {}
    for n, c in {"every day": None, "QQQ full downtrend": STATES["down"], "QQQ full uptrend": STATES["up"], "QQQ over a falling 50-day": STATES["turn"], "QQQ under a falling 200-day": "QQQ|state|under a falling 200",
                 "SPY under a falling 200-day": "SPY|state|under a falling 200"}.items():
        d = day if c is None else day[(R[c].shift(1).reindex(day.index) == 1).to_numpy()]
        out[n] = {"days": len(d), "closed under its open": round(float(d.red.mean()), 3), **{f"{w}_{f}": round(float(d[f"{w}_{f}"].mean()), 3) for w in ("over", "rest", "list") for f in (0, 5, 20)}}
    return out


def width(T: pd.DataFrame) -> dict:
    g = T.gap_r.notna()
    d, low = T[g & (T["rank"] <= 30)], T[g & (T["rank"] > 30)]
    out = {}
    for c, cuts in BANDS.items():
        x, y = pd.cut(d[c], cuts), pd.cut(low[c], cuts)
        out[c] = {}
        for b in x.cat.categories:
            v = d[x == b]
            out[c][str(b)] = {**stat(v), "31-100": rn(low.gap_r[y == b]), "zone": [rn(v.gap_r[v.zone == z]) for z in (True, False)], "checks": [rn(v.gap_r[v.n3 == i]) for i in range(4)], "near": [rn(v.gap_r[v.near == z]) for z in (True, False)],
                              **{t: rn(T[k][m & (T["rank"] <= 30) & (pd.cut(T[c], cuts) == b)]) for t, k, m in (("break, stopped first", "in_r", T.in_r.notna()), ("undercut", "r", (T.lab == 3) & T.r.notna())) if c in ("atr_pct", "bar", "atrp")}}
    out["calm"] = {n: rn(d.gap_r[m]) for n, m in (("calm", d.atr_pct <= CALM), ("not", d.atr_pct > CALM), ("calm x2020", (d.atr_pct <= CALM) & (d.year != 2020)), ("not x2020", (d.atr_pct > CALM) & (d.year != 2020)))}
    out["calm_years"] = [sum(bool(v.gap_r[v.atr_pct <= CALM].mean() > v.gap_r[v.atr_pct > CALM].mean()) for _, v in d.groupby("year")), d.year.nunique()]
    # inside the three checks: calm against not, by how many of the stock's own two were met, on evenings in the zone and out of it; "2-3 of 3" is what the app groups by
    own = d.near.astype(int) + d.etf
    out["calm_cells"] = {z: {n: [stat(d[(d.zone == v) & m & ((d.atr_pct <= CALM) == c)]) for c in (True, False)] for n, m in (("0", own == 0), ("1", own == 1), ("2", own == 2), ("1-2", own >= 1), ("any", own >= 0))} for z, v in (("in", True), ("out", False))}
    out["calm_cuts"] = {str(x): [rn(d.gap_r[d.atr_pct <= x]), rn(d.gap_r[d.atr_pct > x])] for x in (2.5, 3, 3.5, 4, 4.5, 5, 6)}
    z = d[d.zone & (own >= 1)]             # the app's group again: other cuts, years ahead, and both sides without their 5 best stocks
    out["zone_calm_cuts"] = {str(x): [rn(z.gap_r[z.atr_pct <= x]), rn(z.gap_r[z.atr_pct > x])] for x in (3, 3.5, 4, 4.5, 5)}
    yy = z.assign(c=z.atr_pct <= CALM).groupby(["year", "c"]).gap_r.mean().unstack().dropna()
    out["zone_calm_years"] = [int((yy[True] > yy[False]).sum()), len(yy)]
    out["zone_calm_less_best_stocks"] = {str(n): [rn(v.gap_r[~v.sym.isin(v.groupby("sym").gap_r.sum().nlargest(n).index)]) for v in (z[z.atr_pct <= CALM], z[z.atr_pct > CALM])] for n in (1, 5)}
    t = z[z.state == "turn"]
    out["zone_calm_turn"] = [rn(t.gap_r[t.atr_pct <= CALM]), rn(t.gap_r[t.atr_pct > CALM])]
    out["calm_size"] = {n: [rn(d.gap_r[m & (d.atr_pct <= CALM)]), rn(d.gap_r[m & (d.atr_pct > CALM)])] for n, m in (("$5B+", d.cap >= 5), ("under $5B", d.cap < 5))}
    out["calm_31-100"] = [rn(low.gap_r[low.atr_pct <= CALM]), rn(low.gap_r[low.atr_pct > CALM])]
    out["calm_entries"] = {t: [rn(T[k][m & (T["rank"] <= 30) & ((T.atr_pct <= CALM) == c)]) for c in (True, False)] for t, k, m in (("break, stopped first", "in_r", T.in_r.notna()), ("break, other order", "in_r2", T.in_r2.notna()), ("undercut", "r", (T.lab == 3) & T.r.notna()))}
    s2 = d.assign(c=d.atr_pct <= CALM).groupby(["k", "c"]).gap_r.mean().unstack().dropna()
    out["calm_same_morning"] = [round(float((s2[True] - s2[False]).mean()), 2), len(s2)]
    rel = d.atr_pct / d.groupby("date").atr_pct.transform("median")
    out["against the same morning's median"] = [rn(d.gap_r[m]) for m in (rel <= .85, (rel > .85) & (rel <= 1.15), rel > 1.15)]
    wide = d.bar > 1.25
    out["other stops"] = {c.removeprefix("alt:"): {n: [*rn(d[c][m]), round(float((d[c][m] > 0).mean()), 2)] for n, m in (("all", d.gap_r > -99), ("bar over 1.25 ATR", wide), ("stop over 1 ATR", d.stop_atr > 1), ("2-3 checks", d.n3 >= 2))}
                          for c in ["gap_r", *[c for c in d if c.startswith("alt:")]]}
    return out


NEW = [("volatility", "bar_atr", "Prior day's high-low range, ATR"), ("volatility", "bar_pct", "Prior day's high-low range, % of price"),
       *[("market", f"{k.lower()}_{a}", t.format(k)) for k in ("SPY", "QQQ") for a, t in (("turn50", "{} back over a 50-day average that still falls (1/0)"),
                                                                                         ("trend", "{}: 1 = price, 21, 50, 200-day in order and all rising, -1 = the reverse, all falling, else 0"))]]


def page_meta(page: str, new: list) -> pd.DataFrame:
    """PURE. The library page's features (family, name, text) in page order, with new ones added at the end of their family."""
    rows, fam = [], ""
    for line in page[page.index("<!-- table:start -->"):page.index("<!-- table:end -->")].splitlines():
        if line.startswith("### "):
            fam = line[4:].rsplit(" (", 1)[0].lower()
        elif line.startswith("| `"):
            c = line.split(" | ")
            rows.append((fam, c[0].strip("| `"), c[1]))
    order, have = list(dict.fromkeys(r[0] for r in rows)), {r[1] for r in rows}
    return pd.DataFrame([r for f in order for r in [*[x for x in rows if x[0] == f], *[x for x in new if x[0] == f and x[1] not in have]]], columns=["family", "name", "text"])


def feature_rows(d: pd.DataFrame, B: np.ndarray, names: list, q: np.ndarray, tag: str) -> list[dict]:
    """The features this study added to the library, on its trades: on minus off for a flag, uptrend minus downtrend for the trend, top fifth minus bottom fifth for the bars."""
    r, out = d.gap_r.to_numpy(), []
    at = lambda n: B[:, names.index(n)] == 1  # noqa: E731
    X = {}
    for k in ("SPY", "QQQ"):
        t = at(f"{k}|state|over a falling 50")
        X[("market", f"{k.lower()}_turn50")] = (t, ~t)
        X[("market", f"{k.lower()}_trend")] = (at(f"{k}|trend|full uptrend: in order, all rising"), at(f"{k}|trend|full downtrend: in order, all falling"))
    for n, v in (("bar_atr", d.bar), ("bar_pct", (d.h1 - d.l1) / d.c1)):
        X[("volatility", n)] = ((v >= v.quantile(.8)).to_numpy(), (v <= v.quantile(.2)).to_numpy())
    for (fam, n), (hi, lo) in X.items():
        own = luck([(r, q, np.where(hi, 1.0, np.where(lo, 0.0, np.nan))[:, None])]).own[0]
        out.append({"study": "GAP-TREND 2026-12-30", "trades": tag, "exit": "s50a", "family": fam, "feature": n, "n": len(r), "gap": r[hi].mean() - r[lo].mean(), "luck_own": own})
    return out


def report(out: Path, save: Path, log: bool = False) -> None:
    G = load(out)
    save.mkdir(parents=True, exist_ok=True)
    names, sets, tab, res, feats = list(G["pub"]["R"].columns), [], {}, {}, []
    qs = pd.period_range("2002Q1", "2026Q4", freq="Q")
    for w, lab in WINDOWS.items():
        T, B = G[w]["T"], G[w]["at"]
        own = np.column_stack([T.atr_pct <= CALM, T.stop_pct <= 3, T.stop_atr <= 1, T.bar <= 1, T.atrp <= .9]).astype(float)
        for top in (True, False):
            m = (T.gap_r.notna() & ((T["rank"] <= 30) == top)).to_numpy()
            r, b, z = T.gap_r.to_numpy()[m], np.column_stack([B[m], own[m]]), T.zone.to_numpy()[m]
            q = qs.get_indexer(T.date[m].dt.to_period("Q"))
            sets.append((r, q, b))
            if top and w != "first":
                feats += feature_rows(T[m], B[m], names, q, {"pub": "gap", "early": "gap08"}[w])
            for tn, k in ((("top30", np.ones(len(r), bool)), ("top30 in zone", z), ("top30 out of zone", ~z)) if top else (("31-100", np.ones(len(r), bool)),)):
                for v, vn in ((1, "yes"), (0, "no")):
                    tab[f"{tn} {lab} {vn}"] = [r[(x == v) & k].mean() if ((x == v) & k).any() else np.nan for x in b.T]
                tab[f"{tn} {lab} n"] = [int(((x == 1) & k).sum()) for x in b.T]
    F = pd.DataFrame(tab, index=[*names, "stock|ATR 4% of price or less", "stock|stop 3% or less", "stock|stop 1 ATR or less", "stock|prior bar 1 ATR or less", "stock|ATR% 0.9x its 50-day average or less"])
    F = F.join(luck(sets).set_index(F.index))
    F.round(4).to_csv(save / "trend_reads.csv", index_label="read")
    for w, lab in WINDOWS.items():
        T = G[w]["T"]
        res[lab] = {"all": stat(T[T.gap_r.notna() & (T["rank"] <= 30)]), "states": {s: by_state(T, s) for s in [*STATES, REST]}, "turn_grid": turn_grid(T, G[w]["q"]), "sold": sold(G[w]["day"], G[w]["R"]), "width": width(T)}
    # chosen on one period alone (n >= 300, either direction, over its standard error), what the best trend read did in the other two
    res["picked_by_one_period"] = {}
    X = F.iloc[:len(names)]
    for i, (w, lab) in enumerate(WINDOWS.items()):
        s = luck([sets[2 * i]], 50).score.to_numpy()[:len(names)]
        ok = np.where(X[f"top30 {lab} n"] >= 300, s, 0)
        b = int(np.argmax(ok))
        res["picked_by_one_period"][lab] = {"best": names[b], "turn_place": int((ok > ok[names.index(STATES["turn"])]).sum() + 1), **{x: [round(float(X[f"top30 {x} {v}"].iloc[b]), 2) for v in ("yes", "no")] for x in WINDOWS.values()}}
    (save / "results.json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    if log:
        fs.log(pd.DataFrame(feats), page_meta(fs.LIBRARY.read_text(), NEW))
    print(len(F), "reads;", json.dumps(res["picked_by_one_period"]))
    for lab in WINDOWS.values():
        print(lab, {s: (v["yes"]["R"], v["yes"]["n"], v["no"]["R"]) for s, v in res[lab]["states"].items()})
    print(F.loc[[*STATES.values(), *F.index[-5:]], ["score", "own", "all"]].round(3))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=("build", "report"))
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--save", type=Path)
    ap.add_argument("--log", action="store_true", help="add this study's features to knowledge/features/results.csv and the library page")
    ap.add_argument("--window", choices=tuple(WINDOWS))
    a = ap.parse_args(argv)
    if a.mode == "build":
        for w in [a.window] if a.window else WINDOWS:
            build(w, a.out)
    else:
        report(a.out, a.save, a.log)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
