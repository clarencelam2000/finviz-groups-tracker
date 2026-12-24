"""LEADER-HEALTH (2026-12-24): scripts/leader_health.py, the nightly read of top RS leaders in a 15% pullback.
Synthetic arrays for each rule, then real breaks from the study's panel (tests/fixtures/leader_health_events.json,
scripts/leader_greens/make_lh_fixture.py) rebuilt from their bars and checked against the study's own answers.
The full-panel check (all 4,989 breaks, flags and E5 equal) is scripts/leader_greens/parity_live.py.
The leader-health score (LH): synthetic rules, then parity with the score study's own code
(scripts/leader_greens/score/score_rules.py) on the same real events, at the break and every later session; the full-panel
check on every state row is scripts/leader_greens/parity_score.py."""
import csv
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import leader_health as lh  # noqa: E402
import theme_radar as tr  # noqa: E402

sys.path.insert(0, str(ROOT / "scripts" / "leader_greens" / "score"))
import score_rules  # noqa: E402

FX = json.loads((ROOT / "tests" / "fixtures" / "leader_health_events.json").read_text())


def _days(n, start="2024-01-01"):
    return pd.bdate_range(start, periods=n)


def _frame(c, h=None, l=None, v=None, o=None, tk="AAA"):
    idx = _days(len(c))
    df = lambda x: pd.DataFrame({tk: np.asarray(x, float)}, index=idx)  # noqa: E731
    c = np.asarray(c, float)
    return (df(c), df(c * 1.01 if h is None else h), df(c * 0.99 if l is None else l),
            df(np.full(len(c), 2e6) if v is None else v), df(c if o is None else o))


# ── the break ─────────────────────────────────────────────────────────────
def _run_up(n_up=300, top=200.0):
    return list(np.linspace(50, top, n_up))


def test_break_is_the_first_close_15pct_under_the_peak_after_a_qualifying_high():
    c = _run_up() + [190, 180, 171, 169.9, 160]          # 200 * 0.85 = 170: 169.9 is the break
    n = len(c)
    ev = lh.breaks(np.array(c), np.full(n, 95.0), np.ones(n, bool), pd.Series(c).rolling(252, min_periods=200).max().to_numpy())
    assert ev == [(303, 299, 299, 200.0)]                 # one break per qualifying run: 160 doesn't fire again


def test_no_break_without_rs_90_liquidity_or_within_126_sessions():
    c = np.array(_run_up() + [169.0])
    hi = pd.Series(c).rolling(252, min_periods=200).max().to_numpy()
    n = len(c)
    assert lh.breaks(c, np.full(n, 89.0), np.ones(n, bool), hi) == []            # RS under 90 at the high
    assert lh.breaks(c, np.full(n, 95.0), np.r_[np.ones(n - 1, bool), False], hi) == []   # not liquid at the break
    slow = np.array(_run_up() + [199.0] * 126 + [169.0])     # the drop comes 127 sessions after the last qualifying high
    hi2 = pd.Series(slow).rolling(252, min_periods=200).max().to_numpy()
    assert lh.breaks(slow, np.full(len(slow), 95.0), np.ones(len(slow), bool), hi2) == []


def test_a_new_qualifying_high_re_arms_it():
    c = _run_up() + [169.0, 180, 201, 210, 178.0]          # break, new high 210, then 15% under 210 = 178.5
    n = len(c)
    hi = pd.Series(c).rolling(252, min_periods=200).max().to_numpy()
    ev = lh.breaks(np.array(c), np.full(n, 95.0), np.ones(n, bool), hi)
    assert [e[0] for e in ev] == [300, 304] and ev[1][3] == 210


# ── flags, after-break reads and the tested entry ────────────────────────
def _F(c, h=None, l=None, v=None, o=None):
    return lh.frames(*_frame(c, h, l, v, o))


def test_flags_and_counts():
    c = np.r_[np.linspace(20, 200, 300), [169.0]]
    v = np.full(len(c), 1e6)
    v[-1] = 2.5e6                                           # heavy break day: 2.5x is over 2x
    F = _F(c, v=v)
    rs = np.full((len(c), 1), 95.0)
    fl = lh.flags_at(F, rs, len(c) - 1, 0, {})
    assert fl["g"][0] == 1 and fl["v"][0] > 10              # far above the 200SMA
    assert fl["g"][1] == 1                                 # up more than 30% in 126 sessions
    assert fl["g"][2] == 0 and fl["heavy"] == 1            # volume >= 2x
    assert fl["g"][3] is None and fl["v"][3] is None       # no industry: no read, counted as not green
    assert fl["n"] == 2 and fl["red"] == 2


