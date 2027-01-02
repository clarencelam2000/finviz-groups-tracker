#!/usr/bin/env python3
"""narrow_net/live_parity.py — NARROW-NET-ZONE (2026-12-30): does the app's nightly block (scripts/narrow_live.py) read the dated study's
rules the same way? Runs narrow_live.block on the dated panel at sample evenings and compares each name's fields with the study's own
features for the breaks bought the next session (decision bar = that evening's close), and the zone with the study's m_nhnl10.
Score = the panel's total-return RS score and the $5 gate on unadjusted prices (both the study's); the live app reads Yahoo's
split-adjusted closes, the same on the night itself.
Rerun:  PANEL=/path/panel python3 -I scripts/narrow_net/live_parity.py /p/r4_trades.parquet knowledge/narrow_net/live_parity.csv
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import dated_lists as dl  # noqa: E402
import narrow_live as nl  # noqa: E402

EVENINGS = ["2008-10-20", "2012-05-14", "2016-02-08", "2019-06-17", "2021-03-08", "2022-06-21", "2024-04-15", "2025-11-03"]
WINDOW = 520


def frames(t: int):
    lo = t - WINDOW + 1
    keep = [j for j, n in enumerate(dl.names) if not dl.bench[j]]
    idx = dl.dates[lo:t + 1]
    mk = lambda X: pd.DataFrame(X[lo:t + 1][:, keep], index=idx, columns=[dl.names[j] for j in keep])  # noqa: E731
    C, H, L, V = mk(dl.Cf), mk(dl.H), mk(dl.L), mk(dl.Vz)
    C = C.where(mk(np.isfinite(dl.C).astype(float)) > 0)          # the study's universe needs a real close that day
    score = mk(dl.SCORE)
    mcap = dl.MCAP[t, keep] / 1e6
    mc = {dl.names[j]: float(v) for j, v in zip(keep, mcap) if np.isfinite(v)}
    ind = pd.Series(dl.meta["industry"])
    ind_of = {dl.names[j]: ind.iloc[j] for j in keep if isinstance(ind.iloc[j], str)}
    q = pd.Series(dl.Cf[lo:t + 1, dl.iQ], index=idx)
    return C, H, L, V, score, mc, ind_of, q, mk(dl.RAWf)


def main(trades: str, out: str) -> None:
    X = pd.read_parquet(trades)
    X = X[X.kind == "pdh"]
    rows = []
    for ev in EVENINGS:
        t = int(dl.dates.searchsorted(pd.Timestamp(ev)))
        C, H, L, V, score, mc, ind_of, q, raw = frames(t)
        b = nl.block(C, H, L, V, score, mc, ind_of, q, C.index[-1], px=raw)
        nxt = dl.dates[t + 1]
        S = X[X.date == nxt].set_index("sym")
        study_list = set(np.array(dl.names)[np.where(dl.RK[t] <= 30)[0]])
        live = b["names"] if b else {}
        F = b["fields"] if b else []
        zrow = X[X.date == nxt].m_nhnl10.dropna()
        rows.append(dict(evening=ev, kind="list", live=len(live), study=len(study_list), same=len(set(live) & study_list), diff=np.nan))
        rows.append(dict(evening=ev, kind="zone", live=b["zone"]["now"] if b else np.nan, study=float(zrow.iloc[0]) if len(zrow) else np.nan,
                         same=np.nan, diff=(b["zone"]["now"] - float(zrow.iloc[0])) if b and len(zrow) else np.nan))
        pairs = {"ret63": "ret63", "top": "ind_top30", "trig": "n_ind_prev", "rsi": "rsi21", "rank": "ind_rs_rank", "br50": "ind_br50",
                 "offq": "off_hi_at_qlow"}
        for f, s in pairs.items():
            i = F.index(f) if F else 0
            both = [(live[t_][i], S.at[t_, s]) for t_ in live if t_ in S.index and s in S.columns]
            both = [(a, float(c)) for a, c in both if a is not None and np.isfinite(c)]
            if not both:
                continue
            a, c = np.array(both).T
            tol = {"ret63": 0.15, "rsi": 0.15, "br50": 0.15, "offq": 0.15}.get(f, 0.0)
            rows.append(dict(evening=ev, kind=f, live=len(a), study=len(a), same=int((np.abs(a - c) <= tol).sum()),
                             diff=float(np.abs(a - c).max())))
    R = pd.DataFrame(rows)
    R.to_csv(out, index=False)
    print(R.to_string())


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
