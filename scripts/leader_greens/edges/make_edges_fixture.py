"""make_edges_fixture.py — tests/fixtures/leader_edges_blocks.json: the three radar blocks (scripts/leader_edges.py) built on
the study's panel, last 2 years to 2026-12-18 (as theme_radar holds them), for the PWA tests (tests/test_pwa_leader_edges.py).
Rerun: LG_ROOT=/mnt/project-files/leader-greens python3 scripts/leader_greens/edges/make_edges_fixture.py
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path[:0] = [str(HERE), str(REPO / "scripts")]
LG_ROOT = os.environ.get("LG_ROOT", "/mnt/project-files/leader-greens")

import common as c  # noqa: E402
import leader_edges as le  # noqa: E402
import lg_core as g  # noqa: E402


def main():
    D = c.load_D()
    C = D["C"].iloc[-504:].drop(columns=["SPY", "QQQ"])
    V, R = D["V"].iloc[-504:][C.columns], D["RS"].iloc[-504:][C.columns]
    H, O = D["H"].iloc[-504:][C.columns], D["O"].iloc[-504:][C.columns]
    _, t2i = g.industries()
    ind = json.load(open(LG_ROOT + "/panel/industry_members.json"))["industries"]
    th = json.load(open(LG_ROOT + "/panel/theme_members.json"))
    th = th.get("themes", th)
    out = {"note": "scripts/leader_edges.py on the study's panel, 2 years to " + str(C.index[-1].date()),
           "emergence": le.emergence(C, V, R, D["spy"].iloc[-504:], t2i, H=H),
           "fallen": le.fallen_leaders(C, V, R, H=H, O=O),
           "group_slope": le.group_slope(C, V, R, {"industry": ind, "theme": th})}
    p = REPO / "tests" / "fixtures" / "leader_edges_blocks.json"
    p.write_text(json.dumps(out, separators=(",", ":")) + "\n")
    print("wrote", p, p.stat().st_size, "bytes:", out["emergence"]["n"], len(out["fallen"]["items"]), out["fallen"]["n_armed"],
          len(out["group_slope"]["takeoff"]))


if __name__ == "__main__":
    main()