def test_peer_rs_needs_three_others_and_leaves_itself_out():
    row = np.array([99.0, 80.0, 70.0, 60.0])
    assert lh.peer_rs(row, 0, {0: [0, 1, 2, 3]}) == 70.0
    assert math.isnan(lh.peer_rs(row, 0, {0: [0, 1, 2]}))


def test_failed_retest_and_ten_closes_under_the_50sma():
    up = list(np.linspace(50, 200, 300))
    down = [165 - i for i in range(8)]                     # 8 closes well under a 50SMA near 190
    c = np.array(up + down + [175.0] + [170.0] * 9)
    h = c * 1.005
    t = 300
    F = _F(c, h=h)
    s50 = F["s50"][:, 0]
    poke = len(up) + len(down)
    h[poke] = s50[poke] * 0.995                            # the high gets within 1% of the 50SMA, the close stays under
    F = _F(c, h=h)
    ab = lh.after_break(F, t, 0, len(c) - 1)
    assert ab["rt"] == poke
    assert ab["u50"] == t + 9 and ab["cu"] == len(c) - t


def test_tested_entry_watch_then_trigger_then_stop_or_exit():
    base = list(np.linspace(50, 200, 300)) + [169.0]
    c = np.array(base + [168.0, 167.0])
    lo, hi = c * 0.99, c * 1.01
    F = _F(c, h=hi, l=lo)
    t = 300
    ur = lh.ur_trade(F, t, 0, t)                           # break night: the next session's level is tonight's low
    assert ur == {"st": "watch", "lv": lh._sig(lo[t]), "left": 40}
    # session t+1 dips under the break day's low and trades back up to it: filled there; stop 0.1 ATR under its low
    lo2, hi2 = lo.copy(), hi.copy()
    lo2[t + 1], hi2[t + 1] = lo[t] - 2, lo[t] + 0.5
    F = _F(c, h=hi2, l=lo2)
    ur = lh.ur_trade(F, t, 0, t + 1)
    a = F["atr"][t + 1, 0]
    assert ur["k"] == t + 1 and ur["e"] == lh._sig(lo[t]) and ur["st"] == "open"
    assert ur["s"] == lh._sig(lo2[t + 1] - 0.1 * a) and ur["sa"] == round((lo[t] - (lo2[t + 1] - 0.1 * a)) / a, 2)
    # the next session gaps under the stop: filled at the open, R below -1
    o = c.copy()
    lo2[t + 2] = ur["s"] - 3
    o[t + 2] = ur["s"] - 2
    F = _F(c, h=hi2, l=lo2, o=o)
    st = lh.ur_trade(F, t, 0, t + 2)
    assert st["st"] == "stopped" and st["x"] == t + 2 and st["r"] < -1


def test_no_trigger_in_40_sessions_is_none():
    c = np.array(list(np.linspace(50, 200, 300)) + [169.0] + [169.0 + i * 0.5 for i in range(41)])
    lo = c * 0.99
    lo[301:] = np.maximum.accumulate(lo[301:])             # every low at or above the one before: no undercut
    F = _F(c, l=lo)
    assert lh.ur_trade(F, 300, 0, 341)["st"] == "none"


# ── the nightly block ─────────────────────────────────────────────────────
def test_block_lists_a_pullback_and_moves_it_to_gone_on_a_new_high():
    c = list(np.linspace(50, 200, 300)) + [169.0, 172, 175]
    C, H, L, V, O = _frame(c)
    rs = pd.DataFrame(95.0, index=C.index, columns=C.columns)
    b = lh.leader_health(C, H, L, V, rs, {}, O=O)
    it = b["items"]["AAA"]
    assert it["bd"] == C.index[300].strftime("%Y-%m-%d") and it["ses"] == 2 and it["n"] == 2 and it["dep"] == -12.5
    assert set(b["rules"]) >= {"depth", "g1_s200_pct", "live_from"}
    c2 = c + [201.0]
    C, H, L, V, O = _frame(c2)
    b2 = lh.leader_health(C, H, L, V, rs.reindex(C.index).fillna(95.0), {}, O=O)
    assert b2["items"] == {} and b2["gone"]["AAA"]["why"] == "resumed"
    assert b2["gone"]["AAA"]["last"] == C.index[302].strftime("%Y-%m-%d")
    c3 = c2 + [205.0] * lh.LH_GONE_SESSIONS
    C, H, L, V, O = _frame(c3)
    assert lh.leader_health(C, H, L, V, rs.reindex(C.index).fillna(95.0), {}, O=O)["gone"] == {}


