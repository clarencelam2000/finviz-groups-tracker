"""make_lh_fixture.py — tests/fixtures/leader_health_events.json: a few real 15% breaks from the study's panel, with the bars
around them and the study's own answers, for tests/test_leader_health.py (LEADER-HEALTH, 2026-12-24). Ours.
Each event keeps the ticker's bars from 400 sessions before the break to 2 sessions after its E5 trade ended, its RS
(theme_radar.rs_rating on the whole panel) and the peers' median RS at the break; the test rebuilds the event from those.
Only events the window reproduces exactly are kept.
Rerun: python3 -I make_lh_fixture.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import leader_health as lh  # noqa: E402
from parity_live import EVENTS, load  # noqa: E402
from theme_radar import rs_rating  # noqa: E402

OUT = REPO / "tests" / "fixtures" / "leader_health_events.json"
BACK = 400


def sig(x):
    return None if not np.isfinite(x) else float(f"{x:.7g}")


def main():
    P = load()
    rs = rs_rating(P["c"].ffill(limit=5))
    E = pd.read_parquet(EVENTS)
    E["n"] = (pd.DataFrame({"a": E.d_s200_pct > 10, "b": E.ret126 >= 30, "c": E.vol_ratio < 2, "d": E.g_peer_med_rs >= 75})).sum(axis=1)
    E = E[(E.E5_why_main != "open") & (E.E5_hold_main <= 30) & (E.E5_lag <= 10) & E.g_peer_med_rs.notna()]
    picks = [E[E.n == 4].iloc[0], E[(E.n == 0) & (E.vol_ratio >= 2)].iloc[0], E[(E.n == 3) & (E.E5_why_main == "ma")].iloc[0],
             E[(E.n == 2)].iloc[-1]]
    out = []
    for e in picks:
        tk, t = e.ticker, int(e.t)
        hi = min(len(P["c"]) - 1, t + int(e.E5_lag) + int(e.E5_hold_main) + 2)
        sl = slice(t - BACK, hi + 1)
        bars = {k: [sig(x) for x in P[k][tk].iloc[sl].to_numpy(float)] for k in "ohlcv"}
        r = [sig(x) for x in rs[tk].iloc[sl].to_numpy(float)]
        dates = [d.strftime("%Y-%m-%d") for d in P["c"].index[sl]]
        ev = {"ticker": tk, "break": dates[BACK], "dates": dates, **bars, "rs": r, "peer_rs": float(e.g_peer_med_rs),
              "want": {"s200_pct": float(e.d_s200_pct), "ret126": float(e.ret126), "vol_x": float(e.vol_ratio),
                       "n": int(e.n), "peak": float(e.pk), "e5_lag": int(e.E5_lag), "e5_stop_atr": float(e.E5_stop_atr_main),
                       "e5_r": float(e.E5_R_st_01atr_daylow_x_s50), "e5_why": str(e.E5_why_main)}}
        # check the window reproduces it before keeping it
        C = pd.DataFrame({tk: ev["c"]}, index=pd.to_datetime(dates))
        F = lh.frames(C, pd.DataFrame({tk: ev["h"]}, index=C.index), pd.DataFrame({tk: ev["l"]}, index=C.index),
                      pd.DataFrame({tk: ev["v"]}, index=C.index), pd.DataFrame({tk: ev["o"]}, index=C.index))
        got = lh.breaks(F["c"][:, 0], np.array(r, float), F["liq"][:, 0], F["hi"][:, 0])
        hit = [g for g in got if g[0] == BACK]
        ur = lh.ur_trade(F, BACK, 0, len(dates) - 1) if hit else {}
        ok = bool(hit) and ur.get("k") == BACK + ev["want"]["e5_lag"] and abs((ur.get("r") or 99) - ev["want"]["e5_r"]) < 0.02
        print(tk, ev["break"], "n", ev["want"]["n"], "kept" if ok else "DROPPED", ur.get("r"), ev["want"]["e5_r"])
        if ok:
            out.append(ev)
    OUT.write_text(json.dumps({"source": "scripts/leader_greens/make_lh_fixture.py (study panel, events_15b)", "back": BACK,
                               "events": out}, separators=(",", ":")) + "\n")
    print(OUT, OUT.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
