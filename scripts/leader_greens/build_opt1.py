"""build_opt1.py — option 1, pullback health check (leader-greens, 2026-12-24).

Event: a top RS leader (liquid, RS >= 90, at a 252-session closing high = "qualifying high") later closes DEPTH% below its
highest close since that qualifying high, within 126 sessions of it. One event per depth per qualifying run (re-armed by
the next qualifying high). Depths 10 / 15 / 20% (15% = main, the quant-2 break). Decision at the break day's close.

Writes /mnt/project-files/leader-greens/opt1/events_{depth}.parquet: event keys, ~345 features, every outcome family.
Rerun: python3 -I build_opt1.py   (about 10-15 min on 4 cores)
"""
import sys
import time

sys.path.insert(0, "/mnt/project-files/leader-greens/code")
from pathlib import Path

import numpy as np
import pandas as pd

import lg_core as g
import lg_features as f

OUT = Path("/mnt/project-files/leader-greens/opt1")
OUT.mkdir(parents=True, exist_ok=True)
DEPTHS = (0.10, 0.15, 0.20)
WITHIN = 126
ENTRY_LOOK = 40


def find_events(D, depth):
    C = D["C"].to_numpy(float)
    RS = D["RS"].to_numpy(float)
    liq = D["liq"].to_numpy(bool)
    hi = D["hi252"].to_numpy(float)
    ev = []
    for j in range(C.shape[1]):
        c, rs, lq, h = C[:, j], RS[:, j], liq[:, j], hi[:, j]
        qi, pk, pki, fired = -1, np.nan, -1, True
        for t in range(len(c)):
            ct = c[t]
            if not np.isfinite(ct):
                continue
            if lq[t] and rs[t] >= g.RS_LEADER and np.isfinite(h[t]) and ct >= h[t]:
                qi, fired = t, False
                if not (np.isfinite(pk) and pk > ct and pki > qi - WITHIN):
                    pk, pki = ct, t
            if qi < 0:
                continue
            if np.isfinite(pk) and ct > pk:
                pk, pki = ct, t
            if not fired and t - qi <= WITHIN and ct <= pk * (1 - depth) and lq[t]:
                ev.append((t, j, pki, qi, pk))
                fired = True
    return pd.DataFrame(ev, columns=["t", "j", "pk_i", "q_i", "pk"])


def event_features(D, E, t2i):
    C, H, L, O, V, A, RS = (D[k].to_numpy(float) for k in ("C", "H", "L", "O", "V", "A", "RS"))
    s50, s200, e21 = (D[k].to_numpy(float) for k in ("s50", "s200", "e21"))
    q = D["qqq"].to_numpy(float)
    spy = D["spy"].to_numpy(float)
    rows = []
    first = np.argmax(np.isfinite(C), axis=0)
    for k, e in E.iterrows():
        t, j, p = int(e.t), int(e.j), int(e.pk_i)
        c, _h, l, v, a = C[:, j], H[:, j], L[:, j], V[:, j], A[:, j]
        slice(p, t + 1)
        dd = c[t] / c[p] - 1
        days = t - p
        dret = np.diff(c[p:t + 1]) / c[p:t]
        lo252 = np.nanmin(c[max(0, p - 252):p + 1])
        lo_i = max(0, p - 252) + int(np.nanargmin(c[max(0, p - 252):p + 1]))
        pre = slice(max(0, p - 50), p)
        vpre = np.nanmean(v[pre]) if p > 0 else np.nan
        upm = dret > 0
        vseg = v[p + 1:t + 1]
        # prior pullbacks (bases) in the run since the 252 low
        run = c[lo_i:p + 1]
        rmax = np.maximum.accumulate(run)
        ddrun = run / rmax - 1
        n_pb10 = int(((ddrun[1:] <= -0.10) & (ddrun[:-1] > -0.10)).sum())
        n_pb20 = int(((ddrun[1:] <= -0.20) & (ddrun[:-1] > -0.20)).sum())
        qdd = q[t] / np.nanmax(q[p:t + 1]) - 1
        r = dict(
            ev_days_pk_to_break=days,
            ev_dd_speed=dd * 100 / max(days, 1),
            ev_down_days_share=float(np.mean(dret < 0)) if len(dret) else np.nan,
            ev_max_drop_pct=float(np.nanmin(dret) * 100) if len(dret) else np.nan,
            ev_max_drop_atr=float(np.nanmin(np.diff(c[p:t + 1]) / a[p + 1:t + 1])) if days else np.nan,
            ev_gapdn_count=float(np.sum((O[p + 1:t + 1, j] - c[p:t]) / a[p + 1:t + 1] <= -1)),
            ev_break_day_ret=(c[t] / c[t - 1] - 1) * 100,
            ev_vol_pullback_vs_pre=np.nanmean(vseg) / vpre if vpre and days else np.nan,
            ev_dnvol_share=np.nansum(vseg[~upm]) / np.nansum(vseg) if days and np.nansum(vseg) > 0 else np.nan,
            ev_pk_vol_ratio=v[p] / vpre if vpre else np.nan,
            ev_pk_ext50_pct=(c[p] / s50[p, j] - 1) * 100,
            ev_pk_ext50_atr=(c[p] - s50[p, j]) / a[p],
            ev_pk_ext200_pct=(c[p] / s200[p, j] - 1) * 100,
            ev_pk_rs=RS[p, j],
            ev_rs_drop=RS[p, j] - RS[t, j],
            ev_pk_ret21=(c[p] / c[max(0, p - 21)] - 1) * 100,
            ev_pk_ret63=(c[p] / c[max(0, p - 63)] - 1) * 100,
            ev_run_gain=(c[p] / lo252 - 1) * 100,
            ev_run_len=p - lo_i,
            ev_qual_age=t - int(e.q_i),
            ev_bases10=n_pb10,
            ev_bases20=n_pb20,
            ev_atrp_pk=a[p] / c[p] * 100,
            ev_atrp_chg=(a[t] / c[t]) / (a[p] / c[p]),
            ev_qqq_dd_same=qdd * 100,
            ev_stock_minus_qqq_dd=dd * 100 - qdd * 100,
            ev_spy_ret_same=(spy[t] / spy[p] - 1) * 100,
            ev_listed_days=t - first[j],
            ev_low_vs_e21_atr=(l[t] - e21[t, j]) / a[t],
            ev_close_vs_s50_atr=(c[t] - s50[t, j]) / a[t],
            ev_held_50=float(np.all(c[p:t + 1] >= s50[p:t + 1, j])),
            ev_closes_below50=float(np.sum(c[p:t + 1] < s50[p:t + 1, j])),
            ev_retrace_of_run=(c[p] - c[t]) / (c[p] - lo252) if c[p] > lo252 else np.nan,
            ev_up_weeks_into_pk=float(np.sum(np.diff(c[max(0, p - 50):p + 1:5]) > 0)),
        )
        rows.append(r)
    X = pd.DataFrame(rows)
    # cluster: other leader events in the last 10 sessions (same depth set)
    tt = E["t"].to_numpy()
    X["ev_cluster10"] = [int(((tt >= x - 10) & (tt <= x)).sum() - 1) for x in tt]
    # ticker history: prior events of this ticker, and how they ended (only those resolved before t)
    return X