def test_block_ages_out_after_126_sessions():
    c = list(np.linspace(50, 200, 300)) + [169.0] * 128
    C, H, L, V, O = _frame(c)
    rs = pd.DataFrame(95.0, index=C.index, columns=C.columns)
    b = lh.leader_health(C, H, L, V, rs, {}, O=O)
    assert b["items"] == {} and b["gone"]["AAA"]["why"] == "aged"


# ── the live record ───────────────────────────────────────────────────────
def test_signal_rows_log_breaks_from_live_from_and_their_entries_once(tmp_path):
    c = list(np.linspace(50, 200, 300)) + [169.0, 168, 170]
    C, H, L, V, O = _frame(c)
    L.iloc[301, 0] = L.iloc[300, 0] - 2                     # the U&R the session after the break
    H.iloc[301, 0] = L.iloc[300, 0] + 1
    rs = pd.DataFrame(95.0, index=C.index, columns=C.columns)
    bd = C.index[300].strftime("%Y-%m-%d")
    assert lh.signal_rows(C, H, L, V, rs, {}, set(), "x", live_from="2099-01-01", O=O) == []
    rows = lh.signal_rows(C, H, L, V, rs, {}, set(), "now", live_from=bd, O=O)
    assert [r[0] for r in rows] == ["break", "ur"] and all(len(r) == len(lh.LH_SIGNAL_COLS) for r in rows)
    row = dict(zip(lh.LH_SIGNAL_COLS, rows[1]))
    assert row["break_date"] == bd and row["date"] == C.index[301].strftime("%Y-%m-%d") and row["entry"] == lh._sig(L.iloc[300, 0])
    p = tmp_path / "s.csv"
    assert lh.append_signals(rows, p) == 2
    have = {(r["kind"], r["break_date"], r["ticker"]) for r in lh.read_signals(p)}
    assert lh.signal_rows(C, H, L, V, rs, {}, have, "later", live_from=bd, O=O) == []
    with p.open() as f:
        assert next(csv.reader(f)) == lh.LH_SIGNAL_COLS


def test_score_counts_open_trades_apart_and_waits_for_120_sessions():
    c = list(np.linspace(50, 200, 300)) + [169.0, 168]     # the U&R triggers on the last session: the trade is open
    C, H, L, V, O = _frame(c)
    L.iloc[301, 0] = L.iloc[300, 0] - 2
    H.iloc[301, 0] = L.iloc[300, 0] + 1
    rs = pd.DataFrame(95.0, index=C.index, columns=C.columns)
    bd = C.index[300].strftime("%Y-%m-%d")
    rows = [{k: str(v) for k, v in zip(lh.LH_SIGNAL_COLS, r)} for r in lh.signal_rows(C, H, L, V, rs, {}, set(), "n", live_from=bd, O=O)]
    assert [r["kind"] for r in rows] == ["break", "ur"]
    s = lh.score(rows, C, L, O)
    assert s["breaks"] == 1 and s["by"]["2"] == {"n": 1, "hit": 0, "miss": 0, "open": 1, "final": 0, "not_final": 0,
                                                 "n_full": 0, "hit_full": 0, "f_full": 0, "final_full": 0}
    assert s["trades"]["closed"] == {"n": 0} and s["trades"]["open"] == 1 and s["trades"]["open_r"][0] != 0   # never 0R
    # later: a close under the 50SMA ends the trade (closed, EV notes), then a close above the old peak = a new high
    c2 = c + [170.0, 205.0]
    C, H, L, V, O = _frame(c2)
    L.iloc[301, 0], H.iloc[301, 0] = L.iloc[300, 0] - 2, L.iloc[300, 0] + 1
    s = lh.score(rows, C, L, O)
    assert s["by"]["2"]["hit"] == 1 and s["by"]["2"]["open"] == 0
    assert s["by"]["2"]["n_full"] == 0 and s["bad"] == 0     # a hit at once, but not yet in the full-window rate
    assert s["trades"]["open"] == 0 and s["trades"]["closed"]["n"] == 1 and "win" in s["trades"]["closed"]
    assert lh.score(rows + [{**rows[0], "ticker": "ZZZ"}], C, L, O)["nobars"] == 1


