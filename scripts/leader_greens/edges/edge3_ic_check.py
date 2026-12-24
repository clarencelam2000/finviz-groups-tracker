"""edge3_ic_check.py — reconcile the group-level IC with option 3 (+0.115 @63): industries vs industries+themes, start
2017 vs 2018, every 5th session. Ours. Rerun: python3 -I edge3_ic_check.py (~20 s)."""

# Repo copy (2026-12-24, LEADER-EDGES): paths go through LG_ROOT (default /mnt/project-files/leader-greens, the study's
# folder); the repo's scripts/leader_greens (lg_core.py) and this folder are on sys.path, so the scripts run from a checkout
# once LG_ROOT holds the panel (panel/*.parquet) and the opt2 / opt3 / opt4 outputs. Outputs go to $LG_ROOT/next/edges.
import os as _os, sys as _sys  # noqa: E401,E402
LG_ROOT = _os.environ.get("LG_ROOT", "/mnt/project-files/leader-greens")
_sys.path[:0] = [_os.path.dirname(_os.path.abspath(__file__)), _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), ".."),
                 LG_ROOT + "/code"]

import numpy as np, pandas as pd, json
gi = pd.read_parquet(LG_ROOT + "/opt3/gidx.parquet"); gi.index = pd.to_datetime(gi.index)
s200 = gi.rolling(200, min_periods=200).mean(); sl = (s200 / s200.shift(21) - 1) * 100
out = {}
for h in (63, 126):
    f = gi.shift(-h) / gi - 1; xs = f.sub(f.median(axis=1), axis=0)
    for name, cols in (("industries", [c for c in gi if c.startswith("I:")]), ("themes", [c for c in gi if c.startswith("T:")]), ("all", list(gi))):
        f2 = gi[cols].shift(-h) / gi[cols] - 1; xs2 = f2.sub(f2.median(axis=1), axis=0)
        for start in ("2017-06-01", "2018-01-01"):
            ics = []
            for i, d in enumerate(gi.index):
                if d < pd.Timestamp(start) or i % 5: continue
                a = sl.loc[d, cols]; b = xs2.loc[d]; m = a.notna() & b.notna()
                if m.sum() > 15: ics.append(a[m].rank().corr(b[m].rank()))
            ics = np.array(ics)
            out[f"{name}_{start[:4]}_h{h}"] = dict(ic=round(np.nanmean(ics), 4), n_dates=int(np.isfinite(ics).sum()), pos=round(np.nanmean(ics > 0), 2))
print(json.dumps(out, indent=1)); json.dump(out, open(LG_ROOT + "/next/edges/edge3_ic_check.json", "w"), indent=1)
