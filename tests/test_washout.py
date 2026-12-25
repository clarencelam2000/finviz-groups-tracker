"""The nightly washout switch (WASHOUT-SWITCH, scripts/washout.py): each half, the look-back, and the radar block."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import washout as w  # noqa: E402

D = pd.bdate_range("2024-01-02", periods=600)


def _panel(share_low=None, at=500, n=40):
    """n steadily rising names; at `at` a share of them closes far under its 200-day for 3 sessions."""
    base = np.linspace(100, 160, len(D))
    C = np.repeat(base[:, None], n, 1)
    if share_low is not None:
        C[at:at + 3, : n - round(share_low * n)] = 50.0
    return pd.DataFrame(C, index=D, columns=[f"N{i}" for i in range(n)])


def _qqq(end=None, dip=None, at=500):
    q = np.linspace(400, 640, len(D))
    if dip is not None:
        q[at:at + 3] = q[:at].max() * (1 - dip)
    if end is not None:
        q[-1] = end
    return pd.Series(q, index=D)


def _read(C, q):
    return w.washout(C, q, min_names=20)


def test_calm_market_is_off():
    o = _read(_panel(), _qqq())
    assert not o["on"] and not o["washed"] and not o["near"] and o["turned"] and o["left"] is None
    assert o["low"] == 1.0 and o["off_low"] == 0.0 and o["on_since"] is None


def test_the_share_line_makes_the_washout_half():
    o = _read(_panel(0.35), _qqq())
    assert o["on"] and o["washed"] and o["low"] == 0.35 and o["low_date"] == D[500].strftime("%Y-%m-%d")
    assert not _read(_panel(0.375), _qqq())["washed"]


def test_a_near_miss_needs_qqq_down_too_and_never_turns_it_on():
    assert not _read(_panel(0.4), _qqq())["near"] and not _read(_panel(0.4), _qqq(dip=0.13))["near"]
    o = _read(_panel(0.4), _qqq(dip=0.15))
    assert o["near"] and o["turned"] and not o["washed"] and not o["on"]
    assert not _read(_panel(0.425), _qqq(dip=0.2))["near"]
    fall = _read(_panel(), _qqq(dip=0.3))                # QQQ's fall alone is no washout
    assert not fall["washed"] and not fall["near"] and not fall["on"]


def test_qqq_under_its_200_day_keeps_it_off():
    o = _read(_panel(0.3), _qqq(end=300))
    assert o["washed"] and not o["turned"] and not o["on"] and o["on_sessions"] == 0


def test_the_washout_leaves_after_126_sessions():
    last = len(D) - 1
    at = last - (w.WO_LOOK - 1) - 2                      # the third washed-out close is the oldest one that still counts
    o = _read(_panel(0.3, at=at), _qqq())
    assert o["washed"] and o["left"] == 0                # tonight is the last session it counts
    assert _read(_panel(0.3, at=at + 1), _qqq())["left"] == 1
    assert not _read(_panel(0.3, at=at - 1), _qqq())["washed"]


def test_on_since_is_the_first_session_of_the_run():
    o = _read(_panel(0.3), _qqq())
    assert o["on_since"] == D[500].strftime("%Y-%m-%d") and o["on_sessions"] == len(D) - 500


def test_no_reading_when_tonights_qqq_is_missing():
    """Yahoo serves null closes after some closes: an older QQQ price must not be shown under tonight's date."""
    q = _qqq(end=300)
    assert _read(_panel(0.3), q.iloc[:-1]) is None
    q.iloc[-1] = np.nan
    assert _read(_panel(0.3), q) is None
    q = _qqq()
    q.iloc[550] = np.nan                                 # an interior gap is filled
    assert _read(_panel(0.3), q)["on"]


def test_no_reading_on_thin_or_short_data():
    assert w.washout(_panel(), _qqq()) is None           # 40 names, 500 needed
    assert _read(_panel().iloc[-150:], _qqq().iloc[-150:]) is None


def test_share_counts_only_names_with_a_200_day():
    C = _panel()
    C.iloc[:450, :10] = np.nan
    assert w.share_above(C, least=20).iloc[-1] == 1.0 and w.share_above(C, least=35).isna().iloc[-1]


def test_waves_carry_the_block():
    import theme_radar as tr
    src = Path(tr.__file__).read_text()
    assert '"emergence", "fallen", "washout"' in src
