"""RMVP-TUNE research harness: rmvp_causal must equal the locked rmvp.rmvp_levels at every bar
(with locked and changed parameters), and the study's signals must not use later bars."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import analyze_r_expectancy as A  # noqa: E402
import analyze_rmvp_params as S  # noqa: E402
import ma_tags  # noqa: E402
import rmvp_causal as rc  # noqa: E402

FIXTURE = ROOT / "tests" / "fixtures" / "rmvp" / "bars.json"
KEYS = ("price", "coil_low", "run_start", "run_end", "span_start", "freeze", "live")


def _series():
    fx = json.loads(FIXTURE.read_text())
    return {k: (np.array(v["h"], float), np.array(v["l"], float), np.array(v["c"], float))
            for k, v in fx.items()}


@pytest.mark.parametrize("params", [
    {}, {"tight": 2.5, "min_bars": 4}, {"tight": 3.5, "up_freeze": 1.0, "down_freeze": 0.5},
    {"width_k": 1e9, "max_bars": 20, "max_levels": 3}, {"bar_max": 1.5, "min_bars": 2},
])
def test_causal_levels_equal_reference_at_every_bar(params):
    for name, (h, l, c) in _series().items():
        cz = rc.CausalRMVP(h, l, c, params)
        for t in range(len(c)):
            got = [{k: x[k] for k in KEYS} for x in cz.levels(t)]
            want = [{k: x[k] for k in KEYS} for x in rc.reference_levels(h, l, c, t, params)]
            assert got == want, (name, t, params)


def test_reference_helper_restores_locked_constants():
    import rmvp
    h, l, c = next(iter(_series().values()))
    before = rmvp.RMVP_TIGHT
    rc.reference_levels(h, l, c, len(c) - 1, {"tight": 1.0})
    assert rmvp.RMVP_TIGHT == before


def _frame(h, l, c):
    n = len(c)
    dates = pd.bdate_range("2020-01-01", periods=n).strftime("%Y-%m-%d")
    b = pd.DataFrame({"date": dates, "open": c, "high": h, "low": l, "close": c, "volume": 1e6})
    b = A.add_indicators(b)
    b["sma200"] = b["close"].rolling(200, min_periods=1).mean()
    b["hi252"] = b["close"].rolling(252, min_periods=1).max()
    return b


def test_rmvp_signals_do_not_depend_on_later_bars(monkeypatch):
    monkeypatch.setattr(S, "WARMUP_BARS", 60)
    h, l, c = _series()["ARM"]
    full = _frame(h, l, c)
    cut = 200
    a = pd.DataFrame(S.rmvp_trades("ARM", full, {}, exits=("ema21",), pair=False))
    b = pd.DataFrame(S.rmvp_trades("ARM", full.iloc[:cut].reset_index(drop=True), {}, exits=("ema21",),
                                   pair=False))
    cols = ["date", "stop_kind", "dist_atr", "width_atr", "n_tight", "comp21"]
    last_sig = full["date"].iat[cut - 2]  # a signal on bar t needs bar t+1 to fill
    a = a[a["date"] <= last_sig][cols].reset_index(drop=True)
    assert len(a) > 0
    pd.testing.assert_frame_equal(a, b[cols].reset_index(drop=True))


def test_close_reclaim_counts_a_dip_below_bar_that_spec_skips():
    # 70 bars rising, 3 closes below the 21EMA, then a bar that dips under it and closes over.
    c = list(np.linspace(100, 140, 70)) + [130.0, 129.0, 128.0, 136.0]
    h = [x + 1 for x in c]
    l = [x - 1 for x in c]
    l[-1] = 125.0  # reclaim bar's low is far below the MA: not a tag
    spec = [e for e in ma_tags.ma_tag_events(h, l, c, rule="locked") if e["ma"] == "ema21" and e["i"] == 73]
    close = [e for e in S.close_reclaims(h, l, c) if e["ma"] == "ema21" and e["i"] == 73]
    assert spec == []
    assert len(close) == 1 and close[0]["days_below"] == 3 and close[0]["spec"] is False
    assert close[0]["pierce_low"] == 125.0  # the reclaim bar's own dip counts
