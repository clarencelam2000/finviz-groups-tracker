"""Tests for scripts/archive_bars.py (BARS-P2). No network: fetch is injected."""

import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
import archive_bars as ab  # noqa: E402

ET = ZoneInfo("America/New_York")


def _ts(y, mo, d, h, mi):
    return int(datetime(y, mo, d, h, mi, tzinfo=ET).timestamp())


def _payload(stamps, closes=None, tz="America/New_York"):
    n = len(stamps)
    closes = closes if closes is not None else [10.0 + i for i in range(n)]
    return {"chart": {"result": [{
        "meta": {"exchangeTimezoneName": tz},
        "timestamp": stamps,
        "indicators": {"quote": [{
            "open": [c - 0.5 if c is not None else None for c in closes],
            "high": [c + 1 if c is not None else None for c in closes],
            "low": [c - 1 if c is not None else None for c in closes],
            "close": closes,
            "volume": [1000 * (i + 1) for i in range(n)],
        }]},
    }]}}


class TestBarsFromChart:
    def test_keeps_regular_session_bars_in_et(self):
        stamps = [_ts(2026, 12, 3, 9, 0), _ts(2026, 12, 3, 9, 30), _ts(2026, 12, 3, 15, 30),
                  _ts(2026, 12, 3, 16, 0)]
        rows = ab.bars_from_chart(_payload(stamps), "AAPL", datetime(2026, 12, 4, 12, 0, tzinfo=ET))
        assert [r["ts_et"] for r in rows] == ["2026-12-03 09:30", "2026-12-03 15:30"]
        assert rows[0]["ticker"] == "AAPL"
        assert rows[0]["close"] == "11" and rows[0]["volume"] == "2000"

    def test_dst_uses_exchange_zone_not_fixed_offset(self):
        # 2026-11-02 is after the DST change (EST); 2026-10-30 before (EDT). Both 09:30 local.
        stamps = [_ts(2026, 10, 30, 9, 30), _ts(2026, 11, 2, 9, 30)]
        rows = ab.bars_from_chart(_payload(stamps), "X", datetime(2026, 12, 4, tzinfo=ET))
        assert [r["ts_et"] for r in rows] == ["2026-10-30 09:30", "2026-11-02 09:30"]

    def test_drops_bar_still_in_progress(self):
        stamps = [_ts(2026, 12, 4, 10, 0), _ts(2026, 12, 4, 10, 30)]
        now = datetime(2026, 12, 4, 10, 45, tzinfo=ET)
        rows = ab.bars_from_chart(_payload(stamps), "X", now)
        assert [r["ts_et"] for r in rows] == ["2026-12-04 10:00"]

    def test_drops_null_close_and_off_grid(self):
        stamps = [_ts(2026, 12, 3, 10, 0), _ts(2026, 12, 3, 10, 15), _ts(2026, 12, 3, 10, 30)]
        rows = ab.bars_from_chart(_payload(stamps, closes=[None, 5.0, 6.0]), "X",
                                  datetime(2026, 12, 4, tzinfo=ET))
        assert [r["ts_et"] for r in rows] == ["2026-12-03 10:30"]

    def test_malformed_payload_returns_empty(self):
        assert ab.bars_from_chart({}, "X", datetime(2026, 12, 4, tzinfo=ET)) == []
        assert ab.bars_from_chart({"chart": {"result": None}}, "X",
                                  datetime(2026, 12, 4, tzinfo=ET)) == []


def _row(t, ts, close="1"):
    return {"ticker": t, "ts_et": ts, "open": close, "high": close, "low": close,
            "close": close, "volume": "1", "fetched_at": "2026-12-01T00:00:00Z"}


class TestArchiveFiles:
    def test_target_path_uses_iso_week_and_never_overwrites(self, tmp_path):
        from datetime import date
        p1 = ab.target_path(tmp_path, date(2026, 12, 5))
        assert p1 == tmp_path / "30m" / "2026" / "2026-W49.csv.gz"
        ab.write_gz(p1, [_row("A", "2026-12-04 09:30")])
        p2 = ab.target_path(tmp_path, date(2026, 12, 5))
        assert p2.name == "2026-W49-2.csv.gz"

    def test_iso_year_boundary(self, tmp_path):
        from datetime import date
        # 2027-01-01 is a Friday in ISO week 53 of 2026.
        p = ab.target_path(tmp_path, date(2027, 1, 1))
        assert p == tmp_path / "30m" / "2026" / "2026-W53.csv.gz"

    def test_write_roundtrip_sorted_and_deterministic(self, tmp_path):
        rows = [_row("B", "2026-12-04 09:30"), _row("A", "2026-12-04 10:00"),
                _row("A", "2026-12-04 09:30")]
        p1, p2 = tmp_path / "a.csv.gz", tmp_path / "b.csv.gz"
        ab.write_gz(p1, rows)
        ab.write_gz(p2, list(reversed(rows)))
        assert p1.read_bytes() == p2.read_bytes()
        back = ab.read_rows(p1)
        assert [(r["ticker"], r["ts_et"]) for r in back] == [
            ("A", "2026-12-04 09:30"), ("A", "2026-12-04 10:00"), ("B", "2026-12-04 09:30")]
        assert list(back[0].keys()) == ab.COLUMNS

    def test_high_water_and_new_rows_only(self, tmp_path):
        from datetime import date
        ab.write_gz(ab.target_path(tmp_path, date(2026, 11, 28)),
                    [_row("A", "2026-11-27 15:30"), _row("B", "2026-11-26 15:30")])
        ab.write_gz(ab.target_path(tmp_path, date(2026, 12, 5)), [_row("A", "2026-12-04 15:30")])
        hw = ab.high_water_marks(tmp_path)
        assert hw == {"A": "2026-12-04 15:30", "B": "2026-11-26 15:30"}
        fresh = ab.new_rows_only([_row("A", "2026-12-04 15:30"), _row("A", "2026-12-07 09:30"),
                                  _row("B", "2026-11-27 09:30"), _row("C", "2026-11-02 09:30")], hw)
        assert [(r["ticker"], r["ts_et"]) for r in fresh] == [
            ("A", "2026-12-07 09:30"), ("B", "2026-11-27 09:30"), ("C", "2026-11-02 09:30")]

    def test_high_water_empty_archive(self, tmp_path):
        assert ab.high_water_marks(tmp_path) == {}


