"""build_opt2.py — option 2, EARLY EMERGENCE (leader-greens, 2026-12-24). Every choice here is OURS.

Question: what does a future RS leader look like 1-3 months BEFORE it reaches the top of the RS ranks?

Sample (ours): every 5th session from 2018-01-02; liquid (lg_core.liq: 50d $vol >= $20M, price >= $5); RS rating 40-89;
and RS < 90 on every one of the last 63 sessions (a fresh emergence, not a returning ex-leader). Decision at t's close.
Labels / outcomes (ours): see outcomes() — lbl_rs90_63, lbl_leader63, lbl_big, y_* returns/excess, path, leadership,
early premium. Entries (ours): E0 close at t; E1 U&R prior-day low; E2 21EMA reclaim; E3 prior-day-high break (all within
20 sessions); E4 close of the first RS>=90 day (within 126, "waiting for the rank"); E5 U&R prior-day low after that day.
R for each with the full stop x exit menu (fastsim.menu == lg_core.r_menu; owner stop 0.1 ATR under the entry-day low).

Writes /mnt/project-files/leader-greens/opt2/events.parquet (keys + ~350 features + outcomes) and lib.parquet.
Rerun:
  pip install numba            # only needed once (fast simulator)
  python3 -I /mnt/project-files/leader-greens/opt2/build_opt2.py           # ~15 min
  python3 -I /mnt/project-files/leader-greens/opt2/analyze_opt2.py         # ~15 min
"""
import sys
import time

sys.path.insert(0, "/mnt/project-files/leader-greens/code")
sys.path.insert(0, "/mnt/project-files/leader-greens/opt2")
from pathlib import Path

import numpy as np
import pandas as pd

import fastsim as fs
import lg_core as g
import lg_features as f

OUT = Path("/mnt/project-files/leader-greens/opt2")
STEP = 5
START = "2018-01-01"
RS_LO, RS_HI = 40, 89
FRESH = 63
LOOK = 20
WAIT = 126


def _since(hit):
    return f._since(hit)


