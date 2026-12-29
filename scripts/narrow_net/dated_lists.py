#!/usr/bin/env python3
"""narrow_net/dated_lists.py — NARROW-NET round 2 (2026-12-29): the Top RS setups rebuilt on stocks as they were (rule 20), 2003-26,
with every feature the cut study reads, one row per trade. Every definition here is ours unless marked "his".

Panel: the dated $1B+ panel (scripts/early_leaders_hold/build_wide_panel.py; wide_*.npz, 4,020 names 2001-2026). Universe on a date
(as TFM-DATED): market cap >= $1B that day (50-day $ volume >= $20M where no share count), 50-day $ volume >= $20M, price >= $5, no SPY/QQQ/IWM.
RS rating: the app formula (2 x 63 + 126 + 189 + 252-session returns) ranked 1-99 among that day's universe.
List (read at the prior close, like Picks): Top 30 by RS among universe names above the 50-day, $15M+ a day (20-session), within 20% of
the 252-session closing high.
Entries on a list name (bar j, list read at j-1):
  pdh    high > prior high; fill max(open, prior high) + 0.02 ATR; stop prior-day low - 0.1 ATR (his stop; known before the fill).
  uar    low under the prior low / 9EMA / 21EMA / 50-day (values at j-1) and close back above it; buy the close + 0.02 ATR; stop the
         day's low - 0.1 ATR (his). One per stock-day, first level in that order.
  lb15ur, lb15pdh  leader break (TFM-DATED's lb15): RS max over 126 sessions >= 90, first close 15% under the 252-session closing high,
         then the first U&R / prior-day-high break within 40 sessions (no Top 30 gate).
  bo52   RS >= 80, first close above the prior 252-session closing high; buy the close; stop day low - 0.1 ATR.
Exits (frozen for every cut; his ask is entries only): R = first close under the 50-day (the Lab exit), stop live, 120-session cap; r21 =
first close under the 21EMA. A gap through the stop fills at the open. 0.02 ATR slippage a side.
Features: read at the prior close for intraday fills (pdh, lb15pdh) and at the entry close for close-bought entries (rule 21).
Rerun:  PANEL=/path/panel EARN=/path/quarters.parquet python3 -I scripts/narrow_net/dated_lists.py /path/dated_trades.parquet
"""
from __future__ import annotations

import os
import sys
import time

import numpy as np
import pandas as pd
from numba import njit

P = os.environ.get("PANEL", "/home/claude/data/panel")
EARN = os.environ.get("EARN", "/home/claude/data/earn/quarters.parquet")
START = "2003-06-01"
t0 = time.time()


def log(*a):
    print(*a, round(time.time() - t0), flush=True)


ld = lambda k: np.load(f"{P}/wide_{k}.npz")["a"]  # noqa: E731
meta = pd.read_pickle(f"{P}/wide_meta.pkl")
dates = pd.DatetimeIndex(meta["dates"])
names = list(meta["names"])
T, N = len(dates), len(names)
O, H, L, C, V, RAW, SHR, TRF = (ld(k) for k in ["O", "H", "L", "C", "V", "RAW", "SHR", "TR"])
ff = lambda X: pd.DataFrame(X).ffill(limit=5).to_numpy(np.float32)  # noqa: E731
Cf = ff(C)
RAWf = ff(RAW)
Vz = np.nan_to_num(V)
ADJ = (Cf * TRF).astype(np.float32)
iS, iQ = names.index("SPY"), names.index("QQQ")
bench = np.isin(names, ["SPY", "QQQ", "IWM"])
roll = lambda X, n, fn, mp=None: getattr(pd.DataFrame(X).rolling(n, min_periods=mp or n), fn)().to_numpy(np.float32)  # noqa: E731
ema = lambda X, n: pd.DataFrame(X).ewm(span=n, adjust=False, min_periods=n).mean().to_numpy(np.float32)  # noqa: E731
DV50 = roll(Cf * Vz, 50, "mean", 20)
DV20 = roll(Cf * Vz, 20, "mean", 15) / 1e6
MCAP = SHR * Cf
UNI = np.where(np.isfinite(MCAP), MCAP >= 1e9, DV50 >= 20e6) & (DV50 >= 20e6) & (RAWf >= 5) & np.isfinite(C) & ~bench[None, :]
log("panel", T, N)

sc = np.zeros((T, N), np.float32)
for w, k in zip((63, 126, 189, 252), (2, 1, 1, 1)):
    r = np.full((T, N), np.nan, np.float32)
    r[w:] = ADJ[w:] / ADJ[:-w] - 1
    sc += k * r
