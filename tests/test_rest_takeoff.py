"""EDGES-DATED-REST (2026-12-31): the app's rested-leg and take-off numbers against knowledge/rest_takeoff/results.json, and the study's finder against the nightly code."""
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import analyze_rest_takeoff as rt  # noqa: E402
import theme_radar as tr  # noqa: E402

RES = json.loads((ROOT / "knowledge" / "rest_takeoff" / "results.json").read_text())
SRC = (ROOT / "docs" / "index.html").read_text()


def _const(name):
    i = SRC.index(f"    const {name} = ")
    lit = SRC[i:SRC.index("};\n", i) + 2]
    return json.loads(subprocess.run(["node", "-e", f"{lit}console.log(JSON.stringify({name}))"], capture_output=True, text=True, check=True).stdout)


def test_the_app_shows_the_studys_numbers():
    L, H, B, D = RES["lists"], _const("RESTED_HISTORY"), _const("RESTED_BO"), _const("EDGE_DATED")
    same = lambda a, cell: abs(a["r"] - cell[0]) <= .00501 and a["n"] == cell[1]  # noqa: E731
    assert same(H["quiet"], L["rl quiet"]["over 200"][0]) and same(H["heavy"], L["rl heavy"]["over 200"][0])
    assert same(H["on"], L["rl"]["over 200"][0]) and same(H["off"], L["rl"]["under 200"][0]) and same(H["list"], L["u20"]["over 200"][0])
    assert same(H["any"]["quiet"], L["rl quiet"]["all"][0]) and same(H["any"]["heavy"], L["rl heavy"]["all"][0])
    assert same(H["early"], L["rl quiet"]["over 200"][1]) and same(H["first"], L["rl quiet"]["over 200"][2])
    q = RES["quiet"]
    assert [y for y in H["quiet"]["years"] if y[2]] == q["years"] and H["quiet"]["aw"] == round(q["aw"], 1)
    assert round(1 / (1 - 7 / 8)) == round(1 / q["win"]) and round(1 / q["big"]) == 16 and round(q["hold_big"] / 5) == H["quiet"]["holdWeeks"]
    assert H["quiet"]["top"] == ", ".join(f"{s} +{round(r)}R" for s, _, r in q["best"][:3])
    assert same(B["on"], L["bo10"]["over 200"][0]) and same(B["off"], L["bo10"]["under 200"][0]) and abs(B["list"] - L["b20"]["over 200"][0][0]) < .00501
    near = lambda a, k, s: all(abs(x - c[0]) <= .00501 for x, c in zip(a, L[k][s], strict=True))  # noqa: E731
    assert near(D["e"]["rl"]["all"], "rl", "all") and near(D["e"]["rl"]["on"], "rl", "zone") and near(D["e"]["rl"]["off"], "rl", "outside")
    assert near(D["gs"]["top"], "gs", "all") and near(D["gs"]["same"], "gs_i", "all")
    assert near(D["wide"]["on"], "u100", "zone") and near(D["wide"]["off"], "u100", "outside") and D["wide"]["n"] == sum(c[1] for c in L["u100"]["all"])


def test_dated_index_counts_only_the_evening_befores_members():
    ret = np.array([[np.nan] * 3, [.1, .1, 5.], [.1, .1, 5.], [.1, .1, 5.]])
    mem = np.array([[1, 1, 0], [1, 1, 0], [1, 1, 1], [0, 0, 1]], bool)
    x = rt.dated_index(ret, mem, 2)
    assert np.isnan(x[0]) and x[1:3] == pytest.approx([110, 121]) and x[3] == pytest.approx(133.1)
    assert np.isnan(rt.dated_index(ret, mem, 4)).all()


def _bars(seed):
    """Random leaders: a doubling run, a pause, a shake-out."""
    g = np.random.default_rng(seed)
    n = 130
    c = np.r_[np.full(60, 10.) * np.exp(np.cumsum(g.normal(0, .01, 60))), np.zeros(70)]
    c[60:] = c[59] * np.exp(np.cumsum(np.r_[g.normal(.022, .03, 40), g.normal(-.002, .025, 30)]))
    h, l = c * (1 + g.uniform(.002, .04, n)), c * (1 - g.uniform(.002, .04, n))
    v = np.r_[g.uniform(1, 2, 100), g.uniform(.4, 1.6, 30)] * 1e6
    return pd.DataFrame(dict(high=h, low=l, close=c, volume=v), index=pd.bdate_range("2024-01-01", periods=n))


def test_the_finder_agrees_with_the_nightly_code():
    seen = {"rl": 0, "u20": 0}
    for seed in range(90):
        b = _bars(seed)
        rt.G.update(P={k[0]: b[[k]].to_numpy(float) for k in ("high", "low", "close", "volume")}, reads={})
        sig = rt.rested_stock((0, {t: 5 for t in range(70, len(b) - 1)}))
        got = {t: tag for lst, t, _, tag, _r in sig if lst == "rl"}
        want = {}
        for t in range(71, len(b)):
            it = tr.rested_leg_item(b, b.index[t])
            if it and it["st"] == "triggered":
                want[t] = "quiet" if it["quiet"] else "heavy"
        assert got == want
        seen["rl"] += len(got)
        seen["u20"] += sum(lst == "u20" for lst, *_ in sig)
    assert seen["rl"] >= 5 and seen["u20"] >= 10


def test_guide_and_card_agree():
    assert re.search(r"Quiet, QQQ above its 200-day: \+1\.06R a trade, 194 trades since 2018; 7 in 8 lost\. Heavy: −0\.27R", SRC)
