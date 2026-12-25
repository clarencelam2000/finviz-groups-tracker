"""FUND-EARLY study code: numbers count only from the session after they were filed, and clean growth means what the doc says."""
import sys
from pathlib import Path

import pytest

pytest.importorskip("pyarrow")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

FUND = Path(__file__).resolve().parent.parent / "scripts" / "leader_greens" / "fundamentals"
sys.path.insert(0, str(FUND))
import clean_growth as cg  # noqa: E402
import fund_attach as fa  # noqa: E402


def test_filing_counts_from_the_next_session_and_goes_stale():
    ev = pd.DataFrame(dict(date=pd.to_datetime(["2025-05-05", "2025-05-06", "2025-05-07", "2026-03-02"]), ticker="AAA"))
    q = pd.DataFrame(dict(ticker=["AAA"], end=pd.to_datetime(["2025-03-31"]), known=pd.to_datetime(["2025-05-06"]), stale=[200], v=[1.0]))
    got = fa._asof(ev, q, "known", "stale").v.tolist()
    assert np.isnan(got[0]) and np.isnan(got[1])  # before and ON the filing day: not known yet
    assert got[2] == 1.0
    assert np.isnan(got[3])  # 300 days later: too old


def test_latest_filing_wins():
    ev = pd.DataFrame(dict(date=pd.to_datetime(["2025-09-01"]), ticker="AAA"))
    q = pd.DataFrame(dict(ticker="AAA", known=pd.to_datetime(["2025-05-06", "2025-08-05"]), stale=200, v=[1.0, 2.0]))
    assert fa._asof(ev, q, "known", "stale").v.tolist() == [2.0]


def test_clean_growth_rule():
    w = pd.DataFrame(dict(fs_rev_g0=[25, 25, 24.9, 60, 60], fs_rev_g1=[25, 24, 80, 60, 60], fs_sh_g=[9.9, 0, 0, 10, np.nan]))
    m, ok = cg.clean(w)
    assert m.tolist() == [True, False, False, False, False]
    assert ok.tolist() == [True, True, True, True, False]


def test_gap_compares_inside_a_cell_only():
    y, cell = np.array([10.0, 4.0, 100.0, 1.0]), np.array([0, 0, 1, 2])
    on, off = np.array([True, False, True, False]), np.array([False, True, False, True])
    assert cg.gap(on, off, y, cell) == 6.0  # cell 1 has no one to compare with, so it is left out


def test_no_contact_email_in_the_study_code():
    import re
    for p in FUND.iterdir():
        if p.is_file():
            assert not re.search(r"[\w.]+@(gmail|outlook|icloud|yahoo)\.", p.read_text()), p.name


def test_dated_quarter_is_used_only_105_days_after_it_ends():
    src = (FUND / "dated.py").read_text()
    assert "105, 20" in src and "pd.Timedelta(days=LAG)" in src
    d = pd.DatetimeIndex(["2025-07-13", "2025-07-14", "2025-07-15"]) - pd.Timedelta(days=105)
    assert [str(q) for q in pd.PeriodIndex(d, freq="Q") - 1] == ["2024Q4", "2024Q4", "2025Q1"]


def test_share_growth_undoes_a_later_split_and_drops_unit_errors():
    import survivorship as sv
    got = sv.share_growth(np.array([893.0, 4.0, 100.0, -60.0, 90150.0, 900.0]), np.array([10.0, 10.0, 1.0, 1.0, 1.0, 1.0]))
    assert abs(got[0] - -0.7) < 1e-9  # 10-for-1 split on one side only: undone
    assert got[1] == pytest.approx(4.0)  # both sides already adjusted: left alone
    assert got[2] == pytest.approx(100.0)  # real new shares stay
    assert np.isnan(got[3]) and np.isnan(got[4]) and got[5] == pytest.approx(900.0)
