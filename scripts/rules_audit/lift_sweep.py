# ruff: noqa  (research script; knowledge/investigations/dated-rereads-2027-01.md § Lift sweep)
"""lift_sweep.py — the same-group winner lift across market-cap and dollar-volume floors (owner's ask 2027-01-02, ours in method).

Owner (2027-01-02): "For the lift, worth a quick check at stocks above 10B and or above 500mil dollar volume? Various dollar volumes?"
Trades: the dated $1B+ app-list trades from dated_rereads.py (50-day exit), then kept only where the name's market cap and
50-day average dollar volume at the PRIOR close clear the floor. The same-group lift is read_b's method (60-day SPY residuals,
average linkage cut 0.5, won = 2R+, lost = -0.9R or worse), among the trades that clear the floor that day. A day needs 4+ such
trades (the audit's rule). Counts per bucket go with each lift: days, same-group pairs with a winner, and hits among them.
Rerun:  EL=/tmp/el PF=/mnt/project-files python3 -I scripts/rules_audit/lift_sweep.py   -> knowledge/rules_audit/lift_sweep.json
"""
import os, json, runpy, numpy as np, pandas as pd
from pathlib import Path
g = runpy.run_path(str(Path(__file__).with_name("dated_rereads.py")), run_name="lib")
REPO = g["REPO"]
D = g["trades"](1e9); mcap, dv = g["mcap"], g["dv"]
D["mcap"] = mcap[D.e - 1, D.j]; D["dv"] = dv[D.e - 1, D.j]
cells = [("mcap", f) for f in (1e9, 5e9, 10e9, 25e9, 50e9)] + [("dv", f) for f in (20e6, 50e6, 100e6, 250e6, 500e6, 1e9)] + [("both", (10e9, 500e6)), ("both", (10e9, 250e6)), ("both", (5e9, 100e6))]
out = {}
for kind, f in cells:
    if kind == "mcap": X = D[D.mcap >= f]; key = f"mcap>={f/1e9:g}B"
    elif kind == "dv": X = D[D.dv >= f]; key = f"dv>={f/1e6:g}M"
    else: X = D[(D.mcap >= f[0]) & (D.dv >= f[1])]; key = f"mcap>={f[0]/1e9:g}B & dv>={f[1]/1e6:g}M"
    r = {"trades": int(len(X)), "won_2R_share": round(float((X.R >= 2).mean()), 4), "mean_R": round(float(X.R.mean()), 4)}
    for mn in (4,):
        try:
            b = g["read_b"](X)
            for evn in ("won", "lost"):
                x = b[evn]; r[f"{evn}_min{mn}"] = {k: x[k] for k in ("dates", "pairs_same", "hits_same", "pairs_diff", "lift", "range95", "halves", "p_same", "p_diff")} | {"years_above_1": sum(1 for v in x["by_year"].values() if v > 1), "years": len(x["by_year"])}
        except Exception as ex:
            r[f"min{mn}"] = f"too few: {type(ex).__name__}"
    out[key] = r; print(key, json.dumps(r, default=str)[:400], flush=True)
(REPO / "knowledge/rules_audit/lift_sweep.json").write_text(json.dumps(out, indent=1, default=str))
