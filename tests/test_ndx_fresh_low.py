"""ndx_fresh_low: the bottom study's pullback rule at one close (U&R-FRESH-LOW draft)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import ndx_fresh_low as fl  # noqa: E402


def _bars(closes):
    idx = pd.bdate_range("2024-01-01", periods=len(closes))
    c = pd.Series(closes, index=idx, dtype=float)
    return pd.DataFrame({"close": c, "high": c * 1.01, "low": c * 0.99})


def test_flat_market_is_never_after_a_low():
    s = fl.states(_bars([100.0] * 300))
    assert not any(r["after_low"] for r in s)


def test_a_10pct_drop_then_small_bounce_is_fresh_and_a_big_bounce_is_not():
    up = list(np.linspace(80, 100, 260))
    down = list(np.linspace(99, 88, 10))          # low close 88, 12% under the high
    s = fl.states(_bars(up + down + [88.5]))      # 1 session after the low, +0.5 on an ATR near 2
    last = s[-1]
    assert last["after_low"] and last["fresh"] and last["sessions_since_low"] == 1 and last["low_close"] == 88.0
    s2 = fl.states(_bars(up + down + [92.0]))     # +4 is about 2 ATR: after the low, not fresh
    assert s2[-1]["after_low"] and not s2[-1]["fresh"]


def test_a_new_lower_close_resets_the_low():
    up = list(np.linspace(80, 100, 260))
    s = fl.states(_bars(up + list(np.linspace(99, 88, 10)) + [89.0, 87.0]))
    assert not s[-1]["after_low"]                 # 87 is the new low: day 0, not 1-15


def test_shallow_dip_does_not_count():
    up = list(np.linspace(80, 100, 260))
    s = fl.states(_bars(up + [97.0, 96.5, 97.0]))  # never 5% under the high
    assert not any(r["after_low"] for r in s)


def test_block_has_last_and_prev():
    up = list(np.linspace(80, 100, 260))
    b = fl.block(_bars(up + list(np.linspace(99, 88, 10)) + [88.5, 88.8]))
    assert b["date"] == b["last"]["date"] and b["last"]["fresh"] and b["prev"]["fresh"]
    assert fl.block(None) is None


def test_tested_numbers_match_the_study_json():
    import json
    r = json.loads((Path(__file__).resolve().parents[1] / "knowledge/rules_audit/dated_rereads.json").read_text())["app_list"]
    for fl_key, run in (("5B", "dated_5B"), ("1B", "dated_1B")):
        a = r[run]["a_fresh_low_uar"]
        assert fl.FL_TESTED[fl_key] == [round(a["by_bucket"]["0-1"]["mean"], 2), round(a["uar_list"]["mean"], 2), a["by_bucket"]["0-1"]["n"]]


def test_the_block_reaches_the_waves_slice():
    import theme_radar
    src = (Path(theme_radar.__file__)).read_text()
    assert '"ndx_low"' in src.split("def waves_payload", 1)[1].split("\ndef ", 1)[0]
