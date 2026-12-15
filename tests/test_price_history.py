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
        bars = [(DAYS[0], 1.0), (DAYS[1], None), (DAYS[2], 1.3)]
        assert ph.daily_closes_from_chart(_payload(bars), "2026-12-31") == [
            (DAYS[0], 1.0), (DAYS[2], 1.3)]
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


# ---------------------------------------------------------------------------
# ATRP regime read (ATRP-REGIME)
# ---------------------------------------------------------------------------
from datetime import timedelta  # noqa: E402
import json  # noqa: E402


def _trading_days(n, end="2026-12-04"):
    """n consecutive weekday dates ending on `end` (holidays ignored — irrelevant here)."""
    d = datetime.strptime(end, "%Y-%m-%d")
    out = []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.strftime("%Y-%m-%d"))
        d -= timedelta(days=1)
    return out[::-1]


def _ohlc_bars(n, wide_last=0, base_range=2.0, wide_range=4.0, close=100.0):
    """Flat 100 close; each bar's high/low straddle it. Last `wide_last` bars are wider."""
    days = _trading_days(n)
    bars = []
    for i, d in enumerate(days):
        r = wide_range if i >= n - wide_last else base_range
        bars.append((d, close + r / 2, close - r / 2, close))
    return bars


def _ohlc_payload(bars, offset=GMT_OFFSET_ET):
    return {"chart": {"result": [{
        "meta": {"gmtoffset": offset},
        "timestamp": [_ts(d) for d, *_ in bars],
        "indicators": {"quote": [{"high": [b[1] for b in bars], "low": [b[2] for b in bars],
                                  "close": [b[3] for b in bars]}]},
    }]}}


class TestAtrWilder:
    def test_seed_is_mean_of_first_period_trs_then_wilder(self):
        bars = [("d%d" % i, 10 + i, 10, 10 + i) for i in range(16)]  # TRs grow
        atr = ph.atr_wilder(bars, period=14)
        assert atr[:13] == [None] * 13
        trs = [bars[0][1] - bars[0][2]] + [
            max(h - l, abs(h - bars[i - 1][3]), abs(l - bars[i - 1][3]))
            for i, (_, h, l, _) in enumerate(bars) if i > 0]
        assert atr[13] == pytest.approx(sum(trs[:14]) / 14)
        assert atr[14] == pytest.approx((atr[13] * 13 + trs[14]) / 14)

    def test_constant_range_gives_constant_atr(self):
        atr = ph.atr_wilder(_ohlc_bars(30), period=14)
        assert all(a == pytest.approx(2.0) for a in atr[13:])


class TestAtrpStats:
    def test_steady_volatility_has_no_streak(self):
        s = ph.atrp_stats(_ohlc_bars(120), "2026-12-04")
        assert s["atrp"] == pytest.approx(2.0)
        assert s["ratio"] == pytest.approx(1.0)
        assert s["streak"] == 0 and s["base_pre"] is None

    def test_elevated_run_counts_streak_and_uncontaminated_baseline(self):
        s = ph.atrp_stats(_ohlc_bars(160, wide_last=21), "2026-12-04")
        assert s["streak"] == 21
        assert s["ratio"] > 1.2
        # pre-streak baseline is the old normal (2%), below the rolling avg the run inflates
        assert s["base_pre"] == pytest.approx(2.0)
        assert s["avg50"] > s["base_pre"]

    def test_base_pre_none_without_a_full_window_before_streak(self):
        # 112 bars = 42 warmup + 49 + 21: the streak starts on the first day the 50-session
        # average exists, so there is no full window before it.
        s = ph.atrp_stats(_ohlc_bars(112, wide_last=21), "2026-12-04")
        assert s is not None and s["streak"] == 21 and s["base_pre"] is None

    def test_streak_is_capped_by_available_history(self):
        # the average only exists from the 50th post-warmup bar, so a run that began before
        # then counts from there (a 1y pull leaves room for a ~159-session streak)
        s = ph.atrp_stats(_ohlc_bars(100, wide_last=21), "2026-12-04")
        assert s["streak"] == 9

    def test_stale_or_short_series_is_none(self):
        assert ph.atrp_stats(_ohlc_bars(120), "2026-12-07") is None
        assert ph.atrp_stats(_ohlc_bars(80), "2026-12-04") is None  # 80-42 < 50
        assert ph.atrp_stats([], "2026-12-04") is None


class TestOhlcFromChart:
    def test_drops_later_and_null_bars(self):
        bars = _ohlc_bars(5)
        p = _ohlc_payload(bars)
        p["chart"]["result"][0]["indicators"]["quote"][0]["high"][1] = None
        out = ph.ohlc_from_chart(p, bars[3][0])
        assert [d for d, *_ in out] == [bars[0][0], bars[2][0], bars[3][0]]

    def test_malformed_is_empty(self):
        assert ph.ohlc_from_chart({}, "2026-12-04") == []


