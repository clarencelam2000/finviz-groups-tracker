"""top_rs_days20 (TOP-RS-SCORE): how many of the last 20 picks dates a ticker was on the Top RS list."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import collect_picks as cp  # noqa: E402
import price_history as ph  # noqa: E402


def _rows(n_dates, tickers_by_date):
    out = []
    for i in range(n_dates):
        d = f"2026-11-{i + 1:02d}"
        for t in tickers_by_date(i):
            out.append((d, "top_rs", t))
        out.append((d, "leaders", "ZZZ"))  # other buckets never count
    return out


def test_counts_dates_in_window_today_included():
    rows = _rows(25, lambda i: ["AAA"] + (["BBB"] if i % 2 == 0 else []))
    today = "2026-11-25"
    got = cp.top_rs_days_in_window(rows, today)
    assert got["AAA"] == 20          # on all of the last 20 dates
    assert got["BBB"] == 10          # every other date; dates 6..25 -> 10 even-index days
    assert "ZZZ" not in got


def test_only_tickers_on_the_list_today():
    rows = _rows(5, lambda i: ["AAA"] if i < 4 else ["CCC"])
    got = cp.top_rs_days_in_window(rows, "2026-11-05")
    assert got == {"CCC": 1}


def test_short_history_and_duplicates():
    rows = [("2026-11-01", "top_rs", "AAA"), ("2026-11-01", "top_rs", "AAA")]
    assert cp.top_rs_days_in_window(rows, "2026-11-01") == {"AAA": 1}
    assert cp.top_rs_days_in_window([], "2026-11-01") == {}


def test_future_dates_ignored():
    rows = [("2026-11-01", "top_rs", "AAA"), ("2026-11-09", "top_rs", "AAA")]
    assert cp.top_rs_days_in_window(rows, "2026-11-01") == {"AAA": 1}


def test_merge_adds_days_only_to_named_tickers():
    out = ph.merge_rs_dvol({"A": {"e9": 1}, "B": {"e9": 2}}, {"A": 99, "B": 98}, {}, {"A": 17})
    assert out["A"]["top_rs_days20"] == 17 and "top_rs_days20" not in out["B"]
