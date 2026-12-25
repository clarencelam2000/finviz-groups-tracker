"""parity_live.py — the app's nightly leader-health code (scripts/leader_health.py) against the study's events (LEADER-HEALTH,
2026-12-24). Ours. Runs leader_health.breaks / flags_at / ur_trade on the study's 10-year panel exactly as theme_radar does
each night (RS from theme_radar.rs_rating) and compares every 15% break with events_15b.parquet: same (date, ticker), the
same four flags and green count, and the same E5 entry day, stop width and R.
Rerun: python3 -I parity_live.py [panel_dir] [events_15b.parquet]
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))
import leader_health as lh  # noqa: E402
from theme_radar import rs_rating  # noqa: E402

PANEL = Path(sys.argv[1] if len(sys.argv) > 1 else "/mnt/project-files/leader-greens/panel")
EVENTS = Path(sys.argv[2] if len(sys.argv) > 2 else "/mnt/project-files/leader-greens/opt1/events_15b.parquet")


def load():
    F = {k: pd.read_parquet(PANEL / f"{k}.parquet") for k in "ohlcv"}
    idx, cols = F["c"].index, F["c"].columns
    F = {k: v.reindex(index=idx, columns=cols) for k, v in F.items()}
    cov = F["c"].notna().sum(axis=1) / F["c"].notna().sum(axis=1).rolling(20, min_periods=1).median()
    return {k: v[cov > 0.8] for k, v in F.items()}   # the study's thin-session drop (lg_core.load)


def main():
    P = load()
    Fr = lh.frames(P["c"], P["h"], P["l"], P["v"], P["o"])
    rs = rs_rating(P["c"].ffill(limit=5)).to_numpy(float)
    ind = json.load(open(PANEL / "industry_members.json"))["industries"]
    t2i = {}
    for g, ms in ind.items():
        for m in ms:
            t2i.setdefault(m, g)
    peers = lh.peers_of(Fr["cols"], t2i)
    end = len(Fr["dates"]) - 1
    rows = []
    for j, evs in lh.all_breaks(Fr, rs).items():
        for ev in evs:
            t = ev[0]
            if t < 260:          # the study keeps breaks after a year of history
                continue
            fl = lh.flags_at(Fr, rs, t, j, peers)
            ur = lh.ur_trade(Fr, t, j, end)
            rows.append({"date": Fr["dates"][t], "ticker": Fr["cols"][j], "n": fl["n"], **{f"G{i + 1}": fl["g"][i] or 0 for i in range(4)},
                         "lag": ur["k"] - t if "k" in ur else np.nan, "sa": ur.get("sa"), "r": ur.get("r")})
    A = pd.DataFrame(rows)
    E = pd.read_parquet(EVENTS)
    E["date"] = pd.to_datetime(E.date).dt.strftime("%Y-%m-%d")
    G = pd.DataFrame({"G1": E.d_s200_pct > 10, "G2": E.ret126 >= 30, "G3": E.vol_ratio < 2, "G4": E.g_peer_med_rs >= 75}).astype(int)
    E = pd.concat([E[["date", "ticker", "E5_lag", "E5_stop_atr_main", "E5_R_st_01atr_daylow_x_s50"]], G], axis=1)
    E["n"] = G.sum(axis=1)
    m = A.merge(E, on=["date", "ticker"], how="outer", indicator=True, suffixes=("", "_study"))
    both = m[m._merge == "both"]
    print(f"app breaks {len(A)}, study {len(E)}, same (date, ticker) {len(both)}, app only {int((m._merge == 'left_only').sum())}, "
          f"study only {int((m._merge == 'right_only').sum())}")
    for g in ("G1", "G2", "G3", "G4", "n"):
        print(f"  {g} equal on {(both[g] == both[g + '_study']).mean():.4f}")
    lag = both.lag.fillna(-1) == both.E5_lag.fillna(-1)
    r = np.isclose(both.r.astype(float), both.E5_R_st_01atr_daylow_x_s50, atol=0.01, equal_nan=True)
    sa = np.isclose(both.sa.astype(float), both.E5_stop_atr_main, atol=0.01, equal_nan=True)
    print(f"  E5 entry day equal {lag.mean():.4f}, stop width {sa.mean():.4f}, R (±0.01) {r.mean():.4f}")
    print("  green-count split (app):", A.groupby("n").size().to_dict(), "study:", E.groupby("n").size().to_dict())
    bad = both[~(lag & r)].head(5)
    if len(bad):
        print(bad[["date", "ticker", "lag", "E5_lag", "r", "E5_R_st_01atr_daylow_x_s50"]].to_string(index=False))


if __name__ == "__main__":
    main()
