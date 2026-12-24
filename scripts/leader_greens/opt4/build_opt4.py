"""build_opt4.py — option 4, second-wave leaders (leader-greens, 2026-12-24). Every definition here is OURS.

Episode machine (one per ticker, causal):
  * Not in an episode: arm one when the close is >= ARM_DEPTH (25%) under its 252-session closing high (hi252).
    The peak pk = that hi252 (fixed for the episode), pk_i = its session.
  * ex_leader = 1 when the peak was the top of a leader run: some session in [pk_i-126, pk_i] was liquid, RS >= 90 and at
    a 252-session closing high (the "qualifying leader day"). ex_leader = 0 = the control group (never-leader fallers).
  * "Lost leadership": RS < 50 on some session from pk_i on. Triggers are only live after that.
  * Running low = lowest close since pk_i; depth = 1 - low / pk (25 / 35 / 50% subsets; 35% = main).
  * Episode ends when the close gets back above pk (record recovery), or 1008 sessions after arming.
Triggers (each fires once per episode, at the close of session t):
  T200  first close back above the 200SMA (cross)        Trs70 / Trs80  RS rating crosses up through 70 / 80
  Thi63 first 63-session closing high                     Thalf  close reclaims 50% of the pk -> low decline
  Tbase close above the highest close since the low, with that high >= 15 sessions old and >= 30 sessions since the low
  Ttt   Minervini-style trend template (ours: C>50>150>200, 200 rising 21d, C>=1.3*lo252, C>=0.75*hi252, RS>=70)
  Trsl  RS line (close / SPY) at a 252-session high       Tq   first qualifying leader day again (RS>=90 at a 252 high)
Outcomes (y_ / fwd / xs_ / mfe / mae / leg2x / nh / race_ / E*_ prefixes so the analyzer treats them as outcomes):
  y_sw126 / y_sw252: a qualifying leader day (RS >= 90 AND a 252 closing high) within 126 / 252 sessions = SECOND WAVE.
  y_peak252: close above the old peak within 252.  Plus forward excess, MFE, 2x leg, leadership persistence, races,
  and managed R through entries (g.r_menu: 9 stops x 4 exits + BE/time-stop variants):
  E0 buy the trigger close; E1 first U&R of the prior-day low (fill at that low) within 20 sessions;
  E2 first close back above the 21EMA within 40; E5 first prior-day-high break within 20 (fill max(open, PDH)).
Writes opt4/events.parquet (all episodes' trigger events, ex-leaders and control), opt4/episodes.parquet,
opt4/lib.parquet (library features for the ex-leader events).
Rerun: cd /mnt/project-files/leader-greens/opt4 && python3 -I build_opt4.py      (~15-25 min)
"""
import sys
import time

sys.path.insert(0, "/mnt/project-files/leader-greens/code")
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

import lg_core as g
import lg_features as f

OUT = Path("/mnt/project-files/leader-greens/opt4")
ARM_DEPTH = 0.25
MAX_EP = 1008
TRIG = ["T200", "Trs70", "Trs80", "Thi63", "Thalf", "Tbase", "Ttt", "Trsl", "Tq"]
D = None