def _one_break(extra):
    """A break at session 300 and the U&R at 301, then `extra` closes."""
    c = list(np.linspace(50, 200, 300)) + [169.0, 168] + list(extra)
    C, H, L, V, O = _frame(c)
    L.iloc[301, 0] = L.iloc[300, 0] - 2
    H.iloc[301, 0] = L.iloc[300, 0] + 1
    rs = pd.DataFrame(95.0, index=C.index, columns=C.columns)
    return C, H, L, V, O, rs, C.index[300].strftime("%Y-%m-%d")


def test_live_rate_counts_only_breaks_with_the_full_window():
    # a new high 10 sessions after the break, read 130 sessions on: in the full-window rate
    C, H, L, V, O, rs, bd = _one_break([170.0] * 8 + [205.0] + [190.0] * 120)
    rows = [{k: str(v) for k, v in zip(lh.LH_SIGNAL_COLS, r)} for r in
            lh.signal_rows(C, H, L, V, rs, {}, set(), "n", live_from=bd, O=O, catch_up_all=True)]
    g = lh.score(rows, C, L, O)["by"]["2"]
    assert (g["hit"], g["n_full"], g["hit_full"], g["f_full"]) == (1, 1, 1, 0)
    # no new high, 125 sessions on: a miss, in the full-window rate as 0 of 1
    C, H, L, V, O, rs, bd = _one_break([170.0] * 125)
    rows = [{k: str(v) for k, v in zip(lh.LH_SIGNAL_COLS, r)} for r in
            lh.signal_rows(C, H, L, V, rs, {}, set(), "n", live_from=bd, O=O, catch_up_all=True)]
    g = lh.score(rows, C, L, O)["by"]["2"]
    assert (g["hit"], g["miss"], g["n_full"], g["hit_full"]) == (0, 1, 1, 0)


def test_signal_rows_log_only_fresh_breaks_unless_first_run():
    C, H, L, V, O, rs, bd = _one_break([170.0] * 5)          # the break is 6 sessions before the last one
    assert lh.LH_CATCHUP == 3
    assert lh.signal_rows(C, H, L, V, rs, {}, set(), "n", live_from=bd, O=O) == []   # appeared in the past: not logged
    rows = lh.signal_rows(C, H, L, V, rs, {}, set(), "n", live_from=bd, O=O, catch_up_all=True)
    assert [r[0] for r in rows] == ["break", "ur"]           # the first run catches up once
    C, H, L, V, O, rs, bd = _one_break([170.0] * 2)           # 3 sessions back: a missed night or two is caught up
    assert [r[0] for r in lh.signal_rows(C, H, L, V, rs, {}, set(), "n", live_from=bd, O=O)] == ["break", "ur"]
    # a break logged earlier still gets its tested fill logged when the fill is fresh
    c = list(np.linspace(50, 200, 300)) + [169.0, 170, 171, 172, 173, 174, 175]   # rising: no U&R until we make one
    C, H, L, V, O = _frame(c)
    L.iloc[306, 0], H.iloc[306, 0] = L.iloc[305, 0] - 2, L.iloc[305, 0] + 1
    rs = pd.DataFrame(95.0, index=C.index, columns=C.columns)
    bd = C.index[300].strftime("%Y-%m-%d")
    assert lh.signal_rows(C, H, L, V, rs, {}, set(), "n", live_from=bd, O=O) == []          # 6 sessions old, not logged
    rows = lh.signal_rows(C, H, L, V, rs, {}, {("break", bd, "AAA")}, "n", live_from=bd, O=O)
    assert [r[0] for r in rows] == ["ur"] and rows[0][1] == C.index[306].strftime("%Y-%m-%d")


