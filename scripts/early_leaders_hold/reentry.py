"""reentry.py — sell and buy back: exits x re-entries on held leaders, judged by the median path of a position (HOLD-REENTRY, 2026-12-25). Rules, cuts and grid are OURS.

Asked by the owner on the holding doc: "What if we reenter? Allow reentries? Explore various exit and re-entry options?" and "maybe more regarding median path for position trading rather than R".

UNIT   a campaign: one name from its first night on a list (63 sessions off it before), bought at the next open and followed for 252 sessions.
LISTS  early      5-6 of the six early-leader points                     washout  the same with the industry in the top 40% by 200-day trend, while the washout switch is on
       new        first RS 90+ close in 63 sessions, at a 252-day high   second   a stock that was RS 90+ at a 252-day high, fell 35%+ and lost RS 50: its first close back over the 200-day
POLICY an exit and a re-entry, both read at a close and done at the next open. Out of the stock the money sits in QQQ, so being out is never free money or dead money.
JUDGED (fixed before the grid was run) 1. the median campaign against QQQ over the same sessions, and against just holding; 2. how many campaigns beat QQQ; 3. the median worst fall;
       4. how many of the names that doubled are still caught. Two eras, 2003-14 and 2015-26: chosen on one, read on the other. Placebo: other industries' trend ranks, so as many days out, at the wrong times.
Rerun, each about a minute (sweep 3): EL=<panel> OUT=<folder> python3 reentry.py grid | transfer | industry | matched | sweep | pick | accounts | checks | now
       in that order, after build_wide_panel, patch_ended and `signals wide`; `checks` also needs the trades that scripts/dated_universe/checklist.py keeps (see checks()). Writes $OUT/reentry_*.csv; the small ones are kept in knowledge/hold_reentry/.
"""
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit, prange

sys.path.insert(0, str(Path(__file__).parent))
from account import World, COST, stats   # noqa: E402
from episodes import switch              # noqa: E402

OUT = Path(os.environ.get("OUT", "/mnt/project-files/early-leaders/reentry"))
ROOT = Path(__file__).resolve().parents[2]
H, SPLIT = 252, "2015-01-01"
STATE_EXITS = {"trail 15%": (1, .15), "trail 20%": (1, .20), "trail 25%": (1, .25), "trail 30%": (1, .30), "trail 40%": (1, .40), "20% under cost": (2, .20), "10% under cost": (2, .10), "4 ATR off the high": (3, 4.), "6 ATR off the high": (3, 6.)}
STATE_BACK = {"over the price sold at": 1, "half the fall won back": 2, "10 sessions later": 3, "21 sessions later": 4}


def lag(X, k):
    out = np.zeros_like(X)
    out[k:] = X[:-k]
    return out


def signals(W):
    """{exit name: close condition}, {re-entry name: close condition}, all sessions x names, known at that close."""
    F, C = W.F, W.C
    m = {n: W.ma(n) for n in (10, 21, 50, 100, 200)}
    with np.errstate(invalid="ignore"):
        over = {n: C > m[n] for n in m}
        RS, grs, peers = F("RS"), F("grs"), F("peers")
        hi = {n: C >= pd.DataFrame(C).rolling(n, min_periods=n).max().to_numpy(np.float32) for n in (20, 50, 252)}
        lo10 = lag(pd.DataFrame(W.L).rolling(10, min_periods=5).min().to_numpy(np.float32), 1)
        rl = C / W.spy[:, None].astype(np.float32)
        rl50 = pd.DataFrame(rl).rolling(50, min_periods=50).mean().to_numpy(np.float32)
        ext = (C - m[50]) / W.atr()
        q200, q50 = (W.mk.qqq > W.mk.q200).to_numpy()[:, None], (W.mk.qqq > W.mk.q50).to_numpy()[:, None]
        up50 = m[50] > lag(m[50], 10)
        ex = {f"close under the {n}-day": ~over[n] & np.isfinite(m[n]) for n in (21, 50, 100, 200)}
        ex |= {"2 closes under the 50-day": ~over[50] & ~lag(over[50], 1) & np.isfinite(m[50]), "under the 50-day and RS under 70": ~over[50] & (RS < 70), "RS under 70": RS < 70, "RS under 50": RS < 50,
               "RS line under its 50-day": rl < rl50, "industry out of the top half": grs < .5, "QQQ under its 200-day": np.broadcast_to(~q200, C.shape), "QQQ under its 50-day": np.broadcast_to(~q50, C.shape),
               "under the 50-day with QQQ under its 50-day": ~over[50] & ~q50, "7 ATR over the 50-day": ext >= 7, "10 ATR over the 50-day": ext >= 10}
        ur = (W.L < lo10) & (C > lo10)
        bk = {"over the 10-day": over[10], "over the 21-day": over[21], "over the 50-day": over[50], "over a rising 50-day": over[50] & up50, "over the 200-day": over[200], "20-day high": hi[20], "50-day high": hi[50], "252-day high": hi[252],
              "RS 80+": over[21] & (RS >= 80), "RS 90+": over[21] & (RS >= 90), "over the 50-day, RS 80+": over[50] & (RS >= 80), "over the 50-day, 3+ industry peers at RS 90": over[50] & (peers >= 3), "over the 50-day, industry top 30%": over[50] & (grs >= .7),
              "over the 50-day, RS 80+, 3+ peers": over[50] & (RS >= 80) & (peers >= 3), "RS line at a 63-day high": F("rsnew63").astype(bool), "RS line high before price": F("rslead63").astype(bool),
              "on the early list again": W.pts >= 5, "over the 50-day with QQQ over its 50-day": over[50] & q50, "undercut of the 10-day low, over the 200-day": ur & over[200], "undercut of the 10-day low": ur,
              "back near the 21-day (within 1 ATR), over the 50-day": over[50] & (np.abs(C - m[21]) <= W.atr()),
              "health 2+": ((C >= 1.1 * m[200]).astype(np.int8) + (peers >= 3) + over[50] - (C < m[200]) - (RS < 80)) >= 2}
    return ex, bk


def lists(W):
    """{list name: on it that night?}, sessions x names; a renamed company counts once."""
    F, C = W.F, W.C
    RS, grs, liq = F("RS"), F("grs"), F("liq").astype(bool)
    hi = pd.DataFrame(C).rolling(252, min_periods=200).max().to_numpy(np.float32)
    s200, early = W.ma(200), W.pts >= 5
    top = liq & (RS >= 90) & (C >= hi)
    S = {"early": early, "washout": early & (grs >= .6) & switch(W)[:, None], "new": top, "second": np.zeros_like(top)}
    for j in range(W.N):                                    # second wave: peak at RS 90+, 35%+ fall with RS under 50, then the first close back over the 200-day
        t = np.where(top[:, j])[0]
        if not len(t):
            continue
        pk, fell, was = 0., False, -1
        for k in range(t[0], W.T):
            c = C[k, j]
            if not np.isfinite(c):
                continue
            if top[k, j]:
                pk, fell, was = c, False, k
            elif was >= 0 and k - was <= 756:
                fell = fell or (c < .65 * pk and RS[k, j] < 50)
                if fell and c > s200[k, j] and liq[k, j]:
                    S["second"][k, j], was = True, -1
    old = [W.m["names"].index(a) for a in json.loads((ROOT / "knowledge" / "dated_universe" / "aliases.json").read_text()) if a in W.m["names"]]
    for s in S.values():
        s[:, old] = False
    return S