def find_episodes(D):
    C = D["C"].to_numpy(float)
    RS = D["RS"].to_numpy(float)
    liq = D["liq"].to_numpy(bool)
    hi = D["hi252"].to_numpy(float)
    lo = D["lo252"].to_numpy(float)
    s50, s150, s200 = (D[k].to_numpy(float) for k in ("s50", "s150", "s200"))
    spy = D["spy"].to_numpy(float)
    qual = liq & (RS >= 90) & (C >= hi)
    n, m = C.shape
    rl = C / spy[:, None]
    rlhi = pd.DataFrame(rl).rolling(252, min_periods=200).max().to_numpy()
    hi63p = pd.DataFrame(C).rolling(63, min_periods=63).max().shift(1).to_numpy()
    s200r = s200 > np.roll(s200, 21, axis=0)
    s200r[:21] = False
    eps, evs = [], []
    for j in range(m):
        c, rs = C[:, j], RS[:, j]
        inep = False
        for t in range(252, n):
            ct = c[t]
            if not np.isfinite(ct):
                continue
            if not inep:
                if np.isfinite(hi[t, j]) and ct <= hi[t, j] * (1 - ARM_DEPTH):
                    w0 = max(0, t - 251)
                    win = c[w0:t + 1]
                    pk_i = w0 + int(np.nanargmax(win))
                    pk = c[pk_i]
                    exl = bool(qual[max(0, pk_i - 126):pk_i + 1, j].any())
                    exb = bool(qual[max(0, pk_i - 504):pk_i + 1, j].any())
                    seg = c[pk_i:t + 1]
                    low_i = pk_i + int(np.nanargmin(seg))
                    low = c[low_i]
                    saw50 = bool(np.nanmin(rs[pk_i:t + 1]) < 50) if np.isfinite(rs[pk_i:t + 1]).any() else False
                    inep, arm_i, fired, _rec_i, attempt, low_fire = True, t, {}, -1, 0, np.nan
                    ep = dict(j=j, pk_i=pk_i, pk=pk, arm_i=t, ex_leader=int(exl), ex_broad=int(exb), n_attempts=0)
                    continue
            else:
                if ct < low:
                    low, low_i = ct, t
                    if fired and ct < low_fire * 0.9:   # a new leg down after an attempt: re-arm every trigger (ours)
                        fired, attempt, low_fire = {}, attempt + 1, np.nan
                        ep["n_attempts"] = attempt
                if not saw50 and rs[t] < 50:
                    saw50 = True
                if ct > pk or t - arm_i > MAX_EP:
                    ep.update(end_i=t, recovered=int(ct > pk), low_i=low_i, low=low, depth=1 - low / pk,
                              **{f"{k}_i": v for k, v in fired.items()})
                    eps.append(ep)
                    inep = False
                    continue
                if not saw50:
                    continue
                cond = {}
                cond["T200"] = ct > s200[t, j] and c[t - 1] <= s200[t - 1, j]
                cond["Trs70"] = rs[t] >= 70 and rs[t - 1] < 70
                cond["Trs80"] = rs[t] >= 80 and rs[t - 1] < 80
                cond["Thi63"] = np.isfinite(hi63p[t, j]) and ct > hi63p[t, j] and t > low_i
                cond["Thalf"] = ct >= low + 0.5 * (pk - low)
                if t - low_i >= 30:
                    seg = c[low_i:t]
                    am = int(np.nanargmax(seg))
                    cond["Tbase"] = ct > seg[am] and (t - (low_i + am)) >= 15
                else:
                    cond["Tbase"] = False
                cond["Ttt"] = (ct > s50[t, j] > s150[t, j] > s200[t, j] and s200r[t, j] and ct >= 1.3 * lo[t, j]
                               and ct >= 0.75 * hi[t, j] and rs[t] >= 70)
                cond["Trsl"] = np.isfinite(rlhi[t, j]) and rl[t, j] >= rlhi[t, j]
                cond["Tq"] = bool(qual[t, j])
                for k in TRIG:
                    if k not in fired and cond[k]:
                        if not fired:
                            low_fire = low
                        fired[k] = t
                        ep.setdefault(f"{k}_first_i", t)
                        evs.append(dict(t=t, j=j, trig=k, pk_i=ep["pk_i"], pk=pk, arm_i=arm_i, low_i=low_i, low=low,
                                        ex_leader=ep["ex_leader"], ex_broad=ep["ex_broad"], attempt=attempt,
                                        n_fired_before=len(fired) - 1,
                                        **{f"ep_fired_{kk}": 1.0 if kk in fired and kk != k else 0.0 for kk in TRIG},
                                        **{f"ep_days_since_{kk}": t - fired[kk] if kk in fired else np.nan for kk in TRIG}))
        if inep:
            ep.update(end_i=-1, recovered=0, low_i=low_i, low=low, depth=1 - low / pk, **{f"{k}_i": v for k, v in fired.items()})
            eps.append(ep)
    return pd.DataFrame(eps), pd.DataFrame(evs)


