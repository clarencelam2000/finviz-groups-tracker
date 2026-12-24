"""LEADER-EDGES (2026-12-24): scripts/leader_edges.py, the nightly read of three study edges (early emergence, ex-leader
comebacks, group 200-day slope rank). Synthetic arrays for each rule, then real rows from the study's panel
(tests/fixtures/leader_edges_rows.json, written by scripts/leader_greens/edges/parity_edges.py) checked against the study's
own answers. The full-panel parity run (2,000 emergence rows, 700 fallen-leader bars, every industry's slope and every
takeoff since 2018) is scripts/leader_greens/edges/parity_edges.py; when the panel is readable here it runs too."""
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import leader_edges as le  # noqa: E402
import theme_radar as tr  # noqa: E402
import validate_data as vd  # noqa: E402

FX = json.loads((ROOT / "tests" / "fixtures" / "leader_edges_rows.json").read_text())
PANEL = Path(os.environ.get("LG_ROOT", "/mnt/project-files/leader-greens")) / "panel" / "c.parquet"


def _days(n, start="2024-01-01"):
    return pd.bdate_range(start, periods=n)


# ── 1. early emergence ─────────────────────────────────────────────────────
def test_constants_equal_the_frozen_model():
    m = json.loads(le.EM_MODEL_JSON.read_text())
    assert [k for k, _, _ in le.EM_INPUTS] == list(m["points"])
    for k, cut, d in le.EM_INPUTS:
        assert (cut, d) == (m["points"][k]["cut"], m["points"][k]["dir"])
    assert le.EM_FLAG_POINTS == m["flag_points"] == 5 and le.EM_WATCH_POINTS == 4


def _em_name(n=504, vol=0.04, seed=1):
    """A volatile name that came from far down: a crash, then a steep climb in the last ~100 sessions."""
    rng = np.random.default_rng(seed)
    base = np.r_[np.linspace(100, 20, n - 120), np.linspace(20, 45, 120)]
    c = base * np.exp(rng.normal(0, vol, n))
    spy = np.linspace(400, 600, n)
    return c, np.full(n, 1e6), spy


def test_points_count_each_input_and_missing_reads_score_zero():
    x = {"rs": 75, "vol63": 3.0, "off_low252": 80, "rsl_dd252": -30, "rs_rise63": 40, "peers_rs90": 4}
    assert le.em_passes(x) == [1] * 6 and le.em_points(x) == 6
    y = {**x, "rs": 69, "rsl_dd252": -19.0, "peers_rs90": 2}
    assert le.em_passes(y) == [0, 1, 1, 0, 1, 0] and le.em_points(y) == 3
    z = {**x, "vol63": np.nan, "off_low252": np.nan}
    assert le.em_points(z) == 4                           # no read = no point, as the study
    assert 0 < le.em_logit_prob(x) < 1 and le.em_logit_prob(x) > le.em_logit_prob(y)


def test_gate_liquidity_rs_window_and_fresh():
    c, v, _ = _em_name()
    n = len(c)
    rs = np.r_[np.full(n - 63, np.nan), np.full(63, 75.0)]
    assert le.em_eligible(c, v, rs)
    assert not le.em_eligible(c, np.full(n, 1e4), rs)                     # $ volume under $20M
    assert not le.em_eligible(c, v, np.r_[rs[:-1], 90.0])                  # RS 90: already a leader
    assert not le.em_eligible(c, v, np.r_[rs[:-1], 39.0])                  # RS under 40
    rs2 = rs.copy()
    rs2[-40] = 91.0
    assert not le.em_eligible(c, v, rs2)                                   # RS 90+ within the last 63 sessions


def test_inputs_are_the_study_formulas():
    c, v, spy = _em_name()
    rs = np.r_[np.full(300, np.nan), np.linspace(30, 78, len(c) - 300)]
    x = le.em_inputs(c, v, rs, spy, [95, 92, 91, 50])
    lr = np.diff(np.log(c[-64:]))
    assert x["vol63"] == pytest.approx(np.std(lr, ddof=1) * 100)
    assert x["off_low252"] == pytest.approx((c[-1] / c[-252:].min() - 1) * 100)
    rl = c / spy
    assert x["rsl_dd252"] == pytest.approx((rl[-1] / rl[-252:].max() - 1) * 100)
    assert x["rs_rise63"] == pytest.approx(78 - rs[-63:].min())
    assert x["peers_rs90"] == 3
    assert le.em_inputs(c, v, rs, spy, [95, 95])["peers_rs90"] == 0      # fewer than 3 peers: 0


