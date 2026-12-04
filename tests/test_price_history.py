"""Tests for scripts/price_history.py (close_spark for the R2 3-up burst rule). No network."""
import sys

import pytest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
import price_history as ph  # noqa: E402

GMT_OFFSET_ET = -18000  # EST


def _ts(date_str):
    """Epoch for 09:30 ET on date_str (how Yahoo stamps a daily bar)."""
    d = datetime.strptime(date_str, "%Y-%m-%d").replace(hour=14, minute=30, tzinfo=timezone.utc)
    return int(d.timestamp())


def _payload(bars, offset=GMT_OFFSET_ET):
    return {"chart": {"result": [{
        "meta": {"gmtoffset": offset},
        "timestamp": [_ts(d) for d, _ in bars],
        "indicators": {"quote": [{"close": [c for _, c in bars]}]},
    }]}}


DAYS = ["2026-11-23", "2026-11-24", "2026-11-25", "2026-11-26", "2026-11-28",
        "2026-11-30", "2026-12-01", "2026-12-02"]


class TestClosesFromChart:
    def test_last_n_closes_ending_on_date(self):
        bars = [(d, 100 + i) for i, d in enumerate(DAYS)]
        out = ph.closes_from_chart(_payload(bars), "2026-12-02", n=6)
        assert out == "102|103|104|105|106|107"

    def test_bars_after_date_are_dropped(self):
        bars = [(d, 100 + i) for i, d in enumerate(DAYS)]
        out = ph.closes_from_chart(_payload(bars), "2026-12-01", n=4)
        assert out == "103|104|105|106"

    def test_stale_series_returns_blank(self):
        # Yahoo hasn't posted the picks date's bar → never shift the window by a day.
        bars = [(d, 100 + i) for i, d in enumerate(DAYS[:-1])]
        assert ph.closes_from_chart(_payload(bars), "2026-12-02") == ""

    def test_too_few_bars_returns_blank(self):
        bars = [(d, 100.0) for d in DAYS[-3:]]
        assert ph.closes_from_chart(_payload(bars), "2026-12-02") == ""

    def test_null_closes_skipped(self):
        bars = [(d, 100 + i) for i, d in enumerate(DAYS)]
        bars[-2] = (bars[-2][0], None)
        out = ph.closes_from_chart(_payload(bars), "2026-12-02", n=4)
        assert out == "103|104|105|107"

    def test_decimal_formatting(self):
        bars = [(d, c) for d, c in zip(DAYS[-4:], [10.5, 10.25, 10.123456, 11.0])]
        assert ph.closes_from_chart(_payload(bars), "2026-12-02") == "10.5|10.25|10.1235|11"

    def test_malformed_payload_returns_blank(self):
        assert ph.closes_from_chart({}, "2026-12-02") == ""
        assert ph.closes_from_chart({"chart": {"result": None}}, "2026-12-02") == ""


class TestFetchCloseSparks:
    def test_fills_each_unique_ticker_once(self):
        calls = []

        def fetch(sym):
            calls.append(sym)
            return _payload([(d, 100 + i) for i, d in enumerate(DAYS)])

        out = ph.fetch_close_sparks(["AAA", "BBB", "AAA"], "2026-12-02", fetch=fetch, delay_s=0)
        assert calls == ["AAA", "BBB"]
        assert out["AAA"] and out["BBB"]

    def test_failure_is_blank_not_fatal(self):
        def fetch(sym):
            if sym == "BAD":
                raise OSError("boom")
            return _payload([(d, 1.0) for d in DAYS])

        out = ph.fetch_close_sparks(["BAD", "OK"], "2026-12-02", fetch=fetch, delay_s=0)
        assert out == {"BAD": "", "OK": "1|1|1|1|1|1"}

    def test_circuit_breaker_stops_after_consecutive_failures(self):
        calls = []

        def fetch(sym):
            calls.append(sym)
            raise OSError("blocked")

        tickers = [f"T{i}" for i in range(10)]
        out = ph.fetch_close_sparks(tickers, "2026-12-02", fetch=fetch, delay_s=0,
                                    max_consecutive_failures=3)
        assert len(calls) == 3
        assert set(out) == set(tickers) and all(v == "" for v in out.values())

    def test_stale_success_resets_breaker(self):
        seq = iter([OSError("x"), OSError("x"), "stale", OSError("x"), OSError("x"), "ok"])

        def fetch(sym):
            v = next(seq)
            if isinstance(v, Exception):
                raise v
            bars = [(d, 1.0) for d in (DAYS[:-1] if v == "stale" else DAYS)]
            return _payload(bars)

        out = ph.fetch_close_sparks([f"T{i}" for i in range(6)], "2026-12-02", fetch=fetch,
                                    delay_s=0, max_consecutive_failures=3)
        assert out["T5"] != ""

    def test_yahoo_symbol(self):
        assert ph.yahoo_symbol("brk.b") == "BRK-B"
        assert ph.yahoo_symbol("BRK-B") == "BRK-B"


