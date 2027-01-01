"""GAP-TREND / GAP-WIDTH (2026-12-30): the study's trend reads and bands (scripts/analyze_gap_trend_width.py), the nightly Nasdaq trend (gap_checks.trend_read) and the numbers the app shows."""
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import analyze_gap_trend_width as gw  # noqa: E402
import gap_checks as gc  # noqa: E402

SRC = (ROOT / "docs" / "index.html").read_text()
RES = json.loads((ROOT / "knowledge" / "gap_trend_width" / "results.json").read_text())
PERIODS = list(gw.WINDOWS.values())


def _index(seed=3, n=900):
    rng = np.random.default_rng(seed)
    c = pd.Series(100 * np.cumprod(1 + rng.normal(0, .012, n) + .004 * np.sin(np.arange(n) / 45)), pd.bdate_range("2020-01-01", periods=n))
    return pd.DataFrame({"open": c, "high": c * 1.01, "low": c * .99, "close": c, "volume": 1.0})


def test_averages_use_only_the_past_and_every_order_is_one_of_24():
    q = _index()
    ix = {s: q for s in gw.INDEXES}
    R = gw.trend_reads(ix)
    cut = gw.trend_reads({s: q.iloc[:700] for s in gw.INDEXES})
    pd.testing.assert_frame_equal(R.iloc[:700], cut)
    o = R[[c for c in R if c.startswith("QQQ|order|")]].dropna()
    assert o.shape[1] == 24 and (o.sum(axis=1) == 1).all()
    s = R[[c for c in R if re.match(r"QQQ\|state\|.* 50$", c)]].dropna()
    assert s.shape[1] == 4 and (s.sum(axis=1) == 1).all()


def test_the_nightly_trend_is_the_studys():
    q = _index()
    R = gw.trend_reads({s: q for s in gw.INDEXES})
    seen = set()
    for i in range(260, 900, 7):
        t = gc.trend_read(q.close.iloc[:i])
        want = next((s for s in ("turn", "up", "down") if R[gw.STATES[s]].iloc[i - 1] == 1), "")
        assert t["state"] == want, i
        seen.add(want)
    assert seen == {"turn", "up", "down", ""} and gw.CALM == gc.CALM_ATR_PCT


def test_trend_read_counts_the_run_and_when_it_was_last_on():
    c = _index().close
    t = [gc.trend_read(c.iloc[:i]) for i in range(260, 900)]
    for a, b in zip(t, t[1:]):
        assert b["run"] == (a["run"] + 1 if b["state"] == a["state"] else 1) or a["run"] >= 40
    off = next(x for x in t if x["state"] != "turn" and x["last_on"])
    assert off["last_on"]["start"] <= off["last_on"]["end"] < off["date"] and all(x["last_on"] is None for x in t if x["state"] == "turn")
    assert gc.trend_read(c.iloc[:219]) is None and gc.trend_read(c.iloc[:220]) is not None


def test_price_structure():
    up = pd.Series(np.arange(1, 81.0))
    assert gw.swings(up + 1, up).iloc[-1] == "higher high, higher low" and gw.swings(-up + 1, -up).iloc[-1] == "lower high, lower low" and gw.swings(up, up).isna().sum() >= 0


def test_luck_finds_a_planted_read_and_leaves_noise():
    rng = np.random.default_rng(1)
    q, B = np.repeat(np.arange(40), 50), rng.integers(0, 2, (2000, 12)).astype(float)
    r = rng.normal(0, 1, 2000) + .4 * B[:, 4]
    L = gw.luck([(r, q, B), (r[::-1].copy(), q, B[::-1].copy())], 1000)
    assert L["all"][4] < .01 and L.score.idxmax() == 4 and (L.own.drop(4) < .05).sum() <= 2


def test_the_states_never_overlap_and_cover_every_trade():
    for p in PERIODS:
        assert sum(v["yes"]["n"] for v in RES[p]["states"].values()) == RES[p]["all"]["n"]
        assert sum(x["n"] for x in RES[p]["width"]["atr_pct"].values()) == RES[p]["all"]["n"]


def test_the_app_shows_the_studys_numbers():
    js = SRC[SRC.index("const GAP_CHECKS_TESTED = {"):SRC.index("// Pure: gap_checks.json")]
    T, calm = json.loads(subprocess.run(["node", "-e", js + "console.log(JSON.stringify([GAP_TREND_TESTED, [gapCalm(4), gapCalm(4.01), gapCalm(null)]]))"], capture_output=True, text=True, check=True).stdout)
    assert calm == [True, False, None] and T["calm"]["atr"] == gc.CALM_ATR_PCT
    r2 = lambda v: float(f"{v:.2f}")  # noqa: E731
    for k, i in (("yes", 0), ("no", 1)):
        a, b, c = (RES[p]["width"]["calm_cells"]["in"]["1-2"][i] for p in PERIODS)
        assert T["calm"][k] == {"r": r2(a["R"]), "x20": r2(a["x20"]), "r0": r2(b["R"]), "r02": r2(c["R"]), "n": a["n"], "win": round(a["win"] * 100), "aw": float(f"{a['aw']:.1f}")}
    S = [RES[p]["states"]["turn"] for p in PERIODS]
    t = T["turn"]
    assert t["on"] == [r2(s["yes"]["R"]) for s in S] and t["off"] == [r2(s["no"]["R"]) for s in S] and t["zone"] == [r2(s["zone"]["in"][0]) for s in S]
    assert t["x20"] == [r2(S[0]["yes"]["x20"]), r2(S[0]["no"]["x20"])] and t["runs"] == sum(s["stretches"] for s in S)
    for k, e in (("brk", "break, stopped first"), ("uar", "undercut")):
        assert t[k] == {"on": [r2(s[e][0][0]) for s in S], "off": [r2(s[e][1][0]) for s in S]}
    yrs = [v[0] for s in S for v in s["years"].values()]
    assert t["years"] == [sum(v > 0 for v in yrs), len(yrs)]
    assert t["share"] == [round(100 * sum(s["yes"][k] for s in S) / sum(RES[p]["all"][k] for p in PERIODS)) for k in ("n", "total")]
    keys = ["turn", "under a falling 50, other", "under a rising 50", gw.REST, "up", "down"]
    assert [x[1:] for x in T["states"]] == [[[r2(RES[p]["states"][k]["yes"]["R"]) for p in PERIODS], sum(RES[p]["states"][k]["yes"]["n"] for p in PERIODS)] for k in keys]


def test_calm_beat_jumpy_at_every_count_the_app_groups():
    """Why the Today card lists calm stocks first: with the zone on, calm with one of its own two checks beat a bigger mover with both, in all three periods."""
    for p in PERIODS:
        c = RES[p]["width"]["calm_cells"]["in"]
        assert c["1"][0]["R"] > c["2"][1]["R"]


def test_adding_features_keeps_the_library_page():
    page = (ROOT / "knowledge" / "feature-library.md").read_text()
    m = gw.page_meta(page, [("market", "brand_new", "x"), ("market", "qqq_dd", "already there")])
    names = m.name.tolist()
    assert len(names) == len(set(names)) == page.count("\n| `") + 1 and m[m.name == "brand_new"].family.item() == "market" and set(m.family) >= {"entry day", "group", "weekly"}