class TestFetchPriceReads:
    def test_one_fetch_feeds_both_reads(self):
        calls = []

        def fetch(sym):
            calls.append(sym)
            return _ohlc_payload(_ohlc_bars(160, wide_last=21))
        sparks, atrp = ph.fetch_price_reads(["AAA"], "2026-12-04", fetch=fetch, delay_s=0)
        assert calls == ["AAA"]
        assert sparks["AAA"] == "100|100|100|100|100|100"
        assert atrp["AAA"]["streak"] == 21

    def test_atrp_error_keeps_close_spark(self, monkeypatch):
        def boom(*a, **k):
            raise ValueError("odd payload")
        monkeypatch.setattr(ph, "atrp_stats", boom)
        sparks, atrp = ph.fetch_price_reads(
            ["AAA", "BBB"], "2026-12-04", delay_s=0, max_consecutive_failures=1,
            fetch=lambda sym: _ohlc_payload(_ohlc_bars(160)))
        # close_spark survives, and an ATRP error doesn't trip the endpoint circuit breaker
        assert sparks == {"AAA": "100|100|100|100|100|100", "BBB": "100|100|100|100|100|100"}
        assert atrp == {"AAA": None, "BBB": None}

    def test_failure_is_none(self):
        def fetch(sym):
            raise OSError("down")
        sparks, atrp = ph.fetch_price_reads(["BAD"], "2026-12-04", fetch=fetch, delay_s=0)
        assert sparks == {"BAD": ""} and atrp == {"BAD": None}


def test_write_atrp_json_omits_missing(tmp_path):
    path = tmp_path / "atrp_latest.json"
    n = ph.write_atrp_json(path, "2026-12-04", {"A": {"atrp": 4.87, "streak": 21}, "B": None},
                           generated_at="2026-12-04T22:00:00Z")
    doc = json.loads(path.read_text())
    assert n == 1 and list(doc["tickers"]) == ["A"]
    assert doc["date"] == "2026-12-04" and doc["avg_window"] == ph.ATRP_AVG_WINDOW


# ---------------------------------------------------------------------------
# Opening range (OR-FLAG, issue #453)
# ---------------------------------------------------------------------------
from zoneinfo import ZoneInfo  # noqa: E402

_ET = ZoneInfo("America/New_York")


def _ts_et(y, mo, d, h, mi):
    return int(datetime(y, mo, d, h, mi, tzinfo=_ET).timestamp())


def _or_payload(bars):
    """bars: [(ts, high, low)] → Yahoo 30m chart JSON."""
    return {"chart": {"result": [{
        "meta": {"exchangeTimezoneName": "America/New_York"},
        "timestamp": [b[0] for b in bars],
        "indicators": {"quote": [{
            "open": [b[2] for b in bars], "high": [b[1] for b in bars],
            "low": [b[2] for b in bars], "close": [b[2] for b in bars],
            "volume": [100 for _ in bars],
        }]},
    }]}}


class TestOpeningRangeFromChart:
    NOW = datetime(2026, 12, 4, 10, 6, tzinfo=_ET)

    def test_returns_first_bar_high_low(self):
        p = _or_payload([(_ts_et(2026, 12, 4, 9, 30), 52.1, 51.4),
                         (_ts_et(2026, 12, 4, 10, 0), 53.0, 51.0)])
        assert ph.opening_range_from_chart(p, "2026-12-04", self.NOW) == (52.1, 51.4)

    def test_none_when_first_bar_not_finished(self):
        p = _or_payload([(_ts_et(2026, 12, 4, 9, 30), 52.1, 51.4)])
        early = datetime(2026, 12, 4, 9, 55, tzinfo=_ET)
        assert ph.opening_range_from_chart(p, "2026-12-04", early) is None

    def test_none_when_no_0930_bar_for_date(self):
        # halted at the open: first bar Yahoo has is 10:00; and yesterday's bar is ignored
        p = _or_payload([(_ts_et(2026, 12, 3, 9, 30), 50.0, 49.0),
                         (_ts_et(2026, 12, 4, 10, 0), 53.0, 51.0)])
        assert ph.opening_range_from_chart(p, "2026-12-04", self.NOW) is None

    def test_none_when_flat_bar(self):
        p = _or_payload([(_ts_et(2026, 12, 4, 9, 30), 51.4, 51.4)])
        assert ph.opening_range_from_chart(p, "2026-12-04", self.NOW) is None

    def test_none_on_malformed_payload(self):
        assert ph.opening_range_from_chart({"chart": {}}, "2026-12-04", self.NOW) is None