# ---------------------------------------------------------------------------
# 21EMA reclaim reference (BARS-P1)
# ---------------------------------------------------------------------------

class TestDailyClosesFromChart:
    def test_excludes_before_date_and_later(self):
        bars = [(d, 100 + i) for i, d in enumerate(DAYS)]
        out = ph.daily_closes_from_chart(_payload(bars), "2026-12-01")
        assert [d for d, _ in out] == DAYS[:-2]   # 12-01 (today's partial bar) and 12-02 dropped
        assert out[-1] == ("2026-11-30", 105.0)

    def test_null_closes_skipped_and_malformed_empty(self):
        bars = [(DAYS[0], 1.0), (DAYS[1], None), (DAYS[2], 3.0)]
        assert ph.daily_closes_from_chart(_payload(bars), "2026-12-31") == [
            (DAYS[0], 1.0), (DAYS[2], 3.0)]
        assert ph.daily_closes_from_chart({}, "2026-12-01") == []


class TestEmaLast:
    def test_matches_pandas_ewm_adjust_false(self):
        import pandas as pd
        closes = [100 + (i % 7) * 1.5 - i * 0.1 for i in range(130)]
        want = pd.Series(closes).ewm(span=21, adjust=False).mean().iloc[-1]
        assert abs(ph.ema_last(closes) - want) < 1e-9

    def test_constant_series_is_constant(self):
        assert ph.ema_last([50.0] * 70) == pytest.approx(50.0)

    def test_too_few_bars_is_none(self):
        assert ph.ema_last([1.0] * 62) is None          # EMA_MIN_BARS = 63
        assert ph.ema_last([1.0] * 63) == pytest.approx(1.0)
        assert ph.ema_last([]) is None


class TestFetchEma21:
    @staticmethod
    def _long_payload(n=80, start="2026-08-01"):
        from datetime import timedelta
        d0 = datetime.strptime(start, "%Y-%m-%d")
        bars = [((d0 + timedelta(days=i)).strftime("%Y-%m-%d"), 10.0) for i in range(n)]
        return _payload(bars)

    def test_fills_and_failure_is_none(self):
        def fetch(sym):
            if sym == "BAD":
                raise OSError("boom")
            return self._long_payload()

        out = ph.fetch_ema21(["OK", "BAD", "OK"], "2026-12-31", fetch=fetch, delay_s=0)
        assert out["OK"] == pytest.approx(10.0)
        assert out["BAD"] is None

    def test_short_series_is_none(self):
        out = ph.fetch_ema21(["IPO"], "2026-12-31", fetch=lambda s: self._long_payload(n=30),
                             delay_s=0)
        assert out == {"IPO": None}

    def test_circuit_breaker(self):
        calls = []

        def fetch(sym):
            calls.append(sym)
            raise OSError("blocked")

        out = ph.fetch_ema21([f"T{i}" for i in range(8)], "2026-12-31", fetch=fetch,
                             delay_s=0, max_consecutive_failures=3)
        assert len(calls) == 3 and all(v is None for v in out.values())