def ep_features(E):
    """Second-wave-specific features (ep_*), rows <= t only."""
    C, H, L, O, V, A, RS = (D[k].to_numpy(float) for k in ("C", "H", "L", "O", "V", "A", "RS"))
    s200, s50 = D["s200"].to_numpy(float), D["s50"].to_numpy(float)
    q = D["qqq"].to_numpy(float)
    spy = D["spy"].to_numpy(float)
    liq = D["liq"].to_numpy(bool)
    qual = liq & (RS >= 90) & (C >= D["hi252"].to_numpy(float))
    rows = []
    for e in E.itertuples():
        t, j, p, li = e.t, e.j, e.pk_i, e.low_i
        c, v, a, rs = C[:, j], V[:, j], A[:, j], RS[:, j]
        rl = c / spy
        pk, low = e.pk, e.low
        v50 = np.nanmean(v[max(0, t - 50):t])
        dec = slice(p + 1, li + 1)
        ral = slice(li + 1, t + 1)
        vdec = np.nanmean(v[dec]) if li > p else np.nan
        vral = np.nanmean(v[ral]) if t > li else np.nan
        dr = np.diff(c[li:t + 1])
        vr = v[li + 1:t + 1]
        rsseg = rs[p:t + 1]
        rsmin_i = p + int(np.nanargmin(rsseg)) if np.isfinite(rsseg).any() else t
        rlseg = rl[p:t + 1]
        rl_low_i = p + int(np.nanargmin(rlseg))
        prerun = c[max(0, p - 252):p + 1]
        run_lo_i = max(0, p - 252) + int(np.nanargmin(prerun))
        v50lo = np.nanmean(v[max(0, li - 50):li]) if li > 0 else np.nan
        qwin = q[max(0, t - 252):t + 1]
        q_low_i = max(0, t - 252) + int(np.nanargmin(qwin))
        sl = c[li:t]
        base_hi = np.nanmax(sl) if t > li else np.nan
        r = dict(
            ep_depth=(1 - low / pk) * 100,
            ep_below_pk_now=(1 - c[t] / pk) * 100,
            ep_days_pk_to_low=li - p,
            ep_days_since_low=t - li,
            ep_days_since_pk=t - p,
            ep_days_since_arm=t - e.arm_i,
            ep_retrace_frac=(c[t] - low) / (pk - low) if pk > low else np.nan,
            ep_rally_off_low=(c[t] / low - 1) * 100,
            ep_fall_speed=(1 - low / pk) * 100 / max(li - p, 1),
            ep_rally_speed=(c[t] / low - 1) * 100 / max(t - li, 1),
            ep_rs_at_pk=rs[p],
            ep_rs_min=np.nanmin(rsseg),
            ep_rs_recovery=rs[t] - np.nanmin(rsseg),
            ep_rs_rec_speed=(rs[t] - np.nanmin(rsseg)) / max(t - rsmin_i, 1),
            ep_days_rs_lt50=float(np.nansum(rsseg < 50)),
            ep_days_rs_lt30=float(np.nansum(rsseg < 30)),
            ep_rsmin_lead=li - rsmin_i,
            ep_rsl_low_lead=li - rl_low_i,
            ep_rsl_rec=(rl[t] / np.nanmin(rlseg) - 1) * 100,
            ep_rsl_rec_minus_price=(rl[t] / np.nanmin(rlseg) - 1) * 100 - (c[t] / low - 1) * 100,
            ep_rsl_vs_pk=(rl[t] / rl[p] - 1) * 100,
            ep_vol_rally_vs_decline=vral / vdec if vdec and np.isfinite(vral) else np.nan,
            ep_updown_vol_since_low=np.nansum(vr[dr > 0]) / max(np.nansum(vr[dr <= 0]), 1) if t > li else np.nan,
            ep_bigvol_up_since_low=float(np.nansum((vr > 2 * v50) & (dr > 0))) if t > li else 0.0,
            ep_bigvol_dn_since_low=float(np.nansum((vr > 2 * v50) & (dr < 0))) if t > li else 0.0,
            ep_low_day_vol=v[li] / v50lo if v50lo else np.nan,
            ep_gapups_since_low=float(np.nansum((O[li + 1:t + 1, j] - c[li:t]) / a[li + 1:t + 1] >= 1)) if t > li else 0.0,
            ep_trig_vol_ratio=v[t] / v50 if v50 else np.nan,
            ep_run_gain=(c[p] / c[run_lo_i] - 1) * 100,
            ep_run_len=p - run_lo_i,
            ep_rs90_days_pre_pk=float(np.nansum(rs[max(0, p - 252):p + 1] >= 90)),
            ep_qual_days_pre_pk=float(qual[max(0, p - 252):p + 1, j].sum()),
            ep_pk_ext200=(c[p] / s200[p, j] - 1) * 100 if np.isfinite(s200[p, j]) else np.nan,
            ep_pk_dv50_log=np.log10(D["DV50"].iat[p, j]) if np.isfinite(D["DV50"].iat[p, j]) and D["DV50"].iat[p, j] > 0 else np.nan,
            ep_atrp_now_vs_pk=(a[t] / c[t]) / (a[p] / c[p]) if a[p] > 0 else np.nan,
            ep_base_len=t - li,
            ep_base_range=(base_hi / low - 1) * 100 if t > li else np.nan,
            ep_pivot_dist=(c[t] / base_hi - 1) * 100 if t > li else np.nan,
            ep_qqq_dd_at_low=(q[li] / np.nanmax(q[max(0, li - 252):li + 1]) - 1) * 100,
            ep_qqq_ret_since_low=(q[t] / q[li] - 1) * 100,
            ep_xs_qqq_since_low=(c[t] / low - 1) * 100 - (q[t] / q[li] - 1) * 100,
            ep_qqq_ret_pk_to_low=(q[li] / q[p] - 1) * 100,
            ep_stock_vs_qqq_low_lead=q_low_i - li,
            ep_bear_bottom=float((q[li] / np.nanmax(q[max(0, li - 252):li + 1]) - 1) <= -0.20),
            ep_above200=float(c[t] > s200[t, j]),
            ep_s50_vs_s200=(s50[t, j] / s200[t, j] - 1) * 100,
            ep_n_fired_before=e.n_fired_before,
            ep_attempt=e.attempt,
        )
        rows.append(r)
    return pd.DataFrame(rows)


