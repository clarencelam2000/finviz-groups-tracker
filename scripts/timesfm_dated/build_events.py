"""build_events.py — TimesFM dated retest (TFM-DATED, 2026-12-29). Every cutoff here is OURS unless marked "his".

Builds, on the dated $1B+ panel (scripts/early_leaders_hold/build_wide_panel.py; 4,020 US names 2001-2026, members by market cap
on each date), every entry event, its plain features, its trade outcomes under several exits and two stops, and the
context windows TimesFM needs (written separately by make_jobs.py).

Universe on a date (ours): market cap >= $1B on that date (where no share count exists, 50-day dollar volume >= $20M stands in),
50-day average dollar volume >= $20M, price printed that day >= $5, SPY/QQQ/IWM excluded.

Entries (definitions ours, ported from PR 738 rounds 2-4):
  lb{10,15,20}_ur   leader break, U&R: RS rating max over prior 126 sessions >= 90; first close <= (1-d) x highest close of 252;
                    first day within 40 sessions with low < prior low and close > prior low; buy the close. Cooldown 40 after entry.
  lb{10,15,20}_pdh  same armed break; first day within 40 sessions with high > prior high; fill max(open, prior high).
  bo52              RS >= 80; close above the highest close of the prior 252 sessions, prior close not above it. Cooldown 60.
  e21ur             RS >= 80; low < prior EMA21, close > EMA21, prior close > prior EMA21. Cooldown 20.
  tag21             RS >= 80; |low - EMA21| <= 0.25 ATR, close > EMA21, >= 16 of prior 20 closes above EMA21, EMA21 above its value 5 sessions back. Cooldown 20.
  early             early-leader points >= 3 (app rule, signals.py), scanned every 5 sessions, cooldown 20; bought next session over
                    the scan day's high (fill max(open, high)) if it trades through within 5 sessions.
Timing (rule 21): every feature below is read at the entry day's close. For lb*_pdh and early, which fill during the day, that
close comes after the fill: use the prior-close versions in review/ before choosing a trade (TFM-DATED timing check).
Stops (his): stop_a = entry-day low - 0.1 ATR; stop_b = prior-day low - 0.1 ATR.
R = (exit - entry - 0.04 ATR) / (entry - stop). Stop checked first each day; a gap through fills at the open.
Exits (initial stop always live, 120-session cap): chand3 (close < highest close since entry - 3 ATR14), a50 / a21 (close below
SMA50 / EMA21, live only after a close above it), old50 (close below SMA50 from day 1; PR 738's), d20, d60, d120 (time).
ATR = simple 14-session mean true range (harness). All arrays at row t use rows <= t.
Run: python3 -I build_events.py  -> $OUT/events.parquet, $OUT/arrays.npz
"""
import os, time
from pathlib import Path
import numpy as np, pandas as pd
from numba import njit

P = Path(os.environ.get("PANEL", "/mnt/project-files/early-leaders/panel"))
OUT = Path(os.environ.get("OUT", "/tmp/tfmdated/out")); OUT.mkdir(parents=True, exist_ok=True)
t0 = time.time()
ld = lambda k: np.load(P / f"wide_{k}.npz")["a"]
meta = pd.read_pickle(P / "wide_meta.pkl"); dates = meta["dates"]; names = list(meta["names"]); T, N = len(dates), len(names)
O, H, L, C, V, RAW, SHR, TRF = (ld(k) for k in ["O", "H", "L", "C", "V", "RAW", "SHR", "TR"])
ff = lambda X: pd.DataFrame(X).ffill(limit=5).to_numpy(np.float32)
Cf = ff(C); RAWf = ff(RAW); Vz = np.nan_to_num(V)
ADJ = (Cf * TRF).astype(np.float32)                  # total-return close for returns and RS lines
iS, iQ = names.index("SPY"), names.index("QQQ")
bench = np.isin(names, ["SPY", "QQQ", "IWM"])
roll = lambda X, n, fn, mp=None: getattr(pd.DataFrame(X).rolling(n, min_periods=mp or n), fn)().to_numpy(np.float32)
ema = lambda X, n: pd.DataFrame(X).ewm(span=n, adjust=False, min_periods=n).mean().to_numpy(np.float32)
DV = roll(Cf * Vz, 50, "mean", 20)
MCAP = SHR * Cf
UNI = np.where(np.isfinite(MCAP), MCAP >= 1e9, DV >= 20e6) & (DV >= 20e6) & (RAWf >= 5) & np.isfinite(C) & ~bench[None, :]
print("panel", T, N, "members/day median", int(np.median(UNI.sum(1))), round(time.time() - t0), flush=True)

