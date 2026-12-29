#!/usr/bin/env python3
"""narrow_net/luck.py — how many cuts pass batch.py's bar by luck: R shuffled across trades inside each era (dates, features kept),
same-day gaps recomputed, the whole cut batch rerun. Research only; ours.
Rerun:  python3 -I scripts/narrow_net/luck.py --dated ... --surv ... --lib ... --lists D_uar_5B,S_lab_uar --shuffles 5
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import batch  # noqa: E402

ap = argparse.ArgumentParser()
for k in ("dated", "surv", "lib", "lists"):
    ap.add_argument(f"--{k}", required=True)
ap.add_argument("--shuffles", type=int, default=5)
a = ap.parse_args()
D = pd.read_parquet(a.dated)
S = pd.concat([pd.read_parquet(a.surv), pd.read_parquet(a.lib).drop(columns=["row", "col"])], axis=1)
Ls = batch.lists(D, S)
rng = np.random.default_rng(7)
for L in a.lists.split(","):
    x = Ls[L]
    real = pd.DataFrame(batch.evaluate(L, x))
    pr = lambda B: ((B.lift >= 0.05) & (B.e0_keep > B.e0_drop) & (B.e1_keep > B.e1_drop) & (B.share >= 0.3) & (B.sd_drop < 0)).sum()  # noqa: E731
    got = []
    for s in range(a.shuffles):
        y = x.copy()
        y["R"] = y.groupby("era").R.transform(lambda r: rng.permutation(r.to_numpy()))
        cnt = y.groupby("date").R.transform("size")
        tot = y.groupby("date").R.transform("sum")
        y["sd"] = np.where(cnt >= 2, y.R - (tot - y.R) / (cnt - 1).clip(lower=1), np.nan)
        got.append(pr(pd.DataFrame(batch.evaluate(L, y))))
    print(f"{L}: cuts {len(real)}, real passes {pr(real)}, shuffled passes {got} (mean {np.mean(got):.0f})", flush=True)
