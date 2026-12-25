"""build_states.py — daily leader-health state rows after a top-RS leader's 10% / 15% break (leader-greens next/score, 2026-12-24).

For every break event in opt1/events_{15,10}b.parquet, one row per session d from the break day t (day 0) to t+126, kept
while no close since the break has exceeded the prior peak (the stock is still under its peak at d's close).
Everything below is OURS unless marked owner.

State inputs at d's close (no look-ahead: rows <= d only):
  break-time (fixed): G1 close > 10% over 200SMA, G2 126-session return >= 30%, G3 break-day vol < 2x 50d avg, G4 peers'
    median RS >= 75 (quant-2 thresholds flipped), G5 retrace of run <= 30%, G6 RS >= 85 (opt1_green_flags.py).
  current: cG1 / cG2 / cG4 (same tests today), rs, P1 close > 50SMA, P2 close > 21EMA, P4 close within 5% of the peak,
    R4 close < 200SMA, R5 RS < 80.
  fired since the peak (sticky): R1 failed 50-day retest (5+ closes under the 50SMA since the peak, then a day with the high
    within 1% of the 50SMA and the close under it), R2 10 straight closes under the 50SMA, R3 a 5-session drop of 7%+ with
    5-session average volume >= 2x the prior 50-day average. Fired since the break: P3 RS line (close / SPY) at a new
    252-session closing high.
Labels from d: nh120/nh250 (a close above the peak within 120/250 sessions), final250, q2final (no new high within 252
  and a close <= 65% of the peak within 252: the quant-2 'final'), leg2x (high >= 2x d's close within 250), rs90_at63.
  Each label only on rows with its whole window of bars after them (rem = sessions after d >= the horizon), hit or miss
  (FULL-WINDOW, fixed 2026-12-24 after review; analyze_score.prep applies the same mask to states built before the fix).
R: E5 (owner stop 0.1 ATR under the fill day's low, prior-day-low U&R, "p" fill = L < prior low and H >= prior low, filled at
  the prior low; 50SMA exit; 0.02 ATR slippage a side, lg_core.sim2):
  Rn_* = the fill on d+1 only (tonight's state -> tomorrow's order; each trade counted once per event);
  Rw_* = the first fill within d+1..d+40 (the brief's 'next entry from that day'; trades repeat across rows).
Writes states_{15,10}.parquet and trades_e5_{15,10}.parquet (unique fills with exit day/price for the portfolio sim).
Rerun: python3 -I build_states.py     (about 5-8 min)

Repo copy (2026-12-24): scripts/leader_greens/score/ holds this study's three scripts as run; their paths point at the
study's folder (/mnt/project-files/leader-greens/next/score) like the other leader-greens scripts. Outputs kept in the
repo: knowledge/leader_greens/lh_score_card_table.json, lh_score_regimes.csv and score/ (REPORT, summary, calibration,
robustness). The app's nightly port is scripts/leader_health.py (lh_score; parity: tests/test_leader_health.py).
"""
import sys
import time

sys.path.insert(0, "/mnt/project-files/leader-greens/code")
from pathlib import Path

import numpy as np
import pandas as pd

import lg_core as g

OUT = Path("/mnt/project-files/leader-greens/next/score")
O1 = g.PANEL.parent / "opt1"
WIN = 126
ELOOK = 40


def sim_full(k, entry, stop, H, L, C, O, A, exit_ma=None, trail_atr=None, max_hold=250):
    """g.sim2 logic, also returning the exit bar and exit price (before slippage)."""
    a0 = A[k]
    if not (np.isfinite(a0) and np.isfinite(entry) and np.isfinite(stop)) or stop >= entry:
        return np.nan, -1, np.nan, "bad"
    risk = entry - stop + 2 * g.SLIP_ATR * a0
    cost = 2 * g.SLIP_ATR * a0
    n = len(C)
    hc = C[k]
    last = min(n - 1, k + max_hold)
    for m in range(k + 1, last + 1):
        if L[m] <= stop:
            px = min(stop, O[m])
            return (px - entry - cost) / risk, m, px, "stop"
        hc = max(hc, C[m])
        if exit_ma is not None and np.isfinite(exit_ma[m]) and C[m] < exit_ma[m]:
            return (C[m] - entry - cost) / risk, m, C[m], "ma"
        if trail_atr is not None and np.isfinite(A[m]) and C[m] < hc - trail_atr * A[m]:
            return (C[m] - entry - cost) / risk, m, C[m], "trail"
    why = "open" if last == n - 1 and last - k < max_hold else ("time" if max_hold < 250 else "maxhold")
    return (C[last] - entry - cost) / risk, last, C[last], why


