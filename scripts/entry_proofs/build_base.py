"""build_base.py (step 1): the leader-greens daily panel -> W/base.npz (sessions x names: O H L C V, ATR 14, averages, RS, liquid flag).
Reuses scripts/leader_greens/lg_core.py, so every series is that study's.
"""
import sys
import numpy as np, pandas as pd
from pathlib import Path
from paths import W, LG, REPO
sys.path[:0]=[str(REPO/"scripts"/"leader_greens"),str(REPO/"scripts")]
import pq
pd.read_parquet = lambda p, **k: pq.read(str(p))   # no pyarrow needed
import lg_core as g  # noqa: E402
g.PANEL=Path(LG)/"panel"
D=g.base(g.load())
np.savez(W/"base.npz", dates=D["C"].index.values.astype("datetime64[D]"), tick=np.array(D["C"].columns,dtype="U12"),
  **{k:D[k].to_numpy(float).astype(np.float64) for k in ("O","H","L","C","V","A","s20","s50","s200","e9","e21","DV50","hi252")},
  RS=D["RS"].to_numpy(float), liq=D["liq"].to_numpy(bool))
print(D["C"].shape, D["C"].index[[0,-1]], np.nanmax(D["RS"].to_numpy(float)))
