"""prep_sizing.py — trade lists + entry-time facts for the dynamic-sizing account sim (leader-greens next/sizing, 2026-12-24).

Builds three trade sets in one common format (k = entry session index into lg_core.load() dates, j = ticker column,
entry, stop, atr, exit index / price for the 50SMA exit) and attaches every fact a sizing rule may use, ALL read at the
close before the entry (row p = k-1) or at the 15% break (which is before the entry), so no rule sees the future,
EXCEPT stop width on the break sets (see the LOOK-AHEAD NOTE below):

  (a) brk_all   every 15% leader break, first E5 fill (= ../portfolio's "all breaks"; ../score/trades_e5_15.parquet)
  (b) brk_g3    the same with 3+ green flags at the break
  (c) lab30     the repo Lab's Top 30 RS U&R rows (data/research/lab_trades.json, rk1 <= 30, every market; bought at the
                entry day's close, stop at its low capped at 1 ATR, exit first close under the 50SMA or 120 sessions; R and
                hold days taken from the Lab file, prices from our panel; the sim's R equals the Lab's r by construction)

LOOK-AHEAD NOTE (review, 2026-12-24): `stop_atr` on the break sets is NOT known at the entry. E5 fills on any day whose
range spans the prior low (L[k] < L[k-1] and H[k] >= L[k-1]) and the stop is 0.1 ATR under that day's FULL low; on a day
that opened at or above the prior low (72% of fills) the fill is the first touch on the way down and the whole undercut
comes after it. Sizing on stop_atr gives less risk to the trades that kept falling. review_checks.py tests a live-knowable
width (prior low - min(open, prior low) + 0.1 ATR). On lab30 the stop (entry day's low, bought at its close) IS known.
Every other fact below is read at the prior close or at the break.

Facts (ours unless marked): green count and LH score at the break (sets a/b), nightly LH score at p (all sets, the
../score rule: +1 close >= 10% over the 200SMA, +1 industry peers' median RS >= 75, +1 close > 50SMA, -1 close < 200SMA,
-1 RS < 80), RS rating at p, RS rank among liquid names, RS rank inside the Finviz industry (#1 = Lab's rank-volume
check), 60-day correlation with SPY (Lab's "moves with SPY" >= 0.5), stop width in ATR, QQQ vs its 200SMA, QQQ RSI14,
the Lab's QQQ "twin" overheat (RSI14 > 70, no 8% drawdown in 120 sessions), breadth (% of liquid RS >= 90 names above
their 50SMA; % of all liquid names above the 50SMA), VIX close, and the strategy stream: mean R / win rate of the last
10 / 20 signals of the same set that had CLOSED by p (all signals, not only the ones an account took).
Lab-only facts copied from the Lab file: checklist points (pts), tiebreaks (tb), market segment (mkt), M40 rank,
rested leg (rest/leg/spk), entry type (first of ema10, ema21, ema9, pdl, sma50 that triggered, Lab's order).

Rerun: python3 -I prep_sizing.py     (~3 min; writes trades_<set>.parquet here)
Repo copy (2026-12-24): from the repo root run `python3 -I scripts/leader_greens/next/sizing/prep_sizing.py ...`; data
is read from and written to $LG_ROOT/next/sizing/ (LG_ROOT defaults to /mnt/project-files/leader-greens; big scratch
files under $LG_SCRATCH, default /home/claude). Short `python3 -I X.py` lines above name the same script. Full order
and inputs: knowledge/leader-next-2026-12.md § Rerun.
"""
import os as _os
from pathlib import Path as _Path
# Paths (repo copy, 2026-12-24): data lives under LG_ROOT (default: the session folder); code is imported from the
# repo (scripts/leader_greens = the session's code/; this folder = the study's own scripts). Scratch = big local files.
LG = _Path(_os.environ.get("LG_ROOT", "/mnt/project-files/leader-greens"))
SCRATCH = _Path(_os.environ.get("LG_SCRATCH", "/home/claude"))
_HERE = _Path(__file__).resolve().parent
CODE = _HERE.parents[1]  # repo scripts/leader_greens
REPO = CODE.parents[1]
import json
import sys
from pathlib import Path

sys.path.insert(0, str(CODE))
import numpy as np
import pandas as pd

import lg_core as g
g.PANEL = LG / "panel"; sys.path.append(str(REPO / "scripts"))  # repo copy: follow LG_ROOT

HERE = Path(f"{LG}/next/sizing")
SC = Path(f"{LG}/next/score")
O1 = g.PANEL.parent / "opt1"
LAB = REPO / "data" / "research" / "lab_trades.json"
SETUPS = ("uar_ema10", "uar_ema21", "uar_ema9", "uar_pdl", "uar_sma50")
SETUP_BITS = (4, 8, 2, 1, 16)