class TestUniverseAndFetch:
    def test_universe_trailing_sessions_plus_benchmarks(self, tmp_path):
        p = tmp_path / "picks.csv"
        p.write_text("date,list_category,ticker\n"
                     "2026-12-01,a,OLD\n2026-12-02,a,AAA\n2026-12-03,a,BBB\n2026-12-03,b,AAA\n")
        assert ab.universe_from_picks(p, n_sessions=2, extra=["SPY"]) == ["AAA", "BBB", "SPY"]
        assert ab.universe_from_picks(p, n_sessions=0, extra=[]) == ["AAA", "BBB", "OLD"]

    def test_fetch_bars_isolates_failures(self):
        stamps = [_ts(2026, 12, 3, 9, 30)]

        def fetch(sym):
            if sym == "BAD":
                raise OSError("boom")
            return _payload(stamps)

        rows, ok, failed = ab.fetch_bars(["AAA", "BAD", "CCC"], datetime(2026, 12, 4, tzinfo=ET),
                                         fetch=fetch, delay_s=0)
        assert ok == 2 and failed == 1
        assert sorted(r["ticker"] for r in rows) == ["AAA", "CCC"]

    def test_fetch_bars_circuit_breaker(self):
        calls = []

        def fetch(sym):
            calls.append(sym)
            raise OSError("down")

        rows, ok, failed = ab.fetch_bars([f"T{i}" for i in range(8)],
                                         datetime(2026, 12, 4, tzinfo=ET), fetch=fetch,
                                         delay_s=0, max_consecutive_failures=3)
        assert len(calls) == 3 and ok == 0 and failed == 8 and rows == []


class TestFirstRunBackfill:
    def test_empty_archive_backfills_60d_over_60_sessions(self):
        ranges, universe, backfill = ab.resolve_run(True)
        assert ranges == ["60d", "59d"] and universe == 60 and backfill is True

    def test_existing_archive_uses_weekly_defaults(self):
        ranges, universe, backfill = ab.resolve_run(False)
        assert ranges == ["1mo"] and universe == 15 and backfill is False

    def test_explicit_values_win(self):
        assert ab.resolve_run(True, "1mo", 5) == (["1mo"], 5, True)
        assert ab.resolve_run(False, "60d", 0) == (["60d"], 0, False)

    def test_fallback_to_59d_when_60d_refused(self):
        import urllib.error
        calls = []

        def fetch_one(sym, rng):
            calls.append(rng)
            if rng == "60d":
                raise urllib.error.HTTPError("u", 422, "Unprocessable", {}, None)
            return {"ok": rng}

        assert ab.fetch_with_fallback("AAA", ["60d", "59d"], fetch_one) == {"ok": "59d"}
        assert calls == ["60d", "59d"]

    def test_fallback_does_not_mask_other_errors(self):
        import urllib.error
        import pytest

        def fetch_one(sym, rng):
            raise urllib.error.HTTPError("u", 404, "Not Found", {}, None)

        with pytest.raises(urllib.error.HTTPError):
            ab.fetch_with_fallback("AAA", ["60d", "59d"], fetch_one)


class TestFiveMinute:
    def test_5m_grid_keeps_1555_and_drops_off_grid_and_unfinished(self):
        stamps = [_ts(2026, 12, 3, 9, 25), _ts(2026, 12, 3, 9, 35), _ts(2026, 12, 3, 9, 37),
                  _ts(2026, 12, 3, 15, 55), _ts(2026, 12, 3, 16, 0)]
        rows = ab.bars_from_chart(_payload(stamps), "AAPL", datetime(2026, 12, 4, 12, 0, tzinfo=ET), "5m")
        assert [r["ts_et"] for r in rows] == ["2026-12-03 09:35", "2026-12-03 15:55"]
        live = ab.bars_from_chart(_payload([_ts(2026, 12, 3, 10, 0)]), "AAPL",
                                  datetime(2026, 12, 3, 10, 4, tzinfo=ET), "5m")
        assert live == []                       # bar 10:00-10:05 not finished at 10:04

    def test_5m_folder_is_separate_from_30m(self, tmp_path):
        p5 = ab.target_path(tmp_path, datetime(2026, 12, 5).date(), "5m")
        assert p5.relative_to(tmp_path).as_posix() == "5m/2026/2026-W49.csv.gz"
        ab.write_gz(p5, [{"ticker": "A", "ts_et": "2026-12-03 09:35", "close": "1"}])
        assert ab.archive_files(tmp_path, "5m") == [p5] and ab.archive_files(tmp_path) == []
        assert ab.high_water_marks(tmp_path, interval="5m") == {"A": "2026-12-03 09:35"}
        assert ab.high_water_marks(tmp_path) == {}

    def test_5m_chart_url(self):
        assert "interval=5m" in ab.ARCHIVE_CHART_URL.format(sym="A", range="1mo", interval="5m")
