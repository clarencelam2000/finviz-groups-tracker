"""Tests for scripts/theme_radar.py (THEME-RADAR) — pure scan logic, no network."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import theme_radar as tr  # noqa: E402


def _dates(n):
    return pd.bdate_range("2025-01-02", periods=n)


def _frame(cols, n=200, close=100.0, vol=2_000_000.0):
    idx = _dates(n)
    C = pd.DataFrame({c: np.full(n, close) for c in cols}, index=idx)
    V = pd.DataFrame({c: np.full(n, vol) for c in cols}, index=idx)
    return C, V


def test_bars_from_chart_parses_and_drops_null_closes():
    payload = {"chart": {"result": [{"timestamp": [1733148000, 1733234400, 1733320800],
                                     "indicators": {"quote": [{"close": [10.0, None, 11.0],
                                                               "volume": [100, 200, None]}]}}]}}
    df = tr.bars_from_chart(payload)
    assert list(df["close"]) == [10.0, 11.0]
    assert np.isnan(df["volume"].iloc[-1])


def test_bars_from_chart_bad_payload_is_none():
    assert tr.bars_from_chart({}) is None
    assert tr.bars_from_chart({"chart": {"result": []}}) is None


def test_bars_from_chart_missing_volume_keeps_closes():
    payload = {"chart": {"result": [{"timestamp": [1733148000],
                                     "indicators": {"quote": [{"close": [5.0]}]}}]}}
    df = tr.bars_from_chart(payload)
    assert df["close"].iloc[0] == 5.0 and np.isnan(df["volume"].iloc[0])


def test_burst_needs_liquidity_gain_and_21ema():
    C, V = _frame(["A", "B", "C"])
    # flat at 100 for 196 sessions, then +5% over the last 3 → above EMA21 and >= 4% in 3 sessions
    for c in C:
        C.loc[C.index[-3:], c] = [101.0, 103.0, 105.0]
    V["B"] = 100_000.0           # $10M/day: below the $100M floor
    C.loc[C.index[-3:], "C"] = [100.5, 101.0, 103.0]  # +3%: below BURST_PCT
    f = tr.name_flags(C, V)
    last = C.index[-1]
    assert bool(f["burst"].at[last, "A"])
    assert not bool(f["burst"].at[last, "B"])
    assert not bool(f["burst"].at[last, "C"])


def test_burst_false_below_21ema():
    C, V = _frame(["A"])
    C.loc[C.index[-30:], "A"] = np.linspace(150, 100, 30)  # steep drop: EMA21 ~15 above price
    C.loc[C.index[-1], "A"] = C["A"].iloc[-4] * 1.05
    f = tr.name_flags(C, V)
    assert f["_r3"].iloc[-1]["A"] >= 4
    assert not bool(f["burst"].iloc[-1]["A"])


def test_leading_mediocre_lagging():
    n = 200
    C, V = _frame(["UP", "DOWN", "MID"], n=n)
    C["UP"] = np.linspace(50, 150, n)
    C["DOWN"] = np.linspace(150, 50, n)
    # rose for long, dropped sharply at the end: below the 50EMA, still above the 150EMA
    C["MID"] = np.r_[np.linspace(50, 150, n - 10), np.full(10, 118.0)]
    f = tr.name_flags(C, V)
    d = C.index[-1]
    rows = tr.name_rows(f, d)
    assert rows["UP"][5] == "L" and rows["DOWN"][5] == "G" and rows["MID"][5] == "M"


def test_list_blank_before_150ema_ready():
    C, V = _frame(["A"], n=100)
    f = tr.name_flags(C, V)
    assert tr.name_rows(f, C.index[-1])["A"][5] == ""


def test_bonde_and_surge():
    C, V = _frame(["A", "B"])
    C.loc[C.index[-10:], "A"] = np.linspace(101, 116, 10)  # +16% over 10 sessions
    V.loc[V.index[-1], "B"] = 5_000_000.0                  # 2.5x average volume...
    C.loc[C.index[-1], "B"] = 101.0                        # ...on an up close
    f = tr.name_flags(C, V)
    d = C.index[-1]
    assert bool(f["bonde"].at[d, "A"]) and not bool(f["bonde"].at[d, "B"])
    assert bool(f["surge"].at[d, "B"])
    # same volume on a down close is not a surge
    C.loc[C.index[-1], "B"] = 99.0
    assert not bool(tr.name_flags(C, V)["surge"].at[d, "B"])


def test_surge_average_excludes_today():
    C, V = _frame(["A"])
    V.loc[V.index[-1], "A"] = 4_000_000.0  # exactly 2x the prior average
    C.loc[C.index[-1], "A"] = 101.0
    f = tr.name_flags(C, V)
    assert f["_vr"].iloc[-1]["A"] == pytest.approx(2.0)
    assert bool(f["surge"].iloc[-1]["A"])


def test_basket_counts_and_index():
    C, V = _frame(["A", "B", "C"])
    for c in ("A", "B"):
        C.loc[C.index[-3:], c] = [101.0, 103.0, 105.0]
    f = tr.name_flags(C, V)
    dates = C.index[-5:]
    out = tr.basket_counts(f, ["A", "B", "C"], dates)
    assert out["burst"] == [0, 0, 0, 0, 2]
    assert out["n"] == [3] * 5
    idx = tr.basket_index(C, ["A", "B", "C"], dates)
    # Median of each day's moves: A and B up, C flat → the index follows A/B (100 → 105).
    assert idx[0] == 100.0 and idx[-1] == pytest.approx(105.0, abs=0.05)


def test_basket_index_ignores_one_bad_bar():
    """An unadjusted reverse split (×43 overnight, as SPWR on 2026-11-18) must not move the basket."""
    C, _ = _frame(["A", "B", "C", "D", "E"])
    C.loc[C.index[-1], "E"] = 100.0 * 43
    idx = tr.basket_index(C, list("ABCDE"), C.index[-5:])
    assert idx[-1] == 100.0


def test_build_payload_shape_and_min_names():
    C, V = _frame(["A", "B", "C", "D"])
    bars = {s: pd.DataFrame({"close": C[s], "volume": V[s]}) for s in C}
    baskets = {"industry": {"Big": ["A", "B", "C"], "Tiny": ["D"]}, "theme": {"T": ["A", "B", "C", "ZZZ"]}}
    p = tr.build_payload(baskets, bars, sessions=20, generated_at="x", symbols_total=5)
    assert p["coverage"] == {"symbols": 5, "priced": len(bars)}
    assert p["schema"] == tr.SCHEMA and len(p["dates"]) == 20
    assert set(p["baskets"]["industry"]) == {"Big"}          # Tiny has < MIN_BASKET_NAMES
    assert p["baskets"]["theme"]["T"]["members"] == ["A", "B", "C"]
    for k in tr.COUNT_KEYS + ("n", "lead_n", "tt_n", "idx"):
        assert len(p["baskets"]["industry"]["Big"][k]) == 20
    assert set(p["names"]) == {"A", "B", "C", "D"}
    assert len(p["names"]["A"]) == len(p["name_fields"])
    json.dumps(p)  # serialisable


def test_fetch_one_uses_cache_and_retries(tmp_path):
    calls = []

    def flaky(url):
        calls.append(url)
        if len(calls) < 2:
            raise OSError("boom")
        return {"chart": {"result": []}}

    got = tr.fetch_one("ABC", get_json=flaky, cache_dir=tmp_path, sleep=lambda s: None)
    assert got == {"chart": {"result": []}} and len(calls) == 2
    assert (tmp_path / "ABC.json").exists()
    assert tr.fetch_one("ABC", get_json=lambda u: 1 / 0, cache_dir=tmp_path) == got


def test_fetch_one_gives_up():
    assert tr.fetch_one("ABC", get_json=lambda u: 1 / 0, sleep=lambda s: None) is None


# ── RADAR-YAHOO: polite fetching ────────────────────────────────────────────
import urllib.error  # noqa: E402


def _http_err(code, retry_after=None):
    hdrs = {"Retry-After": retry_after} if retry_after else {}
    return urllib.error.HTTPError("u", code, "x", hdrs, None)


class _FakeClock:
    def __init__(self):
        self.t = 0.0
        self.slept = []

    def clock(self):
        return self.t

    def sleep(self, s):
        self.slept.append(s)
        self.t += s


def test_throttle_spaces_requests():
    fc = _FakeClock()
    th = tr.Throttle(gap=0.5, jitter=0, clock=fc.clock, sleep=fc.sleep)
    for _ in range(3):
        th.wait()
    assert fc.slept == [0.5, 0.5]


def test_fetch_one_does_not_retry_404():
    calls = []

    def gone(url):
        calls.append(url)
        raise _http_err(404)

    th = tr.Throttle(gap=0, jitter=0, sleep=lambda s: None)
    assert tr.fetch_one("OLD", get_json=gone, throttle=th, sleep=lambda s: None) is None
    assert len(calls) == 1 and th.not_found == 1 and th.limited == 0


def test_rate_limit_pauses_everyone_with_retry_after():
    fc = _FakeClock()
    th = tr.Throttle(gap=0, jitter=0, clock=fc.clock, sleep=fc.sleep)
    calls = []

    def limited_once(url):
        calls.append(url)
        if len(calls) == 1:
            raise _http_err(429, retry_after="7")
        return {"ok": 1}

    assert tr.fetch_one("A", get_json=limited_once, throttle=th, sleep=fc.sleep) == {"ok": 1}
    assert th.limited == 1 and fc.slept == [7.0]


def test_rate_limit_abort_stops_all_requests():
    th = tr.Throttle(gap=0, jitter=0, sleep=lambda s: None)
    calls = []

    def always_429(url):
        calls.append(url)
        raise _http_err(429, retry_after="1")

    for sym in ("A", "B", "C", "D"):
        tr.fetch_one(sym, get_json=always_429, throttle=th, sleep=lambda s: None)
    assert th.aborted and len(calls) == tr.RATE_LIMIT_ABORT
    calls.clear()
    assert tr.fetch_one("E", get_json=always_429, throttle=th) is None and calls == []


def test_waves_payload_keeps_only_burst_counts():
    p = {"schema": 2, "generated_at": "g", "coverage": {"symbols": 10, "priced": 9},
         "dates": ["2026-12-10", "2026-12-11"],
         "baskets": {"industry": {"X": {"burst": [0, 3], "lead": [1, 1], "idx": [100, 101],
                                        "members": ["A"]}}},
         "names": {"A": [1]}}
    w = tr.waves_payload(p)
    assert w["baskets"] == {"industry": {"X": {"burst": [0, 3]}}}
    assert w["coverage"] == {"symbols": 10, "priced": 9} and "names" not in w


def test_waves_payload_carries_market_series_and_industry_tt_now():
    p = {"schema": 4, "generated_at": "g", "coverage": None, "dates": ["2026-12-10", "2026-12-11"],
         "baskets": {"industry": {"X": {"burst": [0, 3], "tt": [1, 2], "tt_n": [8, 9], "nh": [0, 1], "idx": [1, 2]},
                                  "Y": {"burst": [1, 1], "tt": [0, 4], "tt_n": [5, 6], "nh": [2, 0]}},
                     "theme": {"T": {"burst": [0, 0], "tt": [9, 9], "tt_n": [9, 9], "nh": [9, 9]}}}}
    w = tr.waves_payload(p)
    assert w["baskets"]["industry"]["X"] == {"burst": [0, 3], "tt_now": [2, 9]}
    assert w["baskets"]["theme"]["T"] == {"burst": [0, 0]}          # themes overlap: never summed
    assert w["market"] == {"tt": [1, 6], "tt_n": [13, 15], "nh": [2, 1]}


def test_waves_payload_old_schema_has_no_market():
    p = {"schema": 3, "generated_at": "g", "coverage": None, "dates": ["2026-12-11"],
         "baskets": {"industry": {"X": {"burst": [1]}}}}
    w = tr.waves_payload(p)
    assert "market" not in w and w["baskets"]["industry"]["X"] == {"burst": [1]}


def test_main_keeps_old_files_and_fails_on_low_coverage(tmp_path, monkeypatch):
    monkeypatch.setattr(tr, "load_baskets", lambda: {"industry": {"X": ["A", "B", "C", "D"]}})
    monkeypatch.setattr(tr, "fetch_bars", lambda syms, cache_dir=None, throttle=None: {})
    out = tmp_path / "r.json"
    out.write_text("old")
    monkeypatch.setattr(tr, "RADAR_JSON", out)
    monkeypatch.setattr(tr, "RADAR_WAVES_JSON", tmp_path / "w.json")
    assert tr.main([]) == 1
    assert out.read_text() == "old" and not (tmp_path / "w.json").exists()


# ── Trend template + RS rating (LEADERS) ────────────────────────────────────
def _uptrend(n=320, start=50.0, end=150.0):
    return np.linspace(start, end, n)


def test_rs_rating_orders_by_weighted_year_return_and_waits_for_a_year():
    n = 300
    idx = _dates(n)
    C = pd.DataFrame({"UP": _uptrend(n, 50, 150), "MID": _uptrend(n, 100, 120),
                      "DOWN": _uptrend(n, 150, 60)}, index=idx)
    rs = tr.rs_rating(C)
    last = rs.iloc[-1]
    assert last["UP"] > last["MID"] > last["DOWN"]
    assert last["UP"] == 99 and last["DOWN"] >= 1
    assert rs.iloc[tr.RS_WINDOWS[-1] - 1].isna().all()   # no 252-session return yet
    assert rs.iloc[tr.RS_WINDOWS[-1]].notna().all()


def test_rs_rating_latest_quarter_counts_double():
    """Same 12-month gain; the one that made it in the last quarter ranks higher."""
    n = 260
    idx = _dates(n)
    early = np.concatenate([np.linspace(100, 150, n - 63), np.full(63, 150.0)])
    late = np.concatenate([np.full(n - 63, 100.0), np.linspace(100, 150, 63)])
    rs = tr.rs_rating(pd.DataFrame({"EARLY": early, "LATE": late}, index=idx))
    assert rs.iloc[-1]["LATE"] > rs.iloc[-1]["EARLY"]


def test_trend_template_passes_a_steady_uptrend_and_fails_a_downtrend():
    n = 320
    idx = _dates(n)
    # filler names so the RS percentile has a crowd to beat
    cols = {"LEAD": _uptrend(n, 50, 150), "FALL": _uptrend(n, 150, 60)}
    for i in range(8):
        cols[f"F{i}"] = _uptrend(n, 100, 100 + i)
    t = tr.trend_template(pd.DataFrame(cols, index=idx))
    last = idx[-1]
    assert bool(t["tt"].at[last, "LEAD"]) and t["met"].at[last, "LEAD"] == 8
    assert bool(t["nh"].at[last, "LEAD"]) and t["h52"].at[last, "LEAD"] == 0
    assert not bool(t["tt"].at[last, "FALL"]) and t["met"].at[last, "FALL"] <= 2


def test_trend_template_needs_room_above_the_low_and_near_the_high():
    n = 320
    idx = _dates(n)
    up = _uptrend(n, 50, 150)
    # same uptrend, then a 30% drop in the last 10 sessions: > 25% off the high fails criterion 7
    drop = up.copy()
    drop[-10:] = np.linspace(up[-11], up[-11] * 0.7, 10)
    cols = {"UP": up, "DROP": drop}
    for i in range(8):
        cols[f"F{i}"] = _uptrend(n, 100, 100 + i)
    t = tr.trend_template(pd.DataFrame(cols, index=idx))
    last = idx[-1]
    assert bool(t["tt"].at[last, "UP"])
    assert not bool(t["tt"].at[last, "DROP"])
    assert t["h52"].at[last, "DROP"] < -tr.TT_NEAR_HIGH_PCT


def test_trend_template_blank_until_enough_history():
    C, _ = _frame(["A", "B"], n=200)   # < 252 + 21 sessions
    t = tr.trend_template(C)
    assert t["met"].iloc[-1].isna().all()
    assert not t["tt"].iloc[-1].any() and not t["nh"].iloc[-1].any()


def test_payload_names_carry_rs_and_template():
    n = 320
    idx = _dates(n)
    cols = {"LEAD": _uptrend(n, 50, 150), "B": _uptrend(n, 100, 101), "C": _uptrend(n, 100, 102)}
    bars = {s: pd.DataFrame({"close": v, "volume": np.full(n, 1e6)}, index=idx) for s, v in cols.items()}
    p = tr.build_payload({"industry": {"G": list(cols)}}, bars, sessions=20, generated_at="x")
    row = dict(zip(p["name_fields"], p["names"]["LEAD"]))
    assert row["tt"] == 8 and row["rs"] == 99 and row["nh"] == 1 and row["h52"] == 0
    assert row["ttm"] == 255 and row["tts"] >= 20
    b_row = dict(zip(p["name_fields"], p["names"]["B"]))
    assert b_row["tts"] is None and b_row["ttm"] & 1 << 7 == 0      # RS criterion (bit 8) missed
    b = p["baskets"]["industry"]["G"]
    assert b["tt"][-1] == 1 and b["tt_n"][-1] == 3 and b["nh"][-1] >= 1
    assert p["rules"]["tt_min_rs"] == tr.TT_MIN_RS


def test_thin_last_session_is_dropped():
    """Yahoo after the close: the day's bar exists for a few names only → don't write it."""
    C, V = _frame(list("ABCDEF"), n=30)
    C.loc[C.index[-1], list("BCDEF")] = np.nan       # 1 of 6 priced on the last day
    out = tr.trim_thin_sessions(C)
    assert out.index[-1] == C.index[-2] and len(out) == 29
    C2, _ = _frame(list("ABCD"), n=30)
    C2.loc[C2.index[-1], "D"] = np.nan                # 3 of 4: kept
    assert len(tr.trim_thin_sessions(C2)) == 30
    bars = {s: pd.DataFrame({"close": C[s], "volume": V[s]}) for s in C}
    p = tr.build_payload({"industry": {"G": list("ABCDEF")}}, bars, sessions=10, generated_at="x")
    assert p["dates"][-1] == C.index[-2].strftime("%Y-%m-%d")


def test_all_thin_sessions_give_an_empty_payload_not_a_crash():
    C, V = _frame(list("ABC"), n=5)
    C[:] = np.nan
    C.loc[C.index[0], "A"] = 1.0
    bars = {s: pd.DataFrame({"close": C[s], "volume": V[s]}) for s in C}
    p = tr.build_payload({"industry": {"G": list("ABC")}}, bars, sessions=5, generated_at="x")
    assert p["dates"] == [] and p["baskets"] == {}


def test_pass_streak_counts_the_current_run():
    idx = _dates(6)
    s = pd.Series([True, False, True, True, True, False], index=idx)
    assert tr.pass_streak(s, idx[4]) == 3
    assert tr.pass_streak(s, idx[5]) is None
    assert tr.pass_streak(pd.Series([True] * 4, index=idx[:4]), idx[3]) == 4


def test_template_mask_bits_follow_the_criteria_order():
    n = 320
    idx = _dates(n)
    up = _uptrend(n, 50, 150)
    drop = up.copy()
    drop[-10:] = np.linspace(up[-11], up[-11] * 0.7, 10)
    cols = {"UP": up, "DROP": drop}
    for i in range(8):
        cols[f"F{i}"] = _uptrend(n, 100, 100 + i)
    t = tr.trend_template(pd.DataFrame(cols, index=idx))
    assert t["mask"].iloc[-1]["UP"] == 255
    m = int(t["mask"].iloc[-1]["DROP"])
    assert not m & (1 << 6)       # criterion 7: within 25% of the high


def test_name_flags_template_false_skips_template_but_keeps_scans():
    C, V = _frame(["A", "B"], n=300)
    C["A"] = np.linspace(50, 150, 300)
    full = tr.name_flags(C, V)
    lite = tr.name_flags(C, V, template=False)
    for k in ("tt", "nh", "tt_ok", "_rs", "_tt_met", "_h52", "_tt_mask"):
        assert k in full and k not in lite
    for k in ("priced", "burst", "lead", "lag", "bonde", "surge", "lead_ok", "_x21"):
        pd.testing.assert_frame_equal(full[k], lite[k])


def test_analyze_theme_radar_skips_the_template():
    src = (Path(__file__).resolve().parent.parent / "scripts" / "analyze_theme_radar.py").read_text()
    assert "name_flags(C, V)" not in src and src.count("template=False") >= 2


# ── RS line vs SPY (RS-LINE-RADAR, schema 5) ────────────────────────────────
def _bars_dict(cols, idx, vol=1e6):
    return {s: pd.DataFrame({"close": v, "volume": np.full(len(idx), vol)}, index=idx) for s, v in cols.items()}


def test_rs_line_high_and_before_price():
    """LEAD: price peaked earlier but the market fell harder → RS line at a high, price isn't."""
    n = 320
    idx = _dates(n)
    spy = np.r_[np.linspace(100, 130, n - 30), np.linspace(130, 100, 30)]       # SPY drops 23%
    lead = np.r_[np.linspace(50, 100, n - 30), np.linspace(100, 92, 30)]        # stock drops 8%
    same = spy * 0.5                                                             # tracks SPY: flat line
    lag = np.r_[np.linspace(50, 100, n - 30), np.linspace(100, 60, 30)]         # drops more than SPY
    C = pd.DataFrame({"LEAD": lead, "SAME": same, "LAG": lag}, index=idx)
    tt = tr.trend_template(C)
    f = tr.rs_line_flags(C, pd.Series(spy, index=idx), tt["nh"], tt["tt_ok"])
    d = idx[-1]
    assert bool(f["rsl"].at[d, "LEAD"]) and bool(f["rslp"].at[d, "LEAD"])
    assert f["_rsl"].at[d, "LEAD"] == pytest.approx(0)
    assert bool(f["rsl"].at[d, "SAME"])          # a flat line sits at its own high (≥ max)
    assert not bool(f["rsl"].at[d, "LAG"]) and f["_rsl"].at[d, "LAG"] < -10
    assert not f["rsl_ok"].iloc[tr.TT_YEAR - 2].any() and f["rsl_ok"].iloc[tr.TT_YEAR - 1].all()


