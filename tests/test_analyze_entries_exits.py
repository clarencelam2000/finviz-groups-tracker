"""ENTRY-EXIT-WIDE: pure helpers of scripts/analyze_entries_exits.py."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import analyze_entries_exits as ee  # noqa: E402
import drendel_gaps as dg  # noqa: E402

FIXTURE = json.loads((ROOT / "tests/fixtures/engine_parity.json").read_text())


# Shared-fixture configs this port can express, and its settings for each. Not covered: widening to the 50-day with the
# 20-day trail off (the port ties the two together).
OLD = {"BREAKEVEN_R": 1, "PRE_WIDEN_TRAIL": "20ma", "WIDEN_TRAIL_BASIS": True, "TWO_CLOSE_EXIT": 2}
SWITCH = {"BREAKEVEN_R": 999, "EXIT_SWITCH_R": 5, "PRE_WIDEN_TRAIL": "none", "SEVERE_BREAKDOWN_ATR": 999,
          "TRIM_START_ATR": 999, "TWO_CLOSE_EXIT": 999, "WIDEN_TRAIL_BASIS": False}
# "eng" is the study's "live rules" (2026-12-23, two-close exit on); the app dropped that exit the same day, so its defaults are "eng_no2c".
PORTS = [(None, "eng_no2c"), (OLD, "eng_v1"), (SWITCH, "eng_sw"), ({"TWO_CLOSE_EXIT": 2}, "eng")]


@pytest.mark.parametrize("case,port", [(c, name) for c in FIXTURE["cases"] for cfg, name in PORTS if (c.get("config") or None) == cfg],
                         ids=lambda x: x if isinstance(x, str) else x["id"])
def test_engine_matches_the_app(case, port):
    # The fixture's first bar is the entry day, which neither engine manages.
    bars = [[np.nan if x is None else float(x) for x in b] for b in case["bars"]]
    o, h, l, c, s20, s50, atr = (list(x) for x in zip(*bars))
    value, k, why = ee.engine(0, case["fill"], case["stop"], o, h, l, c, s20, s50, atr, ee.ENGINES[port], max_hold=10**6)
    want = case["expected"]
    assert k == want["exit_index"]
    assert (value - case["fill"]) / (case["fill"] - case["stop"]) == pytest.approx(want["r"], abs=1e-6)


def test_every_named_port_has_fixture_cases():
    assert all(any((c.get("config") or None) == cfg for c in FIXTURE["cases"]) for cfg, _ in PORTS)


def test_a_day_that_undercuts_two_levels_counts_once():
    import entries_exits_report as rep
    T = pd.DataFrame({"setup": ["any", "uar_e9", "uar_pdl", "uar_pdl"], "sym": ["A", "A", "A", "B"], "j": [5, 5, 5, 5]})
    assert rep.one_per_day(T).tolist() == [False, True, False, True]


def _events(c, h=None, l=None, setup=None, ma=None, days=None):
    c = np.array(c, float)
    h = c + 0.5 if h is None else np.array(h, float)
    l = c - 0.5 if l is None else np.array(l, float)
    n = len(c)
    flat = np.full(n, 100.0) if ma is None else ma
    lines = {"e9": flat, "e21": np.full(n, np.nan), "s50": np.full(n, np.nan), "s200": np.full(n, np.nan)}
    dates = pd.bdate_range("2024-01-01", periods=n)
    out, _ = ee.find_entries(c.copy(), h, l, c, lines, np.ones(n), c / 50, np.full(n, 50.0), dates, list(range(1, n)) if days is None else days)
    return out.get(setup, [])


BASE = [103] * 40 + [99, 98, 99, 98.5, 101, 102, 103]   # four closes under the average, then back above


def test_reclaim_is_the_first_close_back_above_with_the_days_under():
    lod, = _events(BASE, setup="rec_e9_lod")
    base, = _events(BASE, setup="rec_e9_base")
    assert lod == (44, 101.0, 100.5, False, 4)
    assert base == (44, 101.0, 97.5, False, 4)


def test_base_break_buys_the_high_of_the_days_under_once():
    ev = _events(BASE, setup="brk_e9_base")
    assert ev == [(44, 101.0, 97.5, True, 4)]      # opened above 99.5, the base high, so filled at the open


def test_base_break_after_the_reclaim_and_not_after_the_grace_period():
    c = [103] * 40 + [99, 98, 99, 98.5, 100.2, 100.3, 101.5]
    h = [x + 0.5 for x in c]
    h[40] = 101.2
    (j, en, st, intra, d), = _events(c, h=h, setup="brk_e9_base")
    assert (j, en, st, intra, d) == (46, 101.5, 97.5, True, 4)
    late = [103] * 40 + [99, 98, 99, 98.5] + [100.2] * (ee.BREAK_GRACE + 1) + [101.5]
    h = [x + 0.5 for x in late]
    h[40] = 101.2
    assert _events(late, h=h, setup="brk_e9_base") == []


def test_a_stretch_longer_than_the_limit_is_not_a_base():
    c = [103] * 40 + [98] * (ee.BASE_MAX + 1) + [101, 102]
    assert _events(c, setup="rec_e9_lod") == []


def test_entries_do_not_look_ahead():
    rng = np.random.default_rng(3)
    c = 100 + np.cumsum(rng.normal(0, 1, 330))
    h, l = c + rng.uniform(.1, 1.5, 330), c - rng.uniform(.1, 1.5, 330)
    spy = 50 + np.cumsum(rng.normal(0, .3, 330))
    dates = pd.bdate_range("2024-01-01", periods=330)

    def run(n):
        ma = {"e9": ee.ema(c[:n], 9), "e21": ee.ema(c[:n], 21), "s50": ee.sma(c[:n], 50), "s200": ee.sma(c[:n], 200)}
        return ee.find_entries(c[:n], h[:n], l[:n], c[:n], ma, np.ones(n), c[:n] / spy[:n], spy[:n], dates[:n], list(range(200, n)))[0]
    full = run(330)
    for cut in (255, 280, 305):       # each ends on a Friday, so the week's close is known
        part = run(cut)
        assert dates[cut - 1].dayofweek == 4
        for name in set(full) | set(part):
            assert [e for e in full.get(name, []) if e[0] < cut] == part.get(name, []), name


def test_gap_events_agree_with_gap_context():
    rng = np.random.default_rng(5)
    c = 100 + np.cumsum(rng.normal(0, 1.5, 260))
    h, l = c + rng.uniform(0, 1, 260), c - rng.uniform(0, 1, 260)
    ur, test, lost = ee.gap_events(h, l, c)
    for j in range(5, 260):
        ctx = dg.gap_context(h[:j + 1], l[:j + 1], c[:j + 1], None)["ctx"]
        assert (ur[j], test[j], lost[j]) == (ctx == "ur", ctx == "test", ctx == "lost"), j
    assert ur.any() and test.any() and lost.any()


def test_divergence_is_known_two_bars_after_the_swing():
    c = np.array([10, 9, 8, 9, 10, 9, 7, 8, 9, 10.0])
    ind = np.array([50, 40, 30, 40, 50, 45, 35, 45, 50, 55.0])
    assert np.nonzero(ee.swing_div(c, ind, "bull"))[0].tolist() == [8]
    assert not ee.swing_div(c, ind, "bear").any()


def test_the_3r_trim_and_the_engine_variants():
    n = 6
    o = [10, 10, 12, 13.5, 13, 12]
    h, l, c = [10, 11, 13.6, 13.6, 13, 12], [9.5, 9.8, 11.9, 12.9, 11.9, 9.0], [10, 10.9, 13.5, 13, 12, 9.5]
    nan = [np.nan] * n
    v, k, why = ee.engine(0, 10, 9, o, h, l, c, nan, nan, nan, ee.ENGINES["eng"])
    assert (k, why, v) == (5, "stop", 10)               # +3R moved the stop to the entry
    v, k, why = ee.engine(0, 10, 9, o, h, l, c, nan, nan, nan, ee.ENGINES["eng_t15"])
    assert v == pytest.approx(0.15 * 13 + 0.85 * 10)
    v, k, why = ee.engine(0, 10, 9, o, h, l, c, nan, nan, nan, ee.ENGINES["eng_nobe"])
    assert (v, why) == (9, "stop")


def test_next_open_fill_keeps_the_exit_and_the_stop():
    import entries_exits_report as rep
    T = pd.DataFrame({"entry": [10.0, 10, 10], "stop": [9.0, 9, 9], "atr": [0.0, 0, 0], "next_gap": [0.5, -1.2, 0.0], "r_s50a": [2.0, 2, 2]})
    got = rep.next_open(T)
    assert got[0] == pytest.approx(1.5 / 1.5) and np.isnan(got[1]) and got[2] == 2
    a = rep.ev(pd.DataFrame({"r_x": [3.0, -1, -1, -1], "year": [2022, 2022, 2023, 2023], "stop_atr": [1.0] * 4}), "x")
    assert (a["n"], a["win"], a["yp"], a["wy"]) == (4, 25, "1/2", -1)


def test_sizes_reads_one_build_per_list_size(tmp_path):
    import entries_exits_report as rep
    row = dict(sym="A", recent=True, now=True, e9_up=True, e21_up=True, stop_atr=0.5, days=4,
               r_s50a=2.0, r_eng=1.0, r_eng_v1=0.5, r_eng_no2c=1.5)
    df = pd.DataFrame([{**row, "setup": s, "year": y, "date": f"{y}-03-02", "j": y}
                       for s in ("any", "rec_e9_lod", "uar_pdl") for y in (2020, 2024)])
    (tmp_path / "top10").mkdir()
    df.to_pickle(tmp_path / "top10" / "trades.pkl")
    text = rep.sizes({10: tmp_path / "top10"})
    line = {ln.split(" | ")[0]: ln for ln in text.splitlines()}
    assert "+2.00 / +2.00 (1)" in line["| 9EMA reclaim, 1-10 closes under"]
    assert "+1.00 / +1.00 (1)" in line["| same, live engine"]