def group2(E, t2i):
    """Extra peer features: industry peers % above 200SMA, median RS change 63, # peers that are ex-leaders now above 200."""
    C, RS = D["C"], D["RS"]
    names = C.columns
    groups = {}
    for j, t in enumerate(names):
        groups.setdefault(t2i.get(t, "?"), []).append(j)
    ab200 = (C > D["s200"]).to_numpy(float)
    rsa = RS.to_numpy(float)
    rsc = (RS - RS.shift(63)).to_numpy(float)
    out = np.full((len(E), 3), np.nan, "float32")
    for k, (r, c) in enumerate(zip(E.t.to_numpy(), E.j.to_numpy())):
        gi = groups.get(t2i.get(names[c], "?"), [])
        p = np.array([x for x in gi if x != c])
        if len(p) < 3 or t2i.get(names[c]) is None:
            continue
        out[k] = (np.nanmean(ab200[r, p]) * 100, np.nanmedian(rsc[r, p]), np.nansum(rsa[r, p] >= 80))
    return pd.DataFrame(out, columns=["g2_peer_pct_above200", "g2_peer_med_rschg63", "g2_peer_n_rs80"])


def _medians():
    C = D["C"]
    med = {}
    for hz in (63, 126, 252):
        fr = (C.shift(-hz) / C - 1) * 100
        med[("u", hz)] = fr.where(D["liq"]).median(axis=1).to_numpy()
        med[("l", hz)] = fr.where(D["liq"] & (D["RS"] >= 90)).median(axis=1).to_numpy()
    return med


MED = None


