"""defs_cap_table.py — every number of one cut from the EARLY-DEFS tables, as one flat file (EARLY-DEFS, 2026-12-28).

Default cut "cap floor $10B" (the owner asked to see all of it). No panel needed: reads the saved cuts/periods tables.
"flag / all" = the flags' figure / every qualifying stock passing the same cut on the same dates (a yardstick for the period).
Rerun: python3 scripts/early_leaders_hold/defs_cap_table.py  -> knowledge/early_leaders_defs/cap10b_all.csv
Check figure: 5 or 6, period all, metric up, 18m = "56 / 69".
"""
import sys
from pathlib import Path

import pandas as pd

OUT = Path(__file__).resolve().parents[2] / "knowledge" / "early_leaders_defs"
HORIZONS = {0: "no_horizon", 126: "6m", 252: "12m", 378: "18m", 504: "24m"}


def cell(metric, value, base):
    """'flag / all' as text; returns are signed percentages, everything else a rounded number."""
    if pd.isna(value):
        return "-"
    if metric in ("ret", "win_ret", "loss_ret"):
        return f"{value:+.0f}% / {base:+.0f}%"
    return f"{value:.0f} / {base:.0f}"


def main(cut="cap floor $10B", name="cap10b_all.csv"):
    A = pd.concat([pd.read_csv(OUT / "cuts.csv.gz"), pd.read_csv(OUT / "periods.csv.gz")])
    A = A[(A.cut == cut) & (A["count"] == "first flag")].copy()
    A["c"] = [cell(m, v, b) for m, v, b in zip(A.metric, A.value, A.same_date_all)]
    keys = ["list", "period", "metric"]
    out = A.pivot_table(index=keys, columns="h", values="c", aggfunc="first").fillna("")
    n = A.pivot_table(index=keys, columns="h", values="n", aggfunc="first")
    out.columns = [f"{HORIZONS[h]} (flag / all in the cut)" for h in out.columns]
    for h in n.columns:
        out[f"n {HORIZONS[h]}"] = n[h]
    out.reset_index().to_csv(OUT / name, index=False)


if __name__ == "__main__":
    main(*sys.argv[1:])
