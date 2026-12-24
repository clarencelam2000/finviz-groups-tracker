"""build_groups.py — option 3, group ignition (leader-greens, 2026-12-24). Step 1 of 3.

Builds daily group measures from member bars for Finviz industries and themes (today's members; SURVIVORSHIP: names
that died or left a group are missing), then ~300 group features, the ignition-event candidates (grid) and group
outcomes. Every definition, threshold and window here is OURS.

Groups: industries from industry_members.json (a name in one industry); themes from theme_members.json with the app's
fallback de-dup rule (scripts/theme_breadth.dedupe_themes, THEME_MAX_SHARED=3: a name in more than 3 themes is dropped
from all themes; there is no sub-theme file in the panel, so the home-theme rule cannot run). Groups need >= 5 members
with bars.

Group index = the app's basket index: compounds the MEDIAN member's daily return (theme_radar.basket_index).

Writes (in this folder):
  gfeat.parquet   long table (t, date, group, gtype) x group features + outcomes, every session
  gevents.parquet ignition events: (def, t, date, group) + features + outcomes (one per group per 126 sessions per def)
Rerun: python3 -I build_groups.py   (~4 min)
Check figure: gevents rows for def 'B_idxhi_base252' should be in the low hundreds.
"""
import json
import sys
import time

sys.path.insert(0, "/mnt/project-files/leader-greens/code")
from pathlib import Path

import numpy as np
import pandas as pd

import lg_core as g

OUT = Path("/mnt/project-files/leader-greens/opt3")
COOLDOWN = 126   # ours: one event per group per definition per 126 sessions
MIN_MEMBERS = 5


def dedupe_themes(themes, max_shared=3):
    count = {}
    for ts in themes.values():
        for t in set(ts):
            count[t] = count.get(t, 0) + 1
    return {k: [t for t in v if count[t] <= max_shared] for k, v in themes.items()}


def groups(cols):
    ind = json.load(open(g.PANEL / "industry_members.json"))["industries"]
    th = dedupe_themes(json.load(open(g.PANEL / "theme_members.json"))["themes"])
    cs = set(cols)
    out = {}
    for k, v in ind.items():
        m = [t for t in dict.fromkeys(v) if t in cs and t not in ("SPY", "QQQ")]
        if len(m) >= MIN_MEMBERS:
            out["I:" + k] = m
    for k, v in th.items():
        m = [t for t in dict.fromkeys(v) if t in cs and t not in ("SPY", "QQQ")]
        if len(m) >= MIN_MEMBERS:
            out["T:" + k] = m
    return out


def since_true(a):
    """a: (T, G) bool -> sessions since last True (nan before first)."""
    row = np.arange(len(a))[:, None]
    last = np.maximum.accumulate(np.where(a, row, -1), axis=0)
    return np.where(last >= 0, row - last, np.nan).astype(float)


