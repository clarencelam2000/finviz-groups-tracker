"""account_engine.py (VARS-BIGCAP-ACCOUNT, 2026-12-28): the daily account behind bigcap_account.py and calm_growers.py, with no data
imports so tests can run it on made-up prices (tests/test_vars_bigcap_account.py). All rules OURS:
QQQ base (or T-bill cash), slices of `w` of the account bought at the next open after a list night, up to `k` names; a stop `stop`
under the entry checked on the day's low (filled at the open when it opens under); exits at the next open after the exit rule fires;
a name that stops trading is sold at its last close; 15 bp a side on stocks, 2 bp on QQQ; idle money back into QQQ at the close."""
import numpy as np
import pandas as pd
from numba import njit

COST, QCOST = 0.0015, 0.0002


@njit(cache=True)
def run(O, H, L, C, q_o, q_c, rf, base_q, elig, key, exitm, last, a0, a1, w, k, stop, cap, step, minhold, seed):
    """daily account. elig/exitm/key are read at the close of i-1 and acted on at the open of i.
    seed >= 0: pick at random among eligible names instead of by key (luck runs)."""
    if seed >= 0:
        np.random.seed(seed)
    t, m = C.shape
    sh = np.zeros(m)
    held = np.zeros(m, np.bool_)
    ent_i = np.zeros(m, np.int64)
    ent_v = np.zeros(m)
    ent_e = np.zeros(m)
    stp = np.zeros(m)
    qs = 1.0 / q_c[a0 - 1] if base_q else 0.0
    cash = 0.0 if base_q else 1.0
    E = np.ones(a1 - a0)
    X = np.zeros(a1 - a0)
    NH = np.zeros(a1 - a0)
    MX = np.zeros(a1 - a0)
    log = np.zeros((200000, 7))
    nl = 0
    turn = 0.0
    for i in range(a0, a1):
        # value at the open
        vo = cash + qs * q_o[i]
        for j in range(m):
            if held[j]:
                px = O[i, j] if (i <= last[j] and O[i, j] > 0) else C[min(i - 1, last[j]), j]
                vo += sh[j] * px
        # exits decided last night (or the name stopped trading)
        for j in range(m):
            if not held[j]:
                continue
            gone = i > last[j]
            if gone or (exitm[i - 1, j] and i - ent_i[j] >= minhold):
                px = C[last[j], j] if gone else (O[i, j] if O[i, j] > 0 else C[i - 1, j])
                v = sh[j] * px * (1 - COST)
                cash += v
                turn += v / vo
                log[nl, 0] = j; log[nl, 1] = ent_i[j]; log[nl, 2] = i; log[nl, 3] = v / ent_v[j] - 1; log[nl, 4] = (v - ent_v[j]) / ent_e[j]; log[nl, 5] = 1; log[nl, 6] = q_o[i] / q_o[ent_i[j]] - 1
                nl += 1
                held[j] = False
                sh[j] = 0.0
        # buys
        if (i - a0) % step == 0:
            nh = 0
            for j in range(m):
                if held[j]:
                    nh += 1
            room = k - nh
            if room > 0:
                cand = np.empty(m, np.int64)
                sc = np.empty(m)
                nc = 0
                for j in range(m):
                    if (not held[j]) and elig[i - 1, j] and i <= last[j] and O[i, j] > 0 and np.isfinite(key[i - 1, j]):
                        cand[nc] = j
                        sc[nc] = np.random.random() if seed >= 0 else -key[i - 1, j]
                        nc += 1
                o = np.argsort(sc[:nc])
                for z in range(min(room, nc)):
                    j = cand[o[z]]
                    amt = w * vo
                    avail = cash + qs * q_o[i] * (1 - QCOST) if base_q else cash
                    if avail < amt * 0.5:
                        break
                    amt = min(amt, avail)
                    if base_q:
                        need = amt - cash
                        if need > 0:
                            qs -= need / (q_o[i] * (1 - QCOST))
                            cash += need
                    cash -= amt
                    sh[j] = amt * (1 - COST) / O[i, j]
                    held[j] = True
                    ent_i[j] = i
                    ent_v[j] = amt
                    ent_e[j] = vo
                    stp[j] = O[i, j] * (1 - stop) if stop > 0 else -1.0
                    turn += amt / vo
        # stops inside the day
        for j in range(m):
            if held[j] and stop > 0 and i <= last[j] and L[i, j] > 0 and L[i, j] <= stp[j]:
                px = min(O[i, j], stp[j]) if (i > ent_i[j] and O[i, j] > 0) else stp[j]
                v = sh[j] * px * (1 - COST)
                cash += v
                turn += v / vo
                log[nl, 0] = j; log[nl, 1] = ent_i[j]; log[nl, 2] = i; log[nl, 3] = v / ent_v[j] - 1; log[nl, 4] = (v - ent_v[j]) / ent_e[j]; log[nl, 5] = 2; log[nl, 6] = q_c[i] / q_o[ent_i[j]] - 1
                nl += 1
                held[j] = False
                sh[j] = 0.0
        # close: idle money back into QQQ (or earns the T-bill rate)
        if base_q and cash > 0:
            qs += cash * (1 - QCOST) / q_c[i]
            cash = 0.0
        elif not base_q:
            cash *= 1 + rf[i] / 252
        v = cash + qs * q_c[i]
        ps = 0.0
        mx = 0.0
        nh = 0
        for j in range(m):
            if held[j]:
                pv = sh[j] * C[min(i, last[j]), j]
                ps += pv
                v += pv
                nh += 1
        for j in range(m):
            if held[j]:
                f = sh[j] * C[min(i, last[j]), j] / v
                if f > mx:
                    mx = f
                # trim a position that grew past the cap back to the cap at the close (0 = never)
                if cap > 0 and f > cap:
                    cut = (f - cap) * v / C[min(i, last[j]), j]
                    sh[j] -= cut
                    got = cut * C[min(i, last[j]), j] * (1 - COST)
                    if base_q:
                        qs += got * (1 - QCOST) / q_c[i]
                    else:
                        cash += got
                    turn += got / v
                    log[nl, 0] = j; log[nl, 1] = ent_i[j]; log[nl, 2] = i; log[nl, 3] = 0; log[nl, 4] = 0; log[nl, 5] = 3
                    nl += 1
        E[i - a0] = v
        X[i - a0] = ps / v
        NH[i - a0] = nh
        MX[i - a0] = mx
    return E, X, NH, MX, log[:nl], turn


