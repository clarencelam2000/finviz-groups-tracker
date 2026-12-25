"""score_rules.py — leader-health (LH) score for the last bar of one ticker, portable to the app's nightly radar job.
(leader-greens next/score, 2026-12-24). Every definition and threshold here is OURS (round numbers); quant-2's red-flag
thresholds are reused flipped where noted. No look-ahead: everything uses bars up to and including the last one.

    from score_rules import leader_health
    out = leader_health(o, h, l, c, v, rs, peer_med_rs, spy_close=spy)   # 1-D arrays, same length, oldest first

Inputs: o/h/l/c/v daily bars (split-adjusted), rs = the app's RS rating (rs_rating, 1-99) per bar, peer_med_rs = the
median RS of the other members of the stock's Finviz industry per bar (NaN if fewer than 3 peers), spy_close optional
(for the RS-line flag, info only).
Returns a dict for the LAST bar: in_pullback (bool), and when True: depth, days_since_break, peak, dd_from_peak_pct,
the four green flags at the break (G1-G4) and their count, the LH inputs and the LH score (-2..+3), plus info-only
confirmations (R1 failed 50-day retest, R2 10 straight closes under the 50SMA, R3 7%+ week on 2x volume, P2 close >
21EMA, P3 RS line at a 252-session high since the break, P4 close within 5% of the peak).

Self-check: python3 -I score_rules.py   (reproduces the score on 20 sampled state rows from states_15.parquet)

Repo copy (2026-12-24): scripts/leader_greens/score/ holds this study's three scripts as run; their paths point at the
study's folder (/mnt/project-files/leader-greens/next/score) like the other leader-greens scripts. Outputs kept in the
repo: knowledge/leader_greens/lh_score_card_table.json, lh_score_regimes.csv and score/ (REPORT, summary, calibration,
robustness). The app's nightly port is scripts/leader_health.py (lh_score; parity: tests/test_leader_health.py).
Rerun (the whole score study, ~15 min, from /mnt/project-files/leader-greens/next/score/ with the study's panel and
opt1 events): python3 -I build_states.py && python3 -I analyze_score.py && python3 -I score_rules.py
"""
from __future__ import annotations

import numpy as np

RS_LEADER = 90
LIQ_DV, LIQ_PX = 20e6, 5.0
WITHIN = 126          # break must come within 126 sessions of the qualifying high; the card shows 126 sessions after it
LH_POINTS = {"lh_200_far": +1, "lh_peers": +1, "lh_above50": +1, "lh_below200": -1, "lh_rs_weak": -1}


def _sma(x, n):
    out = np.full(len(x), np.nan)
    if len(x) >= n:
        cs = np.cumsum(np.insert(np.nan_to_num(x, nan=0.0), 0, 0.0))
        cnt = np.cumsum(np.insert(np.isfinite(x).astype(float), 0, 0.0))
        s = cs[n:] - cs[:-n]
        k = cnt[n:] - cnt[:-n]
        out[n - 1:] = np.where(k == n, s / n, np.nan)
    return out


def _ema(x, n):
    a = 2 / (n + 1)
    out = np.full(len(x), np.nan)
    m, cnt = np.nan, 0
    for i, xi in enumerate(x):
        if not np.isfinite(xi):
            out[i] = m if cnt >= n else np.nan
            continue
        m = xi if not np.isfinite(m) else a * xi + (1 - a) * m
        cnt += 1
        out[i] = m if cnt >= n else np.nan
    return out


def _rolling_max(x, n, minp):
    out = np.full(len(x), np.nan)
    for i in range(len(x)):
        w = x[max(0, i - n + 1): i + 1]
        w = w[np.isfinite(w)]
        if len(w) >= minp:
            out[i] = w.max()
    return out


def find_last_break(c, v, rs, depth=0.15):
    """Same event rule as build_opt1.find_events, run causally. Returns (t_break, peak, peak_i) of the latest break or None."""
    dv50 = _sma(c * np.nan_to_num(v), 50)
    liq = (dv50 >= LIQ_DV) & (c >= LIQ_PX)
    hi = _rolling_max(c, 252, 200)
    qi, pk, pki, fired, last = -1, np.nan, -1, True, None
    for t in range(len(c)):
        ct = c[t]
        if not np.isfinite(ct):
            continue
        if liq[t] and rs[t] >= RS_LEADER and np.isfinite(hi[t]) and ct >= hi[t]:
            qi, fired = t, False
            if not (np.isfinite(pk) and pk > ct and pki > qi - WITHIN):
                pk, pki = ct, t
        if qi < 0:
            continue
        if np.isfinite(pk) and ct > pk:
            pk, pki = ct, t
        if not fired and t - qi <= WITHIN and ct <= pk * (1 - depth) and liq[t]:
            last = (t, pk, pki)
            fired = True
    return last


