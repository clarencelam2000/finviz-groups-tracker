"""dated.py - clean growth on a universe picked by its size ON THE DAY, 2011-2026 (FUND-EARLY, 2026-12-25). Every choice is OURS.

The main study uses today's radar names, which flatters every R and return level. Here a name counts on a date only if it was worth
$1B+ and traded $20M+ a day that day (panel and signals of scripts/early_leaders_hold/, PR 727: 4,020 names, 2001-2026; companies that
were bought or delisted before about late 2024 are still missing, see survivorship.py for a universe with those in).
It also adds years the main study never looked at: 2011-2017.
Sales and share growth: SEC frames API per calendar quarter, used from 105 days after the calendar quarter's end (no filing date in
that file, so this is later than the real filing nearly always).  Clean growth, strong group: as clean_growth.py.
Outputs: dated_basket.csv, dated_years.csv, dated_trades.csv, dated_same_evening.csv, dated_gap.csv, dated_dilution.csv, dated_shares_steps.csv, dated_noise.csv, dated_early.csv, dated_path.csv, dated_quiet.csv, dated_panel.parquet.
Inputs: EL = folder with wide_{O,H,L,C,V,RAW}.npy, wide_meta.pkl and feat_wide/ (build_wide_panel.py, then signals.py wide).
Rerun: EL=/tmp/el python3 -I scripts/leader_greens/fundamentals/dated.py       (~2 min)
"""
import os
import sys
import warnings
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "edges"), str(HERE.parent)]
import numpy as np
import pandas as pd

import fetch_sec as s
import survivorship as sv
from common import _find, fs

warnings.simplefilter("ignore")
EL, OUT, LAG, STEP = Path(os.environ.get("EL", "/tmp/el")), s.OUT, 105, 20
ERAS = {"2011-17": (2011, 2017), "2018-21": (2018, 2021), "2022-26": (2022, 2026)}


def ciks(names, ent):
    """ticker -> company: SEC's current list, then the delisted list's own number, then an exact cleaned-up name."""
    want = s.tickers()
    q = pd.read_csv(os.environ.get("QUOTELINKS", "/mnt/project-files/early-leaders/panel/quotelinks_delisted.csv"))
    dead = q[q.cik.notna()].drop_duplicates("symbol", keep="last").set_index("symbol").cik.astype(int).to_dict()
    fx = pd.read_pickle(sv.TMP / "fx_all.pkl")
    sy = next(c for c in fx if c.upper() == "SYMBOL")
    nm = fx.drop_duplicates(sy, keep="last").set_index(sy).desc.to_dict()
    out = {}
    for t in names:
        c = want.get(s.norm(t)) or dead.get(t)
        if c is None and t in nm:
            e = ent.get(sv.key(nm[t]))
            c = next(iter(e)) if e and len(e) == 1 else None
        out[t] = c
    return out


