"""EDGE-STRICT-STOP: the ex-leader signal finder and the entry-day stop."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import analyze_fallen_strict as fs  # noqa: E402
import edge_board as eb  # noqa: E402
import edge_board_replay as rp  # noqa: E402


def _path(rs_top=95.0):
    """Up to 200, down 50% to 100, then back up through its 200-day average."""
    c = np.r_[np.linspace(100, 200, 260), np.linspace(199, 100, 120), np.linspace(101, 170, 90)]
    rs = np.r_[np.full(260, rs_top), np.full(210, 30.0)]
    return c, np.full(len(c), 1e6), rs


def test_first_close_back_over_the_200_day_fires_once_with_the_right_kind():
    c, v, rs = _path()
    out = fs.events(c, v, rs)
    s = pd.Series(c).rolling(200).mean().to_numpy()
    assert len(out) == 1
    t, kind, fall = out[0]
    assert kind == "exl" and abs(fall - 0.5) < 1e-9 and c[t] > s[t] and c[t - 1] <= s[t - 1]
    assert [k for _, k, _ in fs.events(*_path(rs_top=70.0))] == ["never"]
    assert fs.events(c, v, rs, first=t + 1) == []


def test_no_signal_without_the_fall_the_lost_rs_or_the_volume():
    c, v, rs = _path()
    assert fs.events(150 + (c - 150) * 0.2, v, rs) == []
    assert fs.events(c, v, np.full(len(c), 95.0)) == []
    assert fs.events(c, v / 1000, rs) == []


def test_the_live_edge_counts_a_stop_hit_on_the_entry_day():
    assert eb.EDGES["fl"]["strict"] is True and rp.CHARACTER["fl"] is rp.fallen_200


def test_row_stats():
    r = fs.row(pd.Series([2.0, -1.0, -1.0, 12.0]), pd.Series([2020, 2020, 2023, 2023]))
    assert (r["n"], r["r"], r["win"], r["r10"], r["yp"], r["yn"]) == (4, 3.0, 0.5, 0.25, 2, 2) and r["t1"] == 0.0