def test_score_skips_a_bad_row_and_counts_it():
    C, H, L, V, O, rs, bd = _one_break([170.0, 205.0])
    rows = [{k: str(v) for k, v in zip(lh.LH_SIGNAL_COLS, r)} for r in
            lh.signal_rows(C, H, L, V, rs, {}, set(), "n", live_from=bd, O=O)]
    bad = [{**rows[1], "atr": ""}, {**rows[0], "peak": "None"}]
    s = lh.score(rows + bad, C, L, O)
    assert s["bad"] == 2 and s["breaks"] == 1 and s["trades"]["closed"]["n"] == 1


def test_append_signals_writes_blank_not_none_and_marks_the_first_run(tmp_path):
    p = tmp_path / "s.csv"
    assert lh.append_signals([], p) == 0 and p.exists()        # the header alone: the first run's catch-up is done
    assert lh.read_signals(p) == []
    row = ["ur", "2026-12-22", "AAA", "2026-12-21", "2026-12-01", 100.0, 85.0, -15.0, 1, 1, 1, 1, 4, 0, 0, 12.0, 40.0,
           1.2, 80.0, 95, 86.0, 84.0, None, 2.0, 3, 2, "x"]
    assert lh.append_signals([row], p) == 1
    assert lh.read_signals(p)[0]["stop_atr"] == ""


def test_radar_block_keeps_the_card_when_the_live_tally_fails(monkeypatch):
    c = list(np.linspace(50, 200, 300)) + [169.0, 172]
    C, H, L, V, O = _frame(c, tk="AAA")
    bars = {"AAA": pd.DataFrame({"close": C["AAA"], "high": H["AAA"], "low": L["AAA"], "volume": V["AAA"], "open": O["AAA"]})}
    rs = pd.DataFrame(95.0, index=C.index, columns=C.columns)

    def boom(*a, **k):
        raise ValueError("bad row")
    monkeypatch.setattr(lh, "score", boom)
    out = tr.leader_health_block(C, V, bars, rs, {"Semis": ["AAA"]}, logged=[], logged_at="z")
    assert "AAA" in out["leader_health"]["items"] and "live" not in out["leader_health"] and "_lh_new" in out


# ── real breaks from the study ────────────────────────────────────────────
@pytest.mark.parametrize("ev", FX["events"], ids=[f"{e['ticker']}@{e['break']}" for e in FX["events"]])
def test_real_break_matches_the_study(ev):
    tk, back, w = ev["ticker"], FX["back"], ev["want"]
    idx = pd.to_datetime(ev["dates"])
    df = lambda k: pd.DataFrame({tk: np.array(ev[k], float)}, index=idx)  # noqa: E731
    F = lh.frames(df("c"), df("h"), df("l"), df("v"), df("o"))
    rs = np.array(ev["rs"], float)
    got = lh.breaks(F["c"][:, 0], rs, F["liq"][:, 0], F["hi"][:, 0])
    hit = [g for g in got if g[0] == back]
    assert hit and abs(hit[0][3] - w["peak"]) < 1e-3 * w["peak"]
    # three peers whose RS is the study's peer median at the break
    R = np.column_stack([rs] + [np.full(len(rs), ev["peer_rs"])] * 3)
    fl = lh.flags_at(F, R, back, 0, {0: [0, 1, 2, 3]})
    assert fl["v"][0] == pytest.approx(w["s200_pct"], abs=0.06) and fl["v"][1] == pytest.approx(w["ret126"], abs=0.06)
    assert fl["v"][2] == pytest.approx(w["vol_x"], abs=0.006) and fl["n"] == w["n"]
    ur = lh.ur_trade(F, back, 0, len(idx) - 1)
    assert ur["k"] - back == w["e5_lag"] and ur["sa"] == pytest.approx(w["e5_stop_atr"], abs=0.006)
    assert ur["r"] == pytest.approx(w["e5_r"], abs=0.01) and {"stop": "stopped", "ma": "exit"}[w["e5_why"]] == ur["st"]