def outcomes_chunk(args):
    E, full = args
    C, H, L, O, A, RS = (D[k].to_numpy(float) for k in ("C", "H", "L", "O", "A", "RS"))
    s50, e21 = D["s50"].to_numpy(float), D["e21"].to_numpy(float)
    hi = D["hi252"].to_numpy(float)
    q = D["qqq"].to_numpy(float)
    n = len(C)
    out = []
    for e in E.itertuples():
        t, j, pk = e.t, e.j, e.pk
        c, h, l, o, a, rs = C[:, j], H[:, j], L[:, j], O[:, j], A[:, j], RS[:, j]
        rem = n - 1 - t
        r = dict(fwd_avail=rem)
        fq = (rs[t + 1:] >= 90) & (c[t + 1:] >= hi[t + 1:, j])
        ix = np.where(fq)[0]
        dsw = int(ix[0]) + 1 if len(ix) else np.nan
        ab = np.where(c[t + 1:] > pk)[0]
        dpk = int(ab[0]) + 1 if len(ab) else np.nan
        nh = np.where(c[t + 1:] >= hi[t + 1:, j])[0]
        dnh = int(nh[0]) + 1 if len(nh) else np.nan
        r["days_to_sw"], r["days_to_peak"], r["days_to_nh"] = dsw, dpk, dnh
        for hz in (63, 126, 252):
            r[f"y_sw{hz}"] = 1.0 if np.isfinite(dsw) and dsw <= hz else (0.0 if rem >= hz else np.nan)
            r[f"y_peak{hz}"] = 1.0 if np.isfinite(dpk) and dpk <= hz else (0.0 if rem >= hz else np.nan)
        for hz in (60, 120, 250):
            r[f"nh{hz}"] = 1.0 if np.isfinite(dnh) and dnh <= hz else (0.0 if rem >= hz else np.nan)
        for hz in (63, 126, 252):
            if rem >= hz:
                fr = (c[t + hz] / c[t] - 1) * 100
                r[f"fwd{hz}"] = fr
                r[f"xs_qqq{hz}"] = fr - (q[t + hz] / q[t] - 1) * 100
                r[f"xs_univ{hz}"] = fr - MED[("u", hz)][t]
                r[f"xs_leaders{hz}"] = fr - MED[("l", hz)][t]
                r[f"mfe{hz}_pct"] = (np.nanmax(h[t + 1:t + hz + 1]) / c[t] - 1) * 100
                r[f"mae{hz}_pct"] = (np.nanmin(l[t + 1:t + hz + 1]) / c[t] - 1) * 100
                r[f"ret_per_day{hz}"] = fr / hz
                r[f"y_rs90_at{hz}"] = float(rs[t + hz] >= 90)
                r[f"y_rs80_at{hz}"] = float(rs[t + hz] >= 80)
        if rem >= 252:
            r["leg2x_252"] = float(np.nanmax(h[t + 1:t + 253]) >= 2 * c[t])
            r["y_rs90_share252"] = float(np.nanmean(rs[t + 1:t + 253] >= 90))
            r["mae63_atr"] = (np.nanmin(l[t + 1:t + 64]) - c[t]) / a[t]
        if rem >= 126:
            r["half_back126"] = float(np.nanmax(c[t + 1:t + 127]) >= c[t] + 0.5 * (pk - c[t]))
        if np.isfinite(dsw):
            r["dd_before_sw_pct"] = (np.nanmin(l[t + 1:t + int(dsw) + 1]) / c[t] - 1) * 100
        for up_, dn_ in ((2, 1), (3, 1.5), (5, 2)):
            res = np.nan
            if rem >= 40:
                res = 0.5
                for kk in range(t + 1, t + 41):
                    if l[kk] <= c[t] - dn_ * a[t]:
                        res = 0.0
                        break
                    if h[kk] >= c[t] + up_ * a[t]:
                        res = 1.0
                        break
            r[f"race_{up_}_{dn_}"] = res
        r["squat3"] = float(np.nanmin(c[t + 1:t + 4]) < l[t]) if rem >= 3 else np.nan
        # entries
        ent = {"E0": (t, c[t])}
        for kk in range(t + 1, min(n - 1, t + 40) + 1):
            if "E1" not in ent and kk - t <= 20 and l[kk] < l[kk - 1] and c[kk] > l[kk - 1]:
                ent["E1"] = (kk, l[kk - 1])
            if "E2" not in ent and c[kk] > e21[kk, j] and c[kk - 1] <= e21[kk - 1, j]:
                ent["E2"] = (kk, c[kk])
            if "E5" not in ent and kk - t <= 20 and h[kk] > h[kk - 1]:
                ent["E5"] = (kk, max(o[kk], h[kk - 1]))
        for name in ("E0", "E1", "E2", "E5"):
            if name not in ent:
                r[f"{name}_lag"] = np.nan
                continue
            kk, px = ent[name]
            r[f"{name}_lag"] = kk - t
            if full:
                mm = g.r_menu(kk, px, h, l, c, o, a, e21[:, j], s50[:, j])
            else:
                mm = {}
                for s in ("st_01atr_daylow", "st_prior_low", "st_8pct", "st_15atr"):
                    sp = g.stop_price(s, kk, px, h, l, a)
                    mm[f"R_{s}_x_s50"] = g.sim2(kk, px, sp, h, l, c, o, a, exit_ma=s50[:, j])[0]
                    mm[f"R_{s}_x_e21"] = g.sim2(kk, px, sp, h, l, c, o, a, exit_ma=e21[:, j])[0]
                    mm[f"R_{s}_x_tr3"] = g.sim2(kk, px, sp, h, l, c, o, a, trail_atr=3.0)[0]
                mm["stop_atr_main"] = (px - g.stop_price("st_01atr_daylow", kk, px, h, l, a)) / a[kk]
            r.update({f"{name}_{x}": v for x, v in mm.items()})
        out.append(r)
    return pd.DataFrame(out, index=E.index)