@pytest.mark.parametrize("i", range(len(FX["emergence"])))
def test_emergence_matches_the_study_on_real_rows(i):
    r = FX["emergence"][i]
    f = lambda k: np.array([np.nan if x is None else x for x in r[k]], float)  # noqa: E731
    got = le.em_signal(f("C"), f("V"), f("RS"), f("spy"), np.array(r["peers"], float))
    w = r["want"]
    for k in ("eligible", "points", "flag", "watch"):
        assert got[k] == w[k], (r["ticker"], r["date"], k)
    for k in ("rs", "vol63", "off_low252", "rsl_dd252", "rs_rise63", "peers_rs90", "prob"):
        assert (w[k] is None and not np.isfinite(got[k])) or got[k] == pytest.approx(w[k], rel=1e-3, abs=1e-3), k


def test_emergence_block_lists_flag_and_watch_only():
    n = 504
    idx = _days(n)
    c, v, spy = _em_name(n)
    rs_hist = np.r_[np.full(300, np.nan), np.full(n - 363, 35.0), np.linspace(35, 78, 63)]
    cols = {"AAA": c, "BBB": np.linspace(50, 60, n)}
    for k in ("P1", "P2", "P3"):
        cols[k] = np.linspace(20, 40, n)
    C = pd.DataFrame(cols, index=idx)
    V = pd.DataFrame(1e6, index=idx, columns=C.columns)
    R = pd.DataFrame({"AAA": rs_hist, "BBB": 60.0, "P1": 95.0, "P2": 95.0, "P3": 95.0}, index=idx)
    ind = {t: "Semis" for t in C.columns}
    H = C * 1.01
    H.iloc[-1, 0] = c[-1] * 1.02
    b = le.emergence(C, V, R, pd.Series(spy, index=idx), ind, H=H)
    assert b["date"] == idx[-1].strftime("%Y-%m-%d") and set(b["rules"]) >= {"cuts", "flag_points"}
    it = b["items"]["AAA"]
    assert it["p"] == sum(it["ok"]) >= 4 and len(it["x"]) == 6 and it["x"][5] == 3          # three peers at RS 95
    assert "BBB" not in b["items"] and b["n"]["eligible"] >= 1
    assert it["h"] == round(c[-1] * 1.02, 2)                                                # tonight's high
    assert le.emergence(C, V, R, pd.Series(spy, index=idx), ind)["items"]["AAA"]["h"] is None   # no H: null
    H.iloc[-1, 0] = np.nan                                                                  # no bar tonight: null
    assert le.emergence(C, V, R, pd.Series(spy, index=idx), ind, H=H)["items"]["AAA"]["h"] is None


# ── 2. fallen leader ───────────────────────────────────────────────────────
def _fallen(n=504, reclaim=True):
    """Leader run to a peak (RS 95 at closing highs), a 50% fall with RS 30, then a climb back over the 200SMA."""
    up = np.linspace(40, 200, 300)
    down = np.linspace(200, 100, 120)
    back = np.linspace(100, 190 if reclaim else 120, n - 420)
    c = np.r_[up, down, back]
    rs = np.r_[np.full(260, np.nan), np.full(40, 95.0), np.full(120, 30.0), np.linspace(30, 70, n - 420)]
    return c, np.full(n, 1e6), rs


def test_fallen_fires_once_on_the_first_200sma_reclaim():
    c, v, rs = _fallen()
    A = le.fl_arrays(c, v)
    s200 = A["s200"]
    t = next(k for k in range(421, len(c)) if c[k] > s200[k] and c[k - 1] <= s200[k - 1])
    s = le.fl_signal(c[:t + 1], v[:t + 1], rs[:t + 1])
    assert s["fires"] and s["trigger"] == "ma200" and s["ex_leader"] and s["depth"] == pytest.approx(0.5)
    later = le.fl_signal(c[:t + 2], v[:t + 2], rs[:t + 2])
    assert not later["fires"] and not later["armed"]                       # once per fall
    pre = le.fl_signal(c[:t], v[:t], rs[:t])
    assert pre["armed"] and not pre["fires"]                                # before the reclaim: armed


def test_fallen_needs_depth_lost_rs_and_a_leader_day():
    c, v, rs = _fallen()
    A = le.fl_arrays(c, v)
    t = next(k for k in range(421, len(c)) if c[k] > A["s200"][k] and c[k - 1] <= A["s200"][k - 1])
    s = le.fl_signal(c[:t + 1], v[:t + 1], np.where(np.isfinite(rs), np.maximum(rs, 55.0), np.nan)[:t + 1])
    assert not s["fires"]                                                   # RS never under 50
    s = le.fl_signal(c[:t + 1], v[:t + 1], np.minimum(rs, 85.0)[:t + 1])
    assert s["fires"] and not s["ex_leader"]                                # a never-leader (the study's control)
    shallow = np.r_[np.linspace(40, 200, 300), np.linspace(200, 140, 120), np.linspace(140, 230, 84)]
    assert not le.fl_signal(shallow, v, rs)["fires"]                       # a 30% fall