RS = np.full((T, N), np.nan, np.float32)
for t in range(T):
    s = sc[t]
    ok = np.isfinite(s)
    m = ok & UNI[t]
    if m.sum() < 100:
        continue
    a = np.sort(s[m])
    n = len(a)
    lo = np.searchsorted(a, s[ok], "left")
    hi = np.searchsorted(a, s[ok], "right")
    RS[t, ok] = np.clip(np.round(np.where(hi > lo, (lo + 1 + hi) / 2, lo + 0.5) / n * 99), 1, 99)
SCORE = sc
log("rs")

PC = np.vstack([np.full((1, N), np.nan, np.float32), Cf[:-1]])
TRr = np.fmax(H - L, np.fmax(np.abs(H - PC), np.abs(L - PC)))
ATR = roll(TRr, 14, "mean", 10)
E9, E21 = ema(Cf, 9), ema(Cf, 21)
S50, S200 = roll(Cf, 50, "mean", 40), roll(Cf, 200, "mean", 150)
HC252 = roll(Cf, 252, "max", 200)
H10, H20, L40, H40 = roll(H, 10, "max", 8), roll(H, 20, "max", 15), roll(L, 40, "min", 30), roll(H, 40, "max", 30)
V50 = roll(Vz, 50, "mean", 20)
V5 = roll(Vz, 5, "mean", 4)
lr = np.full((T, N), np.nan, np.float32)
lr[1:] = np.log(ADJ[1:] / ADJ[:-1])
RSmax126 = roll(RS, 126, "max", 20)

pre = UNI & (Cf > S50) & (DV20 >= 15) & (Cf >= 0.8 * HC252)
RK = np.full((T, N), np.nan, np.float32)            # rank by RS score among pre (1 = best), read at that close
for t in range(T):
    m = pre[t] & np.isfinite(SCORE[t])
    if m.sum() < 30:
        continue
    js = np.where(m)[0]
    o = js[np.argsort(-SCORE[t, js])]
    RK[t, o] = np.arange(1, len(o) + 1)
log("lists")


@njit(cache=True)
def sim(j0, col, fill, stop, intraday, Cm, Hm, Lm, Om, atr, s50, e21, cap):
    n = len(j0)
    R = np.full(n, np.nan)
    R21 = np.full(n, np.nan)
    hold = np.full(n, np.nan)
    why = np.full(n, -1)
    for i in range(n):
        j, c = j0[i], col[i]
        a = atr[j - 1, c] if j >= 1 else np.nan
        risk = fill[i] - stop[i]
        if not (risk > 0) or not np.isfinite(a):
            continue
        sl = 0.02 * a
        for mode in range(2):
            out = np.nan
            days = 0
            w = -1
            start = j if intraday[i] else j + 1
            for u in range(start, min(Cm.shape[0], j + cap + 1)):
                if not np.isfinite(Cm[u, c]):
                    continue
                days = u - j
                if not (intraday[i] and u == j) and np.isfinite(Om[u, c]) and Om[u, c] <= stop[i]:
                    out = Om[u, c]
                    w = 0
                    break
                if Lm[u, c] <= stop[i]:
                    out = stop[i]
                    w = 0
                    break
                lvl = s50[u, c] if mode == 0 else e21[u, c]
                if Cm[u, c] < lvl:
                    out = Cm[u, c]
                    w = 1
                    break
                if u == j + cap:
                    out = Cm[u, c]
                    w = 2
            if np.isfinite(out):
                r = (out - sl - fill[i]) / risk
                if mode == 0:
                    R[i] = r
                    hold[i] = days
                    why[i] = w
                else:
                    R21[i] = r
    return R, R21, hold, why


@njit(cache=True)
def scan_leader(Cj, Hj, Lj, Oj, rsmax, hc, uni, depth, cool):
    T = len(Cj)
    out = []
    t = 1
    nxt = 0
    while t < T:
        if t >= nxt and rsmax[t] >= 90 and np.isfinite(hc[t]) and Cj[t] <= (1 - depth) * hc[t] and Cj[t - 1] > (1 - depth) * hc[t - 1]:
            got_ur = False
            got_pdh = False
            for u in range(t + 1, min(T, t + 41)):
                if not (np.isfinite(Lj[u]) and np.isfinite(Lj[u - 1]) and np.isfinite(Cj[u])):
                    continue
                if (not got_ur) and Lj[u] < Lj[u - 1] and Cj[u] > Lj[u - 1] and uni[u]:
                    out.append((t, u, 0, Cj[u]))
                    got_ur = True
                if (not got_pdh) and Hj[u] > Hj[u - 1] and uni[u]:
                    f = max(Oj[u], Hj[u - 1]) if np.isfinite(Oj[u]) else Hj[u - 1]
                    out.append((t, u, 1, f))
                    got_pdh = True
                if got_ur and got_pdh:
                    break
            nxt = t + cool
        t += 1
    return out


