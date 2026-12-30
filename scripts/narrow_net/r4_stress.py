#!/usr/bin/env python3
"""narrow_net/r4_stress.py — NARROW-NET round 4: try to break round 3's rules, then the account variants.
Zone: other definitions (window 5/20, $5B names only, highs and lows apart, rank against the trailing 3 years so no fixed line), year by year,
without the best years, inside QQQ-stretch terciles (is it just QQQ?), and random-day controls that skip the same share of days.
Group: #1 in industry by industry size (a one-member industry makes #1 trivial), rank 1 / 2 / 3, the health line 40-90%, sector instead.
Accounts (parallel): idle cash in QQQ, the zone as a size dial (half risk outside) instead of a skip, 5 / 10 / 20 slots, 0.25 / 0.5 / 1% risk.
Every rule and threshold here is ours.
Rerun:  python3 -I scripts/narrow_net/r4_stress.py --trades /p/r4_trades.parquet --out knowledge/narrow_net/r4 --shuffles 8
"""
from __future__ import annotations

import argparse
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from r3_eval import four_cuts, lists  # noqa: E402

ZONE = (0.32, 10.45)


def rd(x, m):
    R, e, y = x.R.to_numpy(), x.era.to_numpy(), x.yr.to_numpy()
    yk = pd.Series(R[m]).groupby(y[m]).mean()
    yd = pd.Series(R[~m]).groupby(y[~m]).mean()
    b = yk.index.intersection(yd.index)
    return dict(share=m.mean(), keep=R[m].mean(), drop=R[~m].mean() if (~m).any() else np.nan, k0=R[m & (e == 0)].mean(),
                d0=R[~m & (e == 0)].mean(), k1=R[m & (e == 1)].mean(), d1=R[~m & (e == 1)].mean(),
                yrs_ahead=int((yk[b] > yd[b]).sum()), yrs=len(b), totR=R[m].sum() / R.sum())


def band(x, col, train):
    dd = x[train].groupby("date")[col].first()
    lo, hi = dd.quantile([0.2, 0.8])
    return ((x[col] >= lo) & (x[col] <= hi)).to_numpy(), (lo, hi)


def account(x, take, risk_mult=None, slots=10, risk=0.005, cap=0.20, qret=None, seed=0, days=None):
    rng = np.random.default_rng(seed)
    o = rng.random(len(x))
    rm = np.ones(len(x)) if risk_mult is None else risk_mult
    d = x.assign(o=o, rm=rm)[take]
    cal_dates = np.sort(x.date.unique()) if days is None else np.asarray(days)
    cal = {t: i for i, t in enumerate(cal_dates)}
    d = d.assign(t=d.date.map(cal))
    by = {k: g.sort_values("o", ascending=False) for k, g in d.groupby("t")}
    q = qret.reindex(cal_dates).fillna(0).to_numpy() if qret is not None else None
    eq, opn, curve, rs = 1.0, [], [], []
    Tn = len(cal)
    for t in range(Tn + 130):
        still = []
        for ex, r, stake in opn:
            if ex <= t:
                eq += stake * r
            else:
                still.append((ex, r, stake))
        opn = still
        if q is not None and t < Tn:
            idle = max(eq - sum(s for _, _, s in opn), 0.0)
            eq += idle * q[t]
        if t in by:
            for row in by[t].itertuples():
                if len(opn) >= slots:
                    break
                stp = max(row.stop_pct, 0.05) / 100
                frac = min(risk * row.rm / stp, cap)
                opn.append((t + max(int(row.hold), 1), row.R * stp, eq * frac))
                rs.append(row.R)
        if t < Tn:
            curve.append(eq)
    c = pd.Series(curve)
    yrs = len(c) / 252
    return dict(cagr=(c.iloc[-1] ** (1 / yrs) - 1) * 100, maxdd=(c / c.cummax() - 1).min() * 100, trades=len(rs),
                R_taken=float(np.mean(rs)) if rs else np.nan)


JOBS = None


def _init(path):
    global JOBS
    JOBS = build(path)


