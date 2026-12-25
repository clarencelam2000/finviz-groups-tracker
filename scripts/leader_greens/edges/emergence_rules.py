"""emergence_rules.py — LIVE early-emergence score (next/edges, 2026-12-24). Thresholds OURS, frozen in emergence_model.json
(fit on all labelled rows 2018-2025 by edge1_emergence.py; walk-forward results in REPORT.md).

For each radar name the nightly job already has: ~2 years of daily closes and volume, the app's RS rating history, SPY
closes, and today's RS of its Finviz industry peers. One point for each of six inputs that passes its cut:
  1 RS rating >= 70                                  (strong but not yet a leader)
  2 vol63 >= 2.49   63-session stdev of daily log returns, %   (a volatile name: the kind that can double)
  3 off_low252 >= 60.9   close % above its 252-session closing low   (already well off the lows)
  4 rsl_dd252 <= -19.7   RS line (close / SPY) % below its 252-session high   (the RS line is still far from its high:
                         the name came from far down; this is the "early" part)
  5 rs_rise63 >= 36   RS minus its lowest RS of the last 63 sessions   (RS is climbing fast)
  6 peers_rs90 >= 3   industry peers (today's Finviz members, self excluded) with RS >= 90   (its group is already leading)
Universe gate (as the study): liquid (50-day avg $ volume >= $20M, close >= $5), RS 40-89, and RS < 90 on each of the
last 63 sessions (fresh, not a returning ex-leader). FLAG = 5 or 6 points ("early-emergence list"); 4 points = "watch".

`signal(C, V, RS, spy_c, peer_rs_today)` -> dict for the LAST bar (1-D numpy arrays, oldest first; the RS array may be
NaN where the app has no history). `logit_prob(inputs)` gives the frozen logistic's probability (same six inputs) for a
finer sort inside the list.
Self-check: python3 -I emergence_rules.py   (recomputes the six inputs at 300 random sample rows of the study and compares
with opt2/events.parquet; then the points against the study's points)
"""

# Repo copy (2026-12-24, LEADER-EDGES): paths go through LG_ROOT (default /mnt/project-files/leader-greens, the study's
# folder); the repo's scripts/leader_greens (lg_core.py) and this folder are on sys.path, so the scripts run from a checkout
# once LG_ROOT holds the panel (panel/*.parquet) and the opt2 / opt3 / opt4 outputs. Outputs go to $LG_ROOT/next/edges.
import os as _os, sys as _sys  # noqa: E401,E402
LG_ROOT = _os.environ.get("LG_ROOT", "/mnt/project-files/leader-greens")
_sys.path[:0] = [_os.path.dirname(_os.path.abspath(__file__)), _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), ".."),
                 LG_ROOT + "/code"]

import json
from pathlib import Path
import numpy as np

_MJ = Path(__file__).with_name("emergence_model.json")
if not _MJ.exists():  # repo copy: the frozen model lives in knowledge/leader_greens/edges/
    _MJ = Path(__file__).resolve().parents[3] / "knowledge" / "leader_greens" / "edges" / "emergence_model.json"
MODEL = json.load(open(_MJ))
CUTS = {k: v["cut"] for k, v in MODEL["points"].items()}
DIRS = {k: v["dir"] for k, v in MODEL["points"].items()}
FLAG_POINTS = MODEL["flag_points"]


def _roll_max(x, n, minp):
    v = x[-n:]
    v = v[np.isfinite(v)]
    return v.max() if len(v) >= minp else np.nan


def inputs(C, V, RS, spy_c, peer_rs_today):
    C = np.asarray(C, float); RS = np.asarray(RS, float); S = np.asarray(spy_c, float)
    lr = np.diff(np.log(C[-64:]))
    vol63 = np.std(lr, ddof=1) * 100 if np.isfinite(lr).all() and len(lr) == 63 else np.nan
    lo = C[-252:]; lo = lo[np.isfinite(lo)]
    off_low = (C[-1] / lo.min() - 1) * 100 if len(lo) >= 200 else np.nan
    rl = C / S
    rlmax = _roll_max(rl, 252, 126)
    rsl_dd = (rl[-1] / rlmax - 1) * 100
    r63 = RS[-63:]; r63 = r63[np.isfinite(r63)]
    rs_rise = RS[-1] - r63.min() if len(r63) >= 10 else np.nan
    peers = np.asarray(peer_rs_today, float)
    return dict(rs=RS[-1], vol63=vol63, off_low252=off_low, rsl_dd252=rsl_dd, rs_rise63=rs_rise,
                peers_rs90=float(np.nansum(peers >= 90)) if len(peers) >= 3 else 0.0)