def measures(D, G):
    C, O, V, A, RS = D["C"], D["O"], D["V"], D["A"], D["RS"]
    raw = pd.read_parquet(g.PANEL / "c.parquet").reindex(index=C.index, columns=C.columns)
    has = raw.notna() & RS.notna()
    r1 = raw.pct_change(fill_method=None)
    V50 = g.sma(V, 50).shift(1)
    vr = (V / V50).where(V50 > 0)
    gap = ((O - C.shift(1)) >= A.shift(1)) & (V >= 2 * V50)
    r21 = C / C.shift(21) - 1
    r63 = C / C.shift(63) - 1
    flags = dict(ab21=C > D["e21"], ab50=C > D["s50"], ab200=C > D["s200"], nh=(C >= D["hi252"]) & D["hi252"].notna(),
                 rs80=RS >= 80, rs90=RS >= 90, gap=gap)
    T = len(C)
    names = list(G)
    M = {k: np.full((T, len(names)), np.nan) for k in
         ["n", "idx_r", "pct_ab21", "pct_ab50", "pct_ab200", "pct_nh", "sh_rs80", "sh_rs90", "n_rs90", "n_rs80",
          "med_rs", "mean_rs", "top3_rs", "disp63", "med_r21", "med_r63", "med_vr", "n_gap"]}
    hv = has.to_numpy(bool)
    F = {k: v.to_numpy(bool) for k, v in flags.items()}
    rsa, r1a, vra, r21a, r63a = (x.to_numpy(float) for x in (RS, r1, vr, r21, r63))
    col = {c: i for i, c in enumerate(C.columns)}
    for gi, gname in enumerate(names):
        jj = np.array([col[t] for t in G[gname]])
        h = hv[:, jj]
        n = h.sum(1).astype(float)
        M["n"][:, gi] = n
        nz = np.where(n > 0, n, np.nan)
        for k, src in (("pct_ab21", "ab21"), ("pct_ab50", "ab50"), ("pct_ab200", "ab200"), ("pct_nh", "nh"),
                       ("sh_rs80", "rs80"), ("sh_rs90", "rs90")):
            M[k][:, gi] = (F[src][:, jj] & h).sum(1) / nz * 100
        M["n_rs90"][:, gi] = (F["rs90"][:, jj] & h).sum(1)
        M["n_rs80"][:, gi] = (F["rs80"][:, jj] & h).sum(1)
        M["n_gap"][:, gi] = (F["gap"][:, jj] & h).sum(1)
        rs = np.where(h, rsa[:, jj], np.nan)
        with np.errstate(all="ignore"):
            import warnings
            warnings.simplefilter("ignore")
            M["med_rs"][:, gi] = np.nanmedian(rs, 1)
            M["mean_rs"][:, gi] = np.nanmean(rs, 1)
            srt = -np.sort(-np.nan_to_num(rs, nan=-1), 1)[:, :3]
            M["top3_rs"][:, gi] = np.where(srt >= 0, srt, np.nan).mean(1)
            M["idx_r"][:, gi] = np.nanmedian(r1a[:, jj], 1)
            M["disp63"][:, gi] = np.nanstd(np.where(h, r63a[:, jj], np.nan), 1) * 100
            M["med_r21"][:, gi] = np.nanmedian(np.where(h, r21a[:, jj], np.nan), 1) * 100
            M["med_r63"][:, gi] = np.nanmedian(np.where(h, r63a[:, jj], np.nan), 1) * 100
            M["med_vr"][:, gi] = np.nanmedian(np.where(h, vra[:, jj], np.nan), 1)
    small = M["n"] < MIN_MEMBERS
    for k in M:
        if k != "n":
            M[k][small] = np.nan
    idx = np.nancumprod(1 + np.nan_to_num(M["idx_r"], nan=0.0), axis=0) * 100
    idx[np.cumsum(~np.isnan(M["idx_r"]), 0) == 0] = np.nan
    M["idx"] = idx
    return names, M


