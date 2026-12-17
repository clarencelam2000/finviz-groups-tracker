"""Round 4 (owner 2026-12-17): Top 100 RS U&R trades with entry-time features, incl. new group /
RS-line / participation facts. Writes r4_trades.pkl. Reuses exits.py's 10-year bars and sets."""
import sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
OUT = Path("/tmp/claude-0/s/157379002292/scratchpad")
sys.path.insert(0, str(OUT))
import exits as X  # noqa: E402
import analyze_picks_sources as aps  # noqa: E402
from analyze_radar_stages import SLIPPAGE_ATR  # noqa: E402

C, F, A = X.C, X.F, X.A
H, L, O, V = F["high"], F["low"], F["open"], F["volume"]
cols = list(C.columns)
rank = X.rs_lag.where(X.pre).rank(axis=1, ascending=False, method="first")
TOPN = 100
inN = ((rank <= TOPN) & X.gate).fillna(False).to_numpy()
RANK = rank.to_numpy()
E9, E10, E21, S50 = X.E9, X.E10, X.E21, X.S50


def work(sym):
    ci = cols.index(sym)
    o, h, l, c = (F[x][sym].to_numpy() for x in ("open", "high", "low", "close"))
    a = A[sym].to_numpy(); s50v = S50[sym].to_numpy()
    e9, e10, e21 = E9[sym].to_numpy(), E10[sym].to_numpy(), E21[sym].to_numpy()
    lines = {"e9": e9, "e21": e21, "s50": s50v}
    mem = inN[:, ci]
    if not mem.any():
        return []
    pl = np.r_[np.nan, l[:-1]]
    out = []
    with np.errstate(invalid="ignore"):
        for name, lev in (("uar_pdl", pl), ("uar_ema9", np.r_[np.nan, e9[:-1]]), ("uar_ema10", np.r_[np.nan, e10[:-1]]),
                          ("uar_ema21", np.r_[np.nan, e21[:-1]]), ("uar_sma50", np.r_[np.nan, s50v[:-1]])):
            m = (l < lev) & (c > lev) & ~np.isnan(lev)
            for j in np.nonzero(m)[0]:
                p = j - 1
                if j < aps.WARMUP or p < 5 or not mem[p] or not (a[p] > 0):
                    continue
                en, sp = c[j], l[j]
                slip = SLIPPAGE_ATR * a[p]; risk = en + slip - sp
                if not (risk > 0):
                    continue
                px, hold, why, _ = X.owner_exit(j, en, sp, o, h, l, c, lines, pre="s50")
                pxe, holde, whye, _ = X.owner_exit(j, en, sp, o, h, l, c, lines, pre="e21")
                out.append({"sym": sym, "j": int(j), "setup": name, "rs_rank": RANK[p, ci],
                            "stop_atr": (en - sp) / a[p], "stop_pct": (en - sp) / en * 100,
                            "e9_up": bool(e9[p] > e9[p - 5]), "e21_up": bool(e21[p] > e21[p - 5]),
                            "r": (px - slip - (en + slip)) / risk, "hold": hold, "why": why,
                            "r_e21": (pxe - slip - (en + slip)) / risk})
    return out


