"""Depth-matched check: does each after-the-top signal beat plain distance from the peak at the same depth?
Usage: python3 -I timeline_depth.py <results dir>   (reads <results dir>/../data/episodes.csv)

Copied unchanged into the repo 2026-12-24 (FINDINGS-AUDIT) from the quant-2 channel's leader-tops/code/.
Known limit (ours, FINDINGS-AUDIT): the 441 / 975 weights below are the original run's final / pullback counts, typed in.
A rerun on different data must change them to the counts timeline.py prints. Study doc: knowledge/leader-tops-2026-12.md."""
import sys, os, numpy as np, pandas as pd
R = sys.argv[1]
T = pd.read_csv(os.path.join(R, "timeline_events.csv"), parse_dates=["peak_date"])
S = pd.read_csv(os.path.join(R, "timeline_signals.csv"))
C = T[T.outcome.isin(["final", "recovered"]) & (T.peak_date >= "2017-12-01")]
# max depth reached before the new high (pullbacks) / within the window (finals): trough
# P(final | depth reached d): use the deepest-close columns we have: build from signal dd's of plain-depth signals isn't enough,
# so approximate with each episode's trough: pullbacks have trough > 0.70 by definition.
tro = pd.read_csv(os.path.join(R, "..", "data", "episodes.csv"), parse_dates=["peak_date"])[["ticker", "peak_date", "trough_vs_peak"]]
C = C.merge(tro, on=["ticker", "peak_date"])
def p_depth(d):  # d negative, e.g. -0.23: share final among episodes whose low went at least that deep
    reached = (C.trough_vs_peak - 1) <= d
    return (C.outcome[reached] == "final").mean(), int(reached.sum())
rows = []
for _, r in S.iterrows():
    d = (r.median_dd_at_fire_final * 441 * r.fires_in_final_tops + r.median_dd_at_fire_pullbacks * 975 * r.fires_in_pullbacks_before_new_high) / (441 * r.fires_in_final_tops + 975 * r.fires_in_pullbacks_before_new_high)
    pdep, n = p_depth(d)
    rows.append({"signal": r.signal, "typical_depth_at_fire": d, "P_final_if_fires": r.P_final_if_fires, "P_final_at_same_depth": pdep, "edge_pts": 100 * (r.P_final_if_fires - pdep)})
O = pd.DataFrame(rows); O.to_csv(os.path.join(R, "timeline_vs_depth.csv"), index=False)
print(O.round(3).to_string())