def test_rs_line_with_price_at_high_is_not_before_price():
    n = 320
    idx = _dates(n)
    C = pd.DataFrame({"UP": _uptrend(n, 50, 150)}, index=idx)
    tt = tr.trend_template(C)
    f = tr.rs_line_flags(C, pd.Series(np.full(n, 100.0), index=idx), tt["nh"], tt["tt_ok"])
    assert bool(f["rsl"].iloc[-1]["UP"]) and not bool(f["rslp"].iloc[-1]["UP"])


def test_rs_line_none_without_bench_and_nan_on_missing_bench_day():
    C, V = _frame(["A"], n=300)
    assert tr.rs_line_flags(C, None) is None
    assert "rsl" not in tr.name_flags(C, V)
    spy = pd.Series(np.full(300, 100.0), index=C.index)
    spy.iloc[-1] = np.nan
    f = tr.rs_line_flags(C, spy)
    assert not bool(f["rsl_ok"].iloc[-1]["A"]) and bool(f["rsl_ok"].iloc[-2]["A"])


def test_payload_and_waves_carry_rs_line():
    n = 320
    idx = _dates(n)
    spy = np.r_[np.linspace(100, 130, n - 30), np.linspace(130, 100, 30)]
    cols = {"LEAD": np.r_[np.linspace(50, 100, n - 30), np.linspace(100, 92, 30)],
            "UP": _uptrend(n, 50, 150), "LAG": np.r_[np.linspace(50, 100, n - 30), np.linspace(100, 60, 30)]}
    bench = pd.DataFrame({"close": spy, "volume": np.full(n, 1e6)}, index=idx)
    p = tr.build_payload({"industry": {"G": list(cols)}}, _bars_dict(cols, idx), sessions=20,
                         generated_at="x", bench=bench)
    assert p["schema"] >= 5 and p["rules"]["rs_line_bench"] == "SPY"
    row = lambda t: dict(zip(p["name_fields"], p["names"][t]))
    assert row("LEAD")["rsl"] == 0 and row("UP")["rsl"] == 0 and row("LAG")["rsl"] <= -0.1
    b = p["baskets"]["industry"]["G"]
    assert b["rsl"][-1] == 2 and b["rslp"][-1] == 1
    assert len(b["rsl"]) == 20
    w = tr.waves_payload(p)
    assert w["rsl_names"] == {"high": ["LEAD", "UP"], "lead": ["LEAD"]}
    assert w["market"]["rsl"][-1] == 2 and w["market"]["rslp"][-1] == 1