# --- RS rating (app formula), ranked among members that day ---
sc = np.zeros((T, N));
for w, k in zip((63, 126, 189, 252), (2, 1, 1, 1)):
    r = np.full((T, N), np.nan); r[w:] = ADJ[w:] / ADJ[:-w] - 1; sc += k * r
RS = np.full((T, N), np.nan, np.float32)
for t in range(T):
    s = sc[t]; ok = np.isfinite(s); m = ok & UNI[t]
    if m.sum() < 100: continue
    a = np.sort(s[m]); n = len(a); lo = np.searchsorted(a, s[ok], "left"); hi = np.searchsorted(a, s[ok], "right")
    RS[t, ok] = np.clip(np.round(np.where(hi > lo, (lo + 1 + hi) / 2, lo + 0.5) / n * 99), 1, 99)
del sc
print("rs", round(time.time() - t0), flush=True)

PC = np.vstack([np.full((1, N), np.nan, np.float32), Cf[:-1]])
TR = np.fmax(H - L, np.fmax(np.abs(H - PC), np.abs(L - PC)))
ATR = roll(TR, 14, "mean", 10)
E21 = ema(Cf, 21); S50 = roll(Cf, 50, "mean", 40); S200 = roll(Cf, 200, "mean", 150)
HC252 = roll(Cf, 252, "max", 200); V50 = roll(Vz, 50, "mean", 20)
lr = np.full((T, N), np.nan, np.float32); lr[1:] = np.log(ADJ[1:] / ADJ[:-1])
logrs = np.log(ADJ) - np.log(ADJ[:, [iS]])
RSmax126 = roll(RS, 126, "max", 20)
# beta / corr 60 vs SPY
x = lr[:, [iS]]; mx = roll(np.repeat(x, N, 1), 60, "mean", 40); my = roll(lr, 60, "mean", 40)
cxy = roll(lr * x, 60, "mean", 40) - mx * my; vx = roll(np.repeat(x * x, N, 1), 60, "mean", 40) - mx ** 2; vy = roll(lr * lr, 60, "mean", 40) - my ** 2
BETA = cxy / vx; CORR = cxy / np.sqrt(np.fmax(vx * vy, 1e-12)); del mx, my, cxy, vx, vy
atrp = ATR / Cf; ret1 = Cf / PC - 1
spy_atrp = atrp[:, [iS]]; spy_ret = ret1[:, [iS]]
VARS = roll(((ret1 / atrp) > (spy_ret / spy_atrp)).astype(np.float32), 126, "mean", 100)
# industry peer median RS among members
ind = pd.Series(meta["industry"]).fillna("?"); codes, labels = pd.factorize(ind)
PEER = np.full((T, N), np.nan, np.float32)
RSm = np.where(UNI, RS, np.nan)
for g in range(len(labels)):
    js = np.where(codes == g)[0]
    if len(js) < 4: continue
    med = np.nanmedian(RSm[:, js], axis=1); cnt = np.isfinite(RSm[:, js]).sum(1); med[cnt < 4] = np.nan
    PEER[:, js] = med[:, None]
# market state
mem = UNI & np.isfinite(S200)
BREADTH = np.where(mem.sum(1) > 50, ((Cf > S200) & mem).sum(1) / np.fmax(mem.sum(1), 1), np.nan)
QQQ200 = Cf[:, iQ] > S200[:, iQ]
WASH = (pd.Series(BREADTH).rolling(126, min_periods=60).min().to_numpy() <= 0.35) & QQQ200
print("features", round(time.time() - t0), flush=True)

# --- early-leader points (app rule; signals.py) ---
vol63 = roll(lr, 63, "std", 50) * 100; lo252 = roll(Cf, 252, "min", 200); off = (Cf / lo252 - 1) * 100
rl = np.exp(logrs); rsl = (rl / roll(rl, 252, "max", 126) - 1) * 100; rise = RS - roll(RS, 63, "min", 10)
top = (RS >= 90) & UNI; peers90 = np.zeros((T, N), np.float32)
for g in range(len(labels)):
    js = np.where(codes == g)[0]; n90 = top[:, js].sum(1); peers90[:, js] = n90[:, None] - top[:, js]
