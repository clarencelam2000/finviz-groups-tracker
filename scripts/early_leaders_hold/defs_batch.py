"""defs_batch.py — the early-leaders checklist scored against many definitions of "a winner" (EARLY-DEFS, 2026-12-28).

Owner asked: more definitions of a big leader, run as one batch, with market-cap / dollar-volume / ADR / ATR cuts and more
time slices. His: the cut levels, "maybe the 6 checks and tiebreaks give us some 60% winners in 18 months". Every
definition and slice below is OURS. Study: knowledge/early-leaders-definitions-2026-12.md.

Panel: the dated $1B+ universe (build_wide_panel.py, patch_ended.py, signals.py wide). Entry price for every read is the
flag day's close; prices include dividends (TR). A stock that stops trading is held at its last price and marked "gone".
A flag without h sessions left in the panel is left out of horizon h.
Rerun (after the three scripts above): python3 -I defs_batch.py      -> $OUT_DEFS (default knowledge/early_leaders_defs/)
Check figure: the run prints "parity with leader_edges.em_signal: 399/400" and the 5+ doubling rate 2020-25.
"""
import os, sys, warnings
from pathlib import Path
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as swv
warnings.simplefilter("ignore")
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT / "scripts")]
from signals import load, CUT, roll          # noqa: E402

EL = Path(os.environ.get("EL", "/tmp/el"))
OUT = Path(os.environ.get("OUT_DEFS", ROOT / "knowledge" / "early_leaders_defs"))
H = (126, 252, 378, 504)                     # 6 / 12 / 18 / 24 months in sessions
HMAX = H[-1]
EPISODE = 63                                 # a first flag = not on that list (with that cut) in the prior 63 sessions
ERAS = (("2003-07", 2003, 2007), ("2008-09", 2008, 2009), ("2010-17", 2010, 2017), ("2018-19", 2018, 2019),
        ("2020-21", 2020, 2021), ("2022", 2022, 2022), ("2023-26", 2023, 2026))


def first_hit(M):
    """1-based session of the first True per row; inf if none."""
    a = M.argmax(1)
    return np.where(M[np.arange(len(M)), a], a + 1.0, np.inf)


