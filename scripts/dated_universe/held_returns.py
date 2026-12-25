"""held_returns.py — what each group's members of that evening went on to make over the next 63 and 126 sessions, held: the median name (DATED-UNIVERSE-RERUN; ours).
The studies' group index compounds the median daily move, which drifts down for good in jumpy groups and reads as a trend that lasts. edge3_themes.py and edge3_ic_check.py
(copied by build_leader_root.py) read this file instead. Rerun: python3 held_returns.py DST    after edge3_groups.py; writes DST/next/edges/held_<sessions>.parquet"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def median_held(C, U, members, h, least=5):
    """PURE. C = closes, U = on the list that evening (sessions x names), members = columns of one group. nan with fewer than `least` names."""
    f = np.full((len(C), len(members)), np.nan)
    with np.errstate(divide="ignore", invalid="ignore"):
        f[:-h] = C[h:, members] / C[:-h, members] - 1
    f[~U[:, members]] = np.nan
    out, ok = np.full(len(C), np.nan), np.isfinite(f).sum(1) >= least
    out[ok] = np.nanmedian(f[ok], 1)
    return out


def main(dst):
    dst = Path(dst)
    sys.path[:0] = [str(dst / "opt3"), str(dst / "code")]
    import build_groups
    C = pd.read_parquet(dst / "panel" / "c.parquet")
    C.index = pd.to_datetime(C.index)
    U = pd.read_parquet(dst / "panel" / "uni.parquet").reindex(columns=C.columns).to_numpy(bool)
    col, gi = {t: j for j, t in enumerate(C.columns)}, pd.read_parquet(dst / "opt3" / "gidx.parquet")
    G = {k: v for k, v in build_groups.groups(C.columns).items() if k in gi.columns}
    for h in (63, 126):
        X = pd.DataFrame({k: median_held(C.to_numpy(float), U, [col[t] for t in v], h) for k, v in G.items()}, index=C.index)
        X.reindex(index=pd.to_datetime(gi.index), columns=gi.columns).to_parquet(dst / "next" / "edges" / f"held_{h}.parquet")


if __name__ == "__main__":
    main(sys.argv[1])
