"""scripts/vars_rs/account_engine.py (VARS-BIGCAP-ACCOUNT): with no slices the account is QQQ; a slice is bought at the next open after
its list night, paid for by selling QQQ; a stop sells at the stop (or the open, when it opens under); an exit rule sells at the next open;
a name that stops trading is sold at its last close. Made-up prices, no network. Skipped where numba isn't installed (research only)."""
import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("numba")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts" / "vars_rs"))
import account_engine as ae  # noqa: E402

T = 30


def world(stock_path):
    """column 0 = QQQ (flat at 100), column 1 = the stock; open = previous close, high/low = close +/- 1%"""
    C = np.zeros((T, 2))
    C[:, 0] = 100.0
    C[:, 1] = stock_path
    O = np.vstack([C[:1], C[:-1]])
    H, L = np.maximum(O, C) * 1.01, np.minimum(O, C) * 0.99
    return O, H, L, C


def go(C, O, H, L, elig, exitm, last=None, stop=0.2, w=0.1, k=1, base_q=True):
    rf = np.zeros(T)
    key = np.ones((T, 2))
    last = np.array([T - 1, T - 1], np.int64) if last is None else last
    return ae.run(O, H, L, C, O[:, 0].copy(), C[:, 0].copy(), rf, base_q, elig, key, exitm, last, 1, T, w, k, stop, 0.0, 1, 0, -1)


def test_no_slices_is_qqq():
    O, H, L, C = world(np.linspace(50, 80, T))
    none = np.zeros((T, 2), bool)
    e, x, nh, mx, lg, tu = go(C, O, H, L, none, none)
    assert np.allclose(e, 1.0) and len(lg) == 0 and x.max() == 0


def test_slice_bought_next_open_and_sold_next_open_on_exit():
    O, H, L, C = world(np.r_[np.full(10, 50.0), np.full(T - 10, 60.0)])
    elig = np.zeros((T, 2), bool)
    elig[3, 1] = True                       # on the list at the close of day 3 -> bought at the open of day 4 (50)
    exitm = np.zeros((T, 2), bool)
    exitm[15, 1] = True                     # exit rule at the close of day 15 -> sold at the open of day 16 (60)
    e, x, nh, mx, lg, tu = go(C, O, H, L, elig, exitm)
    assert len(lg) == 1
    j, a, b, ret, acct, why, qq = lg[0]
    assert (int(a), int(b), int(why)) == (4, 16, 1)
    assert ret == pytest.approx(60 / 50 * (1 - ae.COST) ** 2 - 1, rel=1e-9)
    assert e[-1] > 1.0                      # QQQ flat, the slice made 20% on 10% of the account


def test_stop_fills_at_the_stop_or_a_gap_open():
    path = np.full(T, 50.0)
    path[8:] = 35.0                         # day 8 opens at 50 (the prior close) and trades down to 34.65
    O, H, L, C = world(path)
    elig = np.zeros((T, 2), bool)
    elig[3, 1] = True
    never = np.zeros((T, 2), bool)
    e, x, nh, mx, lg, tu = go(C, O, H, L, elig, never, stop=0.2)
    j, a, b, ret, acct, why, qq = lg[0]
    assert int(why) == 2 and int(b) == 8    # day 8 trades down to 34.65, through the 40 stop
    assert ret == pytest.approx(40 / 50 * (1 - ae.COST) ** 2 - 1, rel=1e-9)
    gap = np.full(T, 50.0)
    gap[8:] = 30.0
    O2, H2, L2, C2 = world(gap)
    O2[9:, 1] = 30.0
    O2[8, 1] = 30.0                         # opens under the stop: filled at the open
    lg2 = go(C2, O2, H2, L2, elig, never, stop=0.2)[4]
    assert lg2[0][3] == pytest.approx(30 / 50 * (1 - ae.COST) ** 2 - 1, rel=1e-9)


def test_name_that_stops_trading_sold_at_its_last_close():
    O, H, L, C = world(np.full(T, 50.0))
    C[12:, 1] = 55.0
    O[13:, 1] = 55.0
    elig = np.zeros((T, 2), bool)
    elig[3, 1] = True
    never = np.zeros((T, 2), bool)
    lg = go(C, O, H, L, elig, never, last=np.array([T - 1, 12], np.int64))[4]
    j, a, b, ret, acct, why, qq = lg[0]
    assert int(b) == 13 and ret == pytest.approx(55 / 50 * (1 - ae.COST) ** 2 - 1, rel=1e-9)


def test_stats_reads_eras():
    import pandas as pd
    d = pd.bdate_range("2020-01-01", periods=600)
    e = np.cumprod(np.full(600, 1.0005))
    s = ae.stats(e, d, e)
    assert s["excess"] == pytest.approx(0, abs=1e-9) and s["dd"] == pytest.approx(0, abs=1e-9)