def emergence_features(D):
    """Own emergence features (ours). Yields (name, definition, frame or series). Rows <= t only."""
    C, H, L, O, V, A, RS, liq = (D[k] for k in ("C", "H", "L", "O", "V", "A", "RS", "liq"))
    spy, qqq = D["spy"], D["qqq"]
    d10 = RS - RS.shift(10)
    yield "em_rs_accel10", "RS change last 10 minus RS change the 10 before", d10 - d10.shift(10)
    d21 = RS - RS.shift(21)
    yield "em_rs_accel21", "RS change last 21 minus RS change the 21 before", d21 - d21.shift(21)
    yield "em_rs_vs_max252", "RS minus its own 252-session max", RS - RS.rolling(252, min_periods=60).max()
    yield "em_rs_min126", "lowest RS in 126 sessions", RS.rolling(126, min_periods=20).min()
    yield "em_rs_rise_from_min63", "RS minus its 63-session min", RS - RS.rolling(63, min_periods=10).min()
    yield "em_rs_days80_63", "sessions with RS >= 80 in 63", (RS >= 80).rolling(63, min_periods=1).sum()
    yield "em_rs_days70_21", "sessions with RS >= 70 in 21", (RS >= 70).rolling(21, min_periods=1).sum()
    yield "em_rs_up_weeks10", "weeks (5-session steps) with RS up, last 10 weeks", sum((RS.shift(5 * k) > RS.shift(5 * k + 5)).astype(float) for k in range(10))
    rl = C.div(spy, axis=0)
    rlq = C.div(qqq, axis=0)
    rl252 = rl.rolling(252, min_periods=126).max()
    rl63 = rl.rolling(63, min_periods=30).max()
    hi63 = C.rolling(63, min_periods=30).max()
    nh = rl >= rl252
    yield "em_rsl_nh252", "RS line (vs SPY) at a 252-session high today (1/0)", nh.astype(float)
    yield "em_rsl_nh_count21", "RS line 252-session highs in the last 21", nh.rolling(21, min_periods=1).sum()
    yield "em_rsl_nh_count63", "RS line 252-session highs in the last 63", nh.rolling(63, min_periods=1).sum()
    lead = (rl >= rl63) & (C < hi63)
    yield "em_rsl_lead_price10", "days in 10 the RS line is at a 63-high while price is not", lead.rolling(10, min_periods=1).sum()
    yield "em_rsl_nh_price_off5", "RS line at 252-high while price 5%+ below its 252 high (1/0)", (nh & (C < D["hi252"] * 0.95)).astype(float)
    yield "em_rslq_nh252", "RS line vs QQQ at a 252-session high (1/0)", (rlq >= rlq.rolling(252, min_periods=126).max()).astype(float)
    yield "em_rsl_slope63", "RS line % change over 63", (rl / rl.shift(63) - 1) * 100
    b200 = C < D["s200"]
    db = b200.rolling(252, min_periods=100).sum()
    yield "em_days_below200_252", "closes below the 200SMA in the last 252", db
    sb = _since(b200)
    yield "em_first_above200", "back above the 200SMA within 10 sessions after 100+ of 252 below (1/0)", ((sb <= 10) & (db >= 100)).astype(float)
    mx126, mn126 = C.rolling(126, min_periods=60).max(), C.rolling(126, min_periods=60).min()
    yield "em_base_depth126", "range of closes in 126 as % of the high (base depth)", (mx126 - mn126) / mx126 * 100
    mx63, mn63 = C.rolling(63, min_periods=30).max(), C.rolling(63, min_periods=30).min()
    yield "em_base_depth63", "range of closes in 63 as % of the high", (mx63 - mn63) / mx63 * 100
    hi504 = C.rolling(504, min_periods=300).max()
    yield "em_pct_from_hi504", "% below the 504-session (2y) closing high", (C / hi504 - 1) * 100
    yield "em_since_hi504", "sessions since the 504-session closing high", _since(C >= hi504)
    ath = C.cummax()
    yield "em_pct_from_ath", "% below the highest close since the panel start (2016-12)", (C / ath - 1) * 100
    yield "em_vol_10_252", "10-session avg volume / 252-session avg", V.rolling(10).mean() / V.rolling(252, min_periods=120).mean()
    yield "em_dv_chg252", "50d $ volume / its value 252 sessions ago", D["DV50"] / D["DV50"].shift(252)
    up = C > C.shift(1)
    yield "em_upvol_share63", "share of 63-session volume on up days", (V * up).rolling(63).sum() / V.rolling(63).sum()
    v50 = V.rolling(50, min_periods=20).mean()
    gap = (O - C.shift(1)) / A.shift(1)
    gv = (gap >= 1) & (V >= 2 * v50.shift(1))
    yield "em_gapvol_63", "gaps up 1+ ATR on 2x volume in 63 (earnings-gap proxy)", gv.rolling(63, min_periods=1).sum()
    yield "em_gapvol_126", "gaps up 1+ ATR on 2x volume in 126", gv.rolling(126, min_periods=1).sum()
    yield "em_since_gapvol", "sessions since the last 1+ ATR gap up on 2x volume", _since(gv)
    yield "em_maxgap_atr63", "largest open gap up in 63, ATR", gap.rolling(63, min_periods=10).max()
    gl = L.where(gv).ffill(limit=63)
    yield "em_gap_held", "close above the low of the last big-volume gap day (within 63) (1/0; nan if none)", (C > gl).astype(float).where(gl.notna())
    gc = C.where(gv).ffill(limit=63)
    yield "em_gap_follow_pct", "% close vs the close of the last big-volume gap day (within 63)", (C / gc - 1) * 100
    bigup = (C.diff() / A.shift(1)).where(V >= 2 * v50.shift(1))
    yield "em_bigvol_up_atr63", "largest close-to-close up move on 2x volume in 63, ATR", bigup.rolling(63, min_periods=1).max()
    mxw = np.maximum(np.maximum(C, C.shift(5)), C.shift(10))
    mnw = np.minimum(np.minimum(C, C.shift(5)), C.shift(10))
    yield "em_tight_wk3", "range of the last 3 weekly closes, % of price", (mxw - mnw) / C * 100
    yield "em_tight_wk3_atr", "range of the last 3 weekly closes, ATR", (mxw - mnw) / A
    atrp = A / C
    yield "em_atrp_vs126", "ATR% / its 126-session mean (contraction < 1)", atrp / atrp.rolling(126, min_periods=60).mean()
    s50, s150, s200 = D["s50"], D["s150"], D["s200"]
    lo252, hi252 = D["lo252"], D["hi252"]
    tt = ((C > s150) & (C > s200)).astype(int) + (s150 > s200) + (s200 > s200.shift(21)) + ((s50 > s150) & (s50 > s200)) + \
        (C > s50) + (C >= lo252 * 1.25) + (C >= hi252 * 0.75)
    yield "em_template7", "Minervini trend template, 7 price criteria met (0-7; RS criterion left out)", tt.astype(float)
    yield "em_stage2", "close > 150SMA > 200SMA and 200SMA rising over 21 (1/0)", ((C > s150) & (s150 > s200) & (s200 > s200.shift(21))).astype(float)
    dnv = V.where(~up)
    mxd = dnv.rolling(10, min_periods=1).max().shift(1)
    pp = up & (V > mxd)
    yield "em_pocket_pivots21", "pocket pivots in 21 (up day, volume > max down-day volume of prior 10)", pp.rolling(21, min_periods=1).sum()
    first = C.notna().cumsum()
    yield "em_listed_days", "sessions with a close since the panel start (2016-12; IPO age proxy)", first.astype(float)
    yield "em_hi_count_21", "new 252-session closing highs in the last 21", (C >= hi252).rolling(21, min_periods=1).sum()
    yield "em_close_vs_hi252_atr", "close minus 252-session high, ATR", (C - hi252) / A
    Lq = liq & C.notna()
    for n in (21, 63):
        r = (C / C.shift(n) - 1).where(Lq)
        yield f"em_ret{n}_xrank", f"cross-sectional pct rank of the {n}-session return among liquid names", r.rank(axis=1, pct=True)
        yield f"em_ret{n}_xs_univ", f"{n}-session return minus the liquid-universe median, %", (C / C.shift(n) - 1).sub(r.median(axis=1), axis=0) * 100
    yield "em_up_weeks10", "up weeks in the last 10 (5-session steps)", sum((C.shift(5 * k) > C.shift(5 * k + 5)).astype(float) for k in range(10))
    rsr = (RS - RS.shift(21) > 0) & Lq
    yield "em_mkt_pct_rs_rising21", "% of liquid names with RS up over 21 sessions", rsr.sum(axis=1) / Lq.sum(axis=1) * 100
    new90 = (RS >= 90) & (RS.shift(21).rolling(42, min_periods=1).max() < 90) & Lq
    yield "em_mkt_new_leaders", "liquid names newly at RS >= 90 (not in the 42 sessions before 21 ago)", new90.sum(axis=1).astype(float)
    yield "em_mkt_n_rs90", "liquid names with RS >= 90", ((RS >= 90) & Lq).sum(axis=1).astype(float)