def outcomes(D, E):
    C, H, L, O, A, RS = (D[k].to_numpy(float) for k in ("C", "H", "L", "O", "A", "RS"))
    s50, e21 = D["s50"].to_numpy(float), D["e21"].to_numpy(float)
    q = D["qqq"].to_numpy(float)
    D["liq"].to_numpy(bool)
    n = len(C)
    # universe and leader medians of forward returns, per horizon
    Cdf = D["C"]
    med = {}
    for hz in (20, 60, 120, 250):
        fr = (Cdf.shift(-hz) / Cdf - 1) * 100
        fr_l = fr.where(D["liq"])
        med[("u", hz)] = fr_l.median(axis=1).to_numpy()
        med[("l", hz)] = fr.where(D["liq"] & (D["RS"] >= 90)).median(axis=1).to_numpy()
    out = []
    for k, e in E.iterrows():
        t, j, pk = int(e.t), int(e.j), float(e.pk)
        c, h, l, o, a = C[:, j], H[:, j], L[:, j], O[:, j], A[:, j]
        rem = n - 1 - t
        fut = c[t + 1:]
        above = np.where(fut > pk)[0]
        dnh = int(above[0]) + 1 if len(above) else np.nan
        r = dict(fwd_avail=rem, days_to_nh=dnh)
        for hz in (20, 60, 120, 250):
            hit = np.isfinite(dnh) and dnh <= hz
            r[f"nh{hz}"] = 1.0 if hit else (0.0 if rem >= hz else np.nan)
            if rem >= hz:
                fr = (c[t + hz] / c[t] - 1) * 100
                r[f"fwd{hz}"] = fr
                r[f"xs_qqq{hz}"] = fr - (q[t + hz] / q[t] - 1) * 100
                r[f"xs_univ{hz}"] = fr - med[("u", hz)][t]
                r[f"xs_leaders{hz}"] = fr - med[("l", hz)][t]
                r[f"mfe{hz}_pct"] = (np.nanmax(h[t + 1:t + hz + 1]) / c[t] - 1) * 100
                r[f"mae{hz}_pct"] = (np.nanmin(l[t + 1:t + hz + 1]) / c[t] - 1) * 100
                r[f"ret_per_day{hz}"] = fr / hz
            if rem >= hz and hz in (21, 63, 126):
                pass
        for hz in (21, 63, 126):
            if rem >= hz:
                r[f"rs90_at{hz}"] = float(RS[t + hz, j] >= 90)
                r[f"rs80_at{hz}"] = float(RS[t + hz, j] >= 80)
        r["final250"] = 1 - r["nh250"] if np.isfinite(r["nh250"]) else np.nan
        if rem >= 60:
            r["mae60_atr"] = (np.nanmin(l[t + 1:t + 61]) - c[t]) / a[t]
            r["half_back60"] = float(np.nanmax(c[t + 1:t + 61]) >= c[t] + 0.5 * (pk - c[t]))
        if rem >= 250:
            r["leg2x_250"] = float(np.nanmax(h[t + 1:t + 251]) >= 2 * c[t])
            r["new_hi_gain250"] = (np.nanmax(c[t + 1:t + 251]) / pk - 1) * 100
        if np.isfinite(dnh):
            r["dd_before_nh_pct"] = (np.nanmin(l[t + 1:t + int(dnh) + 1]) / c[t] - 1) * 100
        # races over 20 sessions, from the break close
        for up_, dn_ in ((1, 1), (2, 1), (3, 1), (2, 1.5), (3, 1.5)):
            res = np.nan
            if rem >= 20:
                res = 0.5
                for kk in range(t + 1, t + 21):
                    if l[kk] <= c[t] - dn_ * a[t]:
                        res = 0.0
                        break
                    if h[kk] >= c[t] + up_ * a[t]:
                        res = 1.0
                        break
            r[f"race_{up_}_{dn_}"] = res
        r["squat3"] = float(np.nanmin(c[t + 1:t + 4]) < l[t]) if rem >= 3 else np.nan
        # R families. E0 = buy the break close.
        m0 = g.r_menu(t, c[t], h, l, c, o, a, e21[:, j], s50[:, j])
        r.update({f"E0_{kk}": v for kk, v in m0.items()})
        # entries after the break, first within ENTRY_LOOK sessions
        ent = {}
        for kk in range(t + 1, min(n - 1, t + ENTRY_LOOK) + 1):
            if "E1" not in ent and l[kk] < l[kk - 1] and c[kk] > l[kk - 1]:
                ent["E1"] = (kk, l[kk - 1])           # U&R of the prior-day low, filled at the prior low
            if "E2" not in ent and c[kk] > e21[kk, j] and c[kk - 1] <= e21[kk - 1, j]:
                ent["E2"] = (kk, c[kk])               # first close back above the 21EMA
            if "E3" not in ent and l[kk] < s50[kk, j] and c[kk] > s50[kk, j]:
                ent["E3"] = (kk, max(s50[kk, j], l[kk]))  # U&R of the 50SMA, filled at the 50SMA
            if "E4" not in ent and c[kk] > pk:
                ent["E4"] = (kk, c[kk])               # resumption: first close above the old peak
        for name in ("E1", "E2", "E3", "E4"):
            if name in ent:
                kk, px = ent[name]
                m = g.r_menu(kk, px, h, l, c, o, a, e21[:, j], s50[:, j])
                r.update({f"{name}_{x}": v for x, v in m.items()})
                r[f"{name}_lag"] = kk - t
            else:
                r[f"{name}_lag"] = np.nan
        out.append(r)
    return pd.DataFrame(out)


