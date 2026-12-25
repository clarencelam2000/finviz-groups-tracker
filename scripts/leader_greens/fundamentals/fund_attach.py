"""fund_attach.py - put what was known that day onto any table of (date, ticker) rows (FUND-EARLY, 2026-12-25). OURS.

attach(ev, clock="filed"): adds fs_* (SEC quarterly numbers), fv_* (value against price), fh_* (13F), fi_* (insiders), fg_* (industry
peers' sales). Everything is used from the first session AFTER it became public: the filing date for fs_*, the 13F snapshot
day (quarter end + 49 days) for fh_*, the Form 4 filing date for fi_*. Stale after 200 days (annual filers 420; 13F 140).
clock="rel" uses the earlier results press-release date (8-K 2.02) for the quarterly numbers: side test only.
"""
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

LG = Path(os.environ.get("LG_ROOT", "/mnt/project-files/leader-greens"))
OUT = Path(os.environ.get("FUND_ROOT", "/mnt/project-files/fundamentals"))
ANNUAL = ("20-F", "40-F")
_P = {}


def panel(k):
    if k not in _P:
        _P[k] = pd.read_parquet(LG / f"panel/{k}.parquet")
        _P[k].index = _P[k].index.astype("datetime64[ns]")
    return _P[k]


def _asof(ev, right, on, stale):
    """last right row with right[on] < ev.date, same ticker; blank when older than `stale` days (a column or a number)."""
    e = pd.DataFrame(dict(date=pd.to_datetime(ev.date).astype("datetime64[ns]").to_numpy(), ticker=ev.ticker.to_numpy(), _i=np.arange(len(ev)))).sort_values("date")
    r = right.copy()
    r["_k"] = pd.to_datetime(r[on]).astype("datetime64[ns]")
    r = r.dropna(subset=["_k"]).sort_values("_k")
    m = pd.merge_asof(e, r.drop(columns=[c for c in ("date",) if c in r]), left_on="date", right_on="_k", by="ticker", direction="backward", allow_exact_matches=False)
    m = m.sort_values("_i").reset_index(drop=True)
    age = (m.date - m._k).dt.days
    lim = m[stale] if isinstance(stale, str) else stale
    m.loc[~(age <= lim), [c for c in m.columns if c not in ("date", "ticker", "_i")]] = np.nan
    m["_age"] = age.where(age <= lim)
    return m


def quarters(clock="filed"):
    q = pd.read_parquet(OUT / "quarters_sec.parquet")
    q["stale"] = np.where(q.form.isin(ANNUAL), 420, 200)
    q["known"] = q.filed if clock == "filed" else q.rel.fillna(q.filed)
    return q


def split_after(tickers, dates):
    """product of split ratios after each date (to undo Yahoo's split adjustment)."""
    sp = pd.read_csv(OUT / "splits.csv", parse_dates=["date"])
    f = np.ones(len(tickers))
    t = pd.Series(np.asarray(tickers))
    d = pd.to_datetime(pd.Series(np.asarray(dates))).to_numpy()
    ix = t.groupby(t).groups
    for r in sp.itertuples():
        if r.ticker in ix:
            k = np.asarray(ix[r.ticker])
            f[k] = np.where(d[k] < np.datetime64(r.date), f[k] * r.ratio, f[k])
    return f


def insiders(ev):
    t = pd.read_parquet(OUT / "insider_daily.parquet")
    t = t[t.who == "od"]
    dates = pd.to_datetime(ev.date).astype("datetime64[ns]").to_numpy()
    out = {k: np.zeros(len(ev), "float32") for k in ("fi_buy_usd90", "fi_buyers90", "fi_buy_usd180", "fi_sell_usd90", "fi_sellers90")}
    g0 = {k: g.sort_values("filed") for k, g in t.groupby(["ticker", "TRANS_CODE"])}
    ix = pd.Series(np.arange(len(ev))).groupby(np.asarray(ev.ticker)).groups
    for (tk, code), g in g0.items():
        if tk not in ix:
            continue
        r = np.asarray(ix[tk])
        d = dates[r]
        f = g.filed.astype("datetime64[ns]").to_numpy()
        cs = np.concatenate([[0], g.usd.cumsum()])
        hi = np.searchsorted(f, d, "left")
        for days in (90, 180):
            lo = np.searchsorted(f, d - np.timedelta64(days, "D"), "left")
            if code == "P":
                out[f"fi_buy_usd{days}"][r] = cs[hi] - cs[lo]
            elif days == 90:
                out["fi_sell_usd90"][r] = cs[hi] - cs[lo]
            if days == 90:
                o = g.RPTOWNERCIK.to_numpy()
                n = [len(set(o[a:b])) if b > a else 0 for a, b in zip(lo, hi)]
                out["fi_buyers90" if code == "P" else "fi_sellers90"][r] = n
    x = pd.DataFrame(out)
    x["fi_cluster"] = (x.fi_buyers90 >= 3).astype(float)
    x["fi_buy_log"] = np.log10(1 + x.fi_buy_usd90)
    x["fi_sell_log"] = np.log10(1 + x.fi_sell_usd90)
    return x