def main():
    m = pd.read_pickle(EL / "wide_meta.pkl")
    names, dates = list(m["names"]), pd.DatetimeIndex(m["dates"])
    X = {k: np.load(EL / f"wide_{k}.npy") for k in "OHLC"}
    f = {k: np.load(EL / "feat_wide" / f"{k}.npy") for k in ("RS", "grs", "liq")}
    F, en = sv.fundamentals(2009)
    ent = {}
    for c, n in en.items():
        ent.setdefault(sv.key(n), set()).add(c)
    cik = ciks(names, ent)
    # calendar quarter known on each day
    d = dates - pd.Timedelta(days=LAG)
    pq = pd.PeriodIndex(d, freq="Q") - 1
    known = (pq.year * 4 + pq.quarter - 1).to_numpy()
    q0, q1 = known.min() - 1, known.max()
    G, S = (np.full((q1 - q0 + 1, len(names)), np.nan) for _ in range(2))
    ix = {c: j for j, t in enumerate(names) if (c := cik[t]) is not None}
    more = {}
    for j, t in enumerate(names):
        if cik[t] is not None:
            more.setdefault(cik[t], []).append(j)
    for (c, n), g, sh in zip(F.index, F.rev.to_numpy(), F.sh.to_numpy()):
        if c in ix and q0 <= n <= q1:
            G[n - q0, more[c]], S[n - q0, more[c]] = g, sh
    # splits from 20 to 480 days after the quarter's end, read off the panel: raw price / split-adjusted price steps down at each split
    ratio = pd.DataFrame(np.load(EL / "wide_RAW.npy") / X["C"]).ffill().bfill().to_numpy(float)
    for i in range(len(S)):
        n = i + q0
        end = pd.Period(year=n // 4, quarter=n % 4 + 1, freq="Q").end_time
        a, b = (min(int(np.searchsorted(dates, end + pd.Timedelta(days=z))), len(dates) - 1) for z in (20, 480))
        S[i] = sv.share_growth(S[i], np.nan_to_num(ratio[a] / ratio[b], nan=1.0))
    k = known - q0
    g0, g1, shg = G[k], G[k - 1], S[k]
    has = np.isfinite(g0) & np.isfinite(g1) & np.isfinite(shg)
    C0 = pd.DataFrame(X["C"]).ffill(limit=5).to_numpy(float)
    U = f["liq"].astype(bool) & has & np.isfinite(C0)
    CL = U & (g0 >= 25) & (g1 >= 25) & (shg < 10)
    SG = (f["grs"] >= 0.7)
    t0 = int(np.searchsorted(dates, pd.Timestamp("2011-01-01")))
    yrs = dates.year.to_numpy()
    cov = pd.DataFrame(dict(y=yrs, a=f["liq"].sum(1), b=U.sum(1), c=CL.sum(1)))[t0:].groupby("y").mean()
    print("names a day: liquid $1B+, with sales and share data, clean growth\n", cov.round(0).T.to_string())
    # baskets, four start days averaged; prices only (no dividends) for every line, QQQ and SPY too
    R = np.zeros_like(C0)
    R[1:] = np.nan_to_num(C0[1:] / C0[:-1] - 1)
    sets = {"Every $1B+ liquid name with sales data": U, "Clean growth": CL, "Not clean growth": U & ~CL, "Growth, shares up 10%+": U & (g0 >= 25) & (g1 >= 25) & (shg >= 10),
            "Clean growth, group rank 0.7+": CL & SG, "Not clean growth, group rank 0.7+": U & ~CL & SG, "Clean growth, RS 90+": CL & (f["RS"] >= 90), "Not clean growth, RS 90+": U & ~CL & (f["RS"] >= 90)}
    curves = {}
    for nm, M in sets.items():
        tot = np.zeros(len(dates))
        for off in range(0, STEP, STEP // 4):
            w, r = np.zeros(len(names)), np.zeros(len(dates))
            for t in range(t0 + off, len(dates)):
                # today's return on what was held at last night's close
                r[t] = (w * R[t]).sum()
                w = w * (1 + R[t]) / (1 + r[t])
                if (t - t0 - off) % STEP == 0 and M[t].sum() >= 5:
                    nw = M[t] / M[t].sum()
                    r[t] -= 0.002 * np.abs(nw - w).sum() / 2
                    w = nw
            tot += r / 4
        curves[nm] = tot
    for x in ("QQQ", "SPY"):
        curves[x] = R[:, names.index(x)]
    P = pd.DataFrame(curves, index=dates)[t0 + STEP:]
    rows = []
    for nm in P:
        r = P[nm]
        a = lambda z: ((1 + z).prod() ** (252 / len(z)) - 1) * 100
        eq = (1 + r).cumprod()
        rows.append(dict(basket=nm, a_year=a(r), **{e: a(r[(r.index.year >= y0) & (r.index.year <= y1)]) for e, (y0, y1) in ERAS.items()}, max_drawdown=(eq / eq.cummax() - 1).min() * 100, sharpe=r.mean() / r.std() * 252 ** 0.5))
    T = pd.DataFrame(rows).round(2)
    T.to_csv(OUT / "dated_basket.csv", index=False)
    Y = (((1 + P).groupby(P.index.year).prod() - 1) * 100).round(1)
    Y.to_csv(OUT / "dated_years.csv")
    print(T.to_string(), "\n", Y.T.to_string())
    # trades: weekly flags, next prior-day-high break within 20 sessions, exit on a close under the 50-day
    t_ = lambda x: np.ascontiguousarray(np.asarray(x, float).T)
    pc = np.vstack([np.full((1, len(names)), np.nan), X["C"][:-1]])
    tr = np.fmax(X["H"] - X["L"], np.fmax(np.abs(X["H"] - pc), np.abs(X["L"] - pc)))
    A = pd.DataFrame(tr).rolling(14, min_periods=14).mean().to_numpy()
    s50 = pd.DataFrame(C0).rolling(50, min_periods=50).mean().to_numpy()
    e21 = pd.DataFrame(C0).ewm(span=21, adjust=False, min_periods=21).mean().to_numpy()
    H, L, C, O, A, s50, e21 = map(t_, (X["H"], X["L"], C0, X["O"], A, s50, e21))
    grid = np.arange(t0, len(dates) - 2, 5)
    a, b = np.nonzero(U[grid])
    tt, jj = grid[a].astype(np.int64), b.astype(np.int64)
    K, Pp = _find(tt, jj, H, L, C, O, e21, 20)
    ok = K[:, 2] >= 0
    M = fs.menu(K[ok, 2], jj[ok], Pp[ok, 2], H, L, C, O, A, e21, s50, 250)
    col = fs.col_names()
    E = pd.DataFrame(dict(t=tt[ok], j=jj[ok], bar=K[ok, 2], y=yrs[tt[ok]], own=M[:, col.index("R_st_01atr_daylow_x_s50")], pl=M[:, col.index("R_st_prior_low_x_s50")]))
    E[["t", "j", "bar", "own", "pl"]].to_parquet(OUT / "dated_breaks.parquet")      # every weekly evening's next break, for filed.py
    lo_hit = X["L"][E.bar, E.j] <= X["L"][E.bar - 1, E.j]  # the entry day also traded at or under the prior low: order inside the day unknown
    q = C0[:, names.index("QQQ")]
    up = q > pd.Series(q).rolling(200).mean().to_numpy()
    E["worst"] = np.where(lo_hit, np.minimum(E.pl, -1.0), E.pl)
    E["up"], E["ticker"] = up[E.t], np.array(names)[E.j]
    E["C"], E["G"], E["G9"], E["RS"] = CL[E.t, E.j], (f["grs"][E.t, E.j] >= 0.7) & (f["grs"][E.t, E.j] < 0.9), f["grs"][E.t, E.j] >= 0.9, f["RS"][E.t, E.j]
    q = E["Q"] = np.isin(np.load(EL / "feat_wide" / "pts.npy")[E.t, E.j], [0, 1, 2, 3])      # quiet, as dated_quiet.csv: RS 40-89, no RS 90 in 63 sessions, 0-3 points
    dil = (g0[E.t, E.j] >= 25) & (g1[E.t, E.j] >= 25) & (shg[E.t, E.j] >= 10)      # the same growth paid for with new shares (DILUTION-FLAG)
    grp = {"Every name with sales data": E.C | ~E.C, "Clean growth": E.C, "Not clean growth": ~E.C, "Clean growth + strong group": E.C & E.G, "Strong group only": ~E.C & E.G, "Clean growth, group rank over 0.9": E.C & E.G9,
           "RS 90+: clean growth + strong group": E.C & E.G & (E.RS >= 90), "RS 90+: strong group only": ~E.C & E.G & (E.RS >= 90), "RS 90+: clean growth": E.C & (E.RS >= 90), "RS 90+: rest": ~E.C & (E.RS >= 90),
           "Quiet: clean growth": E.C & q, "Quiet: rest": ~E.C & q, "Quiet: clean growth + strong group": E.C & E.G & q, "Quiet: strong group only": ~E.C & E.G & q,
           "Sales growth with new shares": dil, "RS 90+: sales growth with new shares": dil & (E.RS >= 90)}
    rows = []
    for nm, g in grp.items():
        z = E[g].drop_duplicates(["j", "bar"])
        for r in ("own", "pl", "worst"):
            v = z[r].dropna()
            yy = v.groupby(z.y).mean()
            rows.append(dict(group=nm, stop={"own": "0.1 ATR under the entry day's low", "pl": "prior day's low", "worst": "prior day's low, worst case on the entry day"}[r], n=len(v), mean=v.mean(), win=(v > 0).mean() * 100, avg_win=v[v > 0].mean(), avg_loss=v[v <= 0].mean(), without_top3=v[~z.ticker.isin(v.groupby(z.ticker).sum().nlargest(3).index)].mean(), qqq_up=v[z.up].mean(), qqq_down=v[~z.up].mean(), r10=(v >= 10).mean() * 100,
                             **{e: v[(z.y >= y0) & (z.y <= y1)].mean() for e, (y0, y1) in ERAS.items()}, years_up=f"{(yy > 0).sum()}/{len(yy)}"))
    Tr = pd.DataFrame(rows).round(2)
    Tr.to_csv(OUT / "dated_trades.csv", index=False)
    print(Tr.to_string())
    # clean growth against the other RS 90+ names bought off the same evening's flags; 2,000 redraws of whole tickers for the range (GROWTH-LIST, 2026-12-25)
    rng, rows = np.random.default_rng(0), []
    E["D"] = dil
    for nm, g, on in (("RS 90+", E.RS >= 90, "C"), ("RS 90+, strong group", (E.RS >= 90) & E.G, "C"), ("Quiet", q, "C"), ("RS 90+: sales growth with new shares against the rest", E.RS >= 90, "D")):
        for r in ("own", "pl"):
            z = E[g].drop_duplicates(["j", "bar"])
            d = z[r] - z.groupby("t")[r].transform("mean")
            a = d.groupby([z.ticker, z[on]]).agg(["sum", "count"]).unstack(fill_value=0)
            w = rng.multinomial(len(a), np.ones(len(a)) / len(a), 2000)
            S, N = w @ a["sum"].to_numpy(), w @ a["count"].to_numpy()
            b = S[:, 1] / N[:, 1] - S[:, 0] / N[:, 0]
            yy = z.groupby(["y", on])[r].mean().unstack()
            rows.append(dict(group=nm, stop={"own": "0.1 ATR under the entry day's low", "pl": "prior day's low"}[r], gap=d[z[on]].mean() - d[~z[on]].mean(), p5=np.percentile(b, 5), p95=np.percentile(b, 95), share_under_0=(b < 0).mean() * 100, years_ahead=f"{(yy[True] > yy[False]).sum()}/{len(yy)}"))
    Sd = pd.DataFrame(rows).round(2)
    Sd.to_csv(OUT / "dated_same_evening.csv", index=False)
    print(Sd.to_string())
    # RS 90+ growers by how many new shares they issued in the year; a listing also raises the count, so once more a year after the first evening in this universe
    grow, sh, rows = (g0[E.t, E.j] >= 25) & (g1[E.t, E.j] >= 25) & (E.RS >= 90), shg[E.t, E.j], []
    since = E.t - np.where(U.any(0), U.argmax(0), 10**9)[E.j]
    for nm, g in {"under 0%": sh < 0, "0-5%": (sh >= 0) & (sh < 5), "5-10%": (sh >= 5) & (sh < 10), "10-20%": (sh >= 10) & (sh < 20), "20-50%": (sh >= 20) & (sh < 50), "50%+": sh >= 50, "10%+, a year after listing": (sh >= 10) & (since > 252)}.items():
        z = E[grow & g].drop_duplicates(["j", "bar"])
        rows.append(dict(new_shares=nm, n=len(z), companies=z.ticker.nunique(), own=z.own.mean(), prior_low=z.pl.mean(), **{k: z[z.y.between(a, b)].own.mean() for k, (a, b) in ERAS.items()}))
    St = pd.DataFrame(rows).round(2)
    St.to_csv(OUT / "dated_shares_steps.csv", index=False)
    print(St.to_string())
    # path: doubled within a year; return over the next 126 / 252 sessions against the median name, and inside the same date x volatility x RS cell / industry
    n = len(dates)
    vol = np.load(EL / "feat_wide" / "vol.npy")
    e = pd.DataFrame(dict(t=tt, j=jj, date=dates[tt], ticker=np.array(names)[jj], industry=np.array(m["industry"], dtype=object)[jj], year=yrs[tt], C=CL[tt, jj], rs=f["RS"][tt, jj], grs=f["grs"][tt, jj], g0=g0[tt, jj], g1=g1[tt, jj], shg=shg[tt, jj], vol=vol[tt, jj]))
    Cf = pd.DataFrame(X["C"]).ffill().to_numpy(float)
    for h in (126, 252):
        v = np.where(tt + h < n, Cf[np.minimum(tt + h, n - 1), jj] / C0[tt, jj] - 1, np.nan) * 100
        e[f"xsu{h}"] = v - pd.Series(v).groupby(tt).transform("median").to_numpy()
    e["volq"] = np.ceil(e.groupby("t").vol.rank(pct=True) * 5)
    e["rsb"] = pd.cut(e.rs, [0, 39, 69, 89, 99], labels=False)
    e["pts"] = np.load(EL / "feat_wide" / "pts.npy")[tt, jj]
    mx = pd.DataFrame(np.nan_to_num(X["H"][::-1], nan=-1)).rolling(252, min_periods=1).max().to_numpy()[::-1]
    e["x2"] = np.where(tt + 252 < n, (mx[np.minimum(tt + 1, n - 1), jj] / C0[tt, jj] >= 2) * 100.0, np.nan)
    e["fell40"] = np.where(tt + 252 < n, (Cf[np.minimum(tt + 252, n - 1), jj] / C0[tt, jj] <= 0.6) * 100.0, np.nan)
    e.to_parquet(OUT / "dated_panel.parquet")
    panel = e
    ty = e.drop_duplicates("t").set_index("t").year
    rows = []
    for rule, m1, m0 in (("clean growth", e.C, ~e.C), ("shares up 10%+", e.shg >= 10, e.shg < 10), ("sales up 25%+ twice, shares up 10%+", (e.g0 >= 25) & (e.g1 >= 25) & (e.shg >= 10), ~e.C & ~((e.g0 >= 25) & (e.g1 >= 25)))):
        for h in ("x2", "fell40", "xsu126", "xsu252"):
            for how, keys in (("raw", ["t"]), ("same date, volatility and RS", ["t", "volq", "rsb"]), ("same date and industry", ["t", "industry"])):
                z = e[(m1 | m0) & e[h].notna()].dropna(subset=keys)
                g = z.groupby(keys + [m1[z.index].rename("on")])[h].agg(["mean", "size"]).reset_index()
                g = g[g.on].merge(g[~g.on], on=keys, suffixes=("1", "0"))
                d, w, y = g["mean1"] - g["mean0"], g["size1"], g.t.map(ty)
                by = pd.Series({q: np.average(d[y == q], weights=w[y == q]) for q in sorted(y.unique())})
                rows.append(dict(rule=rule, read=h, against=how, all=np.average(d, weights=w), **{k: np.average(d[y.between(a, b)], weights=w[y.between(a, b)]) for k, (a, b) in ERAS.items()}, years_ahead=f"{(by > 0).sum()}/{len(by)}"))
    Ga = pd.DataFrame(rows).round(2)
    Ga.to_csv(OUT / "dated_gap.csv", index=False)
    print(Ga.to_string())
    # the new-shares flag by the kinds of stocks the app's screens show: plain rates, and the gap to stocks without the sales growth of the same date, volatility and RS
    gr = (e.g0 >= 25) & (e.g1 >= 25)
    D, rows = gr & (e.shg >= 10), []
    for nm, g in {"all": e.rs > 0, "RS under 40": e.rs < 40, "RS 40-69": e.rs.between(40, 69), "RS 70-89": e.rs.between(70, 89), "RS 90+": e.rs >= 90, "early list, 4+ points": e.pts >= 4}.items():
        for h in ("fell40", "xsu252", "x2"):
            z = e[g & (D | ~gr) & e[h].notna()].dropna(subset=["t", "volq", "rsb"])
            c = z.groupby(["t", "volq", "rsb", D[z.index].rename("on")])[h].agg(["mean", "size"]).reset_index()
            c = c[c.on].merge(c[~c.on], on=["t", "volq", "rsb"], suffixes=("1", "0"))
            d, w, y = c["mean1"] - c["mean0"], c["size1"], c.t.map(ty)
            by = pd.Series({k: np.average(d[y == k], weights=w[y == k]) for k in sorted(y.unique())})
            rows.append(dict(stocks=nm, read=h, flagged=e[D & g][h].mean(), others=e[~D & g][h].mean(), gap=np.average(d, weights=w), **{k: np.average(d[y.between(a, b)], weights=w[y.between(a, b)]) for k, (a, b) in ERAS.items()}, years_higher=f"{(by > 0).sum()}/{len(by)}", n=int(w.sum()), companies=e[D & g & e[h].notna()].ticker.nunique()))
    Dl = pd.DataFrame(rows).round(2)
    Dl.to_csv(OUT / "dated_dilution.csv", index=False)
    print(Dl.to_string())
    # noise: each stock takes the whole flag history of another stock of the same volatility third, 200 times (ours)
    cell = e.groupby(["t", "volq", "rsb"], dropna=False).ngroup().to_numpy()
    third = pd.qcut(e.groupby("j").vol.mean().reindex(range(len(names))), 3, labels=False)
    rng, sw = np.random.default_rng(7), []
    grp3 = [np.where(third == k)[0] for k in range(3)]

    def cellgap(on, y, keep):
        a, b = on & keep & np.isfinite(y), ~on & keep & np.isfinite(y)
        na, nb = np.bincount(cell[a], minlength=cell.max() + 1), np.bincount(cell[b], minlength=cell.max() + 1)
        u = (na > 0) & (nb > 0)
        return ((np.bincount(cell[a], y[a], len(na))[u] / na[u] - np.bincount(cell[b], y[b], len(na))[u] / nb[u]) * na[u]).sum() / na[u].sum()

    tests = {(h, k): (e[h].to_numpy(float), e.year.between(a, b).to_numpy()) for h in ("x2", "xsu252") for k, (a, b) in {"all": (2011, 2026), "2011-17": (2011, 2017), "2018-26": (2018, 2026)}.items()}
    real = {k: cellgap(e.C.to_numpy(), *v) for k, v in tests.items()}
    for _ in range(200):
        pm = np.arange(len(names))
        for q in grp3:
            pm[q] = rng.permutation(q)
        on = CL[tt, pm[jj]]
        sw.append({k: cellgap(on, *v) for k, v in tests.items()})
    sw = pd.DataFrame(sw)
    No = pd.DataFrame([dict(read=k[0], era=k[1], real=real[k], swaps_95th=sw[k].quantile(0.95), swaps_beating_pct=(sw[k] >= real[k]).mean() * 100) for k in tests]).round(2)
    No.to_csv(OUT / "dated_noise.csv", index=False)
    print(No.to_string())
    rows = []
    for nm, g in {"early list (5-6 points)": e.pts >= 5, "early list, clean growth": (e.pts >= 5) & e.C, "early list, shares up under 3%": (e.pts >= 5) & (e.shg < 3), "early list, shares up 3-10%": (e.pts >= 5) & (e.shg >= 3) & (e.shg < 10),
                  "early list, shares up 10%+": (e.pts >= 5) & (e.shg >= 10), "0-3 points, clean growth": e.pts.between(0, 3) & e.C, "0-3 points, not clean growth": e.pts.between(0, 3) & ~e.C}.items():
        for k, (a, b) in {"all": (2011, 2026), **ERAS}.items():
            z = e[g & e.year.between(a, b)]
            rows.append(dict(list=nm, era=k, n=len(z), names=z.ticker.nunique(), doubled=z.x2.mean(), fell40=z.fell40.mean(), over_median_126=z.xsu126.mean(), over_median_252=z.xsu252.mean(), middle_252=z.xsu252.median()))
    Ea = pd.DataFrame(rows).round(2)
    Ea.to_csv(OUT / "dated_early.csv", index=False)
    print(Ea.to_string())
    f2 = tt + 252 < n
    x2 = e.x2.to_numpy() == 100
    c1, yy, rs = CL[tt, jj], yrs[tt], f["RS"][tt, jj]
    rows = []
    for nm, g in {"any RS": rs > 0, "RS 1-39": rs < 40, "RS 40-69": (rs >= 40) & (rs < 70), "RS 70-89": (rs >= 70) & (rs < 90), "RS 90+": rs >= 90}.items():
        for e, (y0, y1) in {"all": (2011, 2026), **ERAS}.items():
            w = f2 & g & (yy >= y0) & (yy <= y1)
            rows.append(dict(rs=nm, era=e, clean_n=int((w & c1).sum()), clean_doubled=x2[w & c1].mean() * 100, rest_doubled=x2[w & ~c1].mean() * 100))
    # quiet names (RS 40-89, no RS 90 in 63 sessions, 0-3 points), sales growth with and without new shares; per company-year; without each side's ten most frequent doublers
    qn = panel[panel.pts.between(0, 3) & panel.x2.notna()]
    gr = (qn.g0 >= 25) & (qn.g1 >= 25)
    rows2 = []
    for nm, g in {"clean growth": qn.C, "sales growth, shares up 10%+": gr & (qn.shg >= 10), "sales growth, any share count": gr, "no such sales growth": ~gr, "not clean growth": ~qn.C}.items():
        z = qn[g]
        top = z[z.x2 == 100].ticker.value_counts().index[:10]
        rows2.append(dict(quiet_names=nm, n=len(z), companies=z.ticker.nunique(), doubled=z.x2.mean(), **{k: z[z.year.between(a, b)].x2.mean() for k, (a, b) in ERAS.items()}, without_2020_2025=z[~z.year.isin([2020, 2025])].x2.mean(),
                          per_company_year=z.groupby(["ticker", "year"]).x2.max().mean(), doublers=z[z.x2 == 100].ticker.nunique(), without_top10_doublers=z[~z.ticker.isin(top)].x2.mean(), fell40=z.fell40.mean()))
    Qn = pd.DataFrame(rows2).round(2)
    Qn.to_csv(OUT / "dated_quiet.csv", index=False)
    print(Qn.to_string())
    Pa = pd.DataFrame(rows).round(2)
    Pa.to_csv(OUT / "dated_path.csv", index=False)
    print(Pa.to_string())


if __name__ == "__main__":
    main()
