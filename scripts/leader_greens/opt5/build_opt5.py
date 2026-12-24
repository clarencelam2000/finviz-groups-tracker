"""build_opt5.py — option 5, best long entry inside a leader (leader-greens, 2026-12-24).

Which daily-bar entries work best on top RS names, scored in R under every stop x exit in lg_core's menu.
Every definition, threshold and fill rule here is OURS unless marked "owner".

Lists (where to look; read at the PRIOR session's close = last night's watchlist, so intraday fills have no look-ahead):
  top20 / top30 = the 20 / 30 highest RS scores (app rs_score, the unrounded weighted 12-month return) among liquid names
  rs90 = liquid and app RS rating >= 90.      base = liquid and RS < 90 (non-leaders; the baseline, sampled).
Entries (decision bar i; "close" = bought at i's close; "lvl" = filled intraday at a level known before the open):
  URPDL   owner's main entry: undercut & rally of the prior-day low. low < prior low and close > prior low; fill = prior low.
  URPDLx  same, plus every day the cross is CERTAIN even if it failed: open < prior low < high (fill at prior low).
  URPDLp  pessimistic: every day low < prior low < high (assumes a fill on every touch-and-fail day).
  URPDLc  URPDL bought at the close (no intraday fill).
  UR21    prior close above yesterday's 21EMA, low under it, close above; fill = yesterday's 21EMA.  UR21c = at the close.
  UR50    same with yesterday's 50SMA.  UR50c = at the close.  UR21p / UR50p = every touch of the level (pessimistic).
  ...S    strict twin of an intraday-fill entry: a day that closed under the fill is a same-day stop-out (-1R) for
          day-low stops and for any stop inside that day's range (worst case; ours).
  TAP21   prior close above the 21EMA, |low - yesterday's 21EMA| <= 0.25 ATR, close above it; bought at the close.
  RECL9   first close above the 9EMA after 1-10 closes under it; bought at the close.
  PDH     first break of a prior-day high after a lower-or-equal high (H[i-1] <= H[i-2]); fill = max(open, prior high).
  BO20    first close above the highest close of the prior 20 sessions; bought at the close.
  PBREV   3 down closes in a row, then a close above the prior-day high; bought at the close.
  INNR    the prior day was an inside day or NR7; today trades over its high; fill = max(open, prior high).
  PB10    first close 10%+ under the highest close of the last 50 sessions; bought at the close.
  GAP     open >= prior close + 1 ATR and volume >= 2x the 50-day average; bought at the close.
  ANY     control: buy any close (sampled).
Outcomes: R for 9 stops x 4 exits + breakeven/time-stop variants (same rules as lg_core.sim2, re-written in numba and
checked against it), holds and exit reasons, MFE/MAE (ATR) over 20/60 sessions, new closing highs, races, forward returns,
excess vs QQQ / the liquid median / the RS>=90 median, RS still >= 90/80 later, 2x legs.
Intraday-fill caveat (ours, stated once): for lvl entries the "entry day's low" stop uses the whole day's low; on a day
whose low came after the fill a real stop would sit higher. The *c twins are the no-assumption version.

Rerun:  python3 -I /mnt/project-files/leader-greens/opt5/build_opt5.py   (~10 min; writes events.parquet here)
"""
import sys
import time

sys.path.insert(0, "/mnt/project-files/leader-greens/code")
from pathlib import Path

import numba as nb
import numpy as np
import pandas as pd

import lg_core as g

