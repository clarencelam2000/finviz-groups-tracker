"""TURN-EDGES (2026-12-30): every number the app shows from knowledge/turn_edges/results.json, and the study's market read against the nightly one."""
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import analyze_turn_edges as te  # noqa: E402

RES = json.loads((ROOT / "knowledge" / "turn_edges" / "results.json").read_text())
W = list(te.ERAS)


def _app():
    src = (ROOT / "docs" / "index.html").read_text()
    lit = re.search(r"const EDGE_DATED = (\{.*?\n        rc: .*? \} \});", src, re.S).group(1)
    return json.loads(subprocess.run(["node", "-e", f"console.log(JSON.stringify({lit}))"], capture_output=True, text=True, check=True).stdout)


def _near(a, b):
    assert len(a) == len(b) and all(abs(x - y) <= .00501 for x, y in zip(a, b)), (a, b)


def test_the_app_shows_the_studys_numbers():
    D, Z, C = _app(), RES["split"]["zone"], RES["split"]["calm"]
    assert set(D["e"]) == {*te.EDGES, "rl"}      # rl: tests/test_rest_takeoff.py
    for e, v in ((e, D["e"][e]) for e in te.EDGES):
        _near(v["all"], [RES["edges"][e][w]["R"] for w in W])
        _near(v["on"], [x[0] for x in Z[e]])
        _near(v["off"], [x[1] for x in Z[e]])
    _near(D["lists"]["on"], [x[0] for x in Z["all"]])
    _near(D["lists"]["off"], [x[1] for x in Z["all"]])
    _near(D["lists"]["all"], [RES["pooled"][w]["R"] for w in W])
    _near(D["any"], [RES["edges"]["any"][w]["R"] for w in W])
    for side in ("over", "under"):
        for k, name in (("on", "in"), ("off", "outside")):
            _near(D["by200"][side][k], [RES["zone_by_200"][f"{side} 200, {name}"][w]["R"] for w in W])
    for e, (calm, more) in D["calm"].items():
        _near(calm, [x[0] for x in C[e]])
        _near(more, [x[1] for x in C[e]])
    guide = (ROOT / "docs" / "index.html").read_text()
    assert "ahead in it 26 of 27 times" in guide and RES["ahead"]["zone"] == 26


def test_split_and_ev_by_period():
    x = pd.DataFrame({"w": [W[0]] * 4 + [W[1]] * 2, "r": [1., 3., -1., -1., 2., -1.]})
    got = te.split(x, np.array([True, True, False, False, True, False]))
    assert got[0] == [2.0, -1.0, 2, 2] and got[1] == [2.0, -1.0, 1, 1] and got[2] == [None, None, 0, 0]
