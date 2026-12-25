"""card_numbers.py — the numbers the app's leader-health card quotes (LEADER-HEALTH-CARD, 2026-12-24). Ours.

Reads option 1's 15% break events (events_15b.parquet, built by build_opt1.py + addon_opt1_fills.py) and writes, per
green-flag count 0-4 and for all breaks, everything the card shows, to knowledge/leader_greens/card_numbers.json:
  path:   new high within 120 sessions, counted ONLY on breaks with 120 sessions of bars after them (the review's
          known issue: green_flags_15.csv counts late hits but drops late misses, 71.8% vs 70.4% for 4 flags);
          final top (no new high within 250, on breaks with 250 sessions after them); a 2x leg within 250;
          RS >= 90 63 sessions later; median sessions to a new high.
  trade:  E5 = the first U&R of the prior-day low within 40 sessions after the break ("p" fill: the day trades under
          the prior low and back up to it, filled at it), owner stop 0.1 ATR under that day's low, exit a close under
          the 50SMA. n, R per trade, median, win %, avg win / avg loss, 10R+ share, halves (2018-21 / 2022-26),
          years positive, R without the best 1 and best 3 trades (rule 15 floors), and the same with stop <= 0.5 ATR.
The flags are opt1_green_flags.py's (the quant-2 tops study's red flags flipped at its own thresholds):
  G1 close > 10% above the 200SMA; G2 126-session return >= 30%; G3 break-day volume < 2x the 50-day average;
  G4 industry peers' median RS >= 75 (no industry or under 3 peers = not green, as in the study).
The app copies these into LEADER_HEALTH_HISTORY in docs/index.html: rerun this after the study and update it.
Rerun: python3 -I card_numbers.py [events_15b.parquet]
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

EVENTS = Path(sys.argv[1] if len(sys.argv) > 1 else "/mnt/project-files/leader-greens/opt1/events_15b.parquet")
OUT = Path(__file__).resolve().parents[2] / "knowledge" / "leader_greens" / "card_numbers.json"
R = "E5_R_st_01atr_daylow_x_s50"
STOP_TIGHT_ATR = 0.5


def flags(df):
    return pd.DataFrame({"G1": df.d_s200_pct > 10, "G2": df.ret126 >= 30, "G3": df.vol_ratio < 2,
                         "G4": df.g_peer_med_rs >= 75})


def trade(r, years):
    m = np.isfinite(r)
    r, years = r[m], years[m]
    if not len(r):
        return {"n": 0}
    s = np.sort(r)[::-1]
    w, lo = r[r > 0], r[r <= 0]
    by = pd.Series(r).groupby(years).mean()
    h1, h2 = r[years <= 2021], r[years > 2021]
    rd = lambda x: None if x is None or not np.isfinite(x) else round(float(x), 2)  # noqa: E731
    return {"n": int(len(r)), "r": rd(r.mean()), "median": rd(np.median(r)), "win": rd((r > 0).mean()),
            "avg_win": rd(w.mean()) if len(w) else None, "avg_loss": rd(lo.mean()) if len(lo) else None,
            "share_10r": round(float((r >= 10).mean()), 3), "max": rd(r.max()),
            "h1": rd(h1.mean()) if len(h1) else None, "h2": rd(h2.mean()) if len(h2) else None,
            "years_pos": int((by > 0).sum()), "years": int(len(by)),
            "no_top1": rd(s[1:].mean()) if len(s) > 1 else None, "no_top3": rd(s[3:].mean()) if len(s) > 3 else None}


def block(g):
    yr = pd.to_datetime(g.date).dt.year.to_numpy()
    full120, full250, full63 = g.fwd_avail >= 120, g.fwd_avail >= 250, g.fwd_avail >= 63
    nh = g.days_to_nh <= 120
    out = {"n": int(len(g)),
           "nh120": round(float(nh[full120].mean()), 3), "nh120_n": int(full120.sum()),
           "final250": round(float(g.final250[full250].mean()), 3), "final250_n": int(full250.sum()),
           "leg2x": round(float(g.leg2x_250[full250].mean()), 3),
           "rs90_at63": round(float(g.rs90_at63[full63].mean()), 3),
           "days_to_nh_med": None if g.days_to_nh.notna().sum() == 0 else int(g.days_to_nh.median()),
           "nh120_h1": round(float(nh[full120 & (yr <= 2021)].mean()), 3),
           "nh120_h2": round(float(nh[full120 & (yr > 2021)].mean()), 3),
           "e5": trade(g[R].to_numpy(float), yr)}
    tight = g.E5_stop_atr_main <= STOP_TIGHT_ATR
    out["e5_tight"] = trade(g.loc[tight, R].to_numpy(float), yr[tight.to_numpy()])
    out["e5_wide"] = trade(g.loc[~tight & g.E5_stop_atr_main.notna(), R].to_numpy(float),
                           yr[(~tight & g.E5_stop_atr_main.notna()).to_numpy()])
    return out


def main():
    df = pd.read_parquet(EVENTS)
    G = flags(df)
    df["greens"] = G.sum(axis=1)
    res = {"source": "knowledge/leader-greens-2026-12.md option 1; events " + EVENTS.name,
           "events": int(len(df)), "first": str(pd.to_datetime(df.date).min().date()),
           "last": str(pd.to_datetime(df.date).max().date()),
           "all": block(df), "by_greens": {str(k): block(g) for k, g in df.groupby("greens")},
           "three_plus": block(df[df.greens >= 3])}
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    a = res["all"]
    print(f"{res['events']} breaks; all: new high <= 120 {a['nh120']:.3f} (n {a['nh120_n']}), E5 {a['e5']['r']:+.2f}R")
    for k, b in res["by_greens"].items():
        e = b["e5"]
        print(f"{k} greens n {b['n']:5d} nh120 {b['nh120']:.3f} final {b['final250']:.3f} 2x {b['leg2x']:.3f} "
              f"rs90 {b['rs90_at63']:.3f} | E5 n {e['n']} {e['r']:+.2f}R win {e['win']:.2f} "
              f"{e['avg_win']:+.2f}/{e['avg_loss']:+.2f} halves {e['h1']:+.2f}/{e['h2']:+.2f} "
              f"years {e['years_pos']}/{e['years']} no-top3 {e['no_top3']:+.2f} | tight {b['e5_tight']['r']:+.2f} n {b['e5_tight']['n']}")
    t = res["three_plus"]["e5_tight"]
    print(f"3+ greens, stop <= {STOP_TIGHT_ATR} ATR: {t['r']:+.2f}R n {t['n']} (study: +1.63R n 1,346)")


if __name__ == "__main__":
    main()