PTS = ((RS >= 70).astype(np.int8) + (vol63 >= 2.4889) + (off >= 60.9194) + (rsl <= -19.7211) + (rise >= 36) + (peers90 >= 3))
fresh = roll(RS, 63, "max", 63) < 90
EARLY_OK = (PTS >= 3) & fresh & (RS >= 40) & (RS < 90) & UNI
del vol63, lo252, off, rl, rsl, rise, top


@njit(cache=True)
def scan_leader(Cj, Hj, Lj, Oj, rsmax, hc, uni, depth, cool):
    T = len(Cj); out = []  # (break_t, entry_t, kind 0=ur 1=pdh, fill)
    t = 1; nxt = 0
    while t < T:
        if t >= nxt and rsmax[t] >= 90 and np.isfinite(hc[t]) and Cj[t] <= (1 - depth) * hc[t] and Cj[t - 1] > (1 - depth) * hc[t - 1]:
            got_ur = False; got_pdh = False
            for u in range(t + 1, min(T, t + 41)):
                if not (np.isfinite(Lj[u]) and np.isfinite(Lj[u - 1]) and np.isfinite(Cj[u])):
                    continue
                if (not got_ur) and Lj[u] < Lj[u - 1] and Cj[u] > Lj[u - 1] and uni[u]:
                    out.append((t, u, 0, Cj[u])); got_ur = True
                if (not got_pdh) and Hj[u] > Hj[u - 1] and uni[u]:
                    f = max(Oj[u], Hj[u - 1]) if np.isfinite(Oj[u]) else Hj[u - 1]
                    out.append((t, u, 1, f)); got_pdh = True
                if got_ur and got_pdh:
                    break
            nxt = t + cool; t += 1
        else:
            t += 1
    return out


@njit(cache=True)
def trade(t, fill, stop, Cj, Hj, Lj, Oj, atr, s50, e21, cap):
    """returns R and days for exits [chand3, a50, a21, old50, d20, d60, d120], plus open flags"""
    T = len(Cj); a = atr[t]; risk = fill - stop
    res = np.full(7, np.nan); days = np.full(7, np.nan); done = np.zeros(7, np.bool_)
    if not (risk > 0) or not np.isfinite(a):
        return res, days
    hi = Cj[t]; arm50 = Cj[t] > s50[t]; arm21 = Cj[t] > e21[t]
    last = t
    for u in range(t + 1, min(T, t + cap + 1)):
        if not np.isfinite(Cj[u]):
            continue
        last = u
        if Lj[u] <= stop:
            px = min(Oj[u], stop) if np.isfinite(Oj[u]) else stop
            for k in range(7):
                if not done[k]:
                    res[k] = (px - fill - 0.04 * a) / risk; days[k] = u - t; done[k] = True
            break
        c = Cj[u]; k = u - t
        if not done[0] and c < hi - 3 * atr[u - 1]:
            res[0] = (c - fill - 0.04 * a) / risk; days[0] = k; done[0] = True
        if arm50 and not done[1] and c < s50[u]:
            res[1] = (c - fill - 0.04 * a) / risk; days[1] = k; done[1] = True
        if arm21 and not done[2] and c < e21[u]:
            res[2] = (c - fill - 0.04 * a) / risk; days[2] = k; done[2] = True
        if not done[3] and c < s50[u]:
            res[3] = (c - fill - 0.04 * a) / risk; days[3] = k; done[3] = True
        for j, h in ((4, 20), (5, 60), (6, 120)):
            if not done[j] and k >= h:
                res[j] = (c - fill - 0.04 * a) / risk; days[j] = k; done[j] = True
        hi = max(hi, c); arm50 = arm50 or c > s50[u]; arm21 = arm21 or c > e21[u]
        if done.all():
            break
    for k in range(7):
        if not done[k]:
            res[k] = (Cj[last] - fill - 0.04 * a) / risk; days[k] = last - t   # still open at data end / cap
    return res, days