# ── wiring in theme_radar ─────────────────────────────────────────────────
def test_radar_block_and_waves_copy():
    c = list(np.linspace(50, 200, 300)) + [169.0, 172]
    C, H, L, V, O = _frame(c, tk="AAA")
    bars = {"AAA": pd.DataFrame({"close": C["AAA"], "high": H["AAA"], "low": L["AAA"], "volume": V["AAA"], "open": O["AAA"]})}
    rs = pd.DataFrame(95.0, index=C.index, columns=C.columns)
    out = tr.leader_health_block(C, V, bars, rs, {"Semis": ["AAA"]}, logged=[], logged_at="z")
    assert "AAA" in out["leader_health"]["items"] and out["leader_health"]["live"]["breaks"] == 0   # live from 2026-12-21
    assert tr.waves_payload({"schema": tr.SCHEMA, "generated_at": "z", "dates": [], "baskets": {},
                             "leader_health": out["leader_health"]})["leader_health"] is out["leader_health"]
    assert tr.SCHEMA >= 9


def test_bars_from_chart_keeps_the_open():
    ts = [1735828200, 1735914600]
    payload = {"chart": {"result": [{"timestamp": ts, "indicators": {"quote": [
        {"close": [10.0, 11.0], "volume": [1, 2], "high": [10.5, 11.5], "low": [9.5, 10.5], "open": [9.8, 10.9]}]}}]}}
    df = tr.bars_from_chart(payload)
    assert list(df["open"]) == [9.8, 10.9]


# ── the leader-health score ───────────────────────────────────────────────
def test_lh_score_rules_and_range():
    assert (lh.LH_SCORE_MIN, lh.LH_SCORE_MAX) == (sum(p for p in lh.LH_SCORE_POINTS if p < 0), sum(p for p in lh.LH_SCORE_POINTS if p > 0))
    c = np.r_[np.linspace(50, 200, 300), [190.0]]           # far above the 200SMA and above the 50SMA
    F = _F(c)
    rs = np.full((len(c), 4), 95.0)
    rs[:, 1:] = 80.0                                        # peers' median 80 >= 75
    i = len(c) - 1
    out = lh.lh_score(F, rs, i, 0, {0: [0, 1, 2, 3]})
    assert out["si"] == [1, 1, 1, 0, 0] and out["sc"] == 3 and out["sv"][1] == 80
    rs[:, 1:] = 70.0
    rs[i, 0] = 79.0                                         # weak peers, RS under 80
    assert lh.lh_score(F, rs, i, 0, {0: [0, 1, 2, 3]})["si"] == [1, 0, 1, 0, 1]
    assert lh.lh_score(F, rs, i, 0, {})["si"][1] == 0       # no industry: no read, 0 points
    low = np.r_[np.linspace(200, 100, 300), [80.0]]         # under both averages, RS weak: the bottom
    rs2 = np.full((len(low), 1), 50.0)
    assert lh.lh_score(_F(low), rs2, len(low) - 1, 0, {}) == {"sc": -2, "si": [0, 0, 0, 1, 1], "sv": [lh._rd((80 / _F(low)["s200"][-1, 0] - 1) * 100), None, lh._rd((80 / _F(low)["s50"][-1, 0] - 1) * 100)]}
    # exactly 10% above the 200SMA counts (>=), unlike G1 (more than 10%)
    G = {"c": np.array([[110.0]]), "s50": np.array([[120.0]]), "s200": np.array([[100.0]])}
    assert lh.lh_score(G, np.array([[90.0]]), 0, 0, {})["si"][0] == 1


def _fixture_frames(ev):
    """The event's bars plus three flat, illiquid peers whose RS is the study's peer median at the break."""
    tk = ev["ticker"]
    idx = pd.to_datetime(ev["dates"])
    cols = [tk, "P1", "P2", "P3"]
    def fr(k, flat):  # noqa: E306
        return pd.DataFrame({c: (np.array(ev[k], float) if c == tk else np.full(len(idx), flat)) for c in cols}, index=idx)
    C, H, L, O, V = fr("c", 10.0), fr("h", 10.0), fr("l", 10.0), fr("o", 10.0), fr("v", 0.0)
    rs = pd.DataFrame({c: (np.array(ev["rs"], float) if c == tk else np.full(len(idx), ev["peer_rs"])) for c in cols}, index=idx)
    return C, H, L, V, O, rs, {c: "Ind" for c in cols}


