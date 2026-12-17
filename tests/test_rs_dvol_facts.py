"""TOP-RS-CHIP-FACTS: RS rating + 20-session $ volume per picked ticker in trend_latest.json."""
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import price_history as ph  # noqa: E402


def _payload(n=30, close=10.0, vol=1_000_000):
    start = datetime(2026, 10, 1, 14, 30, tzinfo=timezone.utc)
    days = [start + timedelta(days=i) for i in range(n)]
    return {"chart": {"result": [{
        "meta": {"gmtoffset": 0},
        "timestamp": [int(d.timestamp()) for d in days],
        "indicators": {"quote": [{"high": [close] * n, "low": [close] * n,
                                  "close": [close] * n, "volume": [vol] * n}]},
    }]}}, [d.strftime("%Y-%m-%d") for d in days]


def test_dvol20_is_mean_close_times_volume_in_millions():
    p, days = _payload(30, close=10.0, vol=1_000_000)
    assert ph.dvol20_m(p, days[-1]) == 10.0


def test_dvol20_uses_only_the_last_20_sessions():
    p, days = _payload(30, close=10.0, vol=1_000_000)
    q = p["chart"]["result"][0]["indicators"]["quote"][0]
    q["volume"][:10] = [100_000_000] * 10          # old, huge: must not count
    assert ph.dvol20_m(p, days[-1]) == 10.0


def test_dvol20_ignores_bars_after_the_date_and_null_volume():
    p, days = _payload(30)
    p["chart"]["result"][0]["indicators"]["quote"][0]["volume"][-1] = None
    assert ph.dvol20_m(p, days[-1]) == 10.0
    assert ph.dvol20_m(p, days[-21]) is None   # only 10 bars through that date


def test_dvol20_none_when_too_few_bars_or_malformed():
    p, days = _payload(10)
    assert ph.dvol20_m(p, days[-1]) is None
    assert ph.dvol20_m({}, "2026-12-04") is None


def _radar(**k):
    r = {"name_fields": ["r3", "rs", "tt"], "dates": ["2026-12-15", "2026-12-16"],
         "names": {"AAA": [1.0, 98, 8], "bbb": [1.0, 83.4, 7], "CCC": [1.0, None, 7], "DDD": [1.0]}}
    r.update(k)
    return r


def test_radar_rs_by_ticker_reads_named_field_and_date():
    m, d = ph.radar_rs_by_ticker(_radar())
    assert m == {"AAA": 98, "BBB": 83} and d == "2026-12-16"


def test_radar_rs_old_or_missing_file_is_empty():
    assert ph.radar_rs_by_ticker(_radar(name_fields=["r3", "tt"])) == ({}, None)
    assert ph.radar_rs_by_ticker(None) == ({}, None)
    assert ph.radar_rs_by_ticker({}) == ({}, None)


def test_merge_adds_rs_and_dvol_and_keeps_existing_keys():
    reads = {"AAA": {"e9": 1.0, "uar_pdl": False}, "ZZZ": None, "NOP": None}
    out = ph.merge_rs_dvol(reads, {"AAA": 98, "ZZZ": 70}, {"AAA": 312.5, "NOP": 80.0})
    assert out["AAA"] == {"e9": 1.0, "uar_pdl": False, "rs": 98, "dvol20_m": 312.5}
    assert out["ZZZ"] == {"rs": 70, "dvol20_m": None}
    assert out["NOP"] == {"rs": None, "dvol20_m": 80.0}
    assert reads["AAA"] == {"e9": 1.0, "uar_pdl": False}      # input untouched


def test_merge_picked_ticker_with_rs_only():
    out = ph.merge_rs_dvol({"AAA": None}, {"AAA": 97, "BBB": 99}, {"AAA": None})
    assert out == {"AAA": {"rs": 97, "dvol20_m": None}}   # BBB: radar-only, lookup only, never written


def test_merge_drops_ticker_with_nothing():
    assert ph.merge_rs_dvol({"X": None}, {}, {"X": None}) == {}


def test_fetch_price_reads_fills_dvol_out_param():
    p, days = _payload(30)
    dv = {}
    ph.fetch_price_reads(["AAA", "AAA"], days[-1], fetch=lambda s: p, delay_s=0, dvol=dv)
    assert dv == {"AAA": 10.0}


def test_write_trend_json_carries_rs_date(tmp_path):
    f = tmp_path / "t.json"
    ph.write_trend_json(f, "2026-12-17", {"AAA": {"rs": 98, "dvol20_m": 5.0}}, rs_date="2026-12-16")
    d = json.loads(f.read_text())
    assert d["rs_date"] == "2026-12-16" and d["tickers"]["AAA"]["rs"] == 98


def test_radar_field_by_ticker_reads_tts():
    radar = {"name_fields": ["rs", "tts"], "names": {"aaa": [99, 12], "BBB": [97, None], "CCC": [90]}}
    assert ph.radar_field_by_ticker(radar, "tts") == {"AAA": 12}
    assert ph.radar_field_by_ticker({"name_fields": ["rs"], "names": {}}, "tts") == {}
    assert ph.radar_field_by_ticker(None, "tts") == {}


def test_merge_adds_tts_when_map_given():
    out = ph.merge_rs_dvol({"AAA": {"ema9_up": True}}, {"AAA": 99}, {"AAA": 200.0}, None, {"AAA": 50})
    assert out["AAA"]["tts"] == 50
    out = ph.merge_rs_dvol({"BBB": {"ema9_up": True}}, {}, {}, None, {"AAA": 50})
    assert out["BBB"]["tts"] is None
    assert "tts" not in ph.merge_rs_dvol({"AAA": {"x": 1}}, {}, {})["AAA"]


def test_template_streak_zero_only_with_a_template_read():
    radar = {"name_fields": ["tt", "tts"], "names": {"A": [8, 12], "B": [6, None], "C": [None, None]}}
    assert ph.template_streak_by_ticker(radar) == {"A": 12, "B": 0}
