"""Pure helpers of scripts/analyze_billboard_signs.py (BILLBOARD-SIGNS)."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import analyze_billboard_signs as bs  # noqa: E402
import market_state as ms  # noqa: E402


def test_clocks_differ_on_one_drawdown():
    # high 100, then 91 (first), 88 (low), 91 (last), 95, 101 (new high), 102
    c = np.array([100.0, 100, 91, 88, 91, 95, 101, 102])
    k = bs.clock_since(c, window=8, min_periods=1)
    assert k["first"][-1] == 5 and k["low"][-1] == 4 and k["last"][-1] == 3 and k["recovered"][-1] == 1
    assert k["recovered"][5] == 0            # 5% under the high: not recovered yet
    assert np.isinf(k["last"][1])            # no drop so far


def test_last_clock_matches_the_app():
    rng = np.random.default_rng(3)
    c = 100 * np.cumprod(1 + rng.normal(0.0004, 0.013, 500))
    app = ms.overbought_read(list(c))
    got = bs.clock_since(c)["last"][-1]
    assert not app["since_drop_capped"] and got == app["sessions_since_drop"]


def test_within_and_drop_top():
    assert bs.within(np.array([0, 1, 0, 0, 0]), 2).tolist() == [False, True, True, True, False]
    assert bs.drop_top_edge(np.array([10.0, 1, -1]), 0.5, 1) == -0.5
    assert np.isnan(bs.drop_top_edge(np.array([1.0]), 0, 1))
