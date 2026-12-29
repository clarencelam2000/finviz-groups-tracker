#!/usr/bin/env python3
"""narrow_net/r3_features.py — NARROW-NET round 3 (2026-12-29): the edges rounds 1-2 tested lightly, added to every dated trade.
His ask: "Identify what factors and aspects and edges we were light in, such as market conditions ... Work from top level quality swing
trader type reasoning". Every definition below is ours (champion-style reads: trend template, base, volume, group, market health, the
setup's own recent record), not his words. Read at the decision bar (prior close for intraday fills, the entry close for close-bought
entries, rule 21). Market features are one value per day.
Rerun:  PANEL=/path/panel EARN=/path/quarters.parquet python3 -I scripts/narrow_net/r3_features.py /p/dated_trades.parquet /p/r3_trades.parquet
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dated_lists as dl  # noqa: E402  (builds the panel arrays at import)

T, N, Cf, H, L, O, Vz, PC, ATR = dl.T, dl.N, dl.Cf, dl.H, dl.L, dl.O, dl.Vz, dl.PC, dl.ATR
roll, ema, UNI, RS, RK, iQ, iS = dl.roll, dl.ema, dl.UNI, dl.RS, dl.RK, dl.iQ, dl.iS
names = dl.names
log = dl.log


def lag(X, n):
    Y = np.full_like(X, np.nan)
    Y[n:] = X[:-n]
    return Y


def since(cond: np.ndarray) -> np.ndarray:
    """sessions since cond was last true (per column)."""
    t = np.arange(cond.shape[0], dtype=np.float32)[:, None]
    last = pd.DataFrame(np.where(cond, t, np.nan)).ffill().to_numpy(np.float32)
    return t - last


def main(src: str, out: str) -> None:
    X = pd.read_parquet(src)
    d = np.where(X.intraday, X.j - 1, X.j).astype(int)
    c = X.c.to_numpy()
    F = {}
    g = lambda A: A[d, c]  # noqa: E731
    a = g(ATR)
    up = Cf > PC
    dn = Cf < PC
    # --- trend template (Minervini-style; our thresholds) ---
    S50, S200 = dl.S50, dl.S200
    S150 = roll(Cf, 150, "mean", 120)
    LC252 = roll(Cf, 252, "min", 200)
    HC252 = dl.HC252
    S200_20 = lag(S200, 21)
    tt = [(Cf > S150), (Cf > S200), (S150 > S200), (S200 > S200_20), (S50 > S150), (S50 > S200), (Cf > S50),
          (Cf >= 1.3 * LC252), (Cf >= 0.75 * HC252), (RS >= 70)]
    F["tt_count"] = sum(g(z).astype(float) for z in tt)
    F["s200_slope20"] = (g(S200) / g(S200_20) - 1) * 100
    F["s200_up_days"] = g(dl.roll(((S200 > lag(S200, 1))).astype(np.float32), 120, "sum", 60))
    F["above_low252"] = (g(Cf) / g(LC252) - 1) * 100
    F["off_hi756"] = (g(Cf) / g(roll(Cf, 756, "max", 300)) - 1) * 100
    F["ret252"] = (g(Cf) / g(lag(Cf, 252)) - 1) * 100
    del S150, LC252, S200_20, tt
    log("trend")
    # --- base ---
    F["base_len"] = g(since(Cf >= 0.999 * HC252))
    H65, L65 = roll(Cf, 65, "max", 40), roll(L, 65, "min", 40)
    F["base_depth65"] = (1 - g(L65) / g(H65)) * 100
    H10, L10 = roll(H, 10, "max", 8), roll(L, 10, "min", 8)
    H40, L40 = dl.H40, dl.L40
    F["contract10_40"] = (g(H10) - g(L10)) / (g(H40) - g(L40))
    H5, L5 = roll(H, 5, "max", 4), roll(L, 5, "min", 4)
    H20, L20 = dl.H20, roll(L, 20, "min", 15)
    F["contract5_20"] = (g(H5) - g(L5)) / (g(H20) - g(L20))
    F["tight_close5"] = g(roll(Cf, 5, "std", 5)) / a
    F["w_tight3"] = (np.fmax(np.fmax(g(Cf), Cf[d - 5, c]), Cf[d - 10, c]) - np.fmin(np.fmin(g(Cf), Cf[d - 5, c]), Cf[d - 10, c])) / g(Cf) * 100
    del H65, L65, H10, L10, H5, L5, L20
    sup = (L <= S50 + 0.5 * ATR) & (Cf > S50)
    F["s50_tests60"] = g(roll(sup.astype(np.float32), 60, "sum", 40))
    del sup
    log("base")
    # --- volume ---
    V50 = dl.V50
    vu = roll(np.where(up, Vz, 0).astype(np.float32), 50, "sum", 30)
    vd = roll(np.where(dn, Vz, 0).astype(np.float32), 50, "sum", 30)
    F["updn_vol50"] = g(vu) / np.where(g(vd) > 0, g(vd), np.nan)
    del vu, vd
    hv = Vz > V50
    F["acc25"] = g(roll((up & hv).astype(np.float32), 25, "sum", 20))
    F["dist25"] = g(roll((dn & hv).astype(np.float32), 25, "sum", 20))
    F["acc_net25"] = F["acc25"] - F["dist25"]
    dvmax = roll(np.where(dn, Vz, 0).astype(np.float32), 10, "max", 8)
    F["pocket_pivot"] = (g(up) & (g(Vz) > lag(dvmax, 1)[d, c])).astype(float)
    del dvmax, hv
    F["vol_ratio_prev"] = Vz[d - 1, c] / V50[d - 1, c]
    log("volume")
    # --- price action ---
    F["inside_day"] = ((H[d, c] < H[d - 1, c]) & (L[d, c] > L[d - 1, c])).astype(float)
    rng = H - L
    F["nr7"] = (g(rng) <= g(roll(rng, 7, "min", 7))).astype(float)
    del rng
    gu = O > lag(H, 1)
    F["gapups20"] = g(roll(gu.astype(np.float32), 20, "sum", 15))
    del gu
    mv = (Cf - PC) / ATR
    F["max_day_atr63"] = g(roll(mv, 63, "max", 40))
    F["min_day_atr63"] = g(roll(mv, 63, "min", 40))
    del mv
    F["c_gt_c5"] = (g(Cf) > Cf[d - 5, c]).astype(float)
    F["up_share20"] = g(roll(up.astype(np.float32), 20, "mean", 15))
    F["price_log"] = np.log10(g(dl.RAWf))
    first = np.argmax(np.isfinite(Cf), axis=0)
    F["age"] = (d - first[c]).astype(float)
    F.update(dow=X.date.dt.dayofweek.astype(float).to_numpy(), month=X.date.dt.month.astype(float).to_numpy())
    dom = X.date.dt.day.to_numpy()
    F["opex_week"] = ((dom >= 15) & (dom <= 21)).astype(float)
    log("action")
    # --- RS and leadership ---
    F["rs_new_hi126"] = (g(RS) >= g(dl.RSmax126)).astype(float)
    rl = dl.ADJ / dl.ADJ[:, [iS]]
    F["rsl_slope20"] = (g(rl) / rl[d - 20, c] - 1) * 100
    F["rsl_slope63"] = (g(rl) / rl[d - 63, c] - 1) * 100
    del rl
    t30 = (RK <= 30).astype(np.float32)
    F["t30_days20"] = g(roll(t30, 20, "sum", 10))
    F["t30_days63"] = g(roll(t30, 63, "sum", 30))
    F["rk_chg5"] = RK[d - 5, c] - g(RK)
    m40 = Cf / roll(Cf, 40, "mean", 30)
    m40 = np.where(UNI, m40, np.nan)
    F["m40_pct"] = g(pd.DataFrame(m40).rank(axis=1, pct=True).to_numpy(np.float32))
    del m40
    dvp = np.where(UNI, dl.DV20, np.nan)
    F["dv_pct"] = g(pd.DataFrame(dvp).rank(axis=1, pct=True).to_numpy(np.float32))
    del dvp
    atp = np.where(UNI, ATR / Cf, np.nan)
    F["adr_pct_rank"] = g(pd.DataFrame(atp).rank(axis=1, pct=True).to_numpy(np.float32))
    del atp
    log("rs")
    # --- group / industry ---
    ind = pd.Series(dl.meta["industry"]).fillna("?")
    codes, labels = pd.factorize(ind)
    s200x = np.where(UNI, Cf / S200 - 1, np.nan)
    r63 = np.where(UNI, Cf / lag(Cf, 63) - 1, np.nan)
    a50 = np.where(UNI, (Cf > S50).astype(np.float32), np.nan)
    G = len(labels)
    gt, gr, gb, gn = (np.full((T, G), np.nan, np.float32) for _ in range(4))
    for gi in range(G):
        js = np.where(codes == gi)[0]
        if len(js) < 4:
            continue
        cnt = np.isfinite(s200x[:, js]).sum(1)
        ok = cnt >= 4
        with np.errstate(all="ignore"):
            gt[:, gi] = np.where(ok, np.nanmedian(s200x[:, js], 1), np.nan)
            gr[:, gi] = np.where(ok, np.nanmedian(r63[:, js], 1), np.nan)
            gb[:, gi] = np.where(ok, np.nanmean(a50[:, js], 1), np.nan)
        gn[:, gi] = cnt
    gtr = pd.DataFrame(gt).rank(axis=1, pct=True).to_numpy(np.float32)
    grr = pd.DataFrame(gr).rank(axis=1, pct=True).to_numpy(np.float32)
    cc = codes[c]
    F["ind_trend_pct"], F["ind_ret63_pct"] = gtr[d, cc], grr[d, cc]
    F["ind_br50"], F["ind_n"] = gb[d, cc] * 100, gn[d, cc]
    F["ind_ret63"] = gr[d, cc] * 100
    sc = np.where(UNI, dl.SCORE, np.nan)
    rank_in = np.full(len(X), np.nan)
    byg = {gi: np.where(codes == gi)[0] for gi in range(G)}
    for i in range(len(X)):
        js = byg[cc[i]]
        v = sc[d[i], js]
        me = dl.SCORE[d[i], c[i]]
        rank_in[i] = 1 + np.nansum(v > me)
    F["ind_rs_rank"] = rank_in
    del s200x, r63, a50, sc
    log("group")
    # --- market (one value a day) ---
    qc, qv = Cf[:, iQ], Vz[:, iQ]
    qs50, qs200, qe21 = S50[:, iQ], S200[:, iQ], dl.E21[:, iQ]
    M = {}
    M["q_gt200"], M["q_gt50"], M["q_gt21"] = (qc > qs200).astype(float), (qc > qs50).astype(float), (qc > qe21).astype(float)
    M["q_50gt200"] = (qs50 > qs200).astype(float)
    M["q_s200_slope20"] = (qs200 / lag(qs200[:, None], 21)[:, 0] - 1) * 100
    M["q_s50_slope10"] = (qs50 / lag(qs50[:, None], 10)[:, 0] - 1) * 100
    M["q_dd252"] = (qc / pd.Series(qc).rolling(252, min_periods=100).max().to_numpy() - 1) * 100
    qa = ATR[:, iQ] / qc * 100
    M["q_atrp"] = qa
    M["q_atrp_pct252"] = pd.Series(qa).rolling(252, min_periods=100).rank(pct=True).to_numpy()
    qr = np.r_[np.nan, np.diff(np.log(qc))]
    M["q_vol20_100"] = pd.Series(qr).rolling(20).std().to_numpy() / pd.Series(qr).rolling(100).std().to_numpy()
    M["q_ret63"] = (qc / np.r_[np.full(63, np.nan), qc[:-63]] - 1) * 100
    M["q_ret10"] = (qc / np.r_[np.full(10, np.nan), qc[:-10]] - 1) * 100
    ddq = (qr <= np.log(0.998)) & (qv > np.r_[np.nan, qv[:-1]])
    M["q_dist25"] = pd.Series(ddq.astype(float)).rolling(25, min_periods=20).sum().to_numpy()
    # follow-through day state (ours): a close at a 50-session low puts QQQ in a correction (off) and marks the rally low; the rally starts
    # on the next up day; an FTD is day 4-15 of the rally, QQQ up 1.25%+ on more volume than the day before, rally low not undercut;
    # it stays on until the next close at a 50-session low; a new 50-session closing high also turns it on
    on = np.zeros(T)
    since_ftd = np.full(T, np.nan)
    low50 = pd.Series(qc).rolling(50, min_periods=30).min().to_numpy()
    high50 = pd.Series(qc).rolling(50, min_periods=30).max().to_numpy()
    state, rlow, rday, ftd_t = 0, np.nan, -1, -1
    for t in range(1, T):
        if not np.isfinite(qc[t]):
            continue
        if np.isfinite(low50[t]) and qc[t] <= low50[t]:
            state, rlow, rday = 0, qc[t], -1
        elif state == 0 and rday < 0 and np.isfinite(rlow) and qc[t] > qc[t - 1]:
            rday = t
        if state == 0 and rday > 0 and qc[t] < rlow:
            rday = -1
        if state == 0 and rday > 0 and 3 <= t - rday <= 14 and qr[t] >= np.log(1.0125) and qv[t] > qv[t - 1]:
            state, ftd_t = 1, t
        if state == 0 and np.isfinite(high50[t]) and qc[t] >= high50[t]:   # a quiet rally with no FTD: on at a new 50-session closing high
            state, ftd_t = 1, t
        on[t] = state
        since_ftd[t] = t - ftd_t if (ftd_t >= 0 and state == 1) else np.nan
    M["ftd_on"], M["since_ftd"] = on, since_ftd
    mem = UNI & np.isfinite(S200)
    n_ = np.fmax(mem.sum(1), 1)
    M["br21"] = ((Cf > dl.E21) & mem).sum(1) / n_ * 100
    M["br200"] = ((Cf > S200) & mem).sum(1) / n_ * 100
    M["br200_chg20"] = M["br200"] - np.r_[np.full(20, np.nan), M["br200"][:-20]]
    M["br200_min126"] = pd.Series(M["br200"]).rolling(126, min_periods=60).min().to_numpy()
    LC = roll(Cf, 252, "min", 200)
    nh = ((Cf >= 0.999 * HC252) & mem).sum(1)
    nl = ((Cf <= 1.001 * LC) & mem).sum(1)
    del LC
    M["nhnl"] = (nh - nl) / n_ * 100
    M["nhnl10"] = pd.Series(M["nhnl"]).rolling(10, min_periods=5).mean().to_numpy()
    adv = ((Cf > PC) & UNI).sum(1) - ((Cf < PC) & UNI).sum(1)
    M["ad20"] = pd.Series(adv / np.fmax(UNI.sum(1), 1) * 100).rolling(20, min_periods=15).sum().to_numpy()
    r1 = np.clip(np.where(UNI, Cf / PC - 1, np.nan), -0.5, 1.0)
    capw = np.where(UNI & np.isfinite(dl.MCAP), lag(dl.MCAP, 1), np.nan)
    cw = np.nansum(r1 * capw, 1) / np.nansum(np.where(np.isfinite(r1), capw, np.nan), 1)
    ew = np.nanmean(r1, 1)
    M["mega_lead126"] = pd.Series(np.log1p(cw) - np.log1p(ew)).rolling(126, min_periods=100).sum().to_numpy() * 100
    M["mega_lead21"] = pd.Series(np.log1p(cw) - np.log1p(ew)).rolling(21, min_periods=15).sum().to_numpy() * 100
    iI = names.index("IWM")
    ic, sc_ = Cf[:, iI], Cf[:, iS]
    M["iwm_spy20"] = ((ic / np.r_[np.full(20, np.nan), ic[:-20]]) / (sc_ / np.r_[np.full(20, np.nan), sc_[:-20]]) - 1) * 100
    M["uni_med_ret20"] = np.nanmedian(np.where(UNI, Cf / lag(Cf, 20) - 1, np.nan), 1) * 100
    del r1, capw
    top = RK <= 30
    M["t30_gt21"] = (top & (Cf > dl.E21)).sum(1) / np.fmax(top.sum(1), 1) * 100
    M["t30_med_ext21"] = np.nanmedian(np.where(top, (Cf - dl.E21) / ATR, np.nan), 1)
    M["t30_med_ret5"] = np.nanmedian(np.where(top, (Cf / lag(Cf, 5) - 1) * 100, np.nan), 1)
    M["t30_newhi20"] = (top & (H >= H20)).sum(1).astype(float)
    M["t30_med_corr"] = np.nan  # filled below from trades' corr60 per day is not market-wide; skip
    del M["t30_med_corr"]
    log("market")
    # the setup's own recent record (known at the decision bar): Top 30 breaks + undercuts at $1B+
    B = X[X.kind.isin(["pdh", "uar"])][["j", "c", "fill", "stop", "R", "hold", "intraday"]].copy()
    ex = (B.j + B.hold).to_numpy().astype(int)
    closed_sum = np.bincount(np.clip(ex, 0, T - 1), B.R.to_numpy(), T)
    closed_n = np.bincount(np.clip(ex, 0, T - 1), None, T)
    cs, cn = np.cumsum(closed_sum), np.cumsum(closed_n)
    def win(v, t, w):
        lo = np.clip(t - w - 1, 0, T - 1)
        return v[np.clip(t - 1, 0, T - 1)] - v[lo]
    tt_ = np.arange(T)
    M["rec_closedR20"] = win(cs, tt_, 20) / np.fmax(win(cn, tt_, 20), 1)
    M["rec_closed_n20"] = win(cn, tt_, 20).astype(float)
    M["rec_closedR60"] = win(cs, tt_, 60) / np.fmax(win(cn, tt_, 60), 1)
    # open trades entered in the last 10 sessions: R at the close t (stopped ones at their stop)
    openR = np.zeros(T)
    openN = np.zeros(T)
    openW = np.zeros(T)
    jj, ccol, fl, stp, hh = B.j.to_numpy(), B.c.to_numpy(), B.fill.to_numpy(), B.stop.to_numpy(), B.hold.to_numpy()
    risk = fl - stp
    for k in range(1, 11):
        t = jj + k
        ok = t < T
        live = k < hh
        px = np.where(live, Cf[np.clip(t, 0, T - 1), ccol], np.nan)
        rr = np.where(live, (px - fl) / risk, B.R.to_numpy())
        rr = np.where(ok & np.isfinite(rr), rr, np.nan)
        m = np.isfinite(rr)
        np.add.at(openR, t[m], rr[m])
        np.add.at(openN, t[m], 1)
        np.add.at(openW, t[m], (rr[m] > 0).astype(float))
    M["rec_openR10"] = openR / np.fmax(openN, 1)
    M["rec_openW10"] = openW / np.fmax(openN, 1) * 100
    M["rec_open_n10"] = openN
    ntr = np.bincount(jj, None, T)
    M["trig_n_dec"] = ntr.astype(float)                     # triggers on the decision bar (the prior day for a break)
    M["trig_n5"] = pd.Series(ntr.astype(float)).rolling(5).mean().to_numpy()
    for k, v in M.items():
        F["m_" + k] = np.asarray(v, float)[d]
    log("record")
    # same-industry triggers the prior session (known before a break's fill)
    pdays = pd.Series(dl.dates)
    prevd = dict(zip(pdays.iloc[1:].values, pdays.iloc[:-1].values))
    cnt = X[X.kind.isin(["pdh", "uar"])].groupby(["date", "industry"]).size()
    F["n_ind_prev"] = np.array([cnt.get((prevd.get(dt), ind_), 0) for dt, ind_ in zip(X.date.values, X.industry.values)], float)
    # this stock's own earlier triggers in the last 40 sessions (first pullback vs late ones)
    X2 = X[["sym", "kind", "j"]].copy()
    X2["i"] = np.arange(len(X))
    prior = np.zeros(len(X))
    for (s, k), gq in X2.groupby(["sym", "kind"]):
        js = np.sort(gq.j.to_numpy())
        lo = np.searchsorted(js, gq.j.to_numpy() - 40, "left")
        me = np.searchsorted(js, gq.j.to_numpy(), "left")
        prior[gq.i.to_numpy()] = me - lo
    F["own_trig40"] = prior
    log("own")
    # earnings fundamentals as known on the decision date (avail_date), survivors with rows only
    q = pd.read_parquet(dl.EARN)
    cols = ["fd_eps_g0", "fd_eps_g1", "fd_acc1", "fd_acc_n", "fd_g01_ge25", "fd_turn", "fd_loss", "fd_ttm_g", "fd_sur0", "fd_sur_avg4",
            "fd_beat_n", "fd_est_g", "fe_react", "fe_react_xs", "fe_gap", "fe_react_vol", "fe_react_avg4"]
    q = q.dropna(subset=["avail_date"])[["ticker", "avail_date"] + cols].copy()
    ad = pd.to_datetime(q.avail_date)
    if ad.dt.tz is not None:
        ad = ad.dt.tz_localize(None)
    q["avail_date"] = ad.dt.normalize().astype("datetime64[ns]")
    left = pd.DataFrame({"sym": X.sym.values, "dd": pd.DatetimeIndex(dl.dates[d]).astype("datetime64[ns]"), "i": np.arange(len(X))}).sort_values("dd")
    q = q.rename(columns={"ticker": "sym"}).sort_values("avail_date")
    mm = pd.merge_asof(left, q, left_on="dd", right_on="avail_date", by="sym", direction="backward", tolerance=pd.Timedelta(days=200))
    mm = mm.sort_values("i")
    for k in cols:
        F["f_" + k] = mm[k].to_numpy(float)
    out_df = pd.concat([X.reset_index(drop=True), pd.DataFrame(F)], axis=1)
    out_df.to_parquet(out, index=False)
    log("done", out_df.shape)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