OUT = Path("/mnt/project-files/leader-greens/opt5")
RNG = np.random.default_rng(5)
CAP_BASE = 25000      # ours: non-leader baseline events sampled per entry
CAP_ANY_LEAD = 60000  # ours: ANY-control sample on leaders
STOP_NAMES = list(g.STOPS)
EXIT_NAMES = list(g.EXITS)
# variant spec: (stop index, exit kind 0 e21 / 1 s50 / 2 trail3 / 3 time60, be_at_1R flag, ts10 flag)
SPEC = [(s, x, 0, 0) for s in range(9) for x in range(4)]
VNAMES = [f"R_{STOP_NAMES[s]}_{EXIT_NAMES[x]}" for s in range(9) for x in range(4)]
for s in (0, 3, 6):
    SPEC += [(s, 1, 1, 0), (s, 1, 0, 1), (s, 0, 1, 0)]
    VNAMES += [f"R_{STOP_NAMES[s]}_x_s50_be1", f"R_{STOP_NAMES[s]}_x_s50_ts10", f"R_{STOP_NAMES[s]}_x_e21_be1"]
SPEC = np.array(SPEC, np.int64)
SLIP = g.SLIP_ATR
STRICT = {"URPDLx", "URPDLp", "UR21p", "UR50p", "PDH", "INNR"}   # intraday-fill entries that get a strict twin


@nb.njit(cache=True)
def sim_batch(H, L, C, O, A, E21, S50, ii, jj, entry, stops, spec, slip, maxh):
    n_ev = len(ii)
    nv = spec.shape[0]
    R = np.full((n_ev, nv), np.nan)
    HOLD = np.zeros((n_ev, nv), np.int16)
    WHY = np.zeros((n_ev, nv), np.int8)   # 1 stop 2 ma 3 trail 4 time 5 maxhold 6 open
    n = C.shape[0]
    for e in range(n_ev):
        i = ii[e]
        j = jj[e]
        a0 = A[i, j]
        en = entry[e]
        for v in range(nv):
            s = spec[v, 0]
            xk = spec[v, 1]
            be = spec[v, 2]
            ts = spec[v, 3]
            st = stops[e, s]
            if not (np.isfinite(a0) and np.isfinite(en) and np.isfinite(st)):
                continue
            cost = 2 * slip * a0
            risk = en - st + cost
            if risk <= 0 or st >= en:
                continue
            mh = 60 if xk == 3 else maxh
            last = min(n - 1, i + mh)
            hc = C[i, j]
            done = False
            for k in range(i + 1, last + 1):
                if L[k, j] <= st:
                    px = min(st, O[k, j])
                    R[e, v] = (px - en - cost) / risk
                    HOLD[e, v] = k - i
                    WHY[e, v] = 1
                    done = True
                    break
                if be == 1 and H[k, j] >= en + 1.0 * risk:
                    st = max(st, en)
                if C[k, j] > hc:
                    hc = C[k, j]
                if xk == 0 and np.isfinite(E21[k, j]) and C[k, j] < E21[k, j]:
                    R[e, v] = (C[k, j] - en - cost) / risk
                    HOLD[e, v] = k - i
                    WHY[e, v] = 2
                    done = True
                    break
                if xk == 1 and np.isfinite(S50[k, j]) and C[k, j] < S50[k, j]:
                    R[e, v] = (C[k, j] - en - cost) / risk
                    HOLD[e, v] = k - i
                    WHY[e, v] = 2
                    done = True
                    break
                if xk == 2 and np.isfinite(A[k, j]) and C[k, j] < hc - 3.0 * A[k, j]:
                    R[e, v] = (C[k, j] - en - cost) / risk
                    HOLD[e, v] = k - i
                    WHY[e, v] = 3
                    done = True
                    break
                if ts == 1 and k - i == 10 and C[k, j] < en:
                    R[e, v] = (C[k, j] - en - cost) / risk
                    HOLD[e, v] = k - i
                    WHY[e, v] = 4
                    done = True
                    break
            if not done:
                R[e, v] = (C[last, j] - en - cost) / risk
                HOLD[e, v] = last - i
                WHY[e, v] = 6 if (last == n - 1 and last - i < mh) else (4 if xk == 3 else 5)
    return R, HOLD, WHY