def test_payload_without_bench_leaves_rs_line_out():
    n = 320
    idx = _dates(n)
    cols = {"A": _uptrend(n, 50, 150), "B": _uptrend(n, 100, 101), "C": _uptrend(n, 100, 102)}
    p = tr.build_payload({"industry": {"G": list(cols)}}, _bars_dict(cols, idx), sessions=20, generated_at="x")
    assert all(dict(zip(p["name_fields"], r))["rsl"] is None for r in p["names"].values())
    assert "rsl" not in p["baskets"]["industry"]["G"] and p["rules"]["rs_line_bench"] is None
    w = tr.waves_payload(p)
    assert "rsl_names" not in w and "rsl" not in w["market"]


def test_rsl_near_miss_never_rounds_to_zero():
    flags = {"_rsl": pd.DataFrame({"A": [-0.04]}, index=[0]), "rsl": pd.DataFrame({"A": [False]}, index=[0])}
    assert tr._rsl_field(flags, 0, "A") == -0.1


def test_fetch_bench_failure_is_none(monkeypatch, capsys):
    monkeypatch.setattr(tr, "fetch_one", lambda *a, **k: None)
    assert tr.fetch_bench() is None
    assert "RS line fields left out" in capsys.readouterr().out


# RADAR-NO-REWIND (2026-12-16): never replace a radar with one ending on an earlier session.
def test_would_go_backwards():
    from theme_radar import would_go_backwards
    assert would_go_backwards("2026-12-14", "2026-12-15")
    assert not would_go_backwards("2026-12-15", "2026-12-15")
    assert not would_go_backwards("2026-12-16", "2026-12-15")
    assert not would_go_backwards("2026-12-14", None)


