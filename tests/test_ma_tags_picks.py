"""MA-TAG-PICKS (2026-12-16): scripts/ma_tags.picks_ma_tags / write_ma_tags_json and the
price_history.fetch_price_reads(ma_out=...) hook that feeds data/picks/ma_tags_latest.json.
No network: bars are built in-memory."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import ma_tags  # noqa: E402
import price_history as ph  # noqa: E402


def _bars(extra, n_flat=130):
    """Flat 100s (EMA/SMA ~100) then `extra` [(h, l, c)] bars, dated consecutively."""
    rows = [(100.5, 99.5, 100.0)] * n_flat + extra
    return [(f"d{i:04d}", h, l, c) for i, (h, l, c) in enumerate(rows)]


# a 2-close dip below every MA, then an undercut reclaim on the last bar
UR = [(99.6, 98.8, 99.0), (99.4, 98.5, 98.9), (100.6, 99.5, 100.5)]


def test_events_inside_the_window_newest_first_and_rounded():
    bars = _bars(UR)
    ev = ma_tags.picks_ma_tags(bars, bars[-1][0])
    assert {e["ma"] for e in ev} == set(ma_tags.MA_TAG_MAS)
    assert all(e["ago"] == 0 and e["kind"] == "ur" and e["under"] and e["days_below"] == 2 for e in ev)
    assert [e["ma"] for e in ev] == sorted(e["ma"] for e in ev)
    for e in ev:
        assert e["depth_atr"] == round(e["depth_atr"], 3) and e["stop"] < 98.5


def test_window_is_ma_tag_picks_sessions():
    flat = [(103.0, 102.0, 102.5)] * 4   # well above every MA zone: no events
    bars = _bars(UR + flat)
    # the reclaim is now 4 bars back (ago 4): outside the 3-session window
    assert ma_tags.picks_ma_tags(bars, bars[-1][0]) == []
    assert ma_tags.picks_ma_tags(bars, bars[-1][0], sessions=5)[0]["ago"] == 4
    bars = _bars(UR + flat[:2])
    assert ma_tags.picks_ma_tags(bars, bars[-1][0])[0]["ago"] == 2   # still inside


def test_stale_or_empty_bars_return_none():
    bars = _bars(UR)
    assert ma_tags.picks_ma_tags(bars, "2099-01-01") is None   # last bar is not the picks date
    assert ma_tags.picks_ma_tags([], "x") is None
    assert ma_tags.picks_ma_tags(bars[:30], bars[29][0]) == []   # too short for any MA: nothing, no crash


def test_plain_touch_is_kept_with_null_facts():
    # touch from above: Low inside the zone, never under, closes above
    bars = _bars([(100.4, 100.1, 100.3)])
    ev = ma_tags.picks_ma_tags(bars, bars[-1][0])
    assert ev and all(e["kind"] == "tag" and not e["under"] and e["depth_atr"] is None and e["stop"] is None
                      for e in ev)


def test_write_json_only_tickers_with_events(tmp_path):
    p = tmp_path / "ma_tags_latest.json"
    n = ma_tags.write_ma_tags_json(p, "2026-12-16", {"A": [{"ago": 0}], "B": [], "C": None},
                                   generated_at="2026-12-16T22:00:00Z")
    doc = json.loads(p.read_text())
    assert n == 1 and doc == {"date": "2026-12-16", "generated_at": "2026-12-16T22:00:00Z",
                              "sessions": 3, "tickers": {"A": [{"ago": 0}]}}
    assert ma_tags.MA_TAG_PICKS_SESSIONS == 3 and ma_tags.MA_TAGS_JSON_NAME == "ma_tags_latest.json"


def _payload(bars):
    import test_price_history as t
    return t._ohlc_payload(bars)


def test_fetch_price_reads_fills_ma_out_from_the_same_fetch(monkeypatch):
    sys.path.insert(0, str(Path(__file__).parent))
    import test_price_history as t
    # real calendar days so ohlc_from_chart's date keys line up with date_str
    days = t._ohlc_bars(160)
    last = days[-1][0]
    calls = []

    def fetch(sym):
        calls.append(sym)
        return t._ohlc_payload(days)
    out = {}
    ph.fetch_price_reads(["AAA", "BBB"], last, fetch=fetch, delay_s=0, ma_out=out)
    assert calls == ["AAA", "BBB"] and set(out) == {"AAA", "BBB"}
    assert out["AAA"] == []          # constant bars: nothing fires
    # a failure in the MA read stays in the MA read
    monkeypatch.setattr(ma_tags, "picks_ma_tags", lambda *a, **k: 1 / 0)
    out2 = {}
    sparks, atrp = ph.fetch_price_reads(["AAA"], last, fetch=fetch, delay_s=0, ma_out=out2)
    assert out2 == {"AAA": None} and sparks["AAA"]
    # default call (no ma_out) is unchanged
    assert len(ph.fetch_price_reads(["AAA"], last, fetch=fetch, delay_s=0)) == 2