@nb.njit(cache=True)
def path_batch(H, L, C, A, HI, RS, ii, jj, entry):
    """Per event: mfe/mae in ATR over 20/60, new closing high (above the 252 high at i) within 20/60/120/250,
    days to it, races (+2/-1, +3/-1 ATR in 20 sessions), 2x leg within 250, worst low before the new high (%)."""
    n_ev = len(ii)
    n = C.shape[0]
    out = np.full((n_ev, 16), np.nan)
    for e in range(n_ev):
        i = ii[e]
        j = jj[e]
        a0 = A[i, j]
        en = entry[e]
        rem = n - 1 - i
        for hz_k, hz in enumerate((20, 60)):
            if rem >= hz:
                mx = -1e18
                mn = 1e18
                for k in range(i + 1, i + hz + 1):
                    mx = max(mx, H[k, j])
                    mn = min(mn, L[k, j])
                out[e, hz_k * 2] = (mx - en) / a0
                out[e, hz_k * 2 + 1] = (en - mn) / a0
        hi = HI[i, j]
        dnh = -1
        lowb = 1e18
        for k in range(i + 1, min(n, i + 251)):
            if C[k, j] > hi:
                dnh = k - i
                break
            lowb = min(lowb, L[k, j])
        for hz_k, hz in enumerate((20, 60, 120, 250)):
            if dnh > 0 and dnh <= hz:
                out[e, 4 + hz_k] = 1.0
            elif rem >= hz:
                out[e, 4 + hz_k] = 0.0
        if dnh > 0:
            out[e, 8] = dnh
            out[e, 9] = (min(lowb, en) / en - 1) * 100
        for rk, up in enumerate((2.0, 3.0)):
            if rem >= 20:
                res = 0.5
                for k in range(i + 1, i + 21):
                    if L[k, j] <= en - a0:
                        res = 0.0
                        break
                    if H[k, j] >= en + up * a0:
                        res = 1.0
                        break
                out[e, 10 + rk] = res
        if rem >= 250:
            mx = -1e18
            for k in range(i + 1, i + 251):
                mx = max(mx, H[k, j])
            out[e, 12] = 1.0 if mx >= 2 * en else 0.0
        for hk, hz in enumerate((21, 63, 126)):
            if rem >= hz:
                out[e, 13 + hk] = 1.0 if RS[i + hz, j] >= 90 else 0.0
    return out


PATH_COLS = ["mfe20_atr", "mae20_atr", "mfe60_atr", "mae60_atr", "nh20", "nh60", "nh120", "nh250", "days_to_nh",
             "dd_before_nh_pct", "race_2_1", "race_3_1", "leg2x_250", "rs90_at21", "rs90_at63", "rs90_at126"]


def stop_matrix(ii, jj, en, H, L, A, Lmin10):
    """Vectorised lg_core.stop_price for all 9 stops (same order as g.STOPS)."""
    a = A[ii, jj]
    lo = L[ii, jj]
    pl = L[ii - 1, jj]
    st = np.full((len(ii), 9), np.nan)
    st[:, 0] = lo - g.STOP_BUF_ATR * a
    st[:, 1] = np.where(pl < en, pl, np.nan)
    st[:, 2] = lo
    st[:, 3] = Lmin10[ii, jj] - g.STOP_BUF_ATR * a
    st[:, 4] = en * 0.93
    st[:, 5] = en * 0.92
    st[:, 6] = en - a
    st[:, 7] = en - 1.5 * a
    st[:, 8] = en - 2 * a
    return st


