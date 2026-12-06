"""Tests for the R-expectancy research helpers: r_features, search_r_criteria,
analyze_r_winners (issue #404). Pure functions only; no network, no repo data."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
import analyze_r_winners as aw  # noqa: E402
import r_features as rf  # noqa: E402
import search_r_criteria as sc  # noqa: E402


def test_parse_num_finviz_formats():
    assert rf.parse_num("12.3%") == 12.3
    assert rf.parse_num("1.66M") == 1_660_000
    assert rf.parse_num("33.88B") == pytest.approx(33.88e9)
    assert rf.parse_num("19,243,454") == 19243454
    assert np.isnan(rf.parse_num("-")) and np.isnan(rf.parse_num("")) and np.isnan(rf.parse_num(None))


def test_days_to_earnings_infers_year():
    assert rf.days_to_earnings("Dec 10/a", "2026-12-04") == 6
    assert rf.days_to_earnings("Nov 04/b", "2026-12-04") == -30
    assert rf.days_to_earnings("Jan 15/a", "2026-12-20") == 26     # next year
    assert np.isnan(rf.days_to_earnings("-", "2026-12-04"))


def test_news_hours():
    assert rf.news_hours("9 hours") == 9 and rf.news_hours("30 min") == 0.5 and rf.news_hours("2 days") == 48
    assert np.isnan(rf.news_hours("Nov-28"))


def test_ariel_tier_gates():
    df = pd.DataFrame({"date": ["d"] * 3, "group": ["g"] * 3})
    feats = pd.DataFrame({"app_dollar_vol_m": [150, 150, 50], "app_atr_pct": [5, 3.5, 5],
                          "app_EPS YoY TTM": [30, 30, 30], "app_Sales YoY TTM": [30, 20, 30]})
    rf_deltas = rf._industry_deltas
    rf._industry_deltas = lambda: pd.DataFrame({"date": ["d"], "name": ["g"], "rank_month": [1], "rank_quarter": [2]})
    try:
        assert list(rf.ariel_tier(df, feats)) == [2, 1, 0]   # full / soft (ATR%, growth) / fails liquidity
    finally:
        rf._industry_deltas = rf_deltas


def _toy_trades(n_dates=20, per=10, seed=1):
    rng = np.random.default_rng(seed)
    rows = []
    for d in range(n_dates):
        for k in range(per):
            x = rng.uniform()
            rows.append({"date": f"2026-10-{d + 1:02d}", "ticker": f"T{k}", "setup": "s", "exit": "e",
                         "x": x, "flag": bool(k % 2), "r": 4 * x - 1 + rng.normal(0, 0.1), "atr_ret": x,
                         "fill_time": "", "buckets": "rotation"})
    return pd.DataFrame(rows)


def test_search_scores_both_halves_and_ex_top3():
    t = _toy_trades()
    cuts = {"x": {0.8: 0.8}}
    sc.NUM_FEATURES, saved = ["x"], sc.NUM_FEATURES
    try:
        res = sc.search(t, cuts, min_trades=10, min_dates=5)
    finally:
        sc.NUM_FEATURES = saved
    hi = res[res["rule"] == "x>=0.8"].iloc[0]
    assert hi["exp"] > 1.5 and hi["floor"] > 1.0 and hi["ex_top3"] < hi["exp"]
    base = res[res["rule"] == "(all)"].iloc[0]
    assert base["n"] == len(t)


def test_winners_steady_feature_beats_shuffle():
    t = _toy_trades(n_dates=30, per=20)
    prof, buck, summ = aw.run(t, noise_seed=0)
    row = summ[summ["feature"] == "x"].iloc[0]
    assert row["steady"] and row["q_spread"] > row["noise"]
    p = prof[prof["feature"] == "x"].iloc[0]
    assert p["big_pctile"] > p["loser_pctile"]
