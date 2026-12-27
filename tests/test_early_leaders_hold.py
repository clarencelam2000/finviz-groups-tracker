"""scripts/early_leaders_hold (EARLY-BASKET): the account engine buys at the next open, holds, stops, charges costs and counts a delisted name's
last price; the washout switch needs both halves. Synthetic prices, no network. Skipped where numba isn't installed (research-only dependency)."""
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

pytest.importorskip("numba")
HERE, MODS = str(Path(__file__).resolve().parent.parent / "scripts" / "early_leaders_hold"), ("account", "episodes", "events", "reentry")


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


# --- reentry.py (HOLD-REENTRY) ---

def one(C, X, B, q=None, xk=0, xv=0.0, bk=0, H=20, cost=0.0, last=None):
    from reentry import play
    C = C.astype(np.float32)
    return play(C, C, np.ones_like(C), np.ones(T) if q is None else q, np.full(N, T - 1) if last is None else last, np.array([10]), np.array([0]), X, B, xk, xv, bk, H, cost)[0]


def test_a_campaign_sells_the_next_open_sits_in_qqq_and_buys_back():
    C, X = flat()
    B, q = np.zeros((T, N), bool), np.ones(T)
    C[13:, 0] = 80.0                   # falls after the sale at 100, back to 88 after the buy-back at 80
    C[17:, 0] = 88.0
    X[11, 0] = True                    # seen at the close of 11, sold at the open of 12
    B[14, 0] = True                    # seen at the close of 14, bought at the open of 15
    q[13:] = 1.05                      # QQQ rises while the money is there
    end, _, _, days, buys, _ = one(C, X, B, q)
    assert end == pytest.approx(1.05 * 1.1 - 1, rel=1e-5)
    assert buys == 2 and days == 17    # 20 sessions, out at the closes of 12, 13 and 14


def test_an_exit_that_is_still_on_blocks_the_buy_back():
    C, X = flat()
    X[11:, 0] = True
    assert one(C, X, np.ones((T, N), bool))[4] == 1


def test_a_trailing_stop_counts_from_this_buys_high():
    C, X = flat()
    C[12:14, 0], C[14:, 0] = 130.0, 100.0      # 23% off the high: out at 20%, not at 30%
    B = np.zeros((T, N), bool)
    assert one(C, X, B, xk=1, xv=0.2, bk=-1)[3] < 20 and one(C, X, B, xk=1, xv=0.3, bk=-1)[3] == 20


def test_the_account_holds_like_basket_and_a_stopped_name_returns_only_when_allowed():
    from reentry import rotate
    C, sig = flat()
    sig[10, 0] = True
    C[13:, 0], C[17:, 0] = 75.0, 90.0           # 25% under cost: sold at the next open (75), then over the price it was sold at
    none, B = np.zeros((T, N), bool), np.ones((T, N), bool)
    go = lambda b, back: rotate(C.astype(np.float32), C.astype(np.float32), sig, np.zeros((T, N), np.float32), np.full(N, T - 1), np.ones(T), np.ones(T), none, b, 5, T, 1, 30, .2, 0., back)  # noqa: E731
    plain, *_ = run(C, sig, hold=30, stop=0.2)
    assert go(B, 0)[0][-1] == pytest.approx(plain[-1], rel=1e-5) == pytest.approx(0.75, rel=1e-5)
    log = go(B, 1)[3]
    assert len(log) == 2 and log[1, 1] > log[0, 2] and log[0, 3] == pytest.approx(-0.25 / 0.75, rel=1e-4)


def test_schedules_and_the_same_days_placebo():
    from reentry import blocks, follow, schedule
    C, _ = flat()
    g, q, last = np.ones((T, N), np.float32), np.ones(T), np.full(N, T - 1)
    g[12:15, 0] = 0.2                           # weak at the closes of 12 to 14: out from the open of 13, back at the open of 16
    q[14:] = 1.10
    C[16:, 0] = 100.0
    t0, jj = np.array([10]), np.array([0])
    S = schedule(g, last, t0, jj, 20, .5, True)
    assert list(np.where(~S[0])[0] + 11) == [13, 14, 15] and schedule(g, last, t0, jj, 20, .5, False)[0].sum() == 2
    C = C.astype(np.float32)
    assert follow(C, C, q, last, t0, jj, S, 20, 0.)[0, 0] == pytest.approx(0.10) and follow(C, C, q, last, t0, jj, np.ones_like(S), 20, 0.)[0, 0] == pytest.approx(0)
    assert follow(C, C, q, last, t0, jj, S, 20, 0.)[0, 0] == pytest.approx(one(C, g < .5, g >= .5, q)[0])        # the two engines agree
    lo, hi, up, n = blocks(np.repeat([2001, 2002, 2003], 5), np.repeat([1., 1., -1.], 5))
    assert (up, n) == (2, 3) and lo < 0 < hi


def test_score_and_ranks():
    from reentry import carry, choose, night_ic, score
    R = np.array([[0.1, -0.05, -0.2, 100, 2, 1.3], [1.2, 0.9, -0.1, 200, 1, 2.4], [-0.6, -0.7, -0.6, 50, 3, 1.0]])
    h = np.array([[0.0, -0.1, -0.3, 252, 1, 1.3], [1.5, 1.1, -0.1, 252, 1, 2.6], [0.4, 0.2, -0.4, 252, 1, 2.1]])
    s = score(R, h, np.ones(3, bool))
    assert s["med"] == pytest.approx(10) and s["beat_q"] == pytest.approx(100 / 3) and s["kept"] == pytest.approx(50)    # two names doubled, one of them still made 50%
    g, a = np.repeat([0, 1], 30), np.tile(np.arange(30.0), 2)
    assert night_ic(g, a, np.r_[a[:30], -a[:30]]) == pytest.approx([1, -1])
    X = {"x": np.random.default_rng(0).random(700), "y": np.random.default_rng(1).random(700)}
    X["twin of x"] = X["x"] * 2
    z = np.random.default_rng(2).normal(0, .1, 130)
    got = choose({"x": .1 + z, "twin of x": .09 + z, "y": -.05 + z}, X, np.ones(130, bool), k=2)
    assert [n for n, _ in got] == ["x", "y"] and got[1][1] == -1
    d = pd.DataFrame(dict(med_q=[1., 2, 3], mean=[1., 2, 3], dd=[-3., -2, -1]), index=list("abc"))
    assert carry(d, d, 1) == (pytest.approx(1.0), ["c"])