def signals(D):
    """yields (name, bool frame of signal on bar i, fill price frame); a generator to keep memory low."""
    O, H, L, C, V, A = (D[k] for k in "OHLCVA")
    e9, e21, s50 = D["e9"], D["e21"], D["s50"]
    pL, pH, pC, pA = L.shift(1), H.shift(1), C.shift(1), A.shift(1)
    ur = (L < pL) & (C > pL)
    yield ("URPDL", ur, pL)
    yield ("URPDLx", ur | ((O < pL) & (H > pL)), pL)
    yield ("URPDLp", (L < pL) & (H > pL), pL)
    yield ("URPDLc", ur, C)
    for nm, ma in (("21", e21), ("50", s50)):
        lv = ma.shift(1)
        sig = (pC > lv) & (L < lv) & (C > lv)
        yield ("UR" + nm, sig, lv)
        yield ("UR" + nm + "c", sig, C)
        yield ("UR" + nm + "p", (pC > lv) & (L < lv) & (H > lv), lv)
    lv = e21.shift(1)
    yield ("TAP21", (pC > lv) & ((L - lv).abs() <= 0.25 * A) & (C > lv), C)
    under = (C < e9).astype(np.int16)
    # consecutive closes under the 9EMA ending at i-1
    u = under.to_numpy()
    rn = np.zeros_like(u, dtype=np.int16)
    for t in range(1, len(u)):
        rn[t] = np.where(u[t] == 1, rn[t - 1] + 1, 0)
    rn_prev = np.vstack([np.zeros((1, u.shape[1]), np.int16), rn[:-1]])
    rr = pd.DataFrame(rn_prev, index=C.index, columns=C.columns)
    yield ("RECL9", (C > e9) & (rr >= 1) & (rr <= 10), C)
    yield ("PDH", (H > pH) & (pH <= H.shift(2)), np.maximum(O, pH))
    inside = (pH <= H.shift(2)) & (pL >= L.shift(2))
    rng = H - L
    nr7 = rng <= rng.rolling(7, min_periods=7).min()
    yield ("INNR", (inside | nr7.shift(1).fillna(False).astype(bool)) & (H > pH), np.maximum(O, pH))
    hc20 = C.shift(1).rolling(20, min_periods=20).max()
    bo = C > hc20
    yield ("BO20", bo & ~bo.shift(1).fillna(False).astype(bool), C)
    dn = C < pC
    yield ("PBREV", dn.shift(1).fillna(False).astype(bool) & dn.shift(2).fillna(False).astype(bool)
                  & dn.shift(3).fillna(False).astype(bool) & (C > pH), C)
    hc50 = C.rolling(50, min_periods=50).max()
    pb = C <= 0.9 * hc50
    yield ("PB10", pb & ~pb.shift(1).fillna(False).astype(bool), C)
    v50 = V.rolling(50, min_periods=50).mean().shift(1)
    yield ("GAP", ((O - pC) >= pA) & (V >= 2 * v50), C)
    yield ("ANY", C.notna(), C)


