"""clean_growth.py - the finding, tested every way (FUND-EARLY, 2026-12-25). Every definition and threshold is OURS.

CLEAN GROWTH = sales up 25%+ on a year ago in each of the last two quarters AND diluted share count up less than 10% in the
year, read from the 10-Q / 10-K from the session after it was filed.   STRONG GROUP = industry's 200-day trend rank 0.7-0.9
(the rank already in the app).   Sample: wide.parquet (every liquid radar name, each 5th session, 2018-2026).
Sections (each writes final_<name>.csv):
  path     big-leader start within a year, doubled, 126 / 252-session return against the median liquid name; raw, and against
           names of the same date x volatility fifth x RS bucket, and of the same date x industry; eras, years, neighbours
  trades   honest entries (edges/common.py), one trade per stock and entry bar, full EV notes, five stop / exit pairs, eras, years,
           equal trims, stop-width table; by RS bucket and group zone
  noise    stocks swap their whole quarter of flags with another stock of the same volatility third (so a stock's repeated weeks
           stay together), and, harsher, their whole multi-year history: share of 200 swaps that beat the real gap
  basket   equal-weight baskets, rebalanced every 20 sessions, 0.2% cost on what changes, four start weeks averaged
  tonight  names passing on the last panel date;   examples   earlier leaders and when each sign first showed
Rerun: python3 -I scripts/leader_greens/fundamentals/clean_growth.py [section ...]     (all: ~3 min)
"""
import multiprocessing as mp
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

LG = Path(os.environ.get("LG_ROOT", "/mnt/project-files/leader-greens"))
OUT = Path(os.environ.get("FUND_ROOT", "/mnt/project-files/fundamentals"))
OWN, PL = "R_st_01atr_daylow_x_s50", "R_st_prior_low_x_s50"
PAIRS = [("pdh", OWN), ("pdh", PL), ("pdh", "R_st_1atr_x_s50"), ("pdh", "R_st_7pct_x_s50"), ("pdh", "R_st_1atr_x_t60"), ("close", OWN), ("close", PL), ("urc", OWN), ("e21", OWN)]
G0, DIL, GRP = 25, 10, (0.7, 0.9)
Y = {"lead252": 100, "x2": 100, "xsu126": 1, "xsu252": 1, "xs126": 1}
W = {}


def clean(w, g=G0, d=DIL):
    ok = w.fs_rev_g1.notna() & w.fs_rev_g0.notna() & w.fs_sh_g.notna()
    return ((w.fs_rev_g0 >= g) & (w.fs_rev_g1 >= g) & (w.fs_sh_g < d) & ok), ok


def load():
    w = pd.read_parquet(OUT / "wide.parquet")
    w["volq"] = np.ceil(w.groupby("date").vol63.rank(pct=True) * 5).clip(1, 5)
    w["rsb"] = pd.cut(w.rs, [0, 39, 69, 89, 99], labels=["1-39", "40-69", "70-89", "90+"]).astype(str)
    w["cell"] = w.groupby(["date", "volq", "rsb"], dropna=False).ngroup()
    w["icell"] = w.groupby(["date", "industry"], dropna=False).ngroup()
    w["C"], w["ok"] = clean(w)
    w["G"] = w.grp_rank.between(*GRP)
    W["w"] = w
    return w


def gap(m1, m0, y, cell):
    """mean(flagged) - mean(not flagged) inside each cell, weighted by the flagged count."""
    ok = np.isfinite(y)
    a, b, n = m1 & ok, m0 & ok, cell.max() + 1
    na, nb = np.bincount(cell[a], minlength=n), np.bincount(cell[b], minlength=n)
    sa, sb = np.bincount(cell[a], y[a], minlength=n), np.bincount(cell[b], y[b], minlength=n)
    u = (na > 0) & (nb > 0)
    return float(((sa[u] / na[u] - sb[u] / nb[u]) * na[u]).sum() / na[u].sum()) if u.any() else np.nan