def build_entries() -> pd.DataFrame:
    first = dates.searchsorted(pd.Timestamp(START))
    rows = []
    onlist = np.zeros((T, N), bool)
    onlist[1:] = (RK[:-1] <= 30)                    # on the list read at the prior close
    J, Cc = np.where(onlist[first:])
    J = J + first
    ok = np.isfinite(H[J, Cc]) & np.isfinite(H[J - 1, Cc]) & np.isfinite(L[J - 1, Cc])
    J, Cc = J[ok], Cc[ok]
    a = ATR[J - 1, Cc]
    # pdh
    m = H[J, Cc] > H[J - 1, Cc]
    f = np.fmax(np.nan_to_num(O[J, Cc], nan=-1), H[J - 1, Cc]) + 0.02 * a
    rows.append(pd.DataFrame(dict(kind="pdh", j=J[m], c=Cc[m], fill=f[m], stop=(L[J - 1, Cc] - 0.1 * a)[m], intraday=True, lvl="pdh")))
    # uar: prior low, 9EMA, 21EMA, 50-day at the prior close
    taken = np.zeros(len(J), bool)
    for nm, X in (("pdl", L), ("e9", E9), ("e21", E21), ("s50", S50)):
        lv = X[J - 1, Cc]
        m = ~taken & (L[J, Cc] < lv) & (Cf[J, Cc] > lv) & np.isfinite(lv)
        taken |= m
        rows.append(pd.DataFrame(dict(kind="uar", j=J[m], c=Cc[m], fill=(Cf[J, Cc] + 0.02 * a)[m], stop=(L[J, Cc] - 0.1 * a)[m],
                                      intraday=False, lvl=nm)))
    # leader breaks and 52-week closing-high breakouts (no list gate)
    lb = []
    for c in range(N):
        if bench[c]:
            continue
        for (t, u, k, fl) in scan_leader(Cf[:, c], H[:, c], L[:, c], O[:, c], RSmax126[:, c], HC252[:, c], UNI[:, c], 0.15, 40):
            if u < first:
                continue
            aa = ATR[u - 1, c]
            if k == 0:
                lb.append(("lb15ur", u, c, Cf[u, c] + 0.02 * aa, L[u, c] - 0.1 * aa, False))
            else:
                lb.append(("lb15pdh", u, c, fl + 0.02 * aa, L[u - 1, c] - 0.1 * aa, True))
    rows.append(pd.DataFrame(lb, columns=["kind", "j", "c", "fill", "stop", "intraday"]).assign(lvl="lb"))
    hc_prev = np.vstack([np.full((1, N), np.nan, np.float32), HC252[:-1]])
    brk = (Cf > hc_prev) & ~(PC > np.vstack([np.full((1, N), np.nan, np.float32), hc_prev[:-1]])) & (RS >= 80) & UNI
    brk[:first] = False
    J2, C2 = np.where(brk)
    a2 = ATR[J2 - 1, C2]
    rows.append(pd.DataFrame(dict(kind="bo52", j=J2, c=C2, fill=Cf[J2, C2] + 0.02 * a2, stop=L[J2, C2] - 0.1 * a2, intraday=False, lvl="bo")))
    E = pd.concat(rows, ignore_index=True)
    return E[(E.fill > E.stop)].reset_index(drop=True)


