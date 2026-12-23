"""Tests for scripts/yahoo_splits.py (SPLIT-ADJ). No network.

Fixtures in tests/fixtures/yahoo_splits/ are real Yahoo chart payloads (range=2y,
events=split, fetched 2026-12-15), trimmed to ~45 bars around the event:
  EMBJ  4:1 split listed, left unadjusted ($78.73 → $18.90)       → split applied
  SPWR  1:35 reverse split listed, left unadjusted ($0.097 → $4.19) → split applied
  SCCO  1.008 stock dividend listed                                  → ignored (too small)
  BMNR  +696% on 1,811x volume, no split listed (real news)         → kept
  MRNA  +177% on 39x volume, no split listed (real news)            → kept
  WBX   x19 on 0.1x volume, no split listed (unlisted reverse split) → cut
  CDLR  -71% on 2.3x share / 0.7x dollar volume, nothing listed      → cut
  AGXI  stale $9.50 quote on zero volume, then jumps                 → cut
"""
import copy
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
import yahoo_splits as ys  # noqa: E402

FIX = Path(__file__).parent / "fixtures" / "yahoo_splits"


def _load(sym):
    return json.loads((FIX / f"{sym}.json").read_text())


def _closes(payload):
    return payload["chart"]["result"][0]["indicators"]["quote"][0]["close"]


# Expected outcome per fixture: (split dates applied, cut date or None)
EXPECTED = {
    "EMBJ": (["2026-11-16"], None),
    "SPWR": (["2026-11-18"], None),
    "SCCO": ([], None),
    "BMNR": ([], None),
    "MRNA": ([], None),
    "WBX": ([], "2025-07-03"),
    "CDLR": ([], "2026-11-05"),
    "AGXI": ([], "2026-12-07"),
}


@pytest.mark.parametrize("sym", sorted(EXPECTED))
def test_real_payloads(sym):
    p = _load(sym)
    before = copy.deepcopy(p)
    out, info = ys.clean_chart(p)
    assert p == before, "input must not be mutated"
    splits, cut = EXPECTED[sym]
    assert [s["date"] for s in info["splits"]] == splits
    assert (info["cut"] or {}).get("date") == cut
    # After cleaning, no jump beyond the break ratio is left unexplained by volume
    cl = [c for c in _closes(out) if c]
    assert ys.break_start(_closes(out), out["chart"]["result"][0]["indicators"]["quote"][0]["volume"]) == 0
    assert len(cl) > 0


def test_embj_prices_and_volume_on_one_basis():
    out, info = ys.clean_chart(_load("EMBJ"))
    assert info["splits"][0]["ratio"] == "4:1"
    q = out["chart"]["result"][0]["indicators"]["quote"][0]
    c = [x for x in q["close"] if x is not None]
    # largest one-day move after the fix is an ordinary day, not x0.24
    worst = max(max(b / a, a / b) for a, b in zip(c, c[1:]))
    assert worst < 1.15
    raw = _load("EMBJ")["chart"]["result"][0]["indicators"]["quote"][0]
    assert q["close"][0] == pytest.approx(raw["close"][0] / 4)
    assert q["volume"][0] == pytest.approx(raw["volume"][0] * 4)
    assert q["close"][-1] == raw["close"][-1]           # post-split bars untouched


def test_cleaning_twice_changes_nothing_more():
    """An already-adjusted series (what Yahoo serves once it fixes the data) is left alone."""
    for sym in EXPECTED:
        once = ys.cleaned(_load(sym))
        twice, info = ys.clean_chart(once)
        assert info == {"splits": [], "cut": None}
        assert twice is once


def test_trim_false_only_applies_splits():
    out, info = ys.clean_chart(_load("WBX"), trim=False)
    assert info["cut"] is None and out == _load("WBX")


def test_cut_drops_every_array_before_the_jump():
    raw = _load("WBX")
    out, info = ys.clean_chart(raw)
    r, o = raw["chart"]["result"][0], out["chart"]["result"][0]
    n = len(o["timestamp"])
    assert 0 < n < len(r["timestamp"])
    assert all(len(v) == n for v in o["indicators"]["quote"][0].values())
    assert len(o["indicators"]["adjclose"][0]["adjclose"]) == n
    assert info["cut"]["to"] == o["indicators"]["quote"][0]["close"][0]