@pytest.mark.parametrize("ev", FX["events"], ids=[f"{e['ticker']}@{e['break']}" for e in FX["events"]])
def test_lh_score_matches_the_study_code_every_session(ev):
    """The nightly block's score, at the break and on each later listed session, equals score_rules.leader_health (the
    score study's portable code, self-checked against its state rows) on the same bars."""
    C, H, L, V, O, rs, ind = _fixture_frames(ev)
    tk, back = ev["ticker"], FX["back"]
    a = lambda k: np.array(ev[k], float)  # noqa: E731
    pm = np.full(len(C), ev["peer_rs"])
    checked = 0
    for end in range(back, len(C)):
        want = score_rules.leader_health(a("o")[:end + 1], a("h")[:end + 1], a("l")[:end + 1], a("c")[:end + 1],
                                         a("v")[:end + 1], a("rs")[:end + 1], pm[:end + 1])
        b = lh.leader_health(C.iloc[:end + 1], H.iloc[:end + 1], L.iloc[:end + 1], V.iloc[:end + 1], rs.iloc[:end + 1], ind,
                             O=O.iloc[:end + 1])
        it = b["items"].get(tk)
        assert bool(want.get("in_pullback")) == (it is not None), end
        if it is None:
            continue
        assert it["sc"] == want["score"] and it["ses"] == want["days_since_break"] and it["n"] == want["greens4"], end
        assert it["si"] == [int(want["inputs"][k]) for k in ("lh_200_far", "lh_peers", "lh_above50", "lh_below200", "lh_rs_weak")]
        if it["ses"] == 0:
            assert it["sb"] == it["sc"]
        checked += 1
    assert checked >= 1


def test_score_rules_points_equal_the_app_constants():
    assert tuple(score_rules.LH_POINTS.values()) == lh.LH_SCORE_POINTS
    card = json.loads((ROOT / "knowledge" / "leader_greens" / "lh_score_card_table.json").read_text())
    rules = [card["inputs"][k]["rule"] for k in ("lh_200_far", "lh_peers", "lh_above50", "lh_below200", "lh_rs_weak")]
    assert "1.10 * SMA200" in rules[0] and f">= {lh.LH_SCORE_PEER_RS}" in rules[1] and f"< {lh.LH_SCORE_RS_WEAK}" in rules[4]
    assert [card["inputs"][k]["points"] for k in ("lh_200_far", "lh_peers", "lh_above50", "lh_below200", "lh_rs_weak")] == list(lh.LH_SCORE_POINTS)


def test_signal_rows_and_live_tally_carry_the_score():
    c = list(np.linspace(50, 200, 300)) + [169.0, 168, 170]
    C, H, L, V, O = _frame(c)
    L.iloc[301, 0] = L.iloc[300, 0] - 2
    H.iloc[301, 0] = L.iloc[300, 0] + 1
    rs = pd.DataFrame(95.0, index=C.index, columns=C.columns)
    bd = C.index[300].strftime("%Y-%m-%d")
    rows = [dict(zip(lh.LH_SIGNAL_COLS, r)) for r in lh.signal_rows(C, H, L, V, rs, {}, set(), "n", live_from=bd, O=O)]
    F = lh.frames(C, H, L, V, O)
    want_b = lh.lh_score(F, rs.to_numpy(float), 300, 0, {})["sc"]
    assert rows[0]["lh_break"] == want_b and rows[0]["lh_entry"] == ""
    assert rows[1]["lh_break"] == want_b and rows[1]["lh_entry"] == lh.lh_score(F, rs.to_numpy(float), 300, 0, {})["sc"]  # fill at 301
    blk = lh.leader_health(C, H, L, V, rs, {}, O=O)["items"]["AAA"]
    assert blk["sb"] == want_b and blk["ur"]["se"] == want_b and "sc" in blk and len(blk["si"]) == 5
    s = lh.score([{k: str(v) for k, v in r.items()} for r in rows], C, L, O)
    assert s["by_lh"][str(want_b)]["n"] == 1 and s["trades_lh"][str(want_b)]["n"] + s["trades_lh"][str(want_b)]["open"] == 1
    old = [{**{k: str(v) for k, v in r.items()}, "lh_break": "", "lh_entry": ""} for r in rows]   # a row with no score
    assert "na" in lh.score(old, C, L, O)["by_lh"]