def test_fallen_rs80_cross_is_stage_two():
    c, v, rs = _fallen(reclaim=False)
    rs = rs.copy()
    rs[-1], rs[-2] = 82.0, 70.0
    s = le.fl_signal(c, v, rs)
    assert s["trigger"] == "rs80" and s["ex_leader"]


@pytest.mark.parametrize("i", range(len(FX["fallen"])))
def test_fallen_matches_the_study_on_real_rows(i):
    r = FX["fallen"][i]
    f = lambda k: np.array([np.nan if x is None else x for x in r[k]], float)  # noqa: E731
    got = le.fl_signal(f("C"), f("V"), f("RS"))
    assert got["trigger"] == r["want"]["trigger"] and got["ex_leader"] == r["want"]["ex_leader"]
    assert got["depth"] == pytest.approx(r["want"]["depth"], rel=1e-3)


def test_fallen_block_items_and_armed():
    c, v, rs = _fallen()
    idx = _days(len(c))
    A = le.fl_arrays(c, v)
    t = next(k for k in range(421, len(c)) if c[k] > A["s200"][k] and c[k - 1] <= A["s200"][k - 1])
    C = pd.DataFrame({"AAA": c[:t + 3], "BBB": c[:t - 2].tolist() + [c[t - 3]] * 5}, index=idx[:t + 3])
    V = pd.DataFrame(1e6, index=C.index, columns=C.columns)
    R = pd.DataFrame({"AAA": rs[:t + 3], "BBB": rs[:t + 3]}, index=C.index)
    b = le.fallen_leaders(C, V, R)
    it = b["items"]["AAA"]
    assert it["ma200"] == idx[t].strftime("%Y-%m-%d") and it["rs80"] is None and it["dep"] == 50.0
    assert "BBB" in b["armed"] and b["armed"]["BBB"]["gap"] > 0 and b["n_armed"] == 1
    assert "tape_up" not in b and b["rules"]["depth"] == le.FL_DEPTH                  # dropped: the radar has no QQQ read
    assert it["h"] is None and it["pe"] is None                                         # no highs given
    # with highs: tonight's high, and the 200-day trigger's tested entry (the first prior-day-high break within 20)
    H = C * 1.0 + 1.0
    O = C * 1.0
    H.iloc[t + 1, 0] = H.iloc[t, 0] - 5                                                  # no break the session after
    b = le.fallen_leaders(C, V, R, H=H, O=O)
    it = b["items"]["AAA"]
    assert it["h"] == round(H.iloc[-1, 0], 2) and b["armed"]["BBB"]["h"] == round(H.iloc[-1, 1], 2)
    assert it["pe"] == [idx[t + 2].strftime("%Y-%m-%d"), round(max(O.iloc[t + 2, 0], H.iloc[t + 1, 0]), 2), 0]
    H.iloc[t + 2, 0] = H.iloc[t + 1, 0] - 1                                              # no break yet: tonight's high, 18 left
    assert le.fallen_leaders(C, V, R, H=H, O=O)["items"]["AAA"]["pe"] == [None, round(H.iloc[-1, 0], 2), 18]


def test_fl_pdh_entry_window():
    d = [f"d{i}" for i in range(30)]
    H = np.r_[np.full(5, 10.0), np.full(25, 9.0)]                                       # no break after session 5
    assert le.fl_pdh_entry(H[:20], None, 4, d) == [None, 9.0, 4 + 20 - 19]               # 5 sessions left
    assert le.fl_pdh_entry(H, None, 4, d) == [None, None, 0]                            # 20 sessions passed: none
    H2 = H.copy()
    H2[24] = 9.5                                                                         # session 24 = t + 20: last in window
    assert le.fl_pdh_entry(H2, np.full(30, 9.2), 4, d) == ["d24", 9.2, 0]               # fill max(open, prior high)
    H2[24], H2[25] = 9.0, 9.5                                                            # t + 21: outside
    assert le.fl_pdh_entry(H2, None, 4, d) == [None, None, 0]
    H3 = H.copy()
    H3[7] = np.nan
    H3[8] = 9.5                                                                          # prior bar missing: not a break
    assert le.fl_pdh_entry(H3[:10], None, 4, d) == [None, 9.0, 15]


# ── 3. group slope ─────────────────────────────────────────────────────────
def test_group_index_is_the_compounded_median():
    c = np.array([[10, 20, 30], [11, 20, 33], [11, 22, np.nan]], float)
    idx = le.group_index(c)
    assert np.isnan(idx[0]) and idx[1] == pytest.approx(110) and idx[2] == pytest.approx(110 * 1.05)   # as the study: day 0 has no return