class TestIsUnadjusted:
    def test_clear_cases(self):
        assert ys.is_unadjusted(78.73, 18.7, 4)          # gap x0.24 on a 4:1 split
        assert not ys.is_unadjusted(78.73, 77.0, 4)      # already adjusted
        assert ys.is_unadjusted(0.097, 3.9, 1 / 35)      # reverse split
        assert not ys.is_unadjusted(3.4, 3.3, 1 / 35)

    def test_margin_on_a_2_for_1(self):
        assert ys.is_unadjusted(100, 55, 2)              # -45% gap: nearer 50
        assert not ys.is_unadjusted(100, 70, 2)          # -30%: ambiguous, left alone

    def test_bad_input(self):
        assert not ys.is_unadjusted(0, 10, 2)
        assert not ys.is_unadjusted(None, 10, 2)
        assert not ys.is_unadjusted(10, -1, 2)


class TestBreakIsReal:
    def test_needs_share_and_dollar_volume(self):
        closes = [10.0] * 20 + [30.0]
        vols = [100] * 20 + [1000]
        assert ys.break_is_real(vols, closes, 20)
        # forward split shape: share volume x4 but dollar volume flat
        assert not ys.break_is_real([100] * 20 + [400], [10.0] * 20 + [2.5], 20)
        # reverse split shape: share volume falls
        assert not ys.break_is_real([100] * 20 + [10], closes, 20)

    def test_stale_quote_and_missing_volume(self):
        closes = [10.0] * 20 + [30.0]
        assert not ys.break_is_real([0] * 15 + [100] * 5 + [10000], closes, 20)
        assert not ys.break_is_real(None, closes, 20)
        assert not ys.break_is_real([None] * 21, closes, 20)
        assert not ys.break_is_real([100] * 21, closes, 0)


class TestBreakStart:
    def test_no_volume_cuts_at_the_newest_jump(self):
        assert ys.break_start([80, 78.7, 18.9, 19.2]) == 2
        assert ys.break_start([10, 30, 31, 5, 5.1]) == 3
        assert ys.break_start([100, 50.5, 52]) == 0       # x0.505: under the line
        assert ys.break_start([]) == 0

    def test_null_and_zero_bars_are_skipped(self):
        assert ys.break_start([80, None, 18.9, 19.0]) == 2
        assert ys.break_start([0.0, 10.0, 10.1]) == 0

    def test_real_jump_is_kept(self):
        closes = [10.0] * 21 + [30.0, 31.0]
        vols = [100] * 21 + [5000, 800]
        assert ys.break_start(closes, vols) == 0


def test_split_events_parsing():
    p = _load("SPWR")
    assert ys.split_events(p) == [("2026-11-18", pytest.approx(1 / 35), "1:35")]
    assert ys.split_events({}) == []
    bad = copy.deepcopy(p)
    bad["chart"]["result"][0]["events"]["splits"] = {"x": {"date": 1, "numerator": 0, "denominator": 1}}
    assert ys.split_events(bad) == []


def test_malformed_payload_is_returned_untouched():
    for p in [{}, {"chart": {"result": []}}, {"chart": {"result": [{"timestamp": [1]}]}}]:
        out, info = ys.clean_chart(p)
        assert out is p and info == {"splits": [], "cut": None}


def test_with_split_events():
    assert ys.with_split_events("u?range=1y") == "u?range=1y&events=split"
    assert ys.with_split_events("u") == "u?events=split"
    assert ys.with_split_events("u?events=div,split") == "u?events=div,split"


def test_theme_radar_bars_apply_splits_and_log_them():
    import theme_radar as tr
    log = []
    df = tr.bars_from_chart(_load("SPWR"), log)
    moves = (df["close"] / df["close"].shift(1)).dropna()
    assert moves.max() < ys.PRICE_BREAK_RATIO and moves.min() > 1 / ys.PRICE_BREAK_RATIO
    assert log and log[0]["splits"][0]["ratio"] == "1:35"
    real = tr.bars_from_chart(_load("BMNR"), log := [])
    assert log == [] and (real["close"] / real["close"].shift(1)).max() > 7   # news jump kept


def test_research_parsers_apply_splits_without_cutting():
    import analyze_r_expectancy as ar
    df = ar.bars_from_chart(_load("EMBJ"))
    assert (df["close"] / df["close"].shift(1)).dropna().min() > 0.85
    wbx = ar.bars_from_chart(_load("WBX"))
    assert len(wbx) == sum(1 for c in _closes(_load("WBX")) if c is not None)   # trim=False


