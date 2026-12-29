"""calm_growers.py (FUND-CALM-GROWERS, 2026-12-28): do calm companies with clean sales growth pay as a LIST, as TRADES and as an ACCOUNT?
Every cut, list, size and exit is OURS except the stops marked OWNER.

Inputs: dated.py's dated_panel.parquet (weekly rows, 2011-26: every liquid $1B+ name with SEC sales and share data that week) and the
VARS study's outcome arrays (scripts/vars_rs/build_outcomes.py, $EL/vars) on the same dated panel with delisted names.
  clean growth  sales up 25%+ on the year in each of the last two quarters, shares up under 10% (dated.py; read 105 days after the
                quarter's end, later than the real filing nearly always)
  calm          volatility fifth 1 or 2 among that week's names with sales data (volq, 63-session volatility; 1 = calmest)
  quiet         RS 40-89 and no RS 90 in the last 63 sessions (the Dec 28 follow-up's base: pts 0-3)
List reads (weekly rows): next open to the close 63 / 126 / 252 sessions later minus QQQ, dividends in (x63..x252); doubled = a close at 2x
the next open within 252 sessions; fell 30% = a close 30% under it within 126; fell 40% at the year's end (dated.py's fell40); worst
close in 126 sessions (median); matched gap = against names of the same week, volatility fifth and RS band.
Trades: the weekly flag carried for that week's 5 sessions; every next-day setup is a trade (rule 6): pl = prior-day-high break, stop the
prior day's low (OWNER's option); ur = undercut and rally, stop 0.1 ATR under the day's low (OWNER); 1a = break, stop 1 ATR; out at a
close under the 50-day. 0.02 ATR slippage a side.
Account: scripts/vars_rs/account_engine.py (QQQ base, 2.5% slices, 20% stop = 0.5% risk, out when the name stops being a
calm clean grower), and a plain monthly basket of each list.
Rerun (after scripts/vars_rs/build_outcomes.py): EL=/tmp/el VOUT=/tmp/vars FUND=/mnt/project-files/fundamentals \
       python3 -I scripts/leader_greens/fundamentals/calm_growers.py      (~2 min) -> $VOUT/calm_*.csv"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "vars_rs"))
from core import *  # noqa: F403
import bigcap_account as BA

FUND = Path(os.environ.get("FUND", "/mnt/project-files/fundamentals"))
e = pd.read_parquet(FUND / "dated_panel.parquet")
e = e[e.volq.notna()].copy()
x63, x126, x252, dn30, dbl = (np.asarray(w(k)) for k in ("x63", "x126", "x252", "dn30", "dbl"))
c = close()
O = np.asarray(raw("O"))
fut_min = pd.DataFrame(c[::-1]).rolling(126, min_periods=20).min().to_numpy()[::-1]
dd = np.full_like(c, np.nan)
dd[:-1] = (fut_min[1:] / O[1:] - 1) * 100
mcap = np.asarray(raw("SHR")) * c / 1e9
t_, j_ = e.t.to_numpy(), e.j.to_numpy()
for k, a in (("x63", x63), ("x126", x126), ("x252", x252), ("dn30", dn30), ("dbl", dbl)):
    e[k] = a[t_, j_] * 100
e["dd"] = dd[t_, j_]
e["mcap"] = mcap[t_, j_]
e["calm"] = e.volq <= 2
e["quiet"] = e.pts.between(0, 3)
OUTS = ["x63", "x126", "x252", "dbl", "dn30", "fell40", "dd"]


def read(d):
    o = {k: (d[k].median() if k == "dd" else d[k].mean()) for k in OUTS}
    return o | dict(n=len(d), names=d.ticker.nunique())


def matched(d, on, h):
    z = d.dropna(subset=[h])
    g = z.groupby(["t", "volq", "rsb", on])[h].agg(["mean", "size"]).reset_index()
    m = g[g[on]].merge(g[~g[on]], on=["t", "volq", "rsb"], suffixes=("1", "0"))
    return np.average(m.mean1, weights=m.size1) - np.average(m.mean0, weights=m.size1) if len(m) else np.nan


rows = []
for base, B in (("all names", e), ("quiet (RS 40-89, no RS 90 in 63)", e[e.quiet]), ("$5B+", e[e.mcap >= 5]), ("$10B+", e[e.mcap >= 10])):
    for vq in (1, 2, 3, 4, 5, "calm (1-2)"):
        d = B[B.calm] if vq == "calm (1-2)" else B[B.volq == vq]
        a, b = d[d.C], d[~d.C]
        yy = pd.DataFrame(dict(a=a.groupby("year").x252.mean(), b=b.groupby("year").x252.mean())).dropna()
        rows.append(dict(base=base, vol_fifth=str(vq), **{f"clean_{k}": v for k, v in read(a).items()}, **{f"rest_{k}": v for k, v in read(b).items()},
                         gap_x252_matched=matched(d, "C", "x252"), gap_dbl_matched=matched(d, "C", "dbl"), gap_fell40_matched=matched(d, "C", "fell40"),
                         yrs_ahead_x252=f"{int((yy.a > yy.b).sum())}/{len(yy)}", clean_x252_11_17=a[a.year <= 2017].x252.mean(), rest_x252_11_17=b[b.year <= 2017].x252.mean(),
                         clean_x252_18_26=a[a.year >= 2018].x252.mean(), rest_x252_18_26=b[b.year >= 2018].x252.mean()))
L = pd.DataFrame(rows)
L.to_csv(VOUT / "calm_list.csv", index=False)
show = ["base", "vol_fifth", "clean_n", "clean_x126", "rest_x126", "clean_x252", "rest_x252", "clean_dbl", "rest_dbl", "clean_dn30", "rest_dn30", "clean_fell40", "rest_fell40", "clean_dd", "rest_dd", "gap_x252_matched", "yrs_ahead_x252", "clean_x252_11_17", "rest_x252_11_17"]
print(L[show].round(1).to_string(), flush=True)
# by year: calm clean growers vs calm rest vs QQQ-relative (x252 is already against QQQ)
cm = e[e.calm]
Y = pd.DataFrame({"calm clean growth x252": cm[cm.C].groupby("year").x252.mean(), "calm rest x252": cm[~cm.C].groupby("year").x252.mean(),
                  "calm clean doubled %": cm[cm.C].groupby("year").dbl.mean(), "calm rest doubled %": cm[~cm.C].groupby("year").dbl.mean(),
                  "calm clean names a week": cm[cm.C].groupby("year").size() / cm[cm.C].groupby("year").t.nunique()})
Y.round(2).to_csv(VOUT / "calm_years.csv")
print(Y.round(1).to_string(), flush=True)
# examples: calm clean growers that doubled, first week flagged
ex = cm[cm.C & (cm.dbl == 100)].sort_values("t").drop_duplicates("ticker")[["ticker", "date", "industry", "g0", "shg", "volq", "rs", "x252", "mcap"]]
ex.to_csv(VOUT / "calm_examples.csv", index=False)
print(ex.tail(30).round(1).to_string(), flush=True)

# daily flags: the weekly row holds for its 5 sessions
def daily(col):
    A = np.zeros((T, N), bool)
    s = e[e[col]] if e[col].dtype == bool else e
    for k in range(5):
        tt = s.t.to_numpy() + k
        ok = tt < T
        A[tt[ok], s.j.to_numpy()[ok]] = True
    return A


e["cg"] = e.calm & e.C
e["cr"] = e.calm & ~e.C
e["qcg"] = e.calm & e.C & e.quiet
e["qcr"] = e.calm & ~e.C & e.quiet
e["hg"] = (e.volq >= 4) & e.C
e["ag"] = e.C
e["ar"] = ~e.C
D = {k: daily(k) for k in ("cg", "cr", "qcg", "qcr", "hg", "ag", "ar")}
names_l = {"cg": "calm clean growth", "cr": "calm, not clean growth", "qcg": "quiet calm clean growth", "qcr": "quiet calm, not clean",
           "hg": "wild (fifths 4-5) clean growth", "ag": "all clean growth", "ar": "all not clean growth"}
rows, yrows = [], []
for setup in ("pl", "ur", "1a"):
    R = np.asarray(w(f"R_{setup}_s50"))
    for k, A in D.items():
        ti, ji = np.nonzero(A & np.isfinite(R))
        r = R[ti, ji].astype(float)
        y = yrs[ti]
        yy = pd.Series(r).groupby(y).mean()
        rows.append(dict(setup=setup, list=names_l[k], n=len(r), R=r.mean(), win=(r > 0).mean() * 100, avg_win=r[r > 0].mean(), avg_loss=r[r <= 0].mean(),
                         r5=(r >= 5).mean() * 100, r10=(r >= 10).mean() * 100, R_11_17=r[y <= 2017].mean(), R_18_26=r[y >= 2018].mean(),
                         yrs_pos=f"{int((yy > 0).sum())}/{len(yy)}", no2020=r[y != 2020].mean(), best3_out=np.sort(r)[:-3].mean(), worst3_out=np.sort(r)[3:].mean()))
        if setup == "pl" and k in ("cg", "cr"):
            yrows.append(yy.rename(names_l[k]))
TR_ = pd.DataFrame(rows)
TR_.to_csv(VOUT / "calm_trades.csv", index=False)
print(TR_.round(3).to_string(), flush=True)
print(pd.concat(yrows, axis=1).round(2).to_string(), flush=True)

# accounts
F = np.asarray(raw("TR"), np.float64)
C0 = np.asarray(raw("C"), np.float64)
last = np.array([np.max(np.where(np.isfinite(C0[:, jj]))[0], initial=-1) for jj in range(N)], np.int64)
Cc = pd.DataFrame(C0 * F).ffill().to_numpy()
Oo = np.where(np.isfinite(raw("O")), np.asarray(raw("O"), np.float64) * F, Cc)
Hh = np.where(np.isfinite(raw("H")), np.asarray(raw("H"), np.float64) * F, Cc)
Ll = np.where(np.isfinite(raw("L")), np.asarray(raw("L"), np.float64) * F, Cc)
Oo, Hh, Ll, Cc = (np.nan_to_num(x, nan=0.0) for x in (Oo, Hh, Ll, Cc))
qj = IX["QQQ"]
q_o, q_c = Oo[:, qj].copy(), Cc[:, qj].copy()
M = pd.read_pickle(EL / "wide_meta.pkl")
rf = pd.Series(M["rf"], index=M["dates"]).reindex(dates).ffill().fillna(0).to_numpy()
rf = np.where(rf > .5, rf / 100, rf)
a0 = int(dates.searchsorted(pd.Timestamp("2011-06-01")))
Dd = dates[a0:]
qe = q_c[a0:]
RS = np.asarray(feat("RS"))
g0 = np.full((T, N), np.nan)
for k in range(5):
    tt = e.t.to_numpy() + k
    ok = tt < T
    g0[tt[ok], e.j.to_numpy()[ok]] = e.g0.to_numpy()[ok]
rows = [dict(account="QQQ alone", **BA.stats(qe, Dd))]
print("QQQ 2011-26", rows[0], flush=True)
qexit = lambda A: ~A  # noqa: E731   out when the name leaves the list (no longer calm, or no longer clean growth)
for lab, k, key, kk, mh in (("calm clean growth, by sales growth", "cg", g0, 12, 0), ("calm clean growth, by sales growth, held 21+", "cg", g0, 12, 21),
                            ("calm clean growth, by sales growth, held 63+", "cg", g0, 12, 63), ("calm, not clean growth, by RS, held 21+ (control)", "cr", RS.astype(float), 12, 21),
                            ("calm clean growth, by sales growth, held 21+", "cg", g0, 20, 21), ("calm clean growth, by sales growth", "cg", g0, 20, 0), ("calm clean growth, by RS", "cg", RS.astype(float), 12, 0),
                        ("calm, not clean growth, by RS (control)", "cr", RS.astype(float), 12, 0), ("quiet calm clean growth, by sales growth", "qcg", g0, 12, 21),
                        ("wild clean growth, by sales growth, held 21+ (control)", "hg", g0, 12, 21), ("all clean growth, by sales growth, held 21+", "ag", g0, 12, 21)):
    E_, X_, NH, MX, lg, tu = BA.run(Oo, Hh, Ll, Cc, q_o, q_c, rf, True, D[k], np.nan_to_num(key, nan=-1e9).astype(np.float64), qexit(D[k]), last, a0, T, .025, kk, .20, 0., 1, mh, -1)
    s = BA.stats(E_, Dd, qe)
    tr = lg[lg[:, 5] < 3]
    s.update(trades=len(tr), in_stocks=X_.mean() * 100, names=NH.mean(), biggest=MX.max() * 100, trade_vs_qqq=(tr[:, 3] - tr[:, 6]).mean() * 100, win=(tr[:, 3] > 0).mean() * 100,
             trades_yr=len(tr) / (len(Dd) / 252), over055=(tr[:, 4] < -0.0055).mean() * 100, med_hold=np.median(tr[:, 2] - tr[:, 1]))
    rows.append(dict(account=f"QQQ base + {lab}, {kk} names", **s))
    print(f"{lab:<48} {kk:>3} {s['cagr']:6.1f} dd {s['dd']:6.1f} mar {s['mar']:.2f} vsQQQ {s['excess']:+5.1f} yrs {s['yrs_ahead']} tr-q {s['trade_vs_qqq']:+5.1f} "
          f"no2020 {s['no2020']:5.1f} 18-26 {s['2018-26']:5.1f} in {s['in_stocks']:4.0f}% hold {s['med_hold']:4.0f} n {s['names']:4.1f} big {s['biggest']:3.0f}% >0.55% {s['over055']:4.1f}", flush=True)
# plain equal-weight baskets, re-picked every 21 sessions, 15 bp a side, all in stocks
Rr = np.zeros_like(Cc)
Rr[1:] = np.where(Cc[:-1] > 0, Cc[1:] / np.where(Cc[:-1] > 0, Cc[:-1], 1) - 1, 0)
for k in ("cg", "cr", "qcg", "hg", "ag", "ar"):
    tot = np.zeros(T - a0)
    for off in (0, 7, 14):
        wv = np.zeros(N)
        r = np.zeros(T - a0)
        for i in range(a0 + off, T):
            r[i - a0] = (wv * Rr[i]).sum()
            wv = wv * (1 + Rr[i]) / (1 + r[i - a0])
            if (i - a0 - off) % 21 == 0 and D[k][i - 1].sum() >= 5:     # list known at last night's close, traded at this close
                nw = D[k][i - 1] / D[k][i - 1].sum()
                r[i - a0] -= 0.0015 * np.abs(nw - wv).sum()
                wv = nw
        tot += r / 3
    s = BA.stats(np.cumprod(1 + tot), Dd, qe)
    rows.append(dict(account=f"basket: {names_l[k]}", **s))
    print(f"basket {names_l[k]:<40} {s['cagr']:6.1f} dd {s['dd']:6.1f} mar {s['mar']:.2f} vsQQQ {s['excess']:+5.1f} yrs {s['yrs_ahead']} no2020 {s['no2020']:5.1f} 18-26 {s['2018-26']:5.1f}", flush=True)
pd.DataFrame(rows).to_csv(VOUT / "calm_accounts.csv", index=False)

# equal-weighted liquid $1B+ universe against QQQ, 2011-26 (owner's doc question: why does QQQ beat these lists?)
Ru = np.zeros_like(Cc)
Ru[1:] = np.clip(np.nan_to_num(Cc[1:] / np.where(Cc[:-1] > 0, Cc[:-1], np.nan) - 1), -0.95, 5)
uni = np.asarray(feat("liq")) & ~np.isin(np.array(names), ["SPY", "QQQ", "IWM"])[None, :]
ew = np.zeros(T)
for i in range(a0, T):
    ew[i] = Ru[i, uni[i - 1]].mean()
s_ew = BA.stats(np.cumprod(1 + ew[a0:]), Dd, qe)
print("equal-weighted liquid $1B+ universe", round(s_ew["cagr"], 1), "dd", round(s_ew["dd"], 1), "vs QQQ", round(s_ew["excess"], 1), flush=True)
pd.DataFrame([dict(account="equal-weighted liquid $1B+ universe, daily", **s_ew)]).to_csv(VOUT / "calm_universe.csv", index=False)