def path(w):
    ok, rows = w.ok.to_numpy(), []
    yr = w.year.to_numpy()
    R = {"Clean growth": w.C, "Growth, shares up 10%+": (w.fs_ge25_2q == 1) & (w.fs_sh_g >= 10), "Shares up 10%+ (any growth)": w.ok & (w.fs_sh_g >= 10),
         "Clean growth + strong group": w.C & w.G, "Clean growth, profitable": w.C & (w.fs_loss == 0), "Clean growth, losing money": w.C & (w.fs_loss == 1),
         "Clean growth, sales up 25-40%": w.C & (w.fs_rev_g0 < 40), "Clean growth, sales up 40%+": w.C & (w.fs_rev_g0 >= 40),
         "First profit after four losing quarters": w.fs_first_profit == 1, "Backlog growing faster than sales": w.fs_rpo_lead > 0, "Net new fund holders 10%+": w.fh_net_new >= 10,
         "Leader-finder funds buying": w.fh_finder_new > 0.2, "Three insiders buying": w.fi_cluster == 1}
    base = {"First profit after four losing quarters": w.fs_first_profit == 0, "Backlog growing faster than sales": w.fs_rpo_lead <= 0, "Net new fund holders 10%+": w.fh_net_new < 10,
            "Leader-finder funds buying": w.fh_finder_new <= 0.2, "Three insiders buying": w.fi_cluster == 0, "Shares up 10%+ (any growth)": w.ok & (w.fs_sh_g < 10)}
    for g in (20, 25, 30, 35):
        for d in (5, 10, 15):
            R[f"neighbour: sales {g}%+, shares <{d}%"], _ = clean(w, g, d)
    for b in ("1-39", "40-69", "70-89", "90+"):
        R[f"Clean growth, RS {b}"] = w.C & (w.rsb == b)
    for k, m in R.items():
        m1 = m.to_numpy(bool)
        m0 = base[k].to_numpy(bool) if k in base else (ok & ~(w.C.to_numpy() if k.startswith("Clean") else m1))
        if "RS " in k:
            m0 = m0 & (w.rsb == k.split("RS ")[1]).to_numpy()
        r = dict(rule=k, rows=int(m1.sum()), a_night=round(m1.sum() / w.date.nunique(), 1))
        for y, s in Y.items():
            v = w[y].to_numpy(float) * s
            r[y], r[y + "_rest"] = np.nanmean(v[m1]), np.nanmean(v[m0])
            r[y + "_gap"], r[y + "_gap_ind"] = gap(m1, m0, v, W["cell"]), gap(m1, m0, v, W["icell"])
            r[y + "_e1"], r[y + "_e2"] = gap(m1 & (yr <= 2021), m0, v, W["cell"]), gap(m1 & (yr >= 2022), m0, v, W["cell"])
            by = np.array([gap(m1 & (yr == q), m0, v, W["cell"]) for q in range(2018, 2027)])
            r[y + "_yrs"] = f"{int(np.nansum(by > 0))}/{int(np.isfinite(by).sum())}"
        rows.append(r)
    return pd.DataFrame(rows)


