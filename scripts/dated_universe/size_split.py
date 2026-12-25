"""size_split.py — rested legs by what the company was worth that evening (RESTED-UNDER-1B lead; ours).
Rerun: python3 scripts/dated_universe/size_split.py OUT dated|liquid ...   reads OUT/rest_<arm>/rl_trades.pkl (run_script.py ARM pub analyze_rested_leg_outcomes.py) and the
wide panel in $EL. Prints R and trades per size band for all rested legs and for quiet ones with QQQ over its 200-day; "no3" = without the 3 best trades."""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

BANDS = [0, .3, 1, 2, 10, 1e5]      # $B


def bands(d, col="r_s50"):
    """PURE. {band: [mean R, trades, mean R without the 3 best]} by d.mc ($B)."""
    out = {}
    for k, g in d.groupby(pd.cut(d.mc, BANDS), observed=True)[col]:
        out[str(k)] = [round(float(g.mean()), 2), len(g), round(float(np.sort(g)[:-3].mean()), 2) if len(g) > 3 else None]
    return out


def main(out, arms):
    el = Path(os.environ.get("EL", "/tmp/el"))
    m = pd.read_pickle(el / "wide_meta.pkl")
    at, dates = {s: i for i, s in enumerate(m["names"])}, pd.DatetimeIndex(m["dates"])
    C, S = (np.load(el / f"wide_{k}.npy", mmap_mode="r") for k in ("C", "SHR"))
    for arm in arms:
        T = pd.read_pickle(Path(out) / f"rest_{arm}" / "rl_trades.pkl")
        L = T[(T.rank_rs <= 20) & T.r_s50.notna()].copy()
        L["mc"] = [C[i, at[s]] * S[i, at[s]] / 1e9 for i, s in zip(dates.get_indexer(L.date), L.sym)]
        print(arm, "all", bands(L))
        print(arm, "quiet, QQQ up", bands(L[(L.vdu_add <= .8) & (L.qqq_s200 >= 1)]))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
