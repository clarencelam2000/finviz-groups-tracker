#!/usr/bin/env python3
"""narrow_net/r4_features.py — NARROW-NET round 4 (2026-12-30): more entry reads on stocks as they were, added to round 3's table.
His ask: "go wide, test many things, think big". Every definition here is ours. Read at the decision bar (prior close for intraday fills,
the entry close for close-bought entries, rule 21); market reads are one value a day.
Groups: listing age (the panel's first bar is the listing date for names listed after 2001; earlier names are "old"), big-volume gaps
(a price-only stand-in for earnings gaps that covers delisted names), leadership while the market dipped, pivot and contraction, the
undercut's own depth, the stock's last closed trade, Top 30 rotation, sector breadth, more market-zone versions, and a survivor flag
(still trading at the panel's end) for the today's-names check.
Rerun:  PANEL=/path/panel EARN=/path/quarters.parquet python3 -I scripts/narrow_net/r4_features.py /p/r3_trades.parquet /p/r4_trades.parquet
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dated_lists as dl  # noqa: E402

T, N, Cf, H, L, O, Vz, PC, ATR = dl.T, dl.N, dl.Cf, dl.H, dl.L, dl.O, dl.Vz, dl.PC, dl.ATR
roll, UNI, RK, iQ = dl.roll, dl.UNI, dl.RK, dl.iQ
log = dl.log


def lag(X, n):
    Y = np.full_like(X, np.nan)
    Y[n:] = X[:-n]
    return Y


def main(src: str, out: str) -> None:
    X = pd.read_parquet(src)
    d = np.where(X.intraday, X.j - 1, X.j).astype(int)
    c = X.c.to_numpy()
    g = lambda A: A[d, c]  # noqa: E731
    a = g(ATR)
    F = {}
    fin = np.isfinite(Cf)
    first = np.argmax(fin, axis=0)
    last = T - 1 - np.argmax(fin[::-1], axis=0)
    F["alive_end"] = (last[c] >= T - 3).astype(float)
    listed = first[c] > 0
    F["listed_age"] = np.where(listed, d - first[c], 99999).astype(float)       # sessions since listing; 99999 = listed before 2001
    F["listed_post01"] = listed.astype(float)
    log("listing")
    # big-volume gaps (stand-in for earnings gaps; ours): gap of 1+ ATR on 2x+ the 50-day volume
    gap = (O - PC) / lag(ATR, 1)
    vr = Vz / lag(dl.V50, 1)
    big = (gap >= 1.0) & (vr >= 2.0)
    bigdn = (gap <= -1.0) & (vr >= 2.0)
    tt = np.arange(T, dtype=np.float32)[:, None]
    lastbig = pd.DataFrame(np.where(big, tt, np.nan)).ffill().to_numpy(np.float32)
    F["since_biggap"] = g(tt - lastbig)
    F["biggap_n126"] = g(roll(big.astype(np.float32), 126, "sum", 60))
    F["bigdn_n126"] = g(roll(bigdn.astype(np.float32), 126, "sum", 60))
    gsz = np.where(big, gap, np.nan)
    F["biggap_size"] = g(pd.DataFrame(gsz).ffill().to_numpy(np.float32))
    # held the gap: lowest low since the last big gap still above that gap day's low
    lowgap = pd.DataFrame(np.where(big, L, np.nan)).ffill().to_numpy(np.float32)
    F["biggap_held"] = np.where(np.isfinite(F["since_biggap"]) & (F["since_biggap"] <= 63),
                                (g(roll(L, 10, "min", 5)) > g(lowgap)).astype(float), np.nan)
    del gap, vr, big, bigdn, lastbig, gsz, lowgap
    log("gaps")
    # leadership while the market dipped (ours)
    qr = np.r_[np.nan, Cf[1:, iQ] / Cf[:-1, iQ] - 1]
    sr = Cf / PC - 1
    qdn = (qr <= -0.005)[:, None]
    qup = (qr >= 0.005)[:, None]
    dn_s = roll(np.where(qdn, sr, 0).astype(np.float32), 63, "sum", 40)
    dn_n = roll(np.repeat(qdn.astype(np.float32), N, 1), 63, "sum", 40)
    dn_q = pd.Series(np.where(qdn[:, 0], qr, 0)).rolling(63, min_periods=40).sum().to_numpy()
    F["dn_capture63"] = (g(dn_s) / g(dn_n) - dn_q[d] / g(dn_n)) * 100
    up_s = roll(np.where(qup, sr, 0).astype(np.float32), 63, "sum", 40)
    up_n = roll(np.repeat(qup.astype(np.float32), N, 1), 63, "sum", 40)
    up_q = pd.Series(np.where(qup[:, 0], qr, 0)).rolling(63, min_periods=40).sum().to_numpy()
    F["up_capture63"] = (g(up_s) / g(up_n) - up_q[d] / g(up_n)) * 100
    del dn_s, dn_n, up_s, up_n, sr
    qc = Cf[:, iQ]
    qlow_t = pd.Series(qc).rolling(63, min_periods=40).apply(lambda w: len(w) - 1 - np.nanargmin(w), raw=True).to_numpy()  # sessions back
    tq = (np.arange(T) - qlow_t)
    tq = np.where(np.isfinite(tq), tq, 0).astype(int)
    hc = dl.HC252
    F["off_hi_at_qlow"] = (Cf[tq[d], c] / hc[tq[d], c] - 1) * 100            # how close to its high the stock was at QQQ's 63-day low
    F["ret_since_qlow"] = (g(Cf) / Cf[tq[d], c] - 1) * 100 - (qc[d] / qc[tq[d]] - 1) * 100
    low50 = pd.Series(qc).rolling(50, min_periods=30).min().to_numpy()
    lastlow = pd.Series(np.where(qc <= low50, np.arange(T), np.nan)).ffill().to_numpy()
    newhi = Cf >= 0.999 * hc
    fh = np.full(len(X), np.nan)
    for i in range(len(X)):
        t0 = lastlow[d[i]]
        if not np.isfinite(t0):
            continue
        t0 = int(t0)
        w = np.where(newhi[t0:d[i] + 1, c[i]])[0]
        fh[i] = w[0] if len(w) else np.nan
    F["first_hi_after_qlow"] = fh                                              # sessions from QQQ's last 50-day low to the stock's first 52-week high
    F["sessions_since_qlow"] = d - np.where(np.isfinite(lastlow[d]), lastlow[d], np.nan)
    log("leadership")
    # pivot and contraction
    H20 = dl.H20
    F["pivot_vs_20hi"] = (lag(H20, 1)[d, c] - g(H)) / a                      # 0 or less: the break level is a 20-day high
    F["atr_contract50"] = a / ATR[d - 50, c]
    wl, wh = roll(L, 5, "min", 5), roll(H, 5, "max", 5)
    F["week_clv"] = (g(Cf) - g(wl)) / (g(wh) - g(wl))
    F["up_weeks4"] = sum(((Cf[d - 5 * k, c] > Cf[d - 5 * k - 5, c]).astype(float)) for k in range(4))
    del wl, wh
    # the undercut's own depth (close-bought, known at the close)
    lvmap = {"pdl": dl.L, "e9": dl.E9, "e21": dl.E21, "s50": dl.S50}
    lv = np.full(len(X), np.nan)
    for k, A in lvmap.items():
        m = (X.lvl == k).to_numpy()
        lv[m] = A[X.j.to_numpy()[m] - 1, c[m]]
    F["uc_depth"] = (lv - L[X.j, c]) / a
    F["uc_reclaim"] = (Cf[X.j, c] - lv) / a
    log("pivot")
    # the stock's last closed trade of the same family before the decision bar
    fam = np.where(X.kind.isin(["pdh", "lb15pdh"]), "b", np.where(X.kind.isin(["uar", "lb15ur"]), "u", "o"))
    ex = (X.j + X.hold).to_numpy()
    prevR = np.full(len(X), np.nan)
    tmp = pd.DataFrame({"sym": X.sym.values, "fam": fam, "ex": ex, "d": d, "R": X.R.values, "i": np.arange(len(X))})
    for _, gq in tmp.groupby(["sym", "fam"]):
        o = gq.sort_values("ex")
        exs, Rs = o.ex.to_numpy(), o.R.to_numpy()
        k = np.searchsorted(exs, gq.d.to_numpy(), "left") - 1
        prevR[gq.i.to_numpy()] = np.where(k >= 0, Rs[np.maximum(k, 0)], np.nan)
    F["own_prevR"] = prevR
    log("own")
    # Top 30 rotation and concentration (daily)
    top = RK <= 30
    ind = pd.Series(dl.meta["industry"]).fillna("?")
    codes, _ = pd.factorize(ind)
    M = {}
    M["t30_new5"] = (top & ~lag(top.astype(np.float32), 5).astype(bool)).sum(1).astype(float)
    hh = np.full(T, np.nan)
    for t in range(T):
        js = np.where(top[t])[0]
        if len(js) >= 10:
            _, cnt = np.unique(codes[js], return_counts=True)
            sh = cnt / cnt.sum()
            hh[t] = (sh ** 2).sum()
    M["t30_hhi"] = hh
    up_t = (Cf > PC) & top
    M["t30_up_on_qdn10"] = pd.Series(np.where(qr <= -0.005, up_t.sum(1) / np.fmax(top.sum(1), 1), np.nan)).rolling(10, min_periods=1).mean().to_numpy() * 100
    # more versions of the round-3 zone
    mem = UNI & np.isfinite(dl.S200)
    n_ = np.fmax(mem.sum(1), 1)
    LC = roll(Cf, 252, "min", 200)
    nh = ((Cf >= 0.999 * hc) & mem).sum(1) / n_ * 100
    nl = ((Cf <= 1.001 * LC) & mem).sum(1) / n_ * 100
    M["nh_pct10"] = pd.Series(nh).rolling(10, min_periods=5).mean().to_numpy()
    M["nl_pct10"] = pd.Series(nl).rolling(10, min_periods=5).mean().to_numpy()
    nhnl = nh - nl
    M["nhnl20"] = pd.Series(nhnl).rolling(20, min_periods=10).mean().to_numpy()
    M["nhnl5"] = pd.Series(nhnl).rolling(5, min_periods=3).mean().to_numpy()
    nhnl10 = pd.Series(nhnl).rolling(10, min_periods=5).mean()
    M["nhnl10_pct756"] = nhnl10.rolling(756, min_periods=252).rank(pct=True).to_numpy()   # its rank against the trailing 3 years
    M["nhnl10_chg10"] = (nhnl10 - nhnl10.shift(10)).to_numpy()
    big5 = mem & (dl.MCAP >= 5e9)
    n5 = np.fmax(big5.sum(1), 1)
    M["nhnl10_5B"] = pd.Series(((Cf >= 0.999 * hc) & big5).sum(1) / n5 * 100 - ((Cf <= 1.001 * LC) & big5).sum(1) / n5 * 100).rolling(10, min_periods=5).mean().to_numpy()
    del LC, big5
    for k, v in M.items():
        F["m_" + k] = np.asarray(v, float)[d]
    log("market")
    # sector breadth and rank in sector
    sec = pd.Series(dl.meta["sector"]).fillna("?")
    scodes, slab = pd.factorize(sec)
    a50 = np.where(UNI, (Cf > dl.S50).astype(np.float32), np.nan)
    sb = np.full((T, len(slab)), np.nan, np.float32)
    for gi in range(len(slab)):
        js = np.where(scodes == gi)[0]
        with np.errstate(all="ignore"):
            sb[:, gi] = np.nanmean(a50[:, js], 1)
    F["sec_br50"] = sb[d, scodes[c]] * 100
    sc = np.where(UNI, dl.SCORE, np.nan)
    byg = {gi: np.where(scodes == gi)[0] for gi in range(len(slab))}
    F["sec_rs_rank"] = np.array([1 + np.nansum(sc[d[i], byg[scodes[c[i]]]] > dl.SCORE[d[i], c[i]]) for i in range(len(X))], float)
    log("sector")
    out_df = pd.concat([X.reset_index(drop=True), pd.DataFrame(F)], axis=1)
    out_df.to_parquet(out, index=False)
    log("done", out_df.shape)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
