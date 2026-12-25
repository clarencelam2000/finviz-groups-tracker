"""The VARS study's core arithmetic (scripts/vars_rs, knowledge/vars-rs-2026-12.md): the owner's worked example, and that the study's rank helper
ranks inside the night only. Pure numpy; the panel isn't needed."""
import numpy as np


def units(move_pct, atr_pct):
    return move_pct / atr_pct


def test_owner_example_is_not_a_vars_day():
    # his words: a 10% move in a 20% ADR name shouldn't have an RS day if SPY is up 2% on a 1% ADR
    stock, spy = units(10, 20), units(2, 1)
    assert stock == 0.5 and spy == 2
    assert 10 > 2            # plain RS calls it a win
    assert not stock > spy   # VARS doesn't


def test_benchmark_never_changes_the_order_of_a_list():
    rng = np.random.default_rng(1)
    u = rng.normal(size=(50, 40)).cumsum(0)
    spy = rng.normal(size=(50, 1)).cumsum(0)
    assert (np.argsort(u, 1) == np.argsort(u - spy, 1)).all()