def leader_health(o, h, l, c, v, rs, peer_med_rs, spy_close=None, depth=0.15):
    o, h, l, c, v, rs, pm = (np.asarray(x, float) for x in (o, h, l, c, v, rs, peer_med_rs))
    n = len(c)
    d = n - 1
    ev = find_last_break(c, v, rs, depth)
    if ev is None:
        return dict(in_pullback=False)
    t, pk, pki = ev
    if d - t > WITHIN or np.any(c[t + 1:d + 1] > pk):
        return dict(in_pullback=False, last_break_index=int(t))
    s50, s200, e21 = _sma(c, 50), _sma(c, 200), _ema(c, 21)
    v50 = _sma(np.nan_to_num(v), 50)  # note: the study's 50-day volume average allows 20 bars at the start (min_periods 20)
    # green flags at the break (quant-2 red flags flipped)
    ret126_t = (c[t] / c[t - 126] - 1) * 100 if t >= 126 else np.nan
    G = dict(G1=bool(c[t] / s200[t] - 1 > 0.10), G2=bool(ret126_t >= 30), G3=bool(v[t] / v50[t] < 2),
             G4=bool(np.isfinite(pm[t]) and pm[t] >= 75))
    # LH inputs at the last bar
    d200 = (c[d] / s200[d] - 1) * 100
    inp = dict(lh_200_far=bool(d200 >= 10), lh_peers=bool(np.isfinite(pm[d]) and pm[d] >= 75),
               lh_above50=bool(c[d] > s50[d]), lh_below200=bool(d200 < 0), lh_rs_weak=bool(rs[d] < 80))
    score = int(sum(LH_POINTS[k] for k, on in inp.items() if on))
    # info-only confirmations (sticky since the peak / since the break)
    under = streak = 0
    r1 = r2 = r3 = False
    for k in range(pki + 1, d + 1):
        below = c[k] < s50[k]
        under += below
        streak = streak + 1 if below else 0
        r1 |= bool(under >= 5 and h[k] >= 0.99 * s50[k] and below)
        r2 |= streak >= 10
        r3 |= bool(k >= 5 and c[k] <= 0.93 * c[k - 5] and np.nanmean(v[k - 4:k + 1]) >= 2 * v50[k - 5])
    p3 = False
    if spy_close is not None:
        rsl = c / np.asarray(spy_close, float)
        hi = _rolling_max(rsl, 252, 200)
        p3 = bool(np.any(rsl[t:d + 1] >= hi[t:d + 1]))
    return dict(in_pullback=True, depth=depth, break_index=int(t), days_since_break=int(d - t), peak=float(pk),
                dd_from_peak_pct=float((c[d] / pk - 1) * 100), green_flags_at_break=G, greens4=int(sum(G.values())),
                inputs=inp, score=score,
                info=dict(R1_failed_50_retest=r1, R2_ten_closes_under_50=r2, R3_7pct_week_2x_vol=r3,
                          P2_close_above_21ema=bool(c[d] > e21[d]), P3_rs_line_high_since_break=p3,
                          P4_within_5pct_of_peak=bool(c[d] >= 0.95 * pk)))


def _selfcheck(n_rows=20, seed=7):
    import sys
    sys.path.insert(0, "/mnt/project-files/leader-greens/code")
    import pandas as pd
    import lg_core as g
    S = pd.read_parquet("/mnt/project-files/leader-greens/next/score/states_15.parquet")
    D = g.base(g.load())
    C, O, H, L, V, RS = (D[k].to_numpy(float) for k in ("C", "O", "H", "L", "V", "RS"))
    spy = D["spy"].to_numpy(float)
    _, t2i = g.industries()
    cols = list(D["C"].columns)
    groups = {}
    for j, tk in enumerate(cols):
        if tk in t2i:
            groups.setdefault(t2i[tk], []).append(j)
    S["LH_ref"] = ((S.d_s200_pct >= 10).astype(int) + (S.peer_med_rs.fillna(0) >= 75).astype(int) + (S.d_s50_atr > 0).astype(int)
                   - (S.d_s200_pct < 0).astype(int) - (S.rs < 80).astype(int))  # same as analyze_score.add_score
    pick = pd.concat([S[S.day == 0].sample(5, random_state=seed), S[S.day > 0].sample(n_rows - 5, random_state=seed)])
    ok = 0
    for r in pick.itertuples():
        j, dd = int(r.j), int(r.d)
        peers = [p for p in groups.get(t2i.get(cols[j]), []) if p != j]
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            pm = np.array([np.nanmedian(RS[k, peers]) if len(peers) >= 3 else np.nan for k in range(dd + 1)])
        out = leader_health(O[:dd + 1, j], H[:dd + 1, j], L[:dd + 1, j], C[:dd + 1, j], V[:dd + 1, j], RS[:dd + 1, j], pm,
                            spy_close=spy[:dd + 1])
        want = int(r.LH_ref)
        good = out.get("in_pullback") and out["score"] == want and out["greens4"] == int(r.greens4) and out["days_since_break"] == r.day
        ok += bool(good)
        print(cols[j], str(r.date)[:10], "day", r.day, "LH want", want, "got", out.get("score"), "greens4", int(r.greens4),
              out.get("greens4"), "OK" if good else "MISMATCH")
    print(f"{ok}/{len(pick)} reproduced")
    return ok == len(pick)


if __name__ == "__main__":
    import sys
    sys.exit(0 if _selfcheck() else 1)