def main():
    t0 = time.time()
    D = g.base(g.load())
    import theme_radar as tr
    score = tr.rs_score(D["C"])
    liq = D["liq"]
    sc_l = score.where(liq)
    rank = sc_l.rank(axis=1, ascending=False, method="first")
    # lists read at the prior close
    top20 = (rank <= 20).shift(1).fillna(False).to_numpy(bool)
    top30 = (rank <= 30).shift(1).fillna(False).to_numpy(bool)
    rsp = D["RS"].shift(1).to_numpy(float)
    liqp = liq.shift(1).fillna(False).to_numpy(bool)
    rs90 = liqp & (rsp >= 90)
    base = liqp & (rsp < 90) & np.isfinite(rsp)
    rankp = rank.shift(1).to_numpy(float)
    D["C"].shape[1]
    etf = np.isin(D["C"].columns, ["SPY", "QQQ"])
    print("loaded", round(time.time() - t0), flush=True)

    H, L, C, O, A = (np.ascontiguousarray(D[k].to_numpy(float)) for k in "HLCOA")
    E21, S50 = (np.ascontiguousarray(D[k].to_numpy(float)) for k in ("e21", "s50"))
    HI = np.ascontiguousarray(D["C"].shift(1).rolling(252, min_periods=200).max().to_numpy(float))
    HI = np.fmax(HI, C)  # new high = close above the highest close up to and including the entry bar
    RSa = np.ascontiguousarray(D["RS"].to_numpy(float))
    n = C.shape[0]
    # forward-return medians for the opportunity-cost family
    Q = D["qqq"].to_numpy(float)
    q200 = D["s200"]["QQQ"].to_numpy(float)
    med = {}
    for hz in (20, 60, 120):
        fr = (D["C"].shift(-hz) / D["C"] - 1) * 100
        med[("u", hz)] = fr.where(liq).median(axis=1).to_numpy()
        med[("l", hz)] = fr.where(liq & (D["RS"] >= 90)).median(axis=1).to_numpy()
    del D["TR"]
    Lmin10 = D["L"].rolling(10, min_periods=1).min().to_numpy(float)
    frames = []
    valid_t = np.zeros(n, bool)
    valid_t[262:n - 1] = True
    for name, sig, fill in signals(D):
        sg = sig.fillna(False).to_numpy(bool) & valid_t[:, None]
        sg[:, etf] = False
        fp = fill.to_numpy(float)
        lead = sg & rs90
        ti, tj = np.nonzero(lead)
        if name == "ANY" and len(ti) > CAP_ANY_LEAD:
            # keep every top30 day, sample the rest
            keep = top30[ti, tj] | (RNG.random(len(ti)) < (CAP_ANY_LEAD / len(ti)))
            ti, tj = ti[keep], tj[keep]
        bi, bj = np.nonzero(sg & base)
        if len(bi) > CAP_BASE:
            k = RNG.choice(len(bi), CAP_BASE, replace=False)
            bi, bj = bi[k], bj[k]
        ii = np.concatenate([ti, bi]).astype(np.int64)
        jj = np.concatenate([tj, bj]).astype(np.int64)
        en = fp[ii, jj]
        ok = np.isfinite(en) & np.isfinite(A[ii, jj])
        ii, jj, en = ii[ok], jj[ok], en[ok]
        stops = stop_matrix(ii, jj, en, H, L, A, Lmin10)
        R, HOLD, WHY = sim_batch(H, L, C, O, A, E21, S50, ii, jj, en, stops, SPEC, SLIP, g.MAX_HOLD)
        P = path_batch(H, L, C, A, HI, RSa, ii, jj, en)
        df = pd.DataFrame(dict(t=ii, j=jj, entry=name, fill=en, close=C[ii, jj], atr=A[ii, jj],
                               top20=top20[ii, jj], top30=top30[ii, jj], rs90=rs90[ii, jj], base=base[ii, jj],
                               rank_prev=rankp[ii, jj], rs_prev=rsp[ii, jj],
                               tape_up=(Q[ii - 1] > q200[ii - 1])))
        for s_k, s_n in enumerate(STOP_NAMES):
            df["stopatr_" + s_n] = ((en - stops[:, s_k]) / A[ii, jj]).astype("float32")
            df["stoppct_" + s_n] = ((en - stops[:, s_k]) / en * 100).astype("float32")
        Rdf = pd.DataFrame(R.astype("float32"), columns=VNAMES)
        Hdf = pd.DataFrame(HOLD, columns=["hold_" + v[2:] for v in VNAMES])
        Wdf = pd.DataFrame(WHY, columns=["why_" + v[2:] for v in VNAMES])
        Pdf = pd.DataFrame(P.astype("float32"), columns=PATH_COLS)
        Fw = {}
        for hz in (20, 60, 120):
            okh = ii + hz < n
            fw = np.full(len(ii), np.nan)
            fw[okh] = (C[ii[okh] + hz, jj[okh]] / en[okh] - 1) * 100
            Fw[f"fwd{hz}"] = fw
            qq = np.full(len(ii), np.nan)
            qq[okh] = (Q[ii[okh] + hz] / Q[ii[okh]] - 1) * 100
            Fw[f"xs_qqq{hz}"] = fw - qq
            Fw[f"xs_univ{hz}"] = fw - med[("u", hz)][ii]
            Fw[f"xs_leaders{hz}"] = fw - med[("l", hz)][ii]
        df = pd.concat([df, Rdf, Hdf, Wdf, Pdf, pd.DataFrame(Fw).astype("float32")], axis=1)
        frames.append(df)
        if name in STRICT:
            # strict same-day stop (ours, worst case): on a day that closed under the fill, assume the low came after
            # the fill, so day-low stops are hit at -1R and any stop inside the day's range is hit at -1R.
            failed = C[ii, jj] < en
            R2, H2, W2 = R.copy(), HOLD.copy(), WHY.copy()
            for v in range(SPEC.shape[0]):
                sk = SPEC[v, 0]
                hit = failed & (np.isfinite(R2[:, v])) & ((sk in (0, 2)) | (L[ii, jj] <= stops[:, sk]))
                R2[hit, v], H2[hit, v], W2[hit, v] = -1.0, 0, 1
            d2 = df.copy()
            d2["entry"] = name + "S"
            d2[VNAMES] = R2.astype("float32")
            d2[["hold_" + v[2:] for v in VNAMES]] = H2
            d2[["why_" + v[2:] for v in VNAMES]] = W2
            frames.append(d2)
            print(name + "S", "failed-day share", round(float(failed.mean()), 3), flush=True)
        print(name, len(df), "lead", int(df.rs90.sum()), "top30", int(df.top30.sum()), round(time.time() - t0), flush=True)
    E = pd.concat(frames, ignore_index=True)
    E["date"] = D["C"].index[E.t.to_numpy()]
    E["ticker"] = np.asarray(D["C"].columns)[E.j.to_numpy()]
    E["year"] = E.date.dt.year
    E.to_parquet(OUT / "events.parquet")
    print("done", E.shape, round(time.time() - t0), flush=True)


