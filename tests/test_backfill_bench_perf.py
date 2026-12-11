"""Tests for scripts/backfill_bench_perf.py (TAPE-1 SPY backfill)."""
import datetime as dt
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import backfill_bench_perf as bb  # noqa: E402


def _closes(n=300, start="2025-06-02"):
    """n weekday closes, rising 0.1% a day from 100."""
    d, out, c = dt.date.fromisoformat(start), {}, 100.0
    while len(out) < n:
        if d.weekday() < 5:
            out[d.isoformat()] = c
            c *= 1.001
        d += dt.timedelta(days=1)
    return out


def test_perf_windows_count_sessions_back():
    closes = _closes()
    last = sorted(closes)[-1]
    out = bb.perf_from_closes(closes, last)
    assert out["perf_day"] == pytest.approx(0.1, abs=0.005)
    assert out["perf_week"] == pytest.approx((1.001 ** 5 - 1) * 100, abs=0.005)
    assert out["perf_half"] == pytest.approx((1.001 ** 126 - 1) * 100, abs=0.005)


def test_year_is_calendar_and_ytd_uses_prior_year_close():
    closes = _closes()
    d = "2026-07-01"
    dates = sorted(closes)
    out = bb.perf_from_closes(closes, d)
    ref = max(x for x in dates if x <= "2025-07-01")
    assert out["perf_year"] == round((closes[d] / closes[ref] - 1) * 100, 2)
    dec31 = max(x for x in dates if x < "2026-01-01")
    assert out["perf_ytd"] == round((closes[d] / closes[dec31] - 1) * 100, 2)


def test_short_history_gives_none():
    closes = _closes(n=10)
    out = bb.perf_from_closes(closes, sorted(closes)[-1])
    assert out["perf_week"] is not None
    assert out["perf_month"] is None and out["perf_year"] is None


def test_missing_rows_skips_existing_non_sessions_and_out_of_range():
    closes = _closes()
    sessions = ["2026-07-01", "2026-07-02", "2026-07-03", "2026-07-06"]
    existing = [{"date": "2026-07-02", "ticker": "SPY"}, {"date": "2026-07-03", "ticker": "IWM"}]
    rows = bb.missing_rows(existing, sessions, "SPY", "2026-07-01", "2026-07-03", closes, "T")
    assert [r["date"] for r in rows] == ["2026-07-01", "2026-07-03"]
    r = rows[0]
    assert r["ticker"] == "SPY" and r["collected_at"] == "T"
    assert r["price"] == "" and r["perf_day"] != ""
    assert list(r) == bb.BENCH_CSV_COLUMNS


def test_closes_from_chart_uses_exchange_date():
    # 2026-07-01 20:00 UTC = 16:00 ET (gmtoffset -14400) -> 2026-07-01; 03:00 UTC next day
    # would be the previous evening ET.
    payload = {"chart": {"result": [{
        "meta": {"gmtoffset": -14400},
        "timestamp": [1782936000, 1782961200],
        "indicators": {"quote": [{"close": [10.0, None]}]},
    }]}}
    assert bb.closes_from_chart(payload) == {"2026-07-01": 10.0}


def test_replaced_rows_rewrites_only_the_range_and_blanks_quote_fields():
    from backfill_bench_perf import replaced_rows, BENCH_CSV_COLUMNS
    closes = {f"2026-11-{d:02d}": 100.0 + d for d in range(2, 31)}
    def row(d, t="SPY"):
        r = {c: "x" for c in BENCH_CSV_COLUMNS}
        r.update(date=d, ticker=t, collected_at="old", perf_day="9.99")
        return r
    existing = [row("2026-11-27"), row("2026-11-30"), row("2026-11-30", "QQQ")]
    out, n = replaced_rows(existing, "SPY", "2026-11-30", "2026-11-30", closes, "now")
    assert n == 1 and len(out) == 3
    assert out[0] is existing[0] and out[2] is existing[2]
    new = out[1]
    assert new["collected_at"] == "now" and new["price"] == "" and new["volume"] == ""
    assert new["perf_day"] == round((130 / 129 - 1) * 100, 2)