def test_existing_last_date(tmp_path):
    from theme_radar import existing_last_date
    p = tmp_path / "r.json"
    assert existing_last_date(p) is None
    p.write_text('{"dates": ["2026-12-14", "2026-12-15"]}')
    assert existing_last_date(p) == "2026-12-15"
    p.write_text("not json")
    assert existing_last_date(p) is None
    p.write_text('{"dates": []}')
    assert existing_last_date(p) is None


# ── SCREEN-LEVELS (schema 6): per-name close, ATR, ADR% and MA levels ───────
def _ohlc(n=80, start=100.0, step=1.0, rng=2.0):
    idx = _dates(n)
    c = start + step * np.arange(n)
    return pd.DataFrame({"close": c, "volume": 1e6, "high": c + rng / 2, "low": c - rng / 2}, index=idx)


def test_bars_from_chart_keeps_high_and_low():
    payload = {"chart": {"result": [{"timestamp": [1733148000, 1733234400],
                                     "indicators": {"quote": [{"close": [10.0, 11.0], "volume": [1, 2],
                                                               "high": [10.5, None], "low": [9.5, 10.8]}]}}]}}
    df = tr.bars_from_chart(payload)
    assert list(df["high"].iloc[:1]) == [10.5] and np.isnan(df["high"].iloc[1])
    assert list(df["low"]) == [9.5, 10.8]


def _wavy(n, seed=7):
    """Bars whose range and gaps vary, so ATR / ADR / NR7 depend on the period and seeding."""
    rng = np.random.default_rng(seed)
    c = 100 + np.cumsum(rng.normal(0.3, 2.0, n))
    o = np.r_[c[0], c[:-1]] + rng.normal(0, 1.0, n)            # gaps
    spread = rng.uniform(0.5, 4.0, n)
    hi = np.maximum(c, o) + spread * rng.uniform(0.2, 1.0, n)
    lo = np.minimum(c, o) - spread * rng.uniform(0.2, 1.0, n)
    return pd.DataFrame({"close": c, "volume": 1e6, "high": hi, "low": lo}, index=_dates(n))


def _wilder_ref(h, l, c, n=14):
    """Independent Wilder ATR: TR from the prior close, seed = mean of the first n TRs."""
    tr_ = [max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1])) for i in range(1, len(c))]
    a = sum(tr_[:n]) / n
    for x in tr_[n:]:
        a = (a * (n - 1) + x) / n
    return a


def _facts(b, d=None):
    return dict(zip(tr.LEVEL_FIELDS, tr.level_facts(b, b.index[-1] if d is None else d)))


def test_level_facts_match_independent_definitions():
    b = _wavy(300)
    f = _facts(b)
    h, l, c = b["high"].to_numpy(), b["low"].to_numpy(), b["close"].to_numpy()
    assert f["c"] == pytest.approx(c[-1], rel=1e-4)
    assert f["atr"] == pytest.approx(_wilder_ref(h, l, c), rel=1e-4)
    assert f["atr"] != pytest.approx(_wilder_ref(h, l, c, 13), rel=1e-3)        # period matters here
    t = b.iloc[-20:]
    assert f["adr"] == pytest.approx(round(((t.high - t.low) / t.close).mean() * 100, 2))
    assert f["e9"] == pytest.approx(b.close.ewm(span=9, adjust=False).mean().iloc[-1], rel=1e-4)
    assert f["e21"] == pytest.approx(b.close.ewm(span=21, adjust=False).mean().iloc[-1], rel=1e-4)
    assert f["s10"] == pytest.approx(c[-10:].mean(), rel=1e-4)
    assert f["s50"] == pytest.approx(c[-50:].mean(), rel=1e-4)
    assert f["s200"] == pytest.approx(c[-200:].mean(), rel=1e-4)
    w = c[-252:]
    assert f["dh"] == len(w) - 1 - int(np.flatnonzero(w == w.max())[-1])
    assert f["ins"] == int(h[-1] <= h[-2] and l[-1] >= l[-2])
    assert f["nr7"] == int((h - l)[-1] <= (h - l)[-7:-1].min())
    assert f["stk"] == int(f["s10"] > f["e21"] > f["s50"] > f["s200"])


def test_adr_matches_the_top_rs_checklist_formula():
    import price_history as ph
    b = _wavy(80)
    rows = [(d.strftime("%Y-%m-%d"), float(r.high), float(r.low), float(r.close)) for d, r in b.iterrows()]
    want = round(sum((x[1] - x[2]) / x[3] * 100 for x in rows[-ph.TREND_ADR_BARS:]) / ph.TREND_ADR_BARS, 2)
    assert _facts(b)["adr"] == pytest.approx(want, abs=0.01)


@pytest.mark.parametrize("n,field,ready", [
    (14, "atr", False), (15, "atr", True),        # ATR needs LEVEL_ATR_PERIOD + 1 bars
    (19, "adr", False), (20, "adr", True),
    (62, "e21", False), (63, "e21", True),        # EMAs wait for LEVEL_EMA_MIN_BARS
    (62, "e9", False), (63, "e9", True),
    (49, "s50", False), (50, "s50", True),
    (199, "s200", False), (200, "s200", True),
    (251, "dh", False), (252, "dh", True),
    (6, "nr7", False), (7, "nr7", True),
    (1, "ins", False), (2, "ins", True),
])
def test_level_facts_bar_count_boundaries(n, field, ready):
    assert (_facts(_wavy(n))[field] is not None) is ready


