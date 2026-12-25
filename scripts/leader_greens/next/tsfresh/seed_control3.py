"""seed_control3.py — the third blend control a review of PR #722 asked for (leader-greens next/tsfresh, 2026-12-24; ours).

The blends in tsf_analyze.py average PER-DATE RANKS of two scores, and the AUC is pooled across dates. A per-date rank
alone changes a pooled AUC (it removes how a score's level moves from date to date), so part of any "blend gain" could
come from the ranking, not from averaging two models. Controls, all from the saved test-year predictions
(out/generic_scored.parquet, 2020-26):
  hand                the hand LightGBM's probability (as published)
  prank(hand)         the same score as a per-date rank, alone          <- the third control
  prank(hand_bag)     the hand model with other seeds, per-date rank, alone
  blend hand+hand_bag the published seed control (per-date rank mean)
  blend hand+tsf      the published tsfresh blend
(and the same for hand_full, the all-history hand model, with its seed blend and its tsfresh / 1D-CNN blends).

Rerun (from the repo root): python3 -I scripts/leader_greens/next/tsfresh/seed_control3.py
Writes $LG_ROOT/next/tsfresh/out/res_seed_control3.csv.
"""
import os as _os
from pathlib import Path as _Path

LG = _Path(_os.environ.get("LG_ROOT", "/mnt/project-files/leader-greens"))
_HERE = _Path(__file__).resolve().parent
CODE = _HERE.parents[1]
if not (CODE / "lg_core.py").exists():  # the channel copy (next/<study>/) imports from $LG_ROOT/code
    CODE = CODE / "code"
import sys

sys.path.insert(0, str(CODE))
import numpy as np
import pandas as pd

import lg_core as g

O = LG / "next" / "tsfresh" / "out"


def prank(s, by):
    return pd.Series(np.asarray(s, float)).groupby(np.asarray(by)).rank(pct=True).to_numpy()


def main():
    G = pd.read_parquet(O / "generic_scored.parquet")
    d = G.date.to_numpy()
    rows = []
    for h in ("y_nh60", "y_rs90_at63"):
        y = G[h].to_numpy(float)
        sc = {
            "hand (probability)": G[f"hand_{h}"],
            "prank(hand) alone": prank(G[f"hand_{h}"], d),
            "prank(hand_bag) alone": prank(G[f"hand_bag_{h}"], d),
            "blend hand + hand_bag (published control)": G[f"blend_hand_handbag_{h}"],
            "blend hand + tsfresh": G[f"blend_hand_tsf_{h}"],
            "hand_full (probability)": G[f"hand_full_{h}"],
            "prank(hand_full) alone": prank(G[f"hand_full_{h}"], d),
            "blend hand_full + hand_bag (published control)": G[f"blend_handfull_handbag_{h}"],
            "blend hand_full + tsfresh": G[f"blend_handfull_tsf_{h}"],
            "blend hand_full + 1D-CNN": G[f"blend_handfull_seq_{h}"],
        }
        for nm, s in sc.items():
            rows.append(dict(label=h, score=nm, auc=g.auc(y, np.asarray(s, float))))
    R = pd.DataFrame(rows)
    R.to_csv(O / "res_seed_control3.csv", index=False)
    print(R.pivot(index="score", columns="label", values="auc").round(4).to_string())


if __name__ == "__main__":
    main()
