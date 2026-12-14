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
    assert idx[0] == 100.0 and idx[-1] == pytest.approx(103.3, abs=0.05)


def test_build_payload_shape_and_min_names():
    C, V = _frame(["A", "B", "C", "D"])
    bars = {s: pd.DataFrame({"close": C[s], "volume": V[s]}) for s in C}
    baskets = {"industry": {"Big": ["A", "B", "C"], "Tiny": ["D"]}, "theme": {"T": ["A", "B", "C", "ZZZ"]}}
    p = tr.build_payload(baskets, bars, sessions=20, generated_at="x")
    assert p["schema"] == tr.SCHEMA and len(p["dates"]) == 20
    assert set(p["baskets"]["industry"]) == {"Big"}          # Tiny has < MIN_BASKET_NAMES
    assert p["baskets"]["theme"]["T"]["members"] == ["A", "B", "C"]
    for k in tr.COUNT_KEYS + ("n", "lead_n", "idx"):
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