class TestFetchOpeningRanges:
    NOW = datetime(2026, 12, 4, 10, 6, tzinfo=_ET)

    def test_isolates_failures_and_dedupes(self):
        good = _or_payload([(_ts_et(2026, 12, 4, 9, 30), 10.5, 10.0)])

        def fetch(sym):
            if sym == "BAD":
                raise OSError("boom")
            return good
        out = ph.fetch_opening_ranges(["AAA", "BAD", "AAA", "BRK.B"], "2026-12-04",
                                      now_et=self.NOW, fetch=fetch, delay_s=0)
        assert out == {"AAA": (10.5, 10.0), "BAD": None, "BRK.B": (10.5, 10.0)}

    def test_circuit_breaker(self):
        calls = []

        def fetch(sym):
            calls.append(sym)
            raise OSError("down")
        out = ph.fetch_opening_ranges([f"T{i}" for i in range(8)], "2026-12-04",
                                      now_et=self.NOW, fetch=fetch, delay_s=0,
                                      max_consecutive_failures=3)
        assert len(calls) == 3
        assert all(v is None for v in out.values()) and len(out) == 8


# ── SPLIT-ADJ (2026-12-15): unadjusted splits applied, bad-data jumps cut ─────────────────
# (replaced PRICE-BREAK-PY's cut at any 2.5x move; the cleaner is tested in test_yahoo_splits.py)

def _with_split(payload, date_str, num, den):
    payload["chart"]["result"][0]["events"] = {"splits": {str(_ts(date_str)): {
        "date": _ts(date_str), "numerator": num, "denominator": den, "splitRatio": f"{num}:{den}"}}}
    return payload


class TestSplitCleanup:
    def test_close_spark_applies_a_listed_unadjusted_split(self):
        closes = [80, 79, 78, 77, 19.5, 19.4, 19.6, 19.8]          # 4:1 on day 5, left unadjusted
        p = _with_split(_payload(list(zip(DAYS, closes))), DAYS[4], 4, 1)
        assert ph.closes_from_chart(p, DAYS[-1], n=6, min_bars=4) == "19.5|19.25|19.5|19.4|19.6|19.8"

    def test_close_spark_cuts_at_an_unlisted_jump_without_volume(self):
        closes = [80, 79, 78, 77, 19.5, 19.4, 19.6, 19.8]          # no event, no volume
        out = ph.closes_from_chart(_payload(list(zip(DAYS, closes))), DAYS[-1], n=6, min_bars=4)
        assert out == "19.5|19.4|19.6|19.8"
        short = [80, 79, 78, 77, 76, 75, 19.6, 19.8]               # only 2 bars after: no spark
        assert ph.closes_from_chart(_payload(list(zip(DAYS, short))), DAYS[-1], n=6, min_bars=4) == ""

    def test_atrp_and_ema21_keep_history_across_a_listed_split(self):
        bars = _ohlc_bars(160, close=80.0)
        days = [b[0] for b in bars]
        after = [(d, h / 4, l / 4, c / 4) for d, h, l, c in bars[-30:]]
        split = bars[:-30] + after
        p = _with_split(_ohlc_payload(split), days[-30], 4, 1)
        _sparks, atrp = ph.fetch_price_reads(["EMBJ"], days[-1], fetch=lambda s: p, delay_s=0)
        assert atrp["EMBJ"]["atrp"] == pytest.approx(0.5 / 20 * 100, rel=1e-3)   # range 0.5 on 20
        cp = _with_split(_payload([(d, c) for d, _, _, c in split]), days[-30], 4, 1)
        ema = ph.fetch_ema21(["EMBJ"], "2099-01-01", fetch=lambda s: cp, delay_s=0)
        assert ema["EMBJ"] == pytest.approx(20.0)

    def test_unlisted_jump_without_volume_still_gives_no_read(self):
        bars = _ohlc_bars(160, close=80.0)
        days = [b[0] for b in bars]
        split = bars[:-30] + [(d, h / 4, l / 4, c / 4) for d, h, l, c in bars[-30:]]
        _sparks, atrp = ph.fetch_price_reads(["EMBJ"], days[-1], fetch=lambda s: _ohlc_payload(split), delay_s=0)
        assert atrp["EMBJ"] is None   # 30 clean bars < warmup + window: no read, not a wrong one
        ema = ph.fetch_ema21(["EMBJ"], "2099-01-01",
                             fetch=lambda s: _payload([(d, c) for d, _, _, c in split]), delay_s=0)
        assert ema["EMBJ"] is None    # 30 closes < EMA_MIN_BARS

    def test_chart_urls_ask_for_split_events(self):
        assert "events=split" in ph.YAHOO_CHART_URL and "events=split" in ph.EMA_CHART_URL


def test_price_break_ratio_matches_the_pwa():
    import re
    html = (Path(__file__).resolve().parent.parent / "docs" / "index.html").read_text(encoding="utf-8")
    m = re.search(r"const PRICE_BREAK_RATIO = ([0-9.]+);", html)
    assert m and float(m.group(1)) == ph.PRICE_BREAK_RATIO
