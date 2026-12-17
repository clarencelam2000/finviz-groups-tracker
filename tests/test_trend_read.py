"""trend_read (TREND-PICKS): EMA9/21 rising, prior-low U&R and stop-in-ATR facts per pick."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import price_history as ph  # noqa: E402


def _bars(n=80, start=100.0, step=0.5):
    out = []
    for i in range(n):
        c = start + i * step
        out.append((f"d{i:03d}", c + 1, c - 1, c))
    return out


def test_happy_path_rising_uar():
    bars = _bars()
    last = bars[-1][3]
    prev_low = bars[-2][2]
    bars[-1] = (bars[-1][0], last + 1, prev_low - 0.5, last)  # undercut prior low, close above it
    t = ph.trend_read(bars, bars[-1][0])
    assert t["uar_pdl"] is True and t["e9_up"] is True and t["e21_up"] is True
    assert t["prior_low"] == round(prev_low, 4)
    assert t["stop_atr"] == round((last - (prev_low - 0.5)) / t["atr"], 2)
    assert t["e9"] > t["e21"]


def test_not_uar_when_low_holds_prior_low():
    bars = _bars()
    t = ph.trend_read(bars, bars[-1][0])
    assert t["uar_pdl"] is False


def test_not_uar_when_close_under_prior_low():
    bars = _bars()
    prev_low = bars[-2][2]
    bars[-1] = (bars[-1][0], prev_low + 1, prev_low - 2, prev_low - 1)
    assert ph.trend_read(bars, bars[-1][0])["uar_pdl"] is False


def test_falling_emas():
    bars = [(f"d{i:03d}", 200 - i * 0.5 + 1, 200 - i * 0.5 - 1, 200 - i * 0.5) for i in range(80)]
    t = ph.trend_read(bars, bars[-1][0])
    assert t["e9_up"] is False and t["e21_up"] is False


def test_short_history_none():
    bars = _bars(40)
    assert ph.trend_read(bars, bars[-1][0]) is None


def test_stale_date_none():
    bars = _bars()
    assert ph.trend_read(bars, "d999") is None
    assert ph.trend_read([], "d000") is None


def test_write_json_omits_none(tmp_path):
    p = tmp_path / "t.json"
    n = ph.write_trend_json(p, "d079", {"A": ph.trend_read(_bars(), "d079"), "B": None})
    doc = json.loads(p.read_text())
    assert n == 1 and list(doc["tickers"]) == ["A"] and doc["date"] == "d079"