def ev(d, e, s):
    x = d[d[e + "_bar"] >= 0].drop_duplicates(["j", e + "_bar"])
    x = x[x[f"{e}_{s}"].notna()]
    v = x[f"{e}_{s}"].astype(float)
    a = np.sort(v.to_numpy())
    n = len(a)
    if n < 30:
        return dict(n=n)
    y = v.groupby(x.year).mean()
    p, q = a[a > 0], a[a <= 0]
    top = v.groupby(x.ticker).sum().sort_values(ascending=False)
    extra = {}
    if s == OWN:  # one open trade per stock at a time (the owner counts every trigger; this is the check)
        z, keep, busy = x.sort_values(["j", e + "_bar"]), [], {}
        for j, b, h in zip(z.j, z[e + "_bar"], z[e + "_hold_main"]):
            ok = b > busy.get(j, -1)
            keep.append(ok)
            if ok:
                busy[j] = b + (h if np.isfinite(h) else 0)
        z = z[keep]
        extra = dict(one_open_n=len(z), one_open=z[f"{e}_{s}"].mean())
    if s == PL and e == "pdh":  # every entry day that also touched the prior low counted as stopped
        extra = dict(worst_case=v.where(~x.pdh_day_hit_prior_low.astype(bool), -1.0).mean())
    return dict(n=n, mean=a.mean(), median=np.median(a), win=(a > 0).mean() * 100, avg_win=p.mean(), avg_loss=q.mean(), r5=(a >= 5).mean() * 100, r10=(a >= 10).mean() * 100, max=a[-1],
                pf=p.sum() / -q.sum(), trim3_both=a[3:-3].mean(), trim1pct_both=a[n // 100:n - n // 100].mean(), e1=v[x.year <= 2021].mean(), e2=v[x.year >= 2022].mean(),
                yrs_pos=f"{int((y > 0).sum())}/{len(y)}", tape_up=v[x.tape == "up"].mean(), tape_dn=v[x.tape == "down"].mean(), top_name=top.index[0], without_top_name=v[x.ticker != top.index[0]].mean(), **extra)


def groups(w):
    N = w.ok & ~w.C
    L = {"Every liquid name with sales data": w.ok, "Clean growth": w.C, "Growth, shares up 10%+": (w.fs_ge25_2q == 1) & (w.fs_sh_g >= 10), "Strong group, not clean growth": w.G & N, "Clean growth + strong group": w.C & w.G,
         "Clean growth, group rank over 0.9": w.C & (w.grp_rank > 0.9), "Clean growth, group rank 0.5-0.7": w.C & w.grp_rank.between(0.5, 0.7), "Clean growth, group rank under 0.5": w.C & (w.grp_rank < 0.5),
         "neighbour: group 0.6-0.9": w.C & w.grp_rank.between(0.6, 0.9), "neighbour: group 0.7-0.95": w.C & w.grp_rank.between(0.7, 0.95), "neighbour: group 0.75-0.9": w.C & w.grp_rank.between(0.75, 0.9)}
    for b in ("40-69", "70-89", "90+"):
        k = w.rsb == b
        L[f"RS {b}: rest"], L[f"RS {b}: clean growth"], L[f"RS {b}: strong group only"], L[f"RS {b}: clean growth + strong group"] = N & k & ~w.G, w.C & k, N & k & w.G, w.C & k & w.G
    for g, d in ((20, 10), (30, 10), (25, 5), (25, 15)):
        L[f"neighbour RS 90+ + group: sales {g}%+, shares <{d}%"] = clean(w, g, d)[0] & w.G & (w.rs >= 90)
    L["neighbour RS 85+ + group + clean"], L["neighbour RS 95+ + group + clean"] = w.C & w.G & (w.rs >= 85), w.C & w.G & (w.rs >= 95)
    return L


def trades(w):
    L = groups(w)
    t = pd.DataFrame([dict(group=k, a_night=round(m.sum() / w.date.nunique(), 1), entry=e, rule=s[5:], **ev(w[m], e, s)) for k, m in L.items() for e, s in PAIRS])
    rows = []
    for k in ("RS 90+: clean growth + strong group", "RS 90+: strong group only", "Clean growth + strong group", "Strong group, not clean growth"):
        d = w[L[k]]
        d = d[d.pdh_bar >= 0].drop_duplicates(["j", "pdh_bar"])
        for b, x in d.groupby(pd.cut(d.pdh_stop_atr_main, [0, 0.25, 0.5, 1, 99])):
            rows.append(dict(group=k, stop_atr=str(b), n=len(x), own=x["pdh_" + OWN].mean(), prior_low=x["pdh_" + PL].mean()))
        for y, x in d.groupby("year"):
            rows.append(dict(group=k, year=y, n=len(x), own=x["pdh_" + OWN].mean(), prior_low=x["pdh_" + PL].mean(), one_atr=x["pdh_R_st_1atr_x_s50"].mean()))
    pd.DataFrame(rows).round(3).to_csv(OUT / "final_trades_detail.csv", index=False)
    return t


def _flags(seed):
    """C with every stock's whole quarter of flags handed to another stock of the same volatility third."""
    F, ok, blk, vt, ri, ci = W["F"], W["Fok"], W["blk"], W["vt"], W["ri"], W["ci"]
    if seed < 0:
        return F[ri, ci] == 1
    rng = np.random.default_rng(seed)
    if W.get("whole"):  # harsher: a stock takes over another stock's flags for its whole life, all years together
        P = np.tile(rng.permutation(F.shape[1]), (blk.max() + 1, 1))
        return F[ri, P[blk[ri], ci]] == 1
    P = np.tile(np.arange(F.shape[1]), (blk.max() + 1, 1))
    for b in range(P.shape[0]):
        for v in range(3):
            c = np.flatnonzero((vt[b] == v) & ok[b])
            P[b, c] = rng.permutation(c)
    return F[ri, P[blk[ri], ci]] == 1


def _noise_one(seed):
    w = W["w"]
    f = _flags(seed)
    ok = w.ok.to_numpy()
    f, r0 = f & ok, ~f & ok
    out = dict(seed=seed)
    for y, s in Y.items():
        out[y] = gap(f, r0, w[y].to_numpy(float) * s, W["cell"])
    G = w.G.to_numpy()
    rs = w.rs.to_numpy()
    out["xsu126 in strong group"] = gap(f & G, r0 & G, w.xsu126.to_numpy(float), W["cell"])
    for e, s, nm in (("pdh", OWN, "pdh own"), ("pdh", PL, "pdh prior-low"), ("close", PL, "close prior-low")):
        v = w[f"{e}_{s}"].to_numpy(float)
        uq = W["first_" + e] & np.isfinite(v)
        for g, m in (("all", np.ones(len(w), bool)), ("strong group", G), ("strong group RS 90+", G & (rs >= 90))):
            out[f"{nm}, {g}"] = v[f & uq & m].mean() - v[r0 & uq & m].mean()
    return out


def noise(w, reps=200):
    dts, tks = np.sort(w.date.unique()), np.sort(w.ticker.unique())
    W["ri"], W["ci"] = np.searchsorted(dts, w.date.to_numpy()), np.searchsorted(tks, w.ticker.to_numpy().astype(tks.dtype))
    F = np.full((len(dts), len(tks)), np.nan)
    F[W["ri"], W["ci"]] = np.where(w.ok, w.C.astype(float), np.nan)
    q = pd.PeriodIndex(pd.to_datetime(dts), freq="Q")
    W["blk"] = pd.factorize(q)[0]
    D = pd.DataFrame(F).groupby(W["blk"]).ffill().groupby(W["blk"]).bfill().to_numpy()
    V = np.full(F.shape, np.nan)
    V[W["ri"], W["ci"]] = w.vol63
    mv = pd.DataFrame(V).groupby(W["blk"]).median()
    W["vt"] = np.floor(mv.rank(axis=1, pct=True).fillna(0) * 2.999).to_numpy()
    W["Fok"] = pd.DataFrame(D).groupby(W["blk"]).first().notna().to_numpy()
    W["F"] = np.nan_to_num(D)
    for e in ("pdh", "close"):
        W["first_" + e] = ((w[e + "_bar"] >= 0) & ~w.duplicated(["j", e + "_bar"])).to_numpy()
    out = []
    for whole in (False, True):
        W["whole"] = whole
        with mp.Pool(4) as p:
            r = pd.DataFrame(p.map(_noise_one, [-1] + list(range(reps)), chunksize=5)).set_index("seed")
        real, z = r.loc[-1], r.drop(index=-1)
        out.append(pd.DataFrame(dict(swap="whole history" if whole else "quarter", real=real, swap_mean=z.mean(), swap_p95=z.quantile(0.95), swaps_beating=((z >= real).mean() * 100))).round(3).rename_axis("read").reset_index())
    return pd.concat(out)


def basket(w):
    C = pd.read_parquet(LG / "panel/c.parquet").ffill(limit=5)
    idx = C.index.astype("datetime64[ns]")
    a = C.to_numpy()
    col = {t: i for i, t in enumerate(C.columns)}
    ds = np.sort(w.date.unique())
    N = w.ok & ~w.C
    S = w.grp_rank >= 0.7
    B = {"QQQ": None, "SPY": None, "Every liquid name with sales data": w.ok, "Clean growth": w.C, "Growth, shares up 10%+": (w.fs_ge25_2q == 1) & (w.fs_sh_g >= 10), "Not clean growth": N,
         "Clean growth, group rank 0.7+": w.C & S, "Not clean growth, group rank 0.7+": N & S, "Clean growth, group rank 0.7-0.9": w.C & w.G, "Not clean growth, group rank 0.7-0.9": N & w.G,
         "Clean growth, RS 70+": w.C & (w.rs >= 70), "Not clean growth, RS 70+": N & (w.rs >= 70), "Clean growth, RS under 70": w.C & (w.rs < 70), "Clean growth, RS 90+": w.C & (w.rs >= 90), "Not clean growth, RS 90+": N & (w.rs >= 90),
         "Backlog growing faster than sales": w.fs_rpo_lead > 0, "Backlog growing slower": w.fs_rpo_lead <= 0, "neighbour: 20% / 10%": clean(w, 20, 10)[0], "neighbour: 30% / 10%": clean(w, 30, 10)[0], "neighbour: 25% / 5%": clean(w, 25, 5)[0]}
    rows = []
    for k, m in B.items():
        by = None if m is None else {d: g.map(col).to_numpy() for d, g in w.ticker[m].groupby(w.date[m])}
        st, yrs = [], []
        for off in range(4):
            dd, r, prev, sz = ds[off::4], [], set(), []
            for d, d2 in zip(dd[:-1], dd[1:]):
                i, j = idx.get_loc(d), idx.get_loc(d2)
                if m is None:
                    r.append(a[j, col[k]] / a[i, col[k]] - 1)
                    continue
                t = by.get(d, np.array([], int))
                x = a[j, t] / a[i, t] - 1
                s = set(t)
                r.append((np.nanmean(x) if len(t) else 0.0) - 0.002 * (len(s - prev) / max(1, len(s))))
                sz.append(len(s))
                prev = s
            z = pd.Series(r, index=pd.to_datetime(dd[1:]))
            v, path_ = 1.0, []
            for q, (d, d2) in enumerate(zip(dd[:-1], dd[1:])):  # daily marks inside each hold, for the drawdown
                i, j = idx.get_loc(d), idx.get_loc(d2)
                t = np.array([col[k]]) if m is None else by.get(d, np.array([], int))
                seg = np.nanmean(a[i:j + 1, t] / a[i, t], axis=1) if len(t) else np.ones(j - i + 1)
                path_ += list(v * seg[:-1])
                v *= 1 + r[q]
            path_ = pd.Series(path_ + [v])
            eq = (1 + z).cumprod()
            n1, n2 = (z.index < "2022").sum() / 12.6, (z.index >= "2022").sum() / 12.6
            st.append([eq.iloc[-1] ** (12.6 / len(z)) * 100 - 100, (path_ / path_.cummax() - 1).min() * 100, z.mean() / z.std() * 12.6 ** 0.5,
                       (1 + z[z.index < "2022"]).prod() ** (1 / n1) * 100 - 100, (1 + z[z.index >= "2022"]).prod() ** (1 / n2) * 100 - 100, np.mean(sz) if sz else 1])
            yrs.append((1 + z).groupby(z.index.year).prod() * 100 - 100)
        rows.append(dict(zip(["basket", "a_year", "max_drawdown", "sharpe", "y2018_21", "y2022_26", "names"], [k] + list(np.mean(st, axis=0)))) | pd.concat(yrs, axis=1).mean(axis=1).round(1).to_dict())
    return pd.DataFrame(rows).round(2)


def tonight(w):
    d = w[w.date == w.date.max()]
    d = d[d.C].copy()
    cols = ["ticker", "industry", "rs", "grp_rank", "fs_rev_g0", "fs_rev_g1", "fs_om", "fs_om_chg", "fs_sh_g", "fv_ps", "fs_rpo_g", "fs_age", "off_hi", "over200"]
    d["strong_group"] = d.G
    print(w.date.max(), len(d), "clean growth;", int(d.G.sum()), "in a strong group;", int((d.G & (d.rs >= 90)).sum()), "also RS 90+")
    return d.sort_values(["strong_group", "rs"], ascending=False)[cols + ["strong_group"]].round(2)


def examples(w):
    """past big-leader starts: the first session clean growth had been on without a break, against the first RS 90 day."""
    s = pd.read_parquet(OUT / "lead_starts.parquet")
    s = s[(s.offset == 0) & s.big][["ticker", "day0", "mult"]]
    C = pd.read_parquet(LG / "panel/c.parquet")
    C.index = C.index.astype("datetime64[ns]")
    rows = []
    by = {t: g for t, g in w[w.ok].groupby("ticker")}
    for r in s.itertuples():
        g = by.get(r.ticker)
        if g is None:
            continue
        g = g[g.date <= r.day0].sort_values("date")
        if not len(g) or not g.C.iloc[-1]:
            rows.append(dict(ticker=r.ticker, rs90_day=r.day0, mult=r.mult, clean_at_start=False))
            continue
        off = np.flatnonzero(~g.C.to_numpy())
        f = g.iloc[off[-1] + 1 if len(off) else 0]
        p0, p1 = C[r.ticker].asof(f.date), C[r.ticker].asof(r.day0)
        rows.append(dict(ticker=r.ticker, rs90_day=r.day0, mult=r.mult, clean_at_start=True, clean_since=f.date, days_earlier=(r.day0 - f.date).days, price_then=p0, price_at_rs90=p1,
                         rs_then=f.rs, sales_growth_then=f.fs_rev_g0))
    t = pd.DataFrame(rows)
    k = t[t.clean_at_start]
    print("big-leader starts with sales data", len(t), "clean growth at the start", len(k), "median days earlier", k.days_earlier.median(), "price then vs at RS 90, median %",
          round(((k.price_at_rs90 / k.price_then - 1) * 100).median(), 1))
    return t.sort_values("mult", ascending=False).round(2)


def main():
    w = load()
    W["cell"], W["icell"] = w.cell.to_numpy(), w.icell.to_numpy()
    pd.set_option("display.width", 280)
    pd.set_option("display.max_columns", 60)
    for s in sys.argv[1:] or ["path", "trades", "noise", "basket", "tonight", "examples"]:
        t = globals()[s](w)
        t.to_csv(OUT / f"final_{s}.csv", index=False)
        print("==", s, "\n", t.round(2).head(60).to_string() if s not in ("trades",) else t[t.entry.eq("pdh") & t.rule.isin([OWN[5:], PL[5:]])].drop(columns=["entry", "median", "avg_loss"]).round(2).to_string(), flush=True)


if __name__ == "__main__":
    main()
