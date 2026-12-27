"""at_the_close.py — the leader-pullback entry with nothing known late (DATED-UNIVERSE-RERUN; ours).
The study fills a dip under the prior day's low as it trades back up to it, with the stop under that whole day's low. On daily bars that low is only known at the close, which
flatters tight stops (the hourly review took 15-30% off). Here the same trades are bought at that day's close instead, only when it closed back over the prior low: same stop, same
exit, 0.02 ATR a side. Both effects at once: companies as they were, and a fill a person could have had.
Rerun: python3 scripts/dated_universe/at_the_close.py DST    after run_leaders.sh; writes knowledge/dated_universe/at_the_close.json"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SLIP = .02


def bought_at_close(r, entry, stop, atr, close):
    """PURE. R of the study's trade bought at the close (nan = it closed under the prior low, so nothing was bought). r = the study's R after its own costs."""
    cost = 2 * SLIP * atr
    px = entry + cost + r * (entry - stop + cost)       # the exit's price
    return np.where(close > entry, (px - close - cost) / (close - stop + cost), np.nan)


def lines(X, by, keep):
    """PURE. {group: [study's R, trades, R at the close, trades]}."""
    f = lambda g: [round(float(g.R.mean()), 2), len(g), round(float(g.rc.mean()), 2), int(g.rc.notna().sum())]  # noqa: E731
    return {**{str(k): f(g) for k, g in X.groupby(by) if k in keep}, "all": f(X)}


def main(dst):
    dst = Path(dst)
    sys.path[:0] = [str(dst / "next" / "score"), str(dst / "code")]
    import analyze_score as a
    import lg_core as g
    D = g.base(g.load())
    L, C, A = (D[k].to_numpy(float) for k in ("L", "C", "A"))
    out = {}
    S = pd.read_parquet(dst / "next" / "score" / "states_15.parquet")
    S["LH"] = a.add_score(S)
    X = S[S.Rn_s50.notna()].copy()
    k, j = X.d.to_numpy(int) + 1, X.j.to_numpy(int)
    X["R"], X["rc"] = X.Rn_s50, bought_at_close(X.Rn_s50.to_numpy(float), L[k - 1, j], L[k, j] - .1 * A[k, j], A[k, j], C[k, j])
    out["score"] = lines(X, "LH", range(-2, 4))
    E = pd.read_parquet(dst / "next" / "score" / "trades_e5_15.parquet")
    k, j = E.k.to_numpy(int), E.j.to_numpy(int)
    E["R"], E["rc"] = E.R_s50, bought_at_close(E.R_s50.to_numpy(float), L[k - 1, j], L[k, j] - .1 * A[k, j], A[k, j], C[k, j])
    G = S[S.day == 0].drop_duplicates("ev").set_index("ev").greens4
    E["g"] = E.ev.map(G)
    out["greens"] = lines(E, "g", range(5))
    (ROOT / "knowledge" / "dated_universe" / "at_the_close.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
