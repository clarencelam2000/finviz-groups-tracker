"""regime.py (VARS-REGIME, 2026-12-29): what turns the big-company VARS days edge on, and how to know when it turns off.
Owner (2026-12-29): "make sure we work to know when it turns off". Every measure, cut and switch here is OURS.

The edge, as a weekly series: every 5th session, among liquid RS 90+ names above a size floor, the top third by VARS days minus the bottom
third, on the next 126 sessions' return against QQQ (x126, next open, dividends in) = `gap`. Also at other floors ($2B..$50B by dated
market cap; $100M..$500M a day by 50-day dollar volume) and by year.
Candidate switches, each read at the close of t from data up to t (no look-ahead):
  breadth     share of liquid $1B+ names above their 200-day
  mega        cap-weighted minus equal-weighted 126-session return of the liquid $1B+ universe (mega-cap leadership)
  top10       share of the universe's market cap in its 10 largest names
  qqq126      QQQ's 126-session return;  qqqvol  its 63-session daily-return volatility;  qqq200  QQQ over its 200-day
  disp        cross-section spread (standard deviation) of 126-session returns among the floor's RS 90+ names
  nlead       how many RS 90+ names sit above the floor
  rate        3-month T-bill yield, and its 126-session change (rate_chg)
  trail       the edge's own record: mean gap of lists formed 252..127 sessions ago, whose 126 sessions are over by t
  trail63     the same on 63-session returns, lists formed 126..64 sessions ago (a faster read)
Each switch is cut by its own past: the value's percentile among all its earlier values (needs 3 years of history), so no future
value sets the line. Buckets: bottom / middle / top third of that percentile.
Then: the sleeve (bigcap_account.py, 12 names, $5B+) traded only while a switch is on, else all QQQ; and the entries (R) split by switch.
Survivorship: the panel keeps companies that left only from about late 2024. On 2024-26 dates the gap is rebuilt as if those that left
were missing (dropped from the lists), to see how much of the 2024-26 gap a pre-2024-style universe would hide.
Rerun: after build_outcomes.py and finalists.py:  EL=/tmp/el VOUT=/tmp/vars python3 -I regime.py   (~3 min) -> $VOUT/regime_*.csv"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from core import *  # noqa: F403
import variants as V
from account_engine import run, stats

liq, RS = np.asarray(feat("liq")), np.asarray(feat("RS"))
days = np.asarray(V.get("days_126")) * 126
c = close()
mcap = np.asarray(raw("SHR")) * c / 1e9
Vv = np.nan_to_num(np.asarray(raw("V"), np.float64))
dv = pd.DataFrame(c * Vv).rolling(50, min_periods=20).mean().to_numpy() / 1e6
x126, x63 = np.asarray(w("x126")), np.asarray(w("x63"))
bench = np.isin(np.array(names), ["SPY", "QQQ", "IWM"])
lead = liq & (RS >= 90) & ~bench[None, :]
C0 = np.asarray(raw("C"))
last = np.array([np.max(np.where(np.isfinite(C0[:, j]))[0], initial=-1) for j in range(N)], np.int64)
grid = np.arange(t0, T - 1, 5)
yrsg = yrs[grid]


def thirds_rank(mask):
    return pd.DataFrame(np.where(mask, days, np.nan)).rank(axis=1, pct=True).to_numpy()


def gap_series(mask, out=x126, drop=None):
    """per grid date: top third minus bottom third of `out` (in %), and the two levels"""
    r = thirds_rank(mask)
    g, hi, lo = [], [], []
    for t in grid:
        m = mask[t] & np.isfinite(out[t])
        if drop is not None:
            m &= ~drop
        a, b = m & (r[t] > 2 / 3), m & (r[t] <= 1 / 3)
        if a.sum() >= 3 and b.sum() >= 3:
            hi.append(out[t, a].mean() * 100)
            lo.append(out[t, b].mean() * 100)
            g.append(hi[-1] - lo[-1])
        else:
            g.append(np.nan); hi.append(np.nan); lo.append(np.nan)
    return np.array(g), np.array(hi), np.array(lo)


if __name__ == "__main__":
    # 1. the gap at many floors, by year
    floors = {f"${f}B+": lead & (mcap >= f) for f in (1, 2, 5, 10, 20, 50)} | {f"${d}M+ a day": lead & (dv >= d) for d in (100, 250, 500)}
    Y, S = {}, []
    for k, m in floors.items():
        g, hi, lo = gap_series(m)
        s = pd.Series(g, index=grid)
        Y[k] = s.groupby(yrsg).mean()
        ok = np.isfinite(g)
        S.append(dict(floor=k, weeks=int(ok.sum()), gap=np.nanmean(g), gap_03_14=np.nanmean(g[yrsg <= 2014]), gap_15_23=np.nanmean(g[(yrsg >= 2015) & (yrsg <= 2023)]),
                      gap_24_26=np.nanmean(g[yrsg >= 2024]), weeks_positive=np.mean(g[ok] > 0) * 100, years_positive=f"{int((Y[k] > 0).sum())}/{int(Y[k].notna().sum())}",
                      names_a_week=np.mean(m[grid].sum(1))))
    Yd = pd.DataFrame(Y).round(1)
    Yd.to_csv(VOUT / "regime_gap_years.csv")
    pd.DataFrame(S).round(2).to_csv(VOUT / "regime_floors.csv", index=False)
    print(pd.DataFrame(S).round(2).to_string(), "\n", Yd.to_string(), flush=True)

    # 2. switches at $5B+
    big = floors["$5B+"]
    G, HI, LO = gap_series(big)
    G63, _, _ = gap_series(big, out=x63)
    qj = IX["QQQ"]
    q = c[:, qj].astype(float)
    qs = pd.Series(q)
    above200 = (pd.DataFrame(c) > pd.DataFrame(c).rolling(200, min_periods=150).mean()).to_numpy()
    uni = liq & ~bench[None, :]
    r126 = np.full_like(c, np.nan, dtype=np.float64)
    r126[126:] = c[126:] / c[:-126] - 1
    M = np.where(uni, np.nan_to_num(mcap), 0.0)
    feats = {}
    feats["breadth"] = np.array([above200[t, uni[t]].mean() for t in grid])
    cw = np.array([np.nansum(M[t - 126] * np.nan_to_num(r126[t])) / max(np.sum(M[t - 126] * np.isfinite(r126[t])), 1e-9) if t >= 126 else np.nan for t in grid])
    ew = np.array([np.nanmean(np.where(uni[t - 126] & np.isfinite(r126[t]), r126[t], np.nan)) if t >= 126 else np.nan for t in grid])
    feats["mega"] = (cw - ew) * 100
    feats["top10"] = np.array([np.sort(M[t])[-10:].sum() / max(M[t].sum(), 1e-9) * 100 for t in grid])
    feats["qqq126"] = (q[grid] / q[grid - 126] - 1) * 100
    feats["qqqvol"] = (qs.pct_change().rolling(63).std() * np.sqrt(252) * 100).to_numpy()[grid]
    feats["qqq200"] = (q[grid] / qs.rolling(200).mean().to_numpy()[grid] - 1) * 100
    feats["disp"] = np.array([np.nanstd(r126[t, big[t]]) * 100 if big[t].sum() >= 5 else np.nan for t in grid])
    feats["nlead"] = big[grid].sum(1).astype(float)
    Mm = pd.read_pickle(EL / "wide_meta.pkl")
    rf = pd.Series(Mm["rf"], index=Mm["dates"]).reindex(dates).ffill().to_numpy()
    rf = np.where(rf > .5, rf / 100, rf) * 100
    feats["rate"] = rf[grid]
    feats["rate_chg"] = rf[grid] - rf[np.maximum(grid - 126, 0)]
    gs = pd.Series(G, index=grid)
    feats["trail"] = np.array([gs[(gs.index <= t - 127) & (gs.index >= t - 252)].mean() for t in grid])
    g63 = pd.Series(G63, index=grid)
    feats["trail63"] = np.array([g63[(g63.index <= t - 64) & (g63.index >= t - 126)].mean() for t in grid])
    F = pd.DataFrame(feats, index=grid)
    F["gap"], F["hi"], F["lo"], F["year"] = G, HI, LO, yrsg

    def pct_past(s, minn=150):
        """percentile of each value among its own earlier values (3 years of weekly rows before it counts)"""
        v = s.to_numpy()
        out = np.full(len(v), np.nan)
        for i in range(len(v)):
            h = v[:i][np.isfinite(v[:i])]
            if len(h) >= minn and np.isfinite(v[i]):
                out[i] = (h < v[i]).mean()
        return out

    rows = []
    for k in feats:
        p = pct_past(F[k])
        F[f"p_{k}"] = p
        for lab, m in (("low third", p < 1 / 3), ("middle", (p >= 1 / 3) & (p < 2 / 3)), ("high third", p >= 2 / 3)):
            d = F[m & np.isfinite(F.gap)]
            yy = d.groupby("year").gap.mean()
            rows.append(dict(switch=k, bucket=lab, weeks=len(d), gap=d.gap.mean(), top=d.hi.mean(), bottom=d.lo.mean(), gap_to_2023=d[d.year <= 2023].gap.mean(),
                             gap_2024_26=d[d.year >= 2024].gap.mean(), years_positive=f"{int((yy > 0).sum())}/{len(yy)}", share_of_weeks_2024_26=(d.year >= 2024).mean() * 100))
        ok = np.isfinite(F[k]) & np.isfinite(F.gap)
        rows.append(dict(switch=k, bucket="rank correlation with the gap", gap=pd.Series(F[k][ok]).rank().corr(pd.Series(F.gap[ok]).rank()),
                         gap_to_2023=pd.Series(F[k][ok & (F.year <= 2023)]).rank().corr(pd.Series(F.gap[ok & (F.year <= 2023)]).rank())))
    B = pd.DataFrame(rows)
    B.round(2).to_csv(VOUT / "regime_switches.csv", index=False)
    F.round(3).to_csv(VOUT / "regime_weekly.csv")
    print(B.round(2).to_string(), flush=True)
    print("now:", F.dropna(subset=["breadth"]).iloc[-1].round(2).to_dict(), flush=True)

    # 3. survivorship: 2024-26 dates with the companies that later left dropped, as an older-style universe would show them
    gone = last < T - 3
    rows = []
    for k in ("$5B+", "$10B+", "$1B+"):
        m = floors[k]
        g_all, hi_a, lo_a = gap_series(m)
        g_srv, hi_s, lo_s = gap_series(m, drop=gone)
        for a, b in ((2003, 2014), (2015, 2023), (2024, 2026)):
            z = (yrsg >= a) & (yrsg <= b)
            r9 = thirds_rank(m)
            left = [(gone & m[t] & (r9[t] <= 1 / 3)).sum() / max((m[t] & (r9[t] <= 1 / 3)).sum(), 1) for t in grid[z]]
            left_top = [(gone & m[t] & (r9[t] > 2 / 3)).sum() / max((m[t] & (r9[t] > 2 / 3)).sum(), 1) for t in grid[z]]
            rows.append(dict(floor=k, years=f"{a}-{b}", gap_all=np.nanmean(g_all[z]), gap_without_leavers=np.nanmean(g_srv[z]), bottom_all=np.nanmean(lo_a[z]),
                             bottom_without_leavers=np.nanmean(lo_s[z]), bottom_share_that_left=np.mean(left) * 100, top_share_that_left=np.mean(left_top) * 100))
    SV = pd.DataFrame(rows)
    SV.round(2).to_csv(VOUT / "regime_survivorship.csv", index=False)
    print(SV.round(2).to_string(), flush=True)

    # 4. trading a switch: the 12-name sleeve only while the switch is on (else all QQQ), and entries in R by switch
    F_ = F.reindex(range(T)).ffill()
    TRF = np.asarray(raw("TR"), np.float64)
    Cc = np.nan_to_num(pd.DataFrame(C0 * TRF).ffill().to_numpy())
    Oo = np.where(np.isfinite(raw("O")), np.asarray(raw("O"), np.float64) * TRF, Cc)
    Hh = np.where(np.isfinite(raw("H")), np.asarray(raw("H"), np.float64) * TRF, Cc)
    Ll = np.where(np.isfinite(raw("L")), np.asarray(raw("L"), np.float64) * TRF, Cc)
    Oo, Hh, Ll = (np.nan_to_num(x) for x in (Oo, Hh, Ll))
    q_o, q_c = Oo[:, qj].copy(), Cc[:, qj].copy()
    rfd = rf / 100
    r9 = thirds_rank(big)
    top = big & (r9 > 2 / 3)
    ex = ~(RS >= 80) | ~(days >= 60)
    D = dates[t0:]
    qe = q_c[t0:]
    rows = []
    R_pl, R_ur = np.asarray(w("R_pl_s50")), np.asarray(w("R_ur_s50"))
    sw = {"always": np.ones(T, bool)}
    for k in ("trail", "trail63", "breadth", "mega", "top10", "disp", "qqq126", "rate"):
        p = F_[f"p_{k}"].to_numpy()
        sw[f"{k} high third"] = p >= 2 / 3
        sw[f"{k} not low third"] = p >= 1 / 3
        sw[f"{k} low third"] = p < 1 / 3
    sw["trail > 0 (the edge paid over its last finished lists)"] = F_["trail"].to_numpy() > 0
    sw["trail63 > 0"] = F_["trail63"].to_numpy() > 0
    for lab, on in sw.items():
        on = np.nan_to_num(on.astype(float)).astype(bool)
        el = top & on[:, None]
        e, x, nh, mx, lg, tu = run(Oo, Hh, Ll, Cc, q_o, q_c, rfd, True, el, days.astype(np.float64), ex, last, t0, T, .025, 12, .2, 0., 1, 0, -1)
        s = stats(e, D, qe)
        tr = lg[lg[:, 5] < 3]
        mm = top & on[:, None]
        mm[:t0] = False
        rp, ru = R_pl[mm & np.isfinite(R_pl)], R_ur[mm & np.isfinite(R_ur)]
        mo = top & ~on[:, None]
        mo[:t0] = False
        rows.append(dict(switch=lab, on_share=on[t0:].mean() * 100, cagr=s["cagr"], dd=s["dd"], excess=s["excess"], yrs_ahead=s["yrs_ahead"], c03_23=s["2003-23"], c24_26=s["2024-26"],
                         c03_14=s["2003-14"], c15_23=s["2015-23"], trades=len(tr), break_R_on=rp.mean(), undercut_R_on=ru.mean(),
                         break_R_off=R_pl[mo & np.isfinite(R_pl)].mean(), undercut_R_off=R_ur[mo & np.isfinite(R_ur)].mean()))
        print(f"{lab:<55} on {rows[-1]['on_share']:4.0f}% {s['cagr']:5.1f} dd {s['dd']:6.1f} vsQQQ {s['excess']:+5.1f} 03-23 {s['2003-23']:5.1f} 24-26 {s['2024-26']:5.1f} "
              f"pl on/off {rows[-1]['break_R_on']:+.2f}/{rows[-1]['break_R_off']:+.2f} ur {rows[-1]['undercut_R_on']:+.2f}/{rows[-1]['undercut_R_off']:+.2f}", flush=True)
    pd.DataFrame(rows).round(3).to_csv(VOUT / "regime_trading.csv", index=False)

    # 5. entries in R, top third minus bottom third, by each switch's past-percentile third, before 2024 and since
    Fd = F.reindex(range(T)).ffill()
    low = big & (r9 <= 1 / 3)
    rows = []
    for k in ("mega", "top10", "rate", "disp", "breadth", "qqq126", "trail", "trail63", "nlead"):
        p = Fd[f"p_{k}"].to_numpy()
        for setup in ("pl", "ur"):
            R = np.asarray(w(f"R_{setup}_s50"))
            for era, (a, b) in (("2003-23", (2003, 2023)), ("2024-26", (2024, 2026))):
                ey = (yrs >= a) & (yrs <= b)
                for lab, on in (("low third", p < 1 / 3), ("middle", (p >= 1 / 3) & (p < 2 / 3)), ("high third", p >= 2 / 3)):
                    m = (on & ey)[:, None]
                    ta, lo_ = top & m & np.isfinite(R), low & m & np.isfinite(R)
                    rows.append(dict(switch=k, setup=setup, era=era, bucket=lab, top=R[ta].mean(), bottom=R[lo_].mean(), gap=R[ta].mean() - R[lo_].mean(), n=int(ta.sum())))
    E = pd.DataFrame(rows)
    E.round(3).to_csv(VOUT / "regime_entries.csv", index=False)
    print(E.pivot_table(index=["switch", "setup", "era"], columns="bucket", values="gap").round(2).to_string(), flush=True)