def read_em(D, rows, cols):
    out = {}
    meta = {}
    for name, text, v in emergence_features(D):
        a = v.to_numpy(float) if hasattr(v, "to_numpy") else np.asarray(v, float)
        out[name] = (a[rows] if a.ndim == 1 else a[rows, cols]).astype("float32")
        meta[name] = text
    return pd.DataFrame(out), meta


def group_extra(D, rows, cols, t2i):
    """Group extras (ours): per (date, industry) of today's Finviz members, self included: median 21-session RS change,
    % of members with RS rising 21, % at a 63-session closing high, the stock's RS percentile inside its group, and
    the group's count of members that turned RS >= 90 in the last 21 sessions."""
    C, RS = D["C"], D["RS"]
    names = C.columns
    gid = np.array([hash(t2i.get(t, "?")) for t in names])
    has = np.array([t in t2i for t in names])
    rs = RS.to_numpy(float)
    rch = (RS - RS.shift(21)).to_numpy(float)
    hi63 = (C >= C.rolling(63, min_periods=30).max()).to_numpy(float)
    new90 = ((RS >= 90) & (RS.shift(21) < 90)).rolling(21, min_periods=1).max().to_numpy(float)
    res = {k: np.full(len(rows), np.nan, "float32") for k in ("g_rschg21_med", "g_pct_rs_up21", "g_pct_hi63", "g_rs_pct_in_group", "g_new90_21")}
    ug = np.unique(gid[has])
    groups = {u: np.where((gid == u) & has)[0] for u in ug}
    rows = np.asarray(rows)
    cols = np.asarray(cols)
    for r in np.unique(rows):
        idx = np.where(rows == r)[0]
        for u, mem in groups.items():
            if len(mem) < 4:
                continue
            sel = idx[np.isin(cols[idx], mem)]
            if len(sel) == 0:
                continue
            v = rs[r, mem]
            ok = np.isfinite(v)
            if ok.sum() < 3:
                continue
            res["g_rschg21_med"][sel] = np.nanmedian(rch[r, mem])
            res["g_pct_rs_up21"][sel] = np.nanmean(rch[r, mem] > 0) * 100
            res["g_pct_hi63"][sel] = np.nanmean(hi63[r, mem]) * 100
            res["g_new90_21"][sel] = np.nansum(new90[r, mem])
            vv = v[ok]
            res["g_rs_pct_in_group"][sel] = [(vv < rs[r, c]).mean() for c in cols[sel]]
    return pd.DataFrame(res)


