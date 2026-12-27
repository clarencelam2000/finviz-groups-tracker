"""stop_width_numbers.py — the stop-width numbers on the leader-health card's tested-entry line (issue #716,
STOP-WIDTH-FACT, 2026-12-24). Ours.

The tested entry (E5): the first U&R of the prior-day low within 40 sessions after a leader's 15% break, filled at the
prior low; owner stop 0.1 ATR under that day's low; exit a close under the 50-day. Stop width = (fill - stop) / ATR, the
study's E5_stop_atr_main (the live job's `ur.sa`, rounded to 2 decimals). From option 1's 15% events (daily bars, 2018-26)
this writes knowledge/leader_greens/stop_width.json: R by width group 0.1-0.25 / 0.25-0.5 / 0.5-1 / 1+ ATR (lo inclusive,
hi exclusive, as review/headline_check.py), stop <= 0.5 ATR vs wider, and 3+ green flags with stop <= 0.5 ATR
(knowledge/leader-greens-2026-12.md headline item 2 and its stop-width line). It also carries the reviews' figures that
can't be recomputed from that file, each with its source:
  hourly  knowledge/leader_greens/review_replication.md finding 2: opt5's hourly walk of option 1's E5 fills, 2024-02 to
          2026-12; the 3+ flags, stop <= 0.5 ATR cell with the width a trader can see at the fill (the low so far) +1.36R
          (n 462) against +1.98R daily-p on the same dates; 3,607 of 4,986 fills opened at or above the prior low.
  reclaim the PR #722 review (branch claude/leader-next-research, knowledge/leader_greens/next/sizing/review/review.md
          § 1, brk_all): fills whose day opened under the prior low, R by the width seen at the fill (prior low - open
          + 0.1 ATR), groups <= 0.3 / 0.3-0.5 / 0.5-0.7 / > 0.7 ATR (upper edges inclusive, `hi`; the live job writes
          that width as `ur.sf`, scripts/leader_health.py, and the card puts the fill in its group).
  acct    same review § 1: the rule stop <= 0.7 ATR -> 0.5% risk, wider -> 0.1%, on the width known at the fill, against
          a flat account matched on average risk: +0.00 MAR (all years) / +0.02 (2022-26).
  lab     knowledge/leader_greens/next/sizing/signal_splits.csv (same branch), set lab30 (the Lab's Top 30 RS U&R rows,
          bought at the close, stop known at entry): stop <= 0.5 ATR +0.01R (n 6,221) vs wider +0.21R (n 4,658) on companies as they were (2026-12-25; on today's names +0.33R vs +0.62R).
The app's LEADER_HEALTH_STOP_WIDTH (docs/index.html, LEADER-HEALTH block) is compact() of the json;
tests/test_pwa_leader_health.py checks they are equal.

Rerun: python3 -I stop_width_numbers.py --write [events_15b.parquet]   (rebuilds the json from the events, then prints
       the JS line to paste over LEADER_HEALTH_STOP_WIDTH); without --write it only prints the JS line from the json.
"""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "knowledge" / "leader_greens" / "stop_width.json"
EVENTS = "/mnt/project-files/leader-greens/opt1/events_15b.parquet"
R = "E5_R_st_01atr_daylow_x_s50"
W = "E5_stop_atr_main"
GROUPS = [(0.1, 0.25), (0.25, 0.5), (0.5, 1.0), (1.0, None)]
TIGHT = 0.5
REVIEW = {
    "hourly": {"r": 1.36, "n": 462, "daily": 1.98, "from": "2024", "to": "2026", "src": "review_replication.md finding 2"},
    "open_at_or_above": {"n": 3607, "of": 4986, "src": "review_replication.md finding 2"},
    "reclaim": {"groups": [["≤ 0.3", 0.27, 815], ["0.3–0.5", 0.03, 296], ["0.5–0.7", -0.05, 153], ["over 0.7", 0.08, 115]],
                "hi": [0.3, 0.5, 0.7, None],   # upper edges, inclusive (review_checks.bucket: pd.cut [0, .3, .5, .7, 99])
                "src": "PR #722 review, sizing/review/review.md § 1 (brk_all)"},
    "acct": {"all": 0.00, "h2": 0.02, "src": "PR #722 review, sizing/review/review.md § 1"},
    "lab": {"tight": 0.01, "tn": 6221, "wide": 0.21, "wn": 4658, "src": "companies as they were: scripts/dated_universe/checklist.py dated pub KEEP.pkl, (entry - stop) / atr"},
}


def build(events: str = EVENTS) -> dict:
    import numpy as np
    import pandas as pd
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from card_numbers import flags, trade

    df = pd.read_parquet(events)
    yr = pd.to_datetime(df.date).dt.year.to_numpy()
    w = df[W]

    def cell(mask):
        m = mask.fillna(False).to_numpy()
        return trade(df.loc[m, R].to_numpy(float), yr[m])

    groups = [{"lo": lo, "hi": hi, **cell((w >= lo) & (w < hi) if hi else (w >= lo))} for lo, hi in GROUPS]
    green3 = flags(df).sum(axis=1) >= 3
    return {"source": "knowledge/leader-greens-2026-12.md option 1 (" + Path(events).name + "), daily bars",
            "events": int(len(df)), "groups": groups, "tight": cell(w <= TIGHT), "wide": cell(w > TIGHT),
            "all": cell(w.notna()), "three_plus_tight": cell((w <= TIGHT) & green3), "review": REVIEW,
            "check": {"min_width": round(float(np.nanmin(w)), 3)}}


def compact(d: dict | None = None) -> dict:
    d = d or json.loads(OUT.read_text())
    s = lambda c: {"r": c["r"], "n": c["n"]}  # noqa: E731
    v = d["review"]
    t3 = d["three_plus_tight"]
    return {"b": [{"lo": g["lo"], "hi": g["hi"], "r": g["r"], "n": g["n"], "big": g["share_10r"], "h1": g["h1"],
                   "h2": g["h2"], "yp": g["years_pos"], "yn": g["years"]} for g in d["groups"]],
            "all": s(d["all"]), "tight": s(d["tight"]), "wide": s(d["wide"]),
            "t3": {**s(t3), "yp": t3["years_pos"], "yn": t3["years"]},
            "hourly": {k: v["hourly"][k] for k in ("r", "n", "daily", "from", "to")},
            "after": round(v["open_at_or_above"]["n"] / v["open_at_or_above"]["of"], 2),
            "reclaim": v["reclaim"]["groups"], "rhi": v["reclaim"]["hi"], "acct": {k: v["acct"][k] for k in ("all", "h2")},
            "lab": {k: v["lab"][k] for k in ("tight", "tn", "wide", "wn")}}


if __name__ == "__main__":
    if "--write" in sys.argv:
        rest = [a for a in sys.argv[1:] if a != "--write"]
        OUT.write_text(json.dumps(build(rest[0] if rest else EVENTS), indent=1, ensure_ascii=False) + "\n")
    print("    const LEADER_HEALTH_STOP_WIDTH = " + json.dumps(compact(), separators=(", ", ": "), ensure_ascii=False) + ";")