def roll(a, n, fn):
    return getattr(pd.DataFrame(a).rolling(n, min_periods=max(2, n // 2)), fn)().to_numpy()


def features(D, names, M):
    """~300 group features (session x group). Uses rows <= t only."""
    T, Gn = M["idx"].shape
    q = D["qqq"].to_numpy(float)[:, None]
    D["spy"].to_numpy(float)[:, None]
    idx = M["idx"]
    X = {}
    def ret(a, n):
        return (a / np.vstack([np.full((n, a.shape[1]), np.nan), a[:-n]]) - 1) * 100
    def lag(a, n):
        return np.vstack([np.full((n, a.shape[1]), np.nan), a[:-n]])
    for n in (5, 10, 21, 42, 63, 126, 252):
        X[f"g_ret{n}"] = ret(idx, n)
        X[f"g_xsq{n}"] = X[f"g_ret{n}"] - ret(q, n)
    gl = idx / q
    for n in (21, 63, 126, 252):
        hi = roll(idx, n, "max")
        X[f"g_dd{n}"] = (idx / hi - 1) * 100
        X[f"g_at_hi{n}"] = (idx >= hi * 0.9999).astype(float)
        X[f"g_rsl_at_hi{n}"] = (gl >= roll(gl, n, "max") * 0.9999).astype(float)
    hi252 = idx >= roll(idx, 252, "max") * 0.9999
    X["g_since_hi252"] = since_true(lag(hi252, 1).astype(bool) & np.isfinite(lag(idx, 1)))
    rhi = gl >= roll(gl, 252, "max") * 0.9999
    X["g_since_rslhi252"] = since_true(lag(rhi, 1).astype(bool))
    for n in (10, 21, 50, 200):
        ma = roll(idx, n, "mean")
        X[f"g_ext{n}"] = (idx / ma - 1) * 100
    X["g_ma50_slope10"] = (roll(idx, 50, "mean") / lag(roll(idx, 50, "mean"), 10) - 1) * 100
    X["g_ma200_slope21"] = (roll(idx, 200, "mean") / lag(roll(idx, 200, "mean"), 21) - 1) * 100
    X["g_stack"] = ((idx > roll(idx, 50, "mean")) & (roll(idx, 50, "mean") > roll(idx, 200, "mean"))).astype(float)
    dr = M["idx_r"]
    X["g_vol21"] = roll(dr, 21, "std") * 100 * np.sqrt(252)
    X["g_vol_ratio"] = roll(dr, 10, "std") / roll(dr, 63, "std")
    X["g_up_days21"] = roll((dr > 0).astype(float), 21, "mean")
    X["g_lo_up252"] = (idx / roll(idx, 252, "min") - 1) * 100
    base = ["pct_ab21", "pct_ab50", "pct_ab200", "pct_nh", "sh_rs80", "sh_rs90", "n_rs90", "n_rs80", "med_rs",
            "mean_rs", "top3_rs", "disp63", "med_r21", "med_r63", "med_vr", "n_gap"]
    for k in base:
        a = M[k]
        X[f"m_{k}"] = a
        for n in (5, 10, 21, 63):
            X[f"m_{k}_chg{n}"] = a - lag(a, n)
        X[f"m_{k}_min21"] = roll(a, 21, "min")
        X[f"m_{k}_max21"] = roll(a, 21, "max")
        X[f"m_{k}_min63"] = roll(a, 63, "min")
        mu, sd = roll(a, 252, "mean"), roll(a, 252, "std")
        X[f"m_{k}_z252"] = (a - mu) / np.where(sd > 0, sd, np.nan)
    X["m_n_gap_sum5"] = roll(M["n_gap"], 5, "sum")
    X["m_n_gap_sum21"] = roll(M["n_gap"], 21, "sum")
    X["m_med_vr_avg5"] = roll(M["med_vr"], 5, "mean")
    X["m_members"] = M["n"]
    # thrusts (ours)
    for a_, b_, n_ in ((30, 70, 10), (30, 70, 21), (20, 80, 21), (40, 80, 10)):
        X[f"th_ab50_{a_}_{b_}_{n_}"] = ((M["pct_ab50"] >= b_) & (roll(M["pct_ab50"], n_, "min") <= a_)).astype(float)
    # cross-sectional ranks across groups (pct rank per session, 1 = best)
    rk_src = ["g_ret21", "g_ret63", "g_ret126", "g_ret252", "g_xsq63", "g_dd252", "m_pct_ab50", "m_pct_nh", "m_sh_rs80",
              "m_sh_rs90", "m_med_rs", "m_top3_rs", "m_med_r63", "m_sh_rs80_chg21", "m_pct_ab50_chg21",
              "g_ext50", "m_med_vr_avg5", "m_n_gap_sum21", "m_disp63", "g_ret10", "g_ret5"]
    for k in rk_src:
        X[f"rk_{k}"] = pd.DataFrame(X[k]).rank(axis=1, pct=True).to_numpy()
    rk63 = pd.DataFrame(X["g_ret63"]).rank(axis=1, ascending=False).to_numpy()
    X["rk_pos63"] = rk63
    for n in (21, 63, 126):
        X[f"rk_pos63_best{n}"] = roll(rk63, n, "min")
        X[f"rk_rk63_chg{n}"] = X["rk_g_ret63"] - lag(X["rk_g_ret63"], n)
    X["rk_top10_63"] = (rk63 <= 10).astype(float)
    X["rk_since_top10"] = since_true(lag(rk63 <= 10, 1).astype(bool))
    X["rk_since_top20"] = since_true(lag(rk63 <= 20, 1).astype(bool))
    # market context (same for all groups)
    qq = D["qqq"].to_numpy(float)
    q200 = pd.Series(qq).rolling(200).mean().to_numpy()
    for k, v in (("mk_qqq_ab200", (qq > q200).astype(float)), ("mk_qqq_ret63", (qq / np.r_[np.full(63, np.nan), qq[:-63]] - 1) * 100),
                 ("mk_qqq_dd252", (qq / pd.Series(qq).rolling(252, min_periods=100).max().to_numpy() - 1) * 100),
                 ("mk_vix", D["VIX"].to_numpy(float))):
        X[k] = np.repeat(v[:, None], Gn, 1)
    allrs = D["RS"].where(D["liq"])
    X["mk_n_groups_hi252"] = np.repeat(np.nansum(X["g_at_hi252"], 1)[:, None], Gn, 1)
    X["mk_med_ab50"] = np.repeat(np.nanmedian(M["pct_ab50"], 1)[:, None], Gn, 1)
    del allrs
    return X


def ignition(X, M):
    """Ignition candidates (ours). Each returns a (T,G) bool 'fires today'."""
    F = {}
    sh80, ab50 = M["sh_rs80"], M["pct_ab50"]
    sh80_min21 = roll(sh80, 21, "min")
    for x_, y_ in ((10, 30), (10, 40), (20, 40), (20, 50), (15, 35)):
        F[f"A_rs80jump_{x_}_{y_}"] = (sh80 >= y_) & (sh80_min21 <= x_)
    for n_ in (63, 126, 252):
        F[f"B_idxhi_base{n_}"] = (X["g_at_hi252"] == 1) & (X["g_since_hi252"] >= n_)
    for a_, b_, n_ in ((30, 70, 10), (30, 70, 21), (20, 80, 21), (40, 80, 10)):
        F[f"C_thrust_{a_}_{b_}_{n_}"] = X[f"th_ab50_{a_}_{b_}_{n_}"] == 1
    for n_ in (63, 126):
        F[f"D_rslhi_base{n_}"] = (X["g_rsl_at_hi252"] == 1) & (X["g_since_rslhi252"] >= n_)
    for n_ in (63, 126):
        F[f"E_top10_first{n_}"] = (X["rk_top10_63"] == 1) & (X["rk_since_top10"] >= n_)
    F["E_top10_first_never"] = (X["rk_top10_63"] == 1) & ~np.isfinite(X["rk_since_top10"])
    # combos (ours)
    F["F_idxhi126_rs80ge30"] = F["B_idxhi_base126"] & (sh80 >= 30)
    F["F_idxhi63_thrust21"] = F["B_idxhi_base63"] & (roll(X["th_ab50_30_70_21"], 10, "max") == 1)
    F["F_rsl126_ab50ge70"] = F["D_rslhi_base126"] & (ab50 >= 70)
    F["F_top10_126_nh20"] = F["E_top10_first126"] & (M["pct_nh"] >= 20)
    F["F_rs80jump_idxhi"] = F["A_rs80jump_10_30"] & (X["g_at_hi252"] == 1)
    # cooldown -> events
    E = {}
    for k, f in F.items():
        f = np.nan_to_num(f.astype(float)) > 0
        ev = np.zeros_like(f)
        last = np.full(f.shape[1], -10 ** 6)
        for t in range(f.shape[0]):
            hit = f[t] & (t - last >= COOLDOWN)
            ev[t] = hit
            last[hit] = t
        E[k] = ev
    return E


def outcomes(D, names, G, M, X):
    """Group outcomes for every session x group (rows > t only)."""
    idx = M["idx"]
    T = len(idx)
    q = D["qqq"].to_numpy(float)
    RS = D["RS"].to_numpy(float)
    col = {c: i for i, c in enumerate(D["C"].columns)}
    Y = {}
    def fwd(a, n):
        return np.vstack([a[n:], np.full((n, a.shape[1]), np.nan)]) / a - 1
    for n in (21, 63, 126, 252):
        f = fwd(idx, n) * 100
        Y[f"y_g_fwd{n}"] = f
        Y[f"y_g_xsmed{n}"] = f - np.nanmedian(f, 1, keepdims=True)
        fq = (np.r_[q[n:], np.full(n, np.nan)] / q - 1) * 100
        Y[f"y_g_xsq{n}"] = f - fq[:, None]
        Y[f"y_g_top10pct_fwd{n}"] = np.where(np.isfinite(f), (pd.DataFrame(f).rank(axis=1, pct=True).to_numpy() >= 0.9), np.nan)
    rk = X["rk_g_ret63"]
    for n in (21, 63, 126):
        fr = np.vstack([rk[n:], np.full((n, rk.shape[1]), np.nan)])
        Y[f"y_g_topdec_at{n}"] = np.where(np.isfinite(fr), fr >= 0.9, np.nan)
        Y[f"y_g_topq_at{n}"] = np.where(np.isfinite(fr), fr >= 0.8, np.nan)
    # path: new high above idx max-to-date within N; max drawdown over 63; 1.5x leg within 252
    runmax = np.fmax.accumulate(np.nan_to_num(idx, nan=0), axis=0)
    for n in (21, 63, 126):
        fmax = pd.DataFrame(idx[::-1]).rolling(n, min_periods=1).max().to_numpy()[::-1]
        fmax = np.vstack([fmax[1:], np.full((1, idx.shape[1]), np.nan)])
        ok = np.arange(T)[:, None] + n < T
        Y[f"y_g_nh{n}"] = np.where(ok, (fmax > runmax).astype(float), np.nan)
        if n == 63:
            fmin = pd.DataFrame(idx[::-1]).rolling(n, min_periods=1).min().to_numpy()[::-1]
            fmin = np.vstack([fmin[1:], np.full((1, idx.shape[1]), np.nan)])
            Y["y_g_mae63"] = np.where(ok, (fmin / idx - 1) * 100, np.nan)
            Y["y_g_mfe63"] = np.where(ok, (fmax / idx - 1) * 100, np.nan)
    fmax252 = pd.DataFrame(idx[::-1]).rolling(252, min_periods=1).max().to_numpy()[::-1]
    fmax252 = np.vstack([fmax252[1:], np.full((1, idx.shape[1]), np.nan)])
    ok = np.arange(T)[:, None] + 252 < T
    Y["y_g_leg15x_252"] = np.where(ok, (fmax252 >= 1.5 * idx).astype(float), np.nan)
    # new RS >= 90 members within 63/126 (members with RS < 90 at t that reach >= 90 in (t, t+h])
    for h in (63, 126):
        out = np.full(idx.shape, np.nan)
        out_sh = np.full(idx.shape, np.nan)
        for gi, gname in enumerate(names):
            jj = np.array([col[t] for t in G[gname]])
            rs = RS[:, jj]
            r90 = np.nan_to_num(rs, nan=0) >= 90
            fut = pd.DataFrame(r90[::-1].astype(float)).rolling(h, min_periods=1).max().to_numpy()[::-1]
            fut = np.vstack([fut[1:], np.zeros((1, len(jj)))]) > 0
            newl = (~r90) & fut & np.isfinite(rs)
            cnt = newl.sum(1).astype(float)
            valid = np.arange(T) + h < T
            out[:, gi] = np.where(valid, cnt, np.nan)
            out_sh[:, gi] = np.where(valid, cnt / np.maximum(np.isfinite(rs).sum(1), 1) * 100, np.nan)
        Y[f"y_g_new90_{h}"] = out
        Y[f"y_g_new90sh_{h}"] = out_sh
    r90 = M["n_rs90"]
    Y["y_g_n90_chg63"] = np.vstack([r90[63:], np.full((63, r90.shape[1]), np.nan)]) - r90
    return Y


def main():
    t0 = time.time()
    D = g.base(g.load())
    D["VIX"] = pd.read_parquet(g.PANEL / "vix.parquet").iloc[:, 0].reindex(D["C"].index).ffill()
    G = groups(D["C"].columns)
    print("groups", len(G), sum(k.startswith("I:") for k in G), "industries", time.time() - t0, flush=True)
    names, M = measures(D, G)
    print("measures", time.time() - t0, flush=True)
    X = features(D, names, M)
    print("features", len(X), time.time() - t0, flush=True)
    Y = outcomes(D, names, G, M, X)
    E = ignition(X, M)
    print("events", {k: int(v.sum()) for k, v in E.items()}, flush=True)
    T, Gn = M["idx"].shape
    dates = D["C"].index
    tt, gg = np.meshgrid(np.arange(T), np.arange(Gn), indexing="ij")
    keep = (tt.ravel() >= 260) & (M["n"].ravel() >= MIN_MEMBERS) & np.isfinite(M["idx"].ravel())
    cols = {"t": tt.ravel()[keep], "gi": gg.ravel()[keep]}
    for k, v in X.items():
        cols[k] = v.ravel()[keep].astype("float32")
    for k, v in Y.items():
        cols[k] = v.ravel()[keep].astype("float32")
    for k, v in E.items():
        cols["ev_" + k] = v.ravel()[keep]
    df = pd.DataFrame(cols)
    df["date"] = dates[df.t.to_numpy()]
    df["group"] = np.array(names)[df.gi.to_numpy()]
    df["gtype"] = df.group.str[0]
    df.to_parquet(OUT / "gfeat.parquet")
    # idx for examples
    pd.DataFrame(M["idx"], index=dates, columns=names).to_parquet(OUT / "gidx.parquet")
    json.dump(G, open(OUT / "groups.json", "w"))
    rows = []
    for k in E:
        sub = df[df["ev_" + k]].copy()
        sub.insert(0, "def", k)
        rows.append(sub)
    ev = pd.concat(rows, ignore_index=True)
    ev.to_parquet(OUT / "gevents.parquet")
    print("written", df.shape, ev.shape, time.time() - t0, flush=True)


if __name__ == "__main__":
    main()
