"""fallen_leader_rules.py — LIVE rule for the fallen-leader / second-wave edge (next/edges, 2026-12-24). Thresholds OURS.

What the nightly job computes for each radar name from what it already has (Yahoo daily OHLCV ~2 years, the app's RS
rating 1-99 history for the last ~252 sessions, QQQ bars):

  An EX-LEADER COMEBACK fires today (session t) when ALL hold:
   1. peak  P = the highest close of the last 252 sessions (session p); today's close is still below P.
   2. ex-leader: some session k in [max(p-126, t-251), p] was a "leader day": liquid (50-day avg $ volume >= $20M and
      close >= $5), RS >= 90 and the close at its 252-session closing high.
   3. fell hard: the lowest close since p is >= 35% under P.
   4. lost leadership: RS < 50 on some session from p up to yesterday.
   5. trigger today (each fires once per fall: only the first one since the post-peak low counts):
        "rs80"  RS crosses up through 80 (RS[t] >= 80 and RS[t-1] < 80)          <- the card's trigger (cleaner, see REPORT)
        "ma200" close crosses back above the 200SMA (C[t] > SMA200[t] and C[t-1] <= SMA200[t-1])
   6. liquid today.
   Tape tag (shown, not required): QQQ close above its 200SMA.
  The NEVER-LEADER control (for the card's baseline) is the same rule with "no leader day in the last 252 sessions".

`signal(C, H, L, V, RS, qqq_c)` takes 1-D numpy arrays for ONE name (oldest first, last element = today) and returns a
dict for today. `scan(...)` is the same logic for every bar (numba; used to validate the live rule on 10 years).
Self-check: python3 -I fallen_leader_rules.py   (compares signal() at random bars with scan() on the panel)
"""

# Repo copy (2026-12-24, LEADER-EDGES): paths go through LG_ROOT (default /mnt/project-files/leader-greens, the study's
# folder); the repo's scripts/leader_greens (lg_core.py) and this folder are on sys.path, so the scripts run from a checkout
# once LG_ROOT holds the panel (panel/*.parquet) and the opt2 / opt3 / opt4 outputs. Outputs go to $LG_ROOT/next/edges.
import os as _os, sys as _sys  # noqa: E401,E402
LG_ROOT = _os.environ.get("LG_ROOT", "/mnt/project-files/leader-greens")
_sys.path[:0] = [_os.path.dirname(_os.path.abspath(__file__)), _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), ".."),
                 LG_ROOT + "/code"]

import numpy as np

DEPTH = 0.35       # ours
LOOK = 252         # peak window = RS history the app holds (ours)
LEAD_PRE = 126     # leader day within 126 sessions before the peak (as option 4)
RS_LEADER, RS_LOST, RS_TRIG = 90, 50, 80
LIQ_DV, LIQ_PX = 20e6, 5.0


def _sma(x, n):
    x = np.asarray(x, float)
    out = np.full(len(x), np.nan)
    if len(x) >= n:
        ok = np.isfinite(x)
        cs = np.cumsum(np.insert(np.where(ok, x, 0.0), 0, 0.0))
        cn = np.cumsum(np.insert(ok.astype(float), 0, 0.0))
        s = (cs[n:] - cs[:-n]) / n
        full = (cn[n:] - cn[:-n]) == n
        out[n - 1:] = np.where(full, s, np.nan)
    return out


def signal(C, H, L, V, RS, qqq_c=None):
    """Live read for the last bar of one name. Arrays 1-D, oldest first; RS may be NaN where the app has none."""
    C = np.asarray(C, float); V = np.asarray(V, float); RS = np.asarray(RS, float)
    t = len(C) - 1
    out = dict(fires=False, trigger=None, ex_leader=False, depth=np.nan, peak=np.nan, tape_up=None)
    if t < LOOK + 1:
        return out
    dv50 = _sma(C * V, 50)
    liq = (dv50 >= LIQ_DV) & (C >= LIQ_PX)
    hi252 = np.array([np.nanmax(C[max(0, k - 251):k + 1]) if k >= 199 else np.nan for k in range(len(C))])
    s200 = _sma(C, 200)
    w0 = t - LOOK + 1
    p = w0 + int(np.argmax(C[w0:t + 1]))
    P = C[p]
    out["peak"] = P
    if qqq_c is not None:
        q = np.asarray(qqq_c, float); qs = _sma(q, 200)
        out["tape_up"] = bool(q[-1] > qs[-1])
    if not (C[t] < P) or p >= t:
        return out
    lo_rel = int(np.argmin(C[p:t + 1])); lo_i = p + lo_rel
    depth = 1 - C[lo_i] / P
    out["depth"] = depth
    k0 = max(p - LEAD_PRE, w0)
    ks = np.arange(k0, p + 1)
    lead = liq[ks] & (RS[ks] >= RS_LEADER) & (C[ks] >= hi252[ks])
    out["ex_leader"] = bool(np.nansum(lead) > 0)
    lost = np.nanmin(RS[p:t]) < RS_LOST if t > p else False
    if depth < DEPTH or not lost or not liq[t]:
        return out
    # first trigger since the low
    seg = np.arange(max(lo_i + 1, 1), t + 1)
    if len(seg) == 0:
        return out
    x80 = (RS[seg] >= RS_TRIG) & (RS[seg - 1] < RS_TRIG)
    x200 = (C[seg] > s200[seg]) & (C[seg - 1] <= s200[seg - 1])
    if x80[-1] and x80.sum() == 1:
        out.update(trigger="rs80")
    elif x200[-1] and x200.sum() == 1:
        out.update(trigger="ma200")
    out["fires"] = out["trigger"] is not None
    return out