def test_takeoff_needs_63_sessions_outside_the_top():
    n = 80
    r = pd.DataFrame({"A": [0.5] * 70 + [0.95] * 10, "B": [0.95] * 10 + [0.5] * 60 + [0.95] * 10}, index=_days(n))
    ev = le.takeoffs(r)
    assert ev["A"].sum() == 1 and bool(ev["A"].iloc[70])
    assert ev["B"].sum() == 0                                               # in the top 61 sessions before: not 63 out
    # a session with no rank is not "outside" (2026-12-25 fix): C has no rank for its first 20 sessions
    r2 = pd.DataFrame({"C": [np.nan] * 20 + [0.5] * 50 + [0.95] * 10, "D": [np.nan] * 5 + [0.5] * 65 + [0.95] * 10},
                      index=_days(n))
    ev2 = le.takeoffs(r2)
    assert ev2["C"].sum() == 0                                              # only 50 ranked sessions before
    assert ev2["D"].sum() == 1 and bool(ev2["D"].iloc[70])                  # 65 ranked sessions before: takes off
    assert le.gs_zone(0.95) == "top" and le.gs_zone(0.75) == "strong" and le.gs_zone(0.1) == "weak" and le.gs_zone(0.5) == "middle"


def test_group_slope_block_ranks_within_each_kind_and_names_a_takeoff_top3():
    n = 400
    idx = _days(n)
    cols = {}
    # 10 industries of 5 names: G0 flat for 350 sessions then climbing hard (takes off), the rest gently rising
    for g in range(10):
        for m in range(5):
            if g == 0:
                cols[f"G{g}M{m}"] = np.r_[np.full(330, 50.0), np.linspace(50, 150, n - 330)] * (1 + 0.01 * m)
            else:
                cols[f"G{g}M{m}"] = np.linspace(50, 50 + 2 * g, n) * (1 + 0.01 * m)
    C = pd.DataFrame(cols, index=idx)
    V = pd.DataFrame(1e6, index=idx, columns=C.columns)
    R = pd.DataFrame({k: 60.0 + int(k[-1]) * 5 for k in C.columns}, index=idx)
    baskets = {"industry": {f"Ind{g}": [f"G{g}M{m}" for m in range(5)] for g in range(10)},
               "theme": {"T1": [f"G1M{m}" for m in range(5)], "T2": [f"G2M{m}" for m in range(5)]}}
    b = le.group_slope(C, V, R, baskets, recent=80)
    ind = b["kinds"]["industry"]
    assert len(ind) == 10 and ind["Ind0"][1] == 1.0 and ind["Ind9"][1] == 0.9
    assert b["kinds"]["theme"]["T2"][1] == 1.0 and b["kinds"]["theme"]["T1"][1] == 0.5
    t0 = [e for e in b["takeoff"] if e["g"] == "Ind0"]
    assert len(t0) == 1 and [x[0] for x in t0[0]["top"]] == ["G0M4", "G0M3", "G0M2"] and t0[0]["top"][0][1] == 80
    assert all(e["g"].startswith("Ind") for e in b["takeoff"])             # takeoffs: industries only (tested there)


# ── wiring ────────────────────────────────────────────────────────────────
def test_radar_blocks_never_fatal_and_waves_copy():
    idx = _days(30)
    C = pd.DataFrame({"AAA": np.linspace(10, 20, 30)}, index=idx)
    out = tr.leader_edges_blocks(C, C * 0 + 1e6, None, None, {"industry": {"X": ["AAA"]}})   # rs None: each block fails alone
    assert out == {} or set(out) <= {"emergence", "fallen", "group_slope"}
    w = tr.waves_payload({"schema": tr.SCHEMA, "generated_at": "z", "dates": [], "baskets": {},
                          "emergence": {"items": {}}, "fallen": {"items": {}}, "group_slope": {"kinds": {}}})
    assert "emergence" in w and "fallen" in w and "group_slope" not in w
    assert tr.SCHEMA >= 10


def test_validate_checks_emergence_items():
    base = {"dates": ["2026-12-18"], "baskets": {}}
    ok = {**base, "emergence": {"items": {"AAA": {"x": [1, 2, 3, 4, 5, 6], "ok": [1, 1, 1, 1, 1, 0]}}}}
    assert vd.check_radar_shape("w", ok) == []
    bad = {**base, "emergence": {"items": {"AAA": {"x": [1, 2], "ok": [1]}}}}
    assert "emergence items" in vd.check_radar_shape("w", bad)[0]


@pytest.mark.skipif(not PANEL.exists(), reason="the study's panel isn't readable here")
def test_full_panel_parity():
    sys.path.insert(0, str(ROOT / "scripts" / "leader_greens" / "edges"))
    import parity_edges
    bad_em, bad_fl = parity_edges.main(n=150, fixture=False)
    assert bad_em == 0 and bad_fl == 0