@njit(cache=True)
def path(t, fill, stop, Cj, Hj, Lj, atr):
    """touch days of +1/+2/+5/+10R before the stop (within 120), race +1/-1 ATR in 20, mfe/mae ATR at 5/20, squat3, green1"""
    T = len(Cj); a = atr[t]; risk = fill - stop; out = np.full(13, np.nan)
    if not (risk > 0) or not np.isfinite(a):
        return out
    lv = (1.0, 2.0, 5.0, 10.0); got = np.zeros(4, np.bool_); stopped = False
    mf5 = -1e9; ma5 = 1e9; mf20 = -1e9; ma20 = 1e9; race = np.nan; sq = 0.0
    for u in range(t + 1, min(T, t + 121)):
        if not np.isfinite(Cj[u]):
            continue
        k = u - t
        if k <= 20:
            if k <= 5:
                mf5 = max(mf5, Hj[u]); ma5 = min(ma5, Lj[u])
            mf20 = max(mf20, Hj[u]); ma20 = min(ma20, Lj[u])
            if np.isnan(race):
                if Lj[u] <= fill - a: race = 0.0
                elif Hj[u] >= fill + a: race = 1.0
            if k <= 3 and Lj[u] < Lj[t]: sq = 1.0
        if not stopped and Lj[u] <= stop:
            stopped = True
        if not stopped:
            for i in range(4):
                if not got[i] and Hj[u] >= fill + lv[i] * risk:
                    got[i] = True; out[i] = k
    out[4] = race; out[5] = (mf5 - fill) / a; out[6] = (ma5 - fill) / a; out[7] = (mf20 - fill) / a; out[8] = (ma20 - fill) / a
    out[9] = sq; out[10] = 1.0 if (t + 1 < T and Cj[t + 1] > Cj[t]) else 0.0
    return out


# --- event scan ---
rows = []
for j in range(N):
    if bench[j] or not UNI[:, j].any():
        continue
    Cj, Hj, Lj, Oj = Cf[:, j], H[:, j], L[:, j], O[:, j]
    for d in (0.10, 0.15, 0.20):
        for (bt, et, kind, fill) in scan_leader(Cj, Hj, Lj, Oj, RSmax126[:, j], HC252[:, j], UNI[:, j], d, 40):
            rows.append((j, et, f"lb{int(d*100)}_{'ur' if kind == 0 else 'pdh'}", fill, bt))
    ok = UNI[:, j]; rs = RS[:, j]
    prevmax = np.r_[np.nan, HC252[:-1, j]]
    cand = {
        "bo52": ok & (rs >= 80) & (Cj > prevmax) & (np.r_[np.nan, Cj[:-1]] <= np.r_[np.nan, np.nan, HC252[:-2, j]]),
        "e21ur": ok & (rs >= 80) & (Lj < np.r_[np.nan, E21[:-1, j]]) & (Cj > E21[:, j]) & (np.r_[np.nan, Cj[:-1]] > np.r_[np.nan, E21[:-1, j]]),
    }
    above = (Cj > E21[:, j]).astype(np.float32); prior20 = pd.Series(above).shift(1).rolling(20).sum().to_numpy()
    cand["tag21"] = ok & (rs >= 80) & (np.abs(Lj - E21[:, j]) <= 0.25 * ATR[:, j]) & (Cj > E21[:, j]) & (prior20 >= 16) & (E21[:, j] > np.r_[[np.nan] * 5, E21[:-5, j]])
    for nm, m, cool in (("bo52", cand["bo52"], 60), ("e21ur", cand["e21ur"], 20), ("tag21", cand["tag21"], 20)):
        nxt = 0
        for t in np.where(m)[0]:
            if t >= nxt:
                rows.append((j, t, nm, Cj[t], t)); nxt = t + cool
    nxt = 0
    for t in np.where(EARLY_OK[:, j])[0]:
        if t < nxt or t % 5 != 0:
            continue
        for u in range(t + 1, min(T, t + 6)):
            if np.isfinite(Hj[u]) and Hj[u] > Hj[t]:
                f = max(Oj[u], Hj[t]) if np.isfinite(Oj[u]) else Hj[t]
                rows.append((j, u, "early", f, t)); break
        nxt = t + 20
ev = pd.DataFrame(rows, columns=["j", "t", "setup", "fill", "t0"])
ev = ev[(ev.t >= 520) & (ev.t < T - 1)].reset_index(drop=True)          # 2003+ entries; >= 512 sessions of context
print("events", len(ev), ev.setup.value_counts().to_dict(), round(time.time() - t0), flush=True)