def main():
    t0 = time.time()
    D = g.base(g.load())
    idx = D["C"].index
    vix = pd.read_parquet(g.PANEL / "vix.parquet").iloc[:, 0].reindex(idx).ffill().to_numpy(float)
    C, H, L, O, V, A, RS = (D[k].to_numpy(float) for k in ("C", "H", "L", "O", "V", "A", "RS"))
    s50, s200, e21 = (D[k].to_numpy(float) for k in ("s50", "s200", "e21"))
    liq = D["liq"].to_numpy(bool)
    spy = D["spy"].to_numpy(float)
    q = D["qqq"].to_numpy(float)
    q200 = pd.Series(q).rolling(200).mean().to_numpy()
    n = len(C)
    # leader-count tape: liquid RS>=90 names at a 252 closing high, 10-session mean, vs its own trailing 252 median
    lead = (D["liq"] & (D["RS"] >= 90) & (D["C"] >= D["hi252"])).sum(axis=1).rolling(10).mean()
    lead_hi = (lead > lead.rolling(252, min_periods=120).median()).to_numpy(float)
    vix_hi = (vix > 20).astype(float)  # ours: VIX above 20 = high
    v50 = D["V"].rolling(50, min_periods=20).mean().to_numpy(float)
    ret126 = (D["C"] / D["C"].shift(126) - 1).to_numpy(float) * 100
    rsl = C / spy[:, None]
    rsl_hi = pd.DataFrame(rsl).rolling(252, min_periods=200).max().to_numpy()
    ind, t2i = g.industries()
    cols = list(D["C"].columns)
    groups = {}
    for j, t in enumerate(cols):
        if t in t2i:
            groups.setdefault(t2i[t], []).append(j)
    print("loaded", round(time.time() - t0), flush=True)

    # E5 fill days per ticker: L[k] < L[k-1] and H[k] >= L[k-1]
    fill = np.zeros_like(C, bool)
    fill[1:] = (L[1:] < L[:-1]) & (H[1:] >= L[:-1])
    rcache = {}

    def trade(k, j):
        key = (k, j)
        if key not in rcache:
            h, l, c, o, a = H[:, j], L[:, j], C[:, j], O[:, j], A[:, j]
            entry = l[k - 1]
            stop = l[k] - g.STOP_BUF_ATR * a[k]
            out = {}
            for nm, kw in (("s50", dict(exit_ma=s50[:, j])), ("t60", dict(max_hold=60)), ("tr3", dict(trail_atr=3.0))):
                r, m, px, why = sim_full(k, entry, stop, h, l, c, o, a, **kw)
                out[nm] = (r, m, px, why)
            rcache[key] = dict(k=k, j=j, entry=entry, stop=stop, atr=a[k], stop_atr=(entry - stop) / a[k],
                               **{f"R_{nm}": v[0] for nm, v in out.items()}, **{f"xi_{nm}": v[1] for nm, v in out.items()},
                               **{f"xpx_{nm}": v[2] for nm, v in out.items()}, **{f"why_{nm}": v[3] for nm, v in out.items()})
        return rcache[key]

    for depth in (15, 10):
        E = pd.read_parquet(O1 / f"events_{depth}b.parquet")
        rows = []
        for ei, e in enumerate(E.itertuples(index=False)):
            t, j, pk, pki = int(e.t), int(e.j), float(e.pk), int(e.pk_i)
            c, h, v, a = C[:, j], H[:, j], V[:, j], A[:, j]
            peers = [p for p in groups.get(t2i.get(cols[j]), []) if p != j]
            G = dict(G1=float(e.d_s200_pct > 10), G2=float(e.ret126 >= 30), G3=float(e.vol_ratio < 2),
                     G4=float(e.g_peer_med_rs >= 75), G5=float(e.ev_retrace_of_run <= 0.30), G6=float(e.rs >= 85))
            under = 0
            streak = 0
            r1 = r2 = r3 = p3 = 0.0
            maxstreak = 0
            # pre-break history since the peak for the sticky red flags
            for d in range(pki + 1, t):
                if c[d] < s50[d, j]:
                    under += 1
                    streak += 1
                else:
                    streak = 0
                maxstreak = max(maxstreak, streak)
                if under >= 5 and h[d] >= 0.99 * s50[d, j] and c[d] < s50[d, j]:
                    r1 = 1.0
                if streak >= 10:
                    r2 = 1.0
                if d >= 5 and c[d] <= c[d - 5] * 0.93 and np.nanmean(v[d - 4:d + 1]) >= 2 * v50[d - 5, j]:
                    r3 = 1.0
            rs_break = RS[t, j]
            last = min(n - 1, t + WIN)
            for d in range(t, last + 1):
                if d > t and c[d] > pk:
                    break
                if c[d] < s50[d, j]:
                    under += 1
                    streak += 1
                else:
                    streak = 0
                maxstreak = max(maxstreak, streak)
                if under >= 5 and h[d] >= 0.99 * s50[d, j] and c[d] < s50[d, j]:
                    r1 = 1.0
                if streak >= 10:
                    r2 = 1.0
                if c[d] <= c[d - 5] * 0.93 and np.nanmean(v[d - 4:d + 1]) >= 2 * v50[d - 5, j]:
                    r3 = 1.0
                if np.isfinite(rsl_hi[d, j]) and rsl[d, j] >= rsl_hi[d, j]:
                    p3 = 1.0
                pmed = np.nanmedian(RS[d, peers]) if len(peers) >= 3 else np.nan
                rem = n - 1 - d
                fut = c[d + 1:]
                ab = np.where(fut > pk)[0]
                dnh = ab[0] + 1 if len(ab) else np.inf
                row = dict(ev=ei, t=t, j=j, d=d, day=d - t, date=idx[d], **G,
                           greens4=G["G1"] + G["G2"] + G["G3"] + G["G4"],
                           dd_pk=(c[d] / pk - 1) * 100, rs=RS[d, j], rs_chg=RS[d, j] - rs_break,
                           cG1=float(c[d] > 1.1 * s200[d, j]), cG2=float(ret126[d, j] >= 30),
                           cG4=float(pmed >= 75) if np.isfinite(pmed) else np.nan, peer_med_rs=pmed,
                           P1=float(c[d] > s50[d, j]), P2=float(c[d] > e21[d, j]), P3=p3, P4=float(c[d] >= 0.95 * pk),
                           R1=r1, R2=r2, R3=r3, R4=float(c[d] < s200[d, j]), R5=float(RS[d, j] < 80),
                           d_s50_atr=(c[d] - s50[d, j]) / a[d], d_e21_atr=(c[d] - e21[d, j]) / a[d],
                           d_s200_pct=(c[d] / s200[d, j] - 1) * 100, ret126=ret126[d, j],
                           rsl_dist=(rsl[d, j] / rsl_hi[d, j] - 1) * 100, closes_under50=under, streak50=streak,
                           maxstreak50=maxstreak, vol5=np.nanmean(v[d - 4:d + 1]) / v50[d, j], atrp=a[d] / c[d] * 100,
                           qqq_up=float(q[d] > q200[d]), vix=vix[d], vix_hi=vix_hi[d], lead_hi=lead_hi[d],
                           b_vol_ratio=e.vol_ratio, b_retrace=e.ev_retrace_of_run, b_d_s200=e.d_s200_pct,
                           b_ret126=e.ret126, b_peer=e.g_peer_med_rs, b_rs=e.rs, liq=float(liq[d, j]))
                # Full-window labels (FULL-WINDOW, review 2026-12-24): a label is read only on rows with its whole window
                # of bars after them, hit or miss. The first run set a hit as soon as it came but a miss only once the
                # window had passed, so rows near the end of the data counted their hits and dropped their misses.
                row["rem"] = rem
                for hz in (120, 250):
                    row[f"nh{hz}"] = float(dnh <= hz) if rem >= hz else np.nan
                row["final250"] = 1 - row["nh250"] if np.isfinite(row["nh250"]) else np.nan
                if rem < 252:
                    row["q2final"] = np.nan
                elif dnh <= 252:
                    row["q2final"] = 0.0
                else:
                    row["q2final"] = float(np.nanmin(c[d + 1:d + 253]) <= 0.65 * pk)
                if rem >= 250:
                    row["leg2x"] = float(np.nanmax(h[d + 1:d + 251]) >= 2 * c[d])
                row["rs90_at63"] = float(RS[d + 63, j] >= 90) if rem >= 63 else np.nan
                if d + 1 < n and fill[d + 1, j]:
                    tr = trade(d + 1, j)
                    row.update(Rn_s50=tr["R_s50"], Rn_t60=tr["R_t60"], Rn_tr3=tr["R_tr3"], Rn_stop_atr=tr["stop_atr"])
                ks = np.where(fill[d + 1:min(n, d + ELOOK + 1), j])[0]
                if len(ks):
                    tr = trade(d + 1 + int(ks[0]), j)
                    row.update(Rw_s50=tr["R_s50"], Rw_t60=tr["R_t60"], Rw_k=tr["k"])
                rows.append(row)
            if ei % 1000 == 0:
                print(depth, ei, len(rows), round(time.time() - t0), flush=True)
        S = pd.DataFrame(rows)
        S.to_parquet(OUT / f"states_{depth}.parquet")
        print(depth, "states", S.shape, round(time.time() - t0), flush=True)
        # unique break trades for the portfolio sim: first E5 fill within 40 sessions after the break
        T = []
        for ei, e in enumerate(E.itertuples(index=False)):
            t, j = int(e.t), int(e.j)
            ks = np.where(fill[t + 1:min(n, t + ELOOK + 1), j])[0]
            if len(ks):
                tr = dict(trade(t + 1 + int(ks[0]), j))
                tr.update(ev=ei, t=t, ticker=cols[j], rs_prev=RS[tr["k"] - 1, j])
                T.append(tr)
        pd.DataFrame(T).to_parquet(OUT / f"trades_e5_{depth}.parquet")
        print(depth, "trades", len(T), round(time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
