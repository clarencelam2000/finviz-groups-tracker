"""GAP-ORDER: which of the entry and the stop a day touched first."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from analyze_gap_order import order  # noqa: E402


def test_order_of_a_day_that_touched_both():
    day = lambda *hl: pd.DataFrame(hl, columns=["high", "low"])  # noqa: E731
    assert order(day((9.8, 9), (11, 10)), 10, 9) == "dipped first"
    assert order(day((11, 10), (9.8, 9)), 10, 9) == "stopped"
    assert order(day((9.8, 9), (11, 10), (9.8, 8.9)), 10, 9) == "stopped"       # dipped, broke out, then came back to the stop
    assert order(day((11, 8.9), (11, 10)), 10, 9) == "same bar"
    assert order(day((11, 9.5)), 10, 9) == "not both"