def main():
    D = load("wide"); C, uni, dv, mcap = D["C"], D["uni"], D["dv"], D["mcap"]; T, N = C.shape
    names, dates = D["names"], pd.DatetimeIndex(D["dates"])
    X = {k: np.load(EL / f"wide_{k}.npy") for k in "HLC"}
    TR = np.load(EL / "wide_TR.npy")
    # the source file has zero prices (7,800 cells): a missing bar, not a fall to zero
    C = np.where(C > 0, C, np.nan).astype(np.float32)
    X = {k: np.where(v > 0, v, np.nan).astype(np.float32) for k, v in X.items()}
    f = {k: np.load(EL / f"feat_wide/{k}.npy") for k in ("pts", "z", "RS", "vol", "off", "rsl", "rise", "peers", "liq")}
    meta = pd.read_pickle(EL / "sigmeta_wide.pkl"); codes = meta["codes"]
    mk = pd.read_pickle(EL / "mkt_wide.pkl")
    bench = np.isin(names, ["SPY", "QQQ", "IWM"])
    # ── size / liquidity / volatility inputs, known at the close ──
    hi_, lo_ = pd.DataFrame(X["H"]), pd.DataFrame(X["L"])
    adr = ((hi_ / lo_ - 1) * 100).rolling(20, min_periods=15).mean().to_numpy(np.float32)
    pc = pd.DataFrame(X["C"]).ffill(limit=5).shift(1)
    trng = np.fmax(np.fmax((hi_ - lo_).to_numpy(), (hi_ - pc).abs().to_numpy()), (lo_ - pc).abs().to_numpy())
    atr = (pd.DataFrame(trng).ewm(alpha=1 / 14, adjust=False, min_periods=14).mean().to_numpy() / C * 100).astype(np.float32)
    del hi_, lo_, pc, trng
    # ── price series with dividends ──
    Pc = (C * TR).astype(np.float32)
    hiP = (X["H"] * TR).astype(np.float32); loP = (X["L"] * TR).astype(np.float32)
    s200 = roll(C, 200, "mean"); c252 = roll(C, 252, "max", 200)
    above200 = (C > s200); newhi = (C >= c252) & np.isfinite(c252)
    RS = f["RS"]
    ok = (f["pts"] >= 0) & ~bench[None, :]
    start = dates.searchsorted(pd.Timestamp("2003-01-01"))
    ok[:start] = False
    tt, jj = np.nonzero(ok)
    order = np.lexsort((tt, jj)); tt, jj = tt[order], jj[order]      # by stock, then date
    n = len(tt); print("qualifying stock-days", n, "stocks", len(np.unique(jj)))

    keys = []
    for h in H:
        keys += [f"{m}@{h}" for m in (
            "up", "end25", "end50", "end100", "ret", "win_ret", "loss_ret", "hit50", "hit100", "hit200", "hit300", "beat_qqq",
            "beat_qqq20", "beat_typical", "ride50_25", "ride100_35", "never20under", "kept_half", "rs80_share", "ret_over_dd",
            "ret_in_atr", "above200", "newhighs", "top10pct", "top25pct", "ind_top3", "down30", "down50", "gone", "d25", "d50", "d100")]
    keys += ["rs90_63", "rs90_126", "rs90_252", "nh_63", "nh_126", "nh_252", "lead63", "big", "double_leader", "mb_run"]
    M = {k: np.full(n, np.nan, np.float32) for k in keys}

    last = np.array([np.flatnonzero(np.isfinite(X["C"][:, j]))[-1] if np.isfinite(X["C"][:, j]).any() else -1 for j in range(N)])
    qqq = Pc[:, names.index("QQQ")]
    qqq = pd.Series(qqq).ffill().to_numpy()
    lead_day = (RS >= 90) & newhi
    bounds = np.flatnonzero(np.r_[True, jj[1:] != jj[:-1], True])

    def future(a, t, pad):
        """rows t -> sessions t+1 .. t+HMAX of series a (pad beyond the panel)."""
        ext = np.concatenate([a, np.full(HMAX + 1, pad, a.dtype)])
        return swv(ext, HMAX)[t + 1]

    for b0, b1 in zip(bounds[:-1], bounds[1:]):
        j = jj[b0]; t = tt[b0:b1]; s = slice(b0, b1); L_ = last[j]
        def held(a, L_=L_):                   # flat at the last value once the stock stops trading
            v = pd.Series(a).ffill().to_numpy(np.float32).copy()
            if L_ >= 0:
                v[L_ + 1:] = v[L_]
            return v
        p = held(Pc[:, j]); e = p[t]
        up_h = held(hiP[:, j]); up_h[L_ + 1:] = p[L_]; up_h = np.where(np.isfinite(up_h), up_h, p)
        dn_l = held(loP[:, j]); dn_l[L_ + 1:] = p[L_]; dn_l = np.where(np.isfinite(dn_l), dn_l, p)
        FC = future(p, t, p[-1]) / e[:, None]; FH = future(up_h, t, p[-1]) / e[:, None]; FL = future(dn_l, t, p[-1]) / e[:, None]
        cmax = np.maximum.accumulate(FH, axis=1); cmin = np.minimum.accumulate(FL, axis=1)
        d25, d50, d100, d200, d300 = (first_hit(FH >= x) for x in (1.25, 1.5, 2.0, 3.0, 4.0))
        u25, u20, u30, u50 = (first_hit(FL <= x) for x in (0.75, 0.8, 0.7, 0.5))
        u35 = first_hit(FL <= 0.65)
        peak_dd35 = first_hit(FL <= 0.65 * np.maximum(1.0, np.concatenate([np.ones((len(t), 1)), cmax[:, :-1]], 1)))
        r90 = first_hit(future((RS[:, j] >= 90), t, False)); rs80 = np.cumsum(future((RS[:, j] >= 80), t, False), axis=1)
        a200 = np.cumsum(future(above200[:, j], t, False), axis=1); nhc = np.cumsum(future(newhi[:, j], t, False), axis=1)
        nhf = first_hit(future(newhi[:, j], t, False)); ldf = first_hit(future(lead_day[:, j], t, False))
        a0 = atr[t, j]
        for k, w in (("rs90_63", 63), ("rs90_126", 126), ("rs90_252", 252)):
            M[k][s] = np.where(t + w < T, r90 <= w, np.nan)
        for k, w in (("nh_63", 63), ("nh_126", 126), ("nh_252", 252)):
            M[k][s] = np.where(t + w < T, nhf <= w, np.nan)
        M["lead63"][s] = np.where(t + 63 < T, ldf <= 63, np.nan)
        y = t + 252 < T
        mx252 = cmax[:, 251]
        M["big"][s] = np.where(y, (ldf <= 63) & (mx252 >= 2), np.nan)
        M["double_leader"][s] = np.where(y, mx252 >= 2, np.nan)
        M["mb_run"][s] = np.where(t + HMAX < T, (d100 <= HMAX) & (d100 < peak_dd35) & (r90 <= d100), np.nan)
        for h in H:
            el = t + h < T
            r = FC[:, h - 1] - 1; mx = cmax[:, h - 1] - 1; mn = cmin[:, h - 1] - 1
            q = qqq[np.minimum(t + h, T - 1)] / qqq[t] - 1
            def put(k, v, extra=None, el=el, h=h, s=s):
                m = el if extra is None else el & extra
                M[f"{k}@{h}"][s] = np.where(m, v, np.nan)
            put("up", r > 0); put("end25", r >= .25); put("end50", r >= .5); put("end100", r >= 1)
            put("ret", r * 100); put("win_ret", r * 100, r > 0); put("loss_ret", r * 100, r <= 0)
            put("hit50", d50 <= h); put("hit100", d100 <= h); put("hit200", d200 <= h); put("hit300", d300 <= h)
            put("beat_qqq", r > q); put("beat_qqq20", r > q + .2)
            put("ride50_25", (d50 <= h) & (d50 < u25)); put("ride100_35", (d100 <= h) & (d100 < u35))
            put("never20under", u20 > h); put("kept_half", (mx > 0) & (r >= mx / 2))
            put("rs80_share", rs80[:, h - 1] / h * 100); put("above200", a200[:, h - 1] / h * 100); put("newhighs", nhc[:, h - 1])
            put("ret_over_dd", r / np.maximum(-mn, .05)); put("ret_in_atr", r * 100 / a0)
            put("down30", u30 <= h); put("down50", u50 <= h); put("gone", L_ < np.minimum(t + h, T - 1))
            put("d25", d25, d25 <= h); put("d50", d50, d50 <= h); put("d100", d100, d100 <= h)
    # ── cross-sectional reads: rank among every $1B+ member that date ──
    Pf = pd.DataFrame(Pc).ffill().to_numpy(np.float32)
    for h in H:
        fwd = np.full((T, N), np.nan, np.float32)
        fwd[:T - h] = Pf[h:] / Pf[:T - h] - 1
        fwd = np.where(uni & ~bench[None, :], fwd, np.nan)
        pct = pd.DataFrame(fwd).rank(axis=1, pct=True).to_numpy(np.float32)
        el = tt + h < T; v = pct[tt, jj]
        M[f"top10pct@{h}"][:] = np.where(el & np.isfinite(v), v > .9, np.nan)
        M[f"top25pct@{h}"][:] = np.where(el & np.isfinite(v), v > .75, np.nan)
        ind3 = np.full((T, N), np.nan, np.float32)
        for g in range(codes.max() + 1):
            js = np.flatnonzero(codes == g)
            rk = pd.DataFrame(fwd[:, js]).rank(axis=1, ascending=False).to_numpy()
            cnt = np.isfinite(fwd[:, js]).sum(1)
            ind3[:, js] = np.where((cnt[:, None] >= 8) & np.isfinite(rk), rk <= 3, np.nan)
        M[f"ind_top3@{h}"][:] = np.where(el, ind3[tt, jj], np.nan)
        # beats the median qualifying stock of the same date
        r = M[f"ret@{h}"]
        med = pd.Series(r).groupby(tt).median()
        M[f"beat_typical@{h}"][:] = np.where(np.isfinite(r), r > med.reindex(tt).to_numpy(), np.nan)
    del Pf

    # ── per-row facts ──
    R = dict(mc=mcap[tt, jj] / 1e9, dv=dv[tt, jj] / 1e6, px=D["raw"][tt, jj], adr=adr[tt, jj], atr=atr[tt, jj], z=f["z"][tt, jj],
             rs=RS[tt, jj], pts=f["pts"][tt, jj])
    checks = {"RS 70+": f["RS"][tt, jj] >= CUT["rs"], "daily volatility 2.49%+": f["vol"][tt, jj] >= CUT["vol"],
              "61%+ over 52-week low": f["off"][tt, jj] >= CUT["off"], "RS line 20%+ under high": f["rsl"][tt, jj] <= CUT["rsl"],
              "RS rise 36+": f["rise"][tt, jj] >= CUT["rise"], "3+ peers at RS 90+": f["peers"][tt, jj] >= CUT["peers"]}
    year = dates.year.to_numpy()[tt]
    washed = pd.Series(mk.uni200.to_numpy() <= .35).rolling(126, min_periods=1).max().to_numpy() > 0
    qup = (mk.qqq > mk.q200).to_numpy()
    PER = {"all": np.ones(n, bool)}
    PER |= {k: (year >= a) & (year <= b) for k, a, b in ERAS}
    PER |= {"QQQ above 200-day": qup[tt], "QQQ below 200-day": ~qup[tt], "washout in prior 126": washed[tt], "no washout": ~washed[tt]}

    # parity with the app's rule on random rows
    import leader_edges as le
    rng = np.random.default_rng(7); same = 0; samp = rng.choice(np.flatnonzero(tt > 600), 400, replace=False)
    Cn = C.astype(float)
    for i in samp:
        t, j = tt[i], jj[i]
        peers = np.flatnonzero((codes == codes[j]) & uni[t]); peers = peers[peers != j]
        x = le.em_inputs(Cn[:t + 1, j], np.zeros(t + 1), RS[:t + 1, j], Cn[:t + 1, names.index("SPY")], RS[t, peers])
        same += le.em_points(x) == R["pts"][i]
    print(f"parity with leader_edges.em_signal: {same}/400")

    # ── cuts ──
    mc, d_, ad, at, px = R["mc"], R["dv"], R["adr"], R["atr"], R["px"]
    CUTS = {"all": np.ones(n, bool)}
    for a, b, nm in ((1, 2, "$1-2B"), (2, 5, "$2-5B"), (5, 10, "$5-10B"), (10, 20, "$10-20B"), (20, 50, "$20-50B"), (50, 1e9, "$50B+")):
        CUTS[f"cap {nm}"] = (mc >= a) & (mc < b)
    CUTS["cap unknown"] = ~np.isfinite(mc)
    for x in (2, 5, 8, 10, 20):
        CUTS[f"cap floor ${x}B"] = mc >= x
    for a, b, nm in ((20, 50, "$20-50M"), (50, 100, "$50-100M"), (100, 500, "$100-500M"), (500, 1000, "$500M-1B"), (1000, 1e12, "$1B+")):
        CUTS[f"dvol {nm}"] = (d_ >= a) & (d_ < b)
    for x, nm in ((50, "$50M"), (100, "$100M"), (500, "$500M"), (1000, "$1B")):
        CUTS[f"dvol floor {nm}"] = d_ >= x
    for x in (10, 20):
        CUTS[f"price floor ${x}"] = px >= x
    for lab, v in (("ADR", ad), ("ATR", at)):
        for x in (3, 3.5, 4):
            CUTS[f"{lab} floor {x}%"] = v >= x
        for y in (7, 8.5, 10):
            CUTS[f"{lab} ceiling {y}%"] = v <= y
        for x in (3, 3.5, 4):
            for y in (7, 8.5, 10):
                CUTS[f"{lab} {x}-{y}%"] = (v >= x) & (v <= y)
    for x in (2, 5, 8, 10, 20):
        for y, nm in ((50, "$50M"), (100, "$100M"), (500, "$500M"), (1000, "$1B")):
            CUTS[f"cap ${x}B+ x dvol {nm}+"] = (mc >= x) & (d_ >= y)

    def top_n(mask, score, k=5):
        ix = np.flatnonzero(mask); o = ix[np.lexsort((-score[ix], tt[ix]))]
        first = np.flatnonzero(np.r_[True, tt[o][1:] != tt[o][:-1]])
        rank = np.arange(len(o)) - np.repeat(first, np.diff(np.r_[first, len(o)]))
        out = np.zeros(n, bool); out[o[rank < k]] = True
        return out

    def lists(cm):
        return {"6 of 6": cm & (R["pts"] == 6), "5 or 6": cm & (R["pts"] >= 5), "exactly 4": cm & (R["pts"] == 4),
                "top 5 a night (5+ by tiebreak)": top_n(cm & (R["pts"] >= 5), R["z"]),
                "top 5 a night by RS, no checklist": top_n(cm, R["rs"]), "RS 70-89, no checklist": cm & (R["rs"] >= 70)}

    def episodes(mask):
        ix = np.flatnonzero(mask)
        new = np.r_[True, (jj[ix][1:] != jj[ix][:-1]) | (tt[ix][1:] - tt[ix][:-1] > EPISODE)]
        return ix[new]

    weekly = (tt % 5) == 0
    Mm = np.stack([M[k] for k in keys], 1); fin = np.isfinite(Mm); M0 = np.where(fin, Mm, 0)
    rows = []

    def date_base(cm):
        """per date: the mean of every metric over all qualifying stocks passing the cut."""
        ix = np.flatnonzero(cm)
        S = np.zeros((T, len(keys))); K = np.zeros((T, len(keys)))
        for c in range(len(keys)):
            S[:, c] = np.bincount(tt[ix], M0[ix, c], T); K[:, c] = np.bincount(tt[ix], fin[ix, c], T)
        return np.where(K > 0, S / np.maximum(K, 1), np.nan)

    sliced = lambda c: c == "all" or c.startswith(("cap floor", "dvol floor", "ADR floor", "ADR ceiling"))
    for cn, cm in CUTS.items():
        B = date_base(cm)
        for ln, lm in lists(cm).items():
            for count, sel in (("first flag", episodes(lm)), ("weekly", np.flatnonzero(lm & weekly))):
                if count == "weekly" and not (cn == "all"):
                    continue
                for pn, pm in PER.items():
                    if pn != "all" and not (sliced(cn) and count == "first flag"):
                        continue
                    s = sel[pm[sel]]
                    if not len(s):
                        continue
                    V, F = Mm[s], fin[s]; Bs = B[tt[s]]
                    cnt = F.sum(0); val = np.where(cnt > 0, M0[s].sum(0) / np.maximum(cnt, 1), np.nan)
                    base = np.array([np.nanmean(Bs[F[:, c], c]) if cnt[c] else np.nan for c in range(len(keys))])
                    for c, k in enumerate(keys):
                        if not cnt[c]:
                            continue
                        m_, _, h_ = k.partition("@")
                        rec = dict(cut=cn, list=ln, count=count, period=pn, metric=m_, h=int(h_ or 0), n=int(cnt[c]),
                                   stocks=len(np.unique(jj[s][F[:, c]])), value=val[c], same_date_all=base[c])
                        if m_ in ("ret", "d25", "d50", "d100", "win_ret", "loss_ret", "ret_in_atr"):
                            rec["median"] = float(np.median(V[F[:, c], c]))
                        rows.append(rec)
        print("cut done:", cn, flush=True)
    A = pd.DataFrame(rows)
    frac = ~A.metric.isin(["ret", "win_ret", "loss_ret", "rs80_share", "ret_over_dd", "ret_in_atr", "above200", "newhighs", "d25", "d50", "d100"])
    A.loc[frac, ["value", "same_date_all"]] *= 100
    OUT.mkdir(parents=True, exist_ok=True)
    A.to_pickle(EL / "defs_all.pkl")
    num = ["value", "same_date_all", "median"]; A[num] = A[num].round(2)
    A[(A.period == "all")].to_csv(OUT / "cuts.csv.gz", index=False)
    A[(A.period != "all")].to_csv(OUT / "periods.csv.gz", index=False)

    # ── by year, no cut ──
    yr = []
    B = date_base(CUTS["all"])
    for ln, lm in lists(CUTS["all"]).items():
        sel = episodes(lm)
        for y_ in range(2003, 2027):
            s = sel[year[sel] == y_]
            for c, k in enumerate(keys):
                F = fin[s, c]
                if F.sum():
                    yr.append(dict(list=ln, year=y_, metric=k, n=int(F.sum()), value=Mm[s, c][F].mean(), same_date_all=np.nanmean(B[tt[s]][F, c])))
    pd.DataFrame(yr).round(4).to_csv(OUT / "years.csv.gz", index=False)

    # ── which check helps (no cut, weekly rows, pass minus fail among qualifying stocks of the same date) ──
    ck = []
    wk = np.flatnonzero(weekly)
    for name, p_ in checks.items():
        for pn, pm in (("all", PER["all"]), ("2003-17", year <= 2017), ("2018-26", year >= 2018)):
            w = wk[pm[wk]]; a_, b_ = w[p_[w]], w[~p_[w]]
            for c, k in enumerate(keys):
                va = pd.Series(Mm[a_, c]).groupby(tt[a_]).mean(); vb = pd.Series(Mm[b_, c]).groupby(tt[b_]).mean()
                d = pd.concat([va, vb], axis=1).dropna()
                if len(d):
                    sc = 1 if k.partition("@")[0] in ("ret", "win_ret", "loss_ret", "rs80_share", "ret_over_dd", "ret_in_atr", "above200", "newhighs", "d25", "d50", "d100") else 100
                    ck.append(dict(check=name, period=pn, metric=k, dates=len(d), passed=d.iloc[:, 0].mean() * sc, failed=d.iloc[:, 1].mean() * sc))
    pd.DataFrame(ck).round(3).to_csv(OUT / "checks.csv", index=False)

    # ── each year's 50 best stocks: how many were flagged, and how much was still ahead ──
    Pf = pd.DataFrame(Pc).ffill().to_numpy(np.float64)
    win = []
    wcuts = [c for c in CUTS if c == "all" or c.startswith(("cap floor", "dvol floor", "ADR floor", "ADR ceiling"))]
    for y_ in range(2003, 2027):
        iy = np.flatnonzero(dates.year == y_); a, b = iy[0], iy[-1]
        mem = np.flatnonzero(uni[a] & ~bench)
        gain = Pf[b, mem] / Pf[a, mem] - 1
        top = mem[np.argsort(-np.nan_to_num(gain, nan=-9))[:50]]
        for cn in wcuts:
            for ln, lm in lists(CUTS[cn]).items():
                s = np.flatnonzero(lm & (tt >= a - 63) & (tt <= b) & np.isin(jj, top))
                got = pd.DataFrame(dict(j=jj[s], t=tt[s])).groupby("j").t.min()
                left = [(Pf[b, j] - Pf[t, j]) / (Pf[b, j] - Pf[a, j]) * 100 for j, t in got.items() if Pf[b, j] > Pf[a, j]]
                win.append(dict(year=y_, cut=cn, list=ln, caught=len(got), of=len(top), gain_still_ahead=np.median(left) if left else np.nan))
    pd.DataFrame(win).round(1).to_csv(OUT / "winners_caught.csv.gz", index=False)

    # ── hold every first flag equally for h sessions (bought next session's close, 15 bp a side) ──
    ret = np.zeros((T, N), np.float32); ret[1:] = np.nan_to_num(Pf[1:] / Pf[:-1] - 1)
    qr = np.r_[0, qqq[1:] / qqq[:-1] - 1]
    # days after a close under $1 count as zero (still in the equal weight): penny bounces after a bankruptcy aren't takeable (ours)
    ret[1:][D["raw"][:-1] < 1] = 0
    port = []
    def stats(daily, a):
        eq = np.cumprod(1 + daily[a:]); yrs = len(eq) / 252
        return (eq[-1] ** (1 / yrs) - 1) * 100, (eq / np.maximum.accumulate(eq) - 1).min() * 100

    half = dates.searchsorted(pd.Timestamp("2018-01-01"))

    def halves(daily):
        return dict(cagr_2003_17=stats(daily[:half], start)[0], cagr_2018_26=stats(daily, half)[0])
    for cn in wcuts:
        L = lists(CUTS[cn]); L["every qualifying stock"] = CUTS[cn]
        for ln, lm in L.items():
            ev = episodes(lm)
            for h in H[:3]:
                d = np.zeros((T + h + 3, N), np.int16)
                np.add.at(d, (tt[ev] + 2, jj[ev]), 1); np.add.at(d, (tt[ev] + 2 + h, jj[ev]), -1)
                held = np.cumsum(d[:T], axis=0, dtype=np.int16) > 0
                held &= np.arange(T)[:, None] <= last[None, :]
                k = held.sum(1); day = np.where(k > 0, (ret * held).sum(1) / np.maximum(k, 1), 0.0)
                newin = held & ~np.roll(held, 1, 0)
                day = day - np.where(k > 0, newin.sum(1) / np.maximum(k, 1), 0) * .003
                c_, dd_ = stats(day, start)
                port.append(dict(cut=cn, list=ln, hold=h, cagr=c_, worst_fall=dd_, names_held=float(np.median(k[start:])), **halves(day)))
        print("portfolio done:", cn, flush=True)
    c_, dd_ = stats(qr, start); port.append(dict(cut="QQQ", list="QQQ", hold=0, cagr=c_, worst_fall=dd_, names_held=1, **halves(qr)))
    pd.DataFrame(port).round(2).to_csv(OUT / "portfolio.csv", index=False)

    a = A[(A.cut == "all") & (A["count"] == "first flag") & (A["list"] == "5 or 6") & (A.period == "all")]
    print(a[a.h.isin([0, 378])][["metric", "h", "n", "value", "same_date_all"]].to_string(index=False))
    sel = episodes(lists(CUTS["all"])["5 or 6"]); s = sel[(year[sel] >= 2020) & (year[sel] <= 2025)]
    print("5+ first flags 2020-25 doubled (max high) within a year %:", round(float(np.nanmean(M["double_leader"][s])) * 100, 1))


if __name__ == "__main__":
    main()
