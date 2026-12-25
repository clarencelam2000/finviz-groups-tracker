"""scripts/early_leaders_hold (EARLY-BASKET): the account engine buys at the next open, holds, stops, charges costs and counts a delisted name's
last price; the washout switch needs both halves. Synthetic prices, no network. Skipped where numba isn't installed (research-only dependency)."""
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

pytest.importorskip("numba")
HERE, MODS = str(Path(__file__).resolve().parent.parent / "scripts" / "early_leaders_hold"), ("account", "episodes", "events")


@pytest.fixture(scope="module", autouse=True)
def _study_modules():
    """Other study folders also have an account.py: ours are importable only while this file's tests run (numba looks them up by name)."""
    kept = {m: sys.modules.pop(m) for m in MODS if m in sys.modules}
    sys.path.insert(0, HERE)
    yield
    sys.path[:] = [p for p in sys.path if p != HERE]
    for m in MODS:
        sys.modules.pop(m, None)
    sys.modules.update(kept)


T, N = 60, 3


def run(C, sig, gate=None, nmax=1, hold=20, stop=0.0, cost=0.0, last=None, park=0, q=None, O=None):
    from account import basket
    C = C.astype(np.float32)
    return basket(C if O is None else O.astype(np.float32), C, sig, np.zeros((T, N), np.float32), np.full(N, T - 1) if last is None else last,
                  np.ones(T) if gate is None else gate, np.zeros(T), np.ones(T) if q is None else q, C, np.ones_like(C), 5, T, nmax, hold, 1, 5, 0,
                  0.0, stop, -1, 0.0, 0.33, park, 0, cost, 21, 0)


def flat():
    return np.full((T, N), 100.0), np.zeros((T, N), bool)


def test_buys_the_next_open_and_sells_after_the_hold():
    C, sig = flat()
    sig[10, 0] = True
    C[11:, 0] = 110.0          # the jump is at the open after the signal, so it is not earned
    C[31:, 0] = 121.0
    eq, *_, log = run(C, sig)
    assert (log[0, 1], log[0, 2]) == (11, 32)      # bought at t+1, flagged at 20 sessions held, sold at the next open
    assert eq[30] == pytest.approx(1.0) and eq[-1] == pytest.approx(1.1, rel=1e-5)


def test_costs_are_charged_on_both_sides():
    C, sig = flat()
    sig[10, 0] = True
    eq = run(C, sig, cost=100.0)[0]
    assert eq[-1] == pytest.approx(0.99 * 0.99, rel=1e-5)


def test_stop_is_on_the_close_and_fills_at_the_next_open():
    C, sig = flat()
    sig[10, 0] = True
    C[15, 0], C[16:, 0] = 79.0, 60.0
    eq, *_, log = run(C, sig, stop=0.2)
    assert log[0, 5] == 3 and log[0, 2] == 16 and eq[-1] == pytest.approx(0.6, rel=1e-5)


def test_switch_off_means_no_new_buys_but_keeps_holdings():
    C, sig = flat()
    sig[10, 0] = sig[14, 1] = True
    gate = np.ones(T)
    gate[12:] = 0
    log = run(C, sig, gate=gate, nmax=2)[4]
    assert [int(x) for x in log[:, 0]] == [0] and log[0, 2] == 32


def test_delisted_name_is_sold_at_its_last_price():
    C, sig = flat()
    sig[10, 0] = True
    C[14:, 0] = 20.0
    eq, *_, log = run(C, sig, last=np.array([14, T - 1, T - 1]))
    assert log[0, 5] == 5 and eq[-1] == pytest.approx(0.2, rel=1e-5)


def test_idle_cash_follows_qqq_when_parked_there():
    C, sig = flat()
    q = np.linspace(1, 2, T)
    assert run(C, sig, park=1, q=q)[0][-1] == pytest.approx(q[-1] / q[4], rel=1e-5)


def test_switch_needs_a_washout_and_qqq_over_its_200_day():
    from episodes import switch
    n = 200
    share = pd.Series(np.full(n, 0.6))
    share[130] = 0.34
    qqq = pd.Series(np.full(n, 90.0))
    qqq[140:] = 110.0
    on = switch(SimpleNamespace(mk=pd.DataFrame(dict(uni200=share, qqq=qqq, q200=100.0))))
    assert not on[:140].any() and on[140:].all()
    share[130] = 0.36
    assert not switch(SimpleNamespace(mk=pd.DataFrame(dict(uni200=share, qqq=qqq, q200=100.0)))).any()


def test_washouts_split_after_half_a_year_off():
    from episodes import episodes
    gate = np.zeros(600, bool)
    gate[[10, 20, 120, 300, 301]] = True
    assert episodes(gate, 0) == [[10, 120], [300, 301]]