def test_level_facts_bar_flags():
    b = _ohlc(n=260)            # +1/day, constant 2-point range: never inside, every range ties → NR7
    f = _facts(b)
    assert f["ins"] == 0 and f["nr7"] == 1 and f["dh"] == 0 and f["stk"] == 1
    b2 = b.copy()
    b2.iloc[-1, b2.columns.get_loc("high")] = b2["high"].iloc[-2] - 0.1
    b2.iloc[-1, b2.columns.get_loc("low")] = b2["low"].iloc[-2] + 0.1
    b2.iloc[-1, b2.columns.get_loc("close")] = b2["close"].iloc[-2] - 0.5
    f2 = _facts(b2)
    assert f2["ins"] == 1 and f2["dh"] == 1
    down = _ohlc(n=260, start=400, step=-1.0)
    assert _facts(down)["stk"] == 0


def test_level_facts_none_off_day_and_without_high_low():
    b = _ohlc(n=80)
    assert tr.level_facts(b, b.index[-1] + pd.Timedelta(days=1)) is None
    f = _facts(b.drop(columns=["high", "low"]))
    assert f["atr"] is None and f["adr"] is None and f["ins"] is None and f["nr7"] is None
    assert f["s50"] is not None and f["e21"] is not None


def test_sig_keeps_significant_digits():
    assert tr._sig(123.456789) == 123.46
    assert tr._sig(3.456789) == 3.4568
    assert tr._sig(0.0123456) == 0.012346
    assert tr._sig(float("nan")) is None and tr._sig(None) is None


def test_payload_names_carry_level_fields_in_order():
    bars = {s: _ohlc(n=300, start=50 + i, step=0.1 * (i + 1)) for i, s in enumerate("ABCDEF")}
    p = tr.build_payload({"industry": {"G": list("ABCDEF")}}, bars, sessions=20, generated_at="x")
    assert p["schema"] == tr.SCHEMA
    F = p["name_fields"]
    assert F[F.index("c"):] == tr.LEVEL_FIELDS + tr.MOM_FIELDS + tr.EXTRA_FIELDS
    for t, row in p["names"].items():
        assert len(row) == len(F)
        rec = dict(zip(F, row))
        assert rec["c"] == pytest.approx(bars[t]["close"].iloc[-1], rel=1e-4)
        assert rec["atr"] > 0 and rec["e9"] > rec["e21"] > rec["s50"] > rec["s200"]
        assert rec["stk"] == 1 and rec["dh"] == 0


# ── MOM40 (schema 7): close ÷ 40-day SMA and its rank (STOCKBEE-MOMRANK) ──────
def test_mom_ratio_is_close_over_sma_including_today():
    b = _wavy(60)
    c = b["close"].to_numpy()
    assert tr.mom_ratio(b, b.index[-1]) == pytest.approx(round(c[-1] / c[-40:].mean(), 3))
    assert tr.mom_ratio(b, b.index[-2]) == pytest.approx(round(c[-2] / c[-41:-1].mean(), 3))  # window ends on d
    assert tr.mom_ratio(_wavy(39), _wavy(39).index[-1]) is None       # needs MOM_SMA_SESSIONS closes
    assert tr.mom_ratio(_wavy(40), _wavy(40).index[-1]) is not None
    assert tr.mom_ratio(b, b.index[-1] + pd.Timedelta(days=1)) is None


def _mrow(m40, dv=50.0, h52=-5.0, ttm=255):
    F = tr.NAME_FIELDS
    row = [None] * len(F)
    for k, v in (("m40", m40), ("dv", dv), ("h52", h52), ("ttm", ttm)):
        row[F.index(k)] = v
    return row


def test_mom_rank_bit_matches_top_rs():
    import picks_config as pc
    assert tr.MOM_RANK_SMA50_BIT == pc.TOP_RS_SMA50_BIT
    assert tr.MOM_RANK_MIN_DOLLAR_VOL_M == pc.TOP_RS_MIN_DOLLAR_VOL_M and tr.MOM_RANK_NEAR_HIGH_PCT == pc.TOP_RS_NEAR_HIGH_PCT


def test_mom_ranks_use_the_top_rs_prefilter_and_tiebreaks():
    names = {"A": _mrow(1.30), "B": _mrow(1.40), "C": _mrow(1.30, dv=80.0),
             "THIN": _mrow(2.0, dv=tr.MOM_RANK_MIN_DOLLAR_VOL_M - 0.1),
             "FAR": _mrow(2.0, h52=-tr.MOM_RANK_NEAR_HIGH_PCT - 0.1),
             "UNDER50": _mrow(2.0, ttm=255 & ~tr.MOM_RANK_SMA50_BIT), "NOREAD": _mrow(None),
             "EDGE": _mrow(1.10, dv=tr.MOM_RANK_MIN_DOLLAR_VOL_M, h52=-tr.MOM_RANK_NEAR_HIGH_PCT)}
    r = tr.mom_ranks(names, tr.NAME_FIELDS)
    assert r == {"B": 1, "C": 2, "A": 3, "EDGE": 4}   # C beats A on $ volume at the same m40


def test_payload_names_carry_mom40_and_waves_carry_top_ranks():
    bars = {s: _ohlc(n=300, start=50 + i, step=0.1 * (i + 1)) for i, s in enumerate("ABCDEF")}
    p = tr.build_payload({"industry": {"G": list("ABCDEF")}}, bars, sessions=20, generated_at="x")
    F = p["name_fields"]
    recs = {t: dict(zip(F, row)) for t, row in p["names"].items()}
    for t, rec in recs.items():
        c = bars[t]["close"].to_numpy()
        assert rec["m40"] == pytest.approx(round(c[-1] / c[-40:].mean(), 3))
    ranked = sorted((rec["m40r"], t) for t, rec in recs.items() if rec["m40r"] is not None)
    assert [r for r, _ in ranked] == list(range(1, len(ranked) + 1))
    ms = [recs[t]["m40"] for _, t in ranked]
    assert ms == sorted(ms, reverse=True)
    w = tr.waves_payload(p)
    assert w["m40_ranks"] == {t: r for r, t in ranked if r <= tr.MOM_WAVES_MAX_RANK}
    assert tr.m40_ranks({"name_fields": ["rs"], "names": {"A": [90]}}) is None


# ── RESTED-LEG (2026-12-20) ───────────────────────────────────────────────────
def _rl_bars(last_low_gap=None, quiet=True, spike=False):
    """A 90%+ leg (10 → 20 over 30 sessions), 5 sessions of rest, then optionally one more bar whose
    low is `last_low_gap` under the close (a big gap = an undercut of the prior low / EMAs)."""
    c = np.r_[np.linspace(9, 10, 80), np.linspace(10, 20, 30), [19.6, 19.2, 19.4, 19.0, 19.3]]
    if spike:
        c = np.r_[np.full(80, 10.0), np.full(29, 10.0), [20.0], [19.6, 19.2, 19.4, 19.0, 19.3]]
    h, low, v = c + 0.9, c - 0.9, np.full(len(c), 1e6)
    if quiet:
        v[-5:] = 0.5e6
    if last_low_gap is not None:
        nc = c[-1] + 0.2
        c, h, low, v = np.r_[c, nc], np.r_[h, nc + 0.3], np.r_[low, nc - last_low_gap], np.r_[v, 0.6e6]
    idx = pd.bdate_range("2026-01-01", periods=len(c))
    return pd.DataFrame({"close": c, "high": h, "low": low, "volume": v}, index=idx)