def rsi_wilder(c, n=14):
    d = c.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn)


def market_frame(D):
    C = D["C"]
    q = C["QQQ"]
    dd = q / q.rolling(252, min_periods=60).max() - 1
    calm = ~(dd <= -0.08).rolling(121, min_periods=1).max().astype(bool) & dd.notna()
    rsi = rsi_wilder(q)
    lead = D["liq"] & (D["RS"] >= 90)
    above = C > D["s50"]
    vix = pd.read_parquet(g.PANEL / "vix.parquet").iloc[:, 0].reindex(C.index).ffill()
    return pd.DataFrame(dict(q200=(q > D["s200"]["QQQ"]).astype(int), qrsi=rsi, twin=((rsi > 70) & calm).astype(int),
                             lead_above50=(above & lead).sum(axis=1) / lead.sum(axis=1).replace(0, np.nan) * 100,
                             liq_above50=(above & D["liq"]).sum(axis=1) / D["liq"].sum(axis=1).replace(0, np.nan) * 100,
                             n_leaders=lead.sum(axis=1), vix=vix), index=C.index)


def stock_facts(T, D, groups, t2i, cols):
    """Facts at p = k-1 for each (k, j)."""
    p = T.k.to_numpy() - 1
    j = T.j.to_numpy()
    C, RS = D["C"].to_numpy(float), D["RS"].to_numpy(float)
    s50, s200 = D["s50"].to_numpy(float), D["s200"].to_numpy(float)
    liq = D["liq"].to_numpy(bool)
    rs_liq = np.where(liq, RS, np.nan)
    rank_liq = pd.DataFrame(rs_liq).rank(axis=1, ascending=False, method="min").to_numpy()
    r = np.log(D["C"]).diff()
    spy = r["SPY"]
    out = dict(rs_p=RS[p, j], rs_rank=rank_liq[p, j], d200=(C[p, j] / s200[p, j] - 1) * 100, above50=(C[p, j] > s50[p, j]).astype(int))
    ind_rank, peer_med = np.full(len(T), np.nan), np.full(len(T), np.nan)
    corr = np.full(len(T), np.nan)
    rv = r.to_numpy(float)
    sv = spy.to_numpy(float)
    for n, (pp, jj) in enumerate(zip(p, j)):
        tk = cols[jj]
        if tk in t2i:
            mem = groups[t2i[tk]]
            vals = RS[pp, mem]
            ok = np.isfinite(vals)
            if ok.sum() >= 1 and np.isfinite(RS[pp, jj]):
                ind_rank[n] = 1 + (vals[ok] > RS[pp, jj]).sum()
            oth = [m for m in mem if m != jj]
            ov = RS[pp, oth] if oth else np.array([])
            ov = ov[np.isfinite(ov)]
            if len(ov) >= 3:
                peer_med[n] = np.median(ov)
        a, b = rv[pp - 59:pp + 1, jj], sv[pp - 59:pp + 1]
        ok = np.isfinite(a) & np.isfinite(b)
        if ok.sum() >= 40:
            corr[n] = np.corrcoef(a[ok], b[ok])[0, 1]
    out.update(ind_rank=ind_rank, peer_med_rs=peer_med, corr60=corr)
    o = pd.DataFrame(out, index=T.index)
    o["LH_p"] = ((o.d200 >= 10).astype(int) + (o.peer_med_rs.fillna(0) >= 75).astype(int) + o.above50
                 - (o.d200 < 0).astype(int) - (o.rs_p < 80).astype(int))
    return o


def stream(T, n_list=(10, 20)):
    """Mean R / win rate of the last n signals of the same set closed by p (exit index <= k-1)."""
    xi = T.xi.to_numpy()
    R = T.R.to_numpy()
    order = np.argsort(xi, kind="stable")
    xs, Rs = xi[order], R[order]
    out = {}
    pos = np.searchsorted(xs, T.k.to_numpy() - 1, side="right")  # count closed by p
    for n in n_list:
        m, w = np.full(len(T), np.nan), np.full(len(T), np.nan)
        for i, c in enumerate(pos):
            if c >= n:
                seg = Rs[c - n:c]
                seg = seg[np.isfinite(seg)]
                if len(seg):
                    m[i], w[i] = seg.mean(), (seg > 0).mean()
        out[f"str_mR{n}"], out[f"str_win{n}"] = m, w
    return pd.DataFrame(out, index=T.index)