def fwd_max(a, n):
    """max of a[t+1 .. t+n] per row (nan-aware), via reversed rolling."""
    s = pd.DataFrame(a[::-1])
    m = s.rolling(n, min_periods=1).max().to_numpy()[::-1]
    out = np.full_like(m, np.nan)
    out[:-1] = m[1:]
    return out


def outcomes(D, rows, cols):
    C, H, L, RS = (D[k].to_numpy(float) for k in ("C", "H", "L", "RS"))
    hi252 = D["hi252"].to_numpy(float)
    q = D["qqq"].to_numpy(float)
    D["liq"].to_numpy(bool)
    n = len(C)
    rows = np.asarray(rows)
    cols = np.asarray(cols)
    rem = n - 1 - rows
    Y = {"fwd_avail": rem.astype(float)}

    def lab(hit, h):
        return np.where(hit, 1.0, np.where(rem >= h, 0.0, np.nan))

    rs90 = (RS >= 90).astype(float)
    ld = ((RS >= 90) & (C >= hi252)).astype(float)
    for h in (21, 63, 126):
        Y[f"lbl_rs90_{h}"] = lab(fwd_max(rs90, h)[rows, cols] >= 1, h)
    Y["lbl_rs80_63"] = lab(fwd_max((RS >= 80).astype(float), 63)[rows, cols] >= 1, 63)
    Y["lbl_leader63"] = lab(fwd_max(ld, 63)[rows, cols] >= 1, 63)
    Y["lbl_leader126"] = lab(fwd_max(ld, 126)[rows, cols] >= 1, 126)
    mh252 = fwd_max(H, 252)[rows, cols]
    c0 = C[rows, cols]
    Y["y_mfe252"] = np.where(rem >= 252, (mh252 / c0 - 1) * 100, np.nan)
    big2 = (mh252 / c0 >= 2)
    Y["lbl_2x252"] = lab(big2, 252)
    Y["lbl_big"] = np.where((Y["lbl_leader63"] == 1) & big2, 1.0, np.where((Y["lbl_leader63"] == 0) | (rem >= 252), 0.0, np.nan))
    Y["lbl_big50"] = np.where((Y["lbl_leader63"] == 1) & (mh252 / c0 >= 1.5), 1.0, np.where((Y["lbl_leader63"] == 0) | (rem >= 252), 0.0, np.nan))
    # path: new 252 closing high (above hi252 at t) within h
    for h in (20, 60, 120, 250):
        mc = fwd_max(C, h)[rows, cols]
        Y[f"y_nh{h}"] = lab(mc > hi252[rows, cols], h)
    # forward returns, excess vs QQQ, liquid-universe median, median RS>=90 name ("next-best leader")
    Cdf = D["C"]
    for h in (21, 63, 126, 252):
        fr = (Cdf.shift(-h) / Cdf - 1) * 100
        umed = fr.where(D["liq"]).median(axis=1).to_numpy()
        lmed = fr.where(D["liq"] & (D["RS"] >= 90)).median(axis=1).to_numpy()
        frr = fr.to_numpy()[rows, cols]
        Y[f"y_fwd{h}"] = frr
        qq = (q[np.minimum(rows + h, n - 1)] / q[rows] - 1) * 100
        Y[f"y_xs_qqq{h}"] = np.where(rem >= h, frr - qq, np.nan)
        Y[f"y_xs_univ{h}"] = frr - umed[rows]
        Y[f"y_xs_leaders{h}"] = frr - lmed[rows]
        del fr
    for h in (21, 63, 126):
        rr = np.minimum(rows + h, n - 1)
        Y[f"y_rs90_at{h}"] = np.where(rem >= h, (RS[rr, cols] >= 90).astype(float), np.nan)
        Y[f"y_rs80_at{h}"] = np.where(rem >= h, (RS[rr, cols] >= 80).astype(float), np.nan)
    # first RS>=90 day within WAIT; early premium; persistence after it; drawdown before; races
    dfirst = np.full(len(rows), np.nan)
    prem = np.full(len(rows), np.nan)
    pers63 = np.full(len(rows), np.nan)
    days80 = np.full(len(rows), np.nan)
    ddb = np.full(len(rows), np.nan)
    race = {k: np.full(len(rows), np.nan) for k in ("y_race_2_1", "y_race_3_1", "y_race_3_15")}
    A = D["A"].to_numpy(float)
    for e in range(len(rows)):
        t, j = rows[e], cols[e]
        seg = RS[t + 1:min(n, t + WAIT + 1), j]
        hit = np.where(seg >= 90)[0]
        if len(hit):
            fi = t + 1 + hit[0]
            dfirst[e] = fi - t
            prem[e] = (C[fi, j] / C[t, j] - 1) * 100
            ddb[e] = (np.nanmin(L[t + 1:fi + 1, j]) / C[t, j] - 1) * 100
            if fi + 63 < n:
                pers63[e] = float(RS[fi + 63, j] >= 90)
            if fi + 126 < n:
                days80[e] = np.nanmean(RS[fi:fi + 127, j] >= 80)
        if t + 20 < n:
            a = A[t, j]
            for key, up_, dn_ in (("y_race_2_1", 2, 1), ("y_race_3_1", 3, 1), ("y_race_3_15", 3, 1.5)):
                res = 0.5
                for k in range(t + 1, t + 21):
                    if L[k, j] <= C[t, j] - dn_ * a:
                        res = 0.0
                        break
                    if H[k, j] >= C[t, j] + up_ * a:
                        res = 1.0
                        break
                race[key][e] = res
    Y["y_days_to_rs90"] = dfirst
    Y["y_early_premium"] = prem
    Y["y_dd_before_rs90"] = ddb
    Y["y_persist90_63"] = pers63
    Y["y_share80_126_after"] = days80
    Y.update(race)
    return pd.DataFrame(Y)