def test_rested_leg_forming_reads_and_lines():
    b = _rl_bars()
    r = tr._rl_reads(*(b[k].to_numpy(float) for k in ("high", "low", "close", "volume")), len(b) - 1)
    assert r["ok"] and r["rest"] == 5 and r["leg"] > 1.9 and r["vdu"] == 0.5
    b2 = _rl_bars(last_low_gap=0.05)   # the next bar stays above every line: still forming, not triggered
    it = tr.rested_leg_item(b2, b2.index[-1])
    assert it["st"] == "forming" and it["quiet"] is True
    assert set(it["lines"]) <= set(tr.RL_LINES) and all(p < it["c"] for p in it["lines"].values())
    assert it["lo"][0] < it["hi"][0] and it["rest"] == 6
    last = b2.iloc[-1]   # label on at this close: tomorrow's breakout level is today's high, stop today's low
    assert it["bo"] == round(last["high"], 4) and it["bol"] == round(last["low"], 4) and it["bsa"] > 0


def test_rested_leg_triggered_on_an_undercut_and_reclaim():
    b = _rl_bars(last_low_gap=1.4)
    it = tr.rested_leg_item(b, b.index[-1])
    assert it["st"] == "triggered" and "pdl" in it["hit"] and it["stop"] == round(b["low"].iloc[-1], 4)
    assert 0 < it["sa"] <= tr.RL_STOP_MAX_ATR and it["quiet"] is True
    assert ("bo" in it) == tr._rl_reads(*(b[k].to_numpy(float) for k in ("high", "low", "close", "volume")), len(b) - 1)["ok"]


def test_rested_leg_excludes_a_one_day_spike_and_short_history():
    b = _rl_bars(spike=True)
    assert tr.rested_leg_item(b, b.index[-1]) is None
    assert tr.rested_leg_item(_rl_bars().iloc[:30], _rl_bars().index[29]) is None


def test_rested_legs_only_the_top_rs_set_and_signal_rows():
    fields = ["rs", "dv", "h52", "ttm"]
    names = {"AAA": [99, 50, -5, 16], "BBB": [98, 5, -5, 16], "CCC": [97, 50, -50, 16]}
    bars = {t: _rl_bars(last_low_gap=1.4) for t in names}
    out = tr.rested_legs(names, fields, bars, bars["AAA"].index[-1])
    assert list(out["items"]) == ["AAA"] and out["items"]["AAA"]["rsk"] == 1   # BBB: $ volume, CCC: far from the high
    assert out["rules"]["bo_rs_rank_max"] == tr.RL_BO_RS_RANK_MAX == 10
    rows = tr.rested_signal_rows(out, set(), "t0")
    assert len(rows) == 1 and rows[0][:3] == [out["date"], "AAA", "|".join(out["items"]["AAA"]["hit"])]
    assert tr.rested_signal_rows(out, {(out["date"], "AAA")}, "t1") == []   # never logged twice
    assert json.loads(json.dumps(out))["items"]["AAA"]["st"] == "triggered"


def test_append_rested_signals_writes_header_once(tmp_path):
    rd = {"date": "2026-12-18", "items": {"AAA": {"st": "triggered", "hit": ["e21"], "c": 10, "stop": 9.5, "sa": 0.5,
                                                  "leg": 2.1, "ld": 20, "rest": 4, "vdu": 0.7, "quiet": True, "rs": 99, "rsk": 1},
                                          "BBB": {"st": "forming"}}}
    p = tmp_path / "s.csv"
    assert tr.append_rested_signals(rd, p, "x") == 1
    assert tr.append_rested_signals(rd, p, "y") == 0
    lines = p.read_text().splitlines()
    assert lines[0].split(",") == tr.RL_SIGNAL_COLS and len(lines) == 2 and lines[1].startswith("2026-12-18,AAA,e21")


def test_rested_legs_carries_last_nights_forming_names_when_they_slip_out_of_the_top_20():
    fields = ["rs", "dv", "h52", "ttm"]
    b = _rl_bars(last_low_gap=1.4)
    d, prev_s = b.index[-1], b.index[-2].strftime("%Y-%m-%d")
    names = {f"T{k:02d}": [99, 100 - k, -5, 16] for k in range(25)}
    names["SLIP"] = [90, 50, -5, 16]                       # rank 26 tonight
    bars = {"SLIP": b}
    prev = {"date": prev_s, "items": {"SLIP": {"st": "forming", "rs": 99, "rsk": 4}}}
    out = tr.rested_legs(names, fields, bars, d, prev=prev, prev_session=prev_s)
    assert out["items"]["SLIP"]["st"] == "triggered" and out["items"]["SLIP"]["rsk"] == 4 and out["items"]["SLIP"]["carried"] == 1
    assert "bo" not in out["items"]["SLIP"]   # not in tonight's top 20: no breakout level
    again = tr.rested_legs(names, fields, bars, d, prev=out, prev_session=prev_s)   # second run, same session
    assert again["items"]["SLIP"]["carried"] == 1 and again["gone"] == {}
    assert tr.rested_legs(names, fields, bars, d)["items"] == {}                                  # no prev: dropped
    assert tr.rested_legs(names, fields, bars, d, prev=prev, prev_session="2000-01-01")["items"] == {}   # stale prev


def test_rested_why_names_the_failing_reads():
    b = _rl_bars(spike=True)
    why = tr.rested_why(b, b.index[-1])
    spike = next(w for w in why if w["k"] == "spike")
    assert spike["v"] >= tr.RL_SPIKE_MAX and spike["day"] in set(b.index.strftime("%Y-%m-%d"))
    ok = _rl_bars()
    assert tr.rested_why(ok, ok.index[-1]) == []
    assert tr.rested_why(None, ok.index[-1]) == [{"k": "nodata"}]


def test_rested_gone_keeps_a_departed_name_for_five_sessions():
    b = _rl_bars(spike=True)
    days = [x.strftime("%Y-%m-%d") for x in b.index]
    d = b.index[-1]
    prev = {"date": days[-2], "items": {"AAA": {"st": "running"}}}
    out = tr.rested_gone({}, prev, {"AAA": 1}, {"AAA": b}, d, days)
    assert out["AAA"]["last"] == days[-2] and out["AAA"]["was"] == "running"
    assert any(w["k"] == "spike" for w in out["AAA"]["why"])
    # listed again: gone no more. Same-session re-run: a name only the first run listed is gone too.
    assert tr.rested_gone({"AAA": {}}, prev, {}, {}, d, days) == {}
    assert tr.rested_gone({}, {"date": days[-1], "items": {"AAA": {}}}, {}, {}, d, days)["AAA"]["last"] == days[-1]
    carried = {"date": days[-1], "items": {}, "gone": {"AAA": {"last": days[-6], "was": "forming"}}}
    assert list(tr.rested_gone({}, carried, {}, {"AAA": b}, d, days)) == ["AAA"]
    carried["gone"]["AAA"]["last"] = days[-7]
    assert tr.rested_gone({}, carried, {}, {"AAA": b}, d, days) == {}
    # dropped on rank alone
    ok = _rl_bars()
    prev = {"date": days[-2], "items": {"AAA": {"st": "forming"}}}
    assert tr.rested_gone({}, prev, {"AAA": 25}, {"AAA": ok}, ok.index[-1], days)["AAA"]["why"] == [{"k": "rank", "v": 25}]


# ── BARS-HOLE ───────────────────────────────────────────────────────────────
def test_fetch_one_repairs_a_blank_day_and_survives_a_rate_limit(monkeypatch, capsys):
    monkeypatch.setattr(tr.yahoo_splits, "daily_holes", lambda p, now=None: ["2026-12-22"])
    monkeypatch.setattr(tr.yahoo_splits, "fill_daily_holes", lambda p, i, now=None: {"fixed": i})
    get = lambda u: "intra" if "interval=15m" in u else {"daily": 1}  # noqa: E731
    assert tr.fetch_one("ABC", get_json=get) == {"fixed": "intra"}

    def limited(u):
        if "interval=15m" in u:
            raise urllib.error.HTTPError(u, 429, "x", None, None)
        return {"daily": 1}
    th = tr.Throttle(gap=0, jitter=0, sleep=lambda s: None)
    assert tr.fetch_one("ABC", get_json=limited, throttle=th) == {"daily": 1}
    assert th.limited == 1
    assert "ABC: blank daily bar not rebuilt: HTTP 429" in capsys.readouterr().out