try:
    from numba import njit

    @njit(cache=True)
    def _scan(C, RS, liq, hi252, s200, t0):
        """per ticker-major arrays (m x n): returns codes (m x n): bit0 rs80 fires, bit1 ma200 fires, bit2 ex_leader,
        bit3 never-leader (no leader day in the last 252); depth in a float array."""
        m, n = C.shape
        code = np.zeros((m, n), np.int8)
        dep = np.full((m, n), np.nan)
        for j in range(m):
            c = C[j]; r = RS[j]
            for t in range(max(t0, LOOK + 1), n):
                if not np.isfinite(c[t]) or not liq[j, t]:
                    continue
                w0 = t - LOOK + 1
                p = w0; P = c[w0]
                for k in range(w0, t + 1):
                    if c[k] > P:
                        P = c[k]; p = k
                if not (c[t] < P) or p >= t:
                    continue
                lo = c[p]; lo_i = p
                for k in range(p, t + 1):
                    if c[k] < lo:
                        lo = c[k]; lo_i = k
                d = 1 - lo / P
                if d < DEPTH:
                    continue
                lost = False
                for k in range(p, t):
                    if r[k] < RS_LOST:
                        lost = True
                        break
                if not lost:
                    continue
                k0 = max(p - LEAD_PRE, w0)
                exl = False
                for k in range(k0, p + 1):
                    if liq[j, k] and r[k] >= RS_LEADER and c[k] >= hi252[j, k]:
                        exl = True
                        break
                anylead = False
                for k in range(w0, t + 1):
                    if liq[j, k] and r[k] >= RS_LEADER and c[k] >= hi252[j, k]:
                        anylead = True
                        break
                n80 = 0; n200 = 0; f80 = False; f200 = False
                for k in range(max(lo_i + 1, 1), t + 1):
                    a = r[k] >= RS_TRIG and r[k - 1] < RS_TRIG
                    b = c[k] > s200[j, k] and c[k - 1] <= s200[j, k - 1]
                    n80 += a; n200 += b
                    if k == t:
                        f80 = a; f200 = b
                cd = 0
                if f80 and n80 == 1:
                    cd |= 1
                elif f200 and n200 == 1:
                    cd |= 2
                if cd == 0:
                    continue
                if exl:
                    cd |= 4
                if not anylead:
                    cd |= 8
                code[j, t] = cd
                dep[j, t] = d
        return code, dep
except ImportError:  # the live job only needs signal()
    _scan = None


def scan(D, t0=0):
    C = np.ascontiguousarray(D["C"].to_numpy(float).T)
    RS = np.ascontiguousarray(D["RS"].to_numpy(float).T)
    liq = np.ascontiguousarray(D["liq"].to_numpy(bool).T)
    hi = np.ascontiguousarray(D["hi252"].to_numpy(float).T)
    s200 = np.ascontiguousarray(D["s200"].to_numpy(float).T)
    return _scan(C, RS, liq, hi, s200, t0)


def _selfcheck():
    import sys
    sys.path.insert(0, LG_ROOT + "/next/edges")
    import common as c
    D = c.load_D()
    s200 = D["C"].rolling(200, min_periods=200).mean()
    D = dict(D); D["s200"] = s200
    code, dep = scan(D)
    rng = np.random.default_rng(3)
    jj, tt = np.nonzero(code > 0)
    pick = rng.choice(len(jj), 150, replace=False)
    neg_j = rng.integers(0, code.shape[0], 150); neg_t = rng.integers(600, code.shape[1], 150)
    bad = 0
    Cn, Vn, RSn = D["C"].to_numpy(float), D["V"].to_numpy(float), D["RS"].to_numpy(float)
    for j, t in list(zip(jj[pick], tt[pick])) + list(zip(neg_j, neg_t)):
        sl = slice(max(0, t - 503), t + 1)  # 2 years of bars, as the app holds
        rs = RSn[sl, j].copy(); rs[:-253] = np.nan  # the app's RS history covers ~the last 252 sessions
        s = signal(Cn[sl, j], None, None, Vn[sl, j], rs)
        want = int(code[j, t])
        got = (1 if s["trigger"] == "rs80" else 2 if s["trigger"] == "ma200" else 0) | (4 if (s["fires"] and s["ex_leader"]) else 0)
        if (want & 7) != got:
            bad += 1
            print("mismatch", D["C"].columns[j], D["C"].index[t].date(), want, got, s)
    print(f"self-check: {len(pick)} firing bars + 150 random bars, mismatches {bad}")
    return bad


if __name__ == "__main__":
    _selfcheck()