def peers(ev, clock):
    """industry peers that day (self left out): median sales growth, share speeding up, share with rising margins, and the stock's
    own rank by sales growth inside the industry. Peers = today's Finviz industry list, any with a live filing."""
    q = quarters(clock)[["ticker", "known", "stale", "fs_rev_g0", "fs_rev_acc1", "fs_om_chg"]]
    ind = json.load(open(LG / "panel/industry_members.json"))["industries"]
    t2i = {}
    for k, ms in ind.items():
        for m in ms:
            t2i.setdefault(m, k)
    ud = np.sort(pd.to_datetime(ev.date).unique())
    tk = sorted(set(q.ticker))
    grid = pd.DataFrame(dict(date=np.repeat(ud, len(tk)), ticker=np.tile(tk, len(ud))))
    m = _asof(grid, q, "known", "stale")
    m["ind"] = m.ticker.map(t2i)
    m["acc"] = (m.fs_rev_acc1 > 0).astype(float).where(m.fs_rev_acc1.notna())
    m["mu"] = (m.fs_om_chg > 0).astype(float).where(m.fs_om_chg.notna())
    m = m[m.fs_rev_g0.notna() & m.ind.notna()]
    g = m.groupby(["date", "ind"])
    n = g.fs_rev_g0.transform("size")
    m["fg_rev_g_med"] = g.fs_rev_g0.transform("median").where(n >= 5)
    s, k = g.acc.transform("sum"), g.acc.transform("count")
    m["fg_acc_share"] = ((s - m.acc.fillna(0)) / (k - m.acc.notna())).where(n >= 5) * 100
    s, k = g.mu.transform("sum"), g.mu.transform("count")
    m["fg_margin_share"] = ((s - m.mu.fillna(0)) / (k - m.mu.notna())).where(n >= 5) * 100
    m["fg_rev_rank"] = g.fs_rev_g0.rank(pct=True).where(n >= 5)
    e = pd.DataFrame(dict(date=pd.to_datetime(ev.date).astype("datetime64[ns]").to_numpy(), ticker=ev.ticker.to_numpy()))
    return e.merge(m[["date", "ticker", "fg_rev_g_med", "fg_acc_share", "fg_margin_share", "fg_rev_rank"]], on=["date", "ticker"], how="left").iloc[:, 2:]


def attach(ev, clock="filed", own=True):
    q = quarters(clock)
    m = _asof(ev, q, "known", "stale")
    fs = [c for c in q.columns if c.startswith("fs_")]
    out = m[fs].astype("float32").copy()
    out["fs_age"] = m._age.astype("float32")
    # value: split-adjusted price x splits still to come = the price that day; shares as the filing showed them x splits since
    C, dts = panel("c"), pd.to_datetime(ev.date).astype("datetime64[ns]")
    px = C.to_numpy()[C.index.get_indexer(dts), C.columns.get_indexer(ev.ticker)]
    after_f = split_after(m.ticker, m.filed.fillna(pd.Timestamp("2030-01-01")))
    sh = m.shw0.where(m.shw0 > 0).fillna(m.shs_cover) * after_f
    mc = pd.Series(px * sh.to_numpy())
    mc = mc.where((mc > 5e7) & (mc < 1e13))
    out["fv_mcap_log"] = np.log10(mc).astype("float32")
    out["fv_ps"] = (mc / m.rev_ttm.where(m.rev_ttm > 1e6)).clip(0, 500).astype("float32")
    out["fv_ep"] = (m.ni_ttm / mc * 100).clip(-100, 50).astype("float32")
    out["fv_fcfy"] = (m.fcf_ttm / mc * 100).clip(-100, 50).astype("float32")
    out["fv_g_per_ps"] = (out.fs_rev_g0 / (out.fv_ps + 1)).astype("float32")
    if own:
        o = pd.read_parquet(OUT / "own13f/own_quarters.parquet")
        h = _asof(ev, o, "snap", 140)
        fh = [c for c in o.columns if c.startswith("fh_")]
        out[fh] = h[fh].astype("float32").to_numpy()
        v = (h.sh / sh).to_numpy() * 100
        out["fh_inst_own"] = np.where((v > 0) & (v < 200), v, np.nan).astype("float32")
        out["fh_n_rel"] = (np.log10(h.fh_n.where(h.fh_n > 0)) - 0.55 * out.fv_mcap_log).astype("float32")
        i = insiders(ev)
        for c in i.columns:
            out[c] = i[c].to_numpy("float32")
        out["fi_buy_mcap"] = (i.fi_buy_usd180 / mc * 1e4).clip(0, 500).astype("float32")
    p = peers(ev, clock)
    for c in p.columns:
        out[c] = p[c].to_numpy("float32")
    out.index = ev.index
    return out


if __name__ == "__main__":
    b = pd.read_parquet(OUT / "base.parquet", columns=["date", "ticker"])
    for ck in ("filed", "rel"):
        a = attach(b, ck, own=ck == "filed")
        a.to_parquet(OUT / f"features_{ck}.parquet")
        print(ck, a.shape, a.notna().mean().round(2).to_dict())