# ── RECLAIM-CARD (2026-12-23) ─────────────────────────────────────────────────
def _rc_frames(last):
    """40 rising stocks for 330 sessions. SLIP leads the RS list, closes 3 sessions under its 9EMA, then prints
    `last` (x its high). _rc(off=k) drops its rating for the last k sessions, so it leaves the list."""
    n = 330
    idx = pd.bdate_range("2025-06-02", periods=n)
    t = np.arange(n)
    C = pd.DataFrame({f"S{k:02d}": 20 * np.exp(t * (0.0030 + k * 0.00002)) for k in range(40)}, index=idx)
    s = 20 * np.exp(t * 0.0042)
    s[-4:-1] = s[-5] * np.array([0.955, 0.945, 0.94])
    s[-1] = s[-5] * last
    C["SLIP"] = s
    H, L = C * 1.025, C * 0.975
    V = pd.DataFrame(2e6, index=idx, columns=C.columns)
    return C, H, L, V


def _rc(last, **kw):
    C, H, L, V = _rc_frames(last)
    flags = tr.name_flags(C, V)
    if "off" in kw:                                     # force SLIP's rating down for the last sessions
        flags["_rs"].loc[C.index[-kw["off"]:], "SLIP"] = 1
    ind = {"Chips": ["SLIP", "S39", "S38", "S37", "S36"], "Tiny": ["S35", "S34"]}
    return tr.reclaims(C, H, L, flags, ind, C.index[-1], kw.get("bench")), C


def test_reclaims_lists_a_slipped_stock_that_closed_back_above():
    r, C = _rc(1.0, off=4)
    it = r["items"]["SLIP"]
    assert it["ma"] in ("e21", "e9") and it["n"] == 3 and it["left"] == 3 and it["ind"] == "Chips"
    assert it["stop"] == pytest.approx(C["SLIP"].iloc[-1] * 0.975, rel=1e-3) and "SLIP" not in r["watch"]
    assert "i1" not in it                               # the industry mark didn't hold on these trades
    assert json.loads(json.dumps(r)) == r


def test_reclaims_watch_gives_the_price_to_close_over():
    r, C = _rc(0.94, off=4)
    it = r["watch"]["SLIP"]
    e9 = C["SLIP"].ewm(span=9, adjust=False).mean().iloc[-1]
    assert it["lv"]["e9"] == [pytest.approx(e9, rel=1e-4), 4] and it["gap"] > 0 and "SLIP" not in r["items"]


def test_reclaims_leaves_out_names_still_on_the_list_or_too_long_under():
    r, _ = _rc(1.0)                                     # never dropped off: nothing to come back to
    assert "SLIP" not in r["items"] and "SLIP" not in r["watch"]
    r, _ = _rc(1.0, off=30)                             # last on the list over RC_LIST_SESSIONS ago
    assert "SLIP" not in r["items"]


def test_drop_picks_only_same_date_top_rs():
    b = {"date": "2026-12-22", "items": {"AA": {}, "BRK-B": {}}, "watch": {"CC": {}, "DD": {}}, "first": {"AA": "x"}}
    p = pd.DataFrame({"date": ["2026-12-22"] * 3 + ["2026-12-21"], "list_category": ["top_rs", "top_rs", "leaders", "top_rs"], "ticker": ["BRK.B", "CC", "DD", "AA"]})
    out = tr.drop_picks(b, p)
    assert list(out["items"]) == ["AA"] and list(out["watch"]) == ["DD"] and out["first"] == b["first"]
    assert tr.drop_picks(None, p) is None


def test_reclaims_never_lists_a_stock_twice():
    r, _ = _rc(0.965, off=4)
    assert not set(r["items"]) & set(r["watch"])


def test_industry_firsts_needs_five_scored_members():
    sc = pd.Series({"A": 1.0, "B": 3.0, "C": 2.0, "D": 0.5, "E": 0.1, "F": 9.0})
    assert tr.industry_firsts(sc, {"X": list("ABCDE"), "Y": ["F", "A"]}) == {"B": "X"}
    r, _ = _rc(1.0)
    assert "S39" in r["first"] or "SLIP" in r["first"]
    assert not {"S35", "S34"} & set(r["first"])
    assert set(r["first_top"]) <= set(r["first"]) and len(r["first_top"]) <= tr.RC_FIRST_TOP


def test_own_moves_matches_the_study_feature():
    rng = np.random.default_rng(1)
    idx = pd.bdate_range("2026-01-01", periods=90)
    m = pd.Series(rng.normal(0, .01, 90), index=idx)
    R = pd.DataFrame({"WITH": m * 1.5, "OWN": rng.normal(0, .02, 90) - m * .5, "GAP": rng.normal(0, .02, 90)}, index=idx)
    C, b = 50 * (1 + R).cumprod(), 100 * (1 + m).cumprod()
    C.iloc[-20, 2] = np.nan                             # a missing close: no reading, not a wrong one
    got = tr.own_moves(C, b, C.columns, idx[-1])
    want = R["OWN"].iloc[-tr.RC_OWN_SESSIONS:].corr(m.iloc[-tr.RC_OWN_SESSIONS:])
    assert want < tr.RC_OWN_CORR and got == {"OWN": round(want, 2)}
    assert tr.own_moves(C, None, C.columns, idx[-1]) is None and tr.own_moves(C, b.iloc[:-1], C.columns, idx[-1]) is None
    assert tr.own_moves(C.iloc[-40:], b, C.columns, idx[-1]) == {}
    odd = C.copy()
    odd.loc[idx[-5] + pd.Timedelta(hours=12)] = [np.nan, np.nan, 50.0]     # a date only one stock has
    assert tr.own_moves(odd.sort_index(), b, C.columns, idx[-1]) == got


def test_reclaims_carries_own_only_with_the_benchmark():
    assert "own" not in _rc(1.0)[0]
    C = _rc_frames(1.0)[0]
    b = pd.Series(100 + np.cumsum(np.random.default_rng(2).normal(0, 1, len(C))), index=C.index)
    r = _rc(1.0, bench=b)[0]
    assert all(v < tr.RC_OWN_CORR for v in r["own"].values()) and json.loads(json.dumps(r)) == r


def test_own_skips_drug_industries_and_stretched_names(monkeypatch):
    C, H, L, V = _rc_frames(1.0)
    monkeypatch.setattr(tr, "own_moves", lambda C, b, names, d: {t: .1 for t in names})
    run = lambda ind: set(tr.reclaims(C, H, L, tr.name_flags(C, V), {ind: ["S39", "S38"]}, C.index[-1], C["S00"])["own"])  # noqa: E731
    assert {"S39", "S38"} <= run("Gold") and not {"S39", "S38"} & run(tr.RC_OWN_SKIP[0])
    monkeypatch.setattr(tr, "RL_EXT_MAX_ATR", -1)
    assert run("Gold") == set()


def test_study_and_radar_skip_the_same_industries():
    import analyze_spy_linked as sl
    assert list(tr.RC_OWN_SKIP) == sl.DRUG


def test_first_top_is_the_list_s_strongest_by_unrounded_score(monkeypatch):
    base, _ = _rc(1.0)
    monkeypatch.setattr(tr, "RC_FIRST_TOP", tr.RC_LIST_N)
    assert _rc(1.0)[0]["first_top"] == list(base["first"])       # every #1 is on the list
    monkeypatch.setattr(tr, "RC_FIRST_TOP", 1)
    assert _rc(1.0)[0]["first_top"] in ([], [next(iter(base["first"]))])


def test_list_ranks_tie_goes_to_dollar_volume():
    rk = tr._list_ranks(pd.Series({"A": 99, "B": 99, "C": 98}), pd.Series({"A": 20, "B": 50, "C": 900}),
                        pd.Series({"A": True, "B": True, "C": True}))
    assert rk.to_dict() == {"B": 1, "A": 2, "C": 3}