if __name__ == "__main__":
    todo = [s for s in cols if inN[:, cols.index(s)].any()]
    print("symbols", len(todo), flush=True)
    with Pool(4) as pool:
        res = [r for part in pool.imap_unordered(work, todo, chunksize=10) for r in part]
    T = pd.DataFrame(res); T["date"] = C.index[T["j"].to_numpy()]
    print("trades", len(T), flush=True)
    ci = T["sym"].map({s: i for i, s in enumerate(cols)}).to_numpy()
    j = T["j"].to_numpy(); p = j - 1

    def at(df, rows):
        return (df.to_numpy() if hasattr(df, "to_numpy") else df)[rows, ci]
    c_p = at(C, p); a_p = at(A, p)
    f = {}
    f["rs"] = at(X.tt["rs"], p)
    f["ext21_atr"] = (c_p - at(E21, p)) / a_p
    f["ext9_atr"] = (c_p - at(E9, p)) / a_p
    f["ext50_atr"] = (c_p - at(S50, p)) / a_p
    f["atr_pct"] = a_p / c_p * 100
    atrp = A / C * 100
    f["atrp_ratio"] = at(atrp / atrp.rolling(50, min_periods=30).mean(), p)
    adr = ((H - L) / C).rolling(20).mean() * 100
    f["adr_pct"] = at(adr, p)
    f["dollar_vol_m"] = at(X.dv, p)
    f["price"] = c_p
    f["h52"] = at(X.tt["h52"], p)
    lo52 = C.rolling(252, min_periods=60).min()
    f["off_low52"] = (c_p / at(lo52, p) - 1) * 100
    for k in (5, 20, 60, 120, 250):
        f[f"ret{k}"] = (c_p / at(C.shift(k), p) - 1) * 100
    f["tt_met"] = at(X.tt["met"], p)
    ttok = (X.tt["met"] >= 8).astype(int)
    def streak(x):
        cs = x.cumsum(); return cs - cs.where(x == 0).ffill().fillna(0)
    f["tt_streak"] = at(streak(ttok), p)
    ab50 = (C > S50).astype(int)
    f["days_above50"] = at(streak(ab50), p)
    rng5 = (H.rolling(5).max() - L.rolling(5).min()) / A
    f["range5_atr"] = at(rng5, p)
    up = (C > C.shift()).astype(float); dn = (C < C.shift()).astype(float)
    udv = (V * up).rolling(50).sum() / (V * dn).rolling(50).sum()
    f["ud_vol50"] = at(udv, p)
    v50 = V.rolling(50).mean()
    f["vol_entry_x"] = at(V, j) / at(v50, p)
    f["close_pos"] = (at(C, j) - at(L, j)) / np.where(at(H, j) > at(L, j), at(H, j) - at(L, j), np.nan)
    f["entry_chg"] = (at(C, j) / c_p - 1) * 100
    # RS line vs SPY
    spy = X.SPY["close"]
    rsl = C.div(spy, axis=0)
    rslh = rsl.rolling(252, min_periods=120).max()
    f["rsl_off"] = (at(rsl, p) / at(rslh, p) - 1) * 100
    hi = C.rolling(252, min_periods=60).max()
    f["at_high"] = (at(C, p) >= at(hi, p) * 0.999)
    # first pullback facts
    ext21 = ((C - E21) / A).to_numpy()
    low_le = (L <= E21).to_numpy()
    pk = np.full(len(T), np.nan); ts = np.full(len(T), np.nan)
    for r in range(len(T)):
        a0 = max(0, p[r] - 19); seg = ext21[a0:p[r] + 1, ci[r]]
        if np.all(np.isnan(seg)):
            continue
        k = int(np.nanargmax(seg)); pk[r] = seg[k]
        ts[r] = low_le[a0 + k + 1:p[r] + 1, ci[r]].sum()
    f["peak21_atr20"] = pk; f["touch21_since"] = ts
    # list facts
    in20 = ((rank <= 20) & X.gate).fillna(False)
    f["days_in20_of20"] = at(in20.astype(float).rolling(20, min_periods=1).sum(), p)
    f["days_inN_of20"] = at(pd.DataFrame(inN.astype(float), index=C.index).rolling(20, min_periods=1).sum(), p)
    ind = np.array([X.mem_of.get(s, "") for s in cols])
    f["industry"] = ind[ci]
    IN20 = in20.to_numpy()
    cl20 = np.zeros(len(T)); cl100 = np.zeros(len(T))
    for r in range(len(T)):
        g = ind[ci[r]]
        if g:
            same = ind == g
            cl20[r] = (IN20[p[r]] & same).sum(); cl100[r] = (inN[p[r]] & same).sum()
    f["cluster20"] = cl20; f["cluster100"] = cl100
    # group (industry) facts: median-member basket 20d return rank, participation above 21EMA, members near highs
    grp_ret20 = {}; grp_part = {}; grp_nh = {}
    for g, ss in X.mem.items():
        cc = C[ss]
        grp_ret20[g] = (cc / cc.shift(20) - 1).median(axis=1) * 100
        grp_part[g] = (cc > E21[ss]).sum(axis=1) / cc.notna().sum(axis=1) * 100
        grp_nh[g] = (cc >= hi[ss] * 0.95).sum(axis=1) / cc.notna().sum(axis=1) * 100
    GR = pd.DataFrame(grp_ret20); GP = pd.DataFrame(grp_part); GN = pd.DataFrame(grp_nh)
    GRR = GR.rank(axis=1, pct=True) * 100
    gi = {g: k for k, g in enumerate(GR.columns)}
    gcol = np.array([gi.get(g, -1) for g in f["industry"]])
    def gat(df):
        arr = df.to_numpy(); out = np.full(len(T), np.nan); ok = gcol >= 0
        out[ok] = arr[p[ok], gcol[ok]]; return out
    f["grp_ret20"] = gat(GR); f["grp_rank_pct"] = gat(GRR); f["grp_part21"] = gat(GP); f["grp_near_high"] = gat(GN)
    # market
    ok = C.notna()
    br50 = (C > S50).sum(axis=1) / ok.sum(axis=1) * 100
    f["br_above50"] = br50.to_numpy()[p]; f["br_above50_chg10"] = (br50 - br50.shift(10)).to_numpy()[p]
    br_tt = (X.tt["met"] >= 8).sum(axis=1) / ok.sum(axis=1) * 100
    f["br_tt"] = br_tt.to_numpy()[p]; f["br_tt_chg10"] = (br_tt - br_tt.shift(10)).to_numpy()[p]
    for nm, x in (("spy", X.SPY["close"]), ("qqq", X.QQQ["close"])):
        f[f"{nm}_ext50_pct"] = ((x / x.rolling(50).mean() - 1) * 100).to_numpy()[p]
        f[f"{nm}_dd"] = ((x / x.rolling(252, min_periods=60).max() - 1) * 100).to_numpy()[p]
        f[f"{nm}_ret20"] = ((x / x.shift(20) - 1) * 100).to_numpy()[p]
    tsrc = open(OUT / "tune.py").read().split("pj = T[\"j\"]")[0].replace('T = pd.read_pickle(OUT / "trades_engine.pkl")', "")
    ns = {}; exec(tsrc, ns)
    for k, v in ns["tape"].items():
        f[f"t_{k}"] = np.asarray(v)[p]
    M = pd.read_pickle(OUT / "lab_market.pkl").reindex(C.index)
    for k in ("w_SPY", "w_QQQ", "w_noupd_SPY", "w_noupd_QQQ", "webby21_SPY", "webby21_QQQ"):
        f[k] = M[k].to_numpy()[p]
    FT = pd.concat([T.reset_index(drop=True), pd.DataFrame(f)], axis=1)
    FT["year"] = FT["date"].dt.year
    FT.to_pickle(OUT / "r4_trades.pkl")
    print("rows", len(FT), flush=True)
