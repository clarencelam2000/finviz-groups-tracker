"""build_outcomes.py (step 1): what every liquid name did next, as sessions x names arrays, so any list or sort can be scored in seconds.

Row t = decision at the close of t. Entries happen on day t+1 (list known the night before):
  R_pl_*  prior-day-high break: filled at max(open, prior high), stop = the prior day's low (owner's stop option)
  R_1a_*  same fill, stop 1 ATR under it (ATR known the night before)
  R_ur_*  undercut and rally of the prior day's low, bought at the close, stop 0.1 ATR under that day's low (OWNER)
  _s50 = out at the first close under the 50-day; _t60 = out after 60 sessions. Slippage 0.02 ATR a side. A stop gapped through fills
  at the open. A break day whose low also touches the stop counts as stopped (harsh: the order inside the day isn't known).
Forward returns: next open to the close h sessions later, dividends in, minus QQQ (x21..x252), and raw f252. dbl = a close at 2x the
next open within 252 sessions; dn30 = a close 30% under it within 126. A delisted name keeps its last price.
Rerun: python3 -I build_outcomes.py   (~1 min) -> $EL/vars/*.npy"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from core import *  # noqa: F403


@njit(cache=True)
def sim(i, first, en, st, a0, O, H, L, C, S, x):
    cost = 2 * SLIP * a0
    risk = en - st + cost
    n = len(C)
    last = i
    for k in range(first, min(n, i + 251)):
        if not np.isfinite(C[k]):
            continue
        last = k
        if L[k] <= st:
            px = min(st, O[k]) if k > i else st
            return (px - en - cost) / risk
        if k == i:
            continue
        if x == 0 and np.isfinite(S[k]) and C[k] < S[k]:
            return (C[k] - en - cost) / risk
        if x == 1 and k - i >= 60:
            return (C[k] - en - cost) / risk
    return (C[last] - en - cost) / risk


@njit(cache=True, parallel=True)
def entries(O, H, L, C, A, S, liq):
    n, t = C.shape
    out = np.full((6, n, t), np.nan, np.float32)
    for j in prange(n):
        o, h, lo, c, a, s = O[j], H[j], L[j], C[j], A[j], S[j]
        for i in range(1, t - 1):
            if not liq[j, i] or not (a[i] > 0) or not np.isfinite(c[i + 1]):
                continue
            k = i + 1
            if h[k] > h[i]:
                en = max(o[k], h[i])
                for b, st in ((0, lo[i]), (2, en - a[i])):
                    if en - st > 0:
                        out[b, j, i] = sim(k, k, en, st, a[i], o, h, lo, c, s, 0)
                        out[b + 1, j, i] = sim(k, k, en, st, a[i], o, h, lo, c, s, 1)
            if lo[k] < lo[i] and c[k] > lo[i]:
                st = lo[k] - BUF * a[k]
                out[4, j, i] = sim(k, k + 1, c[k], st, a[k], o, h, lo, c, s, 0)
                out[5, j, i] = sim(k, k + 1, c[k], st, a[k], o, h, lo, c, s, 1)
    return out


if __name__ == "__main__":
    C0 = np.asarray(raw("C"))
    C = pd.DataFrame(C0).ffill().to_numpy(np.float32)
    O, H, L = (np.where(np.isfinite(raw(k)), raw(k), C).astype(np.float32) for k in "OHL")
    pc = np.vstack([C[:1], C[:-1]])
    tr = np.maximum(H - L, np.maximum(abs(H - pc), abs(L - pc)))
    np.save(WK / "TRG.npy", tr)
    for n in (10, 14, 20, 50):
        A = pd.DataFrame(np.where(np.isfinite(pc), tr, np.nan)).ewm(alpha=1 / n, adjust=False, min_periods=n).mean().to_numpy(np.float32)
        np.save(WK / f"A{n}.npy", A)
        if n == 14:
            A14 = A
    s50 = roll(C, 50)
    np.save(WK / "s50.npy", s50)
    liq = np.asarray(feat("liq"))
    tt = lambda X: np.ascontiguousarray(X.T)  # noqa: E731
    R = entries(tt(O), tt(H), tt(L), tt(C), tt(A14), tt(s50), tt(liq))
    for b, k in enumerate(("R_pl_s50", "R_pl_t60", "R_1a_s50", "R_1a_t60", "R_ur_s50", "R_ur_t60")):
        np.save(WK / f"{k}.npy", R[b].T)
        v = R[b].T[t0:]
        print(k, "trades", int(np.isfinite(v).sum()), "mean R", round(float(np.nanmean(v)), 3), "win", round(float((v > 0).sum() / np.isfinite(v).sum()), 3))
    del R
    F = np.asarray(raw("TR"))
    CT, OT = C * F, O * F
    q = CT[:, IX["QQQ"]].astype(float)
    qo = OT[:, IX["QQQ"]].astype(float)
    b = np.full_like(CT, np.nan)
    b[:-1] = OT[1:]
    b = np.where(liq, b, np.nan)
    bq = np.r_[qo[1:], np.nan]
    for h in (21, 63, 126, 252):
        f = np.full_like(CT, np.nan)
        f[:-h] = CT[h:]
        f = f / b - 1
        g = np.r_[q[h:], np.full(h, np.nan)] / bq - 1
        np.save(WK / f"x{h}.npy", (f - g[:, None]).astype(np.float32))
        if h == 252:
            np.save(WK / "f252.npy", f.astype(np.float32))

    def fwd(X, n, fn):
        r = pd.DataFrame(X[::-1]).rolling(n, min_periods=1)
        Z = getattr(r, fn)().to_numpy(np.float32)[::-1]
        return np.vstack([Z[1:], np.full((1, N), np.nan, np.float32)])
    d = np.where(np.isfinite(b), fwd(CT, 252, "max") / b >= 2, np.nan).astype(np.float32)
    d[-253:] = np.nan
    np.save(WK / "dbl.npy", d)
    d = np.where(np.isfinite(b), fwd(CT, 126, "min") / b <= 0.7, np.nan).astype(np.float32)
    d[-127:] = np.nan
    np.save(WK / "dn30.npy", d)
    print("done")
