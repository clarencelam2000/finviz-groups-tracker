"""group_slope_rules.py — LIVE group trend rank (next/edges, 2026-12-24). Definitions OURS.

  group index  idx = 100 x compounded MEDIAN daily return of the group's members (the app's basket index; members =
               today's Finviz industry (or theme) list, >= 5 members with bars)
  slope21      = % change of the 200-day SMA of idx over the last 21 sessions
  rank         = percentile of slope21 across all groups of the same kind (industries with industries, themes with themes)
  zone         = "top" (rank >= 0.9), "strong" (0.7-0.9), "middle", "weak" (< 0.2)
  takes_off    = rank >= 0.9 today and a computed rank < 0.9 on each of the previous 63 sessions (a session with no rank
               is not "outside"; 2026-12-25 review fix, see edge3_groups.takeoff)
`group_index(close_matrix)`, `slope21(idx)`, `rank_groups(slopes)`, `takes_off(rank_history)` work on numpy arrays
(sessions x members / sessions x groups). Needs >= 221 sessions of member closes (200 SMA + 21).
Self-check: python3 -I group_slope_rules.py  (rebuilds 10 industry indices from the panel and compares with
opt3/gidx.parquet; compares the slope ranks with edge3's).
"""

# Repo copy (2026-12-24, LEADER-EDGES): paths go through LG_ROOT (default /mnt/project-files/leader-greens, the study's
# folder); the repo's scripts/leader_greens (lg_core.py) and this folder are on sys.path, so the scripts run from a checkout
# once LG_ROOT holds the panel (panel/*.parquet) and the opt2 / opt3 / opt4 outputs. Outputs go to $LG_ROOT/next/edges.
import os as _os, sys as _sys  # noqa: E401,E402
LG_ROOT = _os.environ.get("LG_ROOT", "/mnt/project-files/leader-greens")
_sys.path[:0] = [_os.path.dirname(_os.path.abspath(__file__)), _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), ".."),
                 LG_ROOT + "/code"]

import numpy as np

N_SLOPE = 21
TOP, STRONG, WEAK = 0.9, 0.7, 0.2


def group_index(close):
    """close: sessions x members (NaN where no bar). Median member daily return, compounded (first valid day = 100)."""
    close = np.asarray(close, float)
    r = close[1:] / close[:-1] - 1
    with np.errstate(all="ignore"):
        import warnings
        warnings.simplefilter("ignore")
        med = np.nanmedian(r, axis=1)
    med = np.concatenate([[np.nan], med])
    idx = np.nancumprod(1 + np.nan_to_num(med, nan=0.0)) * 100
    idx[np.cumsum(np.isfinite(med)) == 0] = np.nan
    return idx


def slope21(idx, n=N_SLOPE):
    idx = np.asarray(idx, float)
    if len(idx) < 200 + n:
        return np.nan
    s_now = np.mean(idx[-200:]); s_then = np.mean(idx[-200 - n:-n])
    return (s_now / s_then - 1) * 100


def rank_groups(slopes):
    """slopes: 1-D array, one per group -> percentile rank (pandas 'pct' style: rank / count; NaN kept)."""
    s = np.asarray(slopes, float)
    ok = np.isfinite(s)
    out = np.full(len(s), np.nan)
    from scipy.stats import rankdata
    out[ok] = rankdata(s[ok], method="average") / ok.sum()
    return out


def zone(rank):
    if not np.isfinite(rank):
        return None
    return "top" if rank >= TOP else "strong" if rank >= STRONG else "weak" if rank < WEAK else "middle"


def takes_off(rank_history):
    """rank_history: last 64 ranks of one group (oldest first). Every one of the previous 63 must be a computed rank."""
    r = np.asarray(rank_history, float)
    prev = r[-64:-1]
    return bool(len(r) >= 64 and r[-1] >= TOP and np.all(np.isfinite(prev)) and np.all(prev < TOP))


def _selfcheck():
    import json, sys
    import pandas as pd
    sys.path.insert(0, LG_ROOT + "/next/edges")
    import common as c
    gi = pd.read_parquet(LG_ROOT + "/opt3/gidx.parquet")
    gi.index = pd.to_datetime(gi.index)
    D = c.load_D()
    C = D["C"]
    ind = json.load(open(LG_ROOT + "/panel/industry_members.json"))["industries"]
    names = [k for k in gi.columns if k.startswith("I:")][:10]
    worst = 0.0
    for gname in names:
        mem = [t for t in dict.fromkeys(ind[gname[2:]]) if t in C.columns and t not in ("SPY", "QQQ")]
        # option 3 counts a member only on sessions it is 'has' (has a bar); our C is ffilled up to 5 days, close enough
        idx = group_index(C[mem].to_numpy(float))
        ref = gi[gname].reindex(C.index).to_numpy(float)
        ok = np.isfinite(ref) & np.isfinite(idx)
        rel = np.abs(np.log(idx[ok][-500:] / idx[ok][-500]) - np.log(ref[ok][-500:] / ref[ok][-500]))
        worst = max(worst, float(np.nanmax(rel)))
    print(f"index rebuild vs opt3 gidx, 10 industries, last 500 sessions: max |log ratio drift| {worst:.4f}")
    # slope + rank on the last panel day vs pandas version
    idx = gi[[k for k in gi.columns if k.startswith("I:")]]
    s_live = np.array([slope21(idx[k].dropna().to_numpy()) for k in idx.columns])
    s200 = idx.rolling(200, min_periods=200).mean()
    s_ref = ((s200 / s200.shift(21) - 1) * 100).iloc[-1].to_numpy()
    print("slope21 last day max abs diff:", float(np.nanmax(np.abs(s_live - s_ref))))
    r = rank_groups(s_live)
    r_ref = pd.Series(s_ref).rank(pct=True).to_numpy()
    print("rank max abs diff:", float(np.nanmax(np.abs(r - r_ref))))


if __name__ == "__main__":
    _selfcheck()