def main():
    t0 = time.time()
    D = g.base(g.load())
    vix = pd.read_parquet(g.PANEL / "vix.parquet").iloc[:, 0]
    D["VIX"] = vix.reindex(D["C"].index).ffill()
    _, t2i = g.industries()
    print("loaded", time.time() - t0, flush=True)
    for depth in DEPTHS:
        E = find_events(D, depth)
        E = E[(E.t >= 260)].reset_index(drop=True)  # need a year of history for RS/features
        print(depth, "events", len(E), time.time() - t0, flush=True)
        X1, _ = f.read(D, E.t.to_numpy(), E.j.to_numpy())
        X2 = event_features(D, E, t2i)
        X3 = f.group_features(D, E.t.to_numpy(), E.j.to_numpy(), t2i)
        Y = outcomes(D, E)
        keys = E.assign(date=D["C"].index[E.t].values, ticker=D["C"].columns[E.j].values)
        df = pd.concat([keys, X1, X2, X3, Y], axis=1)
        df.to_parquet(OUT / f"events_{int(depth*100)}.parquet")
        print(depth, "written", df.shape, time.time() - t0, flush=True)
    # library features for the main set only (165 features, slow)
    E = pd.read_parquet(OUT / "events_15.parquet")
    Lb, _ = f.library(D, E.t.to_numpy(), E.j.to_numpy())
    Lb.to_parquet(OUT / "lib_15.parquet")
    E10 = pd.read_parquet(OUT / "events_10.parquet")
    Lb, _ = f.library(D, E10.t.to_numpy(), E10.j.to_numpy())
    Lb.to_parquet(OUT / "lib_10.parquet")
    print("done", time.time() - t0, flush=True)


if __name__ == "__main__":
    main()
