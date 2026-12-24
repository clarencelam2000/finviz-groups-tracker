"""build_trades.py — option 3 step 3: member trades through entries, labelled by group ignition. All choices ours
except the owner's stops (0.1 ATR under the entry day's low; the prior-day low).

Trade universe: every name (not SPY/QQQ) on every session k where, at the PRIOR close (k-1), it is liquid (50d $vol >=
$20M, price >= $5) and RS >= 80 ("top-RS member"). Entries on day k (opt1's definitions):
  E1 U&R of the prior-day low (low < prior low, close > prior low; fill at the prior low)
  E2 first close back above the 21EMA (fill at the close)
  E3 U&R of the 50SMA (low < 50SMA < close; fill at the 50SMA)
Each trade gets the full stop x exit menu (fastsim.r_menu_fast == lg_core.r_menu, validated 0 mismatches).

Labels: for every ignition definition, the age (sessions) of the most recent event in any of the name's groups
(its industry + its de-duplicated themes) as of k-1; plus the name's industry state at k-1 (group features) and the
walk-forward group-ranking prediction for its industry (latest weekly prediction <= k-1).
Writes trades.parquet. Rerun: python3 -I build_trades.py  (~10 min). Needs build_groups.py and analyze_groups.py first.
"""
import json
import sys
import time

sys.path.insert(0, "/mnt/project-files/leader-greens/code")
sys.path.insert(0, "/mnt/project-files/leader-greens/opt3")
from pathlib import Path

import numpy as np
import pandas as pd

import fastsim as fs
import lg_core as g

OUT = Path("/mnt/project-files/leader-greens/opt3")
DEFS_KEEP = None  # all
GFEATS = ["g_ret21", "g_ret63", "g_ret126", "g_xsq63", "g_dd252", "g_at_hi252", "g_since_hi252", "g_ext50", "g_ext200",
          "g_stack", "g_rsl_at_hi252", "g_since_rslhi252", "m_pct_ab50", "m_pct_ab200", "m_pct_nh", "m_sh_rs80",
          "m_sh_rs90", "m_n_rs90", "m_med_rs", "m_top3_rs", "m_sh_rs80_chg21", "m_pct_ab50_chg21", "m_pct_ab50_min21",
          "m_disp63", "m_med_vr_avg5", "m_n_gap_sum21", "rk_g_ret63", "rk_g_ret21", "rk_m_sh_rs80", "rk_m_pct_nh",
          "rk_pos63", "rk_since_top10", "m_members", "mk_qqq_ab200", "mk_vix", "mk_med_ab50", "mk_n_groups_hi252"]


def main():
    t0 = time.time()
    D = g.base(g.load())
    C, H, L, O, A, e21, s50, RS = (D[k].to_numpy(float) for k in ("C", "H", "L", "O", "A", "e21", "s50", "RS"))
    liq = D["liq"].to_numpy(bool)
    cols = list(D["C"].columns)
    T = len(C)
    G = json.load(open(OUT / "groups.json"))
    names = list(G)
    t2g = {}
    for gi, gname in enumerate(names):
        for tk in G[gname]:
            t2g.setdefault(tk, []).append(gi)
    ind_of = {}
    for gi, gname in enumerate(names):
        if gname.startswith("I:"):
            for tk in G[gname]:
                ind_of.setdefault(tk, gi)
    gf = pd.read_parquet(OUT / "gfeat.parquet")
    evc = [c for c in gf.columns if c.startswith("ev_") and gf[c].sum() > 0]
    # event age arrays per def: (T, Ggroups) sessions since last event (as of that row)
    Gn = len(names)
    age = {}
    for ec in evc:
        a = np.zeros((T, Gn), bool)
        s = gf[gf[ec]]
        a[s.t.to_numpy(), s.gi.to_numpy()] = True
        row = np.arange(T)[:, None]
        last = np.maximum.accumulate(np.where(a, row, -1), axis=0)
        age[ec[3:]] = np.where(last >= 0, row - last, 10 ** 6)
    # group feature cube for industries at (t, gi)
    gfi = gf.set_index(["t", "gi"])[GFEATS]
    P = np.full((T, Gn), np.nan)
    if (OUT / "wf_group_preds.parquet").exists():
        pr = pd.read_parquet(OUT / "wf_group_preds.parquet")
        pr = pr[pr.pred.notna()]
        pr["prk"] = pr.groupby("t").pred.rank(pct=True)
        P[pr.t.to_numpy(), pr.gi.to_numpy()] = pr.prk.to_numpy()
        P = pd.DataFrame(P).ffill(limit=5).to_numpy()
    print("prep", time.time() - t0, flush=True)
    recs = []
    for j, tk in enumerate(cols):
        if tk in ("SPY", "QQQ"):
            continue
        c, h, l, o, a = C[:, j], H[:, j], L[:, j], O[:, j], A[:, j]
        ok = np.zeros(T, bool)
        ok[1:] = liq[:-1, j] & (RS[:-1, j] >= 80)
        ok[:261] = False
        ok[-1] = False
        if not ok.any():
            continue
        lp = np.r_[np.nan, l[:-1]]
        cp = np.r_[np.nan, c[:-1]]
        ep = np.r_[np.nan, e21[:-1, j]]
        e1 = ok & (l < lp) & (c > lp)
        e2 = ok & (c > e21[:, j]) & (cp <= ep)
        e3 = ok & (l < s50[:, j]) & (c > s50[:, j])
        for name, mask in (("E1", e1), ("E2", e2), ("E3", e3)):
            for k in np.flatnonzero(mask):
                px = lp[k] if name == "E1" else (c[k] if name == "E2" else max(s50[k, j], l[k]))
                m = fs.r_menu_fast(k, px, h, l, c, o, a, e21[:, j], s50[:, j])
                m.update(dict(t=k, j=j, entry=name, px=px, rs_prev=RS[k - 1, j], atrp=a[k] / c[k] * 100,
                              dv50=D["DV50"].iat[k - 1, j]))
                recs.append(m)
        if j % 200 == 0:
            print(j, len(recs), time.time() - t0, flush=True)
    Tr = pd.DataFrame(recs)
    Tr["ticker"] = np.array(cols)[Tr.j.to_numpy()]
    Tr["date"] = D["C"].index[Tr.t.to_numpy()]
    # labels
    gl = [t2g.get(tk, []) for tk in Tr.ticker]
    tt = Tr.t.to_numpy() - 1
    for dn, ag in age.items():
        best = np.full(len(Tr), 10 ** 6)
        for r_, (t_, gs) in enumerate(zip(tt, gl)):
            if gs:
                best[r_] = ag[t_, gs].min()
        Tr[f"age_{dn}"] = best
    ig = np.array([ind_of.get(tk, -1) for tk in Tr.ticker])
    Tr["ind_gi"] = ig
    Tr["ind_pred_rank"] = np.where(ig >= 0, P[tt, np.maximum(ig, 0)], np.nan)
    key = pd.MultiIndex.from_arrays([tt, ig])
    feat = gfi.reindex(key)
    feat.columns = ["gs_" + c for c in feat.columns]
    Tr = pd.concat([Tr.reset_index(drop=True), feat.reset_index(drop=True)], axis=1)
    Tr.to_parquet(OUT / "trades.parquet")
    print("written", Tr.shape, time.time() - t0, flush=True)


if __name__ == "__main__":
    main()