def build(path):
    y = pd.read_parquet(path)
    y = y[y.kind.isin(["pdh", "uar"])].copy()
    y["yr"] = y.date.dt.year
    y["is_pdh"] = (y.kind == "pdh").astype(float)
    y["n_ind_day"] = y.groupby(["date", "industry", "kind"]).R.transform("size").astype(float)
    y = y.sort_values(["date", "sym", "is_pdh"]).drop_duplicates(["date", "sym"]).reset_index(drop=True)
    zone = ((y.m_nhnl10 >= ZONE[0]) & (y.m_nhnl10 <= ZONE[1])).to_numpy()
    import dated_lists as dl  # noqa: PLC0415
    qc = pd.Series(dl.ADJ[:, dl.iQ], index=dl.dates)  # total return
    qret = qc.pct_change()
    out = {}
    for floor in (1, 5, 10):
        for era, a, b in (("2008-14", 2008, 2014), ("2015-26", 2015, 2026)):
            z = ((y.yr >= a) & (y.yr <= b) & ((y.mcap_b >= floor) if floor > 1 else True)).to_numpy()
            x = y[z].reset_index(drop=True)
            zz = zone[z]
            c4 = four_cuts(x, prior_day_for_breaks=True)
            grp = ((x.ind_rs_rank <= 1) & (x.ind_br50.isna() | (x.ind_br50 >= 63))).to_numpy()
            full = c4 & grp & zz
            dial = np.where(zz, 1.0, 0.5)
            days = dl.dates[(dl.dates.year >= a) & (dl.dates.year <= b)].values
            out[(floor, era)] = dict(x=x, qret=qret, days=days, rules={
                "four + #1 + group + zone": dict(take=full),
                "same, idle cash in QQQ": dict(take=full, qret=True),
                "four + #1 + group, half risk outside the zone": dict(take=c4 & grp, risk_mult=dial),
                "same, idle cash in QQQ ": dict(take=c4 & grp, risk_mult=dial, qret=True),
                "full rule, 5 slots": dict(take=full, slots=5),
                "full rule, 20 slots": dict(take=full, slots=20),
                "full rule, 0.25% risk": dict(take=full, risk=0.0025),
                "full rule, 1% risk": dict(take=full, risk=0.01),
                "four cuts + zone, idle cash in QQQ": dict(take=c4 & zz, qret=True),
                "QQQ held": dict(qq=True)})
    return out


