"""account.py — one real account, day by day (EARLY-BASKET, 2026-12-25). Every choice is OURS unless marked owner.

basket(): signals at the close of t-1, trades at the open of t, costs per side in basis points, whole-account equity curve. Slots: up to `nmax`
  names at 1/nmax of equity each; `k` tranches `gap` sessions apart (up_only = add only while above the last fill); exits at the next open on:
  held `hold` sessions, close `trail` under the highest close since entry, close `stop` under the average cost, close under the `ma` average
  after `ma_wait` sessions; trims: sell `trim_frac` once at +trim_at. Idle cash earns the 3-month T-bill (park=0) or sits in QQQ (park=1).
  `gate[t]` = 0 stops new buys (gate_exit=1 also sells everything). A delisted name is sold at its last price 6 sessions after its last bar.
swing(): owner-style trade: a name on the list within `look` sessions, buy the prior-day-high break at max(open, prior high), stop = prior-day low,
  1 ATR, 7% or 0.1 ATR under the entry day's low (owner; the day's low can print after the fill, so flattering), risk `risk` of equity a trade
  (owner: under 0.5%), position cap 25%, no margin, exit = stop or a close under the 50-day (sold at the next open).
"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
from numba import njit
sys.path.insert(0, str(Path(__file__).parent))
from events import prices, EL
COST = 15.0      # basis points a side (ours): $20M+/day mid caps bought at the open


@njit(cache=True)
def basket(O, C, sig, key, last, gate, rf, q, MA, wt, t0, t1, nmax, hold, k, gap, up_only, trail, stop, ma_wait, trim_at, trim_frac, park, gate_exit, cost, reenter, rebal):
    T, N = C.shape; eq = np.ones(T); cash = 1.0; cb = cost / 1e4
    held = np.full(nmax, -1, np.int64); sh = np.zeros(nmax); avg = np.zeros(nmax); lastf = np.zeros(nmax); te = np.zeros(nmax, np.int64); tr = np.zeros(nmax, np.int64)
    pk = np.zeros(nmax); trimmed = np.zeros(nmax, np.bool_); ex = np.zeros(nmax, np.int64); tgt = np.zeros(nmax); inv = np.zeros(nmax); out = np.zeros(nmax)
    pos = np.full(N, -1, np.int64); done = np.full(N, -10**6, np.int64)
    log = np.zeros((60000, 7)); nl = 0; ninv = np.zeros(T); gross = np.zeros(T); turn = np.zeros(T)
    E = 1.0
    for t in range(t0, t1):
        # overnight + day return on idle cash
        if cash > 0:
            cash *= (q[t] / q[t - 1]) if park == 1 else (1 + rf[t - 1] / 252)
        # sells at the open
        for s in range(nmax):
            j = held[s]
            if j < 0: continue
            w = ex[s]
            if gate_exit == 1 and gate[t - 1] == 0 and w == 0: w = 6
            if w > 0:
                px = C[t, j] if w == 5 else O[t, j]
                v = sh[s] * px; cash += v * (1 - cb); out[s] += v * (1 - cb); turn[t] += v
                if nl < 60000:
                    log[nl, 0] = j; log[nl, 1] = te[s]; log[nl, 2] = t; log[nl, 3] = inv[s]; log[nl, 4] = out[s]; log[nl, 5] = w; log[nl, 6] = E; nl += 1
                pos[j] = -1; done[j] = t; held[s] = -1; sh[s] = 0; ex[s] = 0
            elif trim_at > 0 and not trimmed[s] and C[t - 1, j] >= avg[s] * (1 + trim_at):
                v = sh[s] * trim_frac * O[t, j]; cash += v * (1 - cb); out[s] += v * (1 - cb); turn[t] += v; sh[s] *= 1 - trim_frac; trimmed[s] = True
            elif rebal > 0 and t % rebal == 0:
                v = sh[s] * O[t, j]; lim = 1.5 * E / nmax                      # cut back to 1/nmax when a name grows past 1.5x its slot
                if v > lim:
                    d = v - E / nmax; cash += d * (1 - cb); out[s] += d * (1 - cb); turn[t] += d; sh[s] -= d / O[t, j]
        # later tranches
        if k > 1:
            for s in range(nmax):
                j = held[s]
                if j < 0 or tr[s] >= k or t - te[s] < tr[s] * gap: continue
                if up_only == 1 and C[t - 1, j] <= lastf[s]: continue
                if gate[t - 1] == 0: continue
                a = min(tgt[s] / k * E, cash)
                if a <= 1e-9: continue
                px = O[t, j]; n = a * (1 - cb) / px; avg[s] = (avg[s] * sh[s] + px * n) / (sh[s] + n); sh[s] += n; cash -= a; inv[s] += a; lastf[s] = px; tr[s] += 1; turn[t] += a
        # new names, best key first
        free = 0
        for s in range(nmax):
            if held[s] < 0: free += 1
        if free > 0 and gate[t - 1] > 0:
            c = np.where(sig[t - 1])[0]
            if len(c) > 0:
                c = c[np.argsort(-key[t - 1][c])]
                for j in c:
                    if free == 0: break
                    if pos[j] >= 0 or last[j] < t or t - done[j] < reenter or not (O[t, j] > 0): continue
                    a = min(E / nmax * wt[t - 1, j] / k, cash)
                    if a < 0.1 * E / nmax / k: break
                    for s in range(nmax):
                        if held[s] < 0: break
                    px = O[t, j]; held[s] = j; pos[j] = s; sh[s] = a * (1 - cb) / px; avg[s] = px; lastf[s] = px; te[s] = t; tr[s] = 1; pk[s] = px; trimmed[s] = False
                    tgt[s] = wt[t - 1, j] / nmax; inv[s] = a; out[s] = 0; cash -= a; free -= 1; ex[s] = 0; turn[t] += a
        # close: mark, exits for tomorrow
        E = cash; m = 0
        for s in range(nmax):
            j = held[s]
            if j < 0: continue
            c0 = C[t, j]; E += sh[s] * c0; m += 1
            if c0 > pk[s]: pk[s] = c0
            if t > last[j] + 5: ex[s] = 5
            elif hold > 0 and t - te[s] >= hold: ex[s] = 1
            elif trail > 0 and c0 < pk[s] * (1 - trail): ex[s] = 2
            elif stop > 0 and c0 < avg[s] * (1 - stop): ex[s] = 3
            elif ma_wait >= 0 and t - te[s] >= ma_wait and c0 < MA[t, j]: ex[s] = 4
        eq[t] = E; ninv[t] = m; gross[t] = 1 - cash / E; turn[t] /= E
    for s in range(nmax):
        j = held[s]
        if j >= 0 and nl < 60000:
            log[nl, 0] = j; log[nl, 1] = te[s]; log[nl, 2] = t1 - 1; log[nl, 3] = inv[s]; log[nl, 4] = out[s] + sh[s] * C[t1 - 1, j]; log[nl, 5] = 0; log[nl, 6] = E; nl += 1
    return eq, ninv, gross, turn, log[:nl]


@njit(cache=True)
def swing(O, H, L, C, A, on, key, last, gate, rf, q, MA, t0, t1, look, stopk, risk, cap, maxg, park, cost, slip, worst):
    """on[t,j] = sessions since the name was last on the list (0 = tonight). One position a name."""
    T, N = C.shape; eq = np.ones(T); cash = 1.0; cb = cost / 1e4; M = 400
    held = np.full(M, -1, np.int64); sh = np.zeros(M); st = np.zeros(M); en = np.zeros(M); te = np.zeros(M, np.int64); r0 = np.zeros(M); ex = np.zeros(M, np.int64)
    pos = np.full(N, -1, np.int64); log = np.zeros((60000, 7)); nl = 0; gross = np.zeros(T); ninv = np.zeros(T); E = 1.0
    for t in range(t0, t1):
        if cash > 0: cash *= (q[t] / q[t - 1]) if park == 1 else (1 + rf[t - 1] / 252)
        for s in range(M):
            j = held[s]
            if j < 0: continue
            px = 0.0; why = 0
            if ex[s] > 0: px = O[t, j]; why = ex[s]
            elif L[t, j] <= st[s]: px = min(st[s], O[t, j]); why = 1
            if why > 0:
                px -= slip * A[t - 1, j]; v = sh[s] * px; cash += v * (1 - cb); 
                if nl < 60000:
                    log[nl, 0] = j; log[nl, 1] = te[s]; log[nl, 2] = t; log[nl, 3] = (px - en[s]) / r0[s]; log[nl, 4] = sh[s] * (px - en[s]) / E; log[nl, 5] = why; log[nl, 6] = r0[s] / en[s]; nl += 1
                held[s] = -1; pos[j] = -1; ex[s] = 0
        if gate[t - 1] > 0:
            c = np.where((on[t - 1] >= 0) & (on[t - 1] < look))[0]
            if len(c) > 0:
                c = c[np.argsort(-key[t - 1][c])]
                for j in c:
                    if pos[j] >= 0 or last[j] < t: continue
                    if not (H[t, j] > H[t - 1, j]) or not (A[t - 1, j] > 0): continue
                    p = max(O[t, j], H[t - 1, j]) + slip * A[t - 1, j]
                    if stopk == 0: sp = L[t - 1, j]
                    elif stopk == 1: sp = p - A[t - 1, j]
                    elif stopk == 2: sp = p * 0.93
                    else: sp = L[t, j] - 0.1 * A[t - 1, j]
                    d = p - sp
                    if d <= 0.02 * A[t - 1, j]: continue
                    a = min(risk * E / d * p, cap * E)
                    if a > cash: a = cash
                    if a < 0.002 * E: continue
                    if (1 - (cash - a) / E) > maxg: continue
                    for s in range(M):
                        if held[s] < 0: break
                    held[s] = j; pos[j] = s; sh[s] = a * (1 - cb) / p; en[s] = p; st[s] = sp; te[s] = t; r0[s] = d; cash -= a; ex[s] = 0
                    # same day: gap-open fills see the whole day; else stopped only if the close is under the stop (worst=1: any low under it)
                    hit = C[t, j] <= sp or (L[t, j] <= sp and (O[t, j] >= H[t - 1, j] or worst == 1))
                    if hit:
                        px = sp - slip * A[t - 1, j]; cash += sh[s] * px * (1 - cb)
                        if nl < 60000:
                            log[nl, 0] = j; log[nl, 1] = t; log[nl, 2] = t; log[nl, 3] = (px - p) / d; log[nl, 4] = sh[s] * (px - p) / E; log[nl, 5] = 9; log[nl, 6] = d / p; nl += 1
                        held[s] = -1; pos[j] = -1
        E = cash; m = 0
        for s in range(M):
            j = held[s]
            if j < 0: continue
            E += sh[s] * C[t, j]; m += 1
            if t > last[j] + 5: ex[s] = 5
            elif C[t, j] < MA[t, j]: ex[s] = 4
        eq[t] = E; gross[t] = 1 - cash / E; ninv[t] = m
    return eq, ninv, gross, gross, log[:nl]


def stats(eq, dates, t0, t1, rf, q, a=None, b=None):
    a = t0 if a is None else max(t0, dates.searchsorted(pd.Timestamp(a))); b = t1 if b is None else min(t1, dates.searchsorted(pd.Timestamp(b)))
    e = eq[a - 1 if a > t0 else a:b] / eq[a - 1 if a > t0 else a]; r = e[1:] / e[:-1] - 1; n = len(r) / 252
    k = q[b - len(e):b]; qr = k[1:] / k[:-1] - 1; f = rf[b - len(e):b - 1] / 252
    dd = e / np.maximum.accumulate(e) - 1; cagr = e[-1] ** (1 / n) - 1; beta = np.cov(r - f, qr - f)[0, 1] / np.var(qr - f); 
    al = ((r - f).mean() - beta * (qr - f).mean()) * 252
    w = e[252:] / e[:-252] - 1 if len(e) > 260 else np.array([np.nan])
    under = 0; m = 0
    for x in dd: under = under + 1 if x < 0 else 0; m = max(m, under)
    return dict(cagr=cagr * 100, dd=dd.min() * 100, mar=cagr / -dd.min(), sharpe=(r - f).mean() / r.std() * 252 ** .5, ulcer=np.sqrt((dd ** 2).mean()) * 100, beta=beta, alpha=al * 100, worst12=w.min() * 100, under=m / 252)


class World:
    def __init__(s, panel="wide"):
        s.panel = panel; s.m, s.O, s.H, s.L, s.C, s.last = prices(panel); s.dates = pd.DatetimeIndex(s.m["dates"]); s.T, s.N = s.C.shape
        s.q = s.C[:, s.m["names"].index("QQQ")].astype(float); s.spy = s.C[:, s.m["names"].index("SPY")].astype(float); s.F = lambda k: np.load(EL / f"feat_{panel}/{k}.npy")
        s.pts = s.F("pts"); s.z = s.F("z"); s.mk = pd.read_pickle(EL / f"mkt_{panel}.pkl")
        rf = pd.read_pickle(EL / "wide_meta.pkl"); s.rf = pd.Series(rf["rf"], index=rf["dates"]).reindex(s.dates).ffill().fillna(0).to_numpy(); s.rf = np.where(s.rf > .5, s.rf / 100, s.rf)
        s._ma = {}; s.one = np.ones((1, 1), np.float32); s.g1 = np.ones(s.T); s.ones = np.ones_like(s.C)

    def ma(s, n):
        if n not in s._ma: s._ma[n] = pd.DataFrame(s.C).rolling(n, min_periods=n).mean().to_numpy(np.float32)
        return s._ma[n]

    def atr(s):
        if "A" not in s._ma:
            pc = np.vstack([s.C[:1], s.C[:-1]]); tr = np.maximum(s.H - s.L, np.maximum(abs(s.H - pc), abs(s.L - pc)))
            s._ma["A"] = pd.DataFrame(tr).ewm(alpha=1 / 14, adjust=False, min_periods=14).mean().to_numpy(np.float32)
        return s._ma["A"]

    def t(s, d): return max(260, s.dates.searchsorted(pd.Timestamp(d)))

    def run(s, sig=None, key=None, gate=None, wt=None, start="2003-01-02", end=None, nmax=30, hold=126, k=1, gap=5, up_only=0, trail=0., stop=0., ma=0, ma_wait=-1, trim_at=0., trim_frac=.33, park=0, gate_exit=0, cost=COST, reenter=21, rebal=0):
        t0 = s.t(start); t1 = s.T if end is None else s.t(end)
        return (*basket(s.O, s.C, s.pts >= 5 if sig is None else sig, s.z if key is None else key, s.last, s.g1 if gate is None else gate.astype(float), s.rf, s.q, s.ma(ma) if ma else s.C, s.ones if wt is None else wt, t0, t1,
                        nmax, hold, k, gap, up_only, trail, stop, ma_wait if ma else -1, trim_at, trim_frac, park, gate_exit, cost, reenter, rebal), t0, t1)