def features(E: pd.DataFrame) -> pd.DataFrame:
    d = np.where(E.intraday, E.j - 1, E.j).astype(int)          # decision bar
    c = E.c.to_numpy()
    g = lambda X, lag=0: X[d - lag, c]  # noqa: E731
    a = g(ATR)
    F = pd.DataFrame(index=E.index)
    F["rs"], F["rk"] = g(RS), RK[E.j - 1, c]
    F["rs_chg5"], F["rs_chg20"] = g(RS) - g(RS, 5), g(RS) - g(RS, 20)
    for nm, X in (("e9", E9), ("e21", E21), ("s50", S50), ("s200", S200)):
        F[f"ext_{nm}"] = (g(Cf) - g(X)) / a
    F["e9_e21"], F["e21_s50"] = (g(E9) - g(E21)) / a, (g(E21) - g(S50)) / a
    F["e9_slope5"], F["e21_slope5"], F["s50_slope20"] = (g(E9) - g(E9, 5)) / a, (g(E21) - g(E21, 5)) / a, (g(S50) - g(S50, 20)) / a
    F["stack1"] = ((g(Cf) > g(E9)) & (g(E9) > g(E21)) & (g(E9) > g(E9, 1)) & (g(E21) > g(E21, 1))).astype(float)
    F["stack5"] = ((g(Cf) > g(E9)) & (g(E9) > g(E21)) & (g(E9) > g(E9, 5)) & (g(E21) > g(E21, 5))).astype(float)
    F["e9_up1"], F["e21_up5"], F["s50_up20"] = (g(E9) > g(E9, 1)).astype(float), (g(E21) > g(E21, 5)).astype(float), (g(S50) > g(S50, 20)).astype(float)
    for n in (1, 3, 5, 7, 10, 20, 63, 126):
        F[f"ret{n}"] = (g(Cf) / g(Cf, n) - 1) * 100
    for n in (1, 3, 5, 7, 10, 20):
        F[f"atrmv{n}"] = (g(Cf) - g(Cf, n)) / a
    F["atr_pct"] = a / g(Cf) * 100
    F["off_hi252"] = (g(Cf) / g(HC252) - 1) * 100
    F["off_hi20"] = (g(Cf) / g(H20) - 1) * 100
    F["leg40"] = g(H40) / g(L40)
    F["tight10"] = (g(H10) - roll_min10[d, c]) / a
    F["vol_ratio"], F["vol_dry5"] = g(Vz) / g(V50), g(V5) / g(V50)
    F["dvol20"], F["mcap_b"] = g(DV20), g(MCAP) / 1e9
    F["range_atr"] = (g(H) - g(L)) / a
    F["clv"] = (g(Cf) - g(L)) / np.where(g(H) - g(L) > 0, g(H) - g(L), np.nan)
    F["gap_open"] = (O[E.j, c] - Cf[E.j - 1, c]) / a                    # known at the open, before a fill at or above it
    F["stop_atr"] = (E.fill - E.stop) / a
    F["stop_pct"] = (E.fill - E.stop) / E.fill * 100
    for n, X in RSI.items():
        F[f"rsi{n}"] = g(X)
    F["upstreak"], F["up_of10"], F["rest"] = g(UPS), g(UP10), g(REST)
    F["corr60"], F["beta60"], F["vars126"] = g(CORR), g(BETA), g(VARS)
    F["peer_rs"], F["ind_top30"] = g(PEER), g(IND30)
    F["rsl_hi"] = g(RSL_HI)
    F["rsl_ext21"] = g(RSL_EXT)
    for nm, X in MKT.items():
        F[nm] = X[d]
    return F