def points(x):
    p = 0
    for k, cut in CUTS.items():
        v = x[k]
        if np.isfinite(v) and ((v >= cut) if DIRS[k] > 0 else (v <= cut)):
            p += 1
    return p


def logit_prob(x):
    L = MODEL["logit"]
    tr = dict(rs=x["rs"] / 100, vol63=np.log(np.clip(x["vol63"], 0.3, 30)), off_low252=np.log1p(np.clip(x["off_low252"], 0, 500) / 100),
              rsl_dd252=np.clip(x["rsl_dd252"], -90, 0) / 100, rs_rise63=np.clip(x["rs_rise63"], 0, 99) / 100,
              peers_rs90=np.log1p(np.clip(x["peers_rs90"], 0, 50)))
    z = L["intercept"] + sum(L["coef"][k] * ((tr[k] - L["mean"][k]) / L["sd"][k]) for k in tr if np.isfinite(tr[k]))
    return float(1 / (1 + np.exp(-z)))


def eligible(C, V, RS):
    C = np.asarray(C, float); V = np.asarray(V, float); RS = np.asarray(RS, float)
    dv50 = np.nanmean((C * V)[-50:]) if len(C) >= 50 else np.nan
    r = RS[-63:]
    return bool(dv50 >= 20e6 and C[-1] >= 5 and 40 <= RS[-1] <= 89 and np.all(np.nan_to_num(r, nan=0) < 90))


def signal(C, V, RS, spy_c, peer_rs_today):
    x = inputs(C, V, RS, spy_c, peer_rs_today)
    p = points(x)
    ok = eligible(C, V, RS)
    return dict(eligible=ok, points=p, flag=ok and p >= FLAG_POINTS, watch=ok and p == FLAG_POINTS - 1, prob=logit_prob(x), **x)


def _selfcheck(n=300):
    import sys
    import pandas as pd
    sys.path.insert(0, LG_ROOT + "/next/edges")
    import common as c
    import lg_core as g
    D = c.load_D()
    ev = pd.read_parquet(LG_ROOT + "/opt2/events.parquet",
                         columns=["t", "j", "ticker", "rs", "vol63", "pct_from_lo252", "rsl_dd252", "em_rs_rise_from_min63", "g_peer_n_rs90"])
    _, t2i = g.industries()
    names = list(D["C"].columns)
    groups = {}
    for jj, tk in enumerate(names):
        if tk in t2i:
            groups.setdefault(t2i[tk], []).append(jj)
    Cn, Vn, RSn, Sn = D["C"].to_numpy(float), D["V"].to_numpy(float), D["RS"].to_numpy(float), D["spy"].to_numpy(float)
    rng = np.random.default_rng(1)  # noqa: F841  (study code kept as run)
    pick = ev.sample(n, random_state=1)
    bad = {k: 0 for k in ("rs", "vol63", "off_low252", "rsl_dd252", "rs_rise63", "peers_rs90", "points", "eligible")}
    for _, r in pick.iterrows():
        t, j = int(r.t), int(r.j)
        sl = slice(max(0, t - 503), t + 1)
        peers = [p for p in groups.get(t2i.get(names[j], "?"), []) if p != j]
        s = signal(Cn[sl, j], Vn[sl, j], RSn[sl, j], Sn[sl], RSn[t, peers] if peers else [])
        ref = dict(rs=r.rs, vol63=r.vol63, off_low252=r.pct_from_lo252, rsl_dd252=r.rsl_dd252, rs_rise63=r.em_rs_rise_from_min63,
                   peers_rs90=0.0 if not np.isfinite(r.g_peer_n_rs90) else r.g_peer_n_rs90)
        for k, v in ref.items():
            if not (np.isclose(s[k], v, rtol=1e-3, atol=1e-2) or (not np.isfinite(v) and not np.isfinite(s[k]))):
                bad[k] += 1
        refp = points(ref)
        bad["points"] += int(refp != s["points"])
        bad["eligible"] += int(not s["eligible"])
    print(f"self-check on {n} study rows (mismatches per input; eligible should be 0):", bad)
    return bad


if __name__ == "__main__":
    _selfcheck()