def check_against_core(n_check=300):
    """Cross-check numba sims against lg_core.r_menu on random events."""
    D = g.base(g.load())
    H, L, C, O, A = (np.ascontiguousarray(D[k].to_numpy(float)) for k in "HLCOA")
    E21, S50 = (np.ascontiguousarray(D[k].to_numpy(float)) for k in ("e21", "s50"))
    ii = RNG.integers(300, C.shape[0] - 5, n_check)
    jj = RNG.integers(0, C.shape[1], n_check)
    en = C[ii, jj]
    Lmin10 = D["L"].rolling(10, min_periods=1).min().to_numpy(float)
    stops = stop_matrix(ii, jj, en, H, L, A, Lmin10)
    for e in range(n_check):  # vectorised stops vs lg_core.stop_price
        for s_k, s_n in enumerate(STOP_NAMES):
            b = g.stop_price(s_n, ii[e], en[e], H[:, jj[e]], L[:, jj[e]], A[:, jj[e]])
            a = stops[e, s_k]
            if not ((np.isnan(a) and np.isnan(b)) or abs(a - b) < 1e-9):
                print("stop mismatch", s_n, a, b)
    R, _, _ = sim_batch(H, L, C, O, A, E21, S50, ii.astype(np.int64), jj.astype(np.int64), en, stops, SPEC, SLIP, g.MAX_HOLD)
    bad = 0
    for e in range(n_check):
        j = jj[e]
        m = g.r_menu(ii[e], en[e], H[:, j], L[:, j], C[:, j], O[:, j], A[:, j], E21[:, j], S50[:, j])
        for v, nm in enumerate(VNAMES):
            a, b = R[e, v], m.get(nm, np.nan)
            if not ((np.isnan(a) and np.isnan(b)) or abs(a - b) < 1e-6):
                bad += 1
    print("mismatches", bad, "of", n_check * len(VNAMES))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "check":
        check_against_core()
    else:
        main()