def main():
    global D, MED
    t0 = time.time()
    D = g.base(g.load())
    D["s150"] = g.sma(D["C"], 150)
    vix = pd.read_parquet(g.PANEL / "vix.parquet").iloc[:, 0]
    D["VIX"] = vix.reindex(D["C"].index).ffill()
    _, t2i = g.industries()
    print("loaded", round(time.time() - t0), flush=True)
    EP, E = find_episodes(D)
    names, dates = D["C"].columns, D["C"].index
    EP["ticker"] = names[EP.j.values]
    EP["pk_date"] = dates[EP.pk_i.values]
    EP["low_date"] = dates[EP.low_i.values]
    EP.to_parquet(OUT / "episodes.parquet")
    liq = D["liq"].to_numpy(bool)
    E["liq_t"] = liq[E.t.values, E.j.values]
    print("episodes", len(EP), "ex-leader", int(EP.ex_leader.sum()), "events", len(E), round(time.time() - t0), flush=True)
    E = E[E.liq_t].reset_index(drop=True)
    print("liquid events", len(E), E.groupby(["ex_leader", "trig"]).size().to_dict(), flush=True)
    X1, _ = f.read(D, E.t.to_numpy(), E.j.to_numpy())
    X1 = X1.rename(columns={"xs_qqq21": "f_xsq21", "xs_qqq63": "f_xsq63"})  # past-return features, not outcomes
    X3 = f.group_features(D, E.t.to_numpy(), E.j.to_numpy(), t2i)
    X4 = group2(E, t2i)
    X2 = ep_features(E)
    print("features", round(time.time() - t0), flush=True)
    MED = _medians()
    chunks = []
    for ex in (1, 0):
        idx = np.where(E.ex_broad.values == ex)[0]
        for part in np.array_split(idx, 24 if ex else 24):
            chunks.append((E.iloc[part], bool(ex)))
    with Pool(3) as pool:
        Y = pd.concat(pool.map(outcomes_chunk, chunks)).sort_index()
    print("outcomes", round(time.time() - t0), flush=True)
    keys = E.assign(date=dates[E.t].values, ticker=names[E.j].values)
    # cluster: same-trigger ex-leader events in the last 21 sessions
    tt = keys.t.to_numpy()
    cl = np.zeros(len(keys))
    for trg in TRIG:
        m = (keys.trig == trg).to_numpy() & (keys.ex_leader == 1).to_numpy()
        tm = np.sort(tt[m])
        cl[(keys.trig == trg).to_numpy()] = np.searchsorted(tm, tt[(keys.trig == trg).to_numpy()], side="right") - \
            np.searchsorted(tm, tt[(keys.trig == trg).to_numpy()] - 21, side="left")
    keys["ep_cluster21"] = cl
    df = pd.concat([keys, X1, X2, X3, X4, Y], axis=1)
    df.to_parquet(OUT / "events.parquet")
    print("written", df.shape, round(time.time() - t0), flush=True)
    m = (df.ex_broad == 1).to_numpy()
    Lb, _ = f.library(D, df.t.to_numpy()[m], df.j.to_numpy()[m])
    Lb.index = df.index[m]
    Lb.to_parquet(OUT / "lib.parquet")
    print("done", round(time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