def test_a_jump_after_the_read_date_does_not_cut_a_past_rerun():
    """Review fix: a --date re-run for day D must not lose D's bars to a later bad-data jump."""
    import price_history as ph
    p = _load("WBX")
    r = p["chart"]["result"][0]
    dates = [ys._local_date(t, r["meta"]["gmtoffset"]) for t in r["timestamp"]]
    jump = dates.index("2025-07-03")
    d = dates[jump - 3]
    assert ys.clean_chart(p, through=d)[1]["cut"] is None
    assert ys.clean_chart(p, before=dates[jump])[1]["cut"] is None
    assert ys.clean_chart(p, through=dates[jump])[1]["cut"]["date"] == "2025-07-03"
    assert ph.closes_from_chart(p, d) != ""
    assert ph.ohlc_from_chart(p, d)[-1][0] == d


def test_break_start_ignores_null_close_bars_in_the_baseline():
    # 12 null-close bars inside the 20-bar window must not make a heavy-volume jump look stale
    closes = [10.0] * 10 + [None] * 12 + [10.0] * 10 + [30.0]
    vols = [100] * 10 + [None] * 12 + [100] * 10 + [5000]
    assert ys.break_start(closes, vols) == 0


# ── BARS-HOLE: a finished session blank in the daily feed (2026-12-22, seen 2026-12-23) ──
def _hole_payloads():
    from datetime import datetime, timezone
    at = lambda d, h, m=0: int(datetime(2026, 12, d, h + 5, m, tzinfo=timezone.utc).timestamp())  # noqa: E731
    chart = lambda ts, **q: {"chart": {"result": [{"meta": {"gmtoffset": -18000, "dataGranularity": "1d"},  # noqa: E731
                                                  "timestamp": ts, "indicators": {"quote": [q]}}]}}
    daily = chart([at(21, 9, 30), at(22, 9, 30), at(23, 9, 30)], open=[145, None, 133.9], high=[146, None, 136.6],
                  low=[140, None, 133.6], close=[141.44, None, 135.3], volume=[8, None, 5])
    intra = chart([at(22, 9, 30), at(22, 12), at(22, 15, 45)], open=[134.44, 135, 134.5], high=[136, 136.45, 135],
                  low=[133.89, 134, 134.4], close=[135, 134.5, 134.91], volume=[10, 20, 30])
    return daily, intra, at


def test_blank_finished_day_is_rebuilt_from_intraday():
    daily, intra, at = _hole_payloads()
    now = at(23, 10, 20)
    assert ys.daily_holes(daily, now) == ["2026-12-22"]
    q = ys.fill_daily_holes(daily, intra, now)["chart"]["result"][0]["indicators"]["quote"][0]
    assert [q[k][1] for k in ("open", "high", "low", "close", "volume")] == [134.44, 136.45, 133.89, 134.91, 60]
    assert daily["chart"]["result"][0]["indicators"]["quote"][0]["close"][1] is None  # input untouched


def test_daily_holes_leaves_today_old_split_and_intraday_charts_alone():
    daily, _intra, at = _hole_payloads()
    assert ys.daily_holes(daily, at(22, 18)) == []
    assert ys.daily_holes(daily, at(23, 10) + (ys.HOLE_MAX_AGE_DAYS + 1) * 86400) == []
    res = daily["chart"]["result"][0]
    res["events"] = {"splits": {"a": {"date": at(23, 9, 30), "numerator": 4, "denominator": 1}}}
    assert ys.daily_holes(daily, at(23, 10)) == []
    res.pop("events")
    res["meta"]["dataGranularity"] = "15m"
    assert ys.daily_holes(daily, at(23, 10)) == []
    assert ys.daily_holes({}, 0) == []


def test_repair_daily_asks_only_when_a_day_is_blank():
    daily, intra, at = _hole_payloads()
    urls = []
    get = lambda u: urls.append(u) or intra  # noqa: E731
    fixed = ys.repair_daily(daily, "NVDA", get, at(23, 10))
    assert urls == [ys.HOLE_CHART_URL.format(sym="NVDA")]
    assert ys.repair_daily(fixed, "NVDA", get, at(23, 10)) is fixed and len(urls) == 1


def test_hole_window_matches_the_worker():
    js = (Path(__file__).resolve().parent.parent / "worker" / "src" / "index.js").read_text()
    assert f"export const HOLE_MAX_AGE_DAYS = {ys.HOLE_MAX_AGE_DAYS};" in js