if __name__ == "__main__":
    out = sys.argv[1]
    up = (Cf > PC).astype(np.int16)
    def streak(x):
        x = pd.DataFrame(x.astype(np.int32))
        cs = x.cumsum()
        return (cs - cs.where(x == 0).ffill().fillna(0)).to_numpy(np.float32)
    UPS = streak(up)
    UP10 = roll(up.astype(np.float32), 10, "sum", 10)
    newhi = (H >= H10)
    REST = streak(~newhi)
    roll_min10 = roll(L, 10, "min", 8)
    RSI = {}
    d_ = np.diff(Cf, axis=0, prepend=np.nan)
    for n in (2, 3, 5, 7, 9, 14, 21):
        upm = pd.DataFrame(np.clip(d_, 0, None)).ewm(alpha=1 / n, adjust=False).mean().to_numpy()
        dnm = pd.DataFrame(np.clip(-d_, 0, None)).ewm(alpha=1 / n, adjust=False).mean().to_numpy()
        RSI[n] = (100 - 100 / (1 + upm / np.where(dnm > 0, dnm, np.nan))).astype(np.float32)
    log("rsi")
    x = lr[:, [iS]]
    mx = roll(np.repeat(x, N, 1), 60, "mean", 40)
    my = roll(lr, 60, "mean", 40)
    cxy = roll(lr * x, 60, "mean", 40) - mx * my
    vx = roll(np.repeat(x * x, N, 1), 60, "mean", 40) - mx ** 2
    vy = roll(lr * lr, 60, "mean", 40) - my ** 2
    BETA, CORR = cxy / vx, cxy / np.sqrt(np.fmax(vx * vy, 1e-12))
    del mx, my, cxy, vx, vy
    atrp = ATR / Cf
    ret1 = Cf / PC - 1
    VARS = roll(((ret1 / atrp) > (ret1[:, [iS]] / atrp[:, [iS]])).astype(np.float32), 126, "mean", 100)
    ind = pd.Series(meta["industry"]).fillna("?")
    codes, labels = pd.factorize(ind)
    PEER = np.full((T, N), np.nan, np.float32)
    IND30 = np.zeros((T, N), np.float32)
    RSm = np.where(UNI, RS, np.nan)
    top30 = (RK <= 30)
    for gi in range(len(labels)):
        js = np.where(codes == gi)[0]
        if len(js) < 4:
            continue
        med = np.nanmedian(RSm[:, js], axis=1)
        cnt = np.isfinite(RSm[:, js]).sum(1)
        med[cnt < 4] = np.nan
        PEER[:, js] = med[:, None]
        IND30[:, js] = top30[:, js].sum(1)[:, None]
    rl = ADJ / ADJ[:, [iS]]
    RSL_HI = (rl >= roll(rl, 252, "max", 126) * 0.999).astype(np.float32)
    RSL_EXT = (rl / ema(rl, 21) - 1) * 100
    mem = UNI & np.isfinite(S200)
    nmem = np.fmax(mem.sum(1), 1)
    qc = Cf[:, iQ]
    MKT = {"br200": ((Cf > S200) & mem).sum(1) / nmem * 100, "br50": ((Cf > S50) & mem).sum(1) / nmem * 100,
           "q_ext21": (qc / E21[:, iQ] - 1) * 100, "q_ext50": (qc / S50[:, iQ] - 1) * 100, "q_ext200": (qc / S200[:, iQ] - 1) * 100,
           "q_rsi14": RSI[14][:, iQ], "q_ret20": (qc / np.roll(qc, 20) - 1) * 100, "q_ret5": (qc / np.roll(qc, 5) - 1) * 100,
           "list_ret20": np.array([np.nanmedian(np.where(top30[t], (Cf[t] / Cf[max(t - 20, 0)] - 1) * 100, np.nan)) if top30[t].any() else np.nan
                                   for t in range(T)])}
    log("context")
    E = build_entries()
    log("entries", len(E), E.kind.value_counts().to_dict())
    R, R21, hold, why = sim(E.j.to_numpy(np.int64), E.c.to_numpy(np.int64), E.fill.to_numpy(np.float64), E.stop.to_numpy(np.float64),
                            E.intraday.to_numpy(np.bool_), Cf.astype(np.float64), H.astype(np.float64), L.astype(np.float64),
                            O.astype(np.float64), ATR.astype(np.float64), S50.astype(np.float64), E21.astype(np.float64), 120)
    E["R"], E["r21"], E["hold"], E["why"] = R, R21, hold, why
    E["date"] = dates[E.j]
    E["sym"] = np.array(names)[E.c]
    E["industry"] = ind.to_numpy()[E.c]
    F = features(E)
    X = pd.concat([E, F], axis=1)
    X = X[np.isfinite(X.R)].reset_index(drop=True)
    # earnings: sessions from the decision bar to the next report's first session
    q = pd.read_parquet(EARN, columns=["ticker", "rep_date", "hour"])
    q = q[q.ticker.isin(set(X.sym))]
    dec = np.where(X.intraday, X.j - 1, X.j)
    X["to_earn"] = np.nan
    X["since_earn"] = np.nan
    for s, gq in q.groupby("ticker"):
        pos = dates.searchsorted(pd.to_datetime(gq.rep_date).dt.normalize().values)
        late = (gq.hour.to_numpy() >= 16) & (pos < T)
        pos = np.where(late & (dates[np.minimum(pos, T - 1)] == pd.to_datetime(gq.rep_date).dt.normalize().values), pos + 1, pos)
        pos = np.unique(pos)
        m = (X.sym == s).to_numpy()
        dd = dec[m]
        k = np.searchsorted(pos, dd, side="right")
        X.loc[m, "to_earn"] = np.where(k < len(pos), pos[np.minimum(k, len(pos) - 1)] - dd, np.nan)
        X.loc[m, "since_earn"] = np.where(k > 0, dd - pos[np.maximum(k - 1, 0)], np.nan)
    X.to_parquet(out, index=False)
    log("done", len(X))
    print(X.groupby("kind").agg(n=("R", "size"), R=("R", "mean"), r21=("r21", "mean"), first=("date", "min"), last=("date", "max")).to_string())