def main():
    F = g.load()
    D = g.base(F)
    cols = list(D["C"].columns)
    dates = D["C"].index
    _, t2i = g.industries()
    groups = {}
    for jj, tk in enumerate(cols):
        if tk in t2i:
            groups.setdefault(t2i[tk], []).append(jj)
    M = market_frame(D)
    Mv = M.to_numpy(float)

    # ---- (a), (b) 15% break E5 trades
    T = pd.read_parquet(SC / "trades_e5_15.parquet")
    E = pd.read_parquet(O1 / "events_15b.parquet")
    gr = ((E.d_s200_pct > 10).astype(int) + (E.ret126 >= 30) + (E.vol_ratio < 2) + (E.g_peer_med_rs >= 75)).to_numpy()
    T["greens4"] = gr[T.ev.to_numpy()]
    S = pd.read_parquet(SC / "score_at_break.parquet")
    T = T.merge(S[["ev", "score"]].rename(columns={"score": "LH_brk"}), on="ev", how="left")
    for c in ("ret126", "vol_ratio", "d_s200_pct", "g_peer_med_rs", "rsl_dd63", "ev_dd_speed", "atrp", "ev_run_gain", "beta120"):
        T["brk_" + c] = E[c].to_numpy()[T.ev.to_numpy()]
    T = T.rename(columns={"R_s50": "R", "xi_s50": "xi", "xpx_s50": "xpx", "why_s50": "why"})
    T["etype"] = "e5_pdl"
    keep = ["k", "j", "ticker", "entry", "stop", "atr", "stop_atr", "R", "xi", "xpx", "why", "rs_prev", "greens4", "LH_brk", "etype"] + \
           [c for c in T.columns if c.startswith("brk_")]
    T = T[keep].copy()

    # ---- (c) Lab Top 30 U&R
    d = json.load(open(LAB))
    L = pd.DataFrame(d["cols"])
    L["sym"] = [d["syms"][i] for i in L.sym]
    L["date"] = pd.to_datetime([d["dates"][i] for i in L.j])
    L = L[(L.rk1 <= 30) & L.r.notna()].copy()
    pos = pd.Series(np.arange(len(dates)), index=dates)
    L["k"] = L.date.map(pos)
    cidx = {t: i for i, t in enumerate(cols)}
    L["jj"] = L.sym.map(cidx)
    n0 = len(L)
    L = L[L.k.notna() & L.jj.notna()].copy()
    L["k"], L["jj"] = L.k.astype(int), L.jj.astype(int)
    Cn, An = D["C"].to_numpy(float), D["A"].to_numpy(float)
    L["entry"] = Cn[L.k, L.jj]
    L["atr"] = An[L.k - 1, L.jj]
    L["stop"] = L.entry - L.sta * L.atr
    L = L[np.isfinite(L.entry) & np.isfinite(L.atr) & (L.sta > 0)].copy()
    a = L.atr.to_numpy()
    buy = L.entry + g.SLIP_ATR * a
    rps = buy - (L.stop - g.SLIP_ATR * a)
    L["xpx"] = buy + L.r * rps + g.SLIP_ATR * a
    L["xi"] = np.minimum(L.k + L.hold, len(dates) - 1)
    L["why"] = np.where(L.why == 3, "open", "closed")
    L["etype"] = [next((nm for nm, b in zip(SETUPS, SETUP_BITS) if int(s) & b), "other") for s in L.su]
    L = L.rename(columns={"r": "R", "sta": "stop_atr", "jj": "jcol"}).drop(columns=["j"]).rename(columns={"jcol": "j"})
    L["ticker"] = L.sym
    L["rs_prev"] = L.rs
    lab_keep = ["k", "j", "ticker", "entry", "stop", "atr", "stop_atr", "R", "xi", "xpx", "why", "rs_prev", "etype",
                "rk1", "pts", "tb", "mkt", "m40", "rest", "leg", "spk", "vdu", "su", "chg", "br50", "twin", "q200"]
    L = L[lab_keep].rename(columns={"twin": "lab_twin", "q200": "lab_q200", "br50": "lab_br50"}).reset_index(drop=True)
    print(f"lab rows rk1<=30 with R: {n0}, mapped to the panel: {len(L)}")

    for name, X in (("brk_all", T), ("brk_g3", T[T.greens4 >= 3].reset_index(drop=True)), ("lab30", L)):
        X = X.reset_index(drop=True)
        X = pd.concat([X, stock_facts(X, D, groups, t2i, cols)], axis=1)
        mk = pd.DataFrame(Mv[X.k.to_numpy() - 1], columns=M.columns, index=X.index)
        X = pd.concat([X, mk], axis=1)
        X = pd.concat([X, stream(X)], axis=1)
        X["date"] = dates[X.k.to_numpy()]
        X["year"] = X.date.dt.year
        X.to_parquet(HERE / f"trades_{name}.parquet")
        print(name, X.shape, "R mean", round(X.R.mean(), 3), "years", X.year.min(), X.year.max())
    M.to_parquet(HERE / "market_daily.parquet")


if __name__ == "__main__":
    main()