def stats(e, d, qe=None):
    r = np.r_[0, e[1:] / e[:-1] - 1]
    y = d.year.to_numpy()

    def cg(mask):
        rr = r[mask]
        return (np.prod(1 + rr) ** (252 / max(mask.sum(), 1)) - 1) * 100

    eq = np.cumprod(1 + r)
    dd = (eq / np.maximum.accumulate(eq) - 1).min() * 100
    o = dict(cagr=cg(y > 0), dd=dd, mar=cg(y > 0) / -dd, sharpe=r.mean() / r.std() * 252 ** .5)
    for a, b in ((2003, 2012), (2013, 2017), (2018, 2021), (2022, 2026), (2003, 2014), (2015, 2026)):
        o[f"{a}-{str(b)[2:]}"] = cg((y >= a) & (y <= b))
    o["no2020"] = cg(y != 2020)
    o["2003-23"] = cg(y <= 2023)
    o["2024-26"] = cg(y >= 2024)
    o["2015-23"] = cg((y >= 2015) & (y <= 2023))
    o["2018-26"] = cg(y >= 2018)
    if qe is not None:
        qr = np.r_[0, qe[1:] / qe[:-1] - 1]
        ya = pd.DataFrame(dict(y=y, a=r, q=qr)).groupby("y").agg(lambda s: np.prod(1 + s) - 1)
        o["yrs_ahead"] = f"{int((ya.a > ya.q).sum())}/{len(ya)}"
        o["excess"] = o["cagr"] - cg_q(qe, y)
    return o


def cg_q(qe, y):
    r = np.r_[0, qe[1:] / qe[:-1] - 1]
    return (np.prod(1 + r) ** (252 / len(r)) - 1) * 100