def main():
    t0 = time.time()
    D = g.base(g.load())
    vix = pd.read_parquet(g.PANEL / "vix.parquet").iloc[:, 0]
    D["VIX"] = vix.reindex(D["C"].index).ffill()
    _, t2i = g.industries()
    print("loaded", round(time.time() - t0), flush=True)
    idx = D["C"].index
    r0 = int(np.searchsorted(idx, pd.Timestamp(START)))
    samp = np.arange(r0, len(idx), STEP)
    RS = D["RS"]
    fresh = RS.rolling(FRESH, min_periods=FRESH).max() < 90
    ok = D["liq"] & (RS >= RS_LO) & (RS <= RS_HI) & fresh
    ok = ok.to_numpy(bool).copy()
    ok[:, [D["C"].columns.get_loc("SPY"), D["C"].columns.get_loc("QQQ")]] = False
    rr, cc = np.nonzero(ok[samp])
    rows = samp[rr]
    cols = cc
    print("events", len(rows), round(time.time() - t0), flush=True)
    keys = pd.DataFrame(dict(t=rows, j=cols, date=idx[rows].values, ticker=D["C"].columns[cols].values))
    X1, m1 = f.read(D, rows, cols)
    print("own features", X1.shape, round(time.time() - t0), flush=True)
    X2, m2 = read_em(D, rows, cols)
    print("em features", X2.shape, round(time.time() - t0), flush=True)
    X3 = f.group_features(D, rows, cols, t2i)
    X4 = group_extra(D, rows, cols, t2i)
    print("group", round(time.time() - t0), flush=True)
    Y = outcomes(D, rows, cols)
    print("outcomes", round(time.time() - t0), flush=True)
    # R through entries
    T = lambda k: np.ascontiguousarray(D[k].to_numpy(float).T)
    Ht, Lt, Ct, Ot, At, E21t, S50t, RSt = (T(k) for k in ("H", "L", "C", "O", "A", "e21", "s50", "RS"))
    K, P = fs.find_entries(rows.astype(np.int64), cols.astype(np.int64), Ht, Lt, Ct, Ot, E21t, RSt, LOOK, WAIT)
    names = fs.col_names()
    Rparts = []
    for e in range(6):
        ok_e = K[:, e] >= 0
        out = np.full((len(rows), len(names)), np.nan, np.float32)
        if ok_e.any():
            out[ok_e] = fs.menu(K[ok_e, e], cols[ok_e].astype(np.int64), P[ok_e, e], Ht, Lt, Ct, Ot, At, E21t, S50t, g.MAX_HOLD)
        df_e = pd.DataFrame(out, columns=[f"E{e}_{c}" for c in names])
        df_e[f"E{e}_lag"] = np.where(ok_e, K[:, e] - rows, np.nan).astype("float32")
        df_e[f"E{e}_bar"] = K[:, e]
        Rparts.append(df_e)
        print("R entry", e, int(ok_e.sum()), round(time.time() - t0), flush=True)
    R = pd.concat(Rparts, axis=1)
    df = pd.concat([keys, X1, X2, X3, X4, Y, R], axis=1)
    df.to_parquet(OUT / "events.parquet")
    meta = {k: list(v) for k, v in m1.items()}
    meta.update({k: ["emergence", v] for k, v in m2.items()})
    import json
    json.dump(meta, open(OUT / "feature_meta.json", "w"), indent=0)
    print("written", df.shape, round(time.time() - t0), flush=True)
    del R, Rparts, Ht, Lt, Ct, Ot, At, E21t, S50t, RSt
    Lb, ml = f.library(D, rows, cols)
    Lb.to_parquet(OUT / "lib.parquet")
    json.dump({k: list(v) for k, v in ml.items()}, open(OUT / "lib_meta.json", "w"), indent=0)
    print("done", Lb.shape, round(time.time() - t0), flush=True)


