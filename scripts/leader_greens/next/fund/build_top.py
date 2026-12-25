"""Study 3 sample: every top-RS (app RS >= 90) liquid stock-week, with option 2's features, outcomes and entries.

Reuses option 2's builder functions (imported read-only from the repo's scripts/leader_greens/opt2/build_opt2.py) with
a different sample filter (OURS): every 5th session from 2018-01-02, liquid (50d $vol >= $20M, price >= $5), RS >= 90,
SPY/QQQ excluded. Entries within 20 sessions: E1 = first U&R of the prior-day low (main; owner stop 0.1 ATR under the
entry-day low, 50SMA close exit), others as option 2. Library features skipped (time).

Rerun:
    python3 -I scripts/leader_greens/next/fund/build_top.py
Output: fund/top/events.parquet
Repo copy (2026-12-24): from the repo root run `python3 -I scripts/leader_greens/next/fund/build_top.py ...`; data is
read from and written to $LG_ROOT/next/fund/ (LG_ROOT defaults to /mnt/project-files/leader-greens; big scratch files
under $LG_SCRATCH, default /home/claude). Short `python3 -I X.py` lines above name the same script. Full order and
inputs: knowledge/leader-next-2026-12.md § Rerun.
"""
import os as _os
from pathlib import Path as _Path
# Paths (repo copy, 2026-12-24): data lives under LG_ROOT (default: the session folder); code is imported from the
# repo (scripts/leader_greens = the session's code/; this folder = the study's own scripts). Scratch = big local files.
LG = _Path(_os.environ.get("LG_ROOT", "/mnt/project-files/leader-greens"))
SCRATCH = _Path(_os.environ.get("LG_SCRATCH", "/home/claude"))
_HERE = _Path(__file__).resolve().parent
CODE = _HERE.parents[1]  # repo scripts/leader_greens
REPO = CODE.parents[1]
import sys, time
import numpy as np
import pandas as pd

sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "opt2"))
import lg_core as g  # noqa
g.PANEL = LG / "panel"; sys.path.append(str(REPO / "scripts"))  # repo copy: follow LG_ROOT
import lg_features as f  # noqa
import build_opt2 as b2  # noqa
import fastsim as fs  # noqa

OUT = f"{LG}/next/fund/top"


def main():
    import os
    os.makedirs(OUT, exist_ok=True)
    t0 = time.time()
    D = g.base(g.load())
    vix = pd.read_parquet(g.PANEL / "vix.parquet").iloc[:, 0]
    D["VIX"] = vix.reindex(D["C"].index).ffill()
    _, t2i = g.industries()
    idx = D["C"].index
    r0 = int(np.searchsorted(idx, pd.Timestamp("2018-01-01")))
    samp = np.arange(r0, len(idx), 5)
    ok = (D["liq"] & (D["RS"] >= 90)).to_numpy(bool).copy()
    ok[:, [D["C"].columns.get_loc("SPY"), D["C"].columns.get_loc("QQQ")]] = False
    rr, cc = np.nonzero(ok[samp])
    rows, cols = samp[rr], cc
    print("events", len(rows), round(time.time() - t0), flush=True)
    keys = pd.DataFrame(dict(t=rows, j=cols, date=idx[rows].values, ticker=D["C"].columns[cols].values))
    X1, _ = f.read(D, rows, cols)
    X2, _ = b2.read_em(D, rows, cols)
    X3 = f.group_features(D, rows, cols, t2i)
    X4 = b2.group_extra(D, rows, cols, t2i)
    Y = b2.outcomes(D, rows, cols)
    print("features+outcomes", round(time.time() - t0), flush=True)
    T = lambda k: np.ascontiguousarray(D[k].to_numpy(float).T)
    Ht, Lt, Ct, Ot, At, E21t, S50t, RSt = (T(k) for k in ("H", "L", "C", "O", "A", "e21", "s50", "RS"))
    K, P = fs.find_entries(rows.astype(np.int64), cols.astype(np.int64), Ht, Lt, Ct, Ot, E21t, RSt, b2.LOOK, b2.WAIT)
    names = fs.col_names()
    parts = []
    for e in (0, 1, 3):
        ok_e = K[:, e] >= 0
        out = np.full((len(rows), len(names)), np.nan, np.float32)
        if ok_e.any():
            out[ok_e] = fs.menu(K[ok_e, e], cols[ok_e].astype(np.int64), P[ok_e, e], Ht, Lt, Ct, Ot, At, E21t, S50t,
                                g.MAX_HOLD)
        df_e = pd.DataFrame(out, columns=[f"E{e}_{c}" for c in names])
        df_e[f"E{e}_bar"] = K[:, e]
        parts.append(df_e)
    df = pd.concat([keys, X1, X2, X3, X4, Y] + parts, axis=1)
    df.to_parquet(f"{OUT}/events.parquet")
    print("written", df.shape, round(time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
