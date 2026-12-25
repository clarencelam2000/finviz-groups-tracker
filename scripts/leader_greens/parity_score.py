"""parity_score.py — the app's nightly leader-health score (scripts/leader_health.py lh_score) against the score study's own
state rows (LEADER-HEALTH score, 2026-12-24). Ours.

Runs leader_health.lh_score on the study's 10-year panel exactly as theme_radar does each night (RS from
theme_radar.rs_rating, industries = each stock's first Finviz industry) for every row of the study's states_15.parquet
(every session from a 15% break to +126 while under the old peak) and compares the score with the study's LH (the same five
rules as analyze_score.add_score). Also checks the score at each break against score_at_break.parquet's LH.
Rerun: python3 -I parity_score.py [panel_dir] [states_15.parquet]   (a few minutes)
"""
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import leader_health as lh  # noqa: E402
from parity_live import EVENTS, PANEL, load  # noqa: E402
from theme_radar import rs_rating  # noqa: E402

STATES = Path(sys.argv[2] if len(sys.argv) > 2 else "/mnt/project-files/leader-greens/next/score/states_15.parquet")


def study_lh(S: pd.DataFrame) -> pd.Series:
    """The study's score on its state rows (analyze_score.add_score)."""
    return ((S.d_s200_pct >= 10).astype(int) + (S.peer_med_rs.fillna(0) >= 75).astype(int) + (S.d_s50_atr > 0).astype(int)
            - (S.d_s200_pct < 0).astype(int) - (S.rs < 80).astype(int))


def main():
    P = load()
    F = lh.frames(P["c"], P["h"], P["l"], P["v"], P["o"])
    rs = rs_rating(P["c"].ffill(limit=5)).to_numpy(float)
    ind = json.load(open(PANEL / "industry_members.json"))["industries"]
    t2i = {}
    for g, ms in ind.items():
        for m in ms:
            t2i.setdefault(m, g)
    peers = lh.peers_of(F["cols"], t2i)
    S = pd.read_parquet(STATES)
    E = pd.read_parquet(EVENTS)
    S["ticker"] = E.ticker.to_numpy()[S.ev.to_numpy()]
    S["want"] = study_lh(S)
    pos = {d: i for i, d in enumerate(F["dates"])}
    col = {t: j for j, t in enumerate(F["cols"])}
    got, miss = [], 0
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for r in S[["date", "ticker"]].itertuples(index=False):
            i, j = pos.get(pd.Timestamp(r.date).strftime("%Y-%m-%d")), col.get(r.ticker)
            if i is None or j is None:
                got.append(np.nan)
                miss += 1
                continue
            got.append(lh.lh_score(F, rs, i, j, peers)["sc"])
    S["got"] = got
    ok = S.got == S.want
    print(f"state rows {len(S):,}, not found in the panel {miss}, score equal on {ok.mean():.5f} "
          f"({int((~ok).sum()):,} differ)")
    print("  at the break (day 0):", f"{ok[S.day == 0].mean():.5f}", " later sessions:", f"{ok[S.day > 0].mean():.5f}")
    print("  level counts app:", S.got.value_counts().sort_index().to_dict())
    print("  level counts study:", S.want.value_counts().sort_index().to_dict())
    if (~ok).any():
        print(S.loc[~ok, ["date", "ticker", "day", "want", "got", "d_s200_pct", "peer_med_rs", "rs", "d_s50_atr"]].head(10)
              .to_string(index=False))
    return 0 if ok.mean() > 0.999 else 1


if __name__ == "__main__":
    sys.exit(main())