def campaigns(W):
    """[(list, night, name)] : first night on each list after 63 sessions off it."""
    rows = []
    for nm, s in lists(W).items():
        prev = pd.DataFrame(s).rolling(63, min_periods=1).max().to_numpy()
        prev = np.vstack([np.zeros((1, W.N)), prev[:-1]])
        t, j = np.where(s & ~(prev > 0))
        ok = (t >= W.t("2003-01-02")) & (t + 1 + H < W.T)
        rows += [(nm, a, b) for a, b in zip(t[ok], j[ok]) if W.O[a + 1, b] > 0]
    return pd.DataFrame(rows, columns=["list", "t", "j"])


@njit(parallel=True, cache=True)
def play(O, C, A, q, last, t0, jj, X, B, xk, xv, bk, H, cost):
    """One policy on every campaign. X, B: exit and re-entry conditions (sessions x names); xk/xv, bk: the ones that depend on the trade itself.
    -> final value, value against QQQ, worst fall from its own high, sessions in the stock, buys, best close since the first buy."""
    n = len(t0)
    R = np.zeros((n, 6))
    cb = 1 - cost / 1e4
    for i in prange(n):
        t, j = t0[i], jj[i]
        e = t + 1
        v, inn, px, peak = cb, True, O[e, j], O[e, j]       # v = money; while in the stock it moves with the stock
        ref, top, dd, days, buys, best, sold, low, lastv = O[e, j], 1., 0., 0, 1, 1., 0., 0., cb
        out_at, todo = 0, 0
        for k in range(e, e + H):
            if todo == 1:                                   # sold at this open
                v = v * O[k, j] / ref * cb
                sold, low, out_at, inn, todo, ref = O[k, j], O[k, j], k, False, 0, q[k - 1]
            elif todo == 2 and O[k, j] > 0 and last[j] >= k:
                v = v * q[k - 1] / ref * cb                 # QQQ to the close before, then the stock from the open
                inn, px, peak, ref, todo = True, O[k, j], O[k, j], O[k, j], 0
                buys += 1
            c = C[k, j]
            if inn:
                days += 1
                m = v * c / ref
                if c > peak:
                    peak = c
                x = X[k, j] if xk == 0 else (c < peak * (1 - xv) if xk == 1 else (c < px * (1 - xv) if xk == 2 else c < peak - xv * A[k, j]))
                if x or k > last[j] + 5:
                    todo = 1
            else:
                m = v * q[k] / ref
                if c < low:
                    low = c
                b = B[k, j] if bk == 0 else (c > sold if bk == 1 else (c >= low + .5 * (peak - low) if bk == 2 else (k - out_at >= 9 if bk == 3 else k - out_at >= 20)))
                x = X[k, j] if xk == 0 else False
                if b and not x and bk >= 0 and k <= last[j]:
                    todo = 2
            if m > top:
                top = m
            if m / top - 1 < dd:
                dd = m / top - 1
            if c / O[e, j] > best:
                best = c / O[e, j]
            lastv = m
        R[i, 0], R[i, 1], R[i, 2], R[i, 3], R[i, 4], R[i, 5] = lastv - 1, lastv / (q[e + H - 1] / q[e - 1]) - 1, dd, days, buys, best
    return R


def score(R, hold, era):
    """PURE. One policy on one list and era: medians first."""
    r, h = R[era], hold[era]
    dbl = h[:, 5] >= 2
    return dict(n=len(r), med=np.median(r[:, 0]) * 100, med_q=np.median(r[:, 1]) * 100, beat_q=(r[:, 1] > 0).mean() * 100, over_hold=np.median(r[:, 0] - h[:, 0]) * 100, better=(r[:, 0] > h[:, 0]).mean() * 100, mean=r[:, 0].mean() * 100, mean_q=r[:, 1].mean() * 100,
                p25=np.percentile(r[:, 0], 25) * 100, dd=np.median(r[:, 2]) * 100, half=(r[:, 0] <= -.5).mean() * 100, dbl=(r[:, 0] >= 1).mean() * 100, kept=(r[dbl, 0] >= .5).mean() * 100 if dbl.any() else np.nan, days=r[:, 3].mean(), buys=r[:, 4].mean())


def policies(ex, bk):
    none = np.zeros((1, 1), bool)
    for x in ["hold", *ex, *STATE_EXITS]:
        for b in ["never", *bk, *STATE_BACK]:
            if x == "hold" and b != "never":
                continue
            yield x, b, (ex[x] if x in ex else none), (bk[b] if b in bk else none), *(STATE_EXITS.get(x, (0, 0.)) if x != "hold" else (2, 9.)), (0 if b in bk else STATE_BACK.get(b, -1))