# --- outcomes and features per event ---
XN = ["chand3", "a50", "a21", "old50", "d20", "d60", "d120"]
recs = []
spyadj, qqqadj = ADJ[:, iS], ADJ[:, iQ]
for r in ev.itertuples():
    j, t, fill = r.j, r.t, r.fill
    Cj, Hj, Lj, Oj = Cf[:, j], H[:, j], L[:, j], O[:, j]
    a = ATR[t, j]
    rec = {}
    for sname, sp in (("a", Lj[t] - 0.1 * a), ("b", Lj[t - 1] - 0.1 * a)):
        res, dd = trade(t, fill, sp, Cj, Hj, Lj, Oj, ATR[:, j], S50[:, j], E21[:, j], 120)
        for k, xn in enumerate(XN):
            rec[f"r_{sname}_{xn}"] = res[k]; rec[f"days_{sname}_{xn}"] = dd[k]
        rec[f"risk_atr_{sname}"] = (fill - sp) / a if a > 0 else np.nan
    p = path(t, fill, Lj[t] - 0.1 * a, Cj, Hj, Lj, ATR[:, j])
    for k, nm in enumerate(["touch1", "touch2", "touch5", "touch10", "race1", "mfe5", "mae5", "mfe20", "mae20", "squat3", "green1"]):
        rec[nm] = p[k]
    for h in (20, 60, 126, 252):
        u = t + h
        if u < T and np.isfinite(ADJ[u, j]):
            rec[f"xs_qqq{h}"] = (ADJ[u, j] / ADJ[t, j]) - (qqqadj[u] / qqqadj[t])
        else:
            rec[f"xs_qqq{h}"] = np.nan
    seg = Cf[t + 1: t + 253, j]
    rec["double252"] = float(np.nanmax(seg) >= 2 * fill) if np.isfinite(seg).any() else np.nan
    rec["fell30_252"] = float(np.nanmin(seg) <= 0.7 * fill) if np.isfinite(seg).any() else np.nan
    rec["full252"] = t + 252 < T
    recs.append(rec)
X = pd.concat([ev, pd.DataFrame(recs)], axis=1)
del recs
tt, jj = X.t.to_numpy(), X.j.to_numpy()
g = lambda A: A[tt, jj]
X["date"] = dates[tt]; X["year"] = X.date.dt.year; X["ticker"] = np.array(names)[jj]; X["industry"] = np.array(meta["industry"], dtype=object)[jj]
X["sector"] = np.array(meta["sector"], dtype=object)[jj]
X["atrpct"] = g(atrp); X["rs"] = g(RS); X["rsmax126"] = g(RSmax126); X["mcap"] = g(MCAP); X["dv50"] = g(DV); X["price"] = g(RAWf)
X["rs21"] = g(logrs) - logrs[tt - 21, jj]; X["rs63"] = g(logrs) - logrs[tt - 63, jj]; X["rs126"] = g(logrs) - logrs[tt - 126, jj]
X["depth"] = g(Cf) / g(HC252) - 1; X["ext21"] = (g(Cf) - g(E21)) / g(ATR); X["ext50"] = (g(Cf) - g(S50)) / g(ATR)
X["above50"] = X.ext50 > 0; X["above200"] = g(Cf) > g(S200)
X["beta60"] = g(BETA); X["corr60"] = g(CORR); X["relvol"] = np.log(np.fmax(g(Vz), 1) / np.fmax(g(V50), 1)); X["vars126"] = g(VARS)
X["peer_rs"] = g(PEER); X["pts"] = g(PTS)
t0b = X.t0.to_numpy()
X["g1"] = Cf[t0b, jj] > 1.1 * S200[t0b, jj]; X["g2"] = ADJ[t0b, jj] / ADJ[t0b - 126, jj] - 1 >= 0.30
X["g3"] = Vz[t0b, jj] < 2 * V50[t0b, jj]; X["g4"] = PEER[t0b, jj] >= 75; X["greens"] = X[["g1", "g2", "g3", "g4"]].sum(1)
X["breadth200"] = BREADTH[tt]; X["qqq_above200"] = QQQ200[tt]; X["washout"] = WASH[tt]
X["ret5"] = g(ADJ) / ADJ[tt - 5, jj] - 1; X["ret20"] = g(ADJ) / ADJ[tt - 20, jj] - 1
X["eid"] = np.arange(len(X))
X.to_parquet(OUT / "events.parquet")
np.savez_compressed(OUT / "series_keys.npz", logrs=logrs.astype(np.float32), logatr=np.log(np.fmax(atrp, 1e-5)).astype(np.float32),
                    relvol=np.log(np.fmax(Vz, 1) / np.fmax(V50, 1)).astype(np.float32),
                    ext50=np.clip((Cf - S50) / ATR, -10, 10).astype(np.float32) / 5, rating=(RS / 100).astype(np.float32),
                    breadth=BREADTH.astype(np.float32))
print("done", X.shape, round(time.time() - t0), flush=True)