def check():
    """Validate fastsim.menu against lg_core.r_menu on random trades."""
    D = g.base(g.load())
    rng = np.random.default_rng(1)
    C = D["C"].to_numpy(float)
    T = lambda k: np.ascontiguousarray(D[k].to_numpy(float).T)
    Ht, Lt, Ct, Ot, At, E21t, S50t = (T(k) for k in ("H", "L", "C", "O", "A", "e21", "s50"))
    tt = rng.integers(300, len(C) - 5, 300)
    jj = rng.integers(0, C.shape[1], 300)
    keep = np.isfinite(C[tt, jj]) & np.isfinite(D["A"].to_numpy()[tt, jj])
    tt, jj = tt[keep], jj[keep]
    px = C[tt, jj]
    out = fs.menu(tt.astype(np.int64), jj.astype(np.int64), px, Ht, Lt, Ct, Ot, At, E21t, S50t, g.MAX_HOLD)
    names = fs.col_names()
    bad = 0
    for e in range(len(tt)):
        j = jj[e]
        ref = g.r_menu(tt[e], px[e], Ht[j], Lt[j], Ct[j], Ot[j], At[j], E21t[j], S50t[j])
        for k, c in enumerate(names[:45]):
            a, b = ref[c], out[e, k]
            if not ((np.isnan(a) and np.isnan(b)) or abs(a - b) < 1e-3 * max(1, abs(a))):
                bad += 1
                if bad < 10:
                    print("mismatch", e, c, a, b)
    print("checked", len(tt), "trades, mismatches", bad)


if __name__ == "__main__":
    if "--check" in sys.argv:
        check()
    else:
        main()