def grid():
    W = World("wide")
    K = campaigns(W)
    print(K.groupby("list").size().to_dict(), flush=True)
    ex, bk = signals(W)
    A, sp = W.atr(), W.t(SPLIT)
    U = K.drop_duplicates(["t", "j"]).reset_index(drop=True)
    at = {n: U.reset_index().merge(K[K.list == n][["t", "j"]], on=["t", "j"])["index"].to_numpy() for n in K.list.unique()}
    old = U.t.to_numpy() < sp
    blank = np.zeros_like(W.C, bool)
    run = lambda X, B, xk, xv, b: play(W.O, W.C, A, W.q, W.last, U.t.to_numpy(), U.j.to_numpy(), X if X.shape[0] > 1 else blank, B if B.shape[0] > 1 else blank, xk, xv, b, H, COST)  # noqa: E731
    rows, hold = [], None
    for x, b, X, B, xk, xv, bi in policies(ex, bk):
        R = run(X, B, xk, xv, bi)
        hold = R if hold is None else hold
        for n, ix in at.items():
            for era, z in (("all", np.ones(len(ix), bool)), ("2003-14", old[ix]), ("2015-26", ~old[ix])):
                rows.append(dict(list=n, era=era, exit=x, back=b) | score(R[ix], hold[ix], z))
    d = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    d.round(3).to_csv(OUT / "reentry_grid.csv", index=False)
    print(len(d) // 12, "policies")


def ready():
    """World, campaigns (one row a night and name), the rows of each list, and a runner for any pair of conditions."""
    W = World("wide")
    K = campaigns(W)
    U = K.drop_duplicates(["t", "j"]).reset_index(drop=True)
    at = {n: U.reset_index().merge(K[K.list == n][["t", "j"]], on=["t", "j"])["index"].to_numpy() for n in ("early", "washout", "new", "second")}
    t, j, A = U.t.to_numpy(), U.j.to_numpy(), W.atr()
    return W, U, at, lambda X, B, xk=0, xv=0., b=0, h=H, cost=COST: play(W.O, W.C, A, W.q, W.last, t, j, X, B, xk, xv, b, h, cost)


def table(rows, R, hold, U, at, W, **tag):
    old = U.t.to_numpy() < W.t(SPLIT)
    for n, ix in at.items():
        for era, z in (("all", np.ones(len(ix), bool)), ("2003-14", old[ix]), ("2015-26", ~old[ix])):
            if z.sum() >= 30:
                rows.append(dict(tag, list=n, era=era) | score(R[ix], hold[ix], z))


def group_ranks(W):
    """The industry trend rank as sessions x industries, and each stock's industry number (-1 = none)."""
    grs = W.F("grs")
    code, names = pd.factorize(pd.Series(W.m["ind"]))
    G = np.full((W.T, len(names)), np.nan, np.float32)
    for g in range(len(names)):
        js = np.where(code == g)[0]
        G[:, g] = np.nanmax(np.where(np.isfinite(grs[:, js]).any(1)[:, None], grs[:, js], 0), 1)
        G[~np.isfinite(grs[:, js]).any(1), g] = np.nan
    return G, code, names


def industry():
    """The exit that came first on the grid, on its own: dose, start, mixes with the stock's own chart, and other industries' ranks as the placebo."""
    W, U, at, run = ready()
    grs, o50, none = W.F("grs"), W.C > W.ma(50), np.zeros_like(W.C, bool)
    hold = run(none, none, 2, 9., -1)
    rows = []
    add = lambda R, **k: table(rows, R, hold, U, at, W, **k)  # noqa: E731
    add(hold, rule="hold")
    for x in (.2, .3, .4, .5, .6, .7, .8):
        for y in (0., .1, .2):
            if x + y <= .9:
                add(run(grs < x, grs >= x + y), rule=f"sell under {x:.0%}, back at {x + y:.0%}")
        add(run(grs < x, none, b=-1), rule=f"sell under {x:.0%}, never back")
    B = grs >= .5
    add(run((grs < .5) & ~o50, B & o50), rule="sell when both fail (industry under 50%, stock under its 50-day), back when both hold")
    add(run((grs < .5) & ~o50, B | o50), rule="sell when both fail, back when either holds")
    add(run((grs < .5) | ~o50, B & o50), rule="sell when either fails, back when both hold")
    add(run(~o50, o50), rule="stock's 50-day only")
    add(run(grs < .5, B & (W.F("RS") >= 80)), rule="industry under 50%, back with RS 80+")
    d = pd.DataFrame(rows)
    d.round(3).to_csv(OUT / "reentry_industry.csv", index=False)
    strong = grs[U.t.to_numpy(), U.j.to_numpy()] >= .5
    rows2, at2 = [], {n: ix[strong[ix]] for n, ix in at.items()}
    table(rows2, hold, hold, U, at2, W, rule="hold, industry in the top half on the first night")
    real = run(grs < .5, B)
    table(rows2, real, hold, U, at2, W, rule="industry exit and buy-back, same names")
    pd.DataFrame(rows2).round(3).to_csv(OUT / "reentry_industry_strong_start.csv", index=False)
    G, code, _ = group_ranks(W)
    rng, P = np.random.default_rng(7), []
    for s in range(int(sys.argv[2]) if len(sys.argv) > 2 else 40):
        g = G[:, rng.permutation(G.shape[1])][:, np.maximum(code, 0)]
        R = run(g < .5, g >= .5)
        r = []
        table(r, R, hold, U, at, W, rule="placebo", s=s)
        P += r
    P = pd.DataFrame(P)
    P.round(3).to_csv(OUT / "reentry_industry_placebo.csv", index=False)
    r = []
    table(r, real, hold, U, at, W, rule="real")
    for x in r:
        p = P[(P.list == x["list"]) & (P.era == x["era"])]
        print(x["list"], x["era"], x["n"], {k: (round(x[k], 1), round(p[k].median(), 1), f"{(p[k] >= x[k]).mean():.0%}") for k in ("med", "med_q", "mean", "over_hold", "dd", "kept")})


def features(W):
    """Yields (name, sessions x names) one at a time: what a chart, its industry and its tape said at that close. ~150, no market-wide ones (every held name shares those)."""
    F, C = W.F, W.C
    V = np.nan_to_num(np.load(Path(os.environ.get("EL", "/tmp/el")) / "wide_V.npy"))
    spy, A = W.spy.astype(np.float32)[:, None], W.atr()
    df = lambda X: pd.DataFrame(X)  # noqa: E731
    mean = lambda X, n: df(X).rolling(n, min_periods=max(3, n * 2 // 3)).mean().to_numpy(np.float32)  # noqa: E731
    std = lambda X, n: df(X).rolling(n, min_periods=max(3, n * 2 // 3)).std().to_numpy(np.float32)  # noqa: E731
    top = lambda X, n: df(X).rolling(n, min_periods=max(3, n * 2 // 3)).max().to_numpy(np.float32)  # noqa: E731
    low = lambda X, n: df(X).rolling(n, min_periods=max(3, n * 2 // 3)).min().to_numpy(np.float32)  # noqa: E731
    r1 = C / lag(C, 1) - 1
    r1[~np.isfinite(r1)] = np.nan
    s1 = np.r_[[np.nan], W.spy[1:] / W.spy[:-1] - 1].astype(np.float32)[:, None]
    for n in (5, 10, 21, 42, 63, 126, 189, 252):
        yield f"return, {n} sessions", C / lag(C, n) - 1
    for n in (21, 63, 126):
        yield f"return, {n} sessions, less the last 5", lag(C, 5) / lag(C, n) - 1
    for n in (10, 21, 50, 100, 150, 200):
        m = W.ma(n)
        yield f"% over the {n}-day", C / m - 1
        yield f"ATR over the {n}-day", (C - m) / A
        yield f"slope of the {n}-day, 10 sessions", m / lag(m, 10) - 1
        yield f"share of 63 sessions over the {n}-day", mean((C > m).astype(np.float32), 63)
    yield "50-day over the 200-day", W.ma(50) / W.ma(200) - 1
    yield "21-day over the 50-day", W.ma(21) / W.ma(50) - 1
    for n in (20, 63, 126, 252):
        yield f"% under the {n}-day high", C / top(C, n) - 1
        yield f"% over the {n}-day low", C / low(C, n) - 1
        yield f"place in the {n}-day range", (C - low(C, n)) / (top(C, n) - low(C, n))
    for n in (10, 21, 63, 126, 252):
        yield f"volatility, {n} sessions", std(r1, n)
        yield f"return per unit of volatility, {n} sessions", mean(r1, n) / std(r1, n)
        yield f"share of up days, {n} sessions", mean((r1 > 0).astype(np.float32), n)
    yield "volatility, 10 against 63 sessions", std(r1, 10) / std(r1, 63)
    yield "volatility, 21 against 126 sessions", std(r1, 21) / std(r1, 126)
    yield "ATR %", A / C
    yield "ATR %, against 63 sessions ago", (A / C) / lag(A / C, 63)
    rl = C / spy
    for n in (21, 63, 126, 252):
        yield f"RS line under its {n}-day high", rl / top(rl, n) - 1
    for n in (21, 50, 200):
        yield f"RS line over its {n}-day", rl / mean(rl, n) - 1
    RS, grs, peers = F("RS"), F("grs"), F("peers").astype(np.float32)
    yield "RS rating", RS
    for n in (5, 21, 63, 126):
        yield f"RS rating change, {n} sessions", RS - lag(RS, n)
    for n in (21, 63, 126):
        yield f"average RS rating, {n} sessions", mean(RS, n)
        yield f"lowest RS rating, {n} sessions", low(RS, n)
    yield "industry trend rank", grs
    for n in (21, 63, 126):
        yield f"industry trend rank change, {n} sessions", grs - lag(grs, n)
        yield f"industry trend rank, average {n} sessions", mean(grs, n)
    yield "industry peers at RS 90", peers
    yield "industry peers at RS 90, change 21 sessions", peers - lag(peers, 21)
    code, names = pd.factorize(pd.Series(W.m["ind"]))
    uni = F("uni").astype(bool)

    def peer_mean(X):
        """The average of the other names in the industry that evening."""
        out = np.full(X.shape, np.nan, np.float32)
        Z = np.where(uni & np.isfinite(X), X, np.nan)
        for g in range(len(names)):
            js = np.where(code == g)[0]
            z = Z[:, js]
            s, n = np.nansum(z, 1)[:, None], np.isfinite(z).sum(1)[:, None]
            own = np.nan_to_num(z)
            k = n - np.isfinite(z)
            out[:, js] = np.where(k >= 3, (s - own) / np.maximum(k, 1), np.nan)
        return out
    yield "peers' average RS rating", peer_mean(RS)
    yield "peers' average RS rating, change 21 sessions", (lambda x: x - lag(x, 21))(peer_mean(RS))
    for n in (21, 63, 126):
        yield f"peers' average return, {n} sessions", (lambda x: x)(peer_mean(np.clip(C / lag(C, n) - 1, -.9, 3)))
        yield f"return against peers, {n} sessions", np.clip(C / lag(C, n) - 1, -.9, 3) - peer_mean(np.clip(C / lag(C, n) - 1, -.9, 3))
    for n in (50, 200):
        yield f"share of peers over their {n}-day", peer_mean((C > W.ma(n)).astype(np.float32))
    yield "share of peers at a 20-day high", peer_mean((C >= top(C, 20)).astype(np.float32))
    dv = C * V
    yield "dollar volume, 50 sessions (log)", np.log(mean(dv, 50) + 1)
    for a, b in ((5, 50), (10, 50), (50, 200)):
        yield f"volume, {a} against {b} sessions", mean(V, a) / mean(V, b)
    up, dn = np.where(r1 > 0, V, 0).astype(np.float32), np.where(r1 < 0, V, 0).astype(np.float32)
    for n in (20, 50, 126):
        yield f"up volume over down volume, {n} sessions", np.log(mean(up, n) / mean(dn, n))
    big = V >= 1.5 * lag(mean(V, 50), 1)
    for n in (21, 63):
        yield f"big-volume up days less down days, {n} sessions", mean((big & (r1 > 0)).astype(np.float32) - (big & (r1 < 0)).astype(np.float32), n)
    clv = (C - W.L) / np.maximum(W.H - W.L, 1e-6)
    for n in (10, 21, 63):
        yield f"where it closes in the day's range, {n} sessions", mean(clv, n)
    gap = W.O / lag(C, 1) - 1
    for n in (21, 63):
        yield f"average overnight move, {n} sessions", mean(gap, n)
        yield f"average move open to close, {n} sessions", mean(C / W.O - 1, n)
        yield f"biggest day, {n} sessions", top(r1, n)
        yield f"worst day, {n} sessions", low(r1, n)
    d_atr = (r1 * lag(C, 1)) / lag(A, 1)
    satr = pd.Series(np.abs(s1[:, 0])).ewm(alpha=1 / 14, adjust=False).mean().to_numpy(np.float32)[:, None]
    beat = (d_atr > s1 / np.maximum(lag(satr, 1), 1e-5)).astype(np.float32)
    for n in (21, 63, 126):
        yield f"days it beat SPY, each in its own ATRs, {n} sessions", mean(beat, n)
        yield f"days it beat SPY, {n} sessions", mean((r1 > s1).astype(np.float32), n)
    ms, vs = mean(np.broadcast_to(s1, C.shape), 60), std(np.broadcast_to(s1, C.shape), 60)
    cov = mean(r1 * s1, 60) - mean(r1, 60) * ms
    yield "correlation with SPY, 60 sessions", cov / (std(r1, 60) * vs)
    yield "beta to SPY, 60 sessions", cov / vs ** 2
    yield "on SPY's down days, average move, 63 sessions", mean(np.where(s1 < 0, r1, np.nan).astype(np.float32), 63) if False else df(np.where(s1 < 0, r1, np.nan)).rolling(63, min_periods=10).mean().to_numpy(np.float32)
    yield "on SPY's up days, average move, 63 sessions", df(np.where(s1 > 0, r1, np.nan)).rolling(63, min_periods=10).mean().to_numpy(np.float32)
    yield "health score", ((C >= 1.1 * W.ma(200)).astype(np.float32) + (peer_mean(RS) >= 75) + (C > W.ma(50)) - (C < W.ma(200)) - (RS < 80))
    yield "early-leader points", W.pts.astype(np.float32)
    for n in (63, 126):
        yield f"deepest fall, {n} sessions", low(C / top(C, n) - 1, n)


def sweep():
    """Every feature on names already held (a campaign that is 1 to 251 sessions old), read every fifth session: does it sort the next 63 sessions against QQQ?
    IC = the average rank correlation inside one evening; t = on evenings 65 sessions apart, so the outcomes don't overlap. fifths = median result, top less bottom."""
    W, U, at, _ = ready()
    nights = np.arange(W.t("2003-01-02"), W.T - 64, 5)
    live = np.zeros(W.C.shape, bool)
    for a, b in zip(U.t, U.j):
        live[a + 1:a + H, b] = True
    live &= W.last[None, :] >= np.arange(W.T)[:, None]
    row = np.zeros(W.T, bool)
    row[nights] = True
    t, j = np.where(live & row[:, None])
    end = np.minimum(t + 64, W.last[j])
    y = W.C[end, j] / W.O[t + 1, j] / (W.q[t + 64] / W.q[t]) - 1
    ok = np.isfinite(y)
    t, j, y = t[ok], j[ok], y[ok]
    print(len(t), "held stock-evenings,", len(np.unique(t)), "evenings", flush=True)
    yr, sp = pd.Series(y).groupby(t).rank(pct=True).to_numpy(), W.t(SPLIT)
    X, rows = {}, []
    for nm, M in features(W):
        x = np.asarray(M, np.float32)[t, j]
        x[~np.isfinite(x)] = np.nan
        if np.isfinite(x).mean() < .5:
            continue
        r = pd.Series(x).groupby(t).rank(pct=True).to_numpy(np.float32)
        X[nm] = r
        d = pd.DataFrame(dict(t=t, a=r, b=yr, y=y)).dropna()
        g = d.groupby("t")
        ic = (g.apply(lambda z: z.a.corr(z.b) if len(z) >= 20 else np.nan, include_groups=False)).dropna()
        k = ic.index.to_numpy()
        o = dict(feature=nm, ic=ic.mean(), ic_h1=ic[k < sp].mean(), ic_h2=ic[k >= sp].mean(), t=np.mean([(lambda s: s.mean() / s.std() * len(s) ** .5)(ic.iloc[f::13]) for f in range(13)]))
        yb = ic.groupby(W.dates.year[k]).mean()
        o["years"] = f"{(np.sign(yb) == np.sign(ic.mean())).sum()} of {len(yb)}"
        hi, lo = d.a > .8, d.a <= .2
        o |= dict(top=d.y[hi].median() * 100, bottom=d.y[lo].median() * 100, gap_h1=(d.y[hi & (d.t < sp)].median() - d.y[lo & (d.t < sp)].median()) * 100, gap_h2=(d.y[hi & (d.t >= sp)].median() - d.y[lo & (d.t >= sp)].median()) * 100)
        rows.append(o)
    d = pd.DataFrame(rows).sort_values("t", key=abs, ascending=False)
    d.round(4).to_csv(OUT / "reentry_features.csv", index=False)
    pd.DataFrame(X).assign(t=t, j=j, y=y).to_parquet(OUT / "reentry_feature_ranks.parquet")
    print(len(d), "features")


def night_ic(g, a, b):
    """PURE. Rank correlation of a and b inside each evening g (0..n-1), evenings with 20+ names; nan elsewhere."""
    ok = np.isfinite(a) & np.isfinite(b)
    g, a, b, m = g[ok], a[ok].astype(float), b[ok].astype(float), int(g.max()) + 1
    n = np.bincount(g, minlength=m)
    f = lambda x: np.bincount(g, x, m) / np.maximum(n, 1)  # noqa: E731
    ma, mb = f(a), f(b)
    with np.errstate(invalid="ignore", divide="ignore"):
        r = (f(a * b) - ma * mb) / np.sqrt((f(a * a) - ma ** 2) * (f(b * b) - mb ** 2))
    return np.where(n >= 20, r, np.nan)


def spaced_t(ic):
    """PURE. t of the average on evenings 13 readings (65 sessions) apart, averaged over the 13 starts, so outcomes never overlap."""
    ic = ic[np.isfinite(ic)]
    return float(np.mean([(lambda s: s.mean() / s.std() * len(s) ** .5)(ic[f::13]) for f in range(13)]))


def choose(ics, X, era, k=10, most=.7):
    """PURE. The k features with the largest |t| inside one era, skipping any that says the same as one already taken (rank correlation over `most`). -> [(name, sign)]"""
    t = {n: spaced_t(v[era]) for n, v in ics.items()}
    out = []
    for n in sorted(t, key=lambda n: -abs(t[n])):
        if all(abs(np.ma.corrcoef(np.ma.masked_invalid(X[n][::7]), np.ma.masked_invalid(X[o][::7]))[0, 1]) < most for o, _ in out):
            out.append((n, np.sign(t[n])))
        if len(out) == k:
            break
    return out


def pick():
    """A hold score: ten features chosen on one era, equal weights, judged on the other; then used as the exit and the buy-back, alone and with the industry rule."""
    W, U, at, run = ready()
    D = pd.read_parquet(OUT / "reentry_feature_ranks.parquet")
    t, j, y = D.t.to_numpy(), D.j.to_numpy(), D.y.to_numpy()
    X = {c: D[c].to_numpy(np.float32) for c in D.columns if c not in ("t", "j", "y")}
    del D
    u, g = np.unique(t, return_inverse=True)
    yr = pd.Series(y).groupby(t).rank(pct=True).to_numpy()
    ics = {n: night_ic(g, x, yr) for n, x in X.items()}
    h1 = u < W.t(SPLIT)
    M, rows, tags = np.full(W.C.shape, np.nan, np.float32), [], []
    for era, other, nm in ((h1, ~h1, "2003-14"), (~h1, h1, "2015-26")):
        got = choose(ics, X, era)
        sc = np.nanmean([X[n] if s > 0 else 1 - X[n] for n, s in got], 0)
        r = pd.Series(sc).groupby(t).rank(pct=True).to_numpy(np.float32)
        ic, z = night_ic(g, r, yr), other[g]
        rows.append(dict(chosen_on=nm, features="; ".join(("+ " if s > 0 else "- ") + n for n, s in got), ic_own=np.nanmean(ic[era]), ic_other=np.nanmean(ic[other]), t_other=spaced_t(ic[other]),
                         **{f"fifth_{k}": np.median(y[z & (r > (k - 1) / 5) & (r <= k / 5)]) * 100 for k in range(1, 6)}))
        M[t[z], j[z]] = r[z]                                # each era is scored only by the features chosen on the other one
        tags.append(nm)
    pd.DataFrame(rows).round(3).to_csv(OUT / "reentry_score.csv", index=False)
    print(pd.DataFrame(rows).round(3).T.to_string())
    M = pd.DataFrame(M).ffill(limit=5).to_numpy(np.float32)
    grs, none = W.F("grs"), np.zeros_like(W.C, bool)
    hold, out = run(none, none, 2, 9., -1), []
    add = lambda R, rule: table(out, R, hold, U, at, W, rule=rule)  # noqa: E731
    add(hold, "hold")
    add(run(grs < .5, grs >= .5), "industry")
    for a, b in ((.1, .3), (.2, .4), (.2, .5), (.3, .5), (.5, .5)):
        add(run(M < a, M >= b), f"score under {a:.0%}, back at {b:.0%}")
        add(run((M < a) | (grs < .5), (M >= b) & (grs >= .5)), f"industry or score under {a:.0%}, back when both")
        add(run((M < b) & (grs < .5), (M >= b) | (grs >= .5)), f"industry and score under {b:.0%}, back when either")
    pd.DataFrame(out).round(3).to_csv(OUT / "reentry_score_policies.csv", index=False)


@njit(cache=True)
def rotate(O, C, sig, key, last, gate, q, X, B, t0, t1, nmax, hold, stop, cost, back):
    """One account, day by day. A name keeps its slot for `hold` sessions from its first buy; inside that time it is sold at the open after X and bought again, at 1/nmax of the account, after B. All other money sits in QQQ.
    `stop` = a close that far under this buy's price; after a stop the name returns only with back=1, on B and a close over the price it was sold at. -> equity, names held, share in stocks, [name, bought, sold, loss or gain as a share of the account, why]"""
    T, N = C.shape
    eq, ninv, gross, cb = np.ones(T), np.zeros(T), np.zeros(T), cost / 1e4
    held, sh, avg, te, tb = np.full(nmax, -1, np.int64), np.zeros(nmax), np.zeros(nmax), np.zeros(nmax, np.int64), np.zeros(nmax, np.int64)
    inn, todo, paid, sold, why = np.zeros(nmax, np.bool_), np.zeros(nmax, np.int64), np.zeros(nmax), np.zeros(nmax), np.zeros(nmax, np.int64)
    pos, done = np.full(N, -1, np.int64), np.full(N, -10 ** 6, np.int64)
    log, nl, cash, E = np.zeros((60000, 5)), 0, 1., 1.
    for t in range(t0, t1):
        cash *= q[t] / q[t - 1]
        for s in range(nmax):
            j = held[s]
            if j < 0 or todo[s] == 0 or todo[s] == 2:
                continue
            w = todo[s]                                     # 1 over, 3 sold for now, 4 stopped, 5 no longer trades
            if inn[s]:
                px = C[t, j] if w == 5 else O[t, j]
                v = sh[s] * px * (1 - cb)
                cash += v
                log[nl, 0], log[nl, 1], log[nl, 2], log[nl, 3], log[nl, 4] = j, tb[s], t, (v - paid[s]) / E, w
                nl += 1
                inn[s], sh[s], sold[s] = False, 0., px
            why[s] = w
            todo[s] = 0
            if w == 1 or w == 5 or (w == 4 and back == 0):
                pos[j], done[j], held[s] = -1, t, -1
        for s in range(nmax):
            j = held[s]
            if j >= 0 and todo[s] == 2:
                todo[s] = 0
                a = min(E / nmax, cash)
                if a > .1 * E / nmax and O[t, j] > 0 and last[j] >= t:
                    cash -= a
                    sh[s], avg[s], paid[s], tb[s], inn[s] = a * (1 - cb) / O[t, j], O[t, j], a, t, True
        if gate[t - 1] > 0 and (held < 0).any():
            c = np.where(sig[t - 1])[0]
            c = c[np.argsort(-key[t - 1][c])]
            for j in c:
                free = np.where(held < 0)[0]
                a = min(E / nmax, cash)
                if len(free) == 0 or a < .1 * E / nmax:
                    break
                if pos[j] >= 0 or last[j] < t or t - done[j] < 21 or not (O[t, j] > 0):
                    continue
                s = free[0]
                cash -= a
                held[s], pos[j], te[s], todo[s] = j, s, t, 0
                sh[s], avg[s], paid[s], tb[s], inn[s] = a * (1 - cb) / O[t, j], O[t, j], a, t, True
        E, m = cash, 0
        for s in range(nmax):
            j = held[s]
            if j < 0:
                continue
            c = C[t, j]
            if inn[s]:
                E += sh[s] * c
                m += 1
            if t > last[j] + 5:
                todo[s] = 5
            elif t - te[s] >= hold:
                todo[s] = 1
            elif inn[s]:
                todo[s] = 4 if stop > 0 and c < avg[s] * (1 - stop) else (3 if X[t, j] else 0)
            elif B[t, j] and not X[t, j] and (why[s] == 3 or c > sold[s]):
                todo[s] = 2
        eq[t], ninv[t], gross[t] = E, m, 1 - cash / E
    return eq, ninv, gross, log[:nl]


def accounts():
    """The industry exit and buy-back as one account inside his rule (under 0.5% of the account lost on a trade): 60 slots, a 20% stop, all other money in QQQ. Drawn names (random order) show how much is luck."""
    W = World("wide")
    S, grs, none = lists(W), W.F("grs"), np.zeros_like(W.C, bool)
    S = {"early leaders after a washout": S["washout"], "early leaders, any time": S["early"], "new RS 90 leaders": S["new"], "second-wave leaders": S["second"]}
    X, B = grs < .5, grs >= .5
    t0, rows = W.t("2003-01-02"), []
    rules = {"hold a year, stop": (none, none, 252, .2, 0), "hold a year, stop, buy back over the sale price": (none, W.C > W.ma(50), 252, .2, 1), "industry exit and buy-back, stop": (X, B, 252, .2, 0), "industry exit and buy-back, stop and return": (X, B, 252, .2, 1),
             "same, up to two years": (X, B, 504, .2, 1), "hold two years, stop": (none, none, 504, .2, 0), "industry exit, never back": (X, none, 252, .2, 0),
             "strong industry at the buy, hold a year": (none, none, 252, .2, 0), "strong industry at the buy, sold for good when it leaves": (X, none, 252, .2, 0), "strong industry at the buy, exit and buy-back": (X, B, 252, .2, 1)}
    eras = (("all", None, None), ("2003-14", None, SPLIT), ("2015-26", SPLIT, None))
    for ln, sg in S.items():
        for rn, (x, b, h, st, bk) in rules.items():
            drawn = rn in ("hold a year, stop", "industry exit and buy-back, stop and return", "industry exit, never back", "strong industry at the buy, sold for good when it leaves")
            keys = [W.z] + [np.random.default_rng(k).random(W.C.shape).astype(np.float32) for k in range(5)]
            run = [rotate(W.O, W.C, sg & B if rn.startswith("strong") else sg, key, W.last, W.g1, W.q, x, b, t0, W.T, 60, h, st, COST, bk) for key in (keys if drawn else keys[:1])]
            eq, ninv, gross, log = run[0]
            dr = [r[0] for r in run[1:]]
            for en, a, c in eras:
                s, i = stats(eq, W.dates, t0, W.T, W.rf, W.q, a, c), stats(W.q / W.q[t0], W.dates, t0, W.T, W.rf, W.q, a, c)
                rows.append(dict(list=ln, rule=rn, era=en, cagr=s["cagr"], qqq=i["cagr"], dd=s["dd"], qqq_dd=i["dd"], sharpe=s["sharpe"], qqq_sharpe=i["sharpe"], worst12=s["worst12"], in_stocks=gross[t0:].mean() * 100, trades=len(log), worst_loss=log[:, 3].min() * 100, over_half=(log[:, 3] < -.005).sum(),
                                 drawn=np.median([stats(e, W.dates, t0, W.T, W.rf, W.q, a, c)["cagr"] for e in dr]) if dr else np.nan))
    d = pd.DataFrame(rows)
    d.round(3).to_csv(OUT / "reentry_accounts.csv", index=False)
    print(d[d.era == "all"].round(2).to_string())
    print(d[d.era != "all"].pivot_table(index=["list", "rule"], columns="era", values=["cagr", "dd", "qqq"], sort=False).round(1).to_string())


def checks():
    """The Top RS checklist (six checks, read on a Top 30 undercut) as a signal on leaders already held: what the stock did over the next 63 and 126 sessions against QQQ, 5-6 checks against fewer.
    Takes the trades that scripts/dated_universe/checklist.py keeps: python3 scripts/dated_universe/checklist.py dated pub|early $OUT/checks_<window>.pkl"""
    W = World("wide")
    ix, rows, live, pool = {n: i for i, n in enumerate(W.m["names"])}, [], {}, []
    for ln, g in campaigns(W).groupby("list"):
        live[ln] = np.zeros(W.C.shape, bool)
        for a, b in zip(g.t, g.j):
            live[ln][a + 2:a + H, b] = True
    for era in ("early", "pub"):
        d = pd.read_pickle(OUT / f"checks_{era}.pkl")
        d = d[d.sym.isin(ix)]
        j, t = d.sym.map(ix).to_numpy(), W.dates.get_indexer(pd.DatetimeIndex(d.date))
        ok = (t > 0) & (t + 127 < W.T)
        d, j, t = d[ok], j[ok], t[ok]
        x = {h: W.C[np.minimum(t + h, W.last[j]), j] / W.O[t + 1, j] / (W.q[t + h] / W.q[t]) - 1 for h in (63, 126)}
        m = (live["early"] | live["second"])[t, j]
        pool.append(pd.DataFrame(dict(year=d.year.to_numpy(), q=t // 63, hi=d.pts.to_numpy() >= 5, x=x[126]))[m])
        for ln, m in {"any Top 30 name": np.ones(W.C.shape, bool), **live}.items():
            for nm, z in (("5-6 checks", d.pts.to_numpy() >= 5), ("fewer", d.pts.to_numpy() < 5)):
                z = z & m[t, j]
                a, y = x[126][z], d.year.to_numpy()[z]
                rows.append(dict(window="2008-17" if era == "early" else "2018-26", held=ln, checks=nm, n=z.sum(), names=d.sym[z].nunique(), med63=np.median(x[63][z]) * 100, med126=np.median(a) * 100, mean126=a.mean() * 100, mean126_no2020=a[y != 2020].mean() * 100, beat=(a > 0).mean() * 100))
    d = pd.DataFrame(rows)
    d.round(2).to_csv(OUT / "reentry_checks.csv", index=False)
    print(d.round(1).to_string())
    P = pd.concat(pool)
    y = P.pivot_table(index="year", columns="hi", values="x", aggfunc=["median", "mean"])
    print("early and second-wave names together:", P.groupby("hi").x.agg(["median", "mean", "size"]).round(3).to_dict("index"), "| years 5-6 checks did better, median and average:", *((y[k][True] > y[k][False]).sum() for k in ("median", "mean")), "of", len(y))
    Q, rng, o = [g for _, g in P.groupby("q")], np.random.default_rng(0), []
    for _ in range(1000):                                   # whole quarters drawn with replacement
        z = pd.concat([Q[i] for i in rng.integers(len(Q), size=len(Q))])
        o.append([getattr(z.x[z.hi], f)() - getattr(z.x[~z.hi], f)() for f in ("median", "mean")])
    print("gap, 5th 50th 95th percentile of 1,000 draws (median, average):", np.percentile(o, [5, 50, 95], axis=0).round(3).tolist(), "above zero:", (np.array(o) > 0).mean(0).round(2))


def carry(a, b, k=10):
    """PURE. Exits and buy-backs ranked on one era (a) and read on the other (b): the average of three ranks (median against QQQ, average, median worst fall). -> rank correlation between the eras, the k best of a"""
    f = lambda z: z[["med_q", "mean", "dd"]].rank(pct=True).mean(axis=1)  # noqa: E731
    fa, fb = f(a), f(b.loc[a.index])
    return float(fa.corr(fb, method="spearman")), list(fa.nlargest(k).index)


def transfer():
    """Does an exit picked on one era still work on the other?"""
    d, rows = pd.read_csv(OUT / "reentry_grid.csv"), []
    for ln in d["list"].unique():
        e = {x: d[(d["list"] == ln) & (d.era == x)].set_index(["exit", "back"]) for x in ("2003-14", "2015-26")}
        for a, b in (("2003-14", "2015-26"), ("2015-26", "2003-14")):
            r, best = carry(e[a], e[b])
            h, z = e[b].loc[("hold", "never")], e[b].loc[best]
            rows.append(dict(list=ln, picked_on=a, read_on=b, rank_corr=r, first=" / ".join(best[0]), best10_med_q=z.med_q.mean(), hold_med_q=h.med_q, best10_mean=z["mean"].mean(), hold_mean=h["mean"], best10_dd=z.dd.mean(), hold_dd=h.dd))
    d = pd.DataFrame(rows)
    d.round(2).to_csv(OUT / "reentry_transfer.csv", index=False)
    print(d.round(1).to_string())


def now():
    """Industries that left or came back into the top half within 21 sessions, and last year's names whose industry is out, at the panel's last close."""
    W = World("wide")
    G, _, nm = group_ranks(W)
    a, b, S, grs = G[-1], G[-22], lists(W), W.F("grs")
    print(W.dates[-1].date(), "left:", [f"{n} {x:.0%}" for n, x, y in zip(nm, a, b) if x < .5 <= y], "back:", [f"{n} {x:.0%}" for n, x, y in zip(nm, a, b) if y < .5 <= x])
    for k in ("early", "second"):
        js = [j for j in np.where(S[k][-252:].any(0))[0] if W.last[j] >= W.T - 5]
        out = pd.Series([W.m["ind"][j] for j in js if grs[-1, j] < .5]).value_counts()
        print(k, len(js), "names in a year,", int(out.sum()), "with the industry out:", out.head(8).to_dict())


@njit(cache=True)
def follow(O, C, q, last, t0, jj, inn, H, cost):
    """Each campaign on a given in/out schedule (campaigns x sessions, True = in the stock at that close), the money as in play(). -> value at the end, value against QQQ"""
    n, cb = len(t0), 1 - cost / 1e4
    R = np.zeros((n, 2))
    for i in range(n):
        j, e = jj[i], t0[i] + 1
        v, ref, was = cb, O[e, j], True
        for k in range(e + 1, e + H):
            now = inn[i, k - e] and O[k, j] > 0 and last[j] + 5 >= k
            if was and not now:
                v, ref = v * O[k, j] / ref * cb, q[k - 1]
            elif now and not was:
                v, ref = v * q[k - 1] / ref * cb, O[k, j]
            was = now
        v = v * (C[e + H - 1, j] if was else q[e + H - 1]) / ref
        R[i, 0], R[i, 1] = v - 1, v / (q[e + H - 1] / q[e - 1]) - 1
    return R


@njit(cache=True)
def schedule(grs, last, t0, jj, H, x, back):
    """In the stock or not at each close under "sell under x, buy back at x" (back=False: never)."""
    S = np.ones((len(t0), H), np.bool_)
    for i in range(len(t0)):
        j, e, inn = jj[i], t0[i] + 1, True
        for h in range(1, H):
            g = grs[e + h - 1, j]
            if inn and (g < x or e + h - 1 > last[j] + 5):
                inn = False
            elif not inn and back and g >= x and e + h - 1 <= last[j]:
                inn = True
            S[i, h] = inn
    return S


def blocks(year, gain, n=2000, seed=0):
    """PURE. 95% range of the average gain when whole start years are redrawn, and how many years were ahead."""
    g = [gain[year == y] for y in np.unique(year)]
    tot, num, rng = np.array([x.sum() for x in g]), np.array([len(x) for x in g]), np.random.default_rng(seed)
    ix = rng.integers(len(g), size=(n, len(g)))
    return (*np.percentile(tot[ix].sum(1) / num[ix].sum(1), [2.5, 97.5]), int(sum(x.mean() > 0 for x in g)), len(g))


def matched():
    """The harder tests, asked for by the review: names split by whether the industry was in the top half on the first night; the rule against other campaigns' own in/out schedules (same list, era and start, so the same time out and trades);
    and the range when whole years are redrawn."""
    W, U, at, _ = ready()
    grs, t, j = W.F("grs"), U.t.to_numpy(), U.j.to_numpy()
    fol = lambda S, a, b: follow(W.O, W.C, W.q, W.last, a, b, S, H, COST)  # noqa: E731
    S1, S0 = schedule(grs, W.last, t, j, H, .5, True), schedule(grs, W.last, t, j, H, .5, False)
    hold, real, gone = fol(np.ones_like(S1), t, j), fol(S1, t, j), fol(S0, t, j)
    strong, old, yr, rng, rows = grs[t, j] >= .5, t < W.t(SPLIT), W.dates.year.to_numpy()[t], np.random.default_rng(11), []
    for ln, ix in at.items():
        for start, zs in (("any", np.ones(len(t), bool)), ("strong", strong), ("weak", ~strong)):
            for era, ze in (("all", np.ones(len(t), bool)), ("2003-14", old), ("2015-26", ~old)):
                z = ix[(zs & ze)[ix]]
                if len(z) < 60:
                    continue
                o = dict(list=ln, start=start, era=era, n=len(z), names=len(np.unique(j[z])), days=S1[z].sum(1).mean(), days_never=S0[z].sum(1).mean(), better=(real[z, 0] > hold[z, 0]).mean() * 100)
                for nm, R in (("hold", hold), ("rule", real), ("never", gone)):
                    o |= {f"{nm}_mean": R[z, 0].mean() * 100, f"{nm}_med_q": np.median(R[z, 1]) * 100, f"{nm}_mean_q": R[z, 1].mean() * 100}
                lo, hi, up, ny = blocks(yr[z], real[z, 0] - hold[z, 0])
                o |= dict(gain=o["rule_mean"] - o["hold_mean"], lo=lo * 100, hi=hi * 100, years=f"{up} of {ny}")
                for nm, S, R in (("rule", S1, real), ("never", S0, gone)):
                    P = np.array([(lambda r: (r[:, 0].mean(), np.median(r[:, 1])))(fol(S[rng.permutation(z)], t[z], j[z])) for _ in range(200)]) * 100
                    o |= {f"{nm}_pl_mean": np.median(P[:, 0]), f"{nm}_pl_med_q": np.median(P[:, 1]), f"{nm}_beats_mean": int((R[z, 0].mean() * 100 > P[:, 0]).sum()), f"{nm}_beats_med": int((np.median(R[z, 1]) * 100 > P[:, 1]).sum())}
                rows.append(o)
    d = pd.DataFrame(rows)
    d.round(2).to_csv(OUT / "reentry_matched.csv", index=False)
    ys, out = np.unique(yr), []
    for ln in ("early", "new", "second"):                   # held a year against QQQ: industry strong on the first night less weak, whole years redrawn
        for era, ze in (("all", np.ones(len(t), bool)), ("2003-14", old), ("2015-26", ~old)):
            z = at[ln][ze[at[ln]]]
            f = np.array([[(yr[z] == y) & strong[z], (yr[z] == y) & ~strong[z]] for y in ys])
            x, n = np.where(f, hold[z, 1], 0).sum(2), f.sum(2)
            k = np.where(n.min(1) > 0)[0]
            b = k[rng.integers(len(k), size=(2000, len(k)))]
            g = x[b, 0].sum(1) / n[b, 0].sum(1) - x[b, 1].sum(1) / n[b, 1].sum(1)
            a, w = hold[z, 1][strong[z]], hold[z, 1][~strong[z]]
            out.append(dict(list=ln, era=era, strong=a.mean() * 100, weak=w.mean() * 100, strong_med=np.median(a) * 100, weak_med=np.median(w) * 100, lo=np.percentile(g, 2.5) * 100, hi=np.percentile(g, 97.5) * 100, years=f"{(x[k, 0] / n[k, 0] > x[k, 1] / n[k, 1]).sum()} of {len(k)}"))
    pd.DataFrame(out).round(2).to_csv(OUT / "reentry_first_night.csv", index=False)
    print(pd.DataFrame(out).round(1).to_string())
    print(d.round(1).to_string())


if __name__ == "__main__":
    dict(matched=matched, accounts=accounts, checks=checks, now=now, transfer=transfer, grid=grid, industry=industry, sweep=sweep, pick=pick)[sys.argv[1]]()