def job(args):
    k, nm, s = args
    J = JOBS[k]
    spec = dict(J["rules"][nm])
    x = J["x"]
    if spec.pop("qq", False):
        q = J["qret"].reindex(J["days"]).fillna(0)
        c = (1 + q).cumprod()
        yrs = len(c) / 252
        return k, nm, dict(cagr=(c.iloc[-1] ** (1 / yrs) - 1) * 100, maxdd=(c / c.cummax() - 1).min() * 100, trades=0, R_taken=np.nan)
    if spec.pop("qret", False):
        spec["qret"] = J["qret"]
    return k, nm, account(x, seed=s, days=J["days"], **spec)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trades", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--shuffles", type=int, default=8)
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    D = pd.read_parquet(a.trades)
    Ls = lists(D)
    rows = []
    for setup in ("D_pdh", "D_uar", "C_pdh", "C_uar"):
        for f in (1, 5, 10):
            x = Ls[f"{setup}_{f}B"]
            if setup.startswith("C_pdh"):
                y = Ls[f"D_pdh_{f}B"]
                x = y[four_cuts(y, True)].reset_index(drop=True)
            tr = (x.era == 0).to_numpy()
            zone = ((x.m_nhnl10 >= ZONE[0]) & (x.m_nhnl10 <= ZONE[1])).to_numpy()
            def add(nm, m, part="zone", _s=setup, _f=f, _x=x, **kw):
                rows.append(dict(part=part, setup=_s, floor=_f, test=nm, **rd(_x, m), **kw))
            add("zone as set (10-day net new highs, 0.32 to 10.45)", zone)
            for col, nm in (("m_nhnl5", "5-day average"), ("m_nhnl20", "20-day average"), ("m_nhnl10_5B", "$5B names only")):
                m, th = band(x, col, tr)
                add(f"zone by {nm}, middle 60% of 2003-14 days", m, lo=th[0], hi=th[1])
            m = ((x.m_nhnl10_pct756 >= 0.2) & (x.m_nhnl10_pct756 <= 0.8)).to_numpy()
            add("zone by rank against the trailing 3 years, 20th to 80th", m)
            m, th = band(x, "m_nh_pct10", tr)
            add("new highs alone, middle 60%", m, lo=th[0], hi=th[1])
            m = (x.m_nl_pct10 <= x[tr].groupby("date").m_nl_pct10.first().quantile(0.8)).to_numpy()
            add("new lows alone, under the 80th percentile", m)
            m = (x.m_nhnl10 <= ZONE[1]).to_numpy()
            add("zone's top line only (skip euphoric days)", m)
            m = (x.m_nhnl10 >= ZONE[0]).to_numpy()
            add("zone's bottom line only (skip declining days)", m)
            for yrs, nm in (((2008, 2009), "without 2008-09"), ((2020,), "without 2020"), ((2020, 2025), "without 2020 and 2025")):
                k = ~x.yr.isin(yrs).to_numpy()
                xx = x[k].reset_index(drop=True)
                rows.append(dict(part="zone", setup=setup, floor=f, test=f"zone {nm}", **rd(xx, zone[k])))
            qt = pd.qcut(x.groupby("date").q_ext200.first(), 3, labels=False)
            qtt = x.date.map(qt).to_numpy()
            for t in range(3):
                k = qtt == t
                xx = x[k].reset_index(drop=True)
                rows.append(dict(part="zone", setup=setup, floor=f, test=f"zone inside QQQ-over-200-day tercile {t + 1}", **rd(xx, zone[k])))
            # random-day control: skip the same share of days at random, 200 times
            di, days = pd.factorize(x.date)
            dz = pd.Series(zone).groupby(di).first().to_numpy()
            rng = np.random.default_rng(9)
            lifts = []
            for _ in range(200):
                pick = rng.random(len(days)) < dz.mean()
                mm = pick[di]
                lifts.append(x.R[mm].mean() - x.R.mean())
            real = x.R[zone].mean() - x.R.mean()
            rows.append(dict(part="zone", setup=setup, floor=f, test="random days, same share skipped (200 tries)", keep=np.mean(lifts) + x.R.mean(),
                             share=dz.mean(), p95_lift=np.quantile(lifts, 0.95), real_lift=real, beat=(np.array(lifts) >= real).mean()))
            # group stress (on the four-cut lists only)
            if setup.startswith("C_"):
                for lo_n, hi_n, nm in ((0, 3, "industry with 1-3 names"), (4, 9, "4-9 names"), (10, 9999, "10+ names")):
                    k = ((x.ind_n >= lo_n) & (x.ind_n <= hi_n)).to_numpy()
                    xx = x[k].reset_index(drop=True)
                    if len(xx) > 200:
                        rows.append(dict(part="group", setup=setup, floor=f, test=f"#1 in industry, {nm}", **rd(xx, (xx.ind_rs_rank <= 1).to_numpy())))
                for r in (1, 2, 3):
                    add(f"rank {r} or better in industry", (x.ind_rs_rank <= r).to_numpy(), part="group")
                for line in (40, 50, 60, 63, 70, 80, 90):
                    add(f"group health {line}%+ above the 50-day", (x.ind_br50.isna() | (x.ind_br50 >= line)).to_numpy(), part="group")
                for line in (50, 60, 70):
                    add(f"sector health {line}%+ above the 50-day", (x.sec_br50 >= line).to_numpy(), part="group")
                for r in (1, 3, 5):
                    add(f"rank {r} or better in sector", (x.sec_rs_rank <= r).to_numpy(), part="group")
    Z = pd.DataFrame(rows)
    Z.to_csv(out / "stress.csv", index=False, float_format="%.4g")
    pd.set_option("display.width", 260)
    pd.set_option("display.max_colwidth", 60)
    print(Z[(Z.floor == 5)].round(2).to_string(index=False))
    jobs_meta = build(a.trades)
    jobs = [(k, nm, s) for k, J in jobs_meta.items() for nm in J["rules"] for s in (range(a.shuffles) if nm != "QQQ held" else [0])]
    res = {}
    with ProcessPoolExecutor(4, initializer=_init, initargs=(a.trades,)) as ex:
        for k, nm, r in ex.map(job, jobs, chunksize=2):
            res.setdefault((k, nm), []).append(r)
    A = pd.DataFrame([dict(floor=k[0], era=k[1], rule=nm, **pd.DataFrame(v).mean().to_dict()) for (k, nm), v in res.items()])
    A.to_csv(out / "account4.csv", index=False, float_format="%.4g")
    print(A.round(1).to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