def test_a_failing_reclaim_list_never_costs_the_radar(monkeypatch):
    def boom(*a, **k):
        raise ValueError("x")
    monkeypatch.setattr(tr, "reclaims", boom)
    b = {f"T{k}": _rl_bars() for k in range(6)}
    p = tr.build_payload({"industry": {"X": list(b)}}, b)
    assert p["dates"] and "reclaims" not in p and "reclaims" not in tr.waves_payload(p)
    assert tr.RC_LIST_N == __import__("picks_config").TOP_RS_SLOTS


# ── STACKED-EDGES (2026-12-24) ────────────────────────────────────────────────
def _stack(bench=True, last=1.0, **kw):
    C, H, L, V = _rc_frames(last)
    b = pd.Series(100 * np.cumprod(1 + np.random.default_rng(5).normal(0, .01, len(C))), index=C.index)
    C = C.mul(b / b.iloc[0], axis=0) if kw.get("follow") else C
    if kw.get("mixed"):                                  # even names follow the benchmark, odd ones their own noise
        own = np.cumprod(1 + np.random.default_rng(9).normal(0, .01, C.shape), axis=0)
        C = C.mul(pd.DataFrame({t: b / b.iloc[0] if k % 2 == 0 else own[:, k] for k, t in enumerate(C.columns)}))
    ind = {"Chips": ["SLIP", "S39", "S38", "S37", "S36"], "Tiny": ["S35", "S34"], tr.RC_OWN_SKIP[0]: [f"S{k}" for k in range(28, 34)]}
    return tr.stack(C, C * 1.025, C * 0.975, tr.name_flags(C, V), ind, C.index[-1], b if bench else None), C, b


def test_stack_places_the_list_and_gives_tomorrows_prices():
    r, C, b = _stack(follow=True)
    n = r["names"]
    assert len(n) == tr.RC_LIST_N and sorted(v["k"] for v in n.values()) == list(range(1, 31)) and json.loads(json.dumps(r)) == r
    first = [t for t in ("SLIP", "S39", "S38", "S37", "S36") if n.get(t, {}).get("pl") == 1]
    assert len(first) == 1 and n[first[0]]["p"] == "lead10" and n["S38"]["n"] == 5
    assert n["S35"]["pl"] is None and n["S35"]["p"] is None                      # under RC_MIN_INDUSTRY members
    x = n["S38"]
    want = C["S38"].pct_change().iloc[-60:].corr(b.pct_change().iloc[-60:])
    assert x["corr"] == round(want, 3) and x["l"] == "with" and x["hi"] == pytest.approx(C["S38"].iloc[-1] * 1.025, rel=1e-3)
    assert x["was"][1] == "with" and x["e9"] == pytest.approx(C["S38"].ewm(span=9, adjust=False).mean().iloc[-1], rel=1e-3)
    s = r["sign"]
    assert s["on"] and s["share"][-1] == 1 and len(s["share"]) == tr.RC_SIGN_SESSIONS and s["on_sessions"] <= tr.RC_SIGN_SESSIONS


def test_stack_sign_matches_the_study_share():
    from analyze_leaders_linked import share_linked
    r, C, b = _stack(mixed=True)
    assert .1 < r["sign"]["share"][-1] < .9
    flags = tr.name_flags(C, pd.DataFrame(2e6, index=C.index, columns=C.columns))
    s50 = C.rolling(50, min_periods=50).mean()
    pre = (C > s50) & (flags["_dv"] >= tr.MOM_RANK_MIN_DOLLAR_VOL_M) & (flags["_h52"] >= -tr.MOM_RANK_NEAR_HIGH_PCT)
    on = pd.DataFrame({d: tr._list_ranks(flags["_rs"].loc[d], flags["_dv"].loc[d], pre.loc[d]) <= tr.RC_LIST_N for d in C.index[-10:]}).T
    want = share_linked(C.pct_change(), b.pct_change(), on.reindex(columns=C.columns).fillna(False).reindex(C.index).fillna(False).astype(bool))
    assert r["sign"]["share"][-10:] == pytest.approx(want.iloc[-10:].tolist(), abs=1e-3)


def test_stack_needs_the_benchmark_and_never_costs_the_radar():
    assert _stack(bench=False)[0] is None
    assert tr.stack_cell(None, True, .6, False) == (None, "with") and tr.stack_cell(1, True, None, False) == ("lead10", None)


def test_stack_name_facts_by_hand():
    r, C, _ = _stack(last=.94)
    c, x = C["SLIP"], r["names"]["SLIP"]
    e9, e21 = (c.ewm(span=n, adjust=False).mean() for n in (9, 21))
    assert x["u9"] == 4 == int((c < e9).iloc[-4:].sum()) and c.iloc[-5] > e9.iloc[-5] and r["names"]["S39"]["u9"] == 0
    h, lo, pc = c * 1.025, c * .975, c.shift()
    atr = pd.concat([h - lo, (h - pc).abs(), (lo - pc).abs()], axis=1).max(axis=1).iloc[-14:].mean()
    assert x["atr"] == pytest.approx(atr, rel=1e-3) and x["ext"] == pytest.approx((c.iloc[-1] - c.iloc[-50:].mean()) / atr, abs=.01)
    assert x["up"] == int(e21.iloc[-1] > e21.iloc[-6]) and r["names"]["S39"]["up"] == 1
    C2, H, L, V = _rc_frames(1.0)
    C2 = C2.copy()
    C2.iloc[-8:] = C2.iloc[-9].to_numpy() * .95        # above the 50-day, 21EMA turning down
    f = tr.stack(C2, C2 * 1.025, C2 * .975, tr.name_flags(C2, V), {}, C2.index[-1], pd.Series(np.arange(len(C2)) + 100., C2.index))
    assert f["names"] and all(v["up"] == 0 for v in f["names"].values())


# ── SCREEN-MCAP / VARS-ALL (schema 12) ──────────────────────────────────────
def test_market_cap_moves_with_the_close_since_its_date():
    d = pd.bdate_range("2026-01-01", periods=10)
    C = pd.DataFrame({"A": np.linspace(10, 19, 10), "GONE": [5.0] * 9 + [np.nan], "NEW": [np.nan] * 8 + [4.0, 8.0]}, index=d)
    at = lambda i: d[i].strftime("%Y-%m-%d")
    f = lambda caps, **k: tr.market_caps_now(caps, C, d[-1], **k)
    assert f({"A": [1000, at(0)]}) == {"A": 1900} and f({"A": [1000, at(9)]}) == {"A": 1000}
    # a weekend date uses the close before it
    sat = next(x for x in pd.date_range(d[0], d[-1]) if x.dayofweek == 5)
    assert f({"A": [1000, sat.strftime("%Y-%m-%d")]})["A"] == round(1000 * 19 / C["A"].loc[:sat].iloc[-1])
    assert f({"GONE": [1000, at(0)], "NEW": [1000, at(0)], "ZZ": [1, at(0)], "A": [None, at(0)]}) == {}
    assert f({"A": [1000, at(0)]}, max_age_days=5) == {} and f(None) == {}


def test_radar_carries_cap_and_vars_count_for_every_stock():
    bars = {s: _ohlc(n=300, start=50 + i, step=0.1 * (i + 1)) for i, s in enumerate("ABCDEF")}
    spy = _ohlc(n=300, start=400, step=0.01)
    day = bars["A"].index[-1].strftime("%Y-%m-%d")
    p = tr.build_payload({"industry": {"G": list("ABCDEF")}}, bars, sessions=20, bench=spy, caps={"A": [2500, day]})
    rec = {t: dict(zip(p["name_fields"], r)) for t, r in p["names"].items()}
    assert rec["A"]["mc"] == 2500 and rec["B"]["mc"] is None
    assert "vars" not in p and all(0 <= r["vd"] <= 126 for r in rec.values())   # under 20 RS 90+ names: no ranks, counts still there
    q = tr.build_payload({"industry": {"G": list("ABCDEF")}}, bars, sessions=20)
    assert all(r[-2:] == [None, None] for r in q["names"].values())
